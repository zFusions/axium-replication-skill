"""Counts what is wrong with the UVs and the pictures of a textured model. Runs inside Blender.

    blender -b model.blend --python-exit-code 1 -P uv_check.py
    blender -b --python-exit-code 1 -P uv_check.py -- model.glb

Prints UV_CHECK= and the counts of the scene as JSON, then one line per mesh that has a count above 0:
no_uv, multiple_uv (meshes), nonfinite, flat, outside (triangles), no_map (used material slots without a
picture), unpacked (pictures not packed in the file, or empty). Nothing is saved.
"""
import json
import sys

import bpy
import numpy as np

COUNTS = ("no_uv", "multiple_uv", "nonfinite", "flat", "outside", "no_map", "unpacked")


def column(items, name, width=1, kind=np.float32):
    """One attribute of a whole Blender collection, as an array."""
    values = np.empty(len(items) * width, kind)
    items.foreach_get(name, values)
    return values.reshape(-1, width) if width > 1 else values


def looked_at(obj):
    return not obj.hide_render and not obj.get("studio_only")


def as_rendered(scene):
    """Sets the open file, never saved, so that the evaluated objects are those of a render."""
    for obj in scene.objects:
        if not obj.hide_render:
            obj.hide_viewport = False
        for modifier in obj.modifiers:
            modifier.show_viewport = modifier.show_render
            if modifier.type in {"SUBSURF", "MULTIRES"}:
                modifier.levels = modifier.render_levels


def uv_map(mesh):
    """The UVs of each corner (corners, 2): the map active for render, else the active one; None without."""
    layer = next((uv for uv in mesh.uv_layers if uv.active_render), mesh.uv_layers.active)
    return layer and column(layer.uv, "vector", 2).astype(float)


def used_slots(obj, mesh):
    """{slot number: material or None} for the slots that a face uses."""
    numbers = np.unique(column(mesh.polygons, "material_index", kind=np.int32)).tolist()
    return {n: obj.material_slots[n].material if n < len(obj.material_slots) else None for n in numbers}


def check(objs):
    """The seven counts, over the meshes of objs that are rendered and not studio_only."""
    total = dict.fromkeys(COUNTS, 0)
    for obj in objs:
        if obj.type != "MESH" or not looked_at(obj):
            continue
        mesh = obj.data
        total["multiple_uv"] += len(mesh.uv_layers) > 1
        uv = uv_map(mesh)
        if uv is None:
            total["no_uv"] += 1
        else:
            mesh.calc_loop_triangles()
            corners = uv[column(mesh.loop_triangles, "loops", 3, np.int32).reshape(-1, 3)]
            finite = np.isfinite(corners).all((1, 2))
            corners = corners[finite]
            (ax, ay), (bx, by) = (corners[:, 1] - corners[:, 0]).T, (corners[:, 2] - corners[:, 0]).T
            total["nonfinite"] += int((~finite).sum())
            total["flat"] += int((abs(ax * by - ay * bx) < 1e-12).sum())
            total["outside"] += int(((corners < -1e-6) | (corners > 1 + 1e-6)).any((1, 2)).sum())
        for material in used_slots(obj, mesh).values():
            nodes = material.node_tree.nodes if material and material.node_tree else ()
            pictures = [n.image for n in nodes if n.type == "TEX_IMAGE" and n.image]
            total["no_map"] += not pictures
            total["unpacked"] += sum(not p.packed_file or min(p.size) < 1 for p in pictures)
    return total


def main():
    given = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if given:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=given[0])
    objects = sorted(bpy.context.scene.objects, key=lambda o: o.name)
    print("UV_CHECK=" + json.dumps(check(objects)))
    for obj in objects:
        wrong = {name: count for name, count in check([obj]).items() if count}
        if wrong:
            print(obj.name, json.dumps(wrong))


if __name__ == "__main__":
    main()
