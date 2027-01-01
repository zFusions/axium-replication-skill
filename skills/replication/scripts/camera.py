"""Solve the camera of a photo or game capture from known 3D points, then apply it in Blender.
python camera.py points.json camera.json      python camera.py   (self-test)
points.json: {"size":[539,559], "level":true, "crop":true, "fov_vertical":70, "points":[{"name":"tile corner","world":[0,0,0],"pixel":[270.5,480.5]}, {..., "holdout":true}]}
World is Z up. Pixels are measured from the top left EDGE of the image: the centre of pixel i is i + 0.5.
level: the camera has no pitch or roll (vertical lines stay parallel). no_roll: the camera looks up or down but is not tilted sideways, true of most game cameras. verticals: [[[u,v],[u,v]], ...] the two ends of edges that are vertical in the world (posts, walls): they fix the pitch, which floor points alone do not.
fov_vertical (degrees) or focal_px: the lens is known, only the rest is solved. Roblox: 70 vertical by default, on the WHOLE height of the game window: with a cut-out give the focal of the window.
crop: the image is a cut-out, so the optical centre is solved too (flat points alone then need level).
Keep at least 3 holdout points out of the fit. Without crop, the crop case is tried too: LIKELY CROPPED means the picture was cut and this camera is wrong even if the holdouts pass.
Exit 2 when a holdout is off by more than 2 px, or when none was kept.
CHARACTER, CREATURE, anything with two like sides and NO floor: same command, another file. Pairs of like points alone never fix the tilt, so give one flat ring too:
{"size":[1024,1024], "feet":[512,960], "top":[500,60], "tall":6,      the pixel under the feet, the highest one, the height you want in world units
 "pairs":[[[430,210],[590,214]], ...],      8 or more: the same point on the left and on the right OF THE PICTURE (eyes, horns, shoulders, knees)
 "rings":[{"left":[400,600],"right":[620,604],"front":[512,622],"deep":0.7}],      a level ring: belt, helmet rim, top of a boot, plate of a base. Its two ends and the middle of its FRONT arc. deep: depth / width when it is not round. Or "tilt": degrees, seen from above is positive
 "ahead":{"pair":0,"pixel":[505,230],"deep":0.45}}      only for a picture taken level (tilt under 5): a point of the middle line, how far it stands in front of that pair, over the width of the pair (nose before the eyes .3, helmet nose guard before the cuffs .5). Something SMALL and sharp: a button, a buckle, the crest of a ridge. Never the tip of a round nose, whose nearest point slides with the angle: it once gave 1.3 degrees for 14
"focal_px" when known; else a long lens, 4 times the largest side: product and toy renders. A near hand much larger than the far one: 2.
In Blender: import camera; camera.apply(bpy.context.scene, "camera.json")"""
import sys; sys.dont_write_bytecode = True
import json, math, sys
import numpy as np

def basis(yaw, pitch, roll):
    """Rows: image right, image down, forward. yaw 0 looks along +Y."""
    cy, sy, cp, sp, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)
    f = np.array([sy * cp, cy * cp, -sp]); r = np.array([cy, -sy, 0.]); d = np.cross(f, r)
    return np.array([r * cr + d * sr, d * cr - r * sr, f])

def project(cam, P):
    q = (np.asarray(P, float) - cam["eye"]) @ np.asarray(cam["R"]).T
    return np.stack([cam["center"][0] + cam["focal_px"] * q[:, 0] / q[:, 2], cam["center"][1] + cam["focal_px"] * q[:, 1] / q[:, 2]], 1), q[:, 2]

def solve(job, focal=None):
    from scipy.optimize import least_squares
    W, H = job["size"]; focal = focal or job.get("focal_px") or (H / 2 / math.tan(math.radians(job["fov_vertical"]) / 2) if job.get("fov_vertical") else None); pts = [p for p in job["points"] if not p.get("holdout")]; P = np.array([p["world"] for p in pts], float); Q = np.array([p["pixel"] for p in pts], float)
    level, crop = job.get("level", False), job.get("crop", False); tilt = 0 if level else 1 if job.get("no_roll") else 2; up = np.array(job.get("verticals", []), float).reshape(-1, 2, 2); n = 4 + tilt + (focal is None) + 2 * crop
    if 2 * len(P) + len(up) < n: raise ValueError(f"{len(P)} fitted points cannot fix {n} unknowns")
    mid, S = P.mean(0), max(W, H); spread = np.linalg.norm(P - mid, axis=1).max(); px = np.linalg.norm(Q - Q.mean(0), axis=1).max()
    def cam(v):
        v = np.asarray(v, float); i = 4; pitch = roll = 0.; f = focal; c = [W / 2, H / 2]
        if tilt: pitch = v[4]; roll = v[5] if tilt == 2 else 0.; i = 4 + tilt
        if focal is None: f = S * math.exp(v[i]); i += 1
        if crop: c = [W / 2 + S * v[i], H / 2 + S * v[i + 1]]
        return dict(focal_px=f, center=c, R=basis(v[3], pitch, roll), eye=mid + spread * v[:3])
    def err(v):
        c = cam(v); q, z = project(c, P); e = np.where(z[:, None] > 1e-6, np.clip(q - Q, -1e4, 1e4), 1e4).ravel()
        if not len(up): return e
        d = c["R"][:, 2]; far = np.array([c["focal_px"] * d[0] + c["center"][0] * d[2], c["focal_px"] * d[1] + c["center"][1] * d[2], d[2]]); l = np.cross(np.c_[up[:, 0], np.ones(len(up))], far)      # line from one end to the vertical vanishing point
        return np.r_[e, (np.c_[up[:, 1], np.ones(len(up))] * l).sum(1) / np.maximum(np.hypot(l[:, 0], l[:, 1]), 1e-9)]
    starts = []
    for f in ([focal] if focal else [S * k for k in (.6, 1, 1.6, 2.6)]):
        for yaw in np.arange(0, 2 * math.pi, math.pi / 6):
            for pitch in ((0,) if level else (0, .35, .8, 1.3)):
                eye = -basis(yaw, pitch, 0)[2] * f / px
                for lift in ((0, .3, .8) if level else (0,)): starts.append([*(eye + [0, 0, lift * np.linalg.norm(eye)]), yaw] + [pitch, 0][:tilt] + ([] if focal else [math.log(f / S)]) + ([0, 0] if crop else []))
    starts.sort(key=lambda v: np.abs(err(v)).sum()); best = min((least_squares(err, v, loss="soft_l1", x_scale="jac", max_nfev=300) for v in starts[:14]), key=lambda r: r.cost)
    return cam(best.x)

def run(job):
    c = solve(job); W, H = job["size"]; rows = []
    for p in job["points"]:
        q, z = project(c, [p["world"]]); rows.append(dict(name=p.get("name", ""), holdout=bool(p.get("holdout")), off_px=round(float(np.hypot(*(q[0] - p["pixel"]))), 2)))
    held = [r["off_px"] for r in rows if r["holdout"]]; fit = lambda c: float(np.mean([np.hypot(*(project(c, [p["world"]])[0][0] - p["pixel"])) for p in job["points"]]))
    sweep = {f"{k:.2f}": round(fit(solve(job, c["focal_px"] * k)), 2) for k in (.85, 1.15)}
    out = dict(size=[W, H], focal_px=c["focal_px"], center=[float(v) for v in c["center"]], R=np.asarray(c["R"]).tolist(), eye=np.asarray(c["eye"]).tolist(), points=rows, holdout_max_px=max(held) if held else None, mean_px=round(fit(c), 2), mean_px_if_focal_changes=sweep)
    if not job.get("crop") and 2 * (len(job["points"]) - len(held)) + len(job.get("verticals", [])) >= 10:
        m = fit(solve({**job, "crop": True})); out["mean_px_if_cropped"] = round(m, 2); out["suspect"] = "LIKELY CROPPED: solve again with crop" if out["mean_px"] > .2 and m < out["mean_px"] / 2 else ""
    out["focal_is_weak"] = min(sweep.values()) < out["mean_px"] + .5
    return out

def character(job):
    """Tilt from a level ring, turn from the slope of the pairs (or from a point ahead of them), distance from the height. The proof: like points lie on lines that meet where the left-right axis of the subject vanishes."""
    W, H = job["size"]; f = job.get("focal_px") or 4. * max(W, H); c = np.array(job.get("center", [W / 2, H / 2]), float); P = np.array(job["pairs"], float); mid, half = P.mean(1), (P[:, 1] - P[:, 0]) / 2; up = lambda v: math.degrees(math.atan2(v - c[1], f))
    if len(P) < 5: raise ValueError("five pairs at least, eight is better")
    T = [math.degrees(math.asin(np.clip((r["front"][1] - (r["left"][1] + r["right"][1]) / 2) / ((r["right"][0] - r["left"][0]) / 2) / r.get("deep", 1), -1, 1))) - up((r["left"][1] + r["right"][1]) / 2) for r in job.get("rings", [])]
    if "tilt" not in job and not T: raise ValueError("TILT UNKNOWN: like points alone do not fix it. Give one level ring (belt, helmet rim, top of a boot, base) or \"tilt\"")
    tilt = float(job["tilt"] if "tilt" in job else np.median(T)); p = math.radians(tilt); A = job.get("ahead"); keep = np.arange(len(P)) % 3 != 2 if len(P) >= 8 else np.ones(len(P), bool)
    def off(y, k, p=p):      # each pair against the vanishing point of the axis X, half a pair in pixels
        v = basis(y, p, 0)[:, 0]; V = np.array([f * v[0] + c[0] * v[2], f * v[1] + c[1] * v[2], v[2]]); l = np.cross(np.c_[mid[k], np.ones(k.sum())], V); return (np.c_[P[k, 1], np.ones(k.sum())] * l).sum(1) / np.maximum(np.hypot(l[:, 0], l[:, 1]), 1e-9)
    ahead = math.atan((A["pixel"][0] - mid[A["pair"], 0]) / (2 * abs(half[A["pair"], 0]) * A["deep"])) if A else None; G = np.radians(np.arange(-80, 80.1, .25)); slope = float(G[np.argmin([np.abs(off(y, keep)).sum() for y in G])])
    if A and abs(tilt) < 5: yaw = ahead
    elif abs(tilt) >= 5: yaw = slope
    else: raise ValueError(f"TURN UNKNOWN: tilt {tilt:.1f}, too level for the slope of the pairs. Give \"ahead\"")
    R = basis(yaw, p, 0); feet, top = np.array(job["feet"], float), np.array(job["top"], float); ray = lambda q: R.T @ np.array([(q[0] - c[0]) / f, (q[1] - c[1]) / f, 1.]); a, b = ray(feet), ray(top); d = job["tall"] / (b[2] / math.hypot(*b[:2]) * math.hypot(*a[:2]) - a[2])      # head above the feet, at the same distance on the ground
    e = np.abs(off(yaw, np.ones(len(P), bool))); held = e[~keep] if (~keep).any() else e; near = {f"{t:+d}": round(math.degrees(float(G[np.argmin([np.abs(off(y, keep, math.radians(tilt + t))).sum() for y in G])])), 1) for t in (-4, 4)} if abs(tilt) >= 5 else {}
    return dict(size=[W, H], focal_px=f, center=c.tolist(), R=R.tolist(), eye=(-a * d).tolist(), holdout_max_px=float(held.max()), mean_px=float(e.mean()), focal_is_weak=True, suspect="", estimated=f"tilt {tilt:.1f} from {'the person' if 'tilt' in job else str(len(T)) + ' rings'}, turn {math.degrees(yaw):.1f} from {'a point ahead' if yaw == ahead else 'the slope of the pairs'}, lens chosen", tilts=[round(t, 1) for t in T], turn_if_tilt_changes=near, turn_by_the_point_ahead=round(math.degrees(ahead), 1) if A else None, pairs_px=[round(float(v), 2) for v in e])

def apply(scene, path):
    import bpy, mathutils
    c = json.load(open(path)) if isinstance(path, str) else path; W, H = c["size"]; R = np.array(c["R"]); d = bpy.data.cameras.new("Reference"); o = bpy.data.objects.new("Reference", d); scene.collection.objects.link(o)
    o.matrix_world = mathutils.Matrix([[*map(float, r), float(e)] for r, e in zip(np.stack([R[0], -R[1], -R[2]], 1), c["eye"])] + [[0, 0, 0, 1]])
    d.sensor_fit, d.sensor_width, d.lens = "HORIZONTAL", 36, c["focal_px"] / W * 36; d.shift_x, d.shift_y = (W / 2 - c["center"][0]) / W, (c["center"][1] - H / 2) / W
    far = float(np.linalg.norm(c["eye"])); d.clip_start, d.clip_end = far / 1000, far * 1000
    scene.camera = o; scene.render.resolution_x, scene.render.resolution_y, scene.render.pixel_aspect_x, scene.render.pixel_aspect_y = W, H, 1, 1; return o

def test():
    floor = [[x, y, 0] for x in (-4, 0, 4) for y in (-3, 2, 7)]; high = [[0, 0, 6], [2, 1, 9], [-3, 0, 4]]
    for level, crop, pts in ((True, True, floor + high), (True, True, floor), (False, False, floor), (False, True, floor + high)):
        true = dict(focal_px=804., center=[270., 214.] if crop else [269.5, 279.5], R=basis(.1, 0 if level else .3, 0 if level else .04), eye=np.array([.6, -31., 9.]))
        q, _ = project(true, pts); job = dict(size=[539, 559], level=level, crop=crop, points=[dict(world=p, pixel=u.tolist(), holdout=i % 4 == 3) for i, (p, u) in enumerate(zip(pts, q))])
        r = run(job); assert r["holdout_max_px"] < .1 and abs(r["focal_px"] - 804) < 8, (level, crop, len(pts), r)
    true.update(R=basis(.22, .16, 0), center=[262., 150.], eye=np.array([-2., -31., 12.])); P = np.array([[x, y, 0] for x in range(-4, 5, 2) for y in range(-3, 9, 2)], float); q, _ = project(true, P); posts = [[project(true, [[x, y, z]])[0][0].tolist() for z in (0, 7)] for x, y in ((-3, 0), (3, 1), (0, 4))]
    rng = np.random.default_rng(0); job = dict(size=[480, 520], no_roll=True, points=[dict(world=p.tolist(), pixel=(u + rng.normal(0, .05, 2)).tolist(), holdout=i % 5 == 4) for i, (p, u) in enumerate(zip(P, q))], verticals=posts)
    assert "CROPPED" in run(job)["suspect"]; r = run({**job, "crop": True}); assert abs(r["focal_px"] - 804) < 25 and abs(r["center"][1] - 150) < 12, r      # a cut picture seen from above
    job["points"][4]["pixel"][0] += 9; job["crop"] = True; assert run(job)["holdout_max_px"] > 2
    for tilt, yaw in ((.24, .3), (.14, -.35), (.01, .25), (-.2, .2)):      # a character: ring at the belt, pairs all over, nose ahead of the eyes
        t = dict(focal_px=4096., center=[512., 512.], R=basis(yaw, tilt, 0)); t["eye"] = np.array([0, 0, 3.]) - t["R"][2] * 30; Q = np.random.default_rng(3).uniform([.3, -1, .2], [1.6, 1, 5.8], (9, 3)); L, r_ = project(t, Q * [-1, 1, 1])[0], project(t, Q)[0]; L, r_ = np.where((L[:, :1] < r_[:, :1]), L, r_), np.where((L[:, :1] < r_[:, :1]), r_, L); a = np.linspace(0, 2 * math.pi, 721); ring = project(t, np.stack([np.cos(a), np.sin(a), 0 * a + 2.6], 1))[0]; l, r = ring[ring[:, 0].argmin()], ring[ring[:, 0].argmax()]; low = project(t, [[-math.sin(yaw), -math.cos(yaw), 2.6]])[0][0]; q0 = Q[0]; nose = project(t, [[0, q0[1] - .5 * 2 * q0[0], q0[2]]])[0][0]
        g = character(dict(size=[1024, 1024], feet=project(t, [[0, 0, 0]])[0][0].tolist(), top=project(t, [[0, 0, 6]])[0][0].tolist(), tall=6, pairs=np.stack([L, r_], 1).tolist(), rings=[dict(left=l.tolist(), right=r.tolist(), front=low.tolist())], ahead=dict(pair=0, pixel=nose.tolist(), deep=.5))); q, _ = project({**g, "R": np.array(g["R"]), "eye": np.array(g["eye"]), "center": g["center"]}, [[0, 0, 0], [0, 0, 6]]); assert abs(math.radians(float(g["estimated"].split()[1])) - tilt) < .02 and abs(math.atan2(-g["R"][0][1], g["R"][0][0]) - yaw) < .04 and g["holdout_max_px"] < 1.5 and np.abs(q - project(t, [[0, 0, 0], [0, 0, 6]])[0]).max() < 6, (tilt, yaw, g)
    for lack in (dict(pairs=g["R"] and np.zeros((9, 2, 2)).tolist()), dict(tilt=1, pairs=np.random.default_rng(0).uniform(0, 900, (9, 2, 2)).tolist())):
        try: character(dict(size=[1024, 1024], feet=[500, 900], top=[500, 100], tall=6, **lack)); raise SystemExit("a camera out of nothing")
        except ValueError as x: assert "UNKNOWN" in str(x)
    print("camera.py OK")

if __name__ == "__main__":
    if len(sys.argv) == 1: test(); sys.exit()
    job = json.load(open(sys.argv[1], encoding="utf8"))
    if "pairs" in job:
        try: r = character(job)
        except ValueError as x: sys.exit(str(x))
        json.dump(r, open(sys.argv[2], "w"), indent=1); print(f'{r["estimated"]}. Tilt of each ring {r["tilts"]}; turn if the tilt is 4 degrees less or more: {r["turn_if_tilt_changes"]}; turn by the point ahead: {r["turn_by_the_point_ahead"]}\npairs off by {r["pairs_px"]} px, those put aside {r["holdout_max_px"]:.1f} px at most (2 allowed)\nESTIMATED, say it when you deliver. The subject stands on the origin, square to the world: C["axis"] = (np.zeros(3), np.array([1., 0, 0])) in model.py, no symmetry(). Now look at DEPTH and at the side in `kit.py preview`: a head too flat or too deep means a wrong turn or tilt'); sys.exit(0 if r["holdout_max_px"] <= 2 else 2)
    r = run(job); json.dump(r, open(sys.argv[2], "w"), indent=1)
    for p in r["points"]: print(f'{"HOLDOUT" if p["holdout"] else "fit    "} {p["off_px"]:7.2f} px  {p["name"]}')
    print(f'focal {r["focal_px"]:.0f} px, centre {r["center"][0]:.1f} {r["center"][1]:.1f}, mean {r["mean_px"]} px, with focal -15 / +15 % {list(r["mean_px_if_focal_changes"].values())}')
    if r["focal_is_weak"]: print("WEAK FOCAL: another lens fits almost as well. Add points at very different distances, points above the floor, or verticals.")
    if r.get("suspect"): print(r["suspect"], f'(mean {r["mean_px"]} px, {r["mean_px_if_cropped"]} px if cropped)'); sys.exit(2)
    if not r["holdout_max_px"] is None and r["holdout_max_px"] <= 2: sys.exit()
    print("NOT PROVEN: keep 3 holdout points, each within 2 px"); sys.exit(2)
