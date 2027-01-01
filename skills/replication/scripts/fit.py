"""Find the sizes of a regular shape from corners seen in the picture: python fit.py fit.json camera.json out.json      Self-test: python fit.py
For posts, rings, boxes, roofs, blades, wheels: write the shape with a few unknowns instead of guessing depth point by point.
fit.json: {"vars": {"cx":2, "cy":4, "turn":0.5, "R":1.2, "h":0.4},                       first guess of each unknown, in world units and radians
 "points": [{"name":"base corner 0", "at":["cx+R*cos(turn)","cy+R*sin(turn)","h"], "pixel":[304.4,324.4]}, ...],
 "rings": [{"name":"wheel", "at":["wx","-c","wz"], "axis":[0,1,0], "r":"R", "left":365.2, "top":502.0, "right":416.5, "bottom":695.1, "on":[[380,509.5]]}],      optional: round edges (wheel, barrel, ring, bottle), by the pixel where each one goes furthest, only the sides you see whole, and "on": points anywhere along the edge, six or more when it is cut
 "rules": ["h_top-h-0.1"],                 optional: expressions that must be 0 (equal heights, known thickness)
 "keep_out": ["base corner 3"]}            optional: names used only as proof. With `new` and no keep_out, three corners are put aside by the tool for the proof that the gate asks, then used
No camera yet (product picture, no tiles on the floor)? python fit.py fit.json new camera.json out.json, with "size":[W,H] in fit.json (and "lens_mm": 85 if it is known): camera AND sizes are found together from the corners of the object itself, and camera.json is written. Give 12 corners or more on at least two faces and two depths, parallel edges written with the same unknowns, one real length (unknown? choose one, 10 for the longest side: only the size changes) and one height as rules ("L-18.0", "foot_z"), z up, and first guesses within a factor of two. "roll": true when the horizon is tilted (level edges at two heights that cannot share one flat horizon). Read "lens": the error for each lens; close errors, or an error that keeps falling towards 200, mean that the lens is not proven: 85 is kept, say so. Over 0.6 px the points contradict each other, often one width used for two parts that are not equally wide: give each its own unknown.
Use one name for everything that is equal in the object: same radius, same height, same angle step. That is what makes hidden sides come out right.
12 to 60 corners read at half a pixel are enough. loose lists unknowns the picture does not fix: add a corner, a rule, or a shadow, or say it is deduced. Exit 2 when a point is off by more than 1.5 px or something is loose.
python fit.py fit.json check: one second, NOT through calm.py: names the unknowns that the points cannot fix. Before each solve with `new`, which takes 20 seconds plus the queue."""
import ast, json, math, re, sys
import numpy as np
from camera import basis, project
import camera
F = {k: getattr(math, k) for k in ("sin", "cos", "tan", "sqrt", "atan2", "hypot", "pi")}
OK = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Name, ast.Load, ast.Call, ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.USub, ast.UAdd)

def formula(t):
    """Arithmetic only: the file cannot run code."""
    e = ast.parse(str(t), mode="eval")
    for n in ast.walk(e):
        if not isinstance(n, OK) or isinstance(n, ast.Call) and not (isinstance(n.func, ast.Name) and n.func.id in F): raise ValueError(f"not allowed in a formula: {t}")
    return compile(e, "formula", "eval")

def reach(cam, c, axis, r):
    """Pixel where a circle in space goes furthest: left, right, top, bottom. Exact, no sampling."""
    n = np.array(axis, float); n /= np.linalg.norm(n); u = np.cross(n, [0, 0, 1] if abs(n[2]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); w = np.cross(n, u); q, z = project(cam, [c, c + r * u, c + r * w]); h = np.c_[q, np.ones(3)] * np.asarray(z)[:, None]; h[1:] -= h[0]; b = h[:, 2]; s = np.array([1, -1, -1]); o = []
    for k in (0, 1): a = h[:, k]; A, B, D = (s * b * b).sum(), (s * a * b).sum(), (s * a * a).sum(); e = math.sqrt(max(B * B - A * D, 0)); o.append(sorted(((B - e) / A, (B + e) / A)) if abs(A) > 1e-12 else [1e4, 1e4])
    return dict(left=o[0][0], right=o[0][1], top=o[1][0], bottom=o[1][1])
def circles(job):
    return [(g["name"], [formula(a) for a in g["at"]], [formula(a) for a in g["axis"]], formula(g["r"]), {k: float(g[k]) for k in ("left", "right", "top", "bottom") if k in g} | {f"on {i}": q for i, q in enumerate(g.get("on", []))}) for g in job.get("rings", [])]
def off_rings(cam, G, run, v):
    """[(name side, gap in pixels)]"""
    o = []
    for n, at, ax, r, S in G:
        c, a, r = np.array([run(q, v) for q in at]), np.array([run(q, v) for q in ax]), run(r, v); e = reach(cam, c, a, r); R, E, f = np.asarray(cam["R"]), np.asarray(cam["eye"]), cam["focal_px"]
        for k, q in S.items():
            if k in e: o.append((f"{n} {k}", e[k] - q)); continue
            d = np.array([(q[0] - cam["center"][0]) / f, (q[1] - cam["center"][1]) / f, 1]) @ R; h = E + d * (a @ (c - E)) / (a @ d); o.append((f"{n} {k}", (np.linalg.norm(h - c) - r) * f / max((h - E) @ R[2], 1e-6)))
    return o

def solve(job, cam):
    from scipy.optimize import least_squares
    names = list(job["vars"]); x0 = np.array([float(job["vars"][n]) for n in names]); pts = [(p.get("name", str(i)), [formula(a) for a in p["at"]], np.array(p["pixel"], float)) for i, p in enumerate(job["points"])]; G = circles(job); rules = [formula(r) for r in job.get("rules", [])]; out = set(job.get("keep_out", [])); run = lambda c, v: float(eval(c, {"__builtins__": {}}, {**F, **v}))
    def gaps(x, which): v = dict(zip(names, x)); L = [(n, [run(a, v) for a in at], q) for n, at, q in pts if which(n)]; return (project(cam, [p for _, p, _ in L])[0] - [q for *_, q in L]) if L else np.zeros((0, 2))
    err = lambda x: np.r_[gaps(x, lambda n: n not in out).ravel(), [g for n, g in off_rings(cam, G, run, dict(zip(names, x))) if n not in out], [50 * run(r, dict(zip(names, x))) for r in rules]]
    if len(err(x0)) < len(names): raise ValueError(f"{len(err(x0))} measures cannot fix {len(names)} unknowns")
    r = least_squares(err, x0, x_scale=np.maximum(np.abs(x0), .1), loss="soft_l1", max_nfev=500); u, s, vt = np.linalg.svd(r.jac, full_matrices=False); sig = .5 * np.sqrt(((vt / np.maximum(s, 1e-9)[:, None]) ** 2).sum(0)); every = gaps(r.x, lambda n: True); off = [(n, round(float(np.hypot(*g)), 2)) for (n, *_), g in zip(pts, every)] + [(n, round(abs(float(g)), 2)) for n, g in off_rings(cam, G, run, dict(zip(names, r.x)))]
    size = max(np.ptp([[run(a, dict(zip(names, r.x))) for a in at] for _, at, *_ in [*pts, *G]] + [[run(q, dict(zip(names, r.x))) for _ in range(3)] for *_, q, _ in G], axis=0)); return dict(vars={n: round(float(v), 5) for n, v in zip(names, r.x)}, plus_or_minus={n: round(float(v), 5) for n, v in zip(names, sig)}, loose=[n for n, v in zip(names, sig) if v > .05 * size], mean_px=round(float(np.mean([o for _, o in off])), 2), points=[dict(name=n, off_px=o, proof=n in out) for n, o in off])

def aside(job, n=3):
    """Corners that can be put aside for the proof: every unknown they use is still held by two others. Far apart in the list."""
    names = set(job["vars"]); use = [{q for a in p["at"] for q in re.findall(r"[A-Za-z_]\w*", str(a))} & names for p in job["points"]]; count = {k: sum(k in u for u in use) for k in names}; N = len(use); out = []
    for i in sorted(range(N), key=lambda i: min(abs(i - N * (2 * j + 1) / (2 * n)) for j in range(n))):
        if len(out) < n and N - len(out) > 8 and all(count[k] > 2 for k in use[i]) and all(abs(i - j) > N / (2 * n) - 1 for j in out):
            out.append(i)
            for k in use[i]: count[k] -= 1
    return [job["points"][i].get("name", str(i)) for i in sorted(out)]

def new(job):
    """both(), and the proof: solved again without a few corners, then asked where they are."""
    c, r = both(job)
    if job.get("keep_out"): return c, r
    k = aside(job)
    if k: q, _ = both({**job, "keep_out": k, "lens_mm": c["lens_mm"], "vars": r["vars"], "roll": "roll_deg" in c}); c["holdout_max_px"], c["proof"] = q["holdout_max_px"], k
    return c, r

def both(job):
    """Camera and sizes together. The first camera comes from the guessed shape, one start per lens."""
    from scipy.optimize import least_squares
    W, H = job["size"]; N = 6 if job.get("roll") else 5; names = list(job["vars"]); G = circles(job); x0 = np.array([float(job["vars"][n]) for n in names]); out = set(job.get("keep_out", [])); P = [(p.get("name", str(i)), [formula(a) for a in p["at"]], np.array(p["pixel"], float)) for i, p in enumerate(job["points"])]; rules = [formula(r) for r in job.get("rules", [])]; run = lambda c, v: float(eval(c, {"__builtins__": {}}, {**F, **v})); shape = lambda x: np.array([[run(a, dict(zip(names, x))) for a in at] for _, at, _ in P]); Q = np.array([q for *_, q in P]); use = np.array([n not in out for n, *_ in P]); S = shape(x0); size = np.ptp(S, axis=0).max(); scale = np.maximum(np.abs(x0), .1 * size)
    mm = lambda f: f / W * 36; cam = lambda u, f: dict(size=[W, H], focal_px=f, center=[W / 2, H / 2], R=basis(u[3], u[4], u[5] if N > 5 else 0), eye=np.array(u[:3])); T = {}
    def err(x, f, soft): u = x[:N]; s = shape(x[N:]); q, z = project(cam(u, f), s); return np.r_[((q - Q) * (z > 0)[:, None] + 1e3 * (z <= 0)[:, None])[use].ravel(), [np.clip(g, -500, 500) for n, g in off_rings(cam(u, f), G, run, dict(zip(names, x[N:]))) if n not in out], [50 * run(r, dict(zip(names, x[N:]))) for r in rules], soft * (x[N:] - x0) / scale]
    def mean(x, f): return float(np.mean([*np.hypot(*(project(cam(x[:N], f), shape(x[N:]))[0] - Q)[use].T), *[abs(g) for n, g in off_rings(cam(x[:N], f), G, run, dict(zip(names, x[N:]))) if n not in out]]))
    for m in [job["lens_mm"]] if job.get("lens_mm") else (35, 50, 70, 85, 105, 135, 200):
        f = m / 36 * W
        try: c = camera.solve(dict(size=[W, H], no_roll=True, points=[dict(world=s.tolist(), pixel=q.tolist()) for s, q, k in zip(S, Q, use) if k]), f)
        except Exception: continue
        fwd = np.asarray(c["R"])[2]; x = np.r_[c["eye"], math.atan2(fwd[0], fwd[1]), -math.asin(np.clip(fwd[2], -1, 1)), [0] * (N - 5), x0]; xs = np.r_[np.full(3, max(np.linalg.norm(c["eye"]), size)), [1] * (N - 3), scale]
        if job.get("check"): _, s, vt = np.linalg.svd(least_squares(err, x, max_nfev=1, args=(f, 0)).jac * xs, full_matrices=False); sig = .5 * np.sqrt(((vt / np.maximum(s, 1e-12)[:, None]) ** 2).sum(0)); return [n for n, v in zip(names, sig[N:]) if v > .5]      # half a pixel of error moves it by half its size
        for soft in (3, .02): r = least_squares(err, x, x_scale=xs, loss="soft_l1", max_nfev=400, args=(f, soft)); x = r.x
        T[m] = (mean(x, f), x, f)
    if not T: raise ValueError("no camera found: check the first guesses and the order of the corners")
    m = min(T, key=lambda k: T[k][0]); near = [k for k in T if T[k][0] < T[m][0] * 1.15 + .05]
    lost = len(T) > 1 and (m in (35, 200) or T[m][0] > .6 and T[m][0] > .65 * T.get(85, T[m])[0])      # points that contradict each other always ask for a longer lens; a third better than 85 mm with worse ones on both sides is no longer chance
    if lost: m = 85 if 85 in T else m
    elif len(T) > 1 and max(near) / min(near) < 1.4:      # the lens shows: finer, from the one tried before to the one tried after
        for k in np.geomspace(max(k for k in T if k < min(near)), min(k for k in T if k > max(near)), 11)[1:-1]:
            f = k / 36 * W; r = least_squares(err, T[m][1], x_scale=xs, loss="soft_l1", max_nfev=300, args=(f, .02)); T[round(float(k), 1)] = (mean(r.x, f), r.x, f)
        m = min(T, key=lambda k: T[k][0]); near = [k for k in T if T[k][0] < T[m][0] * 1.1 + .02]; m = min(near, key=lambda k: abs(k - np.sqrt(min(near) * max(near))))
    elif 85 in near: m = 85
    _, x, f = T[m]; c = cam(x[:N], f); r = solve({**job, "vars": dict(zip(names, x[N:].tolist()))}, c); held = [p["off_px"] for p in r["points"] if p["proof"]]
    c = dict(size=[W, H], focal_px=f, center=c["center"], R=c["R"].tolist(), eye=c["eye"].tolist(), holdout_max_px=max(held) if held else None, mean_px=r["mean_px"], suspect="", lens_mm=m, focal_is_weak=lost or max(near) / min(near) > 1.25); r["lens"] = {str(k): round(v[0], 2) for k, v in sorted(T.items())}
    if r["mean_px"] > .6 and "roll" not in job:      # corners read well and still off: the camera may lean
        q, s = both({**job, "roll": True})
        if s["mean_px"] < .6 * r["mean_px"]: return q, s
    if N > 5: c["roll_deg"] = round(math.degrees(x[5]), 2)
    return c, r

def test():
    from camera import basis
    cam = dict(size=[480, 520], focal_px=760., center=[262., 150.], R=basis(.22, .16, 0), eye=np.array([-2.1, -8.6, 3.1])); T = dict(cx=.1, cy=-.2, turn=.5, R=1.25, r=.9, h=.4, H=2.2); rng = np.random.default_rng(0); P = []
    for ring, z in (("R", "0"), ("R", "h"), ("r", "H")):
        for k in (3, 4, 5): at = [f"cx+{ring}*cos(turn+{k}*pi/3)", f"cy+{ring}*sin(turn+{k}*pi/3)", z]; w = [eval(a, {**F, **T}) for a in at]; P.append(dict(name=f"{ring}{z}{k}", at=at, pixel=(project(cam, [w])[0][0] + rng.normal(0, .2, 2)).tolist()))
    r = solve(dict(vars=dict(cx=0, cy=0, turn=.3, R=1, r=1, h=.2, H=2), points=P, keep_out=["rH4"]), cam); assert all(abs(r["vars"][k] - v) < .03 for k, v in T.items()) and not r["loose"] and r["points"][7]["off_px"] < 1, r
    r = solve(dict(vars=dict(a=0, b=0, c=0), points=[dict(at=["a", "b", "c"], pixel=[250, 200]), dict(at=["a+1", "b", "c"], pixel=[330, 210])]), cam); assert r["loose"] or r["mean_px"] > .5
    cam = dict(size=[1240, 930], focal_px=95 / 36 * 1240, center=[620, 465], R=basis(-.46, .25, 0), eye=np.array([38., -63, 24])); T = dict(L=18, w=1.3, zb=11, zt=14, g=3.4, d=1.5, gz=0.); P = []; box = lambda x, y, z: P.append(dict(name=x + "|" + y + "|" + z, at=[x, y, z]))
    for x in ("0", "L"): [box(x, y, z) for y, z in (("-w", "zb"), ("-w", "zt"), ("w", "zt"))]
    [box(x, y, z) for x, y, z in (("2", "-w", "gz"), ("2+g", "-w", "gz"), ("2+g", "w", "gz"), ("2", "-w", "zb-1"), ("2+g", "-w", "zb-1"), ("L-d", "-w", "zb"), ("L-d", "w", "zt"))]
    for p in P: p["pixel"] = (project(cam, [[eval(a, {**F, **T}) for a in p["at"]]])[0][0] + rng.normal(0, .25, 2)).tolist()
    c, r = both(dict(size=[1240, 930], vars=dict(L=20, w=1, zb=9, zt=13, g=4, d=1, gz=.5), rules=["L-18", "gz"], points=P, keep_out=["L-d|w|zt"])); assert abs(r["vars"]["w"] - 1.3) < .12 and abs(r["vars"]["zt"] - r["vars"]["zb"] - 3) < .12 and r["mean_px"] < .6 and abs(c["lens_mm"] - 95) < 12 and abs(r["vars"]["zt"] - 14) < .15, (c, r)
    j = dict(size=[1240, 930], vars=dict(L=20, w=1, zb=9, zt=13, g=4, d=1, gz=.5), rules=["L-18", "gz"], points=P, check=True); assert both(j) == [] and both({**j, "vars": {**j["vars"], "free": 2}, "points": P + [dict(at=["free", "3", "zt+free"], pixel=[600, 400])], "rules": ["L-18", "gz"]}) == [] and both({**j, "vars": {**j["vars"], "fy": 2, "fx": 1, "fz": 3}, "points": P + [dict(at=["fx", "fy", "fz"], pixel=[600, 400])]}) != []
    c, r = new(dict(size=[1240, 930], vars=dict(L=20, w=1, zb=9, zt=13, g=4, d=1, gz=.5), rules=["L-18", "gz"], points=P)); assert len(c["proof"]) == 3 and c["holdout_max_px"] < 2 and r["mean_px"] < .6, (c, r)      # nobody named a corner for the proof: the gate must still open
    k = np.linspace(0, 2 * np.pi, 20001); q = project(cam, np.stack([3 + 0 * k, 2 + 4 * np.cos(k), 5 + 4 * np.sin(k)], 1))[0]; e = reach(cam, np.array([3., 2, 5]), [1, 0, 0], 4.); assert np.abs([e["left"] - q[:, 0].min(), e["right"] - q[:, 0].max(), e["top"] - q[:, 1].min(), e["bottom"] - q[:, 1].max()]).max() < 1e-3, e
    r = solve(dict(vars=dict(y=1, z=4, R=3), points=[], rings=[dict(name="w", at=["3", "y", "z"], axis=[1, 0, 0], r="R", **e)]), cam); assert abs(r["vars"]["R"] - 4) < .01 and abs(r["vars"]["y"] - 2) < .01, r
    r = solve(dict(vars=dict(x=2.5, y=1, z=4, R=3), points=[], rings=[dict(name="w", at=["x", "y", "z"], axis=[1, 0, 0], r="R", on=q[2000:12000:1500].tolist())], rules=["y-2"]), cam); assert abs(r["vars"]["R"] - 4) < .02 and abs(r["vars"]["x"] - 3) < .05, r
    for bad in ("__import__('os')", "cx.real", "[1][0]", "open('x')"):
        try: formula(bad); raise SystemExit("formula accepted " + bad)
        except ValueError: pass
    print("fit.py OK")

if __name__ == "__main__":
    if len(sys.argv) == 1: test(); sys.exit()
    job = json.load(open(sys.argv[1], encoding="utf8"))
    if sys.argv[2] == "check": l = both({**job, "check": True}); print("NOT FIXED by the points: " + ", ".join(l) + ". Add a corner that uses it with another one, a rule, or tie it to a known unknown" if l else "CHECK OK, every unknown is held by the points"); sys.exit(2 if l else 0)
    if sys.argv[2] == "new": c, r = new(job); json.dump(c, open(sys.argv[3], "w"), indent=1); print("lens mm -> px", r["lens"], "kept", c["lens_mm"], "NOT PROVEN: go on with it; once model.py exists, if its long straight edges leave the picture in `kit.py preview --lines`, run this again with \"lens_mm\" 50, 120 or 160" if c["focal_is_weak"] else ""); print(f"PROOF: solved without {c['proof']}, they land within {c['holdout_max_px']:.2f} px, 2 at most" if c.get("proof") else "" if job.get("keep_out") else "NO PROOF: no corner can be put aside, give more of them on the same edges")
    else: r = solve(job, json.load(open(sys.argv[2])))
    json.dump(r, open(sys.argv[-1], "w"), indent=1); w = max(p["off_px"] for p in r["points"])
    for p in r["points"]: print(f'{"PROOF" if p["proof"] else "fit  "} {p["off_px"]:6.2f} px  {p["name"]}')
    for n, v in r["vars"].items(): print(f'{n:12s} {v:9.4f} +/- {r["plus_or_minus"][n]:.4f}{"   LOOSE" if n in r["loose"] else ""}')
    sys.exit(2 if r["loose"] or w > 1.5 else 0)
