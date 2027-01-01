"""The halo of a lit part (eyes, crystal, rune), read from the picture: how strong at each distance. Never by eye: a halo too wide washes the whole face.
python glow_fit.py reference.png ids.png part-prefix [--ignore others.png] [--write scene.json]     ids.png and ids.json as written by scene.py or kit.py preview --ids
Prints the "glow" key of scene.json. The darkest surfaces at each distance hold the halo and almost nothing else, so they bound it; what the light really does to the skin around stays in the light layer.
The halo is an effect of the scene, not a lamp and not a piece: in the game, a soft round picture facing the camera (BillboardGui, LightInfluence 0), or a ParticleEmitter, or Bloom. Self-test: python glow_fit.py"""
import json, os, sys
import numpy as np

def fit(lin, lamp, body, far=90):
    """lin H x W x 3 linear, lamp the mask of the lit part, body where the halo is read. Returns colour, [[distance, strength], ...]."""
    from scipy.ndimage import distance_transform_edt, binary_erosion
    d = distance_transform_edt(~lamp); body = binary_erosion(body, iterations=2) & ~lamp; near = lin[body & (d > 2) & (d < 6)]; s = near.sum(1); c = np.median(near[s <= np.quantile(s, .2)], 0); c = c / max(c.max(), 1e-6); c = np.where(c < .1, 0, c); use = c > .2; at, b = [], []
    for r in list(range(2, 30, 3)) + list(range(30, far, 5)):
        m = body & (abs(d - r) < (1.5 if r < 30 else 2.5))
        if m.sum() > 40: at.append(r); b.append(min(1., float((np.quantile(lin[m][:, use], .03, axis=0) / c[use]).min())))
    if len(at) < 4: raise ValueError("almost no surface around the lit part: draw the halo by hand")
    b = np.minimum.accumulate(b); base = float(np.median(b[-3:])); a = np.clip((b - base) / (1 - base), 0, .95); n = next((i for i, v in enumerate(a) if v < .012), len(a) - 1)
    return c.round(3).tolist(), [[0, .95]] + [[int(r), round(float(v), 3)] for r, v in zip(at[:n], a)] + [[int(at[n]), 0]]

def test():
    y, x = np.mgrid[0:200, 0:200]; r = np.hypot(y - 100, x - 100); lamp = r < 8; rng = np.random.default_rng(0); base = np.where(((x // 9 + y // 9) % 3 == 0)[..., None], .01, rng.uniform(.2, .8, (23, 23, 3))[y // 9, x // 9]); c = np.array([1, .4, 0]); true = lambda d: .9 * np.exp(-d / 12); a = true(np.maximum(r - 8, 0))[..., None]
    g, f = fit(np.where(lamp[..., None], 1, base * (1 - a) + c * a), lamp, np.ones(lamp.shape, bool)); got = np.interp([5, 11, 20], *zip(*f)); assert abs(got - true(np.array([5, 11, 20]))).max() < .09, (f, got); assert abs(g[1] - .4) < .12 and f[-1][1] == 0, (g, f)
    print("glow_fit.py OK")

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: test(); sys.exit()
    from PIL import Image
    im = Image.open(a[0]).convert("RGB"); v = np.asarray(im) / 255.; i = np.asarray(Image.open(a[1]).convert("RGB").resize(im.size, Image.NEAREST)); n = json.load(open(os.path.splitext(a[1])[0] + ".json")); w = np.zeros(i.shape[:2], bool); s = w.copy()
    for k, q in n.items(): m = (i == [int(j) for j in k.split(",")]).all(-1); s |= m; w |= m & q.startswith(a[2])
    if not w.any(): sys.exit(f"no part starts with {a[2]}: {sorted(set(n.values()))}")
    if "--ignore" in a: s &= np.asarray(Image.open(a[a.index("--ignore") + 1]).convert("L").resize(im.size)) < 128
    c, f = fit(np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4), w, s); g = dict(of=a[2], color=c, fade=f); print(json.dumps(dict(glow=g)))
    if "--write" in a: p = a[a.index("--write") + 1]; j = json.load(open(p, encoding="utf8")); j["glow"] = g; json.dump(j, open(p, "w", encoding="utf8"), indent=1); print("written in", p)
