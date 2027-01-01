"""Does anything go into anything when SEVERAL joints move together? A sword in the head, a leg in the belly: each joint alone was fine. Used by rig.py, no 3D program needed. Self-test: python clash.py
The truth is where the real faces cut each other: cut(), size(). The script for the game does the same sum on the same faces, only those that can meet. Balls and boxes were tried: balls let a thin axe through a thin helmet, boxes stopped half of the free poses."""
import sys; sys.dont_write_bytecode = True
import numpy as np

def cut(A, B):
    """The points where the triangles A[i] and B[i] cut each other, two (n, 3, 3)."""
    R = []
    for a, b in ((A, B), (B, A)):
        u, v = b[:, 1] - b[:, 0], b[:, 2] - b[:, 0]; n = np.cross(u, v); d = np.einsum("nki,ni->nk", a - b[:, :1], n); uu, uv, vv = (u * u).sum(1), (u * v).sum(1), (v * v).sum(1); D = np.maximum(uu * vv - uv * uv, 1e-30)
        for i in range(3):
            j = (i + 1) % 3; m = np.nonzero(d[:, i] * d[:, j] < 0)[0]
            if not len(m): continue
            p = a[m, i]; x = p + (a[m, j] - p) * (d[m, i] / (d[m, i] - d[m, j]))[:, None]; w = x - b[m, 0]; wu, wv = (w * u[m]).sum(1), (w * v[m]).sum(1); s = (vv[m] * wu - uv[m] * wv) / D[m]; t = (uu[m] * wv - uv[m] * wu) / D[m]; R.append(x[(s > -1e-6) & (t > -1e-6) & (s + t < 1 + 1e-6)])
    return np.concatenate(R) if R else np.zeros((0, 3))
def size(p):
    """How long and how wide the cut is, and the way across it. Long and not wide: two skins that slide on each other. Both: something is inside something."""
    if len(p) < 3: return 0., 0., np.zeros(3)
    far = lambda q: q[np.linalg.norm(q, axis=1).argmax()]; a = p.mean(0) + far(p - p.mean(0)); d = far(p - a); L = float(np.linalg.norm(d))
    if L < 1e-9: return 0., 0., np.zeros(3)
    u = d / L; r = (p - a) - ((p - a) @ u)[:, None] * u; w = far(r); n = float(np.linalg.norm(w)); return (L, float(np.ptp(r @ (w / n))), np.cross(u, w / n)) if n > 1e-9 else (L, 0., np.zeros(3))

def poses(J, n, rng):
    """Any pose an animator could ask for: some joints at rest, the others anywhere in their range, what must move first moved first."""
    for _ in range(n):
        P = {}
        for k, j in J.items():
            if k in ("Root", "Ground"): continue
            for d in j["dofs"]:
                if rng.random() > .35: P.setdefault(k, {})[d[1]] = float(rng.uniform(d[3], d[4]) if d[1] != "spin" else rng.uniform(0, 360))
        for k, j in J.items():      # once all are drawn: a later joint must not undo what an earlier one needs
            for s, need in (j.get("needs") or {}).items():
                q = P.get(k, {}); v = next(iter(q.values()), 0)
                if v * (1 if s == "+" else -1) > 0:
                    for m, w in need.items(): P[m] = {**P.get(m, {}), **(w if isinstance(w, dict) else {J[m]["dofs"][0][1]: w} if m in J and J[m]["dofs"] else {})}
        yield P
def line(J, k):
    while k: yield k; k = J[k]["up"]
def why(J, a, b, P, hit):
    """The one or two movements that make a and b meet, and from where: "Arm_R side under -34 with Elbow_R bend over 61"."""
    A, C = list(line(J, a)), list(line(J, b)); way = [k for k in A + C if (k in A) != (k in C)] + ([a] if a in C else [b] if b in A else []); R = []
    for k in dict.fromkeys(way):
        for d in J[k]["dofs"]:
            if d[1] == "spin" or d[4] - d[3] < 1e-9: continue
            v = np.array([p.get(k, {}).get(d[1], 0) for p in P]); h = v[hit]; s = (h.mean() - v.mean()) / max(v.std(), 1e-9); R.append((abs(s), f"`{k}` {d[1]} {'over' if s > 0 else 'under'} {np.quantile(h, .2 if s > 0 else .8):+.0f}" if d[0] == "turn" else f"`{k}` {d[1]} {'over' if s > 0 else 'under'} {np.quantile(h, .2 if s > 0 else .8):+.2g}"))
    R = sorted(R, reverse=True); return " with ".join(t for s, t in R[:2] if s > .25) or "many ways"
def together(J, meet, n=700, seed=0, needs=None):
    """What goes into what over n poses, by pair of bones, the most frequent first; the share of the poses with a clash; the poses; what each one gave. meet(P) = [dict(parts, bones, depth, ...)], the deepest first."""
    P = list(poses(needs or J, n, np.random.default_rng(seed))); L = [meet(q) for q in P]; F = {}
    for i, R in enumerate(L):
        for r in {tuple(sorted(r["bones"])): r for r in reversed(R)}.values(): F.setdefault(tuple(sorted(r["bones"])), []).append((i, r))
    out = [dict(max(v, key=lambda q: q[1]["depth"])[1], rate=round(len(v) / n, 4), why=why(J, *k, P, np.array([i for i, _ in v]))) for k, v in F.items()]
    return sorted(out, key=lambda r: -r["rate"]), sum(bool(R) for R in L) / n, P, L

def ready(S, J):
    """The faces that can meet, as rig.py wrote them in rig.json ("solid"), made ready for meets()."""
    n = list(J); B = [(n[b], np.array(V, float), np.array(F, int)) for b, V, F in S["bodies"]]; return dict(S, n=n, J=J, B=B, T=[V[F] for _, V, F in B])
def meets(S, G):
    """{"Axe / Skull": length of the cut} in the pose G = {bone: matrix}, without what only rubs: the sum of rig.py and of Rig.luau, with no 3D program."""
    R = {}
    for i, k, long, wide in S["pairs"]:
        a, b = S["B"][i][0], S["B"][k][0]; M = np.linalg.inv(G[a]) @ G[b]
        if np.allclose(M, np.eye(4), atol=1e-9): continue
        A, B = S["T"][i], S["T"][k] @ M[:3, :3].T + M[:3, 3]; al, ah, bl, bh = A.min(1), A.max(1), B.min(1), B.max(1); m = 2 * S["push"]; x, y = np.nonzero(((ah >= bl.min(0) - m) & (al <= bh.max(0) + m)).all(1))[0], np.nonzero(((bh >= al.min(0) - m) & (bl <= ah.max(0) + m)).all(1))[0]
        if not len(x) or not len(y): continue
        def cross(by):
            u, v = np.nonzero(((al[x][:, None] <= bh[y] + by) & (ah[x][:, None] >= bl[y] + by)).all(2)); p = cut(A[x[u]], B[y[v]] + by) if len(u) else np.zeros((0, 3))
            for c, d in ((a, b), (b, a)):
                if S["J"][c]["up"] == d and len(p): p = p[np.linalg.norm(p - (np.linalg.inv(G[a]) @ G[d] @ np.r_[S["J"][c]["at"], 1])[:3], axis=1) > S["crease"][S["n"].index(c)]]
            return p
        L, w, way = size(cross(np.zeros(3)))
        if L > long and w > wide and all(size(cross(way * s * S["push"]))[0] > m for s in (1, -1)): q = f'{S["names"][i]} / {S["names"][k]}'; R[q] = max(R.get(q, 0), L)
    return R

def test():
    import rig
    tri = lambda c, s=1.: np.array(c) + s * np.array([[0, 0, 0], [1., 0, 0], [0, 1., 0]]); p = cut(tri([0, 0, 0])[None], np.array([[[.2, .2, -1], [.2, .2, 1], [.6, .2, 1.]]])); assert len(p) == 2 and np.allclose(p[:, 2], 0) and not len(cut(tri([0, 0, 0])[None], tri([0, 0, 1])[None])), p
    q = size(np.array([[0, 0, 0], [2, 0, 0], [2, 1, 0], [0, 1, 0.]])); assert size(np.array([[0, 0, 0], [1, 0, 0], [2, 0, 0.]]))[1] < 1e-6 and 2 <= q[0] < 2.3 and .8 < q[1] < 2 and abs(q[2][2]) > .999, q
    J = {"Root": dict(up=None, at=np.zeros(3), dofs=[]), "Head": dict(up="Root", at=np.array([0, 0, 5.]), dofs=[("turn", "side", np.array([1., 0, 0]), -30, 30)]), "Arm": dict(up="Root", at=np.array([3., 0, 3]), dofs=[("turn", "front", np.array([0, 1., 0]), -90, 90)]), "Elbow": dict(up="Arm", at=np.array([5., 0, 3]), dofs=[("turn", "front", np.array([0, 1., 0]), -90, 0)])}
    def crate(c, h): X = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * h + c; return X[np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4], [1, 5, 7], [1, 7, 3]])]
    head, sword = crate([0, 0, 6], [1, 1, 1]), crate([7.2, 0, 3], [1.8, .02, .1]); a, b = [k.ravel() for k in np.meshgrid(range(12), range(12))]; at = lambda T, M: T @ M[:3, :3].T + M[:3, 3]      # a blade as thin as paper
    def meet(P): G = rig.pose(J, P); s = size(cut(at(head, G["Head"])[a], at(sword, G["Elbow"])[b]))[0]; return [dict(parts=["Head", "Sword"], bones=["Head", "Elbow"], depth=s)] if s > .1 else []
    assert not any(meet({k: {"front": q}}) for k in ("Arm", "Elbow") for q in range(-90, 1, 5))      # each joint alone: nothing
    R, rate, _, _ = together(J, meet); assert R and .005 < rate < .5 and "`Elbow` front under" in R[0]["why"] and "`Arm` front under" in R[0]["why"], R; print("clash.py OK")      # both: the sword in the head
if __name__ == "__main__": test()
