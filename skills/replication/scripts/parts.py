"""Can the model be taken apart? Every part must be its own closed object, named, hung on its parent, turning around its joint.
blender -b --factory-startup --python-exit-code 1 -P parts.py -- model.glb parts.json [state=state.json] [skip=Fx_] [turn=20]
Checks each object: open edges (a hole shows once the neighbour is taken away), a name a person understands, a parent (one root only), the pivot near the contact with the parent (small fixed pieces, under 12 % of the model, are not judged), ROOT: the part goes INTO what carries it, it does not only touch it, contact kept when the part turns by "turn" degrees around its pivot.
A part that never turns by itself (roof, floor, grille, window): "fixed":"why" in its inventory line, then only its contact is checked. A door or a hood is not fixed: add(..., joint=point of its hinge).
state: each inventory line must have its object, "object":"Wing_L" in the line or the same name as the part. Two lines on one object: WELDED, unless the line says "one_piece":"why" (painted mark, decoration that never moves alone).
A piece cut flat or hollow where it was hidden is a fault. The exploded view is explode.py. Exit 2 with problems. gate.py reads parts.json.
Hierarchy without bones: object.parent plus the origin of each object at its joint. Bones named like the objects are read too. Self-test: blender -b --factory-startup --python-exit-code 1 -P parts.py"""
import sys; sys.dont_write_bytecode = True
import bpy, hashlib, json, math, os, re, sys
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
key = lambda s: re.sub(r"[^a-z0-9]", "", s.lower())

def cloud(p, n, r):
    """Points all over the skin of a part."""
    t = p["V"][np.array(p["T"])]; a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1); i = r.choice(len(t), n, p=a / a.sum()); u = r.random((n, 2)); u[u.sum(1) > 1] = 1 - u[u.sum(1) > 1]; return t[i, 0] + (t[i, 1] - t[i, 0]) * u[:, :1] + (t[i, 2] - t[i, 0]) * u[:, 1:]
def root(p, q, size):
    """How wide the contact of p with q is (buried, or laid against), over the width of the thinner of the two; and its length over the length of p. 0: they only touch by a point. An arm once touched the side of a coat by one point: perfect from the front, floating from behind, and every distance said 0."""
    r = np.random.default_rng(0); D = [Vector(v).normalized() for v in ((.31, .52, .79), (-.7, .1, -.7), (.2, -.95, .24))]
    def within(C, t):
        def odd(v, d):
            n = 0
            for _ in range(60):
                h = t.ray_cast(v, d)
                if h[0] is None: break
                n += 1; v = h[0] + d * 1e-5 * size
            return n % 2
        return np.array([t.find_nearest(Vector(v))[3] < .003 * size or sum(odd(Vector(v), d) for d in D) > 1 for v in C], bool)      # laid flat against it is held too
    ext = lambda C: np.sort(np.ptp((C - C.mean(0)) @ np.linalg.svd(C - C.mean(0), full_matrices=False)[2].T, 0))[::-1]; A = cloud(p, 900, r); B = cloud(q, 2400, r); B = B[((B > p["lo"]) & (B < p["hi"])).all(1)]; Z = np.concatenate([A[within(A, q["tree"])], B[within(B, p["tree"])] if len(B) else B]); a, b = ext(A), ext(cloud(q, 900, r))
    if len(Z) < 4: return 0., 0.
    e = ext(Z); near = A[np.linalg.norm(A - Z.mean(0), axis=1) < .08 * size + e[0] / 2]; w = ext(near)[1] if len(near) > 8 else a[1]      # a big head on a thin neck: the neck is what goes in
    return float(e[1] / max(min(a[1], b[1], w), 1e-9)), float(e[0] / max(a[0], 1e-9))
def study(objects, lines=(), turn=20):
    bpy.context.view_layer.update(); P, bad = {}, []
    for o in objects:
        me = o.data; V = np.array([o.matrix_world @ v.co for v in me.vertices]); me.calc_loop_triangles(); T = [tuple(t.vertices) for t in me.loop_triangles]
        if not T: bad.append(f"{o.name}: empty"); continue
        _, u = np.unique(np.round(V, 5), axis=0, return_inverse=True); u = u.ravel(); e = {}
        for t in T:
            for i in range(3): k = tuple(sorted((int(u[t[i]]), int(u[t[(i + 1) % 3]])))); e[k] = e.get(k, 0) + 1
        rig = next((m.object for m in o.modifiers if m.type == "ARMATURE" and m.object), None); own = rig and rig.data.bones.get(o.name); w = {}
        if rig and not own:
            for v in me.vertices[:200]:
                for g in v.groups: w[g.group] = w.get(g.group, 0) + g.weight
        b = own or (w and rig.data.bones.get(o.vertex_groups[max(w, key=w.get)].name)); up = b.name if b and not own else b.parent and b.parent.name if b else o.parent and o.parent.type == "MESH" and o.parent.name or None
        P[o.name] = dict(V=V, T=T, tri=len(T), open=sum(n % 2 for n in e.values()), lo=V.min(0), hi=V.max(0), pivot=np.array(rig.matrix_world @ b.head_local if b else o.matrix_world.translation), rides=bool(b and not own), up=up, tree=BVHTree.FromPolygons(V.tolist(), T))
    if not P: return P, ["no mesh"]
    size = float(np.max([p["hi"] for p in P.values()], 0).max() - np.min([p["lo"] for p in P.values()], 0).min()); tol = size * .004; mesh_up = lambda n: P[n]["up"] if P[n]["up"] in P else None
    def touch(V, q):
        """Points of V on or inside the shell q."""
        r = []
        for v in V:
            c, n, _, d = q["tree"].find_nearest(Vector(v))
            if d is not None and (d < tol or (Vector(v) - c).dot(n) < 0 and d < size * .1): r.append(v)
        return np.array(r)
    fixed = {key(str(l.get("object") or l["part"])) for l in lines if str(l.get("fixed") or "").strip()}
    for n, p in P.items():
        W = p["V"][:: max(1, len(p["V"]) // 1500)]; p["near"] = []; zone = None
        for m, q in P.items():
            if m == n or (p["lo"] > q["hi"] + tol).any() or (p["hi"] < q["lo"] - tol).any(): continue
            c = touch(W, q)
            if len(c) or p["tree"].overlap(q["tree"]): p["near"].append(m)
            if m == mesh_up(n): zone = c if len(c) else touch(q["V"][:: max(1, len(q["V"]) // 1500)], p)
        own = float((p["hi"] - p["lo"]).max())
        if p["open"]: bad.append(f"{n}: {p['open']} open edges, hollow once taken apart")
        if re.match(r"(cube|cylinder|sphere|plane|mesh|object|circle|cone|torus|icosphere|grid|geometry|node)[._ ]?\d*$", n, re.I): bad.append(f"{n}: a name nobody understands")
        if not p["near"] and len(P) > 1: bad.append(f"{n}: touches nothing, floating (say why if the reference shows it)")
        if mesh_up(n):
            if zone is None or not len(zone): bad.append(f"{n}: does not touch its parent {p['up']}"); continue
            wide, long_ = root(p, P[p["up"]], size); p["root"] = round(wide, 2)
            if wide < .25 and long_ < .5: bad.append(f"{n}: only touches {p['up']}, its root is {wide:.0%} of its width: FLOATS from behind. Build what the picture hides (shoulder, hip, neck, strap), INTO the body")
            if key(n) in fixed: continue      # touches, never turns
            if p["rides"]: continue      # moves with the bone of its parent, no joint of its own
            far = float(np.min(np.linalg.norm(zone - p["pivot"], axis=1))); p["pivot_off"] = round(far / own, 2)
            ring = ((p["pivot"] > zone.min(0) - .05 * own) & (p["pivot"] < zone.max(0) + .05 * own)).all()      # held all around, like a wheel or a window: its middle is right
            if far > .25 * own + tol and own > .12 * size and not ring: bad.append(f"{n}: pivot {far / own:.0%} of its size away from the joint with {p['up']}")
            for ax in range(3):
                M = Matrix.Rotation(math.radians(turn), 3, "XYZ"[ax]); X = (W - p["pivot"]) @ np.array(M).T + p["pivot"]
                if len(touch(X, P[p["up"]])) == 0 and not BVHTree.FromPolygons(((p["V"] - p["pivot"]) @ np.array(M).T + p["pivot"]).tolist(), p["T"]).overlap(P[p["up"]]["tree"]): bad.append(f"{n}: comes off {p['up']} when turned {turn} degrees around {'XYZ'[ax]}: push its hidden end deeper"); break
    roots = [n for n in P if not mesh_up(n)]
    if len(P) > 1 and len(roots) > max(1, len(P) * .2): bad.append(f"{len(roots)} parts have no parent: {roots[:12]}")
    if lines:
        used, names = {}, {key(n): n for n in P}
        for i in lines:
            if i.get("one_piece"): continue
            n = names.get(key(str(i.get("object") or i.get("part"))))
            if n: used.setdefault(n, []).append(i["part"])
            else: bad.append(f'no object for "{i.get("part")}": build it apart, or write its "object", or "one_piece" with the reason')
        bad += [f"WELDED in {n}: {v}" for n, v in used.items() if len(v) > 1]
    return P, bad

def mesh_up_of(P, n): u = P[n]["up"]; return u if u in P else None
def test():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    def box(n, at, s, up=None, pivot=None, hole=False):
        p = Vector(pivot or at); V = [Vector((at[0] + s[0] * x, at[1] + s[1] * y, at[2] + s[2] * z)) - p for x in (-.5, .5) for y in (-.5, .5) for z in (-.5, .5)]; F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]; me = bpy.data.meshes.new(n); me.from_pydata(V, [], F[hole:]); o = bpy.data.objects.new(n, me); bpy.context.collection.objects.link(o); o.location = p
        if up: bpy.context.view_layer.update(); o.parent = up; o.matrix_parent_inverse = up.matrix_world.inverted()
        return o
    b = box("Body", (0, 0, 1), (1, 1, 2)); good = box("Arm", (.9, 0, 1.5), (1, .3, .3), b, (.45, 0, 1.5)); lines = [dict(part="body"), dict(part="arm"), dict(part="logo", one_piece="painted")]; _, bad = study([b, good], lines); assert not bad, bad
    a = box("Wing", (-.9, 0, 1.5), (.9, .3, .3), b, (-1.3, 0, 1.5), True); c = box("Cube.001", (0, 0, 4), (.2, .2, .2)); _, bad = study([b, good, a, c], lines + [dict(part="hand", object="Arm"), dict(part="tail")]); t = " | ".join(bad)
    for w in ("Wing: 4 open", "Wing: pivot", "Cube.001: a name", "Cube.001: touches nothing", "WELDED in Arm", 'no object for "tail"'): assert w in t, (w, bad)
    q = box("Limb", (.98, .62, 1.5), (1, .3, .3), b, (.5, .5, 1.5)); t = " | ".join(study([b, q], [dict(part="body"), dict(part="limb")])[1]); assert "Limb: only touches Body" in t, t; q = box("Badge", (0, -.52, 1.5), (.4, .08, .4), b, (0, -.5, 1.5)); t = " | ".join(study([b, q], [dict(part="body"), dict(part="badge")])[1]); assert "only touches" not in t, t
    q = box("Cap", (0, 0, 2.4), (.5, .5, 1), b, (0, 0, 2.85)); t = " | ".join(study([b, q], [dict(part="body"), dict(part="cap")])[1]); assert "Cap: pivot" in t, t; t = " | ".join(study([b, q], [dict(part="body"), dict(part="cap", fixed="screwed")])[1]); assert "Cap: pivot" not in t and "Cap" not in t, t
    print("parts.py OK")

if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not a: test(); sys.exit()
    glb, out = map(os.path.abspath, a[:2]); k = dict(x.split("=", 1) for x in a[2:] if "=" in x); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb); shapes = {b.custom_shape for o in bpy.data.objects if o.type == "ARMATURE" for b in o.pose.bones if b.custom_shape}; O = [o for o in bpy.data.objects if o.type == "MESH" and o not in shapes and not ("skip" in k and o.name.startswith(k["skip"]))]
    P, bad = study(O, json.load(open(k["state"], encoding="utf8")).get("inventory", []) if "state" in k else (), float(k.get("turn", 20))); bad = [f"{n}: {p['tri']} triangles, RULE ONE: Roblox refuses a mesh of 20,000" for n, p in P.items() if p["tri"] >= 20000] + bad; [print("HEAVY", n, p["tri"], "aim for 17,000 or less") for n, p in P.items() if 17000 < p["tri"] < 20000]; r = dict(file_sha=hashlib.sha256(open(glb, "rb").read()).hexdigest(), parts={n: dict(triangles=p["tri"], parent=p["up"], pivot=p["pivot"].round(4).tolist(), root=p.get("root"), touches=p["near"]) for n, p in P.items()}, problems=bad); json.dump(r, open(out, "w"), indent=1)
    print("PARTS", len(P), "problems", len(bad), "triangles", sum(p["tri"] for p in P.values())); [print(" -", b) for b in bad[:25]]; sys.stdout.flush(); os._exit(2 if bad else 0)
