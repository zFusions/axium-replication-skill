"""Which base colour is wrong, and the value to write instead, material by material, step by step along a gradient.
python tint.py model.py reference.png render.png ids.png [--ignore others.png]      model.py written with kit.py; ids.png from scene.py or round.py
"gain" is reference divided by render, in linear light, per channel. "write" is the new base (MATERIALS, linear) or colour (COLORS, 0 to 255). Solve the light first: a gain shared by all materials is a light fault, not a colour. Under AgX or Filmic the gain is only a direction: write half of the change, render again.
Metal: the colour comes from what it reflects, look at the cards before the base. Self-test: python tint.py"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as N
LIN = lambda v: np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)

def ratio(a, b, m):
    """Median gain on the pixels that carry information: neither burnt nor black."""
    p, q = a[m], b[m]; k = (p.max(1) < .97) & (q.max(1) < .97) & (q.min(1) > .002) & (p.min(1) > .001); return (np.median(p[k] / q[k], 0), int(k.sum())) if k.sum() >= 40 else (None, 0)
def along(kit, p, size):
    """Place on the gradient of each pixel of a part, far faces first."""
    s, d = kit.see(p["V"]); im = Image.new("F", size, -1); D = ImageDraw.Draw(im)
    for f in sorted(p["F"], key=lambda f: -d[list(f)].mean()): f = list(f); D.polygon([tuple(v) for v in s[f] - .5], fill=float(p["T"][f].mean()))
    return np.asarray(im)
def table(kit, ref, new, ids, names, ignore=None):
    A, B = [np.stack([N.gaussian_filter(LIN(np.asarray(x, float) / 255)[..., c], .8) for c in range(3)], -1) for x in (ref, new)]; M, T, R = {}, np.full(ids.shape[:2], -1.), []
    for k, n in names.items():
        p = kit.PARTS.get(n); m = N.binary_erosion((ids == np.array([int(v) for v in k.split(",")])).all(-1), iterations=2)
        if ignore is not None: m &= ~ignore
        if not p or not m.any() or len(set(p["M"])) > 1: continue
        w = p["M"][0]; M[w] = M.get(w, np.zeros(m.shape, bool)) | m
        if kit.graded(w): t = along(kit, p, m.shape[::-1]); T[m] = t[m]
    for w, m in M.items():
        if kit.graded(w):
            S = sorted(kit.MATERIALS[w]["base"]); t = [q for q, _ in S]
            for i, (q, c) in enumerate(S):
                lo, hi = (t[i - 1] + q) / 2 if i else -.01, (t[i + 1] + q) / 2 if i + 1 < len(t) else 1.01; g, n = ratio(A, B, m & (T >= lo) & (T < hi)); R.append((n, f"{w} at {q:g}", g, None if g is None else np.clip(np.array(c) * g, 0, 1).round(3).tolist()))
        else:
            g, n = ratio(A, B, m); lin = np.array(kit.MATERIALS[w]["base"], float) if w not in kit.COLORS else LIN(np.array(kit.COLORS[w]) / 255); v = None if g is None else np.clip(lin * g, 0, 1); R.append((n, w, g, None if g is None else v.round(3).tolist() if w not in kit.COLORS else (255 * np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055)).round().astype(int).tolist()))
    return sorted(R, key=lambda r: -r[0])
def test():
    a = np.full((20, 20, 3), .4); g, n = ratio(a * [1, .5, 1], a, np.ones((20, 20), bool)); assert np.allclose(g, [1, .5, 1]) and n == 400 and ratio(a, a, np.zeros((20, 20), bool))[0] is None
    class K: PARTS = dict(p=dict(M=["h"] * 2, V=np.array([[0, 0, 1.], [40, 0, 1], [40, 40, 1], [0, 40, 1]]), T=np.array([0, 0, 1., 1]), F=[(0, 1, 2), (0, 2, 3)]), q=dict(M=["c"])); MATERIALS = dict(h=dict(base=[(0, (.2, .2, .2)), (1, (.4, .4, .4))])); COLORS = dict(c=(100, 100, 100)); graded = staticmethod(lambda m: m == "h"); see = staticmethod(lambda V: (V[:, :2], V[:, 2]))
    i = np.zeros((40, 80, 3), int); i[:, :40] = 17; i[:, 40:] = 34; r = np.full((40, 80, 3), 90.); t = table(K, r, r, i, {"17,17,17": "p", "34,34,34": "q"}); assert [x for x in t if x[1] == "c"][0][3] == [100, 100, 100] and any(x[1] == "h at 1" for x in t), t; print("tint.py OK")

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: test(); sys.exit()
    ign = os.path.abspath(a[a.index("--ignore") + 1]) if "--ignore" in a else None; r, b, i = [os.path.abspath(p) for p in a[1:4]]; import kit; kit.load(a[0]); ref = Image.open(r).convert("RGB"); g = lambda p, f: np.asarray(Image.open(p).convert("RGB").resize(ref.size, f))
    for n, w, q, v in table(kit, np.asarray(ref), g(b, Image.BOX), g(i, Image.NEAREST).astype(int), json.load(open(os.path.splitext(i)[0] + ".json")), None if ign is None else np.asarray(Image.open(ign).convert("L").resize(ref.size)) > 127)[:24]:
        if q is not None and np.abs(q - 1).max() > .05: print(f"TINT {w:18} gain {q.round(2).tolist()}  write {v}  ({n} px)")
