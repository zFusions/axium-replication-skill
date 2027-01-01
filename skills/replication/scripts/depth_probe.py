"""What is behind a pixel, and how deep, in a straight (orthographic) camera. Runs inside Blender.

    blender -b model.blend --python-exit-code 1 -P depth_probe.py -- marks.json depths.json

    {"views": [{"camera": "Front", "size": [800, 600],
                "marks": {"nose": [412, 233], "cheek": [380, 250]}, "pairs": [["nose", "cheek"]]}]}

- camera: name of an orthographic camera of the scene. size: the picture the pixels were read on, not
  cropped, with the proportions of the render. marks: [u, v] from the top left corner. pairs: optional.

depths.json is never overwritten. For each camera: first_hit_per_object, the objects met behind each mark,
nearest first, with their depth from the camera plane; depth_delta, for each pair, how much deeper the second
mark is than the first, null when one of them meets nothing.
"""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bpy
import numpy as np

from uv_check import as_rendered, column, looked_at


def triangles(scene):
    """{object name: world corners (triangles, 3, 3)} of the rendered meshes."""
    as_rendered(scene)
    graph, found = bpy.context.evaluated_depsgraph_get(), {}
    for obj in scene.objects:
        if obj.type != "MESH" or not looked_at(obj):
            continue
        ready = obj.evaluated_get(graph)
        mesh = ready.to_mesh()
        mesh.calc_loop_triangles()
        if len(mesh.loop_triangles):
            turn = np.array(ready.matrix_world)
            places = column(mesh.vertices, "co", 3) @ turn[:3, :3].T + turn[:3, 3]
            found[obj.name] = places[column(mesh.loop_triangles, "vertices", 3, np.int32)]
        ready.to_mesh_clear()
    return found


def first_hit(corners, x, y, near, far):
    """Depth of the nearest triangle over (x, y), or None. corners: x, y and depth in the camera frame."""
    a, b, c = corners[:, 0], corners[:, 1], corners[:, 2]
    area = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    with np.errstate(divide="ignore", invalid="ignore"):  # a triangle seen by its edge has no area
        wb = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (y - a[:, 1]) * (c[:, 0] - a[:, 0])) / area
        wc = ((b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (b[:, 1] - a[:, 1]) * (x - a[:, 0])) / area
        depth = a[:, 2] + wb * (b[:, 2] - a[:, 2]) + wc * (c[:, 2] - a[:, 2])
        # a little slack, or a ray could slip between two triangles that share a side
        over = (wb >= -1e-9) & (wc >= -1e-9) & (wb + wc <= 1 + 1e-9) & (depth >= near) & (depth <= far)
    return float(depth[over].min()) if over.any() else None


def probe(view, scene, objects):
    """The entry of one camera in the report."""
    camera = scene.objects.get(view["camera"])
    where = f"camera {view['camera']!r}"
    if camera is None or camera.type != "CAMERA":
        raise ValueError(f"{where} is not in the scene")
    if camera.data.type != "ORTHO":
        raise ValueError(f"{where} is not orthographic")
    render, (width, height) = scene.render, view["size"]
    if render.pixel_aspect_x != render.pixel_aspect_y:
        raise ValueError("the pixels of the render are not square")
    if not (type(width) is type(height) is int and min(width, height) > 0
            and abs(width / height * render.resolution_y / render.resolution_x - 1) <= 1e-5):
        raise ValueError(f"{where}: size {view['size']} does not have the proportions of the render, "
                         f"{render.resolution_x} x {render.resolution_y}")
    marks, pairs = view["marks"], view.get("pairs", [])
    for name, place in marks.items():
        if not (len(place) == 2 and all(type(v) in (int, float) for v in place)
                and 0 <= place[0] < width and 0 <= place[1] < height):
            raise ValueError(f"{where}: mark {name!r} {place} is outside the picture")
    for pair in pairs:
        if len(pair) != 2 or not set(pair) <= set(marks):
            raise ValueError(f"{where}: pair {pair} must name two of the marks")

    ready = camera.evaluated_get(bpy.context.evaluated_depsgraph_get())
    place, turn, _ = ready.matrix_world.decompose()
    turn, lens = np.array(turn.to_matrix()), ready.data
    frame = np.array(lens.view_frame(scene=scene), float)
    (left, bottom), (right, top) = frame[:, :2].min(0), frame[:, :2].max(0)
    # seen from the camera, x right, y up and depth ahead, every ray is straight along the depth
    seen = {name: (corners - np.array(place)) @ turn * (1, 1, -1) for name, corners in objects.items()}
    hits = {}
    for name, (u, v) in marks.items():
        x = left + (u + .5) / width * (right - left)
        y = top - (v + .5) / height * (top - bottom)
        met = [(first_hit(corners, x, y, lens.clip_start, lens.clip_end), mesh) for mesh, corners in seen.items()]
        hits[name] = sorted((depth, mesh) for depth, mesh in met if depth is not None)
    return {"first_hit_per_object": {name: [{"mesh": mesh, "depth": round(depth, 5)} for depth, mesh in met]
                                     for name, met in hits.items()},
            "depth_delta": {f"{a} -> {b}": round(hits[b][0][0] - hits[a][0][0], 5) if hits[a] and hits[b] else None
                            for a, b in pairs}}


def main():
    given = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(given) != 2:
        sys.exit(__doc__)
    source, out = map(Path, given)
    if out.exists():
        sys.exit(f"depth_probe.py: {out} exists, give a new name")
    try:
        views = json.loads(source.read_text("utf-8-sig"))["views"]
        names = [view["camera"] for view in views]
        if not names or len(set(names)) < len(names):
            raise ValueError("views must hold one entry or more, each with its own camera")
        objects = triangles(bpy.context.scene)
        report = {view["camera"]: probe(view, bpy.context.scene, objects) for view in views}
    except KeyError as error:
        sys.exit(f"depth_probe.py: a view lacks the key {error}")
    except (ValueError, TypeError, AttributeError, OSError) as error:
        sys.exit(f"depth_probe.py: {error}")
    with open(out, "x", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=1)
    print(f"depth_probe.py: {sum(len(view['marks']) for view in views)} mark(s) written to {out.name}")


if __name__ == "__main__":
    main()
