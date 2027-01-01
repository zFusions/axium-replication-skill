"""How many pixels off is each part, and what to do about it. One line per part, no picture to read.
python edges.py reference.png render.png ids.png out.json [--reach 6] [--out map.png]      ids.png and ids.json come from scene.py ids=
Along the visible outline of each part it finds the same edge in the reference and in the render, to a fraction of a pixel, and fits the move that brings the part back (printed only when it really helps and the part is well seen).
Read: "off" median distance in px, "p95" the worst places, "move" [right, down], "scale", "turn" in degrees around "centre". After the move, "left" is what remains: small means a placement fault, copy the move into the build script; large means the shape is wrong, trace the part again at "worst".
"seen": share of the outline where the reference has a clear edge. Under .4 (dark on dark, glow, blur, or a shape too different) the line proves nothing.
OUTLINE lines: the stretches of the outline that are really off, worst first, however good the median is: which side, inside or outside the picture, how many px, along how many px, against what, in which box. Correct these before anything else; kit.py preview prints them too, without a render. They look up to 16 px away; farther, overlay first with trace.py.
Work on the ORIGINAL picture, not on an enlarged one: enlarging moves edges. Self-test: python edges.py"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as N

def shift(P, n, ref, ren, reach):
    """Shift along n that lays the colours of the render across the edge over those of the reference, in px, and its doubt: 0 exact, 1 no better than nothing."""
    t = np.arange(-3.5, 3.51, .5); u = np.arange(-reach, reach + .01, .5); look = lambda img, k: np.stack([N.map_coordinates(img[..., c], [P[:, 1:2] + n[:, 1:2] * k, P[:, :1] + n[:, :1] * k], order=1, mode="nearest") for c in range(3)], -1); A = look(ren, t); A = A - A.mean(1, keepdims=True); wide = look(ref, np.arange(-reach - 3.5, reach + 3.51, .5)); C = []
    for i in range(len(u)): B = wide[:, i:i + len(t)]; C.append(np.abs(B - B.mean(1, keepdims=True) - A).mean((1, 2)))
    C = np.array(C).T; force = np.abs(A).mean((1, 2)); w = C + force[:, None] * .02 * np.abs(u); k = np.clip(w.argmin(1), 1, len(u) - 2); r = np.arange(len(P)); a, b, c = w[r, k - 1], w[r, k], w[r, k + 1]; return u[k] + np.clip((a - c) / (2 * (a - 2 * b + c) + 1e-9), -1, 1) * .5, C[r, k] / (force + 1e-9), force

def part(M, ref, ren, reach):
    """M: mask of one part. Returns None when its outline is too short."""
    F = N.gaussian_filter(M.astype(float), 1.2); B = M & ~N.binary_erosion(M); B[[0, -1]] = B[:, [0, -1]] = False; y, x = np.nonzero(B)
    if len(x) < 12: return None
    pick = np.linspace(0, len(x) - 1, min(len(x), 1500)).astype(int); P = np.stack([x[pick], y[pick]], 1).astype(float); n = -np.stack([N.sobel(F, 1)[y[pick], x[pick]], N.sobel(F, 0)[y[pick], x[pick]]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    d, doubt, force = shift(P, n, ref, ren, reach); ok = (force > 4) & (doubt < .6) & (np.abs(d) < reach - .3); total = max(1, (force > 4).sum())
    if ok.sum() < 10: return dict(seen=round(float(ok.sum() / total), 2), points=int(ok.sum()))
    P, n, d = P[ok], n[ok], d[ok]; c = P.mean(0); Q = P - c; L = max(np.abs(Q).max(), 1); A = np.stack([n[:, 0], n[:, 1], (Q * n).sum(1) / L, (n[:, 1] * Q[:, 0] - n[:, 0] * Q[:, 1]) / L], 1); w = np.ones(len(d)); prior = np.diag([.01, .01, .05, .05]) * len(d) * .05
    for _ in range(15): q = np.linalg.solve(A.T @ (A * w[:, None]) + prior, A.T @ (w * d)); e = d - A @ q; w = 1 / np.maximum(1, np.abs(e) / .7)
    k = int(np.argmax(N.uniform_filter1d(np.abs(d), 1))); far = np.abs(d) >= np.percentile(np.abs(d), 95); worst = P[far].mean(0) if np.ptp(P[far], 0).max() < 40 else P[k]
    return dict(off=round(float(np.median(np.abs(d))), 2), p95=round(float(np.percentile(np.abs(d), 95)), 2), move=q[:2].round(2).tolist(), scale=round(1 + q[2] / L, 4), turn=round(float(np.degrees(q[3] / L)), 2), centre=c.round(1).tolist(), left=round(float(np.median(np.abs(e))), 2), worst=worst.round(0).astype(int).tolist(), seen=round(float(ok.sum() / total), 2), points=int(ok.sum())), P, d

def outline(M, G=1.2):
    """Every point of the outline of a mask, and the way out of it."""
    F = N.gaussian_filter(M.astype(float), G); B = M & ~N.binary_erosion(M); B[[0, -1]] = B[:, [0, -1]] = False; y, x = np.nonzero(B); n = -np.stack([N.sobel(F, 1)[y, x], N.sobel(F, 0)[y, x]], 1); return np.stack([x, y], 1).astype(float), n / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
def stretches(ref, ren, own, names, reach=16, least=1.5, long=14):
    """own: number of the part in each pixel, 0 for nothing; names {number: name}. One median hides 160 px of handle drawn 6 px too narrow: what is off is named place by place. [(weight, part, side, px, length, against, box)]"""
    free = N.distance_transform_edt(own == 0) > reach + 4; i = N.distance_transform_edt(~free, return_distances=False, return_indices=True) if free.any() else None; ren = np.where((own == 0)[..., None] & ~free[..., None], ref[tuple(i)], ren) if i is not None else ren; H, W = own.shape; L = []      # the ground right against the model: that of the picture farther out, the picture itself still shows the subject there
    for k, name in names.items():
        P, n = outline(own == k)
        if len(P) < long: continue
        d, doubt, force = shift(P, n, ref, ren, reach); o = np.clip(np.rint(P + n * 2.5).astype(int), 0, [W - 1, H - 1]); near = own[o[:, 1], o[:, 0]]; ok = (force > 8) & (doubt < .45) & (np.abs(d) >= least) & (np.abs(d) < reach - .6)
        for s in (-1, 1):
            m = np.zeros((H, W), bool); q = ok & (np.sign(d) == s); m[P[q, 1].astype(int), P[q, 0].astype(int)] = True; lab = N.label(N.binary_dilation(m, iterations=3), np.ones((3, 3)))[0][P[:, 1].astype(int), P[:, 0].astype(int)]
            for c in np.unique(lab[q]):
                e = q & (lab == c); v = np.abs(d[e])
                if e.sum() < long or np.subtract(*np.percentile(v, [75, 25])) > 3: continue      # a real fault is steady along the line, a false match jumps
                a, b = P[e].min(0).astype(int), P[e].max(0).astype(int) + 1; w = n[e].mean(0); L.append((float(v.sum()), name, ("left", "right")[int(w[0] > 0)] if abs(w[0]) > abs(w[1]) else ("top", "bottom")[int(w[1] > 0)], round(float(np.median(v)), 1) * s, int(e.sum()), names.get(int(np.bincount(near[e]).argmax()), "the background"), [int(z) for z in (*a, *b)]))
    out = []
    for q in sorted(L, reverse=True):      # the line between two parts belongs to both: said once
        b = q[6]
        if not any(q[1] == t[5] and q[5] == t[1] and min(b[2], t[6][2]) - max(b[0], t[6][0]) > -4 and min(b[3], t[6][3]) - max(b[1], t[6][1]) > -4 for t in out): out.append(q)
    return out
def told(S, most=12): return [f"OUTLINE {p}, {side} side: {abs(d)} px {'inside' if d > 0 else 'outside'} the picture ({'too small' if d > 0 else 'too big'}) along {l} px, against {o}, box {b}" for _, p, side, d, l, o, b in S[:most]]

def run(ref, ren, ids, names, reach=6):
    R, D = {}, []
    for k, n in names.items():
        r = part((np.abs(ids.astype(int) - np.array(list(map(int, k.split(","))))).max(-1) < 6), ref, ren, reach)
        if isinstance(r, tuple): R[n] = r[0]; D.append(r[1:])
        elif r: R[n] = r
    return dict(sorted(R.items(), key=lambda i: -i[1].get("p95", 0))), D

def test():
    from PIL import ImageDraw
    def draw(dx, dy, s, a, ids=False):
        i = Image.new("RGB", (1200, 900), (0, 0, 0) if ids else (90, 120, 150)); d = ImageDraw.Draw(i); d.rectangle((120, 120, 480, 480), (34, 17, 17) if ids else (200, 180, 90)); p = np.array([[-200, -120], [200, -80], [160, 140], [-180, 100]]) * s; t = np.radians(a); p = p @ np.array([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]) + [760 + dx * 4, 560 + dy * 4]; d.polygon([tuple(q) for q in p], (51, 17, 17) if ids else (40, 40, 60)); return i.resize((300, 225), Image.NEAREST if ids else Image.BOX)
    f = lambda i: np.asarray(i, float); R, _ = run(f(draw(1.5, -1, 1.03, 1.5)), f(draw(0, 0, 1, 0)), f(draw(0, 0, 1, 0, True)), {"34,17,17": "Box", "51,17,17": "Blade"}); b = R["Blade"]
    assert R["Box"]["off"] < .1 and R["Box"]["p95"] < .5, R; assert abs(b["move"][0] - 1.5) < .3 and abs(b["move"][1] + 1) < .3 and abs(b["scale"] - 1.03) < .01 and abs(b["turn"] - 1.5) < .4 and b["left"] < .25, b
    y, x = np.mgrid[:200, :200]; edge = lambda f: (abs(x - 100) < f) & (y > 30) & (y < 170); w = 40 - 6 * ((y > 80) & (y < 140)); p = np.where(edge(40)[..., None], [180, 170, 60], [200, 205, 210]).astype(float); a = np.where(edge(w)[..., None], [180, 170, 60], p); q = stretches(p, a, edge(w).astype(int), {1: "Handle"}); assert len(q) == 2 and {v[2] for v in q} == {"left", "right"} and all(abs(v[3] - 6) < .6 and 45 < v[4] < 75 and v[5] == "the background" for v in q) and "too small" in told(q)[0], q      # drawn on the picture itself, as the preview does: the missing 6 px still show the subject
    assert not stretches(p, p, edge(40).astype(int), {1: "Handle"})
    print("edges.py OK")

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: test(); sys.exit()
    opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d; A, B = [np.asarray(Image.open(p).convert("RGB"), float) for p in a[:2]]; I = Image.open(a[2]).convert("RGBA"); I = np.asarray(I)[..., :3] * (np.asarray(I)[..., 3:] > 128)
    if not A.shape == B.shape == I.shape: sys.exit(f"three pictures of the same size needed: {A.shape} {B.shape} {I.shape}")
    R, D = run(A, B, I, json.load(open(os.path.splitext(a[2])[0] + ".json", encoding="utf8")), float(opt("--reach", 6))); json.dump(R, open(a[3], "w"), indent=1); good = [r for r in R.values() if r["seen"] >= .4 and "off" in r]
    print(f"{len(R)} parts, {len(good)} readable, median off {np.median([r['off'] for r in good]):.2f} px" if good else "no readable edge"); [print(f"{n[:24]:24} off {r['off']:4} p95 {r['p95']:4} " + (f"move {r['move']} scale {r['scale']} turn {r['turn']} left {r['left']}" if r['left'] < .75 * r['off'] and r['seen'] >= .4 and r['points'] > 40 else "shape, no single move") + f" worst {r['worst']} seen {r['seen']}") for n, r in list(R.items())[:12] if "off" in r]
    keys = {i: n for i, n in enumerate(json.load(open(os.path.splitext(a[2])[0] + ".json", encoding="utf8")).values(), 1)}; own = np.zeros(I.shape[:2], int)
    for i, c in enumerate(json.load(open(os.path.splitext(a[2])[0] + ".json", encoding="utf8")), 1): own[np.abs(I.astype(int) - np.array(list(map(int, c.split(","))))).max(-1) < 6] = i
    S = stretches(A, B, own, keys); print(*told(S), sep="\n", end="\n" if S else "")
    if opt("--out"):
        o = (A * .35 + 60).astype("u1").copy()
        for P, d in D:
            for (x, y), v in zip(P.astype(int), d): o[y, x] = (255, 60, 40) if abs(v) > 1.5 else (255, 210, 40) if abs(v) > .7 else (70, 220, 90)
        Image.fromarray(o).save(opt("--out"))
