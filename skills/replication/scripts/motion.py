"""A movement for a rigged model: keys on a few joints, the rest worked out (wheels that roll, feet that stay down, chains and cloth that lag), measured, then shown.
python motion.py anim.json out [--fast] [--quick]      out = the folder of rig.py. Writes out/anim/<name>/: report.json, draft.png, <name>.luau, sheet.png (LOOK AT IT), <name>.mp4
   --fast: the numbers and draft.png, the movement in grey, a few seconds, no 3D program: settle the poses and the timing here. --quick: a small film, 30 pictures a second, one side. Exit 2 while something is wrong. How to think a movement: references/motion.md. Self-test: python motion.py

anim.json. A joint and its way as in rig.json: "Barrel", "Arm_R.front", "Root.slide_front". Times in seconds, turns in degrees, slides in the units of the model.
{"name": "Fire", "seconds": 3.2, "loop": false,
 "from": {"file": "clip.mp4", "at": [2.1, 5.3]},      REQUIRED: the clip or the picture that is copied. Never invented. {"words": "..."}: only when the person wrote, without a reference, that you may invent it; their own words
 "what": "one sentence: what it does, and why", "force": "where the force starts, by where it goes, where it ends",
 "seen": "the video or the page looked at, and what was timed on it; or: known, why",
 "metre": .24,      how long one unit of the model is, in metres: gives the weight of things (gravity). A man of 6 units: .3
 "keys": {"Barrel": [[0, 0], [.4, 0, "kick"], [.5, -2], [1.1, 0]]},      [time, value, how]. Nothing: smooth, never past the key. "kick": leaves at full speed (a shot, a jump). "hit": arrives at full speed (a blow, a foot that lands). "line": straight to the next. "hold": stays, then jumps
 "roll": {"Wheel_*": "Root.slide_front"},      turned by the distance, from the radius found by rig.py. A number after a space changes it: "Root.slide_front -1"
 "swing": {"Chain_*": {"hz": 1.6, "calm": .12, "hang": 1}},      what hangs or bends: hz its own beat, calm 0 (never stops) to 1 (dead), hang 1 it hangs, 0 it only bends. "less": {"front": .4} a part of its range that way (a cape hardly bends sideways). Worked out from what carries it, on top of its keys
 "feet": {"Boot_L": {"legs": ["Leg_L", "Knee_L", "Boot_L"], "down": [[0, .62]]}},      from when to when it stands. It stays where it landed, and the hips come down or up for it. With a speed it rolls: heel, flat, toe
 "speed": 1.9,      how fast the game moves the model forward, units per second: a foot that stands goes back at this speed
 "hits": {"Axe": .62},      a blow: the part, the moment it lands
 "marks": {"Fire": .4},      moments for the sound, the damage, the smoke
 "machine": true,      nothing alive: it may stand still
 "views": [[-35, 12], [60, 8]]}      where one looks from: degrees round from the front, degrees up. Default: the side of the reference, and across"""
import sys; sys.dont_write_bytecode = True
import fnmatch, glob, json, math, os, shutil, struct, subprocess, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import clash, rig
HZ = 60

# ---- the rig as rig.py left it
def skeleton(out):
    rep = json.load(open(os.path.join(out, "rig/rig.json"), encoding="utf8")); J = {k: dict(up=j["up"], at=np.array(j["at"], float), tail=np.array(j["tail"], float), kind=j["kind"], radius=j.get("radius"), part=j["part"], dofs=[(d[0], d[1], np.array(d[2], float), d[3], d[4]) for d in j["dofs"]]) for k, j in rep["joints"].items()}
    return rep, J
def skin_of(path):
    """{part: (points, names of its bones, weights)} and {part: faces} of a rigged.glb, in the space of the model (Z up)."""
    b = open(path, "rb").read(); n = struct.unpack("<I", b[12:16])[0]; g = json.loads(b[20:20 + n]); raw = b[28 + n:]; R, F = {}, {}
    def acc(i):
        a = g["accessors"][i]; v = g["bufferViews"][a["bufferView"]]; k = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]; t = {5121: "<u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}[a["componentType"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0); s = v.get("byteStride", 0); w = np.dtype(t).itemsize * k
        return np.frombuffer(raw, t, a["count"] * k, o).reshape(-1, k) if not s or s == w else np.stack([np.frombuffer(raw, t, k, o + s * q) for q in range(a["count"])])
    for q in g["nodes"]:
        if "mesh" not in q or "skin" not in q: continue
        B = [g["nodes"][i]["name"] for i in g["skins"][q["skin"]]["joints"]]; V, W, I, at_ = [], [], [], 0
        for p in g["meshes"][q["mesh"]]["primitives"]:
            A = p["attributes"]; v, jn, w = acc(A["POSITION"]).astype(float), acc(A["JOINTS_0"]).astype(int), acc(A["WEIGHTS_0"]).astype(float); w = w / (255 if A and g["accessors"][A["WEIGHTS_0"]]["componentType"] == 5121 else 65535 if g["accessors"][A["WEIGHTS_0"]]["componentType"] == 5123 else 1); m = np.zeros((len(v), len(B))); np.add.at(m, (np.arange(len(v))[:, None], jn), w); I.append(acc(p["indices"]).reshape(-1, 3).astype(int) + at_); at_ += len(v); V.append(v[:, [0, 2, 1]] * [1, -1, 1]); W.append(m)
        V, W = np.concatenate(V), np.concatenate(W); use = np.nonzero(W.any(0))[0]; _, i, back = np.unique(np.c_[V, W[:, use]].round(5), axis=0, return_index=True, return_inverse=True); k = q["name"].removesuffix("_Geo"); R[k] = (V[i], [B[u] for u in use], W[i][:, use]); F[k] = back.ravel()[np.concatenate(I)]
    return R, F
def way(J, key):
    """"Arm_R.front" -> (joint, dof). The name of the joint alone: its first way."""
    k, _, d = key.partition("."); return (k, d or J[k]["dofs"][0][1]) if k in J and J[k]["dofs"] and (not d or d in [q[1] for q in J[k]["dofs"]]) else None
def names(J, pat): return [k for k in J if fnmatch.fnmatchcase(k, pat) and J[k]["dofs"]]

# ---- the curves
def curve(K, t, loop=0):
    """The value at each time t of keys [time, value, how]: smooth, never past a key; "kick" leaves fast, "hit" arrives fast."""
    K = sorted((k[0], k[1], k[2] if len(k) > 2 else "") for k in K)
    if loop and len(K) > 1:
        if K[-1][0] > loop - 1e-6 and K[0][0] < 1e-6: K = K[:-1]
        K = [(a - loop, b, c) for a, b, c in K] + K + [(a + loop, b, c) for a, b, c in K]
    x, y, h = np.array([k[0] for k in K]), np.array([k[1] for k in K], float), [k[2] for k in K]
    if len(x) == 1: return np.full(len(t), y[0])
    w, s = np.diff(x), np.diff(y) / np.maximum(np.diff(x), 1e-9); m = np.zeros(len(x))
    for i in range(1, len(x) - 1):
        if s[i - 1] * s[i] > 0: a, b = 2 * w[i] + w[i - 1], w[i] + 2 * w[i - 1]; m[i] = (a + b) / (a / s[i - 1] + b / s[i])      # Fritsch and Carlson: between two keys it never goes past them
    i = np.clip(np.searchsorted(x, t, "right") - 1, 0, len(w) - 1); u = np.clip((t - x[i]) / w[i], 0, 1); m0, m1 = m[i].copy(), m[i + 1].copy()
    for q in range(len(w)):
        z = i == q
        if h[q] == "kick": m0[z] = 2.6 * s[q]
        if h[q + 1] == "hit": m1[z] = 2 * s[q]
        if h[q] == "kick" and h[q + 1] == "hit" or h[q] == "line": m0[z] = m1[z] = s[q]
        if h[q] == "hit": m0[z] = 0 if s[q] * (s[q - 1] if q else 0) <= 0 else m0[z] * .3
        if h[q + 1] == "kick": m1[z] = 0
    v = y[i] * (2 * u ** 3 - 3 * u ** 2 + 1) + w[i] * m0 * (u ** 3 - 2 * u ** 2 + u) + y[i + 1] * (3 * u ** 2 - 2 * u ** 3) + w[i] * m1 * (u ** 3 - u ** 2)
    for q in range(len(w)):
        if h[q] == "hold": v = np.where((i == q) & (u < 1), y[q], v)
    return v
def frames(J, C):
    """All the poses at once: {joint: (n, 4, 4)} for C = {(joint, way): (n,)}."""
    n = max([len(v) for v in C.values()] or [1]); G = {}; E = np.broadcast_to(np.eye(4), (n, 4, 4))
    for k, j in J.items():
        R, t, move = np.broadcast_to(np.eye(3), (n, 3, 3)), np.zeros((n, 3)), False
        for kind, name, ax, _, _ in j["dofs"]:
            q = C.get((k, name))
            if q is None or not np.any(q): continue
            move = True
            if kind == "slide": t = t + q[:, None] * ax
            else: x, y, z = rig.unit(ax); a = np.radians(q)[:, None, None]; X = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); R = R @ (np.eye(3) + np.sin(a) * X + (1 - np.cos(a)) * X @ X)
        if move: M = np.tile(np.eye(4), (n, 1, 1)); M[:, :3, :3] = R; M[:, :3, 3] = j["at"] + t - R @ j["at"]; G[k] = G[j["up"]] @ M if j["up"] else M
        else: G[k] = G[j["up"]] if j["up"] else E
    return G
def at(G, p): return np.einsum("nij,j->ni", G[:, :3, :3], np.asarray(p, float)) + G[:, :3, 3]
def cloud(S, G): V, B, W = S; return sum(W[:, i][None, :, None] * (np.einsum("nij,kj->nki", G[b][:, :3, :3], V) + G[b][:, None, :3, 3]) for i, b in enumerate(B))
def slope(v, loop, k=1):
    """Speed, by differences; round the corner in a loop."""
    for _ in range(k): v = (np.roll(v, -1, 0) - np.roll(v, 1, 0)) * HZ / 2 if loop else np.gradient(v, 1 / HZ, axis=0)
    return v

# ---- what is worked out
def swing(J, C, A, n, loop, metre):
    """What hangs or bends follows late: a weight on a spring, pushed by what carries it. Parents first."""
    todo = [(k, next(v for p, v in A["swing"].items() if fnmatch.fnmatchcase(k, p))) for k in J if J[k]["dofs"] and any(fnmatch.fnmatchcase(k, p) for p in A.get("swing", {}))]; g = 9.81 / metre; deep = {}
    for k, s in todo:
        j = J[k]; deep[k] = d_ = deep.get(j["up"], -1) + 1; G = frames(J, C); U = G[j["up"]]; p = at(U, j["at"]); acc = slope(slope(p, loop), loop); rest = j["tail"] - j["at"]; r = np.einsum("nij,j->ni", U[:, :3, :3], rest); w = 2 * math.pi * s.get("hz", 1.5) * (1 + .45 * d_); z = min(.7, s.get("calm", .15) + .18 * d_); hang = s.get("hang", 1.)      # link after link quicker and calmer: with the same beat each one would excite the next for ever
        dR = np.einsum("nij,nkj->nik", np.roll(U, -1, 0)[:, :3, :3], np.roll(U, 1, 0)[:, :3, :3]) if loop else np.einsum("nij,nkj->nik", U[np.minimum(np.arange(n) + 1, n - 1)][:, :3, :3], U[np.maximum(np.arange(n) - 1, 0)][:, :3, :3]); om = np.stack([dR[:, 2, 1] - dR[:, 1, 2], dR[:, 0, 2] - dR[:, 2, 0], dR[:, 1, 0] - dR[:, 0, 1]], 1) * HZ / 4; al = slope(om, loop)
        for kind, name, ax, lo, hi in j["dofs"]:
            if kind == "slide": continue
            u = np.einsum("nij,j->ni", U[:, :3, :3], ax); L = max(np.linalg.norm(np.cross(ax, rest)), 1e-6); arm = np.cross(u, r) / L; arm0 = np.cross(ax, rest) / L; down = np.array([0, 0, -1.])
            want = (hang * ((arm @ down) - arm0 @ down) - (arm * acc).sum(1) / g) * w * w - (al * u).sum(1)      # in radians per second squared: gravity, the push of what carries it, its turning
            q = v = 0.; X = np.zeros(n); sub = 4; key = np.radians(C.get((k, name), np.zeros(n))); q_ = s.get("less", {}).get(name, 1); l, h = math.radians(lo) * q_, math.radians(hi) * q_; cap = 3 * max(-l, h) * w * w; want = np.clip(want, -cap, cap)      # a shot is one picture long: uncapped, a chain would fly round
            for turn in range(4 if loop else 1):
                for i in range(n):
                    X[i] = q
                    for _ in range(sub):
                        v += (want[i] - w * w * q - 2 * z * w * v) / HZ / sub; q += v / HZ / sub
            X = X + key; C[k, name] = np.degrees(np.where(X > 0, h * np.tanh(X / max(h, 1e-6)), l * np.tanh(X / min(l, -1e-6))))      # the end of the range is soft
    return [k for k, _ in todo]
def solve(res, x, l, h, tries=14):
    """The angles that make res smallest, inside their ranges (damped least squares)."""
    x = np.clip(x, l, h); e, lam = res(x), 1e-2
    for _ in range(tries):
        Jc = np.stack([(res(x + d) - e) / .05 for d in np.eye(len(x)) * .05], 1); lock = ((x <= l + 1e-9) & (Jc.T @ e > 0)) | ((x >= h - 1e-9) & (Jc.T @ e < 0)); Jc[:, lock] = 0; s = np.linalg.solve(Jc.T @ Jc + lam * np.eye(len(x)), -Jc.T @ e); y = np.clip(x + s, l, h); e_ = res(y)
        if e_ @ e_ < e @ e - 1e-9: x, e, lam = y, e_, lam * .3
        else: lam *= 6
        if lam > 1e5 or np.abs(s).max() < 1e-3: break
    return x
def stand(J, C, A, S, n, loop, floor, H, front):
    """Feet that stand stay where they landed: first the height of the hips and both legs together, then each leg for that height. In the air the difference dies away."""
    F = A.get("feet") or {}; rep = {}; T = np.arange(n) / HZ; dur = n / HZ; ez = np.array([0, 0, 1.]); front = np.asarray(front, float); v = A.get("speed", 0) * front; U = 100 / H
    if not F: return rep
    def sole(f):
        P = [V[(W[:, [B.index(f)]].sum(1) > .6)] for V, B, W in S.values() if f in B]; P = np.concatenate([p for p in P if len(p)]); lo = P[:, 2].min(); P = P[P[:, 2] < lo + .03 * H]; d = [P[i] for i in {int(np.argmax(P @ np.array(v))) for v in ((1, 1, 0), (1, -1, 0), (-1, 1, 0), (-1, -1, 0))}]; return np.array(d), float(lo)
    ease = lambda u: np.clip(u, 0, 1) ** 2 * (3 - 2 * np.clip(u, 0, 1)); G = frames(J, C); Z = {f: sole(f) for f in F}; on, held, L = {}, {}, {}
    for f, q in F.items():
        m = np.zeros(n, bool)
        for a, b in q["down"]: m |= ((T >= a - 1e-6) & (T <= b + 1e-6)) | (loop and ((T + dur >= a - 1e-6) & (T + dur <= b + 1e-6)))
        P0, lo = Z[f]; on[f] = m; k_ = len(P0); held[f] = np.zeros((n, k_), bool); want = np.tile(P0 * 0 + floor * ez + (P0[:, 2:] - lo) * ez, (n, 1, 1)); wt = np.zeros((n, k_)); idx = np.nonzero(m)[0]; runs = np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1) if len(idx) else []
        if loop and len(runs) > 1 and runs[0][0] == 0 and runs[-1][-1] == n - 1: runs = [np.r_[runs[-1], runs[0] + n]] + runs[1:-1]
        for r in runs:      # where it stands: where the keys put it in the middle of the step, flat, and it goes back with the ground
            mid = r[len(r) // 2]; c = np.stack([at(G[f], p)[mid % n] for p in P0]); a, b = (P0 - P0.mean(0))[:, :2], (c - c.mean(0))[:, :2]; R2 = rig.spinmat(ez, math.degrees(math.atan2((a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum(), (a * b).sum()))); y = c.mean(0) * [1, 1, 0] + (P0 - P0.mean(0)) @ R2.T * [1, 1, 0]; fw = P0 @ front; toe = fw > fw.mean(); s = np.arange(len(r)) / max(1, len(r) - 1); w = np.where(toe, ease(s / .14)[:, None], 1 - ease((s - .6) / .2)[:, None]) if A.get("speed") and len(r) > 6 else np.ones((len(r), k_))      # a foot rolls: heel first, then flat, then the toe alone
            for i, w_ in zip(r, w): want[i % n, :, :2] = (y - v * (i - mid) / HZ)[:, :2]; wt[i % n] = w_; held[f][i % n] = w_ > .97
        D = [(k, d) for k in q["legs"] for d in J[k]["dofs"]]; Kn = q["legs"]; chain = {k: dict(J[k], up=Kn[i - 1] if i else None) for i, k in enumerate(Kn)}; L[f] = dict(D=D, chain=chain, top=J[Kn[0]]["up"], want=want, wt=wt, base=np.stack([C.get((k, d[1]), np.zeros(n)) for k, d in D], 1), lo=np.array([d[3] for _, d in D]), hi=np.array([d[4] for _, d in D]))
    def foot(f, i, x, dz):
        """How far the sole is from where it must be, in % of the height: the points that stand, and what is under the floor."""
        q = L[f]; Q = {}
        for (k, d), a in zip(q["D"], x): Q.setdefault(k, {})[d[1]] = a
        M = (G[q["top"]][i] if q["top"] else np.eye(4)) @ rig.pose(q["chain"], Q)[f]; u = Z[f][0] @ M[:3, :3].T + M[:3, 3] + dz * ez - q["want"][i]; w = q["wt"][i]; return np.r_[(u[:, :2] * w[:, None]).ravel(), np.where(u[:, 2] < 0, u[:, 2], u[:, 2] * w)] * U
    up = next((d for d in J["Root"]["dofs"] if d[1] == "slide_up"), None); z0 = C.get(("Root", "slide_up"), np.zeros(n)); dz = np.zeros(n); order = [*range(n)] * (2 if loop else 1)
    if up:
        x = None; hip = np.full(n, np.nan)
        for i in order:
            fs = [f for f in F if on[f][i]]
            if not fs: x = None; continue
            nd = [len(L[f]["D"]) for f in fs]; cut_ = np.cumsum([1] + nd); q0 = np.concatenate([[0.]] + [L[f]["base"][i] for f in fs]); lo, hi = np.concatenate([[(up[3] - z0[i]) * U]] + [L[f]["lo"] for f in fs]), np.concatenate([[(up[4] - z0[i]) * U]] + [L[f]["hi"] for f in fs]); st = np.r_[x if x is not None else 0., q0[1:]]
            x_ = solve(lambda y: np.concatenate([foot(f, i, y[a: b], y[0] / U) for f, a, b in zip(fs, cut_, cut_[1:])] + [(y - q0) * np.r_[.02, [.01] * (len(y) - 1)]]), st, lo, hi); hip[i] = x_[0] / U; x = x_[0]
        k = np.nonzero(~np.isnan(hip))[0]; dz = np.interp(np.arange(n), np.r_[k - n, k, k + n] if loop else k, np.tile(hip[k], 3) if loop else hip[k])
        for _ in range(6): dz = (np.roll(dz, 1) + 2 * dz + np.roll(dz, -1)) / 4 if loop else np.convolve(np.pad(dz, 1, "edge"), [.25, .5, .25], "valid")
        C["Root", "slide_up"] = np.clip(z0 + dz, up[3], up[4]); dz = C["Root", "slide_up"] - z0; rep["hips"] = [round(float(dz.min()), 3), round(float(dz.max()), 3)]
    for f, q in L.items():
        fix = np.zeros_like(q["base"]); x = None; worst = 0.
        for i in order:
            if not on[f][i]: x = None; continue
            q0 = q["base"][i]; pre = q0 if x is None else x; x = solve(lambda y: np.r_[foot(f, i, y, dz[i]), (y - q0) * .004, (y - pre) * .008], pre, q["lo"], q["hi"]); fix[i] = x - q0; worst = max(worst, float(np.abs(foot(f, i, x, dz[i])).max()))
        for i in np.nonzero(~on[f])[0]:      # in the air: what was changed on the ground dies away, from both sides
            a = next((d for d in range(1, n) if (loop or i - d >= 0) and on[f][(i - d) % n]), None); b = next((d for d in range(1, n) if (loop or i + d < n) and on[f][(i + d) % n]), None); full = a + b if a and b else .3 * HZ; w = np.zeros(len(q["D"]))
            if a: w += fix[(i - a) % n] * (1 - ease(a / full))
            if b: w += fix[(i + b) % n] * (1 - ease(b / full))
            q0 = np.clip(q["base"][i] + w, q["lo"], q["hi"]); e = foot(f, i, q0, dz[i]); fix[i] = (solve(lambda y: np.r_[foot(f, i, y, dz[i]), (y - q0) * .03], q0, q["lo"], q["hi"]) if np.abs(e).max() > .2 else q0) - q["base"][i]
        for m, (k, d) in enumerate(q["D"]): C[k, d[1]] = np.clip(q["base"][:, m] + fix[:, m], d[3], d[4])
        rep[f] = dict(away=round(worst, 2), down=int(on[f].sum()))
    rep["on"] = on; rep["sole"] = Z; rep["held"] = held; return rep

# ---- the whole movement, and its numbers
def build(A, rep, J, S):
    """C = {(joint, way): values, 60 a second}, what is wrong, what to know."""
    n = int(round(A["seconds"] * HZ)) + (not A.get("loop")); loop = bool(A.get("loop")); T = np.arange(n) / HZ; C, bad, note = {}, [], []; dur = A["seconds"] if loop else 0; dof = {(k, d[1]): d for k, j in J.items() for d in j["dofs"]}
    for q in ("what", "force", "seen"): str(A.get(q) or "").strip(" ?") or bad.append(f'"{q}" is empty: say it before the first key')
    for key, K in A.get("keys", {}).items():
        L = [w for k in ([key.partition(".")[0]] if "*" not in key else names(J, key.partition(".")[0])) if (w := way(J, k + ("." + key.partition(".")[2] if "." in key else "")))]
        if not L: bad.append(f"KEY {key}: no such joint or way. Joints: {', '.join(k for k in J if J[k]['dofs'])}"); continue
        for w in L:
            C[w] = curve(K, T, dur); d = dof[w]; o = [k for k in K if d[1] != "spin" and not d[3] - 1e-6 <= k[1] <= d[4] + 1e-6]; o and bad.append(f"RANGE {w[0]}.{w[1]}: {o[0][1]:g} at {o[0][0]:g} s, the joint goes from {d[3]:g} to {d[4]:g}"); C[w] = C[w] if d[1] == "spin" else np.clip(C[w], d[3], d[4]); s = [b[0] for a, b in zip(sorted(K), sorted(K)[1:]) if abs(b[1] - a[1]) > 120 and d[0] == "turn" and d[1] != "spin"]; s and note.append(f"{w[0]}.{w[1]}: more than 120 degrees between two keys at {s[0]:g} s, put one between")
    size, floor, front = rep["size"], rep["floor"], np.array(rep["front"], float); own = [n_ for n_ in S if "Ground" not in S[n_][1]]; H = float(max(S[q][0][:, 2].max() for q in own) - floor); metre = A.get("metre") or 1.7 / H
    st = stand(J, C, A, S, n, loop, floor, H, front)
    for p, src in A.get("roll", {}).items():
        a, _, f = str(src).partition(" "); w = way(J, a)
        for k in names(J, p):
            if not w or J[k]["radius"] is None: bad.append(f"ROLL {k}: it does not spin, or {a} does not exist"); continue
            C[k, "spin"] = C.get((k, "spin"), 0) + np.degrees(C.get(w, np.zeros(n)) / J[k]["radius"]) * float(f or 1)
    soft = swing(J, C, A, n, loop, metre); G = frames(J, C); R = dict(name=A["name"], seconds=A["seconds"], frames=n)
    # turns: jumps, stillness, the loop
    turn = {w: v for w, v in C.items() if dof[w][0] == "turn"}; speed = {w: np.abs(slope(v, loop)) for w, v in turn.items()}; st_ = {w: float(np.abs(np.diff(v)).max()) for w, v in turn.items() if w[1] != "spin" and len(v) > 1}; w = max(st_, key=st_.get, default=None); R["biggest_step"] = [f"{w[0]}.{w[1]}", round(st_[w], 1)] if w else None
    if w and st_[w] > 30: bad.append(f"JUMP {w[0]}.{w[1]}: {st_[w]:.0f} degrees in one picture at {np.abs(np.diff(turn[w])).argmax() / HZ:.2f} s. One key more, or more time")
    moving = np.max([*speed.values(), *(np.abs(slope(v, loop)) / size * 300 for w, v in C.items() if dof[w][0] == "slide")] or [np.zeros(n)], axis=0); still = moving < 4; run = best = 0; end = n - 1 - int(np.argmax(~still[::-1])) if (~still).any() else 0
    for i in range(end): run = run + 1 if still[i] else 0; best = max(best, run)
    R["still_for"] = round(best / HZ, 2)
    if best / HZ > .3 and not A.get("machine"): bad.append(f"FROZEN for {best / HZ:.2f} s: something alive always moves a little (breath, weight, head)")
    if loop: gap = max([abs(float(v[0] - v[-1])) - abs(float(v[1] - v[0])) * 1.5 for w, v in turn.items() if w[1] != "spin"] or [0]); R["loop_gap"] = round(gap, 2); gap > 2 and bad.append(f"LOOP: {gap:.1f} degrees between the last picture and the first")
    # the ground
    P = {q: cloud((S[q][0][:: max(1, len(S[q][0]) // 250)], S[q][1], S[q][2][:: max(1, len(S[q][0]) // 250)]), G) for q in own}; low = {q: float(p[..., 2].min() - floor) for q, p in P.items()}; q = min(low, key=low.get); R["lowest"] = [q, round(low[q] / H * 100, 2)]
    if low[q] < -.012 * H: bad.append(f"UNDER THE FLOOR: {q}, {-low[q] / H:.1%} of the height, at {P[q][..., 2].min(1).argmin() / HZ:.2f} s")
    if st.get("on"):
        R["feet"] = {}
        for f, m in st["on"].items():
            p = np.stack([at(G[f], x) for x in st["sole"][f][0]], 1); s = 0.; idx = np.nonzero(m)[0]; vel = A.get("speed", 0) * front / HZ
            runs = np.split(idx, np.nonzero(np.diff(idx) > 1)[0] + 1) if len(idx) else []
            for r in runs:
                z = p[r] + vel * (np.arange(len(r)))[:, None, None]
                for c in range(p.shape[1]): h = z[st["held"][f][r, c], c]; s = max(s, float(np.linalg.norm(h - h[len(h) // 2], axis=1).max()) if len(h) else 0.)
            R["feet"][f] = dict(slides=round(s / H * 100, 2), solved_to=st[f]["away"]); s > .012 * H and bad.append(f"FOOT {f} slides {s / H:.1%} of the height while it stands (seen from 1.2 %). It cannot reach: shorter steps (\"speed\"), more bend in the knee, or a shorter time down"); .006 * H < s <= .012 * H and note.append(f"foot {f} slides {s / H:.1%} of the height: just under what the eye sees")
    # blows: full speed at the contact, then a stop
    for q, when in A.get("hits", {}).items():
        if q not in S: bad.append(f"HIT {q}: no such part"); continue
        V = S[q][0]; tip = V[np.linalg.norm(V - J[S[q][1][0]]["at"], axis=1).argmax()]; g = G[S[q][1][int(S[q][2].sum(0).argmax())]]; p = at(g, tip); v = np.linalg.norm(slope(p, loop), axis=1); i = int(round(when * HZ)); a, b = v[max(0, i - 3): i + 1].max(), v[max(0, i - int(.35 * HZ)): i + 1].max(); hold = 0
        while i + 2 + hold < n and v[i + 2 + hold] < .25 * a: hold += 1
        R.setdefault("hits", {})[q] = dict(speed_at_contact=round(float(a / max(b, 1e-9)), 2), units_per_second=round(float(a), 1), rests=round(hold / HZ, 2)); a < .8 * b and bad.append(f"SOFT HIT {q}: at the contact it has only {a / b:.0%} of its top speed: \"hit\" on the last key of the joints that strike"); hold < 3 and note.append(f"{q} does not rest after the blow ({hold / HZ:.2f} s): .07 to .13 s make it heavy")
    # a big gesture takes the whole body
    kids = {k: [q for q in J if J[q]["up"] == k] for k in J}; limb = [k for k in J if J[k]["kind"] in ("ball", "hinge") and not kids[k]]; body = [k for k in J if sum(1 for q in kids[k]) > 1 and J[k]["dofs"]]; big = max([float(np.ptp(v)) for (k, _), v in turn.items() if k not in body and dof[k, _][1] != "spin"] or [0]); mine = {k: max([float(np.ptp(v)) for (q, _), v in C.items() if q == k] or [0]) for k in body}; R["body"] = {k: round(v, 1) for k, v in mine.items()}
    if not A.get("machine") and big > 40 and sum(v > (3 if k != "Root" else .01 * size) for k, v in mine.items()) < 2: bad.append(f"ONLY THE LIMB MOVES: {big:.0f} degrees somewhere, and the body stays ({R['body']}). Hips and chest start it")
    # through each other
    sol = rep.get("solid"); hit = {}
    if "pairs" not in (sol or {}): bad.append("NOT CHECKED: this rig was made by an older rig.py, nothing says what goes through what. Run rig.py again")
    elif sol["pairs"]:
        B_, ok = clash.ready(sol, J), []
        for i in range(0, n, 2):
            for w, d in clash.meets(B_, {k: G[k][i] for k in J}).items(): hit.setdefault(w, []).append((i / HZ, d))
        for w, L in hit.items(): bad.append(f"THROUGH {w} from {L[0][0]:.2f} to {L[-1][0]:.2f} s, a cut of {max(d for _, d in L) / size:.1%} of the size")
    R["through"] = {w: [L[0][0], L[-1][0]] for w, L in hit.items()}; R["swings"] = soft
    return C, bad, note, R

# ---- what the person gets: numbers in a file, played without sending anything
def thin(v, tol):
    """The fewest keys, straight between them, never further than tol from the curve."""
    keep = {0, len(v) - 1}; todo = [(0, len(v) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        e = np.abs(v[a: b + 1] - np.interp(np.arange(a, b + 1), [a, b], [v[a], v[b]])); i = int(e.argmax())
        if e[i] > tol: keep.add(a + i); todo += [(a, a + i), (a + i, b)]
    return sorted(keep)
def luau(A, C, J, size):
    rows = []; dof = {(k, d[1]): d for k, j in J.items() for d in j["dofs"]}; loop = A.get("loop")
    for (k, w), v in C.items():
        if not np.any(np.abs(v) > 1e-6): continue
        v = np.r_[v, v[0] + (360 * round((v[-1] - v[0]) / 360) if w == "spin" else 0)] if loop else v; K = thin(v, .12 if dof[k, w][0] == "turn" else 2e-4 * size); rows.append(f"\t\t[{json.dumps(k + '.' + w)}] = \"{' '.join(f'{i} {v[i]:.5g}' for i in K)}\",")
    text = open(os.path.join(HERE, "motion.luau"), encoding="utf8").read()
    for a, b in (("%NAME%", A["name"]), ("%WHAT%", str(A.get("what", "")).replace("\n", " ")), ("%SECONDS%", f"{A['seconds']:g}"), ("%LOOP%", str(bool(loop)).lower()), ("%SPEED%", f"{A.get('speed', 0):g}"), ("%MARKS%", ", ".join(f"[{json.dumps(k)}] = {v:g}" for k, v in A.get("marks", {}).items())), ("%TRACKS%", "\n".join(rows))): text = text.replace(a, b)
    return text

# ---- the pictures
def stage(Q, lit, c, front, mid, size):
    """The REAL model on stage: the materials, the lamps, the sky and the colours of the final scene. Gives where the reference is seen from, and light(d): the lamps turn with the eye."""
    import bpy
    from mathutils import Matrix, Vector
    S = bpy.context.scene; S.render.engine = "BLENDER_EEVEE"; LIT = None; turned = bpy.data.objects.new("Lamps", None); S.collection.objects.link(turned); sky = []; c = c or {}
    if lit and os.path.isfile(lit):
        with bpy.data.libraries.load(lit) as (q, w): w.scenes = q.scenes[:1]
        LIT = w.scenes[0]
        for im in bpy.data.images:
            if im.source != "FILE" or im.packed_file or os.path.isfile(bpy.path.abspath(im.filepath)) or not im.filepath: continue
            q = os.path.basename(im.filepath.replace("\\", "/")); f_ = next((os.path.join(r, q) for up in (os.path.dirname(lit), os.path.dirname(os.path.dirname(lit))) for r, _, F_ in os.walk(up) if q in F_), None)
            if f_: im.filepath = f_; im.reload()
            else: print("PROBLEM PICTURE LOST", q)
    side = np.cross([0, 0, 1.], front); look = rig.unit(np.array(LIT.camera.matrix_basis)[:3, 2]) if LIT and LIT.camera else rig.unit(front + side * -.62 + np.array([0, 0, .42]))
    if not LIT:
        w = bpy.data.worlds.new("Sky"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .68, .78, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .75; S.world = w
        for q, e, c_ in (((.5, 0, .9), 3.2, (1, .95, .88)), ((-1.1, 0, -.9), 1.1, (.7, .8, 1))): l = bpy.data.lights.new("Sun", "SUN"); l.energy, l.color, l.angle = e, c_, .2; o = bpy.data.objects.new("Sun", l); S.collection.objects.link(o); o.rotation_euler = (Vector(look).to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(-q[0], 4, "X") @ Matrix.Rotation(q[2], 4, "Y")).to_euler(); o.parent = turned
    else:
        S.world = LIT.world; V = LIT.view_settings; [setattr(S.view_settings, q, getattr(V, q)) for q in ("view_transform", "look", "exposure", "gamma")]; sky.extend((n, n.inputs["Rotation"].default_value[2]) for n in (S.world.node_tree.nodes if S.world and S.world.node_tree else ()) if n.type == "MAPPING")
        for o in LIT.objects:
            if o.type == "LIGHT": S.collection.objects.link(o); o.parent = turned; o.matrix_parent_inverse = Matrix()
        kit = {o.name: o for o in LIT.objects if o.type == "MESH"}
        for n, o in Q.items():
            q = (c.get("split", {}).get(n) or {}).get("from", n); q = kit.get(rig.other_side(q) if c.get("swap_sides") else q); mats = [x.material for x in q.material_slots] if q else []
            if len(mats) < len(o.data.materials): continue
            for i in range(len(o.data.materials)): o.data.materials[i] = mats[i]
            if o.data.color_attributes: o.data.color_attributes[0].name = "Tint"
            elif q.data.color_attributes: o.data.color_attributes.new("Tint", "FLOAT_COLOR", "CORNER").data.foreach_set("color", [1.] * 4 * len(o.data.loops))
    def light(d): g = math.atan2(d[1], d[0]) - math.atan2(look[1], look[0]); turned.matrix_world = Matrix.Translation(Vector(mid)) @ Matrix.Rotation(g, 4, "Z") @ Matrix.Translation(-Vector(mid)); [n.inputs["Rotation"].__setattr__("default_value", (0, 0, z - g)) for n, z in sky]
    return dict(look=look, light=light)
def draft(A, C, od, rep, J, S, F):
    """The movement in grey, without a 3D program, in a few seconds: enough to judge the poses and the timing before the real film."""
    from PIL import Image, ImageDraw
    n = len(next(iter(C.values()))); T = [*A.get("marks", {}).values(), *A.get("hits", {}).values()]; near = {min(n - 1, max(0, round(s * HZ) + d)) for s in T for d in (0, 5)}; pick = sorted(near | {i for i in np.linspace(0, n - 1, 16).round().astype(int).tolist() if all(abs(i - q) > 3 for q in near)})[:20]; own = [q for q in S if "Ground" not in S[q][1]]; G = {k: g[pick] for k, g in frames(J, C).items()}; P = {q: cloud(S[q], G) for q in own}; X = np.concatenate([p.reshape(-1, 3) for p in P.values()]); mid = (X.min(0) + X.max(0)) / 2; f = np.array(rep["front"], float); views = [v or [-35, 14] for v in (A.get("views") or [None, [62, 8]])[:2]]; cw, ch, col = 384, 300, 6; rows = math.ceil(len(pick) / col); sheet = Image.new("RGB", (cw * col, (ch * rows + 8) * len(views)), (232, 234, 238)); tint = {q: np.array([[205, 208, 214], [186, 196, 214], [214, 198, 180], [190, 208, 190], [208, 188, 206], [180, 204, 208]][i % 6]) for i, q in enumerate(own)}
    for vi, (a, e) in enumerate(views):
        d = rig.unit((rig.spinmat([0, 0, 1], a) @ np.r_[f[:2], 0]) * math.cos(math.radians(e)) + np.array([0, 0, math.sin(math.radians(e))])); x = rig.unit(np.cross([0, 0, 1.], d)); y = np.cross(d, x); M = np.stack([x, y, d], 1); b = (X - mid) @ M; c = (b.min(0) + b.max(0)) / 2; k = min((cw - 30) / np.ptp(b[:, 0]), (ch - 60) / np.ptp(b[:, 1])); fl = (np.array([0, 0, rep["floor"] - mid[2]]) @ M)[1]
        for i, w in enumerate(pick):
            im = Image.new("RGB", (cw, ch), (232, 234, 238)); D = ImageDraw.Draw(im); Q = []; D.rectangle([0, ch / 2 + 10 - (fl - c[1]) * k, cw, ch], fill=(214, 217, 222))
            for q in own:
                p = (P[q][i] - mid) @ M; t = p[F[q]]; nn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); L = np.linalg.norm(nn, axis=1); s = nn[:, 2] > 1e-9; lit = np.clip(.42 + .58 * (nn @ rig.unit([-.45, .65, .6])) / np.maximum(L, 1e-12), .3, 1); t = np.stack([(t[..., 0] - c[0]) * k + cw / 2, ch / 2 + 10 - (t[..., 1] - c[1]) * k, t[..., 2]], 2); Q += [(z, xy, tuple(cc)) for z, xy, cc in zip(t[s][..., 2].mean(1), t[s][..., :2].reshape(-1, 6).tolist(), (tint[q] * lit[s, None]).astype(int).tolist())]
            [D.polygon(xy, fill=cc) for _, xy, cc in sorted(Q, key=lambda v: v[0])]; m = [k_ for k_, s in {**A.get("marks", {}), **A.get("hits", {})}.items() if abs(round(s * HZ) - w) < 1]; D.text((10, 8), f"{w / HZ:.2f} s  {' '.join(m)}", fill=(200, 60, 20) if m else (60, 66, 80)); D.rectangle([0, 0, cw - 1, ch - 1], outline=(190, 194, 202)); sheet.paste(im, (i % col * cw, vi * (ch * rows + 8) + i // col * ch))
    p = os.path.join(od, "draft.png"); sheet.save(p); return p
def snowy(a):
    """a: the model alone, (h, w, rgba) from 0 to 1. True: it stands out more on a light wall than on a night one. The sum of present.palette, without its library."""
    m = a[..., 3] > .8; edge = m & ~np.all([np.roll(m, d, x) for x in (0, 1) for d in (-3, 3)], 0); c = a[..., :3][edge if edge.any() else m]; c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); L = np.cbrt(c @ [.2126, .7152, .0722]); return bool(np.quantile(np.abs(L - .93), .2) >= np.quantile(np.abs(L - .27), .2))
def floor_of(mid, z, size, colour):
    """The floor, the colour of the wall, that fades away round the model: without a floor nobody sees a foot slide."""
    import bpy
    r = 2.4 * size; me = bpy.data.meshes.new("Floor"); me.from_pydata([(mid[0] + x * r, mid[1] + y * r, z - 1e-3 * size) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(0, 1, 2, 3)]); o = bpy.data.objects.new("Floor", me); bpy.context.scene.collection.objects.link(o); m = bpy.data.materials.new("Floor"); m.use_nodes = True; T = m.node_tree; N, k = T.nodes, T.links.new; b = N["Principled BSDF"]; b.inputs["Base Color"].default_value = (*colour, 1); b.inputs["Roughness"].default_value = .8; b.inputs["Specular IOR Level"].default_value = .15; g = N.new("ShaderNodeNewGeometry"); v = N.new("ShaderNodeVectorMath"); v.operation = "DISTANCE"; v.inputs[1].default_value = (mid[0], mid[1], z); w = N.new("ShaderNodeMapRange"); w.interpolation_type = "SMOOTHERSTEP"; w.inputs[1].default_value, w.inputs[2].default_value, w.inputs[3].default_value, w.inputs[4].default_value = .45 * size, 1.5 * size, 1, 0; k(g.outputs["Position"], v.inputs[0]); k(v.outputs["Value"], w.inputs[0]); k(w.outputs[0], b.inputs["Alpha"]); m.surface_render_method = "BLENDED"; me.materials.append(m); return b.inputs["Base Color"]
def shoot(a):
    """In Blender: the frames of job.json, the real model under the lamps of the reference."""
    import bpy
    from mathutils import Matrix, Vector
    job = json.load(open(a[0], encoding="utf8")); rep, J = skeleton(job["out"]); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.path.join(job["out"], "rigged.glb")); S = bpy.context.scene; bpy.context.view_layer.update(); R = next(o for o in bpy.data.objects if o.type == "ARMATURE"); Q = {o.name[:-4]: o for o in bpy.data.objects if o.type == "MESH" and o.name.endswith("_Geo")}
    for o in bpy.data.objects:
        if o.type == "MESH" and o not in Q.values(): o.hide_render = True
    RW = np.array(R.matrix_world); Ri = np.linalg.inv(RW); loc = {k: np.array(R.data.bones[k].matrix_local) for k in J}; size = rep["size"]; f = np.array(rep["front"], float); S.render.film_transparent = True; S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_mode = "RGBA"; S.render.image_settings.compression = 15; S.view_settings.view_transform = "Standard"
    conf = json.load(open(job["conf"], encoding="utf8")) if job.get("conf") else {}; L = stage(Q, job.get("scene"), conf, f, np.array(job["mid"]), size); S.eevee.taa_render_samples = job["samples"]
    K = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye")); S.collection.objects.link(K); S.camera = K; K.data.type = "ORTHO"; K.data.clip_end = 100 * size; K.data.clip_start = 1e-3 * size; S.render.resolution_x, S.render.resolution_y = job["res"]; look = L["look"]; sd = job["shots"]; os.makedirs(sd, exist_ok=True)
    sides = [look if v is None else (lambda t, e: np.array(rig.spinmat([0, 0, 1], t) @ np.r_[f[:2], 0]) * math.cos(e) + np.array([0, 0, math.sin(e)]))(v[0], math.radians(v[1])) for v in job["views"]]
    lamps = []
    for q in job.get("lamps", []): b = bpy.data.lights.new("Flash", "POINT"); b.color = q["colour"]; b.shadow_soft_size = q["size"]; o = bpy.data.objects.new("Flash", b); S.collection.objects.link(o); lamps.append((b, o, q)); b.energy = 0
    for vi, d in enumerate(sides):
        d = rig.unit(d); L["light"](d); q = Vector(d).to_track_quat("Z", "Y"); M = np.array(q.to_matrix()); X = np.array(job["hull"]); b = (X - job["mid"]) @ M; m = (b.min(0) + b.max(0)) / 2; w, h = np.ptp(b, 0)[:2] * 1.1; rx, ry = job["res"]; K.data.ortho_scale = float(max(w, h * rx / ry) if rx >= ry else max(h, w * ry / rx)); K.rotation_euler = q.to_euler(); K.location = Vector(np.array(job["mid"]) + M @ [m[0], m[1], 0]) + Vector(d) * 10 * size; json.dump(dict(mid=job["mid"], M=M.tolist(), m=m[:2].tolist(), k=max(rx, ry) / K.data.ortho_scale), open(os.path.join(sd, f"cam{vi}.json"), "w"))
        if not vi: S.render.filepath = os.path.join(sd, "cut.png"); bpy.ops.render.render(write_still=True); im = bpy.data.images.load(S.render.filepath); a = np.empty(rx * ry * 4, "f4"); im.pixels.foreach_get(a); a = a.reshape(ry, rx, 4); snow = snowy(a) and not job.get("dark"); F = floor_of(job["mid"], job["floor"], size, (.5, .5, .5)); S.render.filepath = os.path.join(sd, "ground.png"); bpy.ops.render.render(write_still=True); im = bpy.data.images.load(S.render.filepath); g = np.empty(rx * ry * 4, "f4"); im.pixels.foreach_get(g); g = g.reshape(ry, rx, 4); w = (g[..., 3] > .97) & (a[..., 3] < .01); lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
        if not vi: goal = np.array((.60, .69, .92) if snow else (.012, .022, .07)); got = np.quantile(lin(g[..., :3][w]), .6, 0) if w.sum() > 50 else np.full(3, .5); F.default_value = (*np.clip(.5 * goal / np.maximum(got, .02), .003, .95).tolist(), 1)      # the lamps of a reference can burn a floor white: it takes the colour of the wall, and the shadow under the feet shows
        for i, P in enumerate(job["poses"]):
            G = rig.pose(J, P); M_ = {k: Ri @ G[k] @ RW @ loc[k] for k in J}
            for k, j in J.items(): u = j["up"]; R.pose.bones[k].matrix_basis = Matrix(np.linalg.inv(M_[u] @ np.linalg.inv(loc[u]) @ loc[k] if u else loc[k]) @ M_[k])
            for b, o, q in lamps: b.energy = q["power"][i]; o.location = q["at"][i]
            S.render.filepath = os.path.join(sd, f"{vi}_{i:04}.png"); bpy.ops.render.render(write_still=True)
def compose(job):
    """One picture of the film: the model from two sides, the time, what stands, what happens."""
    import present as B
    from PIL import Image, ImageDraw
    i, n, sd, base, boxes, A, on, fd, hz = job; fr = base.copy(); d = ImageDraw.Draw(fr)
    for v, (x, y, w, h) in enumerate(boxes): im = Image.open(os.path.join(sd, f"{v}_{i:04}.png")).convert("RGBA"); im = im if im.size == (w, h) else im.resize((w, h), Image.LANCZOS); fr.alpha_composite(im, (x, y))
    x0, x1, y = 60, fr.width - 60, fr.height - 92; t = i / hz; T = A["seconds"]; X = lambda s: x0 + (x1 - x0) * min(1, max(0, s / T)); d.rounded_rectangle([x0, y, x1, y + 6], 3, fill=(10, 30, 120)); d.rounded_rectangle([x0, y, max(x0 + 6, X(t)), y + 6], 3, fill=(255, 255, 255))
    for r, f in enumerate(on):
        for a, b in on[f]:
            for a_, b_ in ((a, min(b, T)), (0, b - T)):
                if b_ > a_ and (b_ != b - T or b > T): d.rounded_rectangle([X(a_), y - 14 - 10 * r, X(b_), y - 9 - 10 * r], 2, fill=B.SKY if a_ <= t <= b_ else (60, 100, 215))
    for k, s in A.get("marks", {}).items(): hot = 0 <= t - s < .2; q = 9 if hot else 5; d.ellipse([X(s) - q, y + 3 - q, X(s) + q, y + 3 + q], fill=(255, 255, 255)); w = B.font(22).getlength(k); d.text((min(max(X(s), x0 + w / 2), x1 - w / 2 - 90), y + 34), k, font=B.font(22, not hot), fill=(255, 255, 255) if hot else B.PALE, anchor="mm")
    d.text((x1, y + 34), f"{t:.2f} s", font=B.font(22), fill=(255, 255, 255), anchor="rm"); fr.convert("RGB").save(os.path.join(fd, f"{i:04}.jpg"), quality=96, subsampling=0)
def film(A, C, out, od, rep, J, S, quick, conf, scene, over=None):      # over: the effects of fx.py, drawn on each picture
    import present as B
    from PIL import Image, ImageDraw
    n = len(next(iter(C.values()))); loop = A.get("loop"); step = 2 if quick else 1; hz = HZ // step; idx = np.arange(0, n, step); reps = max(1, min(4, round(3.2 / A["seconds"]))) if loop else 1; G = frames(J, C); own = [q for q in S if "Ground" not in S[q][1]]; X = np.concatenate([cloud(S[q], {k: g[:: max(1, n // 40)] for k, g in G.items()}) for q in S], 1); a_ = np.arange(90) * 2.39996; z_ = 1 - 2 * (np.arange(90) + .5) / 90; ray = np.c_[np.sqrt(1 - z_ ** 2) * np.cos(a_), np.sqrt(1 - z_ ** 2) * np.sin(a_), z_]; X = np.concatenate([x[np.unique((x @ ray.T).argmax(0))] for x in X] + ([over.points()] if over else [])); mid = (X.min(0) + X.max(0)) / 2      # the points that stick out most, all along: nothing leaves the picture
   
    views = A.get("views") or [None, [62, 8]]; views = views[:1] if quick else views[:2]; res = (895, 780) if len(views) > 1 else (1400, 780); W, H_ = 1920, 1080; poses = [{k: {w: float(v[i]) for (k_, w), v in C.items() if k_ == k} for k in {k for k, _ in C}} for i in idx]; sd = os.path.join(od, "shots"); shutil.rmtree(sd, ignore_errors=True)
    job = dict(out=os.path.abspath(out), poses=poses, mid=mid.tolist(), hull=X.tolist(), views=views, res=res if not quick else [r // 2 for r in res], shots=os.path.abspath(sd), scene=scene, conf=conf, floor=rep["floor"], samples=8 if quick else 12, dark=bool(over), lamps=over.lamps(idx) if over else []); os.makedirs(sd, exist_ok=True); jf = os.path.join(sd, "job.json"); json.dump(job, open(jf, "w")); e = blender(__file__, "--shoot", jf)
    if not os.path.isfile(os.path.join(sd, f"{len(views) - 1}_{len(idx) - 1:04}.png")): raise SystemExit("PROBLEM no pictures: " + (e.stdout + e.stderr)[-900:])
    p = B.palette(Image.new("RGBA", (64, 64), (250, 250, 250, 255)) if over else Image.open(os.path.join(sd, "cut.png"))); base = B.backing(W, H_, p); d = ImageDraw.Draw(base); lg = B.logo(50); base.alpha_composite(lg, (50, 36)); x = B.spaced(d, 50 + lg.width + 26, 62, A["name"].replace("_", " ").upper(), B.font(37), (255, 255, 255), 7); tx, f = str(A["what"]), B.font(23, True); long = f.getlength(tx) > W - 110 - x
    while f.getlength(tx) > W - 110 - x: tx = tx[: tx.rstrip(". ").rfind(" ")]
    d.text((W - 50, 62), tx + ("..." if long and not tx.endswith(".") else ""), font=f, fill=B.PALE, anchor="rm"); m_ = (W - res[0] * len(views)) // (len(views) + 1); boxes = [(m_ + (res[0] + m_) * v, 116, *res) for v in range(len(views))]; wall = B.panel(*res, p)
    for b in boxes: base.paste(wall, b[:2])
    if over: over.paint(sd, wall, [(v, i) for v in range(len(views)) for i in range(len(idx))], idx, res)
    on = {k: v["down"] for k, v in A.get("feet", {}).items()}; fd = os.path.join(od, "film"); shutil.rmtree(fd, ignore_errors=True); os.makedirs(fd)
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(3) as ex: list(ex.map(compose, [(i, len(idx), sd, base, boxes, A, on, fd, hz) for i in range(len(idx))], chunksize=12))
    F = sorted(os.listdir(fd)); pick = sorted({0, len(F) - 1, *(min(len(F) - 1, round(s * hz)) for s in [*A.get("marks", {}).values(), *A.get("hits", {}).values()]), *np.linspace(0, len(F) - 1, 12).round().astype(int).tolist()}); pick = pick if len(pick) <= 16 else sorted(set(pick[:: 2]) | {round(s * hz) for s in A.get("hits", {}).values()})[:16]; cw, ch = 640, 360; sheet = Image.new("RGB", (cw * 4, ch * math.ceil(len(pick) / 4)))
    for q, i in enumerate(pick): sheet.paste(Image.open(os.path.join(fd, F[i])).resize((cw, ch), Image.LANCZOS), (q % 4 * cw, q // 4 * ch))
    sheet.save(os.path.join(od, "sheet.png"))
    for r in range(1, reps):
        for i, x in enumerate(F): shutil.copyfile(os.path.join(fd, x), os.path.join(fd, f"{r * len(F) + i:04}.jpg"))
    mp = os.path.join(od, f"{A['name']}.mp4"); os.path.isfile(mp) and os.remove(mp); e = blender(os.path.join(HERE, "rig.py"), "--encode", fd, mp, str(hz)); os.path.isfile(mp) or print("PROBLEM no film:", (e.stdout + e.stderr)[-500:]); shutil.rmtree(fd, ignore_errors=True); shutil.rmtree(sd, ignore_errors=True); return mp
def blender(script, *a):
    exe = shutil.which("blender") or next(iter(sorted(glob.glob("C:/Program Files/Blender Foundation/*/blender.exe") + glob.glob("/Applications/Blender.app/Contents/MacOS/Blender"), reverse=True)), None) or sys.exit("Blender not found"); return subprocess.run([exe, "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.abspath(script), "--", *a], capture_output=True, text=True, encoding="utf8", errors="replace")

def source(A, folder):
    """Nothing is invented here: a clip, a picture, or the words of the person who asks for an invention. None when it is there."""
    s = A.get("from") or {}; f = s.get("file")
    if f: return None if any(os.path.isfile(os.path.join(d, f)) for d in (folder, ".")) else f'"from": no file {f}'
    return None if len(str(s.get("words") or "").split()) > 2 else '"from" is empty: a movement or an effect is copied 1:1 from the clip or the picture that the person gives. Nothing given: do not make one, deliver the model and its rig'
def main(a):
    fast, quick = "--fast" in a, "--quick" in a; opt = {k: a[a.index(k) + 1] for k in ("--scene", "--conf") if k in a}; p = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in opt)]; A = json.load(open(p[0], encoding="utf8")); out = p[1]
    if no := source(A, os.path.dirname(os.path.abspath(p[0]))): print("PROBLEM", no); return 2
    if not fast and not os.environ.get("CALM_TURN"): return subprocess.run([sys.executable, os.path.join(HERE, "calm.py"), "--max", "900", "--", sys.executable, os.path.abspath(__file__), *a]).returncode
    t = time.time(); rep, J = skeleton(out); S, F = skin_of(os.path.join(out, "rigged.glb")); C, bad, note, R = build(A, rep, J, S); od = os.path.abspath(os.path.join(out, "anim", A["name"])); os.makedirs(od, exist_ok=True); json.dump(dict(R, problems=bad, notes=note), open(os.path.join(od, "report.json"), "w", encoding="utf8"), indent=1); open(os.path.join(od, f"{A['name']}.luau"), "w", encoding="utf8", newline="\n").write(luau(A, C, J, rep["size"]))
    json.dump(A, open(os.path.join(od, "anim.json"), "w", encoding="utf8"), indent=1, ensure_ascii=False); [print("PROBLEM", b) for b in bad]; [print("NOTE", b) for b in note]; print("MEASURED", json.dumps({k: v for k, v in R.items() if k not in ("name", "swings")})); mp = None; dr = draft(A, C, od, rep, J, S, F)
    if not fast: mp = film(A, C, out, od, rep, J, S, quick, os.path.abspath(opt["--conf"]) if "--conf" in opt else None, os.path.abspath(opt["--scene"]) if "--scene" in opt else None)
    print(f"MOTION {A['name']}: {R['frames']} pictures, {len(C)} tracks, {len(bad)} problem(s), {time.time() - t:.0f} s." + (f" LOOK AT {os.path.join(od, 'sheet.png')}, then {mp}" if mp else f" LOOK AT {dr}")); return 2 if bad else 0

def test():
    assert source({}, ".") and source({"from": {"file": "no.mp4"}}, ".") and not source({"from": {"file": os.path.basename(__file__)}}, HERE) and not source({"from": {"words": "make up a wave"}}, ".")
    t = np.linspace(0, 1, 61); v = curve([[0, 0], [.4, 0, "kick"], [.6, -5], [1, 0]], t); assert v[:25].max() == 0 == v[:25].min() and abs(v[36] + 5) < 1e-6 and v.min() > -5.001 and v[25] < -.6, v[20:30]      # it leaves at once, never past the key
    h = curve([[0, 0], [.5, 90, "hit"], [1, 90]], t); s = np.diff(h); assert s[:30].argmax() == 29 and abs(s[30:]).max() < 1e-9, s      # fastest at the contact, then it stops
    o = curve([[0, 0], [.5, 10]], t, 1.0); assert abs(o[0] - o[60]) < 1e-9
    k = np.array([0., 1, 2, 3, 3, 3, 0]); K = thin(k, .01); assert K == [0, 3, 5, 6], K
    ax = np.array([1., 0, 0]); J = {"Ground": dict(up=None, at=np.zeros(3), tail=np.zeros(3), kind="still", radius=None, part=None, dofs=[]), "Root": dict(up="Ground", at=np.zeros(3), tail=np.zeros(3), kind="slide", radius=None, part=None, dofs=[("slide", "slide_up", np.array([0, 0, 1.]), -1, 1)]), "Leg": dict(up="Root", at=np.array([0, 0, 2.]), tail=np.array([0, 0, 1.]), kind="hinge", radius=None, part="Leg", dofs=[("turn", "side", ax, -60, 60)]), "Knee": dict(up="Leg", at=np.array([0, 0, 1.]), tail=np.array([0, 0, .1]), kind="hinge", radius=None, part="Leg", dofs=[("turn", "bend", ax, -90, 0)]), "Foot": dict(up="Knee", at=np.array([0, 0, .2]), tail=np.array([0, -.3, 0]), kind="hinge", radius=None, part="Foot", dofs=[("turn", "side", ax, -50, 50)]), "Rope": dict(up="Root", at=np.array([1., 0, 2]), tail=np.array([1., 0, 1]), kind="hinge", radius=None, part="Rope", dofs=[("turn", "side", ax, -60, 60)])}
    bx = lambda c, h: np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)], float) * h + c; S = {"Foot": (bx([0, -.1, .1], [.1, .3, .1]), ["Foot"], np.ones((8, 1))), "Leg": (bx([0, 0, 1.5], [.1, .1, .5]), ["Leg"], np.ones((8, 1))), "Rope": (bx([1, 0, 1.5], [.02, .02, .5]), ["Rope"], np.ones((8, 1)))}
    C = {("Leg", "side"): curve([[0, -15], [.5, 15], [1, -15]], np.arange(60) / 60, 1.), ("Knee", "bend"): np.full(60, -20.), ("Foot", "side"): np.zeros(60)}; A = dict(feet={"Foot": dict(legs=["Leg", "Knee", "Foot"], down=[[0, .5]])}, speed=1.0); r = stand(J, C, A, S, 60, True, 0., 2., np.array([0, -1., 0])); G = frames(J, C); p = np.stack([at(G["Foot"], q) for q in r["sole"]["Foot"][0]], 1)[:31]; z = p + np.array([0, -1., 0]) / 60 * np.arange(31)[:, None, None]; assert max(np.abs(z[h, c] - z[h, c][0]).max() for c in range(4) for h in [r["held"]["Foot"][:31, c]]) < .01 and p[..., 2].min() > -.01, [np.abs(z[h, c] - z[h, c][0]).max() for c in range(4) for h in [r["held"]["Foot"][:31, c]]]      # the foot does not slide
    D = {("Root", "slide_up"): np.zeros(180)}; J["Root"]["dofs"].append(("slide", "slide_y", np.array([0, 1., 0]), -9, 9)); D["Root", "slide_y"] = curve([[0, 0], [.1, 0, "kick"], [.6, 1]], np.arange(180) / 60); swing(J, D, dict(swing={"Rope": dict(hz=1.5, calm=.2, hang=1)}), 180, False, .5); q = D["Rope", "side"]; assert abs(q[:5]).max() < 1e-6 and 3 < abs(q).max() < 60 and abs(q[-5:]).max() < .25 * abs(q).max(), (abs(q).max(), q[-1]); print("motion.py OK")
if __name__ == "__main__":
    if "--" in sys.argv: a = sys.argv[sys.argv.index("--") + 1:]; shoot(a[1:]) if a[0] == "--shoot" else None
    else: sys.exit(main(sys.argv[1:]) if sys.argv[1:] else test())
