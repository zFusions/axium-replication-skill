"""Checks a finished static model, and its export reopened in an empty scene, then writes folder/report.json.

    python verify.py model.blend folder [--glb model.glb] [--fbx model.fbx] [--max-tris N] [--textured]
                     [--game [--category general|rigid|layered]] [--strict] [--render] [--blender path]

- folder must not exist. The files are copied in and only the copies are opened, by Blender, one at a time.
- --textured also checks UVs, pictures and overlapping faces. --game adds the Roblox rules: 20000 triangles at
  most (4000 and a single mesh for the worn categories rigid and layered), sides, axes, modifiers.
- --render also saves folder/preview.png from the camera of the scene.

report.json: hashes of the files, budget, warnings, the measures of the model (geometry) and of each export
(glb, fbx), art_review (not a warning: meshes whose UV map is in crumbs). A warning is a short text that stays
the same from one run to the next, so that it can be answered once. Exit 0; 1 when Blender fails; 2 for a
wrong command, or with --strict when there is a warning.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from collections import Counter
from itertools import combinations, product
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True

MOST, MOST_WORN = 20000, 4000
GROUPS = "Review separate contact groups"  # other tools look for this exact text


# ---- measures on arrays, no Blender needed

def corner_ids(places):
    """A number per vertex, the same for two vertices at the very same place."""
    return np.unique(places + 0., axis=0, return_inverse=True)[1].reshape(-1)  # + 0. turns -0 into 0


def edge_faults(edges, loop_edge, loop_start, loop_end, ids):
    """(edges without exactly two faces, edges whose two faces disagree on the way round).

    edges: (n, 2) vertices. loop_*: edge, first and last vertex of each side of each face. ids: number of each
    vertex; vertices of the same number are one, so an export cut along its UV seams is whole again.
    """
    if not len(edges):
        return 0, 0
    pairs, edge = np.unique(np.sort(ids[edges], axis=1), axis=0, return_inverse=True)
    edge = edge.reshape(-1)[loop_edge]
    faces = np.bincount(edge, minlength=len(pairs))
    way = np.bincount(edge, np.sign(ids[loop_end] - ids[loop_start]), len(pairs))
    return int(((faces != 2) | (pairs[:, 0] == pairs[:, 1])).sum()), int(((faces == 2) & (abs(way) == 2)).sum())


def lonely_share(corners, uv):
    """Share of the triangles that no neighbour touches in the UV map. corners: (t, 3) ids, uv: (t, 3, 2)."""
    count = len(corners)
    sides = np.stack([corners, np.roll(corners, -1, 1)], -1).reshape(-1, 2)
    ends = np.stack([uv, np.roll(uv, -1, 1)], 2).reshape(-1, 2, 2)
    turned = sides[:, 0] > sides[:, 1]
    sides[turned], ends[turned] = sides[turned, ::-1], ends[turned, ::-1]
    _, side, uses = np.unique(sides, axis=0, return_inverse=True, return_counts=True)
    side = side.reshape(-1)
    order = np.argsort(side, kind="stable")
    a, b = order[uses[side[order]] == 2].reshape(-1, 2).T
    joined = (abs(ends[a] - ends[b]) <= 1e-6).all((1, 2)) & (a // 3 != b // 3)
    alone = np.ones(count, bool)
    alone[a[joined] // 3] = alone[b[joined] // 3] = False
    return alone.sum() / count


def sweep(low, high):
    """For the intervals low..high sorted by low: how many of the next ones each interval meets."""
    return np.searchsorted(low, high, "right") - np.arange(len(low)) - 1


def coplanar_pairs(triangles, block=2_000_000):
    """Pairs of triangles that lie in one plane and cover each other. triangles: world places (t, 3, 3)."""
    normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
    size = np.linalg.norm(normals, axis=1)
    solid = size > 1e-12
    triangles, normals = triangles[solid], normals[solid] / size[solid, None]
    if len(triangles) < 2:
        return 0

    # Triangles of almost the same direction share a cell. Each one enters every cell within reach of its
    # normal, and of the opposite one, so that no pair is lost at a border between cells.
    cell, reach = .02, .0015  # |dot| of 0.999999 is an angle of 0.00142
    rows = np.concatenate([np.column_stack([np.floor((way * normals + shift) / cell).astype(np.int64),
                                            np.arange(len(normals))])
                           for way in (1, -1) for shift in product((-reach, reach), repeat=3)])
    rows = np.unique(rows, axis=0)
    starts = np.flatnonzero(np.r_[True, (np.diff(rows[:, :3], axis=0) != 0).any(1)])
    found = []
    for group in np.split(rows[:, 3], starts[1:]):
        if len(group) < 2:
            continue
        # In each cell, sweep along the plane direction or one of the two across, whichever pairs up the fewest.
        along = normals[group[0]]
        across = np.cross(along, np.eye(3)[abs(along).argmin()])
        across /= np.linalg.norm(across)
        places = triangles[group] @ np.column_stack([along, across, np.cross(along, across)])
        low, high = places.min(1) - 1e-4, places.max(1) + 1e-4
        orders = [low[:, axis].argsort(kind="stable") for axis in range(3)]
        meets = [sweep(low[order, axis], high[order, axis]) for axis, order in enumerate(orders)]
        best = min(range(3), key=lambda axis: meets[axis].sum())
        order, meet = orders[best], meets[best]
        group, low, high = group[order], low[order], high[order]
        part = np.cumsum(meet) // block
        for number in range(part[-1] + 1):
            index = np.flatnonzero(part == number)
            many = meet[index]
            i = np.repeat(index, many)
            j = i + 1 + np.arange(len(i)) - np.repeat(np.cumsum(many) - many, many)
            close = ((low[i] <= high[j]) & (low[j] <= high[i])).all(1)
            i, j = np.sort([group[i[close]], group[j[close]]], axis=0)
            good = covers(triangles, normals, i, j)
            found.append(i[good] * len(normals) + j[good])
    return len(np.unique(np.concatenate(found))) if found else 0


def covers(triangles, normals, i, j):
    """Which pairs i, j are in one plane and overlap by 0.0001 or more in every direction."""
    first, second, normal = triangles[i], triangles[j], normals[i]
    gap = np.einsum("nkc,nc->nk", second - first[:, :1], normal)
    good = (abs((normal * normals[j]).sum(1)) >= .999999) & (abs(gap) <= 1e-4).all(1)
    first, second, normal = first[good], second[good], normal[good]
    over = np.ones(len(first), bool)
    for shape in (first, second):
        for side in range(3):
            across = np.cross(normal, shape[:, side] - shape[:, side - 1])
            across /= np.linalg.norm(across, axis=1)[:, None]
            a, b = np.einsum("nkc,nc->nk", first, across), np.einsum("nkc,nc->nk", second, across)
            over &= np.minimum(a.max(1), b.max(1)) - np.maximum(a.min(1), b.min(1)) >= 1e-4
    good[good] = over
    return good


# ---- inside Blender

class Stop(Exception):
    """The model cannot be checked; the text says what to fix."""


def outside_files(bpy, home):
    """Names of the files that the model reads from the disk. Paths that started at the folder of the model
    are made whole, since the copy lives elsewhere."""
    names = []
    for kind in ("libraries", "images", "fonts", "volumes", "cache_files", "movieclips", "sounds"):
        for block in list(getattr(bpy.data, kind)):
            path = block.filepath
            if (not path or path == "<builtin>" or not block.users or getattr(block, "packed_file", None)
                    or getattr(block, "source", "") in {"GENERATED", "VIEWER"}):
                continue
            whole = Path(bpy.path.abspath(path, start=home, library=block.library))
            tiles = re.sub(r"<UDIM>|<UVTILE>", "*", whole.name)
            if not (any(whole.parent.glob(tiles)) if tiles != whole.name else whole.is_file()):
                raise Stop(f"{kind}: {block.name} reads {whole.name}, which is missing on the disk")
            names.append(whole.name)
            if path.startswith("//") and not block.library:
                block.filepath = str(whole)
                if kind == "libraries":
                    block.reload()
    return sorted(set(names))


def rendered(layer, seen=None):
    """Names of the objects that no collection hides in the render."""
    seen = set() if seen is None else seen
    if not layer.exclude and not layer.collection.hide_render:
        seen.update(obj.name for obj in layer.collection.objects)
        for child in layer.children:
            rendered(child, seen)
    return seen


def colour_reaches(material):
    """Does a packed picture feed the colour of the surface?"""
    nodes = material.node_tree.nodes if material and material.node_tree else ()
    ends = [n.inputs["Surface"] for n in nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output]
    sockets, seen = ends[:1], set()
    while sockets:
        for link in sockets.pop().links:
            node = link.from_node
            if link.is_muted or node in seen:
                continue
            seen.add(node)
            if node.type == "TEX_IMAGE" and node.image and node.image.packed_file:
                return True
            if node.type == "BSDF_PRINCIPLED":
                sockets.append(node.inputs["Base Color"])
            elif node.type in {"BSDF_DIFFUSE", "EMISSION"}:
                sockets.append(node.inputs["Color"])
            elif node.type == "REROUTE":
                sockets.append(node.inputs[0])
            elif node.type in {"MIX_SHADER", "ADD_SHADER", "MIX", "MIX_RGB", "GAMMA", "HUE_SAT", "BRIGHTCONTRAST",
                               "CURVE_RGB", "INVERT"}:
                # factors and settings are plain numbers
                sockets += [s for s in node.inputs if s.enabled and s.type in {"RGBA", "SHADER"}]
    return False


def contact_groups(names, trees, boxes):
    """Groups of objects whose surfaces cut or touch: [[count, first five names], ...], biggest first."""
    group = {name: {name} for name in names}
    for a, b in combinations(names, 2):
        gap = np.maximum(boxes[a][0] - boxes[b][1], boxes[b][0] - boxes[a][1]).max()
        if group[a] is not group[b] and gap <= 2e-5 and trees[a].overlap(trees[b]):
            group[a] |= group[b]
            for name in group[b]:
                group[name] = group[a]
    groups = {id(g): g for g in group.values()}.values()
    return sorted(([len(g), sorted(g)[:5]] for g in groups), key=lambda g: (-g[0], g[1]))


def copies(graph, visible):
    """Number of instanced copies of geometry."""
    count = 0
    for item in graph.object_instances:
        if item.is_instance and item.show_self and item.parent.name in visible:
            # Blender also lists the mesh of a curve or a text as an instance made by itself
            own = item.object.name == item.parent.name and item.parent.type != "MESH"
            count += item.object.type in {"MESH", "CURVE", "SURFACE", "FONT", "META"} and not own
    return count


def measure(bpy, exported, textured):
    """Every measure of the open scene; the keys that start with _ are for the warnings only."""
    from mathutils.bvhtree import BVHTree
    from uv_check import as_rendered, check, column, looked_at, used_slots, uv_map

    scene = bpy.context.scene
    as_rendered(scene)
    visible = {n for n in rendered(bpy.context.view_layer.layer_collection) if looked_at(scene.objects[n])}
    objects = [scene.objects[n] for n in sorted(visible)]
    objects = [o for o in objects if o.type in {"MESH", "CURVE", "SURFACE", "FONT"}]
    graph = bpy.context.evaluated_depsgraph_get()
    out = {"objects": len(objects), "triangles": 0, "coverage": check(objects)}
    static = {"triangles_per_object": {}, "mirrored": [], "winding": {}, "nonmanifold": {}, "unverified_color": []}
    empty, unassigned, open_edges, degenerate, crumbs = [], [], {}, {}, []
    world, trees, boxes = [], {}, {}
    for obj in objects:
        name, ready = obj.name, obj.evaluated_get(graph)
        mesh, turn = ready.to_mesh(), np.array(ready.matrix_world, float)
        mesh.calc_loop_triangles()
        local = column(mesh.vertices, "co", 3).astype(float)
        places = local @ turn[:3, :3].T + turn[:3, 3]
        corners = column(mesh.loop_triangles, "vertices", 3, np.int32)
        count = len(corners)
        out["triangles"] += count
        if obj.type == "MESH":
            static["triangles_per_object"][name] = count
        if np.linalg.det(turn[:3, :3]) <= 0:
            static["mirrored"].append(name)
        if not any(slot.material for slot in ready.material_slots):
            unassigned.append(name)

        # sides of the faces: the last corner of a face leads back to its first
        start = column(mesh.loops, "vertex_index", kind=np.int32)
        first, sides = (column(mesh.polygons, key, kind=np.int32) for key in ("loop_start", "loop_total"))
        end = np.roll(start, -1)
        end[first + sides - 1] = start[first]
        ids = corner_ids(local) if exported else np.arange(len(local))
        bad, turned = edge_faults(column(mesh.edges, "vertices", 2, np.int32),
                                  column(mesh.loops, "edge_index", kind=np.int32), start, end, ids)
        if bad:
            static["nonmanifold"][name] = bad
        if turned:
            static["winding"][name] = turned
        if not len(mesh.polygons):
            empty.append(name)
        elif obj.type == "MESH":
            flat = int((column(mesh.polygons, "area") < 1e-9).sum())
            if flat:
                degenerate[name] = flat
        if bad and obj.type == "MESH":
            open_edges[name] = bad
        for slot, material in used_slots(ready, mesh).items():
            if not colour_reaches(material):
                static["unverified_color"].append([name, slot])

        if len(places):
            boxes[name] = places.min(0), places.max(0)
        if count:
            world.append(places[corners])
            if not exported:
                trees[name] = BVHTree.FromPolygons(places.tolist(), corners.tolist(), epsilon=1e-5)
        uv = uv_map(mesh) if textured and obj.type == "MESH" and count >= 32 else None
        if uv is not None:
            loops = column(mesh.loop_triangles, "loops", 3, np.int32)
            if lonely_share(corner_ids(local)[corners], uv[loops]) >= .5:
                crumbs.append(name)
        ready.to_mesh_clear()

    low = np.min([b[0] for b in boxes.values()], axis=0) if boxes else np.zeros(3)
    high = np.max([b[1] for b in boxes.values()], axis=0) if boxes else np.zeros(3)
    static["extent"] = [round(float(v), 6) for v in high - low]
    meshes = [o for o in objects if o.type == "MESH"]
    out |= {"static": static, "_crumbs": crumbs}
    if exported:
        pictures = [i for i in bpy.data.images if i.source not in {"GENERATED", "VIEWER"}]
        return out | {"uv_min": min((len(o.data.uv_layers) for o in meshes), default=0),
                      "images": [{"name": i.name, "size": list(i.size), "packed": bool(i.packed_file)}
                                 for i in pictures]}
    out |= {"unassigned": unassigned, "empty": empty, "open_edges": open_edges, "degenerate": degenerate,
            "components": contact_groups(list(trees), trees, boxes),
            "instances_to_review": copies(graph, visible),
            "live_modifiers": [o.name for o in objects if any(m.show_render for m in o.modifiers)]}
    if textured:
        out["coplanar"] = coplanar_pairs(np.concatenate(world)) if world else 0
    return out


def preview(bpy, file):
    """One picture from the camera of the scene, 640 wide."""
    scene, render = bpy.context.scene, bpy.context.scene.render
    if not scene.camera:
        raise Stop("--render needs a camera in the scene")
    render.resolution_x, render.resolution_y = 640, max(1, round(640 * render.resolution_y / render.resolution_x))
    render.resolution_percentage, render.use_border, render.filepath = 100, False, str(file)
    if hasattr(render.image_settings, "media_type"):
        render.image_settings.media_type = "IMAGE"
    render.image_settings.file_format = "PNG"
    scene.eevee.taa_render_samples = 16
    if hasattr(scene, "cycles"):
        scene.cycles.samples = 16
    bpy.ops.render.render(write_still=True)
    if not file.is_file():
        raise Stop("the preview was not made")


def inside(job_file):
    """What Blender runs: reads the job, writes its result beside it."""
    import bpy
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    job_file = Path(job_file)
    job = json.loads(job_file.read_text("utf-8"))
    try:
        if job["kind"] == "geometry":
            files = outside_files(bpy, job["home"])
            result = measure(bpy, False, job["textured"]) | {"_outside": files}
            if not result["triangles"]:
                raise Stop("the model has no triangle to render")
            if job["render"]:
                preview(bpy, job_file.parent / "preview.png")
        else:
            bpy.ops.wm.read_factory_settings(use_empty=True)
            if job["kind"] == "glb":
                bpy.ops.import_scene.gltf(filepath=job["file"])
            else:
                bpy.ops.wm.fbx_import(filepath=job["file"])
            result = measure(bpy, True, job["textured"])
    except Stop as stop:
        result = {"_stop": str(stop)}
    job_file.write_text(json.dumps(result), "utf-8")


# ---- outside Blender

def find_blender():
    """Blender on the PATH, else the newest one installed in the usual place, else None."""
    def version(path):
        return [int(n) for n in re.findall(r"\d+", path.parent.name)]
    installed = sorted(Path("C:/Program Files/Blender Foundation").glob("*/blender.exe"), key=version)
    mac = Path("/Applications/Blender.app/Contents/MacOS/Blender")
    return shutil.which("blender") or next((str(p) for p in [*installed[::-1], mac] if p.is_file()), None)


def run_blender(args, kind, file):
    """One start of Blender on one copied file; its text goes to <kind>.log."""
    job_file, log = args.folder / f"{kind}.json", args.folder / f"{kind}.log"
    job_file.write_text(json.dumps({"kind": kind, "file": str(file), "home": str(args.model.parent),
                                    "textured": args.textured, "render": args.render}), "utf-8")
    command = [args.blender, "-b", "--factory-startup", "--disable-autoexec", "-t", "4", "--python-exit-code", "1",
               *([str(file)] if kind == "geometry" else []), "-P", str(Path(__file__).resolve()), "--", str(job_file)]
    with open(log, "wb") as text:
        code = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=text, stderr=subprocess.STDOUT,
                              env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}).returncode
    result = json.loads(job_file.read_text("utf-8"))
    job_file.unlink()
    if "_stop" in result:
        sys.exit(f"verify.py: {result['_stop']}")
    if code or "triangles" not in result:
        sys.exit(f"verify.py: Blender failed on {file.name}, read {log}")
    return result


def warn(args, limit, parts):
    """The list of warnings. parts: {"geometry": measures, "glb": ..., "fbx": ...}"""
    model, lines = parts["geometry"], []

    def say(wrong, text):
        if wrong:
            lines.append(text)

    say(model["_outside"], "geometry: files outside the .blend, not packed: " + ", ".join(model["_outside"]))
    say(model["unassigned"], "geometry: objects without a material")
    say(model["empty"], "geometry: objects without a face")
    say(model["open_edges"], "geometry: open edges or edges with more than two faces")
    say(model["degenerate"], "geometry: faces without area")
    say(len(model["components"]) > 1, GROUPS)
    say(args.textured and model.get("coplanar"), "geometry: faces that cover each other in one plane, they flicker")
    for kind, part in parts.items():
        static, cover = part["static"], part["coverage"]
        each = static["triangles_per_object"]
        say(limit and part["triangles"] > limit, f"{kind}: more than {limit} triangles")
        if kind != "geometry":
            say(not part["triangles"], f"{kind}: no triangle")
            say(part["objects"] != model["objects"], f"{kind}: not the same number of objects as the model")
            say(part["triangles"] != model["triangles"], f"{kind}: not the same number of triangles as the model")
            say(any(not i["packed"] or min(i["size"]) < 1 for i in part["images"]),
                f"{kind}: a picture is not in the file, or is empty")
            say(args.textured and part["uv_min"] < 1, f"{kind}: a mesh without a UV map")
            say(args.textured and not part["images"], f"{kind}: no picture in the file")
        say(args.textured and cover["no_uv"], f"{kind}: meshes without UVs")
        say((args.textured or args.game) and cover["multiple_uv"], f"{kind}: more than one UV map on a mesh")
        say((args.textured or args.game) and cover["nonfinite"], f"{kind}: UVs that are not numbers")
        say((args.textured or args.game) and cover["outside"], f"{kind}: UVs outside 0 to 1")
        say(args.textured and cover["flat"], f"{kind}: triangles without surface in the UV map")
        say(args.textured and cover["no_map"], f"{kind}: materials without a picture")
        say(args.textured and cover["unpacked"], f"{kind}: pictures of materials not packed, or empty")
        if not args.game:
            continue
        say(args.textured and static["unverified_color"], f"{kind}: no packed picture feeds the colour of a material")
        say(static["mirrored"], f"{kind}: mirrored or flat scale on an object")
        say(static["winding"], f"{kind}: faces turned the wrong way")
        say(static["nonmanifold"], f"{kind}: meshes that are not closed")
        say(any(count > MOST for count in each.values()), f"{kind}: a mesh over {MOST} triangles")
        say(not each, f"{kind}: no mesh")
        say(args.category in {"rigid", "layered"} and len(each) != 1, f"{kind}: a worn accessory must be one mesh")
        say(part["triangles"] != sum(each.values()), f"{kind}: a curve or a text is not turned into a mesh")
        say(any(abs(a - b) > max(1e-3 * b, 1e-5) for a, b in zip(static["extent"], model["static"]["extent"])),
            f"{kind}: size or axes changed from the model")
    say(args.game and model["instances_to_review"], "geometry: instances left, make them real")
    say(args.game and model["live_modifiers"], "geometry: modifiers not applied")
    return lines


def command_line():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("model", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--glb", type=Path)
    parser.add_argument("--fbx", type=Path)
    parser.add_argument("--blender", default=None)
    parser.add_argument("--max-tris", type=int)
    parser.add_argument("--category", choices=("general", "rigid", "layered"))
    for flag in ("--textured", "--game", "--strict", "--render"):
        parser.add_argument(flag, action="store_true")
    args = parser.parse_args()
    for file, ending in ((args.model, ".blend"), (args.glb, ".glb"), (args.fbx, ".fbx")):
        if file and (file.suffix.lower() != ending or not file.is_file()):
            parser.error(f"{file} is not an existing {ending} file")
    if args.folder.exists():
        parser.error(f"{args.folder} exists, give a new name")
    if args.max_tris is not None and args.max_tris < 1:
        parser.error("--max-tris must be 1 or more")
    if args.category and not args.game:
        parser.error("--category goes with --game")
    args.blender = shutil.which(args.blender) if args.blender else find_blender()
    if not args.blender:
        parser.error("Blender not found, give its program with --blender")
    args.model, args.folder = args.model.resolve(), args.folder.resolve()
    return args


def main():
    args = command_line()
    limit = args.max_tris
    if args.game:
        limit = min(limit or MOST, MOST_WORN if args.category in {"rigid", "layered"} else MOST)
    args.folder.mkdir(parents=True)
    report, parts = {}, {}
    for kind, file in (("geometry", args.model), ("glb", args.glb), ("fbx", args.fbx)):
        if file:
            copy = Path(shutil.copyfile(file, args.folder / file.name))
            report["sha256" if kind == "geometry" else f"{kind}_sha256"] = hashlib.sha256(copy.read_bytes()).hexdigest()
            parts[kind] = run_blender(args, kind, copy)
    report |= {"budget": {"whole_asset": limit}, "warnings": warn(args, limit, parts),
               "art_review": [f"{kind}: {name}: most triangles are alone in the UV map, painting will show seams"
                              for kind, part in parts.items() for name in part["_crumbs"]]}
    for kind, part in parts.items():
        report[kind] = {key: value for key, value in part.items() if key[0] != "_"}
    file = args.folder / "report.json"
    file.write_text(json.dumps(report, ensure_ascii=False, indent=1), "utf-8")
    print(file, *report["warnings"], *report["art_review"], sep="\n")
    return 2 if args.strict and report["warnings"] else 0


if __name__ == "__main__":
    if "bpy" in sys.modules:
        inside(sys.argv[-1])
    else:
        sys.exit(main())
