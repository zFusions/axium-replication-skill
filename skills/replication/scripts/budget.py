"""Lighter copy of a finished model, part by part, for a game: every part stays an object, with its name, parent, pivot, materials. The master is not touched.
blender -b --factory-startup --python-exit-code 1 -P budget.py -- model.glb roblox.glb [max=16000] [total=19500] [at=Glass:3000,Body:16500] [drop=Lantern] [only=Lantern] [report.json]
A part already under max is left alone: it was built at its final weight, crushing it bends spokes and thin rims.
max: triangles of the largest part. Roblox refuses a mesh over 20,000 (create.roblox.com/docs/art/modeling/specifications, read 2026-12-28); it says nothing about the sum, this skill does: the whole model under 20,000. total (19500 when nothing is given): the parts over max shrink further, by the same share, until the sum fits.
Only the triangles go: the direction of the light on the surface is copied from the master, so the reflections stay smooth. Report: triangles before and after, and the largest gap to the master in thousandths of the model.
at: a weight of its own for parts whose name starts so, the longest name wins. Give the most to what reflects and faces the camera, the least to flat glass and hidden undersides.
drop, only: parts whose name starts so (several: Wheel,Tub), taken out or kept alone (what was left out, for "setting" of scene.py).
Then render roblox.glb with scene.py and look at it beside the master. Self-test: no argument."""
import sys; sys.dont_write_bytecode = True
import bpy, bmesh, json, math, os, sys
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
count = lambda me: sum(len(p.vertices) - 2 for p in me.polygons)

def shine(old, me):
    """Direction of the light copied from the master, corner by corner, only from a face turned the same way: at the rim of a thin panel the nearest face is often the edge of the sheet, and the panel gets streaks."""
    old.calc_loop_triangles(); L = old.loop_triangles; co = [v.co.copy() for v in old.vertices]; cn = [n.vector.copy() for n in old.corner_normals]; T = BVHTree.FromPolygons(co, [t.vertices[:] for t in L]); out = [None] * len(me.loops)
    for p in me.polygons:
        p.use_smooth = True
        for l in p.loop_indices:
            q = me.vertices[me.loops[l].vertex_index].co; hit = T.find_nearest(q)
            if hit[0] is None or hit[1].dot(p.normal) < .7: near = [h for h in T.find_nearest_range(q, hit[3] + .15 * math.sqrt(p.area) + 1e-6) if h[1].dot(p.normal) > .7] if hit[0] is not None else []; hit = min(near, key=lambda h: h[3], default=None)
            if hit is None: out[l] = p.normal.copy(); continue
            t = L[hit[2]]; w = poly_3d_calc([co[i] for i in t.vertices], hit[0]); n = sum((cn[i] * a for i, a in zip(t.loops, w)), p.normal * 0); out[l] = n.normalized() if n.length > 1e-6 and n.dot(p.normal) > 0 else p.normal.copy()
    me.normals_split_custom_set(out)

def lighter(o, n):
    """Object o brought under n triangles. Returns the largest gap to what it was, in world units."""
    old = o.data.copy(); b = bmesh.new(); b.from_mesh(o.data); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-6); start = o.data.copy(); b.to_mesh(start); b.free()
    if start.has_custom_normals: start.attributes.remove(start.attributes["custom_normal"])
    start.set_sharp_from_angle(angle=math.radians(40)); ask = n
    for _ in range(6):
        o.data = start; m = o.modifiers.new("less", "DECIMATE"); m.ratio = min(1, ask / count(start)); m.use_collapse_triangulate = True; bpy.context.view_layer.update(); D = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(D), preserve_all_data_layers=True, depsgraph=D); o.modifiers.clear()
        if count(me) <= n: break
        ask = ask * .97 * n / count(me)
    me.name = old.name + "_light"; shine(old, me); o.data = me; T = BVHTree.FromPolygons([v.co[:] for v in me.vertices], [p.vertices[:] for p in me.polygons]); v = old.vertices; gap = max(T.find_nearest(v[i].co)[3] for i in range(0, len(v), max(1, len(v) // 3000))) * max(o.matrix_world.to_scale()); return gap

def work(top=16000, total=0, drop=None, only=None, at=None):
    S = bpy.context.scene; O = [o for o in S.objects if o.type == "MESH"]; place = {o: o.matrix_world.copy() for o in S.objects}; gone = [o for o in O if drop and o.name.startswith(drop) or only and not o.name.startswith(only)]; O = [o for o in O if o not in gone]
    for o in O:      # a part keeps its place when its parent goes
        if o.parent in gone: up = o.parent; o.parent = None if up.parent in gone else up.parent; o.matrix_parent_inverse.identity(); bpy.context.view_layer.update(); o.matrix_world = place[o]
    [bpy.data.objects.remove(o) for o in gone]; N = {o: count(o.data) for o in O}; fix = {o: max((p for p in at or {} if o.name.startswith(p)), key=len, default=None) for o in O}; want = {o: min(n, top, at[fix[o]] if fix[o] else top) for o, n in N.items()}; big = [o for o in O if N[o] > top and not fix[o]]; keep = dict(want)
    if total and sum(want.values()) > total:
        a, b = 0., 1.
        for _ in range(40): r = (a + b) / 2; s = sum(max(300, min(top, N[o] * r)) if o in big else keep[o] for o in O); a, b = (r, b) if s < total else (a, r)
        want = {o: int(max(300, min(top, N[o] * a))) if o in big else keep[o] for o in O}
        if sum(want.values()) > total * 1.02: print("TOTAL too small for", len(O), "parts")
    box = np.array([o.matrix_world @ v.co for o in O for v in list(o.data.vertices)[::7]]); size = float(np.ptp(box, 0).max()); R = {}
    for o in O: g = lighter(o, want[o]) if want[o] < N[o] else 0.; R[o.name] = dict(before=N[o], after=count(o.data), gap=round(1000 * g / size, 2), materials=len({p.material_index for p in o.data.polygons}))
    return R

def test():
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.mesh.primitive_uv_sphere_add(segments=100, ring_count=60); a = bpy.context.object; a.name = "Ball"; bpy.ops.object.shade_smooth(); bpy.ops.mesh.primitive_cube_add(location=(3, 0, 0)); b = bpy.context.object; b.name = "Lamp"; b.parent = a; bpy.ops.mesh.primitive_cube_add(location=(5, 1, 0)); c = bpy.context.object; c.name = "Cap"; c.parent = b; bpy.context.view_layer.update(); at = c.matrix_world.translation.copy(); n = count(a.data)
    r = work(4000, drop="Lamp"); assert n > 11000 and r["Ball"]["after"] <= 4000 and r["Ball"]["gap"] < 8 and "Lamp" not in r and r["Cap"]["after"] == 12, r; bpy.context.view_layer.update(); assert (c.matrix_world.translation - at).length < 1e-4 and c.parent == a; assert max((p.vector - a.data.vertices[a.data.loops[i].vertex_index].co.normalized()).length for i, p in enumerate(a.data.corner_normals)) < .06; r = work(3000, total=1500); assert sum(v["after"] for v in r.values()) <= 1530, r; r = work(3000, total=100); assert all(v["after"] == v["before"] for v in r.values()), r; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.mesh.primitive_grid_add(x_subdivisions=80, y_subdivisions=80); d = bpy.context.object
    for v in d.data.vertices: v.co.z = -.2 * v.co.x ** 2
    bpy.ops.object.shade_smooth(); m = d.modifiers.new("s", "SOLIDIFY"); m.thickness = .02; bpy.ops.object.modifier_apply(modifier="s"); d.data.set_sharp_from_angle(angle=.7); work(2000); assert min(d.data.corner_normals[l].vector.dot(p.normal) for p in d.data.polygons for l in p.loop_indices if p.area > 1e-4) > .9; bpy.ops.mesh.primitive_uv_sphere_add(segments=100, ring_count=60); bpy.context.object.name = "Bulb"; r = work(9000, at={"Bulb": 1500}); assert 1000 < r["Bulb"]["after"] <= 1500, r; print("budget.py OK")

if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not a: test(); sys.exit()
    k = dict(x.split("=", 1) for x in a[2:] if "=" in x); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.path.abspath(a[0])); R = work(int(k.get("max", 16000)), int(k.get("total", 19500)), *(tuple(k[x].split(",")) if x in k else None for x in ("drop", "only")), {p.split(":")[0]: int(p.split(":")[1]) for p in k["at"].split(",")} if "at" in k else None); [json.dump(R, open(x, "w"), indent=1) for x in a[2:] if x.endswith(".json")]; bpy.ops.export_scene.gltf(filepath=os.path.abspath(a[1]), export_format="GLB", export_animations=False)
    print("BUDGET", len(R), "parts", sum(v["before"] for v in R.values()), "->", sum(v["after"] for v in R.values()), "triangles, largest part", max(v["after"] for v in R.values()), "| largest gaps", sorted(((v["gap"], n) for n, v in R.items()), reverse=True)[:5]); m = [n for n, v in R.items() if v["materials"] > 1]; print("several materials, so several MeshParts in Roblox:", m[:12]) if m else None
