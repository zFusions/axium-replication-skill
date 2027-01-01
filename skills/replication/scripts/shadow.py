"""Find the sun from the shadow the model throws on flat ground. The ground shadow is a second view of the shape.
1. blender -b model.blend -P shadow.py -- geo.npz [skip-prefix ...]     writes the visible meshes in world units
2. python shadow.py geo.npz camera.json shadow.png valid.png out.json [--floor 0]
shadow.png: white where the reference ground is in shadow. valid.png: white where the ground can be judged (no subject, no glow, no other shadow). Both at reference size.
A real capture with glows on the ground gave 55 % with the right sun, found within 1.5 degrees. Read the red and blue picture (out_match.png), not only the number.
A wide low subject (car, bed, turtle) hides most of its shadow: many suns fit, one such trial gave 75 degrees with 91 % shared where the truth was 49. A thin upright thing in the picture (post, leg, aerial) decides: its foot, the end of its shadow, its height give the sun; it had given 49.4. out_cast.png: the whole shadow of the model, for light_match.py --cast.
Self-test: python shadow.py. Exit 2 when model and reference share less than 50 % of the shadow: look for a missing, extra or misplaced part before blaming the sun."""
import sys; sys.dont_write_bytecode = True
import json, sys
import numpy as np

def cast(V, T, cam, az, el, floor=0.):
    """Shadow image. az: degrees from +Y towards +X, el: height above the ground, both towards the sun."""
    from PIL import Image, ImageDraw
    from camera import project
    a, e = np.radians([az, el]); d = np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)]); P = V - d * ((V[:, 2:] - floor) / d[2]); q, z = project(cam, P); im = Image.new("1", tuple(cam["size"])); D = ImageDraw.Draw(im)
    for t in T[(z[T] > 1e-6).all(1)]: D.polygon([tuple(p) for p in q[t] - .5], fill=1)
    return np.asarray(im)

def light(V, T, n=20000):
    """Fewer triangles with the same outline: points gathered in small cells. The search needs no more."""
    k = 300
    while len(T) > n and k > 40: c = np.floor((V - V.min(0)) / (np.ptp(V, 0).max() / k)); _, i, j = np.unique(c, axis=0, return_index=True, return_inverse=True); t = np.sort(j.ravel()[T], 1); t = np.unique(t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2])], axis=0); k = k * 3 // 4; V, T = V[i], t
    return V, T
def fit(V, T, cam, dark, valid, floor=0.):
    dark = dark & valid; full = V, T; V, T = light(V, T)
    def score(a, e, m=None): s = cast(*(m or (V, T)), cam, a, e, floor) & valid; return (s & dark).sum() / max(1, (s | dark).sum())
    s, a, e = max((score(a, e), a, e) for a in range(0, 360, 15) for e in (15, 30, 45, 60, 75)); step = 7.
    while step > .2:
        better = max((score(x, y), x, y) for x, y in ((a + step, e), (a - step, e), (a, min(e + step, 89)), (a, max(e - step, 4))))
        if better[0] > s: s, a, e = better
        else: step /= 2
    s = score(a, e, full); return dict(azimuth=round(a % 360, 1), elevation=round(e, 1), shared=round(float(s), 3), towards_sun=[float(np.sin(np.radians(a)) * np.cos(np.radians(e))), float(np.cos(np.radians(a)) * np.cos(np.radians(e))), float(np.sin(np.radians(e)))])

def test():
    from camera import basis
    V = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (0, 6)] + [[-3, 0, 1], [-1, 0, 4], [-6, 0, 5.]], float); T = np.array([[a, b, c] for a in range(8) for b in range(a) for c in range(b)] + [[8, 9, 10]])
    cam = dict(size=[400, 400], focal_px=500., center=[200, 90], R=basis(0, 0, 0), eye=[0, -30, 8]); r = fit(V, T, cam, cast(V, T, cam, 72, 52), np.ones((400, 400), bool))
    assert abs(r["azimuth"] - 72) < 2 and abs(r["elevation"] - 52) < 2 and r["shared"] > .95, r
    assert fit(V, T[:-1], cam, cast(V, T, cam, 72, 52), np.ones((400, 400), bool))["shared"] < .95      # a missing part shows
    g = np.array([[x, y] for x in range(151) for y in range(151)], float) / 50; i = np.array([[a * 151 + b, a * 151 + b + 1, a * 151 + b + 151] for a in range(150) for b in range(150)]); v, t = light(np.c_[g, g[:, 0] + 1], i); assert len(t) <= 20000 and np.allclose(np.ptp(v, 0), np.ptp(np.c_[g, g[:, 0] + 1], 0), atol=.05)
    print("shadow.py OK")

def dump(args):
    import bpy
    V, T, N, n = [], [], [], 0; dg = bpy.context.evaluated_depsgraph_get()
    for o in bpy.context.scene.objects:
        if o.type != "MESH" or o.hide_render or any(o.name.startswith(p) for p in args[1:]): continue
        m = o.evaluated_get(dg).to_mesh(); m.calc_loop_triangles(); V += [tuple(o.matrix_world @ v.co) for v in m.vertices]; T += [[n + i for i in t.vertices] for t in m.loop_triangles]; N += [o.name] * len(m.loop_triangles); n = len(V)
    np.savez(args[0], V=np.array(V), T=np.array(T), G=np.array(N)); print("geometry", len(T), "triangles", sorted(set(N))[:60])

if __name__ == "__main__":
    if "--" in sys.argv and "bpy" in sys.modules: dump(sys.argv[sys.argv.index("--") + 1:])
    elif len(sys.argv) == 1: test()
    else:
        from PIL import Image
        a = sys.argv[1:]; floor = float(a[a.index("--floor") + 1]) if "--floor" in a else 0.; z = np.load(a[0]); cam = json.load(open(a[1])); D, M = (np.asarray(Image.open(f).convert("L")) > 127 for f in a[2:4])
        if D.shape != (cam["size"][1], cam["size"][0]) or M.shape != D.shape: sys.exit("masks must have the size of the reference")
        r = fit(z["V"], z["T"], cam, D, M, floor); json.dump(r, open(a[4], "w"), indent=1); print(r); s = cast(z["V"], z["T"], cam, r["azimuth"], r["elevation"], floor); Image.fromarray(s).save(a[4].rsplit(".", 1)[0] + "_cast.png"); s = s & M
        o = np.full((*D.shape, 3), 255, "u1"); o[D & M & s] = 150; o[D & M & ~s] = (225, 0, 0); o[s & ~D] = (0, 60, 255); o[~M] = 225; Image.fromarray(o).save(a[4].rsplit(".", 1)[0] + "_match.png"); print("red: shadow missing from the model, blue: shadow in excess"); sys.exit(0 if r["shared"] >= .5 else 2)
