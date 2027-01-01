"""Where is the lamp? A highlight on a shiny part points at it: the ray from the camera bounces on the known surface and goes to the light. Several highlights of ONE lamp give its place, the corners of a highlight give its size.
blender -b --factory-startup --python-exit-code 1 -P highlight.py -- model.glb camera.json highlights.json out.json
highlights.json: {"Key": {"centers": [[512.5, 300.5], [640.5, 410.5]], "corners": [[505,296],[522,296],[522,306],[505,306]]}, "Window": {"centers": [[300.5, 220.5]]}}
centers: middle of the highlights of that lamp, in reference pixels, on different parts or on a curved one. corners, optional: the four corners of ONE highlight on a flat or gently curved shiny part, in order round it.
out.json: per lamp "at" and "gap" (how far the rays pass from each other, in model units: over a third of the distance means two different lamps, or a wrong surface). Rays nearly parallel, or one highlight only: "direction" alone is sure, the distance is a guess marked as such.
Needs the camera solved and the shape right: a wrong bevel sends the ray elsewhere. Copy at, size and aim into "lights" of scene.json, then light.py gives the strength. Self-test: python highlight.py"""
import sys; sys.dont_write_bytecode = True
import json, os, sys
import numpy as np
unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)

def meet(P, D):
    """Point nearest to all the lines, its mean distance to them, and how well the lines fix it (0: parallel)."""
    A = np.eye(3) - D[:, :, None] * D[:, None]; M = A.sum(0); x = np.linalg.lstsq(M, np.einsum("nij,nj->i", A, P), rcond=None)[0]; return x, float(np.linalg.norm(np.einsum("nij,nj->ni", A, x - P), axis=1).mean()), float(np.linalg.eigvalsh(M)[0] / len(P))

def lamp(P, D, size):
    """P, D: bounce points and directions. size: largest dimension of the model."""
    mid, way = P.mean(0), unit(D.mean(0)); far = 3 * size
    if len(P) > 1:
        x, gap, sure = meet(P, D); d = float((x - mid) @ way)
        if sure > 2e-3 and d > 0: return dict(at=x.round(4).tolist(), direction=way.round(4).tolist(), gap=round(gap, 4), distance=round(d, 3), sure="place" if gap < d / 3 else "NO: the rays do not meet, two lamps or a wrong surface")
    return dict(at=(mid + far * way).round(4).tolist(), direction=way.round(4).tolist(), gap=None, distance=round(far, 3), sure="direction only, the distance is a guess: judge it by the softness of the shadow")

def test():
    rng = np.random.default_rng(2); L = np.array([2., -3, 4]); P = rng.uniform(-.5, .5, (5, 3)); D = unit(L - P) + rng.normal(0, .004, (5, 3)); r = lamp(P, unit(D), 1); assert np.linalg.norm(np.array(r["at"]) - L) < .5 and r["sure"] == "place", r
    assert "direction" in lamp(P[:1], unit(D[:1]), 1)["sure"]; assert "NO" in lamp(np.array([[0., 0, 0], [1, 0, 0]]), unit(np.array([[.5, .9, 1], [-.5, -.9, 1]])), 1)["sure"]
    print("highlight.py OK")

if __name__ == "__main__":
    if "--" not in sys.argv: test(); sys.exit()
    import bpy
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import camera
    from mathutils import Vector
    glb, cam, src, out = map(os.path.abspath, sys.argv[sys.argv.index("--") + 1:][:4]); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb); S = bpy.context.scene; camera.apply(S, cam); bpy.context.view_layer.update(); G = bpy.context.evaluated_depsgraph_get(); C = S.camera; W, H = S.render.resolution_x, S.render.resolution_y; F = [C.matrix_world @ v for v in C.data.view_frame(scene=S)]; o = C.matrix_world.translation; tr, br, bl, tl = F
    def bounce(u, v):
        q = tl + (tr - tl) * (u / W) + (bl - tl) * (v / H); d = (q - o).normalized(); ok, p, n, i, ob, _ = S.ray_cast(G, o, d)
        if not ok: sys.exit(f"pixel {u},{v}: the model is not there, check the camera or the shape")
        e = ob.evaluated_get(G).data; f = e.polygons[i]
        if f.use_smooth and e.corner_normals:      # the shaded normal, not the one of the flat face
            from mathutils.interpolate import poly_3d_calc
            c = ob.matrix_world.inverted() @ p; k = poly_3d_calc([e.vertices[j].co for j in f.vertices], c); n = (ob.matrix_world.to_3x3() @ sum((e.corner_normals[l].vector * w for l, w in zip(f.loop_indices, k)), Vector())).normalized()
        if n.dot(d) > 0: n = -n
        return p, d - 2 * d.dot(n) * n, ob.name
    B = [ob.matrix_world @ Vector(c) for ob in S.objects if ob.type == "MESH" for c in ob.bound_box]; size = max(max(p[i] for p in B) - min(p[i] for p in B) for i in range(3)); R = {}
    for name, h in json.load(open(src, encoding="utf8")).items():
        b = [bounce(*p) for p in h["centers"]]; r = lamp(np.array([p[:] for p, _, _ in b]), np.array([d[:] for _, d, _ in b]), size); r["on"] = [n for _, _, n in b]
        if len(h.get("corners", [])) == 4:      # cut the four corner rays with the plane of the lamp, facing the model
            at, n = np.array(r["at"]), np.array(r["direction"]); c = []
            for p in h["corners"]: q, d, _ = bounce(*p); q, d = np.array(q[:]), np.array(d[:]); c.append(q + d * ((at - q) @ n) / (d @ n))
            c = np.array(c); L = np.linalg.norm(c - np.roll(c, -1, 0), axis=1); r["size"] = [round(float(L[0] + L[2]) / 2, 3), round(float(L[1] + L[3]) / 2, 3)]; r["corners_at"] = c.round(3).tolist()
        r["aim"] = np.mean([p[:] for p, _, _ in b], 0).round(4).tolist(); R[name] = r; print(name, r["sure"], r["at"], "size", r.get("size"))
    json.dump(R, open(out, "w"), indent=1)
