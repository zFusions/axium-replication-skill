"""The exploded view: the SAME model as the render, taken apart. Each real piece is photographed alone by scene.py with the camera and the lamps of the picture, light layer and cast shadows off, then pulled away from the others, pose kept: nothing drawn, nothing invented, nothing left out.
No shadow of a neighbour may remain on a piece: it would prove that light was put in the model (kit.py LIGHT, round.py --layer).
1. blender -b --factory-startup --python-exit-code 1 -P scene.py -- model.glb camera.json scene.json render.png pieces=out/pieces groups=state.json
2. python explode.py out/pieces out/2-parts.png [--state state.json]          (round.py does both; the frame, the letters and the title come from present.py)
"groups" in state.json, or a file with the table alone: {"Roof": ["Roof", "Aerial"], "Wheel front right": ["Wheel_FR*"], ...}: name shown to the person, in English, then the objects that leave together (* allowed). The FIRST one stays in place.
"simple" in state.json, ["Seat_*", "Dash"]: a plain base that the picture never showed, left out of the board (references/inside.md).
An object in no group rides with the nearest listed parent, else with the first. Without "groups" each object is a piece: right only when the model was already built in 5 to 22 pieces.
A piece = something the person would move, open, animate or swap: jaw, eyes, arm, wing, door, wheel, sword. Rivets, teeth, trims, claws never leave their carrier.
A glow without parent rides with the piece it touches. One that floats around everything (dust, light on the ground) stays on the whole model only, and is named.
PROOF printed: the pieces put back in place must cover the whole model. Under 99 %: something is missing, do not show it. A piece that comes out plain, black or cut flat was never finished: finish it (references/back.md).
Self-test: python explode.py"""
import sys; sys.dont_write_bytecode = True
import fnmatch, json, os, sys
import numpy as np

def share(names, up, table):
    """Object -> piece. names: all the objects, up: name -> parent or None, table: {label: patterns} or nothing."""
    if not table: return {n: n for n in names}, []
    own, r = {}, {}
    for l, w in table.items():
        for n in names:
            if any(fnmatch.fnmatchcase(n, p) for p in ([w] if isinstance(w, str) else w)): own.setdefault(n, l)
    for n in names:
        q, k = n, 0
        while q and q not in own and k < 60: q, k = up.get(q), k + 1
        r[n] = own.get(q, next(iter(table)))
    return r, [l for l in table if l not in r.values()]

def ties(V, F, who, size):
    """piece -> (the larger piece it touches the most, the point where they touch). V, F: points and faces of each object. The dotted line of the board joins these two ends, one on each piece; drawn towards the old place of the piece it ended in the empty."""
    from mathutils import Vector; from mathutils.bvhtree import BVHTree
    B = {}; big = {}; X = {}; out = {}; r = np.random.default_rng(0)
    for n, p in who.items(): B.setdefault(p, []).append((V[n], np.array([(f[0], f[k], f[k + 1]) for f in F[n] for k in range(1, len(f) - 1)]).reshape(-1, 3)))
    for p, L in B.items():      # points spread by surface: counted by corners, a cut ornament or a cord wins over the body that really holds the piece
        t = np.concatenate([v[f] for v, f in L]); big[p] = float(np.prod(np.ptp(t.reshape(-1, 3), 0) + .01 * size)); a = np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) + 1e-12; k = r.choice(len(t), 600, p=a / a.sum()); u = r.random((600, 2)); u = np.where(u.sum(1, keepdims=True) > 1, 1 - u, u); X[p] = t[k, 0] + u[:, :1] * (t[k, 1] - t[k, 0]) + u[:, 1:] * (t[k, 2] - t[k, 0]); B[p] = [BVHTree.FromPolygons([Vector(x) for x in v], f.tolist()) for v, f in L]
    for p in B:
        best = None
        for q in B:
            if q == p or (big[q], q) < (big[p], p): continue
            d = np.full(600, 1e9); deep = np.zeros(600, bool)
            for t in B[q]:
                for i, x in enumerate(X[p]):
                    h = t.find_nearest(Vector(x))
                    if h[0] is not None: d[i] = min(d[i], h[3]); deep[i] |= (Vector(x) - h[0]).dot(h[1]) < 0 and h[3] < .12 * size
            if d.min() > .02 * size: continue
            skin = d < max(.004 * size, 1.5 * d.min()); s = float((skin | deep).mean())
            if best is None or s > best[0]: Y = X[p][skin]; best = s, q, Y[np.linalg.norm(Y - X[p][skin | deep].mean(0), axis=1).argmin()]
        if best: out[p] = best[1], best[2]
    return out
def pieces(S, model, floor, folder, table=None, setting=(), simple=()):
    """Inside scene.py, once the light and the camera are those of the picture."""
    import bpy; from mathutils import Vector, kdtree
    os.makedirs(folder, exist_ok=True); [os.remove(os.path.join(folder, f)) for f in os.listdir(folder) if f.endswith((".png", ".json"))]; S.view_layers[0].update(); O = [o for o in model if not o.hide_render and not any(fnmatch.fnmatchcase(o.name, q) for q in simple or ())]; W, H = S.render.resolution_x, S.render.resolution_y; V = {}
    for o in O: a = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get("co", a); V[o.name] = (np.c_[a.reshape(-1, 3), np.ones(len(a) // 3)] @ np.array(o.matrix_world).T)[:, :3]
    A = np.concatenate(list(V.values())); size = float(np.linalg.norm(np.ptp(A, 0))); fx = [o.name for o in O if o.name.startswith("Fx") and not o.parent and not any(fnmatch.fnmatchcase(o.name, p) for w in (table or {}).values() for p in w)]; names = [o.name for o in O if o.name not in fx]; who, empty = share(names, {o.name: o.parent.name if o.parent else None for o in O}, table); [print("NO OBJECT for the piece", l) for l in empty]
    P = [(p, n) for n in names for p in V[n][:: max(1, len(V[n]) // 1500)]]; T = kdtree.KDTree(len(P)); [T.insert(Vector(p), i) for i, (p, _) in enumerate(P)]; T.balance(); aura = []
    for n in fx:      # a glow leaves with what it lies on
        q = [T.find(Vector(p)) for p in V[n][:: max(1, len(V[n]) // 300)]]; near = [who[P[i][1]] for _, i, d in q if d < .03 * size]; best = max(set(near), key=near.count) if near else None
        if best and near.count(best) > .4 * len(q): who[n] = best
        else: aura.append(n)
    C = S.camera; dg = bpy.context.evaluated_depsgraph_get(); hid = fx
    def px(X): M = np.array(C.calc_matrix_camera(dg, x=W, y=H) @ C.matrix_world.inverted()); q = np.c_[X, np.ones(len(X))] @ M.T; return np.c_[(q[:, 0] / q[:, 3] + 1) / 2, (1 - q[:, 1] / q[:, 3]) / 2]
    b = px(np.concatenate([V[n] for n in names])); f = max(1, 2 * float(np.abs(b - .5).max()) * 1.04); C.data.sensor_width *= f; C.data.sensor_height *= f; C.data.shift_x /= f; C.data.shift_y /= f; S.view_layers[0].update(); dg = bpy.context.evaluated_depsgraph_get(); b = px(np.concatenate([V[n] for n in names]))      # a subject cut by the edge of the picture is seen whole here
    for n in hid: S.objects[n].hide_viewport = True
    dg.update(); eye = C.matrix_world.translation; seen = {}
    for p in dict.fromkeys(who[n] for n in names):
        X = np.concatenate([V[n] for n in names if who[n] == p]); X = X[:: max(1, len(X) // 250)]; ok = 0
        for x in X: d = Vector(x) - eye; h = S.ray_cast(dg, eye, d.normalized(), distance=d.length * 1.01); ok += not h[0] or h[4] is not None and who.get(h[4].name) == p
        seen[p] = ok / len(X)
    for n in hid: S.objects[n].hide_viewport = False
    old = {o: o.hide_render for o in S.objects}; r = S.render; before = r.resolution_percentage, S.cycles.samples; cam_ = {o: o.visible_camera for o in S.objects}; dof = C.data.dof.use_dof; C.data.dof.use_dof = False; r.film_transparent = True; r.image_settings.color_mode = "RGBA"; r.resolution_percentage = int(np.clip(100 * 1500 / max(np.ptp(b, 0) * [W, H]), 40, 300)); S.cycles.samples = 24; r.use_border = True; lit = {l: l.use_shadow for l in bpy.data.lights}
    for l in lit: l.use_shadow = False      # light, never the model
    for o in [*setting, *([floor] if floor else [])]: o.visible_camera = False
    J = dict(objects=len(O), triangles=sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in O), aura=aura, first=next((p for p in (table or {}) if p in seen), max(seen, key=lambda p: (.25 + seen[p]) * float(np.linalg.norm(np.ptp(np.concatenate([V[n] for n in names if who[n] == p]), 0))))), pieces={})      # the others leave from it: from a small plate at one end, everything went to one side
    def shot(sel, f):
        for o in model: o.hide_render = o.name not in sel
        b = px(np.concatenate([V[n] for n in sel])); r.border_min_x, r.border_max_x = [float(np.clip(v, 0, 1)) for v in (b[:, 0].min() - .01, b[:, 0].max() + .01)]; r.border_min_y, r.border_max_y = [float(np.clip(v, 0, 1)) for v in (.99 - b[:, 1].max(), 1.01 - b[:, 1].min())]; r.filepath = os.path.join(folder, f); bpy.ops.render.render(write_still=True)
    tie = ties(V, {n: [tuple(f.vertices) for f in S.objects[n].data.polygons] for n in names}, {n: who[n] for n in names}, size)
    shot([o.name for o in O], "whole.png")
    for i, p in enumerate(seen): sel = [n for n in who if who[n] == p]; shot(sel, f"{i:02}.png"); J["pieces"][p] = dict(file=f"{i:02}.png", objects=sel, seen=round(seen[p], 2), depth=float(np.mean([(Vector(V[n].mean(0)) - eye).length for n in sel])), **(dict(tie=tie[p][0], tie_at=px(np.array([tie[p][1]]))[0].tolist()) if p in tie else {}))
    json.dump(J, open(os.path.join(folder, "pieces.json"), "w", encoding="utf8"), ensure_ascii=False, indent=1); C.data.sensor_width /= f; C.data.sensor_height /= f; C.data.shift_x *= f; C.data.shift_y *= f; C.data.dof.use_dof = dof; r.film_transparent = False; r.image_settings.color_mode = "RGB"; r.use_border = False; n = len(seen)
    r.resolution_percentage, S.cycles.samples = before      # the maps that follow have the size of the picture
    for l, v in lit.items(): l.use_shadow = v
    for o, h in old.items(): o.hide_render = h; o.visible_camera = cam_[o]
    print("PIECES", n, "" if 5 <= n <= 22 else 'TOO MANY, nobody reads it: write "groups"' if n > 22 else "few: what else would the person move or swap?", "stay on the whole model: " + ", ".join(aura) if aura else "")

def place(M, first, seen, k=1.35, gap=3, tries=14, wide=1., room=.7):
    """M: piece -> mask at its place in the whole, all of the same size. Returns piece -> (dx, dy) in cells: the pose, stretched from the first piece, each one at the nearest free spot. wide: more room on the sides, for a wide board. Several orders are tried, the one that moves the pieces least is kept. Pieces that were mostly hidden come last, so they do not push the figure apart."""
    from scipy.fft import irfft2, next_fast_len, rfft2; from scipy.ndimage import binary_dilation, binary_fill_holes; M = {p: binary_fill_holes(m) for p, m in M.items()}      # nothing lands inside a frame or a ring
    mid = {p: np.array([(v.min() + v.max()) / 2 for v in np.nonzero(m)[::-1]]) for p, m in M.items()}; c = mid[first]; h, w = next(iter(M.values())).shape; pad = int(room * max(h, w)); size = (h + 2 * pad, w + 2 * pad); fs = [next_fast_len(v) for v in size]; far = {p: np.linalg.norm(mid[p] - c) for p in M}; pre = {}; r = np.random.default_rng(0); best = None
    for p in M:
        y, x = np.nonzero(M[p]); y0, x0 = y.min(), x.min(); m = binary_dilation(np.pad(M[p][y0:y.max() + 1, x0:x.max() + 1], gap), iterations=gap); pre[p] = y, x, y0, x0, m.shape, np.conj(rfft2(m.astype("f4"), fs)), np.sqrt(len(y)), ((k - 1) + np.array([wide - 1, 0])) * (mid[p] - c)
    for n in range(tries if len(M) > 2 else 1):
        G = np.zeros(size, "f4"); put, cost, noise = {}, 0., {p: r.uniform(.55, 1.8) if n else 1. for p in M}
        for p in sorted(M, key=lambda p: (p != first, seen.get(p, 1) < .35, far[p] * noise[p])):
            y, x, y0, x0, z, ft, a_, t = pre[p]
            if p == first: d = np.zeros(2, int)
            else:
                free = irfft2(rfft2(G, fs) * ft, fs)[:size[0] - z[0] + 1, :size[1] - z[1] + 1] < .5; j, i = np.nonzero(free)
                if not len(j): return place(M, first, seen, k, gap, tries, wide, room * 1.6)      # several pieces as large as the whole
                dy, dx = j - (y0 - gap + pad), i - (x0 - gap + pad); a = mid[p] + np.c_[dx, dy] - c; q = np.hypot(dx - t[0], dy - t[1]) + .35 * np.maximum(0, far[p] - np.linalg.norm(a, axis=1)); b = q.argmin(); d = np.array([dx[b], dy[b]]); cost += a_ * q[b] * (.4 if seen.get(p, 1) < .35 else 1.)
            put[p] = d; yy, xx = y + d[1] + pad, x + d[0] + pad; ok = (yy >= 0) & (xx >= 0) & (yy < size[0]) & (xx < size[1]); G[yy[ok], xx[ok]] = 1
            if best and cost > best[0]: break
        else: best = (cost, put)
    return best[1]

def sheet(folder, out, s=None):
    """The board 3 of present.py: left the whole model, right the same one taken apart, same size, no shadow. Returns the share of the model that the pieces cover."""
    from PIL import Image, ImageDraw, ImageFilter
    import present as P
    s = s or {}; w_ = P.T; J = json.load(open(os.path.join(folder, "pieces.json"), encoding="utf8")); Q = J["pieces"]; load = lambda f: Image.open(os.path.join(folder, f)).convert("RGBA"); full = load("whole.png"); I = {p: load(q["file"]) for p, q in Q.items()}; W0, H0 = full.size; n = max(1, max(W0, H0) // 260); al = lambda im: np.asarray(im.getchannel("A")); small = lambda a: (lambda b: b.reshape(b.shape[0] // n, n, b.shape[1] // n, n).max((1, 3)) > 40)(np.pad(a, ((0, -a.shape[0] % n), (0, -a.shape[1] % n))))
    A = al(full) > 90; U = np.zeros_like(A)
    for p in I: U |= al(I[p]) > 60
    cover = float((A & U).sum() / max(A.sum(), 1)); box = {p: np.array(I[p].getchannel("A").point(lambda v: 255 * (v > 40)).getbbox()) for p in I}; wb = np.array(full.getchannel("A").point(lambda v: 255 * (v > 40)).getbbox()); ww, hh = wb[2:] - wb[:2]
    pal = P.palette(full); W, m, g, pad, top = 2760, 60, 40, 72, 214; Hp = 1240; best = None; masks = {p: small(al(I[p])) for p in I}
    for wide in (1, 1.5, 2.1, 2.8):      # the spread that fills the board with the largest pieces
        z = place(masks, J["first"], {p: q["seen"] for p, q in Q.items()}, gap=5, tries=5, wide=wide); q = np.array([box[p] + [*z[p] * n] * 2 for p in I]); a, b = q[:, :2].min(0), q[:, 2:].max(0); f = min((W - 2 * m - g - 4 * pad - 180) / (ww + b[0] - a[0]), (Hp - 2 * pad - 60) / max(hh, b[1] - a[1])); r = f * (1 + .10 * min(1.6, (b[0] - a[0]) / (b[1] - a[1])))
        if not best or r > best[0]: best = r, z, a, b, f
    _, put, lo, hi, k = best; lw = max(int(ww * k) + 2 * pad, 560); left = m + lw + g; rw = int(min(W - m - left, (hi[0] - lo[0]) * k + 2 * pad + 380)); W = left + rw + m; H = top + Hp + 118; K = P.backing(W, H, pal); P.header(K, pal, s.get("subject", "3D model"), w_["parts2"].format(n=len(I)), P.facts("", J)); [P.shade(K, x, top, v, Hp) for x, v in ((m, lw), (left, rw))]; [K.paste(P.panel(v, Hp, pal), (x, top)) for x, v in ((m, lw), (left, rw))]
    ox = left + (rw - (hi[0] - lo[0]) * k) / 2; oy = top + 14 + (Hp - (hi[1] - lo[1]) * k) / 2; at = lambda b: np.array([ox + (b[0] - lo[0]) * k, oy + (b[1] - lo[1]) * k]); scaled = lambda im, b: im.crop([int(v) for v in b]).resize([max(1, int(v)) for v in ((b[2] - b[0]) * k, (b[3] - b[1]) * k)], Image.LANCZOS); L = Image.new("RGBA", (W, H), (0, 0, 0, 0)); L.alpha_composite(scaled(full, wb), (int(m + (lw - ww * k) / 2), int(top + 14 + (Hp - hh * k) / 2))); B = {}; d = ImageDraw.Draw(K)
    for p in I:
        b = box[p]; q = at(b[:2] + put[p] * n); B[p] = [*q, *(q + (b[2:] - b[:2]) * k)]; c_ = np.array(Q[p].get("tie_at", (0, 0))) * full.size; h0, h1 = [at(c_ + put[v] * n) for v in (p, Q[p].get("tie", p))]; D = np.linalg.norm(h1 - h0)      # from where it touched to where it touched
        for t in np.arange(0, D, 18): d.line([*(h0 + (h1 - h0) * t / D), *(h0 + (h1 - h0) * min(t + 9, D) / D)], fill=pal["accent"], width=3)
        L.alpha_composite(scaled(I[p], b), (int(q[0]), int(q[1])))
    K.alpha_composite(L); a = L.getchannel("A"); d = ImageDraw.Draw(K); F = P.font(23, True); area = lambda p: (B[p][2] - B[p][0]) * (B[p][3] - B[p][1]); used = np.ones((H, W), bool); used[top + 50:top + Hp - 10, left + 10:left + rw - 10] = False
    from scipy.ndimage import distance_transform_edt as edt, minimum_filter as low, uniform_filter as mean
    e = 4; cells = lambda v: v[:H // e * e, :W // e * e].reshape(H // e, e, W // e, e).max((1, 3)); own = {}
    for p in I: v = Image.new("L", (W, H)); v.paste(scaled(I[p], box[p]).getchannel("A"), (int(B[p][0]), int(B[p][1]))); own[p] = cells(np.asarray(v) > 60)
    far = {p: edt(~own[p]) * e for p in own}; full_ = sum(v.astype(int) for v in own.values()); used = cells(used).astype("f4"); Y, X_ = np.mgrid[:H // e, :W // e]
    N = []
    for p in sorted(B, key=area):      # the small ones choose first. A name touches its own piece and is nearer to it than to any other
        tx = p.replace("_", " "); l, t, r, b = d.textbbox((0, 0), tx, font=F); w, h = r - l + 26, 42; z = (int(h) // e + 2, int(w) // e + 2); f = lambda v: mean(v.astype("f4"), z, mode="constant", cval=1.); near = low(far[p], z); other = low(np.minimum.reduce([far[q] for q in far if q != p] or [far[p] + 1e4]), z); bump = f(full_ > 0); mine = f(own[p])
        x0, y0, x1, y1 = B[p]; c = near / 9 + 300 * bump + 60 * (bump > 3e-4) + 14 * (other <= near) + 600 * f(used) + np.hypot((X_ * e - (x0 + x1) / 2) / 60, (Y * e - (y0 + y1) / 2) / 90)
        if area(p) > .035 * W * H: c = np.where((mine > .985) & (f(full_ > 1) < .01), 600 * f(used) + np.hypot(X_ * e - (x0 + x1) / 2, Y * e - (y0 + y1) / 2) / 90, c)      # a big piece carries its name
        cy, cx = np.unravel_index(c.argmin(), c.shape); used[max(cy - z[0] // 2, 0):cy + z[0] // 2 + 1, max(cx - z[1] // 2, 0):cx + z[1] // 2 + 1] = 1; i, j = cx * e - w / 2, cy * e - h / 2
        if near[cy, cx] > 10:
            q = np.argwhere(own[p]) * e; a = q[np.argmin(np.hypot(q[:, 1] - cx * e, q[:, 0] - cy * e))][::-1]; d.line([cx * e, cy * e, *a], fill=pal["ink"], width=3); d.ellipse([*(a - 5), *(a + 5)], fill=pal["ink"])
        N.append((i, j, w, h, tx))
    for i, j, w, h, tx in N: d.rectangle([i, j, i + w, j + h], fill=pal["ink"]); d.rectangle([i, j, i + 4, j + h], fill=pal["accent"]); d.text((i + 15, j + h / 2 + 1), tx, font=F, fill=pal["text"], anchor="lm")      # after every line, so that none crosses a name
    for x, v, t, c in ((m, lw, "whole", "other"), (left, rw, "parts", "ours")): P.frame(K, x, top, v, Hp, pal, c, False); P.tab(K, x - 3, top, w_[t], "", pal, c)
    P.footer(K, pal, "", False, m)
    K.convert("RGB").save(out)
    print("EXPLODED", out, len(B), "pieces,", J["objects"], "objects,", J["triangles"], "triangles, PROOF: the pieces cover", f"{100 * cover:.1f} % of the model", "" if cover > .99 else "SOMETHING IS MISSING, do not show it"); return cover

def test():
    who, no = share(["Body", "Roof", "Aerial", "Bolt", "Wheel_L", "Rim"], {"Aerial": "Roof", "Roof": "Body", "Bolt": "Body", "Rim": "Wheel_L", "Wheel_L": "Body"}, {"Car": ["Body"], "Top": ["Roof"], "Wheel": ["Wheel_*"], "Ghost": ["Nope"]}); assert who == dict(Body="Car", Roof="Top", Aerial="Top", Bolt="Car", Wheel_L="Wheel", Rim="Wheel") and no == ["Ghost"], (who, no)
    M = {p: np.zeros((120, 120), bool) for p in ("body", "head", "arm", "cape")}; M["body"][40:80, 45:75] = M["head"][25:42, 52:68] = M["arm"][42:75, 72:84] = M["cape"][38:95, 40:80] = True; put = place(M, "body", dict(cape=.2)); G = {p: {(y + d[1], x + d[0]) for y, x in zip(*np.nonzero(M[p]))} for p, d in put.items()}; assert not put["body"].any() and put["head"][1] < 0 < put["arm"][0] and all(a >= b or not G[a] & G[b] for a in G for b in G), put
    try: import mathutils
    except ImportError: mathutils = None
    if mathutils: c = lambda x, y, z, s: np.array([[x + s * a, y + s * b, z + s * d] for a in (0, 1) for b in (0, 1) for d in (0, 1)], float); f = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]; t = ties(dict(box=c(0, 0, 0, 4), lid=c(0, 0, 4, 3), pin=c(1, 1, 7, .5)), dict(box=f, lid=f, pin=f), dict(box="box", lid="lid", pin="pin"), 8.); assert t["lid"][0] == "box" and t["pin"][0] == "lid" and "box" not in t and abs(t["pin"][1][2] - 7) < .01, t
    import tempfile; from PIL import Image
    with tempfile.TemporaryDirectory() as t:
        def im(f, *b):
            I = np.zeros((600, 800, 4), np.uint8)
            for x0, y0, x1, y1, c in b: I[y0:y1, x0:x1] = (*c, 255)
            Image.fromarray(I).save(os.path.join(t, f))
        R, B = (200, 40, 40), (40, 40, 200); im("whole.png", (300, 200, 500, 400, R), (450, 250, 560, 350, B)); im("0.png", (300, 200, 500, 400, R)); im("1.png", (450, 250, 560, 350, B)); J = dict(objects=2, triangles=24, first="a", pieces=dict(a=dict(file="0.png", seen=1), b=dict(file="1.png", seen=1))); w = lambda: json.dump(J, open(os.path.join(t, "pieces.json"), "w")); w(); o = os.path.join(t, "o.png"); assert sheet(t, o) == 1; k = np.asarray(Image.open(o)).astype(int); near = lambda c: (np.abs(k - c).max(-1) < 12).sum(); assert abs(near(B) / near(R) - (110 * 100 * 2) / (200 * 200 * 2 - 50 * 100)) < .15, (near(B), near(R)); J["pieces"].pop("b"); w(); assert sheet(t, o) < .9
    print("explode.py OK")

if __name__ == "__main__":
    if len(sys.argv) < 3: test()
    else: sys.exit(0 if sheet(sys.argv[1], sys.argv[2], json.load(open(sys.argv[sys.argv.index("--state") + 1], encoding="utf8")) if "--state" in sys.argv else None) > .99 else 2)
