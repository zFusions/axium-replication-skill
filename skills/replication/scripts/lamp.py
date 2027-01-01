"""Where a lamp stands, from the edges of the shadows it casts on the subject itself. Do it before any texture: a lamp off by a few degrees puts light where the picture has shade, and lift.py would paint the difference on the model.
python lamp.py lift camera.json edges.json [out.json]        needs lift/mesh.npz (lift.py unwrap)
edges.json: {"start": [10.5, 6, 14.8], "edges": [{"name": "rear tyre", "line": [[290, 366], [282, 400], [276, 412]], "lit": [270, 385], "weight": 1}, ...]}
line: a shadow edge followed on an enlarged crop, in pixels of the reference; lit: any pixel on its bright side. Five edges or more on different parts, or several places fit equally well. "off": 1.5 on an edge: looks 1.5 px on each side instead of 2.5, for a narrow shadow. "reference": the picture, if state.json does not name it.
Every point 2.5 px on the bright side must see the lamp, every point 2.5 px on the dark side must not. Read what stays wrong BY EDGE: one edge wrong alone means a wrong shape there, or another lamp.
Self-test: python lamp.py"""
import json, os, sys
import numpy as np

def blocked(P, L, T, eps=1e-4):
    """For each point: does a triangle stand between it and the lamp L? eps: what is nearer than this does not count, a length."""
    A, U, V = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; out = np.zeros(len(P), bool)
    for i, p in enumerate(P):
        d = L - p; h = np.cross(d, V); a = (U * h).sum(1); f = 1 / np.where(np.abs(a) < 1e-9, 1e9, a); s = p - A; u = f * (s * h).sum(1); k = (u >= 0) & (u <= 1) & (np.abs(a) > 1e-9)
        if not k.any(): continue
        q = np.cross(s[k], U[k]); v = f[k] * (q @ d); t = f[k] * (V[k] * q).sum(1); out[i] = ((v >= 0) & (u[k] + v <= 1) & (t > eps / np.linalg.norm(d)) & (t < 1)).any()
    return out

def solve(P, N, lit, w, T, start, spread=(.5, .22, .08, .03), rounds=70, seed=0):
    """Random search that closes in. A point turned away from the lamp counts as dark."""
    r = np.random.default_rng(seed); mid = P.mean(0); start = np.asarray(start, float); d0 = np.linalg.norm(start - mid); box = 30.; T = T[np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 4e-4]
    up = 4e-4 * np.linalg.norm(np.ptp(T.reshape(-1, 3), axis=0))      # off the surface by less than the thinnest plate that throws a shadow
    def wrong(L): see = ~blocked(P + N * up, L, T, up / 50) & (((L - P) * N).sum(1) > 0); return float((w * (see != lit)).sum() / w.sum()), see
    best = [(wrong(start)[0], tuple(start))]
    for s in spread:
        for _ in range(rounds): c = np.array(best[int(r.integers(min(len(best), 4)))][1]); d = c - mid; R = np.linalg.norm(d); e = d / R + r.normal(0, s, 3); e /= np.linalg.norm(e); L = mid + e * np.clip(R * np.exp(r.normal(0, s)), d0 * .4, d0 * 3); best.append((wrong(L)[0], tuple(L)))
        best = sorted(set(best))[:30]
    top = np.array([b[1] for b in best if b[0] <= best[0][0] + 1e-9]); L = np.median(top, 0) if len(top) > 2 else top[0]; L = L if wrong(L)[0] <= best[0][0] + .01 else top[0]; return L, *wrong(L), wrong(start)[0], best

def points(J, edges, off=2.5):
    P, N, lit, w, who = [], [], [], [], []
    for k, e in enumerate(edges):
        q = np.array(e["line"], float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; t = np.linspace(0, s[-1], max(3, int(s[-1] / 6))); c = np.stack([np.interp(t, s, q[:, i]) for i in (0, 1)], 1); g = np.gradient(c, axis=0); n = np.stack([-g[:, 1], g[:, 0]], 1); n /= np.linalg.norm(n, axis=1, keepdims=True); m = c.mean(0); n *= 1 if ((np.array(e["lit"]) - m) * n[len(n) // 2]).sum() > 0 else -1
        for side in (1, -1):
            for u in c + side * n * e.get("off", off):
                x, y = (u * J.ss).astype(int); i = J.id[y, x]
                if i < 0: continue
                d = np.array([(u[0] - J.cam["center"][0]) / J.cam["focal_px"], (u[1] - J.cam["center"][1]) / J.cam["focal_px"], 1.]) @ np.array(J.cam["R"]); P.append(J.eye + d * J.depth[y, x]); N.append(J.normal[y, x]); lit.append(side > 0); w.append(e.get("weight", 1)); who.append(k)
    return [np.array(v) for v in (P, N, lit, w, who)]

def judge(edges):
    """The picture named in state.json, else reference.png."""
    s = os.path.join(os.path.dirname(os.path.abspath(edges)), "state.json"); return json.load(open(s, encoding="utf8")).get("judge", {}).get("image", "reference.png") if os.path.isfile(s) else "reference.png"
def test():
    T = np.array([[[0, 0, 1.], [1, 0, 1], [0, 1, 1]], [[1, 1, 1.], [0, 1, 1], [1, 0, 1]]]); L = np.array([3., 1., 6.]); g = np.stack(np.meshgrid(np.linspace(-1.5, 1.5, 9), np.linspace(-1.5, 1.5, 9)), -1).reshape(-1, 2); P = np.c_[g, np.zeros(len(g))]; N = np.tile([0, 0, 1.], (len(P), 1)); lit = ~blocked(P, L, T); assert 3 < (~lit).sum() < 40
    q, off, _, first, _ = solve(P, N, lit, np.ones(len(P)), T, (1., 3., 6.), rounds=60); assert off <= .03 < first, (off, first); a, b = [(v - P.mean(0)) / np.linalg.norm(v - P.mean(0)) for v in (q, L)]; assert a @ b > .985, (q, L); thin = np.array([[[0, 0, .03], [1, 0, .03], [0, 1, .03]]]); assert blocked(np.array([[.2, .2, .004]]), np.array([5., 5, 20]), thin)[0]; assert judge("nowhere/edges.json") == "reference.png"; print("lamp.py OK")

if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    if len(sys.argv) < 2: test(); sys.exit()
    import lift
    a = sys.argv[1:]; E = json.load(open(a[2], encoding="utf8")); J = lift.Job(a[0], a[1], E.get("reference") or judge(a[2])); P, N, lit, w, who = points(J, E["edges"]); L, off, see, first, best = solve(P, N, lit, w, J.P.astype(float), E["start"], rounds=E.get("rounds", 60))
    print(f"LAMP at {np.round(L, 2).tolist()}: {off * 100:.0f} % of the points wrong, {first * 100:.0f} % from the start place {E['start']}"); [print(f"  {e['name']:22s} bright side right {(see[(who == k) & lit]).mean() * 100:3.0f} %, dark side right {(~see[(who == k) & ~lit]).mean() * 100:3.0f} %") for k, e in enumerate(E["edges"]) if ((who == k) & lit).any() and ((who == k) & ~lit).any()]
    print("others as good:", [np.round(b[1], 1).tolist() for b in best[:6]]); len(a) > 3 and json.dump(dict(at=[float(v) for v in L], wrong=off), open(a[3], "w"))
