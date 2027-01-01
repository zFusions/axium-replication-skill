"""The rig: real bones where the real thing turns, bends or slides, every joint tried to its end, then a board and a short film that show it move.
python rig.py model.glb rig.json --draft [--state state.json]       a first rig.json: every part, its joint guessed by its name, ? where YOU must decide
python rig.py model.glb rig.json out --limits [--state state.json]  how far each joint turns before it hits something, for the ranges
python rig.py model.glb rig.json out [--state state.json] [--scene lit.blend] [--fast]  out/rigged.glb, out/RIG.md, out/4-rig.png, out/rig.mp4, out/rig/ (rig.json: report, poses.png: every joint at both ends, LOOK AT it). --fast: checks and poses.png only, no board, no film. The pictures use the materials, the lamps and the camera of out/scene.blend, beside state.json, or --scene
Exit 2 while something is wrong. It takes one turn of calm.py by itself. How to think a rig: references/rig.md. Self-test: python rig.py

rig.json. Axes are those of the MODEL: "front" is where it faces, side = towards its own left, up. A turn of +: side: the front goes down, the top goes forward, what hangs goes back. up: turns to its own left. front: leans to its own right. bend: folds more. twist: around the length of the limb.
{"what": "ship cannon on a wooden truck",
 "works": "The barrel rocks on its two trunnions, ... : how the REAL one works, what drives what",
 "checked": "address of the page or the video that shows the real one, or: known, why",
 "front": [1, 0, 0],
 "on": {"Head": "Torso", "Crate*": "Ground"},      what carries a part, when the model says something else. One root only. Ground: lies beside the thing, does not follow it
 "joints": {
  "Barrel": {"turn": {"side": [-9, 5]}, "at": [.33, 0, 2.9], "plus": "muzzle down", "why": "rocks on its trunnions", "needs": {"-": {"Wedge": -1.5}}},      needs: what must move first for the - or the + side (the wedge pulled back, the door opened). at: the centre of the real axle, 3 numbers of the model, never counted from the part it hangs on; or 2 numbers, a pixel of the reference: the middle of the part under it; left out: the origin of the part
  "Wheel_FL": {"spin": "auto", "why": "loose on a fixed axle"},      auto: its own axis, found on its shape; or an axis. + rolls forward
  "Magazine": {"slide": {"up": [-.6, 0]}, "leaves": "it comes out in the hand", "why": "..."},
  "Forearm_L": {"in": "Arm_L", "at": [262, 540], "turn": {"bend": [0, 130]}, "toward": "front", "soft": .6, "why": "elbow"},      a joint INSIDE a part: it is cut and bent there. soft: length of the bend over the thickness, .15 bone, armour, wood; .6 flesh; 1 cloth. toward: where the end goes when it folds, needed when the limb is straight
  "Tail": {"chain": 4, "turn": {"side": [-25, 25], "up": [-25, 25]}, "soft": 1, "why": "..."}},      Tail_1 to Tail_4. "links": true: each link of a chain stays stiff
  "Steer_FL": {"empty": true, "on": "Body", "turn": {"up": [-32, 32]}, "why": "the knuckle: turns with the steering, the wheel turns on it, the caliper follows it"},      a joint with no part of its own; "on" above hangs the parts on it. Its place: "at", or the middle of what it carries
  "Wiper_L": {"turn": {"around": [0, 85]}, "axis": [.6, 0, .8], "why": "..."},      around: any other axis
 "split": {"Wedge": {"from": "Body", "at": [[-3, 0, 1.6], [-4.3, 0, 1.76]]}},      a closed piece welded into a part, that moves in the real thing: a point on each shell of it. Better: its own part in model.py
 "still": {"Axle_F": "bolted under the body", "Rivet*": "part of the plate"},      every other part: why it never moves by itself. * allowed
 "same_axis": {"Axle_F": "the wheels turn on it, it does not turn"},      a part on the axis of a spinning one that stays still
 "through": {"Scarf>Skull": "cloth, it gives way"},      contact that is right, and why. * allowed
 "inside": {"Door_*": ["Seat_*", "Dash", "Steering_wheel"], "Hood": ["Engine", "Battery"], "Barrel": "the planks of the bed, already built"},      what one finds behind each thing that opens: parts that must come into view, or the reason there is nothing
 "simple": ["Seat_*", "Dash"],      a plain base inside that the picture never showed (or the same key in state.json): kept out of the board and of the film
 "floats": {"Orb": "magic, it hangs in the air"},      a part that follows a joint and touches nothing of it, and why
 "swap_sides": true,      the parts were named from the side of the viewer: turns every _L into _R and back. Everything written in this file then uses the NEW names
 "moves": {"Aim high": [{"Barrel": -9}], "Roll": [{"Wheel_*": 180, "Root": {"slide_front": 2}}, {}]}}      two to five things it really does: poses one after the other, several joints together. A number moves the first way of a joint (up, front, side, bend, twist in this order); else {"side": 20, "slide_front": 2}. Root: the whole thing on the ground
"""
import sys; sys.dont_write_bytecode = True
import fnmatch, glob, json, math, os, re, shutil, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import clash
ORDER = ["up", "front", "side", "bend", "around", "twist", "spin"]; SPIN = r"wheel|tyre|rotor|propell|fan|chuck|bit|gear|cog|pulley|turbine|saw|reel|crank"
unit = lambda v: np.asarray(v, float) / max(float(np.linalg.norm(v)), 1e-12)
def spinmat(axis, deg):
    x, y, z = unit(axis); a = math.radians(deg); K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
SIDE = re.compile(r"(?i)(?<![a-z])(?:([FRBM]?)(L|R)|(left|right))(?![a-z0-9])")
def side_of(n): m = SIDE.search(n); return m and (1 if (m[2] or m[3]).lower() in ("l", "left") else -1)
def wrong_side(joints, mid, swap):
    """An "at" that lies on the part of the other hand: written with the names from before swap_sides."""
    R = []
    for k, v in joints.items():
        a, p = v.get("at"), v.get("in", k); q = other_side(p)
        if a and len(a) == 3 and all(x is not None for x in a) and q != p and p in mid and q in mid and np.linalg.norm(mid[q] - a) < .5 * np.linalg.norm(mid[p] - a): R.append(f'SIDES: "at" of {k} lies on {q}. ' + ("With swap_sides this file uses the names AFTER the swap: exchange the two joints" if swap else "Exchange the two \"at\""))
    return R
def other_side(n):
    """Arm_L -> Arm_R, Wheel_FR_rim -> Wheel_FL_rim"""
    T = dict(l="r", r="l", left="right", right="left"); f = lambda w: (t := T[w.lower()]) and (t.upper() if w.isupper() else t.capitalize() if w[0].isupper() else t); return SIDE.sub(lambda m: (m[1] or "") + f(m[2]) if m[2] else f(m[3]), n, 1)
def match(name, table):
    if name in table: return table[name]
    return next((v for k, v in table.items() if fnmatch.fnmatchcase(name, k)), None)

# ---- the skeleton, without any 3D program: J = {bone: dict(up, at, dofs=[(turn|slide, name, axis, lo, hi)], ...)}, parents first
def pose(J, P):
    """Matrix 4x4 of each bone in the pose P = {bone: number, or {dof: number}}. * allowed."""
    G = {}
    for n, j in J.items():
        v = match(n, P); v = {} if v is None else v if isinstance(v, dict) else {j["dofs"][0][1]: v} if j["dofs"] else {}; R, t = np.eye(3), np.zeros(3)
        for kind, name, axis, lo, hi in j["dofs"]:
            q = v.get(name)
            if q is None: continue
            if kind == "slide": t = t + axis * q
            else: R = R @ spinmat(axis, q)
        M = np.eye(4); M[:3, :3] = R; M[:3, 3] = j["at"] + t - R @ j["at"]; G[n] = G[j["up"]] @ M if j["up"] else M
    return G
def goto(J, k, name, q):
    """The pose where the joint k is at q, with what must move first: it is there when the joint is half way."""
    d = next(d for d in J[k]["dofs"] if d[1] == name); side = "-" if q < 0 else "+"; end = abs(d[3] if q < 0 else d[4]) or 1; w = min(1, 2 * abs(q) / end); grow = lambda v: {n: x * w for n, x in v.items()} if isinstance(v, dict) else v * w
    return {k: {name: q}, **{n: grow(v) for n, v in ((J[k].get("needs") or {}).get(side) or {}).items()}}
def skin(V, W, names, G):
    A = np.array([G[n] for n in names]); return np.einsum("vb,bij,vj->vi", W, A[:, :3], np.c_[V, np.ones(len(V))])
def ends(j):
    """The poses that try a joint: both ends of each of its movements."""
    return [(d[1], q) for d in j["dofs"] for q in ((90, 200) if d[1] == "spin" else dict.fromkeys(q for q in d[3:5] if abs(q) > 1e-9))]
def blend(a, b, k):
    full = lambda v: v if isinstance(v, dict) else {"": v}; out = {}
    for n in {*a, *b}: x, y = full(a.get(n, {})), full(b.get(n, {})); out[n] = {q: x.get(q, 0) * (1 - k) + y.get(q, 0) * k for q in {*x, *y}}; out[n] = out[n].get("", out[n]) if "" in out[n] else out[n]
    return out

# ---- in Blender
def blender(a):
    import bpy, bmesh
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree
    glb, conf, out = map(os.path.abspath, a[:3]); draft, limits, fast = ("--draft" in a, "--limits" in a, "--fast" in a); st = os.path.abspath(a[a.index("--state") + 1]) if "--state" in a else None; t0 = time.time(); bad, note = [], []
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb); bpy.context.view_layer.update(); H = [o for o in bpy.data.objects if o.type == "MESH"]
    if os.path.isfile(conf) and json.load(open(conf, encoding="utf8")).get("swap_sides"):
        W_ = [other_side(o.name) for o in H]; [setattr(o, "name", f"~{i}") for i, o in enumerate(H)]; [setattr(o, "name", n) for o, n in zip(H, W_)]
    O = {o.name: o for o in bpy.data.objects if o.type == "MESH"}; up0 = {n: (o.parent.name if o.parent and o.parent.type == "MESH" else None) for n, o in O.items()}; piv = {n: np.array(o.matrix_world.translation) for n, o in O.items()}
    for o in list(O.values()): m = o.matrix_world.copy(); o.parent = None; o.data = o.data.copy(); o.data.transform(m); o.matrix_world = Matrix(); m.determinant() < 0 and o.data.flip_normals()
    def geo(o): me = o.data; me.calc_loop_triangles(); V = np.empty(len(me.vertices) * 3, "f"); me.vertices.foreach_get("co", V); T = np.empty(len(me.loop_triangles) * 3, "i"); me.loop_triangles.foreach_get("vertices", T); return V.reshape(-1, 3).astype(float), T.reshape(-1, 3)
    GEO = {n: geo(o) for n, o in O.items()}; ALL = np.concatenate([v for v, _ in GEO.values()]); lo, hi = ALL.min(0), ALL.max(0); size = float((hi - lo).max())
    s = json.load(open(st, encoding="utf8")) if st else {}
    if draft: return start(conf, up0, s)
    c = json.load(open(conf, encoding="utf8")); bad += wrong_side(c.get("joints", {}), {n: v.mean(0) for n, (v, _) in GEO.items()}, c.get("swap_sides")); weld = lambda V: np.unique(np.round(V / size, 6), axis=0, return_inverse=True)[1].ravel()
    def islands(V, T, keep):
        g = weld(V); p = np.arange(g.max() + 1); ok = np.zeros(len(p), bool); ok[g[keep]] = True; E = np.concatenate([g[T[:, [0, 1]]], g[T[:, [1, 2]]]]); E = E[ok[E].all(1)]
        while len(E):
            m = np.minimum(p[E[:, 0]], p[E[:, 1]]); q = p.copy(); np.minimum.at(q, E[:, 0], m); np.minimum.at(q, E[:, 1], m); np.minimum.at(q, p[E[:, 0]], m); np.minimum.at(q, p[E[:, 1]], m); q = q[q]
            if (q == p).all(): break
            p = q
        return np.where(ok[g], p[g], -1)
    for n, v in c.get("split", {}).items():
        V, T = GEO[v["from"]]; L = islands(V, T, np.ones(len(V), bool)); t = BVHTree.FromPolygons(V.tolist(), T.tolist()); pick = {int(L[T[t.find_nearest(Vector(q))[2]][0]]) for q in v["at"]}
        if set(np.unique(L).tolist()) <= pick: bad.append(f"split {n}: {v['from']} is one single shell, make {n} its own part in model.py"); continue
        o = O[v["from"]]; q = o.copy(); q.data = o.data.copy(); bpy.context.scene.collection.objects.link(q); q.name = n
        for x, drop in ((o, True), (q, False)): B = bmesh.new(); B.from_mesh(x.data); B.verts.ensure_lookup_table(); bmesh.ops.delete(B, geom=[B.verts[i] for i in np.nonzero(np.isin(L, list(pick)) == drop)[0]], context="VERTS"); B.to_mesh(x.data); B.free()
        O[n] = q; GEO[n], GEO[v["from"]] = geo(q), geo(o); X = GEO[n][0]; up0[n] = v["from"]; piv[n] = (X.min(0) + X.max(0)) / 2; note.append(f"split {n}: {len(pick)} shell(s) of {v['from']}, {len(GEO[n][1])} triangles, from {X.min(0).round(2).tolist()} to {X.max(0).round(2).tolist()}: is it the right piece?")
    f = unit([*np.array(c.get("front") or [0, -1, 0], float)[:2], 0]); AX = dict(up=np.array([0, 0, 1.]), front=f, side=np.cross([0, 0, 1.], f), x=np.eye(3)[0], y=np.eye(3)[1], z=np.eye(3)[2]); up = {n: match(n, c.get("on", {})) or up0[n] for n in O}; ground = [n for n in O if up[n] == "Ground"]; up.update(dict.fromkeys(ground)); joints = {k: dict(v) for k, v in c["joints"].items()}
    for k, v in joints.items():
        if v.get("empty"): X = [GEO[n][0] for n in O if up[n] == k]; up[k] = v.get("on") if v.get("on") in O or v.get("on") in joints else next(n for n in O if not up[n]); piv[k] = np.mean([(x.min(0) + x.max(0)) / 2 for x in X], 0) if X else (lo + hi) / 2; X or bad.append(f'{k}: an empty joint that carries nothing: "on": {{"part": "{k}"}}')
    for k, v in c["joints"].items():
        for q in ("what", "works", "checked"): (not str(c.get(q) or "").strip(" ?")) and f"{q}: not answered" not in bad and bad.append(f"{q}: not answered")
        if not str(v.get("why") or "").strip(" ?"): bad.append(f"{k}: why? say what the real joint is")
    roots = [n for n in O if not up.get(n) and n not in ground]
    if len(roots) != 1: return finish(out, [f"ROOTS {roots}: one part must carry the others, say it in \"on\""], note, {})
    kin = lambda n: [n, *(kin(up[n]) if up.get(n) else [])]
    # where: a pixel, a point, or the origin of the part
    cam = json.load(open(os.path.join(os.path.dirname(st), s["camera"]), encoding="utf8")) if s.get("camera") else None
    tree = {n: BVHTree.FromPolygons(v.tolist(), t.tolist()) for n, (v, t) in GEO.items()}
    def where(name, at, part):
        if at is None: return piv[part].copy()
        if len(at) == 3: return np.array(at, float)
        if not cam: bad.append(f"{name}: a pixel needs --state, for the camera"); return piv[part].copy()
        R = np.array(cam["R"], float); d = unit(np.array([(at[0] - cam["center"][0]) / cam["focal_px"], (at[1] - cam["center"][1]) / cam["focal_px"], 1.]) @ R); e = np.array(cam["eye"], float); p, H = Vector(e), []
        for _ in range(20):
            h = tree[part].ray_cast(p, Vector(d))
            if h[0] is None: break
            H.append(np.array(h[0])); p = h[0] + Vector(d) * 1e-4 * size
        if not H: bad.append(f"{name}: no {part} under the pixel {at}"); return piv[part].copy()
        return (H[0] + H[min(1, len(H) - 1)]) / 2
    # chains, then the list of bones
    for k in [k for k, v in joints.items() if v.get("chain")]:
        v = joints.pop(k); part = v.get("in", k); n = int(v["chain"]); V = GEO[part][0]; p = where(k, v.get("at"), part); e_ = np.linalg.svd(V - V.mean(0), full_matrices=False)[2][0]; h_ = V @ e_; l_ = float(np.ptp(h_)); r_ = (p @ e_ - h_.min()) / max(l_, 1e-9)
        if not v.get("at") and .2 < r_ < .8:      # its origin is in the middle: a chain starts at the end that holds it
            E_ = [V[h_ < h_.min() + .04 * l_].mean(0), V[h_ > h_.max() - .04 * l_].mean(0)]; W_ = GEO[up[part]][0] if up.get(part) else np.array([[0, 0, hi[2]]]); p = min(E_, key=lambda x: np.linalg.norm(W_ - x, axis=1).min())
        d = np.linalg.norm(V - p, axis=1); cut = np.linspace(0, d.max(), n + 1); mids = [p] + [V[np.argsort(np.abs(d - q))[:max(4, int((np.abs(d - q) <= d.max() / n / 2).sum()))]].mean(0) for q in cut[1:-1]]
        for i, m in enumerate(mids): joints[f"{k}_{i + 1}"] = {**{q: w for q, w in v.items() if q != "chain"}, "at": m.tolist(), **({"in": part, "on": f"{k}_{i}"} if i else {"in": part, "base": True}), **({"tip": V[d.argmax()].tolist()} if i == n - 1 else {})}
    base = dict.fromkeys(ground, "Ground")      # bone of a whole part
    for k, v in joints.items():
        p = v.get("in", k)
        if k == "Root": continue
        if p not in O and not v.get("empty"): bad.append(f"{k}: no part of this name; a joint inside a part says \"in\""); continue
        if "in" not in v or v.get("base"): base[p] = k
    if any("no part of this name" in b for b in bad): return finish(out, bad, note, {})
    rp = roots[0]; base.setdefault(rp, rp); sub = {}
    for k, v in joints.items():
        if v.get("in") and base.get(v["in"]) != k: sub.setdefault(v["in"], []).append(k)
    bone_of = lambda n: next(base[q] for q in kin(n) if q in base); cuts = {}; foot = GEO[rp][0]; foot = np.array([(foot[:, 0].min() + foot[:, 0].max()) / 2, (foot[:, 1].min() + foot[:, 1].max()) / 2, lo[2]]); J = {"Ground": dict(up=None, at=foot, part=None), "Root": dict(up="Ground", at=foot, part=None)}      # Roblox never plays the key of the top bone: the one that moves the whole thing hangs under one that never moves
    J[base[rp]] = dict(up="Root", part=rp); at = {k: where(k, v.get("at"), v.get("in", k)) if not v.get("empty") or len(v.get("at") or []) == 3 else piv[k].copy() for k, v in joints.items() if k != "Root"}; at.setdefault(base[rp], piv[rp]); J[base[rp]]["at"] = at[base[rp]]
    # bones inside a part: a plane across the limb, a soft step along it
    for part, ks in sub.items():
        V, T = GEO[part]
        for k in ks:
            v = joints[k]; u = v.get("on") or (base[part] if part in base else ks[ks.index(k) - 1] if ks.index(k) else bone_of(part)); p = at[k]; q = at.get(u, piv[part]); d1 = unit(p - q) if np.linalg.norm(p - q) > .01 * size else None; side = (V - p) @ (d1 if d1 is not None else unit(V.mean(0) - p)) > 0; L = islands(V, T, side); near = np.where(side, np.linalg.norm(V - p, axis=1), 9e9).argmin(); far = L == L[near]; tip = np.array(v["tip"]) if v.get("tip") else (lambda X, g: X[g > .96 * g.max()].mean(0))(V[far], np.linalg.norm(V[far] - p, axis=1)) if far.any() else p; after = [at[x] for x in ks if joints[x].get("on") == k]; d2 = unit((after[0] if after else tip) - p); n = unit((d1 if d1 is not None else d2) + d2); s_ = (V - p) @ n
            a_, b_ = V[T[:, [0, 1, 2]]].reshape(-1, 3), V[T[:, [1, 2, 0]]].reshape(-1, 3); sa, sb = (a_ - p) @ n, (b_ - p) @ n; x = (sa > 0) != (sb > 0); Z = a_[x] + (b_[x] - a_[x]) * (sa[x] / (sa[x] - sb[x]))[:, None]; Z = Z[np.linalg.norm(Z - p, axis=1) < 3 * max(np.linalg.norm(Z - p, axis=1).min(), .02 * size)] if len(Z) else Z
            if not len(Z): bad.append(f"{k}: nothing of {part} at this place"); thick = .05 * size
            else:
                thick = float(np.median(np.linalg.norm(Z - Z.mean(0), axis=1)) * 2); off = float(np.linalg.norm(Z.mean(0) - p)) / max(thick, 1e-9)
                if off > .45 and not v.get("links"): note.append(f"{k}: {off:.0%} of the thickness away from the middle of the limb: is the axle really there?")
            cuts[k] = dict(p=p, n=n, w=max(float(v.get("soft", .6)), .05) * thick, tip=tip, near=p + n * thick * .6, up=u, links=bool(v.get("links")))
            J[k] = dict(up=u, at=p, part=part, dir=d2, d1=d1 if d1 is not None else d2, thick=thick)
    def weights(part, V, T):
        """One row per point: how much each bone carries it."""
        b0 = base[part] if part in base else bone_of(part); names = [b0, *sub.get(part, [])]; w = np.zeros((len(V), len(names))); w[:, 0] = 1; Z = islands(V, T, np.ones(len(V), bool)) if len(T) else np.zeros(len(V)); hosts = set()
        for k in sub.get(part, []):
            q = cuts[k]; s_ = ((V - q["p"]) @ q["n"]) / q["w"]; L = islands(V, T, s_ > -.5) if len(T) else np.zeros(len(V)); live = s_ > -.5; d_ = np.linalg.norm(V - q["near"], axis=1); near = np.where(live, d_, 9e9).argmin(); mains, both = [L[near]], np.intersect1d(Z[live], Z[~live]); hosts.add(Z[near])
            for z in both:      # a sleeve round an arm: both go through the joint, both bend
                i = np.where(live & (Z == z), d_, 9e9).argmin()
                if z != Z[near] and d_[i] < 1.2 * J[k]["thick"]: mains.append(L[i]); hosts.add(z)
            if Z[near] not in both and (~live).any(): hosts.add(Z[np.where(live, 9e9, np.linalg.norm(V - q["p"], axis=1)).argmin()])
            t = np.clip(s_ + .5, 0, 1); t = t * t * (3 - 2 * t) * (1 if q["links"] else np.isin(L, mains)); i, u = names.index(k), names.index(q["up"]) if q["up"] in names else 0; w[:, i] += w[:, u] * t; w[:, u] *= 1 - t
        if any(cuts[k]["links"] for k in sub.get(part, [])):
            L = islands(V, T, np.ones(len(V), bool))
            for l in np.unique(L): m = L == l; b = w[m].mean(0).argmax(); w[m] = 0; w[m, b] = 1
        elif hosts and len(T) and not np.isin(Z, list(hosts)).all():      # a hem on a cape, a cuff, a buckle: each point follows the surface it lies on
            F = T[np.isin(Z[T[:, 0]], list(hosts))]; t = BVHTree.FromPolygons(V.tolist(), F.tolist()); held = w.copy()
            for i in np.nonzero(~np.isin(Z, list(hosts)))[0]: x, f = (lambda r: (np.array(r[0]), F[r[2]]))(t.find_nearest(Vector(V[i]))); w[i] = bary(x, V[f]) @ held[f]
        return names, w
    def bary(x, P):
        a, b = P[1] - P[0], P[2] - P[0]; q = np.linalg.lstsq(np.c_[a, b], x - P[0], rcond=None)[0]; r = np.clip([1 - q.sum(), *q], 0, 1); return r / r.sum()
    # cut the limb where it bends: the shape and the picture stay, only new lines across, where the faces are too long to bend. As many lines as the 20,000 allow
    whole = {part: O[part].data.copy() for part, ks in sub.items() if any(not cuts[k]["links"] for k in ks)}; other = sum(len(t) for n, (_, t) in GEO.items() if n not in whole)
    for lines, limit in (((-.5, -.2, .0, .2, .5), .45), ((-.5, .0, .5), .45), ((-.5, .5), .45), ((-.5, .5), .9), ((.0,), .9), ((), 9)):
        done = {}
        for part, me in whole.items():
            B = bmesh.new(); B.from_mesh(me)
            for k in sub[part]:
                q = cuts[k]; n_ = Vector(q["n"]); r = 1.6 * J[k]["thick"] + q["w"]; long = lambda x: (lambda h: max(h) - min(h) > limit * q["w"])([v.co.dot(n_) for v in x.verts])
                for h in lines if not q["links"] else ():
                    c0 = Vector(q["p"] + q["n"] * q["w"] * h); F = [x for x in B.faces if (min((v.co - c0).length for v in x.verts) < r or (x.calc_center_median() - c0).length < r) and long(x)]; bmesh.ops.bisect_plane(B, geom=[*F, *{e for x in F for e in x.edges}, *{v for x in F for v in x.verts}], plane_co=c0, plane_no=n_, dist=1e-5 * size)      # smaller, an edge lying in the plane gives a point that is not a number
            bmesh.ops.triangulate(B, faces=B.faces[:]); done[part] = B
        if other + sum(len(B.faces) for B in done.values()) <= 20000: break
    for part, B in done.items():
        o = O[part]; me = o.data; keep = o.copy(); keep.data = whole[part]; bpy.context.scene.collection.objects.link(keep); keep.data.calc_loop_triangles(); before = len(keep.data.loop_triangles); normals = np.array([list(l.vector) for l in me.corner_normals]); pn = np.repeat(np.array([list(p.normal) for p in me.polygons]), [p.loop_total for p in me.polygons], 0); flat = float((normals * pn).sum(1).min()) > .999; B.to_mesh(me); B.free()
        if flat: me.normals_split_custom_set([Vector()] * len(me.loops)) if me.has_custom_normals else None; me.polygons.foreach_set("use_smooth", np.zeros(len(me.polygons), bool)); [me.attributes.remove(x) for x in [me.attributes.get("custom_normal")] if x]
        else:
            m = o.modifiers.new("N", "DATA_TRANSFER"); m.object = keep; m.use_loop_data = True; m.data_types_loops = {"CUSTOM_NORMAL"}; m.loop_mapping = "POLYINTERP_NEAREST"
            with bpy.context.temp_override(object=o, active_object=o, selected_objects=[o]): bpy.ops.object.modifier_apply(modifier="N")
        bpy.data.objects.remove(keep); GEO[part] = geo(o); g_ = len(GEO[part][1]) - before; g_ and note.append(f"{part}: {g_} triangles added across its joints")
    # every part has its bone, each bone its parent
    def carrier(n, p):
        """Bone that carries the point p of the part n."""
        names, w = weights(n, np.array([p]), np.empty((0, 3), int)); return names[int(w[0].argmax())]
    todo = [k for k in joints if k not in J and k != "Root"]
    while todo:
        for k in list(todo):
            part = joints[k].get("in", k); u = joints[k].get("on") if joints[k].get("on") in at else None; ub = u or (bone_of(up[part]) if up.get(part) else "Root")
            if up.get(part) and sub.get(up[part]) and not u: ub = carrier(up[part], at[k])
            if ub in J or ub not in joints: J.setdefault(ub, dict(up="Root", at=piv[rp], part=rp)) if ub not in J else None; J[k] = dict(up=ub, at=at[k], part=None if joints[k].get("empty") else part); todo.remove(k); break
        else: return finish(out, bad + [f"{todo}: carried in a circle"], note, {})
    follow = {}
    for n in O:
        if n in base: continue
        u = next(q for q in kin(up[n]) if q in base or q in sub); follow[n] = carrier(u, piv[n]) if u in sub else base[u]
    for k, j in J.items():      # a bone that hangs from a bent part follows its near bone
        if k in joints and not joints[k].get("on") and j["part"] and base.get(j["part"]) == k and up.get(j["part"]) in follow: j["up"] = follow[up[j["part"]]]
    flat_J, left = {}, dict(J)
    while left:
        n = next((k for k, j in left.items() if j["up"] is None or j["up"] in flat_J), None)
        if n is None: return finish(out, bad + [f"{list(left)}: carried in a circle"], note, {})
        flat_J[n] = left.pop(n)
    J = flat_J; SK = {}
    for n, (V, T) in GEO.items():
        if n in follow: names, w = [follow[n]], np.ones((len(V), 1))
        else: names, w = weights(n, V, T)
        w[w < .02] = 0; k4 = np.argsort(-w, 1)[:, 4:]; np.put_along_axis(w, k4, 0, 1); w /= w.sum(1, keepdims=True); SK[n] = names, w
    owned = {k: np.concatenate([V[SK[n][1][:, SK[n][0].index(k)] > .5] for n, (V, T) in GEO.items() if k in SK[n][0]] or [np.empty((0, 3))]) for k in J}
    def axis_of(k):
        """Its own axis: the direction that sees the roundest shape."""
        V = owned[k]; V = V - (V.min(0) + V.max(0)) / 2; E = np.linalg.svd(V - V.mean(0), full_matrices=False)[2]; best = None
        for e in [*E, *np.eye(3), AX["front"], AX["side"]]:
            a_, b_ = np.linalg.svd(e[None])[2][1:]; q = np.c_[V @ a_, V @ b_]; r = np.linalg.norm(q, axis=1); h = np.degrees(np.arctan2(q[:, 1], q[:, 0])) // 15; m = np.array([r[h == i].max() if (h == i).any() else 0 for i in range(-12, 12)]); v = float(m.std() / max(m.mean(), 1e-9)); best = min(best, (round(v, 3), tuple(e))) if best else (round(v, 3), tuple(e))
        return unit(best[1])
    for k, j in J.items():
        v = joints.get(k, {}); j.update(needs=v.get("needs"), why=v.get("why", ""), plus=v.get("plus", ""), dofs=[], soft=v.get("in") and k in cuts)
        own = owned[k]; reach = own - j["at"] if len(own) else np.zeros((1, 3)); j.setdefault("dir", unit(reach.mean(0)) if np.linalg.norm(reach.mean(0)) > .02 * size else unit(reach[np.linalg.norm(reach, axis=1).argmax()]) if len(own) else AX["up"])
        next_ = [q["at"] - j["at"] for q in J.values() if q["up"] == k and q["part"] != j["part"] and np.linalg.norm(q["at"] - j["at"]) > .02 * size]
        if v.get("in") and len(next_) == 1 and j["dir"] @ unit(next_[0]) < .7: j["dir"] = unit(next_[0])      # a stump of shin under a knee, wider than long: its points say nothing, the ankle does. Without it the knee turned on itself
        for kind in ("turn", "slide"):
            for name, (l, h) in (v.get(kind) or {}).items():
                if name == "bend":
                    d1, d2 = j.get("d1", J[j["up"]].get("dir", j["dir"]) if j["up"] else j["dir"]), j["dir"]; x = np.cross(d1, d2)
                    if v.get("toward"): t = v["toward"]; t = {"back": -AX["front"], "down": -AX["up"], "right": -AX["side"], "left": AX["side"]}.get(t) if isinstance(t, str) and t not in AX else AX[t] if isinstance(t, str) else np.array(t, float); x = np.cross(d2, t)
                    elif np.linalg.norm(x) < .14: bad.append(f'{k}: the limb is straight here, say "toward": where its end goes when it folds'); x = AX["side"]
                    ax = unit(x)
                elif name == "twist": ax = j["dir"]
                elif name == "around" and v.get("axis"): ax = unit(v["axis"])
                elif name in AX: ax = AX[name]
                else: bad.append(f"{k}: unknown axis {name}"); continue
                j["dofs"].append((kind, name if kind == "turn" else "slide_" + name, ax, float(l), float(h)))
        if v.get("spin"): q = v["spin"]; ax = axis_of(k) if q == "auto" else AX[q] if isinstance(q, str) else unit(q); m = max(range(3), key=lambda i: abs(ax[i])); ax = ax * (np.sign(ax @ AX["side"]) if abs(ax @ AX["side"]) > .5 else np.sign(ax[m])); j["dofs"].append(("turn", "spin", ax, -360., 360.)); j["dir"] = ax
        j["dofs"].sort(key=lambda d: (d[0] == "turn", ORDER.index(d[1]) if d[1] in ORDER else 9)); t = [d for d in j["dofs"] if d[0] == "turn"]; j["kind"] = "still" if not j["dofs"] else "spin" if any(d[1] == "spin" for d in t) else "slide" if not t else "hinge" if len(t) == 1 else "ball"
        if k != "Root" and k in joints and not j["dofs"]: bad.append(f"{k}: a joint without turn, slide or spin")
        for d in j["dofs"]:
            if d[3] > 0 or d[4] < 0: bad.append(f"{k} {d[1]}: the range {d[3]:g} to {d[4]:g} does not hold 0, the pose of the picture")
    for n in O:
        r = match(n, c.get("still", {}))
        if n != rp and n not in {v.get("in", k) for k, v in joints.items()} and not str(r or "").strip(" ?"): bad.append(f'{n}: in "joints", or in "still" with the reason')
        if n == rp and base[rp] not in joints and not str(r or "").strip(" ?"): bad.append(f'{n}: the root, say in "still" what it is')
    for k in c.get("still", {}):
        if not any(fnmatch.fnmatchcase(n, k) for n in O): note.append(f"still {k}: no such part")
    for q, seq in (c.get("moves") or {}).items():
        for P in seq:
            for k, v in P.items():
                H = [j for n, j in J.items() if fnmatch.fnmatchcase(n, k)]; miss = [w for w in v if not any(d[1] == w for j in H for d in j["dofs"])] if isinstance(v, dict) else []
                if not H or miss: bad.append(f"moves {q}: {k} {miss or ''} is not a joint of this rig")
    for k, j in J.items():
        for v in (j.get("needs") or {}).values():
            for n in v: n in J or bad.append(f"{k} needs {n}: not a joint of this rig")
    for n in O:
        q = other_side(n)
        if side_of(n) == 1 and q in O and float((GEO[n][0].mean(0) - GEO[q][0].mean(0)) @ AX["side"]) < -.02 * size: bad.append(f'SIDES: {n} is on the right of the model itself, and {q} on its left. L is the left of the character or of the driver, never that of the person who looks: rename them in model.py, or "swap_sides": true here'); break
    kids = lambda k: [k, *(x for q, j in J.items() if j["up"] == k for x in kids(q))]
    # points all over the skin, each with its bones
    rng = np.random.default_rng(0); C = {}
    for n, (V, T) in GEO.items():
        t = V[T]; ar = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1); m = int(np.clip(len(T) / 2, 250, 900)); i = rng.choice(len(T), m, p=ar / ar.sum()); u = rng.random((m, 2)); u[u.sum(1) > 1] = 1 - u[u.sum(1) > 1]; b = np.c_[1 - u.sum(1), u]; C[n] = np.einsum("pk,pki->pi", b, t[i]), np.einsum("pk,pkj->pj", b, SK[n][1][T[i]]), ar.sum()
    tree = {n: BVHTree.FromPolygons(v.tolist(), t.tolist()) for n, (v, t) in GEO.items()}; box = {n: (v.min(0), v.max(0)) for n, (v, _) in GEO.items()}; D3 = [Vector(v).normalized() for v in ((.31, .52, .79), (-.7, .1, -.7), (.2, -.95, .24))]
    def odd(t, v, d):
        n = 0
        for _ in range(40):
            h = t.ray_cast(v, d)
            if h[0] is None: break
            n += 1; v = h[0] + d * 1e-5 * size
        return n % 2
    def deep(n, X):
        """How deep each point is in the part n, 0 outside."""
        r = np.zeros(len(X)); b = box[n]
        for i in np.nonzero(((X > b[0]) & (X < b[1])).all(1))[0]:
            v = Vector(X[i]); p, nn, _, d = tree[n].find_nearest(v)
            if d > .004 * size and (v - p).dot(nn) < 0 and sum(odd(tree[n], v, q) for q in D3) > 1: r[i] = d
        return r
    part_of = {n: set(SK[n][0]) for n in O}; ok_through = c.get("through", {}); FREE = {}
    hub = {}
    for k, j in J.items():
        X = owned[k]; ext = float(np.linalg.norm(np.ptp(X, 0))) if len(X) else size; hub[k] = min(.18 * ext, .06 * size) + (J[k].get("thick", 0) * .8)
    # what goes into what: the real faces, in any pose. A body = the faces of one part held by one bone
    bn = list(J); allow = lambda x, y: any(str(match(q, ok_through) or "").strip(" ?") for q in (f"{x}>{y}", f"{y}>{x}")); body = {}
    for n in O:
        tb = np.array([bn.index(q) if q in bn else -1 for q in SK[n][0]])[SK[n][1].argmax(1)][GEO[n][1]]
        for b in np.unique(tb[tb >= 0]):
            i, q = np.unique(GEO[n][1][(tb == b).all(1)], return_inverse=True)
            if len(i): body[n, int(b)] = (GEO[n][0][i], SK[n][1][i], q.reshape(-1, 3))
    bk = list(body); up_ = [bn.index(J[k]["up"]) if J[k]["up"] else -1 for k in bn]; crease = {i: max(hub[k], .036 * size, 1.3 * J[k].get("thick", 0) + (cuts[k]["w"] if k in cuts else 0)) for i, k in enumerate(bn)}      # the fold of the joint itself folds on itself, that is what a fold does
    PQ = np.array([(i, k) for i in range(len(bk)) for k in range(i) if bk[i][1] != bk[k][1] and not allow(bk[i][0], bk[k][0])], int).reshape(-1, 2); TR = {}; rest_, near = {}, {}
    def cuts_(P, S=None):
        """{(body, body): (length of the cut, width, place)} in the pose P, without what only rubs; S: only what these bones move against what they do not."""
        G = pose(J, P); live = [not np.allclose(np.stack([G[q] for q in SK[n][0] if q in G]), np.eye(4), atol=1e-9) for n, _ in bk]; W = [skin(body[k][0], body[k][1], SK[k[0]][0], G) if m else body[k][0] for k, m in zip(bk, live)]; lo_, hi_ = np.stack([w.min(0) for w in W]), np.stack([w.max(0) for w in W]); live = np.array(live); I, K = PQ.T; T, R = {}, {}
        m = (lo_[I] <= hi_[K]).all(1) & (lo_[K] <= hi_[I]).all(1) & (live[I] | live[K] | (not P))
        if S is not None: s_ = np.array([bn[b] in S for _, b in bk]); m &= s_[I] != s_[K]
        def tr(i):
            if i not in T: T[i] = TR.get(i) if not live[i] and i in TR else BVHTree.FromPolygons(W[i].tolist(), body[bk[i]][2].tolist())
            if not live[i]: TR[i] = T[i]
            return T[i]
        def cross(i, k, by=None):
            """Where the faces of i and k cut, the fold of their joint left out; by: with i pushed that way."""
            V = W[i] if by is None else W[i] + by; o = (tr(i) if by is None else BVHTree.FromPolygons(V.tolist(), body[bk[i]][2].tolist())).overlap(tr(k)); (_, x), (_, y) = bk[i], bk[k]
            if not o: return np.zeros((0, 3))
            o = np.array(o)
            if by is None: m_ = near.setdefault((int(i), int(k)), (np.zeros(len(body[bk[i]][2]), bool), np.zeros(len(body[bk[k]][2]), bool))); m_[0][o[:, 0]] = True; m_[1][o[:, 1]] = True
            p = clash.cut(V[body[bk[i]][2][o[:, 0]]], W[k][body[bk[k]][2][o[:, 1]]])
            for a, b in ((x, y), (y, x)):
                if up_[a] == b: p = p[np.linalg.norm(p - (G[bn[b]] @ np.r_[J[bn[a]]["at"], 1])[:3], axis=1) > crease[a]]
            return p
        for i, k in PQ[m]:
            p = cross(i, k); a0, b0 = rest_.get((i, k), (0, 0))[:2]
            if len(p):
                a, b, n_ = clash.size(p)
                if P and (a <= max(.02 * size, a0 + .03 * size if a0 else 0) or b <= b0 + .008 * size): continue      # what crossed at rest counts when it gets worse
                if P:      # a wedge on its bed, a door on its seal: pushed apart by a hair they are free, it only rubs
                    x, y = (i, k) if len(body[bk[i]][2]) < len(body[bk[k]][2]) else (k, i); n_ = n_ * .01 * size
                    if any(clash.size(cross(x, y, s_ * n_))[0] <= .02 * size for s_ in (1, -1)): continue
                R[int(i), int(k)] = (a, b, p.mean(0))
            else:      # swallowed whole: no face cuts another
                for a, b in ((i, k), (k, i)):
                    if (lo_[a] > lo_[b]).all() and (hi_[a] < hi_[b]).all() and (not P or (i, k) not in rest_) and sum(odd(tr(b), Vector(W[a][0]), q) for q in D3) > 1: R[int(i), int(k)] = (*np.sort(hi_[a] - lo_[a])[:0:-1].tolist(), W[a].mean(0))
        return R
    rest_ = cuts_({})
    def meets(P, S=None):
        """What goes into what, the longest cut first. The rest itself is no clash."""
        if not P: return []
        return sorted((dict(parts=[bk[i][0], bk[k][0]], bones=[bn[bk[i][1]], bn[bk[k][1]]], depth=a, body=(i, k), place=np.round(at, 2).tolist(), pose=P) for (i, k), (a, _, at) in cuts_(P, S).items()), key=lambda x: -x["depth"])
    def hits(k, P, S): return [(x["depth"], *(x["parts"] if x["bones"][0] in S else x["parts"][::-1]), x["place"]) for x in meets(P, S)]
    for (i, k), (cl, cw, at) in rest_.items():
        (n, x), (m, y) = bk[i], bk[k]
        if n != m and up_[x] != y and up_[y] != x and cl > .02 * size and cw > .008 * size: note.append(f"CROSS AT REST: {n} and {m} already go through each other, {cl / size:.1%} of the size, near {np.round(at, 2).tolist()}. They move apart: put one beside the other in the model, or it is hidden and you say so")
    def touch(a, b, e=.008):
        """Do two parts meet, at rest?"""
        for x, y in ((a, b), (b, a)):
            X = np.concatenate([C[x][0], GEO[x][0][:: max(1, len(GEO[x][0]) // 1500)]]); X = X[((X > box[y][0] - e * size) & (X < box[y][1] + e * size)).all(1)]
            if any(tree[y].find_nearest(Vector(p), e * size)[0] is not None for p in X): return True
        return any(q > 0 for q in deep(b, C[a][0])[:]) or any(q > 0 for q in deep(a, C[b][0])[:])
    for k, j in J.items():
        if k in ("Root", "Ground") or not j["dofs"]: continue
        S = set(kids(k)); M = [n for n in O if part_of[n] & S]; X = np.concatenate([C[n][0][C[n][1][:, [x in S for x in SK[n][0]]].sum(1) > .5] for n in M]) if M else np.empty((0, 3))
        if not len(X): bad.append(f"{k}: carries nothing, Roblox drops such a bone"); continue
        for kind, name, ax, l, h in j["dofs"]:
            full = 90. if name != "spin" else 90.; ends_ = [(sg, abs(e)) for sg, e in ((-1, l), (1, h)) if abs(e) > 1e-9]
            if limits and name != "spin": ends_ = [(-1, .5 * size if kind == "slide" else 120.), (1, .5 * size if kind == "slide" else 120.)]
            if name == "spin": ends_ = [(1, 90.)] if limits else [(1, 180.)]
            for sg, e in ends_:
                n_ = 20 if limits else 6
                for i in range(1, n_ + 1):
                    q = sg * e * i / n_; z = hits(k, goto(J, k, name, q), S)
                    if z and limits:      # to the degree
                        a_, b_ = q - sg * e / n_, q
                        for _ in range(4): c_ = (a_ + b_) / 2; y = hits(k, goto(J, k, name, c_), S); a_, b_, z = (a_, c_, y) if y else (c_, b_, z)
                        q = a_
                    if z: d, n, m, spot = z[0]; FREE.setdefault(f"{k} {name}", {})[sg] = (q, n, m, spot); (not limits) and bad.append(f"HITS: {k} {name} {q:+.3g}: {n} goes into {m}, a cut of {d / size:.1%} of the size, near {spot}. Less range, a hollow for it, or \"through\" with the reason"); break
        # held: something of it still touches what carries it
        stay = [n for n in O if not part_of[n] & S]
        if stay and not joints[k].get("leaves") and k not in cuts:
            X1 = X[np.argsort(np.linalg.norm(X - j["at"], axis=1))[:1500]]
            def gap(Y, who): return min((0. if (Vector(y) - p).dot(n) < 0 and d < .05 * size else d) for y in Y[:: max(1, len(Y) // 400)] for m in who for p, n, _, d in [tree[m].find_nearest(Vector(y))])
            g_ = {n: gap(X1[::4], [n]) for n in stay}; who = [n for n in stay if g_[n] < .02 * size] or [min(g_, key=g_.get)]; g0 = gap(X1, who)
            for name, q in ends(j):
                G = pose(J, goto(J, k, name, q)); A = G[k] @ np.linalg.inv(G[j["up"]]); g = gap(X1 @ A[:3, :3].T + A[:3, 3], who)
                if g > g0 + .012 * size: bad.append(f"COMES OFF: {k} {name} {q:+.3g}: {g / size:.1%} of the size away from what held it ({', '.join(who[:3])}). Its axle is not in the contact: \"at\", or build what holds it")
        # what it takes along holds to it, and not to what stays behind
        if len(S) < len(J) - 2:
            seen_ = [n for n in M if n in base or n in sub]; i = 0; wait = [n for n in M if n not in seen_]
            while i < len(seen_): new = [n for n in wait if touch(seen_[i], n)]; seen_ += new; wait = [n for n in wait if n not in new]; i += 1
            for n in wait:
                if follow.get(n) == k and not str(match(n, c.get("floats", {})) or "").strip(" ?"): bad.append(f'FLOATS: {n} moves with {k} and touches nothing that moves with it. Build what holds it (the frame of a window, the pin of a badge), or "floats": why')
        if j["kind"] == "spin":
            ax = j["dofs"][-1][2]; Y = np.concatenate([C[n][0] for n in M]); w_ = np.concatenate([np.full(len(C[n][0]), C[n][2] / len(C[n][0])) for n in M]); perp = lambda Z: (Z - j["at"]) - ((Z - j["at"]) @ ax)[:, None] * ax; r = np.linalg.norm(perp(Y), axis=1); R_ = float(np.quantile(r, .98)); off = float(np.linalg.norm((perp(Y) * w_[:, None]).sum(0) / w_.sum())) / max(R_, 1e-9); j["radius"] = R_; al = (Y - j["at"]) @ ax; span = al.min(), al.max()
            if off > .09 and not joints[k].get("off_axis"): bad.append(f"WOBBLES: {k}: its middle is {off:.0%} of its radius away from the axis. \"at\" = the centre of the axle, or \"off_axis\": why (a crank, a cam)")
            for n in O:
                if part_of[n] & S or str(match(n, c.get("same_axis", {})) or "").strip(" ?"): continue
                Z = C[n][0]; q = perp(Z); rn = np.linalg.norm(q, axis=1); az = (Z - j["at"]) @ ax; a_, b_ = np.linalg.svd(ax[None])[2][1:]; hh = np.degrees(np.arctan2(q @ b_, q @ a_)) // 30; mr = np.array([rn[hh == i].max() if (hh == i).any() else 0 for i in range(-6, 6)])
                if np.linalg.norm(q.mean(0)) < .12 * max(rn.max(), 1e-9) and mr.std() < .16 * max(mr.mean(), 1e-9) and az.min() < span[1] + .06 * size and az.max() > span[0] - .06 * size: bad.append(f'SAME AXIS: {n} is round and sits on the axis of {k}, but stays still. In the real thing, does it turn too (a chuck turns with its bit)? Then hang it on {k}; else "same_axis": why')
    if limits:
        for q, z in FREE.items(): print("FREE", q, *(f"{'+' if sg > 0 else '-'}: up to {v[0]:+.3g}, then {v[1]} goes into {v[2]} near {v[3]}" for sg, v in sorted(z.items())))
        for k, j in J.items():
            for d in j["dofs"]:
                if f"{k} {d[1]}" not in FREE and k != "Root": print("FREE", k, d[1], "never hits")
        print("FREE is not true: the range is what the REAL joint does, never past what is free")
    # several joints at once: the sword in the head, the leg in the belly
    JH = {k: dict(j, needs=joints.get(k, {}).get("needs")) for k, j in J.items()}; TG, share, PP, LL = clash.together(J, meets, needs=JH); t1 = time.time()
    for r in TG: r["rate"] > .15 and bad.append(f"TOGETHER: {r['parts'][0]} goes into {r['parts'][1]} in {r['rate']:.0%} of the poses, near {r['place']}: {r['why']}. Less range, another place at rest, or \"through\" with the reason")
    for n, seq in (c.get("moves") or {}).items():
        K_ = [{}, *seq, {}]; z = next(((i + x / 8, r[0]) for i in range(len(K_) - 1) for x in range(1, 9) if (r := meets(blend(K_[i], K_[i + 1], x / 8)))), None)
        if z: bad.append(f"TOGETHER: the gesture \"{n}\", key {z[0]:.1f}: {z[1]['parts'][0]} goes into {z[1]['parts'][1]} near {z[1]['place']}. Another way round")
    if limits: print(f"TOGETHER {share:.0%} of 700 poses"); [print(f"TOGETHER   {r['rate']:.1%} {' > '.join(r['parts'])}: {r['why']}") for r in TG]; [print("PROBLEM", q) for q in bad if q.startswith("TOGETHER: the g")]; print(f"{time.time() - t0:.0f} s. The ranges of rig.json are the ones tried together"); return 0
    # for the game: the same sum on the same faces, those that can meet and the ones round them. Sixty new poses are kept with their answer, to try the script on
    pr = [p for p in sorted({r["body"] for R in LL for r in R}) if p in near]; use = sorted({q for p in pr for q in p}); pts, B_ = 0, []
    for i in use:
        V, _, F = body[bk[i]]; m = np.zeros(len(F), bool)
        for p in pr:
            if i in p: m |= near[p][p.index(i)]
        q = np.zeros(len(V), bool); q[F[m]] = True; u, w = np.unique(F[q[F].any(1)], return_inverse=True); B_.append([bk[i][1], V[u].round(4).tolist(), w.reshape(-1, 3).tolist()])
    solid = dict(names=[bk[i][0] for i in use], bodies=B_, pairs=[[use.index(i), use.index(k), max(.02 * size, r_[0] + .03 * size if r_[0] else 0), r_[1] + .008 * size] for i, k in pr for r_ in [rest_.get((i, k), (0, 0))]], crease=[crease[i] for i in range(len(bn))], push=.01 * size, tries=[[q, sorted({" / ".join(r["parts"]) for r in meets(q)})] for q in clash.poses(JH, 60, np.random.default_rng(5))])
    print(f"TOGETHER for the game: {sum(len(q[2]) for q in B_):,} real faces of {len(use)} parts, {len(pr)} pairs"); print(f"TOGETHER {share:.0%} of 700 poses, {len(TG)} pairs, {time.time() - t0:.0f} s"); [print(f"TOGETHER   {r['rate']:.1%} {' > '.join(r['parts'])}: {r['why']}") for r in TG[:14]]
    # soft joints: nothing torn, nothing pinched
    for k in cuts:
        if cuts[k]["links"]: continue
        part = J[k]["part"]; V, T = GEO[part]; names, w = SK[part]; zone = np.linalg.norm(V - J[k]["at"], axis=1) < 1.3 * J[k]["thick"] + cuts[k]["w"]; tz = T[zone[T].all(1)]; nr = J[k]["dir"]
        if len(tz) < 6: continue
        E = np.concatenate([tz[:, [0, 1]], tz[:, [1, 2]], tz[:, [2, 0]]]); L0 = np.linalg.norm(V[E[:, 0]] - V[E[:, 1]], axis=1); big = L0 > .15 * J[k]["thick"]; band = np.abs((V - J[k]["at"]) @ cuts[k]["n"]) < .12 * cuts[k]["w"] + 1e-6; band &= zone; thin = lambda Y: float(np.linalg.svd(Y - Y.mean(0), compute_uv=False)[1]) if len(Y) > 3 else 0
        for name, q in ends(J[k]):
            Y = skin(V, w, names, pose(J, {k: {name: q}})); L1 = np.linalg.norm(Y[E[:, 0]] - Y[E[:, 1]], axis=1); r = float((L1[big] / L0[big]).max()) if big.any() else 1; t = thin(Y[band]) / max(thin(V[band]), 1e-9)
            if r > 3.2: bad.append(f"STRETCHED: {k} {name} {q:+.3g}: an edge gets {r:.1f} times longer. More \"soft\", or less range")
            if t < .45: bad.append(f"PINCHED: {k} {name} {q:+.3g}: the limb keeps {t:.0%} of its thickness. More \"soft\", or less range")
    # two closed pieces of one part, one on the other: neither is left behind
    for part in sub:
        V, T = GEO[part]; names, w = SK[part]; Z = islands(V, T, np.ones(len(V), bool)); ks = [k for k in sub[part] if not cuts[k]["links"]]
        for z in np.unique(Z) if ks else ():
            F = T[Z[T[:, 0]] != z]; m = np.nonzero(Z == z)[0]
            if not len(F): break
            t = BVHTree.FromPolygons(V.tolist(), F.tolist()); m = m[:: max(1, len(m) // 200)]; r = [t.find_nearest(Vector(V[i])) for i in m]; at_ = [(i, F[q[2]], np.array(q[0])) for i, q in zip(m, r) if q[3] < .01 * size]
            for k in ks:
                far = [(i, f, x) for i, f, x in at_ if np.linalg.norm(x - J[k]["at"]) > 1.3 * J[k]["thick"] + cuts[k]["w"]]
                if not far: continue
                I_, F_, B_ = np.array([q[0] for q in far]), np.array([q[1] for q in far]), np.array([bary(x, V[f]) for i, f, x in far])
                for name, q in ends(J[k]):
                    Y = skin(V, w, names, pose(J, {k: {name: q}})); g = np.linalg.norm(Y[I_] - (Y[F_] * B_[..., None]).sum(1), axis=1)
                    if np.median(g) > .015 * size: bad.append(f"LEFT BEHIND: {k} {name} {q:+.3g}: a piece of {part} near {V[I_].mean(0).round(2).tolist()} does not follow what it lies on, {np.median(g) / size:.1%} of the size apart"); break
    # what a movement uncovers: skin that nobody sees at rest
    N = {n: np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]) for n, (V, T) in GEO.items()}; order = list(O); first = np.cumsum([0, *(len(GEO[n][1]) for n in order)]); see = [unit(v) for v in [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-.6, .25, 1) if x or y]][::2]
    def shown(G, only=None):
        """Faces seen from outside, among those asked: (mask, area seen from each direction)."""
        P = {n: skin(GEO[n][0], SK[n][1], SK[n][0], G) for n in order}; VV = np.concatenate([P[n] for n in order]); o_ = np.cumsum([0, *(len(P[n]) for n in order)]); TT = np.concatenate([GEO[n][1] + o_[i] for i, n in enumerate(order)]); t = BVHTree.FromPolygons(VV.tolist(), TT.tolist()); nn = np.cross(VV[TT[:, 1]] - VV[TT[:, 0]], VV[TT[:, 2]] - VV[TT[:, 0]]); ar = np.linalg.norm(nn, axis=1) / 2; nn /= np.maximum(2 * ar[:, None], 1e-15); mid = VV[TT].mean(1) + nn * 2e-4 * size; got = np.zeros(len(TT), bool); per = np.zeros(len(see)); idx = np.arange(len(TT)) if only is None else np.nonzero(only & (ar > 1.5e-5 * ar.sum()))[0]
        for i in idx:
            if ar[i] < 1e-12: continue
            v = Vector(mid[i])
            for q, d in enumerate(see):
                c_ = float(nn[i] @ d)
                if c_ > .12 and t.ray_cast(v, Vector(d))[0] is None:
                    got[i] = True; per[q] += ar[i] * c_
                    if only is None: break
        return got, per, ar
    part_no = np.repeat(np.arange(len(order)), np.diff(first))
    def open_(G):
        """How much of the picture is the back of a face, from eight sides, and of which part: Roblox does not draw it, one sees through."""
        P = {n: skin(GEO[n][0], SK[n][1], SK[n][0], G) for n in order}; VV = np.concatenate([P[n] for n in order]); o_ = np.cumsum([0, *(len(P[n]) for n in order)]); TT = np.concatenate([GEO[n][1] + o_[i] for i, n in enumerate(order)]); t = BVHTree.FromPolygons(VV.tolist(), TT.tolist()); m = (VV.min(0) + VV.max(0)) / 2; r = float(np.linalg.norm(np.ptp(VV, 0))) / 2; n_ = np.zeros(len(order)); hit = 0
        for h in (-.35, .35):
            for a_ in range(0, 360, 90):
                d = unit([math.cos(math.radians(a_ + 45 * (h > 0))), math.sin(math.radians(a_ + 45 * (h > 0))), h]); u_, v_ = np.linalg.svd(d[None])[2][1:]
                for x in np.linspace(-1, 1, 38):
                    for y in np.linspace(-1, 1, 38):
                        q = t.ray_cast(Vector(m + (d + u_ * x + v_ * y) * r), Vector(-d))
                        if q[0] is not None: hit += 1; n_[part_no[q[2]]] += q[1].dot(Vector(d)) < -1e-4
        return n_ / max(hit, 1)
    hole0 = open_(pose(J, {}))
    for k, j in J.items():
        if k == "Root" or len(set(kids(k))) >= len(J) - 2: continue
        for name, q in ends(j):
            if name == "spin": continue
            h = open_(pose(J, goto(J, k, name, q))) - hole0; i = int(h.argmax())
            if h[i] > .004: bad.append(f"OPEN: {k} {name} {q:+.3g}: one sees through {order[i]}, {h[i]:.1%} of the picture. What was hidden must be closed and finished (see poses.png)")
    seen0, _, ar0 = shown(pose(J, {})); total = float(ar0[seen0].sum()); REV = []
    for k, j in J.items():
        for name, q in ends(j) if k != "Root" and len(set(kids(k))) < len(J) - 2 else []:
            if name == "spin" or abs(q) < max(abs(x) for n_, x in ends(j) if n_ == name): continue      # the larger end is enough
            g, per, ar = shown(pose(J, goto(J, k, name, q)), ~seen0); sh = float(ar[g].sum()) / total
            who = {n: float(ar[first[i]:first[i + 1]][g[first[i]:first[i + 1]]].sum()) / total for i, n in enumerate(order)}; S = set(kids(k)); ba = sum(v for n, v in who.items() if not part_of[n] & S); w = match(k, c.get("inside", {}))
            if isinstance(w, list): empty = [x for x in w if not any(fnmatch.fnmatchcase(n, x) and v > 2e-4 for n, v in who.items())]; empty and bad.append(f"EMPTY: {k} {name} {q:+.3g}: \"inside\" says {', '.join(empty)}, nothing of that name comes into view when it opens")
            elif ba > .02 and len(str(w or "").strip(" ?").split()) < 3: bad.append(f"EMPTY?: {k} {name} {q:+.3g} shows {ba:.0%} that was hidden, now {', '.join(sorted((n for n in who if not part_of[n] & S), key=lambda n: -who[n])[:4])}. What does one find there in the real one, of this very make and style? Build it, then name its parts: \"inside\": {{\"{k}\": [\"Seat_*\", \"Dash\"]}}, or say why there is nothing")
            if sh > .004: REV.append(dict(joint=k, dof=name, value=q, share=round(sh, 4), parts=[n for n, v in sorted(who.items(), key=lambda x: -x[1]) if v > .001][:4], view=see[int((per * [1 if v[2] > 0 else .2 for v in see]).argmax())].tolist(), faces=np.nonzero(g)[0].tolist()))
    REV = sorted(REV, key=lambda r: -r["share"])[:16]
    # the same parts without bones, each at its joint: for a machine whose parts must also collide
    os.makedirs(os.path.join(out, "rig"), exist_ok=True); rigid = os.path.join(out, "parts.glb"); os.path.exists(rigid) and os.remove(rigid)
    if all(q["links"] for q in cuts.values()):
        at_ = {n: Vector(J[base[n]]["at"] if n in base and base[n] in J else piv[n]) for n in O}
        for n, o in O.items(): o.data.transform(Matrix.Translation(-at_[n])); o.location = at_[n]; o.data.name = n
        bpy.ops.export_scene.gltf(filepath=rigid, export_format="GLB", export_animations=False, export_yup=True)
        for n, o in O.items(): o.data.transform(Matrix.Translation(at_[n])); o.location = (0, 0, 0)
    # armature, weights, export
    for k, j in J.items():      # local frame: X = first hinge, Y = along the bone, or the axis of a spin
        y = unit(j["dir"]); t = next((d[2] for d in j["dofs"][::-1] if d[0] == "turn" and d[1] not in ("spin", "twist")), None);
        if j["kind"] != "spin" and t is not None: x = unit(t); y2 = y - x * (y @ x); y = unit(y2) if np.linalg.norm(y2) > .1 else unit(np.linalg.svd(x[None])[2][1]); z = np.cross(x, y)
        else: z = unit(np.linalg.svd(y[None])[2][1])
        j["len"] = float(max(((owned[k] - j["at"]) @ y).max() if len(owned[k]) else .08 * size, .04 * size)) if k not in ("Root", "Ground") else .12 * size      # along the bone as it is laid now: a cord hung from both ends got one twice its size
        j["y"], j["z"] = y, z; ch = [q for q, w_ in J.items() if w_["up"] == k and k not in ("Root", "Ground")]; j["tail"] = J[ch[0]]["at"] if len(ch) == 1 and np.linalg.norm(J[ch[0]]["at"] - j["at"]) > .05 * size and J[ch[0]]["part"] == j["part"] else j["at"] + y * j["len"]
    A = bpy.data.armatures.new("Rig"); R = bpy.data.objects.new("Rig", A); bpy.context.scene.collection.objects.link(R); bpy.context.view_layer.objects.active = R; bpy.ops.object.mode_set(mode="EDIT")
    for k, j in J.items(): b = A.edit_bones.new(k); b.head = j["at"]; b.tail = j["at"] + j["y"] * j["len"]; b.align_roll(Vector(j["z"])); b.parent = A.edit_bones[j["up"]] if j["up"] else None
    bpy.ops.object.mode_set(mode="OBJECT")
    if len(A.bones) != len(J): bad.append("two bones have the same name")
    for n, o in O.items():
        names, w = SK[n]; o.vertex_groups.clear(); o.name = o.data.name = n + "_Geo"; o.parent = R; m = o.modifiers.new("Rig", "ARMATURE"); m.object = R
        for i, b in enumerate(names):
            g = o.vertex_groups.new(name=b)
            for q in np.unique(w[:, i][w[:, i] > 0]).tolist(): g.add(np.nonzero(w[:, i] == q)[0].tolist(), q, "REPLACE")
    os.makedirs(os.path.join(out, "rig"), exist_ok=True); rigged = os.path.join(out, "rigged.glb"); bpy.ops.export_scene.gltf(filepath=rigged, export_format="GLB", export_skins=True, export_animations=False, export_apply=False, export_all_influences=False, export_def_bones=False, export_yup=True)
    # the file itself, opened again: same skin at rest, same poses
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=rigged); bpy.context.view_layer.update(); R = next(o for o in bpy.data.objects if o.type == "ARMATURE"); shapes = {b.custom_shape for b in R.pose.bones if b.custom_shape}; Q = {o.name[:-4]: o for o in bpy.data.objects if o.type == "MESH" and o not in shapes and o.name.endswith("_Geo")}
    lost = [k for k in J if k not in R.data.bones]; lost and bad.append(f"LOST in the file: {lost}"); set(Q) != set(O) and bad.append(f"LOST parts: {set(O) - set(Q)}")
    if lost: return finish(out, bad, note, {})
    RW = np.array(R.matrix_world); loc = {k: np.array(R.data.bones[k].matrix_local) for k in J}
    def put(P):
        G = pose(J, P); Ri = np.linalg.inv(RW); M = {k: Ri @ G[k] @ RW @ loc[k] for k in J}
        for k, j in J.items(): u = j["up"]; R.pose.bones[k].matrix_basis = Matrix(np.linalg.inv(M[u] @ np.linalg.inv(loc[u]) @ loc[k] if u else loc[k]) @ M[k])
        bpy.context.view_layer.update(); return G
    def drift(P):
        G = put(P); D = bpy.context.evaluated_depsgraph_get(); worst = 0.
        for n, o in Q.items():
            e = o.evaluated_get(D); V = np.array([e.matrix_world @ v.co for v in e.data.vertices]); i = np.linspace(0, len(V) - 1, min(60, len(V))).astype(int); Y = skin(GEO[n][0], SK[n][1], SK[n][0], G); worst = max(worst, float(max(np.linalg.norm(Y - V[q], axis=1).min() for q in i)))
        return worst / size
    test = {k: {d[1]: (d[4] or d[3]) * .7 for d in j["dofs"]} for k, j in J.items() if k != "Root"}; r0, r1 = drift({}), drift(test); r0 > 2e-4 and bad.append(f"REST MOVED: the rigged file is not the model any more, {r0:.2%} of the size"); r1 > 1e-3 and bad.append(f"FILE: the bones of the file do not pose like the plan, {r1:.2%}"); tri = sum(len(p.vertices) - 2 for o in Q.values() for p in o.data.polygons); tri > 20000 and bad.append(f"TRIANGLES {tri:,}: over 20,000 with the cuts of the joints; fewer sides elsewhere, or fewer joints inside parts")
    J_out = {k: dict(up=j["up"], part=j["part"], kind=j["kind"], at=j["at"].round(5).tolist(), tail=np.asarray(j["tail"]).round(5).tolist(), dofs=[[d[0], d[1], d[2].round(6).tolist(), d[3], d[4]] for d in j["dofs"]], why=j["why"], plus=j["plus"], needs=j.get("needs"), soft=bool(j["soft"]), **({"radius": round(j["radius"], 4)} if "radius" in j else {})) for k, j in J.items()}
    glow = {}      # a part that only shines: Studio drops its colour at the import and leaves it grey, Rig.luau gives it back
    for n, o in Q.items():
        b = [next((q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED"), None) if m and m.node_tree else None for m in o.data.materials]; lit = [q for q in b if q and not q.inputs["Base Color"].links and not q.inputs["Emission Color"].links and q.inputs["Emission Strength"].default_value > 0 and max(q.inputs["Emission Color"].default_value[:3]) > 0]
        if lit and len(lit) == len(b): c_ = np.array(lit[0].inputs["Emission Color"].default_value[:3]); c_ = c_ / max(1, c_.max()); glow[n] = np.where(c_ <= .0031308, 12.92 * c_, 1.055 * np.maximum(c_, 1e-9) ** (1 / 2.4) - .055).round(3).tolist()
    REP = dict(solid=solid, glow=glow, sha=__import__("hashlib").sha256(open(glb, "rb").read()).hexdigest(), what=c.get("what"), works=c.get("works"), checked=c.get("checked"), front=f.tolist(), size=size, floor=float(lo[2]), triangles=tri, rigid=os.path.exists(rigid), root=rp, middle={n: ((GEO[n][0].min(0) + GEO[n][0].max(0)) / 2).round(5).tolist() for n in O}, parts=len(O), joints=J_out, carried={n: SK[n][0] for n in O}, still={n: match(n, c.get("still", {})) for n in O if n not in base and n not in sub}, revealed=[{q: w for q, w in r.items() if q != "faces"} for r in REV], moves=c.get("moves", {}), rest_drift=r0, pose_drift=r1, together=dict(share=round(share, 3), pairs=[{q: r[q] for q in ("parts", "bones", "rate", "why", "place", "pose")} for r in TG[:20]]))
    # pictures: the plan of the shots, then the cheap engine of Blender
    S = bpy.context.scene; S.render.engine = "BLENDER_WORKBENCH"; sh = S.display.shading; sh.light, sh.color_type, sh.show_shadows, sh.show_cavity = "STUDIO", "TEXTURE", True, True; sh.cavity_type = "BOTH"; sh.shadow_intensity = .22; S.display.light_direction = (.45, .55, .7); S.render.film_transparent = True; S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_mode = "RGBA"; S.render.image_settings.compression = 0; S.view_settings.view_transform = "Standard"; S.view_settings.exposure = .8; S.display.render_aa = "8"
    for m in bpy.data.materials:      # that engine shows the active picture, or one flat colour: give it the base colour, and glass that lets through
        b_ = m.node_tree and next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not b_: continue
        i_, al = b_.inputs["Base Color"], b_.inputs["Alpha"]; todo, im_, fac, vc = [i_], None, np.array(i_.default_value[:3]), False
        while todo:
            q = todo.pop()
            for l in q.links:
                if l.from_node.type == "TEX_IMAGE": im_ = im_ or l.from_node
                elif l.from_node.type in ("VERTEX_COLOR", "ATTRIBUTE"): vc = True
                else: fac = next((np.array(v.default_value[:3]) for v in l.from_node.inputs if v.type == "RGBA" and not v.links), fac); todo += [v for v in l.from_node.inputs if v.type in ("RGBA", "VECTOR")]
        if im_: m.node_tree.nodes.active = im_
        else: [m.node_tree.nodes.remove(n) for n in list(m.node_tree.nodes) if n.type == "TEX_IMAGE"]
        if vc:      # colour painted on the points: its mean
            C_ = [np.array([a_.data[q].color[:3] for f_ in o.data.polygons if o.data.materials[f_.material_index] == m for q in (f_.loop_indices if a_.domain == "CORNER" else f_.vertices)]) for o in Q.values() if m.name in o.data.materials for a_ in o.data.color_attributes[:1]]; C_ = [v for v in C_ if len(v)]; fac = fac * (np.concatenate(C_).mean(0) if C_ else 1)
        m.diffuse_color = (*np.clip(fac, 0, 1), .4 if al.links and not im_ or al.default_value < .99 or b_.inputs["Transmission Weight"].default_value > .3 else 1)
    lit = os.path.abspath(a[a.index("--scene") + 1]) if "--scene" in a else os.path.join(os.path.dirname(st), "out/scene.blend") if st else ""; LIT = None
    if os.path.isfile(lit):
        with bpy.data.libraries.load(lit) as (q, w): w.scenes = q.scenes[:1]
        LIT = w.scenes[0]
        for im in bpy.data.images:      # a sky kept beside the scene, not in it: Blender paints a missing one pink
            if im.source != "FILE" or im.packed_file or os.path.isfile(bpy.path.abspath(im.filepath)) or not im.filepath: continue
            q = os.path.basename(im.filepath.replace("\\", "/")); f_ = next((os.path.join(r, q) for up in (os.path.dirname(lit), os.path.dirname(os.path.dirname(lit))) for r, _, F_ in os.walk(up) if q in F_), None)
            if f_: im.filepath = f_; im.reload()
            else: bad.append(f"PICTURE LOST: {q}, that {os.path.basename(lit)} needs: everything it lights would be pink. Put it beside the scene, or open the scene and pack it")
    elif not fast: note.append("no out/scene.blend: the pictures get plain studio lamps, not those of the reference (--scene file.blend)")
    turned = bpy.data.objects.new("Lamps", None); S.collection.objects.link(turned); sky = []
    def dress():
        """From here on the pictures show the REAL model: the materials, the lamps, the sky and the colours of the final scene."""
        S.render.engine = "BLENDER_EEVEE"; S.eevee.taa_render_samples = 24; S.view_settings.exposure = 0; S.render.image_settings.compression = 15
        if not LIT:
            w = bpy.data.worlds.new("Sky"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.62, .68, .78, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .75; S.world = w
            for q, e, c_ in (((.5, 0, .9), 3.2, (1, .95, .88)), ((-1.1, 0, -.9), 1.1, (.7, .8, 1))): l = bpy.data.lights.new("Sun", "SUN"); l.energy, l.color, l.angle = e, c_, .2; o = bpy.data.objects.new("Sun", l); S.collection.objects.link(o); o.rotation_euler = Vector(look).to_track_quat("Z", "Y").to_matrix().to_4x4().to_euler(); o.rotation_euler = (o.matrix_basis @ Matrix.Rotation(-q[0], 4, "X") @ Matrix.Rotation(q[2], 4, "Y")).to_euler(); o.parent = turned
            return
        S.world = LIT.world; V = LIT.view_settings; [setattr(S.view_settings, q, getattr(V, q)) for q in ("view_transform", "look", "exposure", "gamma")]; sky.extend((n, n.inputs["Rotation"].default_value[2]) for n in (S.world.node_tree.nodes if S.world and S.world.node_tree else ()) if n.type == "MAPPING")
        for o in LIT.objects:
            if o.type == "LIGHT": S.collection.objects.link(o); o.parent = turned; o.matrix_parent_inverse = Matrix()
        kit = {o.name: o for o in LIT.objects if o.type == "MESH"}; swap = c.get("swap_sides"); lost_ = []
        for n, o in Q.items():
            q = (c.get("split", {}).get(n) or {}).get("from", n); q = kit.get(other_side(q) if swap else q); mats = [x.material for x in q.material_slots] if q else []
            if len(mats) < len(o.data.materials): lost_.append(n); continue
            for i in range(len(o.data.materials)): o.data.materials[i] = mats[i]
            if o.data.color_attributes: o.data.color_attributes[0].name = "Tint"
            elif q.data.color_attributes: o.data.color_attributes.new("Tint", "FLOAT_COLOR", "CORNER").data.foreach_set("color", [1.] * 4 * len(o.data.loops))
        lost_ and note.append(f"not in the lit scene, shown with their file colours: {', '.join(lost_[:8])}")
    def light(d):
        """The lamps turn with the eye: the light of the picture, whatever the side."""
        g = math.atan2(d[1], d[0]) - math.atan2(look[1], look[0]); turned.matrix_world = Matrix.Translation(Vector(mid)) @ Matrix.Rotation(g, 4, "Z") @ Matrix.Translation(-Vector(mid)); [n.inputs["Rotation"].__setattr__("default_value", (0, 0, z - g)) for n, z in sky]
    K = bpy.data.objects.new("Eye", bpy.data.cameras.new("Eye")); S.collection.objects.link(K); S.camera = K; K.data.type = "ORTHO"; K.data.clip_end = 100 * size; K.data.clip_start = 1e-3 * size
    if bad and not fast: fast = REP["stopped"] = True; note.append("problems left: only poses.png is made, five minutes of film would show them wrong. Correct, then the same command")
    PO = dict(rest={}); shots = plan(J_out, REP["moves"], fast); hull = {n: np.unique([f(V @ d) for d in np.random.default_rng(1).normal(size=(60, 3)) for f in (np.argmin, np.argmax)]) for n, (V, _) in GEO.items()}; crowd = lambda Q: np.concatenate([np.concatenate([skin(GEO[n][0][hull[n]], SK[n][1][hull[n]], SK[n][0], G) for n in O]) for G in [pose(J, x["pose"]) for x in Q[:: max(1, len(Q) // 60)]]]); clouds = {q: crowd([x for x in shots if x["kind"] == q]) for q in {x["kind"] for x in shots}}; mid = (lo + hi) / 2
    def eye(d, res, X):
        d = Vector(d).normalized(); q = d.to_track_quat("Z", "Y"); M = np.array(q.to_matrix()); b = (X - mid) @ M; m = (b.min(0) + b.max(0)) / 2; w, h = np.ptp(b, 0)[:2] * 1.06; K.data.ortho_scale = float(max(w, h * res[0] / res[1]) if res[0] >= res[1] else max(h, w * res[1] / res[0])); K.rotation_euler = q.to_euler(); at_ = mid + M @ [m[0], m[1], 0]; K.location = Vector(at_) + d * 10 * size; S.render.resolution_x, S.render.resolution_y = res; bpy.context.view_layer.update(); k = max(res) / K.data.ortho_scale; return lambda P: np.c_[((P - at_) @ M[:, 0]) * k + res[0] / 2, res[1] / 2 - ((P - at_) @ M[:, 1]) * k]
    side = AX["side"]; look = unit(np.array(LIT.camera.matrix_basis)[:3, 2]) if LIT and LIT.camera else unit(f + side * -.62 + np.array([0, 0, .42])); shotdir = os.path.join(out, "rig", "shots"); shutil.rmtree(shotdir, ignore_errors=True); os.makedirs(shotdir); tt = time.time()
    # what moves must be SEEN moving: another side, closer, or through what hides it
    names = list(O); o_ = np.cumsum([0, *(len(GEO[n][0]) for n in names)]); whole = BVHTree.FromPolygons(np.concatenate([GEO[n][0] for n in names]).tolist(), np.concatenate([GEO[n][1] + o_[i] for i, n in enumerate(names)]).tolist()); owner = np.repeat(names, [len(GEO[n][1]) for n in names])
    def line(k):
        while k: yield k; k = J[k]["up"]
    def seen(M, d, hide=(), n_=60):
        T3 = np.concatenate([GEO[n][0][GEO[n][1]] for n in M]); nn = np.cross(T3[:, 1] - T3[:, 0], T3[:, 2] - T3[:, 0]); ar = nn @ d; ar[ar < 0] = 0; got = 0; by = {}
        if ar.sum() < 1e-12: return 0., by
        for i in np.random.default_rng(2).choice(len(ar), n_, p=ar / ar.sum()):
            q = T3[i].mean(0) + unit(nn[i]) * 1e-4 * size; h = None
            for _ in range(40):
                l, _, f_, _ = whole.ray_cast(Vector(q), Vector(d)); h = owner[f_] if l is not None else None
                if h not in hide: break
                q = np.array(l) + d * 1e-4 * size
            if h is None: got += 1
            elif h not in M: by[h] = by.get(h, 0) + 1
        return got / max(1, got + sum(by.values())), by
    looks = [unit(spinmat([0, 0, 1], q) @ look + np.array([0, 0, u_])) for u_ in (0, .7) for q in (0, 64, 180, 244)]; views = {}
    def show(G_, d, cut):      # of a family, the member seen best; with cut, what hides it is taken away, the biggest nuisance first
        v, by = max((seen(m, d) for m in G_), key=lambda q: q[0]); m = max(G_, key=lambda m: seen(m, d)[0]); hide = set()
        while cut and v < .8 and by and len(hide) < 14: hide.add(max(by, key=by.get)); v, by = seen(m, d, hide)
        return v, hide
    simple = [n for n in O if any(fnmatch.fnmatchcase(n, q) for q in s.get("simple") or c.get("simple") or [])]
    def bare(P, d):
        """How much of the picture is a part that is only a simple base, for the person to finish: never shown."""
        if not simple: return 0.
        G = pose(J, P); VV = np.concatenate([skin(GEO[n][0], SK[n][1], SK[n][0], G) for n in names]); t_ = BVHTree.FromPolygons(VV.tolist(), np.concatenate([GEO[n][1] + o_[i] for i, n in enumerate(names)]).tolist()); u_, v_ = np.linalg.svd(np.array(d)[None])[2][1:]; r = float(np.linalg.norm(hi - lo)) / 2; H_ = [owner[q[2]] for x in np.linspace(-1, 1, 48) for y in np.linspace(-1, 1, 48) if (q := t_.ray_cast(Vector(mid + (d + u_ * x + v_ * y) * r), Vector(-d)))[0] is not None]
        return sum(h in simple for h in H_) / max(1, len(H_))
    skip, base_ = set(), {}
    for x in [x for x in shots if x["kind"] in ("end", "move")]:
        on, mv = tuple(x.get("on") or ()), x["kind"] == "move"
        if not on or (on, mv) in views: continue
        G_ = [m for k in on if (m := {n for n in names if any(q == k for b in SK[n][0] for q in line(b))})]; M = set().union(*G_)
        if not M: skip.add((on, mv)); continue
        G_ = [M] if mv else G_; T_ = [(show(G_, d, False)[0] * (1.6 if not i else 1), -i) for i, d in enumerate(looks[:4])]; b_ = T_[0] if mv and T_[0][0] > .4 else max(T_); best, hide = looks[-b_[1]], set()      # a gesture stays on the side of the reference when it shows there
        if simple:      # from the side where one sees the least of it
            wide_ = [y["pose"] for y in shots if y["kind"] == x["kind"] and tuple(y.get("on") or ()) == on]; wide_ += [blend({}, P, .5) for P in wide_] if mv else []; swing = (0,) if mv else (-14, 0, 14)      # the eye swings in the film
            def more(P, i, q):
                e_ = spinmat([0, 0, 1], q) @ looks[i]
                if (i, q) not in base_: base_[i, q] = bare({}, e_)
                return bare(P, e_) - base_[i, q]
            z = [(max(0, *(more(P, -i, q) for q in swing for P in wide_)), -v, -i) for v, i in T_ if v > .12]
            if z: z = min(z, key=lambda q: (q[0] > .004, q[0] > .004 and q[0], q[1])); best = looks[z[2]]; z[0] > .004 and skip.add((on, mv))
        if not mv and b_[0] < .12: skip.add((on, mv)); best, hide = min(((d, show(G_, d, True)) for d in looks), key=lambda q: (len(q[1][1]) + (q[1][0] < .6) * 9, -q[1][0])); hide = hide[1]      # hidden inside: a cutaway for poses.png, nothing for the person
        X = np.concatenate([skin(GEO[n][0][hull[n]], SK[n][1][hull[n]], SK[n][0], pose(J, y["pose"])) for y in shots if tuple(y.get("on") or ()) == on for n in M] or [np.zeros((1, 3))]); c_, h_ = (X.min(0) + X.max(0)) / 2, np.ptp(X, 0) / 2; near = len(M) < len(names) and 2 * np.linalg.norm(h_) < (.6 if hide else .3) * size
        views[on, mv] = dict(view=best.tolist(), hide=sorted(hide), box=np.array([c_ + np.array(q) * np.maximum(h_ * 1.7, .07 * size) for q in np.ndindex(2, 2, 2) for q in [np.array(q) * 2 - 1]]) if near else None)
    REP["inside"] = [k for k in J if (own_ := {n for n in names if k in SK[n][0]}) and own_ <= set(simple)]; REP["unseen"] = list(dict.fromkeys([k for on, mv in skip if not mv for k in on] + REP["inside"]))      # a joint of the simple base: not one bone of it on the pictures
    if not fast: shots = plan(J_out, REP["moves"], fast, skip=skip); clouds = {q: crowd([x for x in shots if x["kind"] == q]) for q in {x["kind"] for x in shots}}
    for x in shots:
        mv = x["kind"] == "move" or bool(x.get("several")); q = views.get((tuple(x.get("on") or ()), mv)) or views.get((tuple(x.get("on") or ()), not mv))
        if mv and simple: x["yaw"] = 0      # looked at from there and nowhere else
        if q and x["kind"] in ("end", "move", "film"): x.update(view=q["view"], hide=q["hide"], near=q["box"] is not None); x["box"] = q["box"]; x["yaw"] = 0 if q["hide"] or x["kind"] != "film" else x.get("yaw", 0)
    shell = {}
    for i, x in enumerate(list(shots)):      # the whole model at rest from the same place: laid over the cutaway, or pale under a move
        if x["kind"] == "move" or x.get("hide"):
            k_ = (json.dumps(x["view"]), x["res"], str(x["box"]), x["kind"] if x["kind"] != "film" else "film")
            if k_ not in shell: shell[k_] = len(shots); shots.append(dict(kind="shell", like=x["kind"], pose={}, res=x["res"], view=x["view"], box=x["box"], on=[]))
            x["before" if x["kind"] == "move" else "shell"] = shell[k_]
    def uncover():
        for o in Q.values(): o.hide_render = False
        for r in REV:      # the uncovered skin, from where it is best seen
            P = goto(J, r["joint"], r["dof"], r["value"]); X = np.concatenate([skin(GEO[n][0], SK[n][1], SK[n][0], pose(J, P)) for n in O]); o_ = np.cumsum([0, *(len(GEO[n][0]) for n in O)]); TT = np.concatenate([GEO[n][1] + o_[i] for i, n in enumerate(O)]); t_ = BVHTree.FromPolygons(X.tolist(), TT.tolist()); TT = TT[r["faces"]]; v_ = unit(r["view"]); TT = np.array([t for t in TT if (nn := unit(np.cross(X[t[1]] - X[t[0]], X[t[2]] - X[t[0]]))) @ v_ > 0 and sum(t_.ray_cast(Vector(X[t].T @ b + nn * 2e-4 * size), Vector(v_))[0] is None for b in ((.33, .33, .34), (.7, .15, .15), (.15, .7, .15), (.15, .15, .7))) > 1] or [[0, 0, 0]]); px = eye(r["view"], (520, 520), X); put(P); f_ = f"r{len(shots):04}_{REV.index(r)}.png"; S.render.filepath = os.path.join(shotdir, f_); bpy.ops.render.render(write_still=True); shots.append(dict(kind="revealed", file=f_, res=(520, 520), pose=P, label=f"{r['joint']} {r['dof']} {r['value']:+g}", small=", ".join(r["parts"]), tris=px(X[TT.ravel()]).round(1).reshape(-1, 6).tolist()))
    quick = lambda x: fast or x["kind"] in ("end", "shell"); dressed = False
    for i, x in sorted(enumerate(shots), key=lambda q: (not quick(q[1]), q[0])):      # the poses of the check first, with the cheap engine; then the real thing
        if fast and x["kind"] == "rest": x["bones"] = {}; continue
        if not quick(x) and not dressed: dressed = time.time(); uncover(); dress()
        d = np.array(x.get("view") or look); quick(x) or light(d); yaw = x.get("yaw", 0); d = spinmat([0, 0, 1], yaw) @ d; box_ = x.pop("box", None); px = eye(d, x["res"], clouds[x.get("like", x["kind"])] if box_ is None else box_); G = put(x["pose"]); [setattr(o, "hide_render", n in x.get("hide", ())) for n, o in Q.items()]; S.render.filepath = os.path.join(shotdir, f"{i:04}.png"); bpy.ops.render.render(write_still=True); H = lambda p, g: (g @ np.r_[p, 1])[:3]; x["bones"] = {k: px(np.array([H(j["at"], G[k]), H(np.asarray(j["tail"]), G[k])])).round(1).tolist() for k, j in J.items() if quick(x) or k not in REP["inside"]}
        x["axes"] = {k: px(np.array([H(j["at"], G[j["up"]] if j["up"] else G[k]) + (G[j["up"]] if j["up"] else np.eye(4))[:3, :3] @ e for e in ring(j)])).round(1).tolist() for k, j in J.items() if j["dofs"] and k in x.get("on", [k]) and k in x["bones"]}
    dressed or uncover()
    for o in Q.values(): o.hide_render = False
    REP["seconds"] = dict(checks=round(tt - t0, 1), pictures=round(time.time() - tt, 1), shots=len(shots), real=round(time.time() - dressed, 1) if dressed else 0); json.dump(shots, open(os.path.join(shotdir, "shots.json"), "w")); return finish(out, bad, note, REP)
def ring(j):
    """The arc of a joint, or its rail, in 3D around its place: what the overlay draws."""
    r = .5 * float(np.linalg.norm(np.asarray(j["tail"]) - j["at"])); d = j["dofs"][-1]
    if d[0] == "slide": return [d[2] * d[3], d[2] * d[4]]
    ax = d[2]; q = unit(np.asarray(j["tail"]) - j["at"]); q = q - ax * (q @ ax); q = unit(q) if np.linalg.norm(q) > .2 else unit(np.linalg.svd(ax[None])[2][1]); l, h = (d[3], d[4]) if d[1] != "spin" else (0, 330); return [spinmat(ax, t) @ q * (j.get("radius", r) * (.8 if d[1] == "spin" else .4 if d[1] == "twist" else 1)) for t in np.linspace(l, h, 25)]
def finish(out, bad, note, rep):
    os.makedirs(os.path.join(out, "rig"), exist_ok=True); json.dump(dict(rep, problems=bad, notes=note), open(os.path.join(out, "rig", "rig.json"), "w", encoding="utf8"), indent=1, ensure_ascii=False); [print("NOTE", x) for x in note]; [print("PROBLEM", x) for x in bad]; return 2 if bad else 0
def start(path, up, s):
    """The draft: what the names say, and a ? everywhere the names say nothing."""
    G = [(SPIN, dict(spin="auto")), (r"head|skull", dict(turn=dict(up=[-60, 60], side=[-30, 35], front=[-25, 25]))), (r"jaw", dict(turn=dict(side=[0, 25]))), (r"arm|wing|sleeve", dict(turn=dict(side=[-120, 40], front=[-90, 90], twist=[-60, 60]))), (r"leg|thigh", dict(turn=dict(side=[-80, 30], front=[-30, 30], twist=[-30, 30]))), (r"boot|foot|paw", dict(turn=dict(side=[-30, 30]))), (r"hand|glove|gaunt|fist", dict(turn=dict(side=[-60, 60], front=[-25, 25], twist=[-70, 70]))), (r"door", dict(turn=dict(up=[0, 65]))), (r"hood|lid|visor|trunk|barrel|hatch", dict(turn=dict(side=[-40, 0]))), (r"tail|cape|cloak|hair|flag|chain|rope|ear|scarf", dict(turn=dict(side=[-20, 20], front=[-15, 15]))), (r"trigger|bolt|drawer|slide|magazine|button", dict(slide=dict(front=[-.1, 0])))]; j, still = {}, {}
    for n in up:
        q = next((v for k, v in G if re.search(rf"(^|[_ ])({k})", n, re.I)), None)
        if q and up[n]: j[n] = {**q, "why": "?"}
        else: still[n] = "?"
    d = dict(what="?", works="?", checked="?", front=s.get("front") or [0, -1, 0], on={}, joints=j, still=still, same_axis={}, through={}, moves={"?": [{next(iter(j), "Root"): 10}]})
    if os.path.exists(path): print("KEPT", path, "exists already: nothing written"); return 2
    json.dump(d, open(path, "w", encoding="utf8"), indent=1, ensure_ascii=False); print(f"DRAFT {path}: {len(j)} joints guessed by the names, {len(still)} parts still. Now think: how does the REAL thing work? references/rig.md. Then the elbows, knees, chains INSIDE the parts, the centres of the axles, the ranges (--limits)"); return 0
def families(J, same=False):
    """Joints shown together: left and right, the four wheels, the links of a chain. same: only when they have the same range, or its mirror."""
    F = {}; short = lambda k: re.sub(r"(?i)_(bone|mesh|geo)(?=_|$)", "", k)
    for k, j in J.items():
        if not j["dofs"] or k == "Root": continue
        n = re.sub(r"(?i)(_|\b)(FL|FR|RL|RR|BL|BR|L|R|left|right|\d+)(?=_|\b|$)", "", short(k)).strip("_ ") or k; F.setdefault((n, j["kind"], str(sorted((d[1], *sorted((abs(d[3]), abs(d[4])))) for d in j["dofs"])) if same else ""), []).append(k)
    twice = [n for n, *_ in F]; return [(short(ks[0]) if twice.count(n) > 1 and same else n, ks) for (n, *_), ks in F.items()]
def plan(J, moves, fast, fps=20, skip=()):
    """Every picture to take: the rest, both ends of each family, the moves, then the film."""
    e = lambda x: x * x * (3 - 2 * x); F = families(J); P = [dict(kind="rest", pose={}, res=(2400, 2400))]
    for n, ks in F:
        for name, _ in dict.fromkeys((d[1], 0) for k in ks for d in J[k]["dofs"]):
            for i in (3, 4):
                p = {k: {name: next((d[i] for d in J[k]["dofs"] if d[1] == name), 0) if name != "spin" else (0, 0, 0, 45, 120)[i]} for k in ks}
                lab = "/".join(dict.fromkeys(f"{v[name]:+g}" for v in p.values())); moves_ = any(abs(v[name]) > 1e-9 for v in p.values())
                if name != "spin": p = {n_: v for k in ks if any(d[1] == name for d in J[k]["dofs"]) for n_, v in goto(J, k, name, p[k][name]).items()}
                if moves_: P.append(dict(kind="end", pose=p, res=(520, 520), on=ks, label=f"{n} {name} {lab}".replace("_", " "), small=J[ks[0]]["why"]))
    stir = lambda P: sum(abs(v) for q in P.values() for v in (q.values() if isinstance(q, dict) else [q]))
    who = lambda seq: [k for k in J if any(match(k, q) is not None for q in seq)]; big = (1200, 1200)
    for n, seq in (moves or {}).items():
        if (tuple(who(seq)), True) not in skip: P.append(dict(kind="move", pose=max(seq, key=stir), res=big, label=n, on=who(seq)))      # the key where most of it moves, not the first: a lid still shut under "Open the chest"
    if fast: return P
    F = [(n, ks) for n, ks in F if (tuple(ks), False) not in skip]; moves = {n: q for n, q in (moves or {}).items() if (tuple(who(q)), True) not in skip}
    big_, used = {}, {k for q in moves.values() for k in who(q)}; far = lambda x: stir(x["pose"])
    for x in P:
        on = tuple(x.get("on") or ())
        if x["kind"] == "end" and (on, False) not in skip and (on not in big_ or far(x) > far(big_[on])): big_[on] = x
    for x in sorted(big_.values(), key=lambda x: set(x["on"]) <= used)[: max(0, 4 - len(moves))]: P.append(dict(x, kind="move", res=big, label=x["label"].rsplit(" ", 2)[0]))      # few gestures: single joints fill the board, first those that no gesture shows
    t, film = 0, []; add = lambda sec, fn, **k: film.extend(dict(kind="film", pose=fn(i / max(1, round(sec * fps) - 1)), res=(900, 840), **k) for i in range(round(sec * fps))); add(1.2, lambda x: {}, title="", on=[], ghost="in"); T = min(1.4, 10 / max(1, sum(len({d[1] for k in ks for d in J[k]["dofs"]}) for _, ks in F)))
    for n, ks in F:
        for name in dict.fromkeys(d[1] for k in ks for d in J[k]["dofs"]):
            def fn(x, ks=ks, name=name):
                r = {}
                for k in ks:
                    d = next((d for d in J[k]["dofs"] if d[1] == name), None)
                    if d: l, h = d[3], d[4]; q_ = 360 * e(x) if name == "spin" else h * e(3 * x) if x < 1 / 3 else h + (l - h) * e(3 * x - 1) if x < 2 / 3 else l * (1 - e(3 * x - 2)); r.update({k: {name: q_}} if name == "spin" else goto(J, k, name, q_))
                return r
            d = next(d for k in ks for d in J[k]["dofs"] if d[1] == name); add(max(T, .6), fn, title=n + (f" x{len(ks)}" if len(ks) > 1 else ""), small=J[ks[0]]["why"], on=ks, dof=[name, *d[3:5], d[0]])
    for n, seq in (moves or {}).items():
        keys = [{}, *seq, {}]; m = len(keys) - 1; add(min(1.0 * m, 3.2, 9 / len(moves)), lambda x: blend(keys[min(int(x * m), m - 1)], keys[min(int(x * m), m - 1) + 1], e(min(x * m - min(int(x * m), m - 1), 1))), title=n, small="several joints together", several=True, on=who(seq))
    for i, x in enumerate(film): x["yaw"] = round(14 * math.sin(2 * math.pi * i / max(1, len(film))), 3)
    return P + film

# ---- the pictures, in the look of present.py
def load(sd, X, i):
    """A picture; for a joint inside the model, what hides it laid over it as a ghost."""
    from PIL import Image
    im = Image.open(os.path.join(sd, X[i].get("file") or f"{i:04}.png")).convert("RGBA")
    if X[i].get("shell"): g = Image.open(os.path.join(sd, f"{X[i]['shell']:04}.png")).convert("RGBA"); g.putalpha(g.getchannel("A").point(lambda v: v * 52 // 255)); im.alpha_composite(g)
    return im
def overlay(im, x, J, show=1., q=2, only=None):
    """The bones laid over the real picture, never a poorer copy of it; the joints that move now in full colour."""
    from PIL import Image, ImageDraw
    if show <= 0: return im
    o = Image.new("RGBA", (im.width * q, im.height * q)); d = ImageDraw.Draw(o); w = max(im.width / 600, .8) * q; hot = set(x.get("on", J)) if only is None else set(only)
    for k, p in x["bones"].items():
        if k in ("Root", "Ground") or x.get("near") and k not in hot: continue
        h, e = np.array(p[0]) * q, np.array(p[1]) * q; v = e - h; n = np.array([-v[1], v[0]]); L = np.linalg.norm(v); n = n / max(L, 1e-9) * min(.13 * L, 13 * w); m = h + v * .16; on = k in hot and J[k]["dofs"]; col = (47, 107, 255, 235) if on else (120, 138, 178, 150)
        if L > 6 * w: d.polygon([tuple(h), tuple(m + n), tuple(e), tuple(m - n)], fill=col, outline=(255, 255, 255, 230 if on else 110), width=max(1, int(1.3 * w))); d.line([tuple(h), tuple(e)], fill=(255, 255, 255, 120), width=max(1, int(w)))
    for k, p in x.get("axes", {}).items():
        if k in hot and k != "Root" and len(p) > 1: pts = [tuple(np.array(v) * q) for v in p]; d.line(pts, fill=(7, 20, 70, 255), width=int(5.5 * w), joint="curve"); d.line(pts, fill=(255, 190, 60, 255), width=int(3 * w), joint="curve")
    for k, p in x["bones"].items():
        if k in ("Root", "Ground") or x.get("near") and k not in hot: continue
        c = np.array(p[0]) * q; r = (7 if k in hot and J[k]["dofs"] else 3.5) * w; d.ellipse([*(c - r), *(c + r)], fill=(255, 255, 255, 255), outline=(10, 32, 120, 255), width=max(1, int(2.4 * w)))
    o = o.resize(im.size, Image.LANCZOS) if q > 1 else o; o.putalpha(o.getchannel("A").point(lambda v: int(v * show))) if show < 1 else None; r = im.copy(); r.alpha_composite(o); return r
WORD = dict(side="tilts", up="turns", around="swings", front="leans", bend="folds", twist="twists", spin="spins")
def word(d): return "slides" if d[0] == "slide" else WORD.get(d[1], "turns")
def span_text(j):
    f = lambda v: f"{v:+.3g}".replace("-", "\u2212") if v else "0"; return "spins all the way" if j["kind"] == "spin" else ", ".join(f"{word(d)} {f(d[3])}{'\u00b0' if d[0] == 'turn' else ''} to {f(d[4])}{'\u00b0' if d[0] == 'turn' else ''}" for d in j["dofs"])
def boards(out, s, fast):
    import present as B
    from PIL import Image, ImageDraw
    rep = json.load(open(os.path.join(out, "rig/rig.json"), encoding="utf8")); J = rep["joints"]; sd = os.path.join(out, "rig/shots"); X = json.load(open(os.path.join(sd, "shots.json"))); pic = lambda i: load(sd, X, i); idx = lambda k: [i for i, x in enumerate(X) if x["kind"] == k]
    E = [*idx("end"), *idx("move")]; cw = 380; cols = 6; rows = -(-(len(E)) // cols); K = Image.new("RGB", (cols * cw, rows * (cw + 44)), (226, 232, 244)); d = ImageDraw.Draw(K)
    for n, i in enumerate(E): im = overlay(pic(i).resize((760, 760), Image.LANCZOS), dict(X[i], bones={k: (np.array(v) * 760 / X[i]["res"][0]).tolist() for k, v in X[i]["bones"].items()}, axes={k: (np.array(v) * 760 / X[i]["res"][0]).tolist() for k, v in X[i].get("axes", {}).items()}), J).resize((cw, cw), Image.LANCZOS); x, y = n % cols * cw, n // cols * (cw + 44); K.paste(im, (x, y + 44), im); d.text((x + 8, y + 8), X[i]["label"][:40], font=B.font(18), fill=(10, 26, 84))
    K.save(os.path.join(out, "rig/poses.png")); Rv = idx("revealed")
    if Rv:
        c = 480; K = Image.new("RGB", (4 * c, -(-len(Rv) // 2) * (c + 44)), (226, 232, 244)); d = ImageDraw.Draw(K)
        for n, i in enumerate(Rv):
            im = pic(i); m = im.copy(); l = Image.new("RGBA", im.size); g = ImageDraw.Draw(l); [g.polygon([(t[0], t[1]), (t[2], t[3]), (t[4], t[5])], fill=(255, 0, 170, 170)) for t in X[i]["tris"]]; m.alpha_composite(l); x, y = n % 2 * 2 * c, n // 2 * (c + 44); d.text((x + 8, y + 8), f"{X[i]['label']}: uncovers {X[i]['small']}"[:80], font=B.font(18), fill=(10, 26, 84))
            for q, z in enumerate((im, m)): z = z.resize((c, c), Image.LANCZOS); K.paste(z, (x + q * c, y + 44), z)
        K.save(os.path.join(out, "rig/revealed.png"))
    if fast: return
    title = (s.get("subject") or rep["what"]).split(",")[0].split(":")[0]; p = B.palette(pic(0)); F = families(J, True); live = [k for k in J if J[k]["dofs"] and k != "Root"]; fact = f"{len(live)} joints that move    {len(J)} bones    {rep['triangles']:,} triangles"
    # the board: glass model with its joints named, then what it does
    rest = pic(0); bb = rest.getchannel("A").getbbox(); ar = np.array([v for q, l in X[0].get("axes", {}).items() if q in live and q not in rep.get("unseen", []) and len(l) > 1 for v in l] or [bb[:2]]); room = int(max(0, -ar.min() + 30, (ar - rest.size).max() + 30))      # the arc of a lid goes higher than the model: it stays in the frame
    if room:
        im = Image.new("RGBA", (rest.width + 2 * room, rest.height + 2 * room)); im.paste(rest, (room, room)); rest = im; ar = ar + room; bb = tuple(v + room for v in bb)
        for q in ("bones", "axes"): X[0][q] = {k_: (np.array(v) + room).tolist() for k_, v in X[0].get(q, {}).items()}
    bb = (*np.minimum(bb[:2], ar.min(0) - 12).astype(int).tolist(), *np.maximum(bb[2:], ar.max(0) + 12).astype(int).tolist()); bw, bh = bb[2] - bb[0], bb[3] - bb[1]; M = idx("move")[:6] or idx("end")[:6]; n = len(M); m, g, W, lw, side_ = 60, 28, 2760, 1560, 330; k = min((lw - 2 * side_) / bw, 1060 / bh); ph = int(np.clip(bh * k + 160, 1000 if n > 4 else 760, 1220)); k = min(k, (ph - 110) / bh)
    old = {i: pic(X[i]["before"]).getchannel("A") for i in M if X[i].get("before")}; box = {}      # each move has its own camera: cut close, all at one scale
    for i in M: B_ = [v.getbbox() for v in (pic(i).getchannel("A"), old.get(i)) if v]; box[i] = tuple(int(f_(b[q] for b in B_)) for q, f_ in enumerate((min, min, max, max)))
    uw, uh, best = max(b[2] - b[0] for b in box.values()), max(b[3] - b[1] for b in box.values()), None
    for cols in range(1, min(n, 3) + 1):
        rows = -(-n // cols); rw, rh = (W - 2 * m - lw - 46 - (cols - 1) * g) // cols, (ph - (rows - 1) * (g + 34)) // rows; z = min(rw * .92 / uw, (rh - 40) / uh); best = max(best, (z, cols, rows, rw, rh)) if best else (z, cols, rows, rw, rh)
    kk, cols, rows, rw, rh = best; K = B.backing(W, 214 + ph + 128, p); y0 = B.header(K, p, title, "The rig: what turns, folds and slides, like the real one", fact); B.shade(K, m, y0, lw, ph); q2 = 2; z = B.panel(lw, ph, p); im = overlay(rest, X[0], J, q=1, only=[v for v in live if v not in rep.get("unseen", [])]); im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS); ox, oy = lw / 2 - (bb[0] + bb[2]) / 2 * k, ph / 2 - (bb[1] + bb[3]) / 2 * k; z.alpha_composite(im, (max(0, int(ox)), max(0, int(oy))), (max(0, -int(ox)), max(0, -int(oy)))); wires = Image.new("RGBA", (lw * q2, ph * q2)); wd = ImageDraw.Draw(wires); d = ImageDraw.Draw(z); T1, T2 = B.font(26), B.font(20, True)
    hid = [name.replace("_", " ") for name, ks in F if all(q in rep.get("unseen", []) for q in ks)]; told = {q for i in M for q in X[i].get("on", [])} | set(rep.get("inside", [])); more_ = [name.replace("_", " ").lower() for name, ks in F if name.replace("_", " ") in hid and not set(ks) <= told]; n_in = sum(set(ks) <= set(rep.get("inside", [])) for _, ks in F); tags = sorted(([name.replace("_", " "), len(ks), J[ks[0]], [np.array(X[0]["bones"][q][0]) * k + (ox, oy) for q in ks]] for name, ks in F if name.replace("_", " ") not in hid), key=lambda t: np.mean([q[0] for q in t[3]])); half = -(-len(tags) // 2)
    def wrap(t, F_, w):
        r, l = [], ""
        for q in t.split(", "):
            l2 = f"{l}, {q}" if l else q
            if F_.getlength(l2) <= w: l = l2
            else: r.append(l + ","); l = q
        return [v for v in r + [l] if v != ","]
    for L, x, anchor in ((tags[:half], 34, "la"), (tags[half:], lw - 34, "ra")):
        if not L: continue
        near = lambda t: min(t[3], key=lambda q: abs(q[0] - x)); L = sorted(L, key=lambda t: near(t)[1]); hs = [40 + 26 * len(wrap(span_text(t[2]), T2, side_ - 60)) for t in L]; gap = float(np.clip((ph - 90 - sum(hs)) / max(1, len(L)), 6, 46)); ys, y = [], 34
        for t, h in zip(L, hs): y = max(y, near(t)[1] - 24); ys.append(y); y += h + gap
        over = max(0, ys[-1] + hs[-1] - (ph - 30))
        for i in range(len(ys))[::-1]: lim = (ph - 30 - hs[i]) if i == len(ys) - 1 else ys[i + 1] - hs[i] - 4; ys[i] = min(ys[i], lim)
        for t, y in zip(L, ys):
            nm = t[0] + (f"  \u00d7{t[1]}" if t[1] > 1 else ""); q = near(t); s_ = 1 if anchor == "la" else -1; e = x + (T1.getlength(nm) + 14) * s_; el = max(e, min(q[0] - 60, x + side_ - 20)) if s_ > 0 else min(e, max(q[0] + 60, x - side_ + 20)); c0 = (*p["ink"], 170); wd.line([(e * q2, (y + 17) * q2), (el * q2, (y + 17) * q2), tuple(v * q2 for v in q)], fill=c0, width=3, joint="curve"); r = 9; wd.ellipse([(q[0] - r) * q2, (q[1] - r) * q2, (q[0] + r) * q2, (q[1] + r) * q2], outline=(*p["ink"], 255), width=4)
            d.text((x, y), nm, font=T1, fill=p["ink"], anchor=anchor); [d.text((x, y + 36 + 26 * i), l, font=T2, fill=tuple(int(v * .6 + 60) for v in p["ink"]) if min(p["panel"]) > 120 else B.PALE, anchor=anchor) for i, l in enumerate(wrap(span_text(t[2]), T2, side_ - 60))]
    z.alpha_composite(wires.resize(z.size, Image.LANCZOS)); K.paste(z, (m, y0)); B.frame(K, m, y0, lw, ph, p, "ours"); B.tab(K, m - 3, y0, "RIG", "every joint, at the place of the real one", p, "ours")
    for i, q in enumerate(M):
        x, y = m + lw + 46 + i % cols * (rw + g), y0 + i // cols * (rh + g + 34); B.shade(K, x, y, rw, rh); z = B.panel(rw, rh, p); im = pic(q); was = old.get(q)
        if was: l = Image.new("RGBA", im.size, (*p["accent"], 0)); l.putalpha(was.point(lambda v: v * 46 // 255)); l.alpha_composite(im); im = l      # where it was at rest, in pale blue
        im = im.crop(box[q]); A_ = np.asarray(im.getchannel("A")) > 128; full = X[q].get("near") and max(A_[0].mean(), A_[-1].mean(), A_[:, 0].mean(), A_[:, -1].mean()) > .25; k_ = max(rw / im.width, rh / im.height) if full else kk; im = im.resize((max(1, math.ceil(im.width * k_)), max(1, math.ceil(im.height * k_))), Image.LANCZOS); im = im.crop(((im.width - rw) // 2, (im.height - rh) // 2, (im.width - rw) // 2 + rw, (im.height - rh) // 2 + rh)) if full else im      # a close view that is cut fills its frame, no square floating in it
        z.alpha_composite(im, ((rw - im.width) // 2, (rh - im.height) // 2)); K.paste(z, (x, y)); B.frame(K, x, y, rw, rh, p, "other"); B.tab(K, x - 3, y, X[q]["label"].upper(), "", p, "other", 23)
    B.footer(K, p, "At rest it is the same model, to the point. Pale blue: where it was before. " + ("It moves too: " + ", ".join(more_[:6]) + (f" and {n_in} joints inside" if n_in else "") + "." if more_ or n_in else "The film: rig.mp4"), False, m); K.convert("RGB").save(os.path.join(out, "4-rig.png"))
    # the film: the model and its bones, side by side, the same instant
    W, H = 1920, 1080; base = B.backing(W, H, p); d = ImageDraw.Draw(base); lg = B.logo(50); base.alpha_composite(lg, (50, 36)); B.spaced(d, 50 + lg.width + 26, 62, title.upper(), B.font(37), (255, 255, 255), 7); d.text((W - 50, 62), f"{len(live)} joints", font=B.font(25, True), fill=B.PALE, anchor="rm"); pw, ph = 895, 810; px = (50, W - 50 - pw); wall = B.panel(pw, ph, p)
    for x in px: B.shade(base, x, 116, pw, ph)
    for x in px: base.paste(wall, (x, 116)); d.rectangle([x - 1, 115, x + pw, 116 + ph], outline=p["line"], width=2)
    fd = os.path.join(out, "rig/film"); shutil.rmtree(fd, ignore_errors=True); os.makedirs(fd); film = idx("film"); jobs = [(n, X[i], (sd, {k: X[k] for k in (i, X[i].get("shell") or i)}, i), base, J, (pw, ph, px), fd) for n, i in enumerate(film)]
    from multiprocessing import Pool
    with Pool(3) as z: z.map(picture, jobs, 12)
    pick = np.linspace(.04 * len(film), .97 * len(film), 12).astype(int); K = Image.new("RGB", (3 * 640, 4 * 360))
    for i, n in enumerate(pick): K.paste(Image.open(os.path.join(fd, f"{n:04}.jpg")).resize((640, 360), Image.LANCZOS), (i % 3 * 640, i // 3 * 360))
    K.save(os.path.join(out, "rig/film.png"))
def guide(out, s):
    """RIG.md and Rig.luau: how the real thing works, what each joint does, how it goes into Studio."""
    rep = json.load(open(os.path.join(out, "rig/rig.json"), encoding="utf8")); J = rep["joints"]; y = lambda v: "{%s}" % ", ".join(f"{q:.6g}" for q in (v[0], v[2], -v[1])); lua = lambda t: json.dumps(str(t), ensure_ascii=False); title = s.get("subject") or rep["what"]; first = {}
    for k, j in J.items(): j["part"] and first.setdefault(j["part"], k)
    carrier = lambda k: rep["root"] if k in (None, "Root") else J[k]["part"] or k; rows = []
    for k, j in J.items():
        if k == "Ground" or k == "Root" and not j["dofs"]: continue
        if k == "Root": rows.append(f"\t{{name = \"Root\", root = true, part = {lua(rep['root'])}, on = \"RigRoot\", at = {y(j['at'])}, dofs = {{" + ", ".join(f"{{name = {lua(d[1])}, axis = {y(d[2])}, min = {d[3]:g}, max = {d[4]:g}{', slide = true' if d[0] == 'slide' else ''}}}" for d in j["dofs"]) + "}},"); continue
        rows.append(f"\t{{name = {lua(k)}, part = {lua(j['part'] or k) if not j['part'] or first.get(j['part']) == k else 'nil'}, {'' if j['part'] else 'empty = true, '}on = {lua(carrier(j['up']))}, at = {y(j['at'])}, dofs = {{" + ", ".join(f"{{name = {lua(d[1])}, axis = {y(d[2])}, min = {d[3]:g}, max = {d[4]:g}{', slide = true' if d[0] == 'slide' else ''}}}" for d in j["dofs"]) + "}},")
    moving = {v for v in first}; P = [f"\t[{lua(n)}] = {{middle = {y(m)}, on = {lua('' if rep['carried'][n][0] == 'Ground' else carrier(rep['carried'][n][0]))}, still = {str(n not in moving).lower()}{', glow = {%s}' % ', '.join(f'{q:g}' for q in rep['glow'][n]) if n in rep.get('glow', {}) else ''}}}," for n, m in rep["middle"].items()]
    ks = list(J); sol = rep["solid"]; unit_ = rep["size"] / 5000; live = [(k, j) for k, j in J.items() if j["dofs"] and k != "Root"]; val = lambda d: 90 if d[1] == "spin" else d[4] if abs(d[4]) >= abs(d[3]) else d[3]; ex = ", ".join(f"{k} = {val(j['dofs'][0]):g}" for k, j in live[:2]); t = open(os.path.join(HERE, "rig.luau"), encoding="utf8").read()
    for a, b in (("%TITLE%", str(title).replace("]", ")")), ("%JOINTS%", "\n".join(rows)), ("%PARTS%", "\n".join(P)), ("%ROOT%", rep["root"]), ("%EXAMPLE%", ex), ("%BONES%", "\n".join(f"\t{{name = {lua(k)}, up = {ks.index(j['up']) + 1 if j['up'] else 0}, at = {y(j['at'])}, ways = {{" + ", ".join(f"{{name = {lua(d[1])}, axis = {y(d[2])}, min = {d[3]:g}, max = {d[4]:g}{', slide = true' if d[0] == 'slide' else ''}}}" for d in j["dofs"]) + "}}," for k, j in J.items())), ("%BODIES%", "\n".join(f"\t{{name = {lua(n)}, bone = {b + 1}, points = \"{' '.join(str(round(v / unit_)) for p in V_ for v in (p[0], p[2], -p[1]))}\", faces = \"{' '.join(str(v) for q in F_ for v in q)}\"}}," for n, (b, V_, F_) in zip(sol["names"], sol["bodies"]))), ("%PAIRS%", ", ".join("{%d, %d, %.4g, %.4g}" % (a + 1, b + 1, *d) for a, b, *d in sol["pairs"])), ("%CREASE%", ", ".join(f"{v:.4g}" for v in sol["crease"])), ("%PUSH%", f"{sol['push']:.4g}"), ("%UNIT%", f"{unit_:.6g}")): t = t.replace(a, b)
    open(os.path.join(out, "Rig.luau"), "w", encoding="utf8", newline="\n").write(t); n_ = lambda v: f"{v:+g}" if v else "0"; u = lambda d: "°" if d[0] == "turn" else ""; T = []
    for k, j in [("Root", J["Root"])] + live if J["Root"]["dofs"] else live:
        need = "; ".join(f"for {a}: first " + ", ".join(f"{n} {v}" for n, v in q.items()) for a, q in (j.get("needs") or {}).items()); roll = f"rolls {2 * math.pi * j['radius'] / 360:.4g} units per degree" if j["kind"] == "spin" and re.search("wheel|tyre|roller", k, re.I) else ""
        T.append(f"| `{k}` | {j['up'] if j['up'] not in ('Root', None) else 'the ground' if k == 'Root' else 'nothing, it carries the rest'} | " + ", ".join(f"`{d[1]}` {'all the way' if d[1] == 'spin' else n_(d[3]) + u(d) + ' to ' + n_(d[4]) + u(d)}" for d in j["dofs"]) + f" | {j['plus']} | {'. '.join(q for q in (j['why'], need, roll) if q)} |")
    still = {}
    for n, w in rep["still"].items(): still.setdefault(w or "carried by its neighbour", []).append(n)
    tg = rep["together"]; meet = f"Tried in 700 poses anywhere in the ranges: {1 - tg['share']:.0%} of them are free. " + ("What can meet, and when:\n\n" + "\n".join(f"- {' and '.join(r['parts'])} ({r['rate']:.1%} of the poses): {r['why']}" for r in tg["pairs"][:10]) if tg["pairs"] else "Nothing goes through anything.")
    md = f"""# {title}: the rig

{rep['works']}

Checked: {rep['checked']}

![the rig](4-rig.png)

## What moves

| Joint | Hangs on | Ways and range | The + side | Why |
|---|---|---|---|---|
{chr(10).join(T)}

`side`: the front goes down (+). `up`: turns to its own left. `front`: leans to its own right. `bend`: folds. `twist`: around the length of the limb. `slide_...`: in the units of the file.

## What does not move, and why

{chr(10).join(f"- {', '.join(v)}: {k}" for k, v in still.items()) or "- nothing: every part has its joint"}

## When several joints move together

{meet}

- `Rig.safe(pose, before)` gives a near pose where nothing goes deep into anything: the arm stops before the blade enters the head, the rest of the body goes on. It reads the real faces of the parts that can meet. What only rubs passes. Call it when a pose is chosen, not at every frame: a blocked pose takes about a hundred tests.
- `Rig.check(model, animation)` reads an animation made by hand and says at which second something goes through something.

## Into Studio

1. Home, Import 3D. {"**`parts.glb`** when the moving parts must also collide (a door, a barrel, a wheel): Rig Type **No Rig**, **Merge Meshes off**. **`rigged.glb`** for everything else: " if rep['rigid'] else "**`rigged.glb`**: "}Rig Type **Custom**, **Keep Zero Influence Bones on**.
2. Select the model in the Explorer. Open `Rig.luau`, copy all of it, paste it in the Command Bar, Enter. It says how many joints are ready.
3. Try it in Play, from a LocalScript:

```lua
local model = workspace:WaitForChild("NAME")
local Rig = require(model:WaitForChild("Rig"))
Rig.try(model)                      -- every joint, one after the other
Rig.pose(model, {{{ex}}})
Rig.pose(model, Rig.safe({{{ex}}}))      -- the same, held before anything goes through anything
```

To animate by hand: Avatar tab, Animation Editor, click the model. The file holds no animation: only the rig, at rest, exactly the model.

- A pose is not sent by the server: the server decides (an attribute, for example), each client calls `Rig.pose`.
- {"The collision of `rigged.glb` does not follow the bones. `parts.glb` does." if rep['rigid'] else "The collision of a mesh does not follow its bones: add simple invisible parts for hits."}
- `Rig.luau` was tried in Studio, in Play, on three models with solid parts (`parts.glb`), not yet with bones: if a joint turns the wrong way, send the message of the Output.
"""
    open(os.path.join(out, "RIG.md"), "w", encoding="utf8", newline="\n").write(md)
def picture(job):
    """One picture of the film."""
    import present as B
    from PIL import Image, ImageDraw
    n, x, file, base, J, (pw, ph, px), fd = job; W, H = base.size; f1, f2, f3 = B.font(38), B.font(25, True), B.font(25); im = load(*file); fr = base.copy(); bn = overlay(im, x, J, min(1, max(0, n / 20 - .25)) if x.get("ghost") else 1); c = (im.width - pw) // 2, (im.height - ph) // 2; cut = (c[0], c[1], c[0] + pw, c[1] + ph); fr.alpha_composite(im.crop(cut), (px[0], 116)); fr.alpha_composite(bn.crop(cut), (px[1], 116)); d = ImageDraw.Draw(fr); y = 116 + ph + 72
    for x_, t in zip(px, ("MODEL", "RIG")): w_ = B.font(22).getlength(t); d.rounded_rectangle([x_ + 14, 129, x_ + 35 + w_, 166], 7, fill=(238, 243, 255)); d.text((x_ + 24, 147), t, font=B.font(22), fill=(10, 26, 84), anchor="lm")
    if x.get("title"):
        d.text((50, y - 18), x["title"].replace("_", " "), font=f1, fill=(255, 255, 255), anchor="lm"); sm = x.get("small") or ""
        while f2.getlength(sm) > 1140: sm = sm[:-4].rstrip(" .,") + "..."
        d.text((50, y + 27), sm, font=f2, fill=B.PALE, anchor="lm")
    if x.get("dof"):
        nm, l, h, kd = x["dof"]; v = next(iter(x["pose"].values()))[nm] if x["pose"] else 0; gx, gw = W - 50 - 495, 495; l, h = (0, 360) if nm == "spin" else (l, h); u = "\u00b0" if kd == "turn" else ""; d.rounded_rectangle([gx, y + 18, gx + gw, y + 27], 4, fill=(20, 50, 150)); z0 = gx + gw * (0 - l) / (h - l); z1 = gx + gw * (v - l) / (h - l); d.rounded_rectangle([min(z0, z1), y + 18, max(z0, z1) + 1, y + 27], 4, fill=(255, 190, 60)); d.ellipse([z1 - 12, y + 10, z1 + 12, y + 34], fill=(255, 255, 255)); d.text((gx, y - 18), word([kd, nm]), font=f3, fill=B.PALE, anchor="lm"); d.text((gx + gw, y - 18), f"{v:+.0f}{u}" if kd == "turn" else f"{v:+.2f}", font=f1, fill=(255, 255, 255), anchor="rm")
    fr.convert("RGB").save(os.path.join(fd, f"{n:04}.jpg"), quality=97, subsampling=0)
def encode(folder, out, fps=20):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; F = sorted(os.listdir(folder)); S.sequence_editor_create(); E = S.sequence_editor; st = E.strips if hasattr(E, "strips") else E.sequences; i = st.new_image("film", os.path.join(folder, F[0]), 1, 1); [i.elements.append(f) for f in F[1:]]; i.frame_final_duration = len(F); r = S.render; r.resolution_x, r.resolution_y, r.fps, S.frame_start, S.frame_end = 1920, 1080, fps, 1, len(F); S.view_settings.view_transform = "Standard"; r.use_sequencer = True; g = r.image_settings
    if hasattr(g, "media_type"): g.media_type = "VIDEO"
    g.file_format = "FFMPEG"; r.ffmpeg.format, r.ffmpeg.codec, r.ffmpeg.constant_rate_factor, r.ffmpeg.gopsize = "MPEG4", "H264", "HIGH", 24; r.filepath = out; bpy.ops.render.render(animation=True)
def main(a):
    if not os.environ.get("CALM_TURN"): return subprocess.run([sys.executable, os.path.join(HERE, "calm.py"), "--max", "900", "--", sys.executable, os.path.abspath(__file__), *a]).returncode
    exe = a[a.index("--blender") + 1] if "--blender" in a else shutil.which("blender") or next(iter(sorted(glob.glob("C:/Program Files/Blender Foundation/*/blender.exe") + glob.glob("/Applications/Blender.app/Contents/MacOS/Blender"), reverse=True)), None) or sys.exit("Blender not found: --blender path"); run = lambda *k: subprocess.run([exe, "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.abspath(__file__), "--", *k], capture_output=True, text=True, encoding="utf8", errors="replace"); t = time.time(); a = [os.path.abspath(x) if i < 3 and not x.startswith("--") else x for i, x in enumerate(a)]
    if a[0] == "--toy": return run(*a).returncode
    if "--draft" in a and a[2:3] != [] and a[2].startswith("--"): a.insert(2, os.path.dirname(a[1]))
    r = run(*a); keep = [l for l in (r.stdout + r.stderr).splitlines() if re.match(r"(NOTE|TOGETHER|PROBLEM|DRAFT|KEPT|FREE|\d+ s\.|Error|Traceback|  File .*rig\.py|\w*Error)", l)]; print("\n".join(keep))
    if "--draft" in a or "--limits" in a: return r.returncode
    f = os.path.join(a[2], "rig/shots/shots.json")
    if not os.path.isfile(f): return r.returncode or 2
    s = json.load(open(a[a.index("--state") + 1], encoding="utf8")) if "--state" in a else {}; rep = json.load(open(os.path.join(a[2], "rig/rig.json"), encoding="utf8")); fast = "--fast" in a or bool(rep.get("stopped")); boards(a[2], s, fast)
    if not fast:
        guide(a[2], s); e = run("--encode", os.path.join(a[2], "rig/film"), os.path.join(a[2], "rig.mp4")); os.path.isfile(os.path.join(a[2], "rig.mp4")) or print("PROBLEM no film:", (e.stdout + e.stderr)[-400:]); shutil.rmtree(os.path.join(a[2], "rig/film"), ignore_errors=True)
    shutil.rmtree(os.path.join(a[2], "rig/shots"), ignore_errors=True); live = sum(bool(j["dofs"]) for j in rep["joints"].values()); print(f"RIG {live} joints that move, {len(rep['joints'])} bones, {rep['triangles']:,} triangles, {len(rep['problems'])} problem(s), {time.time() - t:.0f} s {rep['seconds']}. LOOK AT {os.path.join(a[2], 'rig/poses.png')}" + (f", {os.path.join(a[2], 'rig/revealed.png')} (pink: skin that only shows when it moves, it must be finished)" if rep["revealed"] else "") + ("" if fast else ", 4-rig.png, rig/film.png (12 moments of rig.mp4)")); return 2 if rep["problems"] else 0
def toy(path):
    """A drill of a few plain parts, for the self-test: front +X, its left +Y."""
    import bpy
    from mathutils import Matrix
    bpy.ops.wm.read_factory_settings(use_empty=True); P = {}
    def put(n, c, up=None, size=None, r=None, h=None, axis="X", cuts=0):
        if size: bpy.ops.mesh.primitive_cube_add(size=1, location=c); o = bpy.context.object; o.data.transform(Matrix.Diagonal((*size, 1)))
        else: bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=r, depth=h, location=c); o = bpy.context.object; axis == "X" and o.data.transform(Matrix.Rotation(math.pi / 2, 4, "Y"))
        if cuts: bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.mesh.subdivide(number_cuts=cuts); bpy.ops.object.mode_set(mode="OBJECT")
        o.name = o.data.name = n; P[n] = o
        if up: o.parent = P[up]; o.matrix_parent_inverse = Matrix.Translation(P[up].location).inverted()
    put("Body", (0, 0, 1.2), size=(1, .4, .4)); put("Grip", (-.2, 0, .6), "Body", (.25, .2, .82)); put("Trigger", (0, 0, .85), "Body", (.15, .1, .2)); put("Chuck", (.65, 0, 1.2), "Body", r=.14, h=.3); put("Bit", (1.05, 0, 1.2), "Body", r=.03, h=.52)
    put("Lid", (0, 0, 1.43), "Body", (.8, .36, .06)); put("Knob_L", (.1, -.22, 1.2), "Body", (.08, .05, .08)); put("Knob_R", (.1, .22, 1.2), "Body", (.08, .05, .08)); put("Hose", (-.2, 0, -.28), "Grip", r=.05, h=.96, axis="Z", cuts=3); put("Orb", (.1, 0, 1.7), "Lid", (.1, .1, .1))
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB")
def test():
    """The same drill rigged badly, then well: the first must be refused for the right reasons, the second must pass."""
    import copy, tempfile
    m = {"H_L": np.array([1., 0, 0]), "H_R": np.array([-1., 0, 0])}; assert len(wrong_side({"H_L": {"at": [-1, 0, 0]}, "H_R": {"at": [-1, 0, 0]}}, m, True)) == 1 and not wrong_side({"H_L": {"at": [None, 0, 0]}, "Lid": {"at": [0, 0, 0]}}, m, True)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as d:
        g = os.path.join(d, "toy.glb"); good = {"what": "hand drill", "works": "The motor turns the chuck, the jaws of the chuck hold the bit, all three turn together; the trigger slides into the grip.", "checked": "known: a toy for this test", "front": [1, 0, 0], "swap_sides": True, "on": {"Bit": "Chuck", "Orb": "Lid"},
            "joints": {"Root": {"turn": {"up": [-180, 180]}, "why": "the whole tool"}, "Chuck": {"spin": "auto", "why": "driven by the motor"}, "Trigger": {"slide": {"front": [-.02, 0]}, "why": "pulled by the finger"}, "Lid": {"at": [-.4, 0, 1.4], "turn": {"side": [-80, 0]}, "why": "hinge at the back"}, "Hose": {"chain": 3, "soft": 1, "turn": {"side": [-15, 15]}, "why": "rubber"}},
            "still": {"Body": "held in the hand", "Grip": "moulded with the body", "Bit": "held in the chuck", "Knob_*": "glued", "Orb": "a spark"}, "same_axis": {"Body": "the housing, the motor turns inside it"}, "through": {"Hose>Grip": "it goes up inside", "Trigger>*": "slides in its slot"}, "inside": {"Lid": "a solid block, on purpose"}, "floats": {"Orb": "a spark, it hangs in the air"}, "moves": {"Drill": [{"Chuck": 180, "Trigger": -.02}]}}
        bad = copy.deepcopy(good); [bad.pop(k) for k in ("swap_sides", "inside", "floats")]; bad["on"].pop("Bit"); bad["joints"]["Knob_R"] = {"spin": [1, 0, 0], "at": [.1, .22, 1.23], "why": "a dial with its axle in the wrong place"}; bad["joints"]["Trigger"]["slide"]["front"] = [-.12, 0]; bad["through"].pop("Trigger>*"); bad["joints"]["Lid"]["at"] = [-.4, 0, 1.9]
        for n, c in (("good", good), ("bad", bad)): json.dump(c, open(os.path.join(d, n + ".json"), "w"))
        main(["--toy", g]); got = {}
        for n in ("good", "bad"): main([g, os.path.join(d, n + ".json"), os.path.join(d, n), "--fast"]); got[n] = json.load(open(os.path.join(d, n, "rig/rig.json"), encoding="utf8"))
        assert not got["good"]["problems"] and got["good"]["rest_drift"] < 2e-4 and got["good"]["pose_drift"] < 1e-3, got["good"]["problems"]; t = " | ".join(got["bad"]["problems"]); miss = [w for w in ("SIDES", "SAME AXIS", "WOBBLES", "HITS", "COMES OFF", "FLOATS", "EMPTY") if w not in t]; assert not miss, (miss, got["bad"]["problems"])
    print("rig.py OK")
if __name__ == "__main__":
    try: import bpy; inside = True
    except ImportError: inside = False
    if inside:
        a = sys.argv[sys.argv.index("--") + 1:]
        if a[0] == "--encode": encode(os.path.abspath(a[1]), os.path.abspath(a[2]), int(a[3]) if len(a) > 3 else 20); sys.exit()
        if a[0] == "--toy": toy(a[1]); sys.exit()
        sys.exit(blender(a) or 0)
    sys.exit(main(sys.argv[1:]) if sys.argv[1:] else test())
