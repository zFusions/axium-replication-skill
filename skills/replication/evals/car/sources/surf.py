"""Master surfaces of the car and the tool that cuts panels out of them. Units: metres. x forward (rear axle 0), y away from the camera (right side < 0), z up."""
import numpy as np
from kit import see, C, ray

def pchip(x, y):
    """Soft curve through the points, no overshoot (Fritsch-Carlson). Blender has no SciPy."""
    x, y = np.asarray(x, float), np.asarray(y, float); h = np.diff(x); s = np.diff(y) / h; m = np.r_[s[0], np.zeros(len(x) - 2), s[-1]]; a, b = 2 * h[1:] + h[:-1], h[1:] + 2 * h[:-1]; ok = s[:-1] * s[1:] > 0; m[1:-1][ok] = (a + b)[ok] / (a[ok] / s[:-1][ok] + b[ok] / s[1:][ok])
    def f(t): t = np.clip(t, x[0], x[-1]); i = np.clip(np.searchsorted(x, t, "right") - 1, 0, len(h) - 1); u = (t - x[i]) / h[i]; return y[i] * (1 + 2 * u) * (1 - u) ** 2 + h[i] * m[i] * u * (1 - u) ** 2 + y[i + 1] * u * u * (3 - 2 * u) + h[i] * m[i + 1] * u * u * (u - 1)
    return f
def step(a, b, t): t = np.clip((t - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def weld(V, F):
    k = np.round(V, 7); _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); F = inv[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])]; return V[first], F
def normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); N = np.zeros_like(V); [np.add.at(N, F[:, i], n) for i in range(3)]; return N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-15)
def grid(P, wrap=True):
    """P [m, n, 3] rows of points, columns closed when wrap. Outside faces for columns turning clockwise seen from the top is not needed: add() turns them."""
    m, n = P.shape[:2]; i = np.arange(m * n).reshape(m, n); j = np.roll(i, -1, 1) if wrap else i[:, 1:]; i2 = i if wrap else i[:, :-1]; a, b, c, d = i2[:-1], j[:-1], j[1:], i2[1:]; F = np.concatenate([np.stack([a, b, c], -1).reshape(-1, 3), np.stack([a, c, d], -1).reshape(-1, 3)]); return weld(P.reshape(-1, 3), F)

def px_of(V):
    """Pixel of the point brought to the visible (right) side."""
    return see(np.c_[V[:, 0], -np.abs(V[:, 1]), V[:, 2]])[0]
def round_poly(P, r, n=5):
    """Corners cut to arcs: r one radius in pixels or one per corner."""
    P = np.asarray(P, float); m = len(P); r = np.full(m, r, float) if np.isscalar(r) else np.asarray(r, float); O = []
    for i in range(m):
        a, b, c = P[i - 1], P[i], P[(i + 1) % m]; u, v = a - b, c - b; lu, lv = np.hypot(*u), np.hypot(*v); k = min(r[i], .48 * lu, .48 * lv)
        if k < .3: O.append(b[None]); continue
        p, q = b + u / lu * k, b + v / lv * k; t = np.linspace(0, 1, n)[:, None]; O.append((1 - t) ** 2 * p + 2 * t * (1 - t) * b + t ** 2 * q)
    return np.concatenate(O)
def curve(P, k=8):
    """Closed soft curve through P (Catmull-Rom)."""
    P = np.asarray(P, float); a, b, c, d = np.roll(P, 1, 0), P, np.roll(P, -1, 0), np.roll(P, -2, 0); t = np.linspace(0, 1, k, endpoint=False)[None, :, None]; a, b, c, d = [v[:, None] for v in (a, b, c, d)]; return (.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)).reshape(-1, 2)
def line(P, k=8):
    """Open soft curve through P."""
    P = np.asarray(P, float); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); O = []
    for a, b, c, d in zip(P[:-3], P[1:-2], P[2:-1], P[3:]): t = np.linspace(0, 1, k, endpoint=False)[:, None]; O.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.concatenate(O + [P[-2:-1]])
def sdf(q, P):
    """Signed distance of pixels q to the closed polygon P, negative inside."""
    P = np.asarray(P, float); d = np.full(len(q), 1e18); ins = np.zeros(len(q), bool)
    for a, b in zip(P, np.roll(P, -1, 0)):
        e = b - a; w = q - a; t = np.clip((w @ e) / (e @ e + 1e-12), 0, 1); d = np.minimum(d, ((w - t[:, None] * e) ** 2).sum(1)); c = (a[1] <= q[:, 1]) != (b[1] <= q[:, 1]); x = a[0] + (q[:, 1] - a[1]) * e[0] / (e[1] if e[1] else 1e-12); ins ^= c & (q[:, 0] < x)
    return np.where(ins, -1, 1) * np.sqrt(d)

def clip(V, F, s, N=None):
    """Keeps s < 0, the edge falls exactly on s = 0. Returns V, F, N, and the other arrays follow."""
    V, s = V.copy(), s.copy(); near = np.zeros(len(V)); 
    for a, b in ((0, 1), (1, 2), (2, 0)): np.maximum.at(near, F[:, a], np.abs(s[F[:, a]] - s[F[:, b]])); np.maximum.at(near, F[:, b], np.abs(s[F[:, a]] - s[F[:, b]]))
    s[np.abs(s) < .04 * near] = 0; ins = s <= 0; k = ins[F].sum(1); out = [F[(k == 3) & (s[F] < 0).any(1)]]; new, NV, NN = {}, [V], [N]
    G = F[(k > 0) & (k < 3)]; n0 = len(V); E = np.concatenate([G[:, [0, 1]], G[:, [1, 2]], G[:, [2, 0]]]); E = np.sort(E, 1); E = E[ins[E[:, 0]] != ins[E[:, 1]]]; E = np.unique(E, axis=0)
    if len(E): t = s[E[:, 0]] / (s[E[:, 0]] - s[E[:, 1]]); P = V[E[:, 0]] + t[:, None] * (V[E[:, 1]] - V[E[:, 0]]); NV.append(P)
    if len(E) and N is not None: q = N[E[:, 0]] + t[:, None] * (N[E[:, 1]] - N[E[:, 0]]); q[:, :3] /= np.linalg.norm(q[:, :3], axis=1, keepdims=True); NN.append(q)
    at = {(int(a), int(b)): n0 + i for i, (a, b) in enumerate(E)}; cut = lambda a, b: at[(min(a, b), max(a, b))]; T = []
    for f in G.tolist():
        i = [bool(ins[v]) for v in f]
        if sum(i) == 1: j = i.index(True); a, b, c = f[j], f[(j + 1) % 3], f[(j + 2) % 3]; T.append((a, cut(a, b), cut(a, c)))
        else: j = i.index(False); a, b, c = f[j], f[(j + 1) % 3], f[(j + 2) % 3]; p, q = cut(a, b), cut(a, c); T += [(p, b, c), (p, c, q)]
    if T: out.append(np.array(T))
    V = np.concatenate(NV); N = None if N is None else np.concatenate(NN); F = np.concatenate(out); V2, F2, keep = tidy(V, F); return V2, F2, None if N is None else N[keep]
def tidy(V, F):
    ar = np.linalg.norm(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]), axis=1); k = np.round(V, 7); _, first, inv = np.unique(k, axis=0, return_index=True, return_inverse=True); F = inv.ravel()[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0])]; u = np.unique(F); m = np.zeros(len(first), int); m[u] = np.arange(len(u)); return V[first[u]], m[F], first[u]
def shell(V, F, N, thick, mat, inside=None, lift=0.):
    """Closed plate out of an open sheet. Straight walls, for clean gaps."""
    n = len(V); E = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); key = np.sort(E, 1); _, i, c = np.unique(key, axis=0, return_index=True, return_counts=True); R = E[i[c == 1]]; V = V + N * lift
    A = np.concatenate([F, F[:, ::-1] + n, np.stack([R[:, 1], R[:, 0], R[:, 0] + n], 1), np.stack([R[:, 1], R[:, 0] + n, R[:, 1] + n], 1)]); G = np.r_[np.zeros(len(F)), np.ones(len(F)), np.full(2 * len(R), 2)].astype(int); return np.concatenate([V, V - N * thick]), A, [mat] * len(F) + [inside or mat] * (len(A) - len(F)), G.tolist()
def hit(M, x, y, lift=0.):
    """Point of the sheet M = (V, F, N) seen at pixel (x, y), and its normal."""
    V, F, N = M; o, d = C["eye"], ray(x, y); d = d / np.linalg.norm(d); a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; u, v = b - a, c - a; p = np.cross(d, v); q = (u * p).sum(1); q = np.where(np.abs(q) < 1e-14, 1e-14, q); t = o - a; m = (t * p).sum(1) / q; r = np.cross(t, u); n = (r @ d) / q; z = (v * r).sum(1) / q; ok = (m >= -1e-6) & (n >= -1e-6) & (m + n <= 1 + 1e-6) & (z > 0); i = np.flatnonzero(ok)
    if not len(i): raise SystemExit(f"nothing under pixel {x}, {y}")
    i = i[np.argmin(z[i])]; k = N[F[i, 0]] * (1 - m[i] - n[i]) + N[F[i, 1]] * m[i] + N[F[i, 2]] * n[i]; k /= np.linalg.norm(k); return o + d * z[i] + k * lift, k
