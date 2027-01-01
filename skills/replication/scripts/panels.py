"""One smooth master skin, then every panel cut out of it along lines traced on the picture: car, helmet, armour, phone, bottle, plane. Panels made one by one never line up, and their reflections break at the joints.
In model.py, after "from kit import *" and use(...):   from panels import *
  BODY = sheet(sections, fine=(8, 4))      sections: rows of 3D points, same count each, in order along the object. Soft through all of them, fine = steps added between two rows, two points.
                                           The same point twice: a sharp line. wrap=False: the rows are not rings. A row of one repeated point closes an end.
  DOOR = [*line([(386,366), (369,414), (372,500), (400,536)]), (570,562), (600,385)]      outline in pixels, closed by itself: soft along line(), corners elsewhere. corners(points, radius): round corners
  add("Body", *panel(BODY, [], "paint", out=[DOOR, HOOD, WINDOW]))
  both("Door*", *panel(BODY, [DOOR], "paint", one=True), parent="Body", joint=hinge)        one=True: only the half that the camera sees better, for both()
  add("Glass", *panel(BODY, [WINDOW], "glass", lift=-.003, thick=.006), parent="Body")
panel(sheet, inside, material, out=(), gap=1.5, thick=.02, lift=0, one=False, back=None): gap in pixels, as read between two panels. thick inwards, lift outwards, in world units. back: material of the inner side and of the walls of the gap (dark).
An item of inside or out may also be a function of the points [n, 3] that gives a distance in world units, negative where it belongs: lambda P: P[:, 2] - .8 (all that is under .8).
A line belongs to the side turned to the camera; with symmetry (C["axis"], written by symmetry() or by hand: (point, normal)) it is cut on the other side too. It also takes what stands behind it and faces the camera: add a function to limit it.
  p, n = hit(BODY, 620, 447)      3D point and direction of the skin at a pixel: handle, badge, lamp, strip
Cells of 3 to 6 pixels: larger ones show in the reflections, smaller ones only cost time. Works in Blender, no SciPy. Self-test: python panels.py"""
import numpy as np
from kit import C, see, ray, flip, px
UNIT = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-15)

def dense(P, k, closed=False):
    """k steps between two points along the first axis, soft (centripetal Catmull-Rom: no loop when two points are close)."""
    P = np.asarray(P, float); Q = np.concatenate([P[-1:], P, P[:2]] if closed else [2 * P[:1] - P[1:2], P, 2 * P[-1:] - P[-2:-1]]); a, b, c, e = Q[:-3], Q[1:-2], Q[2:-1], Q[3:]; d = lambda u, v: np.linalg.norm(v - u, axis=-1, keepdims=True) ** .5 + 1e-9; x, y, z = d(a, b), d(b, c), d(c, e)
    s, t = ((b - a) / x - (c - a) / (x + y) + (c - b) / y) * y, ((c - b) / y - (e - b) / (y + z) + (e - c) / z) * y; u = np.linspace(0, 1, k, endpoint=False).reshape(1, k, *[1] * (P.ndim - 1)); b, c, s, t = [v[:, None] for v in (b, c, s, t)]
    o = (b * (1 + 2 * u) * (1 - u) ** 2 + s * u * (1 - u) ** 2 + c * u * u * (3 - 2 * u) + t * u * u * (u - 1)).reshape(-1, *P.shape[1:]); return o if closed else np.concatenate([o, P[-1:]])
def line(P, k=6): return [tuple(p) for p in dense(P, k)]
def corners(P, r, n=5):
    """Corners cut to arcs: r one radius in pixels, or one for each point."""
    P = np.asarray(P, float); r = np.broadcast_to(np.asarray(r, float), len(P)); o = []
    for i, b in enumerate(P):
        u, v = P[i - 1] - b, P[(i + 1) % len(P)] - b; k = min(r[i], .48 * np.hypot(*u), .48 * np.hypot(*v)); p, q = b + UNIT(u) * k, b + UNIT(v) * k; t = np.linspace(0, 1, n)[:, None]; o += [b[None]] if k < .3 else [(1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q]
    return [tuple(p) for p in np.concatenate(o)]
def tidy(V, F):
    """Same points welded, empty triangles gone. V may carry more columns than x, y, z."""
    _, first, same = np.unique(np.round(V[:, :3], 7), axis=0, return_index=True, return_inverse=True); F = same.ravel()[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])]; u = np.unique(F); m = np.zeros(len(first), int); m[u] = np.arange(len(u)); return V[first[u]], m[F]
def sheet(sections, fine=(8, 4), wrap=True):
    P = dense(np.asarray(sections, float), fine[0]); P = np.swapaxes(dense(np.swapaxes(P, 0, 1), fine[1], wrap), 0, 1); m, n = P.shape[:2]; i = np.arange(m * n).reshape(m, n); i = np.c_[i, i[:, :1]] if wrap else i; a, b, c, d = i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]
    V, F = tidy(P.reshape(-1, 3), np.concatenate([np.stack(t, -1).reshape(-1, 3) for t in ((a, b, c), (a, c, d))])); q = V[F] - V.mean(0); F = F if np.einsum("ij,ij->", q[:, 0], np.cross(q[:, 1], q[:, 2])) > 0 else F[:, ::-1]
    N = np.zeros_like(V); w = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); [np.add.at(N, F[:, k], w) for k in range(3)]; return V, F, UNIT(N)

def signed(q, P):
    """Distance of the pixels q to a closed outline, negative inside."""
    P = np.asarray(P, float); d, ins = np.full(len(q), 1e18), np.zeros(len(q), bool)
    for a, b in zip(P, np.roll(P, -1, 0)):
        e, w = b - a, q - a; t = np.clip(w @ e / (e @ e + 1e-12), 0, 1); d = np.minimum(d, ((w - t[:, None] * e) ** 2).sum(1)); ins ^= ((a[1] <= q[:, 1]) != (b[1] <= q[:, 1])) & (w[:, 0] < w[:, 1] * e[0] / (e[1] or 1e-12))
    return np.where(ins, -1, 1) * np.sqrt(d)
def cut(V, F, k):
    """Keeps the side where column k is negative; the edge falls exactly on zero, every column follows."""
    s = V[:, k].copy(); near = np.zeros(len(V))
    for a, b in ((0, 1), (1, 2), (2, 0)): g = np.abs(s[F[:, a]] - s[F[:, b]]); np.maximum.at(near, F[:, a], g); np.maximum.at(near, F[:, b], g)
    s[np.abs(s) < .04 * near] = 0; ins = s <= 0; n = ins[F].sum(1); keep = F[(n == 3) & (s[F] < 0).any(1)]; G = F[(n > 0) & (n < 3)]
    if not len(G): return tidy(V, keep) if len(keep) else (V[:0], keep)
    one = ins[G].sum(1) == 1; j = np.where(one, ins[G].argmax(1), (~ins[G]).argmax(1)); r = np.arange(len(G)); a, b, c = G[r, j], G[r, (j + 1) % 3], G[r, (j + 2) % 3]; E = np.sort(np.r_[np.c_[a, b], np.c_[a, c]], 1); E, at = np.unique(E, axis=0, return_inverse=True); at = at.ravel() + len(V); p, q = at[:len(G)], at[len(G):]
    t = (s[E[:, 0]] / (s[E[:, 0]] - s[E[:, 1]] + 1e-300))[:, None]; new = V[E[:, 0]] + t * (V[E[:, 1]] - V[E[:, 0]]); two = ~one; return tidy(np.r_[V, new], np.r_[keep, np.c_[a, p, q][one], np.c_[p, b, c][two], np.c_[p, c, q][two]])
def panel(M, inside, mat, out=(), gap=1.5, thick=.02, lift=0., one=False, back=None):
    V, F, N = M; W, L = V, N; half = None
    if "axis" in C:      # the far half is looked at in the mirror
        x, n = C["axis"]; near = (V - x) @ n * (1 if (C["eye"] - x) @ n >= 0 else -1); half = -near; W = np.where((near < 0)[:, None], flip(V), V); L = np.where((near < 0)[:, None], N - 2 * (N @ n)[:, None] * n, N)
    q, d = see(W); unit = d / C["f"]; away = -(L * UNIT(C["eye"] - W)).sum(1) * 200      # 0 on the outline of the object, positive on what is turned away
    f = lambda z: np.asarray(z(V), float) / unit if callable(z) else np.maximum(signed(q, z), away); S = [f(z) + gap / 2 for z in inside] + [gap / 2 - f(z) for z in out] + ([half / unit] if one and half is not None else [])
    if one and half is None: raise SystemExit("one=True needs the plane of symmetry: C['axis'] = (point, normal), or symmetry()")
    A, F = np.c_[V, N, np.array(S).reshape(-1, len(V)).T], np.asarray(F)
    for k in range(len(S)): A, F = cut(A, F, 6 + k)      # one line after the other: a strip thinner than a cell survives
    if not len(F): raise SystemExit("panel: nothing left, check the outline and its side")
    n = len(A); N = UNIT(A[:, 3:6]); V = A[:, :3] + N * lift; E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); _, i, c = np.unique(np.sort(E, 1), axis=0, return_index=True, return_counts=True); a, b = E[i[c == 1]].T
    T = np.concatenate([F, F[:, ::-1] + n, np.c_[b, a, a + n], np.c_[b, a + n, b + n]]); return np.r_[V, V - N * thick], T, [mat] * len(F) + [back or mat] * (len(T) - len(F)), [0] * len(F) + [1] * len(F) + [2] * (2 * len(a))
def hit(M, x, y, lift=0.):
    V, F, N = M; o, d = C["eye"], UNIT(ray(x, y)); a = V[F[:, 0]]; u, v = V[F[:, 1]] - a, V[F[:, 2]] - a; p = np.cross(d, v); g = (u * p).sum(1); g = np.where(np.abs(g) < 1e-14, 1e-14, g); r = o - a; s = (r * p).sum(1) / g; w = np.cross(r, u); t = w @ d / g; z = (v * w).sum(1) / g; i = np.flatnonzero((s >= -1e-6) & (t >= -1e-6) & (s + t <= 1 + 1e-6) & (z > 0))
    if not len(i): raise SystemExit(f"hit: the skin is not under pixel {x}, {y}")
    i = i[z[i].argmin()]; n = UNIT(N[F[i, 0]] * (1 - s[i] - t[i]) + N[F[i, 1]] * s[i] + N[F[i, 2]] * t[i]); return o + d * z[i] + n * lift, n

def test():
    C.update(R=np.array([[1., 0, 0], [0, 0, -1], [0, 1, 0]]), eye=np.array([0., -10, 0]), f=1000., c=[400, 300], size=[800, 600]); a = np.linspace(0, 2 * np.pi, 16, endpoint=False); M = sheet([[(r * np.cos(t), r * np.sin(t), z) for t in a] for z, r in ((-1, 0), (-.92, .38), (-.7, .71), (0, 1), (.7, .71), (.92, .38), (1, 0))], (8, 6)); assert np.abs(np.linalg.norm(M[0], axis=1) - 1).max() < .03 and (M[2] * UNIT(M[0])).sum(1).min() > .9
    area = lambda V, F: np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1).sum() / 2; top = lambda r: (r[0], r[1][np.array(r[3]) == 0])
    def closed(r): F = r[1]; E = np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]; E = [tuple(e) for e in E.tolist()]; return len(set(E)) == len(E) and all((b, a) in set_ for a, b in E) if (set_ := set(E)) else False
    door = corners([(360, 260), (440, 260), (440, 340), (360, 340)], 12); A, B = panel(M, [door], "a", gap=0), panel(M, [], "a", out=[door], gap=0); assert closed(A) and closed(B) and abs(area(*top(A)) + area(*top(B)) - area(*M[:2])) < 1e-6; q = see(top(A)[0][np.unique(top(A)[1])])[0]; assert np.abs(q.min(0) - [360, 260]).max() < .6 and np.abs(q.max(0) - [440, 340]).max() < .6 and (A[0][np.unique(top(A)[1])][:, 1] < 0).all()
    G = panel(M, [door], "a", gap=4); q = see(top(G)[0][np.unique(top(G)[1])])[0]; assert abs(q[:, 0].min() - 362) < .6; assert panel(M, [lambda P: P[:, 2] - .2], "a")[0][:, 2].max() < .2
    C["axis"] = (np.zeros(3), np.array([1., 0, 0])); C["eye"] = np.array([.5, -10, 0]); e = [(420, 280), (450, 280), (450, 320), (420, 320)]; D, H = panel(M, [e], "a", gap=0), panel(M, [e], "a", gap=0, one=True); assert abs(area(*top(D)) - 2 * area(*top(H))) < .02 and D[0][:, 0].min() < -.5 and H[0][:, 0].min() > 0; p, n = hit(M, 430, 300); assert abs(np.linalg.norm(p) - 1) < .02 and n @ UNIT(p) > .99; del C["axis"]
    P = dense([(0, 0), (1, 0), (1, 0), (1, 1)], 6); assert np.abs(P[:, 0]).max() < 1.05 and P[:, 1].min() > -.05; print("panels.py OK")

if __name__ == "__main__": test()
