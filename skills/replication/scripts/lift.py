"""Take the texture from the picture itself, without its light, and put it on the model. For wood, iron, stone, cloth, skin: any surface the eye compares up close.
A pixel = colour of the matter x light. The model rendered in PLAIN colours under the solved lamps gives the light; the picture divided by it gives the matter.
Before: shapes at 1 px, lamps solved (lamp.py, light.py), every material with its tile (a missing sheet is drawn by itself, plain: texture.py auto; never trace cracks by hand). One wrong shape smears its texture on the neighbour.
ALL AT ONCE, about 3 minutes, run it in the background: python lift.py all state.json      then look at lift/matter.png and lift/done.png enlarged, and round.py state.json --build --final
   python lift.py all state.json take lift again lift again slim lift grain rest      only these steps, after a change of texture; from `plain` after a change of lamp; all of them after a change of shape
The steps, one by one:
1. blender -b out/plain.blend -P lift.py -- unwrap lift            one clean unfolding per object (one MeshPart takes ONE set of pictures), lift/base.glb, lift/mesh.npz
2. scene.py lift/base.glb camera.json scene.json lift/plain.png save=lift/lit.blend
3. blender -b lift/lit.blend -P lift.py -- shoot lift/plain.npy flat      the light alone, in linear values
   shoot lift/sheen sheens, then python lift.py match lift camera.json reference.png      roughness of each material, measured on the highlights; then 3 again
4. python lift.py take lift camera.json reference.png [again]      lift/tex/<object>_col, _orm, _nor .png; look at lift/matter.png: no shadow, no highlight may be left in it
5. blender -b lift/lit.blend -P lift.py -- shoot lift/done.npy lift       the model with its new pictures; lift/done.png to compare up close
   python lift.py grain lift camera.json reference.png [render.png]      how much of the fine detail is left, material by material: gate P18
6. python lift.py rest lift camera.json reference.png              what the lamps still miss goes to lift/light.npz: read by scene.py, never put in the model
kit.py build puts the pictures on by itself when lift/ stands next to model.py. A part made longer or moved keeps its picture; one rebuilt with other points gets its plain sheet until lift.py runs again. Another colour: RECOLOUR in model.py, never lift.py.
Seen texels: the picture. Hidden ones: pieces of what was seen, sewn along the grain (never invented). Finer than the picture: the grain of texture.py, only above its resolution.
Glossy paint that comes out hammered, GRAIN strength far over 1: "finish": {"paint": {"fine": 10, "relief": 0.03}} in state.json. fine: only what is finer than that many pixels of the picture is matter, the slow part is light. relief: 0.5 for wood, 0.14 for metal, less by itself when it shines.
A shadow still printed on a board (handle, chain, strap), seen in lift/matter.png or on 3-sides.png: "printed": {"Box": [[x0,y0,x1,y1]]} in state.json, pixels of the picture. Nothing is read there on that part, the board is sewn, the shadow goes to the light.
Self-test: python lift.py"""
import sys; sys.dont_write_bytecode = True
import io, json, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
lin = lambda v: np.where(v <= .04045, v / 12.92, ((np.maximum(v, 0) + .055) / 1.055) ** 2.4)
srgb = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.clip(v, 1e-9, None) ** (1 / 2.4) - .055)
lum = lambda a: a @ np.array([.2126, .7152, .0722], a.dtype)
short = lambda n: n.split(".")[0]

# ---------------------------------------------------------------- in Blender
def objects(S): return sorted([o for o in S.objects if o.type == "MESH" and not o.name.startswith(("Studio_", "Card_", "Fx_"))], key=lambda o: o.name)

def larger(o, eye, seen=1.6):
    """In edit mode: the islands that the camera sees get more room in the picture than the hidden ones."""
    import bpy, bmesh
    from bpy_extras.bmesh_utils import bmesh_linked_uv_islands
    from mathutils import Vector
    dg = bpy.context.evaluated_depsgraph_get(); B = bmesh.from_edit_mesh(o.data); l = B.loops.layers.uv.active; M = o.matrix_world; R = M.to_3x3().inverted().transposed(); e = Vector(eye); n = 0
    for I in bmesh_linked_uv_islands(B, l):
        a = b = 0
        for f in I:
            p = M @ f.calc_center_median(); d = e - p; s = f.calc_area(); a += s
            if (R @ f.normal).dot(d) > 0 and not bpy.context.scene.ray_cast(dg, p + d.normalized() * .01, d.normalized(), distance=d.length)[0]: b += s
        if b > .12 * a:
            n += 1; c = sum((q[l].uv for f in I for q in f.loops), Vector((0, 0))) / sum(len(f.loops) for f in I)
            for f in I:
                for q in f.loops: q[l].uv = c + (q[l].uv - c) * seen
    bmesh.update_edit_mesh(o.data); return n

def unwrap(out, cam=None):
    import bpy
    S = bpy.context.scene; os.makedirs(out, exist_ok=True); D, M = {}, {}
    for o in objects(S):
        t0 = time.time(); me = o.data; [x.select_set(False) for x in S.objects]; o.select_set(True); bpy.context.view_layer.objects.active = o; k = short(o.name)
        while len(me.uv_layers) > 1: me.uv_layers.remove(me.uv_layers[-1])
        me.uv_layers.new(name="Lift"); me.uv_layers.active_index = 1; bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(58), island_margin=0, area_weight=.3, correct_aspect=False); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); cam and larger(o, json.load(open(cam))["eye"]); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.pack_islands(rotate=True, rotate_method="CARDINAL", shape_method="AABB", margin_method="FRACTION", margin=.003); bpy.ops.object.mode_set(mode="OBJECT"); a = np.empty(len(me.loops) * 2, "f"); l = me.uv_layers[1].data; l.foreach_get("uv", a); a = a.reshape(-1, 2)
        if a.min() < 0 or a.max() > 1: a = (a - a.min(0)) / (a.max(0) - a.min(0)).max() * .994 + .003; l.foreach_set("uv", a.ravel())      # the packing of Blender may leave the square by 5 %: Roblox shows it wrong
        me.calc_loop_triangles(); n = len(me.loop_triangles); L = np.empty(n * 3, "i"); me.loop_triangles.foreach_get("loops", L); V = np.empty(n * 3, "i"); me.loop_triangles.foreach_get("vertices", V); Q = np.empty(n, "i"); me.loop_triangles.foreach_get("material_index", Q); co = np.empty(len(me.vertices) * 3, "f"); me.vertices.foreach_get("co", co); W = np.array(o.matrix_world, "f"); co = co.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]; no = np.empty(len(me.loops) * 3, "f"); me.corner_normals.foreach_get("vector", no); no = no.reshape(-1, 3) @ np.linalg.inv(W[:3, :3])
        uv = []
        for l in me.uv_layers[:2]: a = np.empty(len(me.loops) * 2, "f"); l.data.foreach_get("uv", a); uv.append(a.reshape(-1, 2))
        root = np.arange(len(me.vertices)); E = np.array([e.vertices[:] for e in me.edges])      # loose pieces inside one object
        for _ in range(200):
            m = np.minimum(root[E[:, 0]], root[E[:, 1]]); old = root.copy(); np.minimum.at(root, E[:, 0], m); np.minimum.at(root, E[:, 1], m); root = root[root]
            if (old == root).all(): break
        print(f"{k:10s} {n} triangles, {time.time() - t0:.1f} s", flush=True); D.update({k + "|p": co[V].reshape(-1, 3, 3), k + "|n": no[L].reshape(-1, 3, 3), k + "|old": uv[0][L].reshape(-1, 3, 2), k + "|uv": uv[1][L].reshape(-1, 3, 2), k + "|loops": uv[1], k + "|co": np.array([v.co[:] for v in me.vertices], "f"), k + "|m": Q, k + "|c": root[V[::3]], k + "|mats": np.array([m.name for m in me.materials])})
        for m in me.materials: M[m.name] = m
    for n, m in M.items():
        b = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"); v = [*b.inputs["Base Color"].default_value[:3], b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value]
        T = [x.image for x in m.node_tree.nodes if x.type == "TEX_IMAGE"]
        for i in T:
            a = np.empty(i.size[0] * i.size[1] * 4, "f"); i.pixels.foreach_get(a); a = a.reshape(i.size[1], i.size[0], 4)[..., :3]
            if "_col" in i.name: v[:3] = np.exp(np.log(np.maximum(lin(a) if i.colorspace_settings.name == "sRGB" and a.max() <= 1 else a, 1e-4)).mean((0, 1))); D["sheet|" + n] = (np.clip(a, 0, 1) * 255 + .5).astype("u1")
            if "_orm" in i.name: v[3], v[4] = a[..., 1].mean(), a[..., 2].mean()
        D["mat|" + n] = np.array(v, "f")
    np.savez_compressed(os.path.join(out, "mesh.npz"), **D); bpy.ops.export_scene.gltf(filepath=os.path.join(out, "base.glb"), export_format="GLB", export_animations=False); print("UNWRAPPED", len(objects(S)), "objects"); "Atlas" in M and print("ATLAS: parts painted with COLORS among real materials. Their hidden sides will mix the colours: give each its own line in MATERIALS")

SHEENS = (.25, .35, .47, .62, .8)
def values(folder, Z):
    """Colour, roughness and metal of each material; lift/sheen.json, written by `match`, has the last word on roughness."""
    f = os.path.join(folder, "sheen.json"); S = json.load(open(f)) if os.path.exists(f) else {}; return {k[4:]: np.r_[Z[k][:3], S.get(k[4:], Z[k][3]), Z[k][4]].astype("f") for k in Z if k.startswith("mat|")}

def surface(name, folder, mean=None, layer=None):
    """One material: the three pictures of an object, or its plain mean."""
    import bpy
    m = bpy.data.materials.new(name); m.use_nodes = True; N, K = m.node_tree.nodes, m.node_tree.links; b = N["Principled BSDF"]
    if mean is not None: b.inputs["Base Color"].default_value = (*[float(v) for v in mean[:3]], 1); b.inputs["Roughness"].default_value = float(mean[3]); b.inputs["Metallic"].default_value = float(mean[4]); return m
    I = []
    for e in ("col", "orm", "nor"):
        t = N.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.abspath(os.path.join(folder, "tex", f"{name}_{e}.png")), check_existing=False); t.image.pack(); I.append(t)
        if e != "col": t.image.colorspace_settings.name = "Non-Color"
    z, w = N.new("ShaderNodeSeparateColor"), N.new("ShaderNodeNormalMap"); K.new(I[0].outputs[0], b.inputs["Base Color"]); K.new(I[1].outputs[0], z.inputs[0]); K.new(z.outputs[1], b.inputs["Roughness"]); K.new(z.outputs[2], b.inputs["Metallic"]); K.new(I[2].outputs[0], w.inputs["Color"]); K.new(w.outputs[0], b.inputs["Normal"]); return m

def dyed(c, new, mean):
    """Another colour under the same grain. c: linear colours (n, 3). What has another tint than the matter itself (rust, chips, dirt) stays."""
    s = lum(c)[:, None] / max(lum(np.asarray(mean, c.dtype)), 1e-4); far = np.abs(srgb(np.clip(c, 0, 1)) - srgb(np.clip(np.asarray(mean) * s, 0, 1))).max(1); k = np.clip((.20 - far) / .10, 0, 1)[:, None]; out = np.asarray(new, c.dtype) * s; return c * (1 - k) + out / np.maximum(out.max(1, keepdims=True), 1) * k

def dye(im, wanted, means=None):
    """In Blender: colours an image again. wanted: [(mask or None, new linear colour)]."""
    a = np.empty(im.size[0] * im.size[1] * 4, "f"); im.pixels.foreach_get(a); a = a.reshape(-1, 4); c = lin(a[:, :3])
    for i, (m, new) in enumerate(wanted): k = slice(None) if m is None else m.ravel(); q = c[k]; c[k] = dyed(q, new, means[i] if means else np.exp(np.median(np.log(q + 1e-4), 0)))
    a[:, :3] = srgb(c); im.pixels.foreach_set(a.ravel()); im.update(); im.pack()

def dress(O, folder, new={}):
    """Called by kit.py: O = {name: object}. False when the shapes are no longer those of the lift. new: {matter: linear colour}, see RECOLOUR in kit.py."""
    Z = np.load(os.path.join(folder, "mesh.npz"), allow_pickle=False); every, moved = O, []; O = {}
    for n, o in every.items():      # same mesh, longer or elsewhere: it keeps its picture, which stretches with it. Another number of points: its plain sheet
        k = short(n) + "|co"; co = np.array([v.co[:] for v in o.data.vertices], "f")
        if k in Z and Z[k].shape == co.shape and len(Z[short(n) + "|loops"]) == len(o.data.loops) and os.path.exists(os.path.join(folder, "tex", short(n) + "_col.png")): O[n] = o; np.abs(Z[k] - co).max() > 1e-4 and moved.append(n)
    if moved: print("LIFT", ", ".join(moved), "changed shape since the texture was taken: it follows. Correcting the 1:1? Run lift.py all again. A change that was asked? Nothing to do")
    if len(O) < len(every): print("LIFT left out:", ", ".join(n for n in every if n not in O), "built another way since the texture was taken, plain sheet for now. Correcting the 1:1? lift.py all")
    for n, o in O.items():
        me = o.data
        while len(me.uv_layers) > 1: me.uv_layers.remove(me.uv_layers[-1])
        me.uv_layers[0].data.foreach_set("uv", Z[short(n) + "|loops"].ravel()); me.materials.clear(); me.materials.append(surface(short(n), folder)); me.polygons.foreach_set("material_index", [0] * len(me.polygons))
    todo = {}; pool = {m: [] for m in new}
    for n, o in O.items():
        k = short(n); mats = [str(q) for q in Z[k + "|mats"]]; I = [i for i, m in enumerate(mats) if m in new]; im = next(x.image for x in o.data.materials[0].node_tree.nodes if x.type == "TEX_IMAGE" and "_col" in x.image.name)
        if not I: continue
        S = im.size[0]; t = raster(Z[k + "|uv"] * S, S, S)[0]; at = np.where(t >= 0, Z[k + "|m"][t], -1)
        for _ in range(8):      # the margin round each island takes the matter beside it
            for ax, d in ((0, 1), (0, -1), (1, 1), (1, -1)): r = np.roll(at, d, ax); at = np.where(at < 0, r, at)
        a = np.empty(S * S * 4, "f"); im.pixels.foreach_get(a); c = np.log(lin(a.reshape(-1, 4)[:, :3]) + 1e-4); todo[n] = im, at, [(i, mats[i]) for i in I]; [pool[mats[i]].append(c[at.ravel() == i][::7]) for i in I]
    lost = [m for m in new if not pool[m]] if len(O) == len(every) else []
    if lost: sys.exit(f"RECOLOUR {lost}: not a matter of its own in the lifted pictures. Give it its line in MATERIALS, take RECOLOUR away, run lift.py all, then ask for the colour again")
    mean = {m: np.exp(np.median(np.concatenate(v), 0)) for m, v in pool.items() if v}
    for n, (im, at, L) in todo.items(): dye(im, [(at == i, new[m]) for i, m in L if len(pool[m])], [mean[m] for _, m in L])
    print("LIFT on", len(O), "objects" + (f", new colour for {', '.join(new)} on {len(todo)}" if new else "")); return True

def shoot(out, what):
    import bpy
    S = bpy.context.scene; f = os.path.dirname(os.path.abspath(out)); Z = np.load(os.path.join(f, "mesh.npz")); V = values(f, Z)
    for o in objects(S):
        me = o.data; me.uv_layers.active_index = 1; me.uv_layers[1].active_render = True
        if what != "lift":
            for i, m in enumerate(me.materials): me.materials[i] = bpy.data.materials.get("Plain_" + m.name) or surface("Plain_" + m.name, f, V[m.name.split(".")[0]])
        else: x = surface(short(o.name), f); me.materials.clear(); me.materials.append(x); me.polygons.foreach_set("material_index", [0] * len(me.polygons))
    def frame(out, n):
        s = S.render.image_settings; tmp = os.path.abspath(out) + ".exr"; s.file_format, s.color_mode, s.color_depth = "OPEN_EXR", "RGB", "32"; S.render.filepath = tmp; S.cycles.samples = n; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(tmp); a = np.empty(i.size[0] * i.size[1] * 4, "f"); i.pixels.foreach_get(a); a = a.reshape(i.size[1], i.size[0], 4)[::-1, :, :3]; np.save(out, a); bpy.data.images.remove(i); os.remove(tmp); print("SHOT", a.shape, float(a.mean()), flush=True)
    if what == "sheens":
        for r in SHEENS:
            for m in bpy.data.materials:
                if m.name.startswith("Plain_"): m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = r
            frame(f"{out}_{int(r * 100)}.npy", 12)
    else: frame(out, 40)
    if what == "lift": bpy.ops.wm.save_as_mainfile(filepath=os.path.join(f, "dressed.blend"), copy=True)

# ---------------------------------------------------------------- outside Blender
def raster(T, W, H, iz=None):
    """Triangles in pixels (n, 3, 2) -> which triangle stands at each pixel (-1: none) and the weights of its corners. iz: 1 / depth, the nearest wins."""
    I, B = np.full((H, W), -1, "i"), np.zeros((H, W, 3), "f"); D = None if iz is None else np.zeros((H, W), "f"); lo, hi = np.floor(T.min(1) - .5).astype(int), np.ceil(T.max(1) + .5).astype(int); A = T[:, 1] - T[:, 0]; C = T[:, 2] - T[:, 0]; det = A[:, 0] * C[:, 1] - A[:, 1] * C[:, 0]
    for t in np.nonzero(np.abs(det) > 1e-9)[0]:
        x0, y0, x1, y1 = max(lo[t, 0], 0), max(lo[t, 1], 0), min(hi[t, 0], W), min(hi[t, 1], H)
        if x0 >= x1 or y0 >= y1: continue
        X, Y = np.arange(x0, x1) + .5 - T[t, 0, 0], (np.arange(y0, y1) + .5 - T[t, 0, 1])[:, None]; b = (X * C[t, 1] - Y * C[t, 0]) / det[t]; c = (Y * A[t, 0] - X * A[t, 1]) / det[t]; a = 1 - b - c; k = (a >= -1e-5) & (b >= -1e-5) & (c >= -1e-5)
        if not k.any(): continue
        q = np.s_[y0:y1, x0:x1]
        if iz is not None: z = a * iz[t, 0] + b * iz[t, 1] + c * iz[t, 2]; k &= z > D[q]; D[q][k] = z[k]
        I[q][k] = t; B[q][k] = np.stack([a, b, c], -1)[k]
    return I, B, D

def even(v, w, guide, wall, size, turn):
    """Smooth v (weights w) without crossing a wall nor a fold: recursive filter of Gastal and Oliveira. guide: what the light depends on."""
    v, w = [np.array(x, "f") for x in (v, w)]; v = v if v.ndim == 3 else v[..., None]; F = np.concatenate([v * w[..., None], w[..., None]], -1); dx = 1 + size / turn * np.abs(np.diff(guide, axis=1)).sum(-1); dy = 1 + size / turn * np.abs(np.diff(guide, axis=0)).sum(-1); dx[wall[:, 1:] != wall[:, :-1]] = 1e6; dy[wall[1:] != wall[:-1]] = 1e6
    for i in range(3):
        s = size * math.sqrt(3) * 2 ** (2 - i) / math.sqrt(4 ** 3 - 1); a = math.exp(-math.sqrt(2) / s)
        for d, ax in ((dx, 1), (dy, 0)):
            G = F if ax == 0 else F.transpose(1, 0, 2); k = np.power(a, d if ax == 0 else d.T)[..., None].astype("f")
            for j in range(1, len(G)): G[j] = G[j] * (1 - k[j - 1]) + G[j - 1] * k[j - 1]
            for j in range(len(G) - 2, -1, -1): G[j] = G[j] * (1 - k[j]) + G[j + 1] * k[j]
            F = G if ax == 0 else G.transpose(1, 0, 2)
    return F[..., :-1] / np.maximum(F[..., -1:], 1e-6)

def sample(A, x, y, order=1):
    """Values of the picture A at pixel places (edge convention: the centre of pixel i is i + .5)."""
    from scipy.ndimage import map_coordinates
    A = A if A.ndim == 3 else A[..., None]; return np.stack([map_coordinates(A[..., c], [y - .5, x - .5], order=order, mode="nearest") for c in range(A.shape[-1])], -1)

def clear(far, block=48):
    """Where a hidden face may be cut from: as far as possible from the edge of what is seen, because the dirt and the soft shadow beside an iron, copied in the middle of a board, draw a dark stripe there. far: pixels to that edge. Less far only when too few whole pieces are left."""
    def whole(m, b): s = np.cumsum(np.cumsum(np.pad(m.astype("i4"), ((1, 0), (1, 0))), 0), 1); return 0 if b >= min(m.shape) else int((s[b:, b:] - s[:-b, b:] - s[b:, :-b] + s[:-b, :-b] >= .985 * b * b).sum())
    near = far > 2.5; n = whole(near, block)
    for t in (16, 11, 7, 4):
        if n and whole(far > t, block) >= max(200, .25 * n): return far > t
    return near
def contact(M, dist, k, reach=26, sectors=8):
    """The soft dark band that every iron throws on the board around it, as a drawing to take away: mean darkness at each distance from the edge, on each side of it, against the middle of the boards. A shadow is the same all along an edge, a stain is not. M: log colours, dist: pixels to the edge, k: pixels of this matter. It goes to the light; left in the matter it drew the outline of every strap once they were taken off."""
    from scipy.ndimage import gaussian_filter, gaussian_filter1d
    out = np.zeros(M.shape, "f"); far = k & (dist > reach) & (dist < 2.5 * reach)
    if k.sum() < 4000 or far.sum() < 800: return out
    s = gaussian_filter(np.minimum(dist, 3. * reach).astype("f"), 1.5); gy, gx = np.gradient(s); turn = np.arctan2(gy, gx) / (2 * np.pi) * sectors % sectors; mid = np.median(M[far], 0); T = np.zeros((sectors, reach + 1, 3), "f"); d = np.clip(dist, 0, reach); near = k & (dist < reach)
    b, q = np.round(d[near]).astype(int), np.round(turn[near]).astype(int) % sectors; v = M[near]
    for j in range(sectors):
        for i in range(reach): z = v[(q == j) & (np.abs(b - i) <= 1)]; T[j, i] = np.median(z, 0) - mid if len(z) > 40 else np.nan
    allround = np.nanmedian(T, 0); T = np.where(np.isfinite(T), T, np.nan_to_num(allround)); T = np.minimum(T, 0) * np.clip((reach - np.arange(reach + 1)) / 6, 0, 1)[None, :, None]; T = gaussian_filter1d(T, 1., axis=1)
    p, r = turn[near], d[near]; i0, j0 = np.floor(r).astype(int), np.floor(p).astype(int); fi, fj = (r - i0)[:, None], (p - j0)[:, None]; i1 = np.minimum(i0 + 1, reach); at = lambda j, i: T[j % sectors, i]; out[near] = (at(j0, i0) * (1 - fj) + at(j0 + 1, i0) * fj) * (1 - fi) + (at(j0, i1) * (1 - fj) + at(j0 + 1, i1) * fj) * fi; return out
def quick(M, k, sure, base, px):
    """Only what is finer than px pixels is matter: base colour + scratches. The slow part of a glossy paint is the lamp."""
    from scipy.ndimage import gaussian_filter
    w = gaussian_filter(sure.astype("f"), px) + 1e-3; lo = np.stack([gaussian_filter(np.where(sure, M[..., c], 0), px) / w for c in range(3)], -1); return np.where(k[..., None], base + np.where(w[..., None] > .05, np.clip(M - lo, -1.2, 1.8), 0), M)
def sew(A, known, need, source, seed=0, block=48):
    """Fill `need` with whole pieces of `source` cut from A, each chosen to continue its neighbours. A holds log colours."""
    from scipy.ndimage import distance_transform_edt, uniform_filter
    H, W, c = A.shape; A, done, r = A.copy(), known.copy(), np.random.default_rng(seed); todo = need & ~known
    if not todo.any(): return A, True
    for b in (block, block * 2 // 3, block // 2, block // 3):
        if b >= min(H, W): continue
        s = np.cumsum(np.cumsum(np.pad(source.astype("i4"), ((1, 0), (1, 0))), 0), 1); full = np.argwhere(s[b:, b:] - s[:-b, b:] - s[b:, :-b] + s[:-b, :-b] >= .985 * b * b)
        if len(full) >= 60: break
    else: return A, False
    if (~source).any() and source.any(): i = distance_transform_edt(~source, return_distances=False, return_indices=True); Q = A[tuple(i)]
    else: Q = A
    step = b * 2 // 3; G = [(y, x) for y in range(0, H - b + step, step) for x in range(0, W - b + step, step)]; G = [(min(y, H - b), min(x, W - b)) for y, x in G]; G = [g for g in dict.fromkeys(G) if todo[g[0]:g[0] + b, g[1]:g[1] + b].any()]
    t = (np.minimum(np.arange(b), np.arange(b)[::-1]) + 1) / (b - step + 1); ramp = np.clip(np.minimum(t[:, None], t[None]), 0, 1).astype("f")
    while G:
        fill = [done[y:y + b, x:x + b].mean() for y, x in G]; y, x = G.pop(int(np.argmax(fill))); q = np.s_[y:y + b, x:x + b]; k = done[q]; pick = full[r.integers(len(full), size=140)]
        if k.any():
            m = np.argwhere(k); m = m[r.integers(len(m), size=min(len(m), 260))]; here = A[q][m[:, 0], m[:, 1]]; there = Q[pick[:, :1] + m[:, 0], pick[:, 1:] + m[:, 1]]; e = np.abs(there - here).mean((1, 2)); j, i = pick[int(np.argmin(e))]
        else: j, i = pick[0]
        P = Q[j:j + b, i:i + b]; f = np.where(k, 1 - ramp, 0.)[..., None]; fixed = known[q][..., None]; A[q] = np.where(fixed, A[q], A[q] * f + P * (1 - f)); done[q] = True
    return A, True

def paper(ref):
    """Flat background of the picture (a studio render): a part a pixel too long would take it for its own colour. None when the edges of the picture are not one colour."""
    from scipy.ndimage import maximum_filter, minimum_filter
    a = srgb(np.asarray(ref, "f")); b = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)]); c = np.median(b, 0)
    if np.mean(np.abs(b - c).max(1) < .03) < .6: return None
    return (np.abs(a - c).max(-1) < .03) & (np.stack([maximum_filter(a[..., i], 3) - minimum_filter(a[..., i], 3) for i in range(3)], -1).max(-1) < .03)

def holes(wall, most=150):
    """Small openings between two irons, where the picture shows more of the irons than of what is behind: pixels to leave out. wall: which piece stands at each pixel."""
    from scipy.ndimage import find_objects, label
    out = np.zeros(wall.shape, bool); names, w = np.unique(wall, return_inverse=True); w = w.reshape(wall.shape)
    for i, q in enumerate(find_objects(w + 1)):
        if names[i] < 0 or q is None: continue
        k = w[q] == i; l, n = label(k)
        if n < 2: continue
        s = np.bincount(l.ravel()); s[0] = 0; big = s.max(); small = np.nonzero((s > 0) & (s < most) & (s * 6 < big))[0]; out[q] |= np.isin(l, small)
    return out

def borrow(M, wall, out, sure, reach=44, wide=5):
    """Behind a chain, wood seen by small openings: the same board a few pixels away, copied there and under the thin irons around. {wall: (where, colours)}. M: log colours of the picture. Flat paint there was the last thing the eye caught on a chain."""
    from scipy.ndimage import binary_dilation, find_objects, gaussian_filter, label
    G, (H, W) = {}, wall.shape; near = sorted(((y, x) for y in range(-reach, reach + 1) for x in range(-reach, reach + 1) if y * y + x * x > 9), key=lambda s: s[0] ** 2 + s[1] ** 2)[::3]; ring = np.hypot(*np.mgrid[-wide:wide + 1, -wide:wide + 1]) <= wide
    for w in np.unique(wall[out]):
        if w < 0: continue
        own = (wall == w) & sure; o = out & (wall == w)
        if own.sum() < 150: continue
        L = M.mean(-1); mid, dev = np.median(L[own]), L[own].std() + 1e-3; low = np.where(own, L, mid); soft = gaussian_filter(low, 4); D = np.zeros_like(M); D[...] = np.median(M[own], 0); done = np.zeros((H, W), bool); l, n = label(binary_dilation(o, ring))
        for c, q in enumerate(find_objects(l)):
            y, x = np.nonzero((l[q] == c + 1)); y, x = y + q[0].start, x + q[1].start
            for i in np.array_split(np.argsort(y * 9999 + x, kind="stable"), max(1, round(len(y) / 260))):      # long chains in short lengths: each finds its own place
                Y, X = y[i], x[i]; hole = o[Y, X]
                if not hole.any(): hole = np.ones(len(i), bool)
                best = None
                for k, (dy, dx) in enumerate(near):
                    a, b = Y + dy, X + dx
                    if a.min() < 0 or b.min() < 0 or a.max() >= H or b.max() >= W: continue
                    full = own[a, b][hole].mean()
                    if full < .93: continue
                    e = math.hypot(dy, dx) / reach * .5 + 6 * (1 - full) + abs(soft[a, b].mean() - mid) / dev
                    if best is None or e < best[0]: best = e, a, b
                if best: a, b = best[1:]; ok = own[a, b]; D[Y[ok], X[ok]] = M[a[ok], b[ok]]; done[Y, X] = True
        if done.any(): G[int(w)] = done, D
    return G

def kept(folder, key, make):
    """Places of the pixels and of the texels: the same as long as shapes and camera do not change."""
    import hashlib
    h = hashlib.sha1(open(os.path.join(folder, "mesh.npz"), "rb").read() + repr(key).encode()).hexdigest()[:16]; f = os.path.join(folder, "kept", h + ".npz"); os.makedirs(os.path.dirname(f), exist_ok=True)
    if os.path.exists(f): return dict(np.load(f))
    r = make(); np.savez(f, **r); return r

class Job:
    def __init__(s, folder, cam, ref, ss=3):
        from PIL import Image
        import camera
        from scipy.ndimage import distance_transform_edt
        s.f = folder; Z = s.Z = np.load(os.path.join(folder, "mesh.npz")); s.names = sorted(k[:-2] for k in Z if k.endswith("|p")); s.cam = json.load(open(cam)); s.see = lambda P: camera.project(s.cam, P); s.eye = np.array(s.cam["eye"], "f"); s.ref = lin(np.asarray(Image.open(ref).convert("RGB"), "f") / 255).astype("f"); H, W = s.ref.shape[:2]; s.size = W, H; s.ss = ss
        cat = lambda e: np.concatenate([Z[f"{n}|{e}"] for n in s.names]); s.P, s.N, s.UV, s.OLD = [cat(e).astype("f") for e in ("p", "n", "uv", "old")]; s.obj = np.concatenate([np.full(len(Z[n + "|m"]), i) for i, n in enumerate(s.names)]); s.mats = [k[4:] for k in Z if k.startswith("mat|")]; s.mat = np.concatenate([np.array([s.mats.index(str(q)) for q in Z[n + "|mats"]])[Z[n + "|m"]] for n in s.names]); s.piece = np.unique(np.c_[s.obj, cat("c")], axis=0, return_inverse=True)[1].ravel()
        uv, z = s.see(s.P.reshape(-1, 3)); r = kept(folder, (s.cam["eye"], s.cam["R"], s.cam["focal_px"], s.cam["center"], ss, s.size), lambda: dict(zip("ibd", raster((uv * ss).reshape(-1, 3, 2), W * ss, H * ss, (1 / z).reshape(-1, 3))))); s.id, b, D = r["i"], r["b"], r["d"]; w = b * (1 / z).reshape(-1, 3)[s.id]; w /= np.maximum(w.sum(-1, keepdims=True), 1e-9); s.depth = np.where(s.id < 0, np.inf, 1 / np.maximum(D, 1e-9)); s.normal = (s.N[s.id] * w[..., None]).sum(-2); s.normal /= np.maximum(np.linalg.norm(s.normal, axis=-1, keepdims=True), 1e-9)
        c = ss // 2; s.id1 = s.id[c::ss, c::ss]; s.seen = s.id1 >= 0; piece = np.where(s.id < 0, -1, s.piece[s.id] * len(s.mats) + s.mat[s.id]); e = np.zeros(piece.shape, bool); mat = np.where(s.id < 0, -1, s.mat[s.id]); z = np.minimum(s.depth, 1e4); own = np.array([Z["mat|" + m] for m in s.mats]); iron = own[:, 4] > .4; tone = np.log(np.maximum(lum(own[:, :3]), 1e-3)); soil = (iron[:, None] != iron) | iron & iron[:, None] & (np.abs(tone[:, None] - tone) > .6); part = np.where(s.id < 0, -1, s.obj[s.id]); other = lambda a, b: (part[a] != part[b]) | soil[mat[a], mat[b]]      # two boards side by side share their worn edge: only iron against wood, rust against bright iron, another object or a jump in depth soils a pixel. A white worn line between the top and the side of a board was erased by this for a whole model
        x_ = (piece[:, 1:] != piece[:, :-1]) & (other(np.s_[:, 1:], np.s_[:, :-1]) | (np.abs(z[:, 1:] - z[:, :-1]) > .14)); y_ = (piece[1:] != piece[:-1]) & (other(np.s_[1:], np.s_[:-1]) | (np.abs(z[1:] - z[:-1]) > .14)); e[:, 1:] |= x_; e[:, :-1] |= x_; e[1:] |= y_; e[:-1] |= y_
        big = lambda a: np.repeat(np.repeat(a, ss, 0), ss, 1); s.paper = paper(s.ref); s.paper = np.zeros((H, W), bool) if s.paper is None else s.paper; s.out = s.paper | holes(piece[c::ss, c::ss]); s.room = distance_transform_edt(~e)[c::ss, c::ss] / ss; e |= big(s.out) & (s.id >= 0)
        # beside a part that hides another, two pixels of the front one are read on the one behind: distance to it, for the far side only
        f = np.zeros(z.shape, bool)
        for A_, B_ in ((np.s_[:, 1:], np.s_[:, :-1]), (np.s_[:, :-1], np.s_[:, 1:]), (np.s_[1:], np.s_[:-1]), (np.s_[:-1], np.s_[1:])): f[A_] |= (piece[B_] >= 0) & (mat[A_] != mat[B_]) & (piece[A_] // len(s.mats) != piece[B_] // len(s.mats)) & (z[A_] - z[B_] > .004)
        d_, j_ = distance_transform_edt(~f, return_indices=True) if f.any() else (np.full(z.shape, 1e3), np.indices(z.shape)); s.behind = np.where(piece == piece[tuple(j_)], d_ / ss, 99.).astype("f")
        s.edge = distance_transform_edt(~e) / ss; s.edge1 = s.edge[c::ss, c::ss]; s.wall = piece[c::ss, c::ss]; s.n1 = np.where(s.seen[..., None], s.normal[c::ss, c::ss], 0); s.m1 = np.where(s.seen, s.mat[s.id1], -1); u, k = np.unique(s.wall, return_inverse=True); half = np.zeros(len(u), "f"); np.maximum.at(half, k.ravel(), s.edge1.ravel()); s.half = np.where(s.seen, half[k.ravel()].reshape(s.wall.shape), 9.)      # half width of the piece at each pixel
    def texels(s, i, N):
        """Everything known about the texels of object i on a picture of N x N, row 0 at the bottom."""
        t = np.nonzero(s.obj == i)[0]; r = kept(s.f, ("uv", s.names[i], N), lambda: dict(zip("ib", raster(s.UV[t] * N, N, N)[:2]))); I, b = r["i"], r["b"]; k = I >= 0; T = t[I[k]]; w = b[k][..., None]; p = (s.P[T] * w).sum(1); n = (s.N[T] * w).sum(1); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9); old = (s.OLD[T] * w).sum(1); uv, z = s.see(p); v = s.eye - p; v /= np.linalg.norm(v, axis=1, keepdims=True); face = (n * v).sum(1)
        x, y = [np.clip((uv[:, c] * s.ss).astype(int), 0, s.size[c] * s.ss - 1) for c in (0, 1)]; seen = (np.abs(s.depth[y, x] - z) < .012 + .02 / np.maximum(face, .05) * .3) & (face > .06) & (uv > 0).all(1) & (uv < s.size).all(1); same = np.zeros(len(T), bool); g = s.id[y, x]; same[g >= 0] = s.piece[g[g >= 0]] == s.piece[T[g >= 0]]; e = s.edge[y, x]
        return dict(k=k, tri=T, p=p, old=old, uv=uv, seen=seen & same, face=face, edge=e, behind=s.behind[y, x], mat=s.mat[T])

SHARP = 1.9, .9      # points of texture wanted per pixel of the picture: part seen, part hidden. Under 1.3 the grain is lost, whatever is done after
def side_of(one, share): return int(np.clip(2 ** round(math.log2(max(SHARP[share < .02] / max(one, 1e-6), 1)) + .1), 256, 2048))

def take(folder, cam, ref, again=None, soft=20.):
    """The matter of the picture without its light, on every object. again: what lift/done.npy still lacks is added (a sheen hides part of the colour, one pass is never enough)."""
    from PIL import Image
    from scipy.ndimage import distance_transform_edt, gaussian_filter, median_filter
    J = Job(folder, cam, ref); R = np.maximum(np.load(os.path.join(folder, "plain.npy")).astype("f"), 0); os.makedirs(os.path.join(folder, "tex"), exist_ok=True); Z = J.Z; eps = .0008; q = np.log((J.ref + eps) / (R + eps)); L = lum(q); V = values(folder, Z); own = np.array([V[m] for m in J.mats], "f"); wall = J.wall
    # the thin shadow of a ring or a chain: darker AND more orange than the wood around it (a stain is darker and neutral). There, and where a lamp of the render draws its own, only the grain is kept
    board = (own[J.m1, 4] < .4) & J.seen & (J.edge1 > .6); near = lambda a, r: gaussian_filter(np.where(board, a, 0), r) / np.maximum(gaussian_filter(board.astype("f"), r), 1e-3); level = lambda a: median_filter(np.where(board, a, near(a, 3)), 5); p = np.log(J.ref + .002); r_ = np.log(lum(R) + .002); g = lum(p); h = p[..., 0] - p[..., 2]
    thin = board & ((level(h) - near(h, 14) > .16) & (level(g) - near(g, 14) < -.08) | (level(r_) - near(r_, 14) < -.35)); wide_ = distance_transform_edt(~thin) <= 2 if thin.any() else thin; soft_ = gaussian_filter(wide_.astype("f"), 1.)[..., None]; calm_ = (board & ~wide_).astype("f") + 1e-4
    wash = lambda v: v + soft_ * (even(v, calm_, J.n1, wall, 8., 1.) - np.stack([level(v[..., c]) for c in range(3)], -1)) * board[..., None] if thin.any() else v; q = wash(q); L = lum(q)
    trust = np.clip((J.edge1 - .5) / .8, .02, 1) * (J.ref.max(-1) < .97) * J.seen; dark = np.clip(lum(R) / .006, .05, 1); shade = np.log(lum(R) + .004); w = (trust * dark).astype("f"); guide = np.concatenate([J.n1 * 1.4, shade[..., None] * .55], -1)
    cut = np.zeros(L.shape, "f"); cut[:, 1:-1] = np.abs(shade[:, 2:] - shade[:, :-2]) * (wall[:, 2:] == wall[:, :-2]); g = np.zeros_like(cut); g[1:-1] = np.abs(shade[2:] - shade[:-2]) * (wall[2:] == wall[:-2]); turn = np.zeros_like(cut); turn[:, 1:-1] += np.linalg.norm(J.n1[:, 2:] - J.n1[:, :-2], axis=-1); turn[1:-1] += np.linalg.norm(J.n1[2:] - J.n1[:-2], axis=-1); cast = np.maximum(cut, g) * (turn < .15); edge = cast > .10; cast = gaussian_filter(cast, 1.5); near_ = np.exp(-(distance_transform_edt(~edge) / 9) ** 2) if edge.any() else np.zeros_like(L)      # where a shadow or a highlight of the render ends, that of the picture ends a few pixels away
    # wood: the shadows of the picture itself, near those of the render. Grain and cracks are thinner than this median, a shadow is wider
    # a stain is dark too, but the light does not explain its tint: it leaves the wood neutral, and stays in the matter
    wood = (own[J.m1, 4] < .4) & J.seen; own_ = np.log(lum(J.ref) + .004); mean = lambda a: gaussian_filter(np.where(wood, a, 0), 12) / np.maximum(gaussian_filter(wood.astype("f"), 12), 1e-3); tint = q[..., 0] - q[..., 2]; stain = wood & (own_ < mean(own_) - .25) & (tint < mean(tint) - .12); own_ = own_[tuple(distance_transform_edt(stain, return_distances=False, return_indices=True))]
    own_ = median_filter(own_, 9); reach = distance_transform_edt(~edge) if edge.any() else np.full(L.shape, 1e3); own_ = own_ * np.exp(-(reach / 45) ** 2) * (own[J.m1, 4] < .4); guide = np.concatenate([guide, own_[..., None]], -1).astype("f"); tone = np.concatenate([J.n1, guide[..., 3:]], -1).astype("f"); shaded = np.exp(-(reach / 45) ** 2)[..., None]
    w3 = w / (1 + (turn / .15) ** 2) * np.where(stain, .03, 1) + 1e-4; low = even(L, w3, guide, wall, soft, 1.)[..., 0]; tight = even(L, w3, guide, wall, soft / 5, 1.)[..., 0]; low = low * (1 - near_) + tight * near_; fine = L - low; chroma = q - L[..., None]; iron = np.isin(J.m1, np.nonzero(own[:, 4] > .4)[0])[..., None]; wide = np.where(iron, even(chroma, w3, J.n1, wall, 16., 1.5), even(chroma, w3, tone, wall, 45., 1.5)); keep = np.where(iron, .85, .6 + .3 * shaded)
    M = np.zeros_like(R); T = np.load(os.path.join(folder, "take.npz")) if again else None
    if again: own[:, :3] = T["own"]; M = T["raw"].astype("f"); D = np.maximum(np.load(os.path.join(folder, "done.npy")).astype("f"), 0); q = wash(np.log((J.ref + eps) / (D + eps))); L = lum(q); low = even(L, w3, guide, wall, soft, 1.)[..., 0]; low = low * (1 - near_) + even(L, w3, guide, wall, soft / 5, 1.)[..., 0] * near_; fine = L - low; chroma = q - L[..., None]; wide = np.where(iron, even(chroma, w3, J.n1, wall, 16., 1.5), even(chroma, w3, tone, wall, 45., 1.5))
    see = np.clip(gaussian_filter(lum(J.ref), 2) / .002, .15, 1)      # in the shade the picture still shows the grain; only pure black says nothing
    for i, m in enumerate(J.mats):
        a = J.m1 == i; k = a & (trust > .5)
        if k.sum() < 30: continue
        lit = k & (dark > .9) if (k & (dark > .9)).sum() > 30 else k; mid = np.median(chroma[lit], 0)
        if not again: own[i, :3] *= np.exp(np.clip(np.median(low[lit]), *((-1.5, .3) if own[i, 4] > .4 else (-.8, .5))))
        spread = float(np.std(np.clip(fine[k], *np.quantile(fine[k], [.03, .97])))) + .02; lim = np.maximum(3.4 * spread / (1 + 2.5 * cast[a]), .35 if own[i, 4] < .4 else .2); up = lim * (1.5 if own[i, 4] < .4 else 1); f = np.where(stain[a], np.maximum(fine[a], -2.5), np.where(fine[a] > 0, up * np.tanh(fine[a] / up), 1.5 * lim * np.tanh(fine[a] / (1.5 * lim)))) * see[a]; c = chroma[a] - keep[a] * (wide[a] - mid); c = (0 if again else mid) + np.clip(c - mid, -1.1, 1.1) * see[a][:, None]
        M[a] = M[a] + (1.3 if own[i, 4] < .4 else 1.1) * f[:, None] + c if again else np.log(own[i, :3]) + f[:, None] + c; v = lum(M[a]); o = lum(np.log(own[i, :3])); M[a] += (np.clip(v, o - 3, o + 1.9) - v)[:, None]; M[a] -= np.maximum(M[a].max(1) - math.log(.85), 0)[:, None]      # on the whole colour: channel by channel a pale edge turns yellow
        print(f"{m:8s} seen {int(k.sum()):6d} px  colour {np.round(own[i, :3], 3)}  detail {spread:.2f}  light left to the scene {np.quantile(low[lit], .1):+.2f} to {np.quantile(low[lit], .9):+.2f}")
    # a worn edge of wood whiter than white paint: it is polished, it shines. What the colour cannot give any more goes to the roughness
    gloss = T["gloss"].astype("f") if again else np.zeros(L.shape, "f")
    if again: gloss = np.clip(gloss + np.where(J.seen & ~iron[..., 0] & (J.edge1 > .5) & (lum(M) > math.log(.5)), .4 * np.clip(L, -1, 1), 0), 0, .5)
    for i in range(len(J.mats)):      # wood, cloth, plaster: what darkens beside every edge is a shadow
        k = (J.m1 == i) & J.seen & (J.edge1 > .8)
        if own[i, 4] < .4: s_ = contact(M, J.edge1, k); M = M - np.where(((J.m1 == i) & J.seen)[..., None], s_, 0); s_.min() < -.04 and print(f"{J.mats[i]:8s} shadow beside the edges: up to {100 * (1 - math.exp(float(lum(s_).min()))):.0f} % darker, given to the light")
    f_ = os.path.join(folder, "finish.json"); finish = json.load(open(f_)) if os.path.exists(f_) else {}
    for i, m in enumerate(J.mats):
        if finish.get(m, {}).get("fine"): M = quick(M, (J.m1 == i) & J.seen, (J.m1 == i) & (trust > .5), np.log(own[i, :3]), finish[m]["fine"])
    raw = M.copy(); slim_ = np.clip((J.half - 1.2) / 1.6, .3, 1)[..., None]; M = np.where(J.seen[..., None], np.log(own[J.m1, :3]) + slim_ * (M - np.log(own[J.m1, :3])), M)      # a wire of three pixels, one pixel beside its place, takes the colour of what stands behind: mostly its own matter there
    w2 = np.clip((J.edge1 - .7) / .7, .01, 1) * J.seen; clean = even(M, w2, J.n1, wall, 1.6, 1.); t = np.clip((J.edge1 - .8) / .8, 0, 1)[..., None]; M = np.where(J.seen[..., None], M * t + clean * (1 - t), 0); far = distance_transform_edt(~J.seen, return_distances=False, return_indices=True); graft = borrow(M, wall, J.out & ~J.paper & J.seen, J.seen & (J.edge1 > 1.6) & ~J.out)
    for w_, (a, D) in graft.items(): a = a & (wall == w_) & J.out; M[a] = D[a]
    M = M[tuple(far)]; Image.fromarray((np.where(J.seen[..., None], np.clip(srgb(np.exp(M)), 0, 1), .8) * 255).astype("u1")).save(os.path.join(folder, "matter.png")); np.savez_compressed(os.path.join(folder, "take.npz"), matter=M.astype("f2"), low=low.astype("f2"), raw=raw.astype("f2"), own=own[:, :3], gloss=gloss.astype("f2"))
    # sheets: what was seen, in the places of texture.py, then completed
    dens = J.cam["focal_px"] / np.median(J.depth[np.isfinite(J.depth)]) * 1.6; sizes = {}; X = {}; one = {}; px_ = {}
    def place(z):
        i, n = z; t = np.nonzero(J.obj == i)[0]; v = np.isin(t, J.id1); cross = lambda p: np.abs((p[:, 1, 0] - p[:, 0, 0]) * (p[:, 2, 1] - p[:, 0, 1]) - (p[:, 1, 1] - p[:, 0, 1]) * (p[:, 2, 0] - p[:, 0, 0])).sum() / 2; share_ = float((J.obj[J.id1] == i)[J.seen].mean()) if v.any() else 0.; v = v if share_ >= .0005 else np.ones(len(t), bool); area = np.linalg.norm(np.cross(J.P[t[v]][:, 1] - J.P[t[v]][:, 0], J.P[t[v]][:, 2] - J.P[t[v]][:, 0]), axis=1).sum() / 2; px_[n] = share_; one[n] = math.sqrt(float(cross(J.UV[t[v]])) / max(float(area), 1e-9)) / (dens / 1.6); sizes[n] = side_of(one[n], 1. if share_ >= .0005 else 0.); x = X[n] = J.texels(i, sizes[n]); x["w"] = np.where(x["seen"], np.clip((x["face"] - .08) / .15, 0, 1) * np.clip((x["edge"] - .35) / .5, 0, 1) * np.clip((x["behind"] - 2.5) / 1.5, 0, 1), 0).astype("f"); x["log"] = np.concatenate([sample(M[..., c], x["uv"][:, 0], x["uv"][:, 1], 3) for c in range(3)], -1).astype("f"); x["gloss"] = sample(gloss, x["uv"][:, 0], x["uv"][:, 1])[:, 0] * (x["w"] > .3); wl = J.piece[x["tri"]] * len(J.mats) + J.mat[x["tri"]]; px, py = [np.clip(x["uv"][:, c].astype(int), 0, J.size[c] - 1) for c in (0, 1)]
        for w_, (a, D) in graft.items():
            k_ = (wl == w_) & (x["face"] > .06) & a[py, px] & (x["w"] < .6)
            if k_.any(): v_ = np.concatenate([sample(D[..., c], x["uv"][k_, 0], x["uv"][k_, 1], 3) for c in range(3)], -1); g_ = x["w"][k_][:, None] / .6; x["log"][k_] = x["log"][k_] * g_ + v_ * (1 - g_); x["w"][k_] = 1.
        for b_ in printed.get(n, []): x["w"][(x["uv"][:, 0] > b_[0]) & (x["uv"][:, 0] < b_[2]) & (x["uv"][:, 1] > b_[1]) & (x["uv"][:, 1] < b_[3])] = 0; x["edge"] = np.where((x["w"] == 0) & x["seen"], 0, x["edge"])
    f_ = os.path.join(folder, "printed.json"); printed = json.load(open(f_)) if os.path.exists(f_) else {}
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(3) as E: list(E.map(place, enumerate(J.names)))
    S = {}
    for i, m in enumerate(J.mats):
        if "sheet|" + m not in Z: continue
        h, wd = [v // 2 for v in Z["sheet|" + m].shape[:2]]; A, K, need, src = np.zeros((h, wd, 3), "f"), np.zeros((h, wd), "f"), np.zeros((h, wd), bool), np.zeros((h, wd), "f")
        for x in X.values():
            a = x["mat"] == i
            if not a.any(): continue
            u, v = np.floor(x["old"][a, 0] * wd).astype(int) % wd, np.floor(x["old"][a, 1] * h).astype(int) % h; need[v, u] = True; ww = x["w"][a]; o = np.argsort(ww, kind="stable"); o = o[ww[o] > .3]; new = ww[o] > K[v[o], u[o]]; o = o[new]; A[v[o], u[o]] = x["log"][a][o]; K[v[o], u[o]] = ww[o]; np.maximum.at(src, (v[o], u[o]), x["edge"][a][o])
        S[m] = [A, K > .3, need, clear(src), i]
    def close(a, r=2): return distance_transform_edt(~a) <= r
    for m, z in S.items():      # texels fall between two pixels: small holes only
        A, K, need, src, i = z
        if K.any(): idx = distance_transform_edt(~K, return_distances=False, return_indices=True); near_ = close(K); z[0] = A[tuple(idx)]; z[1] = near_; z[3] = close(src, 1.5) & near_; g = gaussian_filter(lum(z[0]), 5); pale = z[3] & (g > np.median(g[z[3]]) + .3) if z[3].any() else z[3]; plain_ = z[3] & ~close(pale, 6); z[3] = plain_ if plain_.sum() > .5 * z[3].sum() else z[3]      # a worn corner copied in the middle of a board reads as a stain
        z[2] = close(need, 3)
        if K.any() and z[3].sum() > 6000: f_ = gaussian_filter(lum(z[0]), 1.5) - gaussian_filter(lum(z[0]), 8); mark = z[3] & (np.abs(f_) > 4.5 * f_[z[3]].std()); calm_ = z[3] & (distance_transform_edt(~mark) > 5); z[3] = calm_ if mark.any() and calm_.sum() > .6 * z[3].sum() else z[3]      # one scratch, seen ten times on the hidden boards
    out, grain, dull = {}, {}, {}
    for m, (A, K, need, src, i) in S.items():
        A2, ok = sew(A, K, need, src, i) if K.any() else (A, False)
        if not ok or src.sum() < 2500:      # hardly seen: the largest seen sheet of the same kind, brought to its colour
            same = [(z[3].sum(), n) for n, z in S.items() if n != m and (own[z[4], 4] > .5) == (own[i, 4] > .5) and z[3].sum() > 2500]
            if same: D = S[max(same)[1]]; h, wd = A.shape[:2]; H2, W2 = max(h, D[0].shape[0]), max(wd, D[0].shape[1]); big, kk, ss_, nn = np.zeros((h + D[0].shape[0], W2, 3), "f"), *[np.zeros((h + D[0].shape[0], W2), bool) for _ in range(3)]; move = np.log(own[i, :3]) - np.median(D[0][D[3]], 0); big[:h, :wd] = A; kk[:h, :wd] = K; nn[:h, :wd] = need; big[h:, :D[0].shape[1]] = D[0] + move; ss_[h:, :D[0].shape[1]] = D[3]; A2, ok = sew(big, kk, nn, ss_, i); A2 = A2[:h, :wd]
        if not ok: A2 = np.where(K[..., None], A, np.log(own[i, :3]))
        elif (hid := need & ~K).sum() > 2000 and (K & src).sum() > 2000: lo_ = np.stack([gaussian_filter(A2[..., c], 6) for c in range(3)], -1); fi_ = A2 - lo_; r_ = float(np.clip(lum(fi_)[K & src].std() / max(lum(fi_)[hid].std(), 1e-6), 1, 1.6)); A2 = np.where(hid[..., None], lo_ + fi_ * r_, A2)      # pieces that overlap soften each other
        s_ = lum(np.log(np.maximum(lin(Z["sheet|" + m].astype("f") / 255), 1e-4))); grain[m] = s_ - gaussian_filter(s_, 300 / dens * 1.6 * .55, mode="wrap"); out[m] = A2; lo = np.stack([gaussian_filter(A2[..., c], 4) for c in range(3)], -1); mid = np.median(A2[need], 0); off = lambda v, a, b: np.clip((v - a) / b, 0, 1); hue = lambda v: v[..., 0] - v[..., 2]; worn = off(lum(lo) - lum(mid), .15, .2); worn = np.maximum(worn, off(np.abs(hue(lo) - hue(mid)), .10, .12)) if own[i, 4] > .4 else worn; dull[m] = worn[..., None] * (mid - lo)      # a worn edge belongs to an edge: this takes it out of the middle of a hidden face
        print(f"sheet {m:8s} seen {K[need].mean() * 100:3.0f} %, {'sewn' if ok else 'plain'}")
    def write(z):
        i, n = z; x, N = X[n], sizes[n]; k = x["k"]; mid_ = np.clip((distance_transform_edt(k)[k] - 5) / 4, 0, 1)[:, None]; col = np.zeros((len(x["mat"]), 3), "f"); rough = np.zeros(len(col), "f"); metal, relief = rough.copy(), rough.copy()
        for j in np.unique(x["mat"]):
            m = J.mats[j]; a = x["mat"] == j; base = np.log(own[j, :3])
            if m in out:
                A = out[m]; h, wd = A.shape[:2]; u, v = x["old"][a, 0] % 1 * wd, x["old"][a, 1] % 1 * h; fill = sample(A, u, v) + mid_[a] * sample(dull[m], u, v); t = np.clip(x["w"][a], 0, 1)[:, None]; c = x["log"][a] * t + fill * (1 - t); c = c + .35 * np.clip(sample(grain[m], u * 2, v * 2), -.6, .5)
            else: t = np.clip(x["w"][a], 0, 1)[:, None]; c = x["log"][a] * t + base * (1 - t)
            if float(os.environ.get("METAL_HUE", 0)): e_ = c - lum(c)[:, None]; e0 = np.median(e_[x["w"][a] > .5], 0) if (x["w"][a] > .5).sum() > 50 else base - lum(base); lim = float(os.environ["METAL_HUE"]); c = lum(c)[:, None] + e0 + np.clip(e_ - e0, -lim, lim)      # a metal takes the hue of what it reflects: that hue is light, not matter
            col[a] = c; d = np.clip(lum(c - base), -1.2, 1.2); red = np.clip((c[:, 0] - c[:, 2]) - (base[0] - base[2]) - .15, 0, 1); shiny = own[j, 4] > .4; relief[a] = finish.get(m, {}).get("relief", .14 if shiny else .5 * float(np.clip((own[j, 3] - .15) / .3, .12, 1))) * np.where(x["w"][a] > .3, np.clip(x["face"][a] / .45, .3, 1), .8); rough[a] = own[j, 3] - (.12 if shiny else .28) * d * np.where(d > 0, 1, .4) + .25 * red * shiny - x["gloss"][a]; metal[a] = own[j, 4] * (1 - .35 * red * shiny)
        # a face read edge on is stretched: its grain would make waves in relief, seen from in front
        pic = lambda a, d: (lambda B: (B.__setitem__(k, a), B)[1])(np.zeros((N, N, d), "f")); idx = distance_transform_edt(~k, return_distances=False, return_indices=True); isl = np.full((N, N), -1); isl[k] = x["tri"]; C = pic(col, 3)[tuple(idx)]; g8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype("u1")[::-1]; p = os.path.join(folder, "tex", n); Image.fromarray(g8(srgb(np.exp(C)))).save(p + "_col.png", compress_level=1)
        o = np.stack([np.ones((N, N), "f"), pic(np.clip(rough, .12, 1)[:, None], 1)[..., 0][tuple(idx)], pic(np.clip(metal, 0, 1)[:, None], 1)[..., 0][tuple(idx)]], -1); small = lambda a: Image.fromarray(g8(a)).resize((max(N // 2, 256),) * 2, Image.BOX); small(o).save(p + "_orm.png", compress_level=1)
        h = lum(C); h = gaussian_filter(h, .8) - gaussian_filter(h, 7); inside = distance_transform_edt(k) > 2; dx, dy = [(np.roll(h, -1, a) - np.roll(h, 1, a)) / 2 * np.clip(inside, 0, 1) for a in (1, 0)]; dep = pic(relief[:, None], 1)[..., 0]; e = np.stack([-dx * dep, -dy * dep, np.ones_like(dx)], -1); e /= np.linalg.norm(e, axis=-1, keepdims=True); small(e / 2 + .5).save(p + "_nor.png", compress_level=1); Image.fromarray(((pic((x["w"] < .3)[:, None].astype("f"), 1)[..., 0] > 0)[::-1] * 255).astype("u1")).save(os.path.join(folder, f"hidden_{n}.png")); share[n] = float((x["w"] > .5).mean()); print(f"{n:10s} {N} px, seen on the picture {100 * share[n]:.0f} %")
    share = {}
    with ThreadPoolExecutor(3) as E: list(E.map(write, enumerate(J.names)))
    json.dump({n: dict(seen=share[n], picture=px_[n], sharp=one[n] * sizes[n], want=SHARP[px_[n] < .0005]) for n in share}, open(os.path.join(folder, "seen.json"), "w"), indent=1, default=float)

def slim(folder, most=17.5):
    """For Roblox: all the pictures under "most" MB (one upload takes 20 with the shapes). A PNG weighs its noise: values are rounded to steps of 2 where the picture looks, 4 behind. Relief and roughness start at a quarter of the colour: the eye reads the grain in the colour. Then halved, each time the one that loses the least: sharpness lost times the surface it covers in the picture, for each megabyte won. The large part in front once lost half of its grain while a hidden wheel kept all of it."""
    from PIL import Image
    from concurrent.futures import ThreadPoolExecutor
    seen = json.load(open(os.path.join(folder, "seen.json"))); T = os.path.join(folder, "tex"); F = [n + e for n in seen for e in ("_col", "_orm", "_nor")]; K = {f: 1 if f.endswith("_col") else 2 for f in F}; I = {f: Image.open(os.path.join(T, f + ".png")).convert("RGB") for f in F}
    def pack(f):
        im = I[f]; s = max(im.size[0] // K[f], 64); a = np.asarray(im.resize((s, s), Image.BOX) if K[f] > 1 else im, int); h = os.path.join(folder, f"hidden_{f[:-4]}.png"); st = 2 if f.endswith("_col") else 4
        if st == 2 and os.path.exists(h): st = np.where(np.asarray(Image.open(h).convert("L").resize((s, s), Image.NEAREST))[..., None] > 0, 4, 2)
        b = io.BytesIO(); Image.fromarray(np.clip((a + st // 2) // st * st, 0, 255).astype("u1")).save(b, "PNG", optimize=True); return b.getvalue()
    pts = lambda f: seen[f[:-4]]["sharp"] / K[f] / (1 if f.endswith("_col") else 2); full = lambda f: seen[f[:-4]]["want"]
    def price(f): p = pts(f); w = max(seen[f[:-4]]["picture"], .004) * (1 if f.endswith("_col") else .15); return w * (min(p, full(f)) - min(p / 2, full(f)) + .02) * (3 if p < 1.2 and f.endswith("_col") else 1) / len(D[f])
    with ThreadPoolExecutor(3) as E: D = dict(zip(F, E.map(pack, F)))
    while sum(map(len, D.values())) > most * 1e6 and (L := [f for f in F if len(D[f]) > 1e5]): f = min(L, key=price); K[f] *= 2; D[f] = pack(f)
    [open(os.path.join(T, f + ".png"), "wb").write(b) for f, b in D.items()]; print(f"PICTURES {sum(map(len, D.values())) / 1e6:.1f} MB; points of texture per pixel of the picture: " + ", ".join(f"{n} {pts(n + '_col'):.1f}" for n in seen)); low = [n for n in seen if seen[n]["picture"] > .05 and pts(n + "_col") < 1.2]; low and print("SOFT: under 1.2 the grain of the picture is lost on", *low)

def match(folder, cam, ref):
    """Roughness of each material: the one whose highlights lie where those of the picture lie, so that the rest between both is the most even."""
    J = Job(folder, cam, ref); own = values(folder, J.Z); w = (np.clip((J.edge1 - .8) / .8, 0, 1) * (J.ref.max(-1) < .97)).astype("f"); T, out = {}, {}
    for r in SHEENS:
        R = np.maximum(np.load(os.path.join(folder, f"sheen_{int(r * 100)}.npy")), 0); q = lum(np.log((J.ref + .004) / (R + .004))).astype("f"); q = even(q, w, J.n1, J.wall, 3., 1.)[..., 0]
        for i, m in enumerate(J.mats):
            k = (J.m1 == i) & (w > .5)
            if k.sum() > 300: v = q[k] - np.median(q[k]); T.setdefault(m, []).append(float(np.minimum(np.abs(v), 1.2).mean()))
    for m, e in T.items(): i = int(np.argmin(e)); x = np.log(SHEENS); r = x[i]; (0 < i < len(e) - 1) and (a := e[i - 1] + e[i + 1] - 2 * e[i]) > 1e-6 and (r := x[i] + (x[i + 1] - x[i - 1]) / 4 * (e[i - 1] - e[i + 1]) / a); q = float(np.clip(np.exp(r), .2, .9)); q = float(own[m][3]) if max(e) - min(e) < .1 else math.sqrt(q * float(own[m][3])) if i in (0, len(e) - 1) else q; out[m] = q; print(f"{m:8s} rough {own[m][3]:.2f} -> {out[m]:.2f}   uneven {' '.join(f'{v:.2f}' for v in e)}")
    json.dump(out, open(os.path.join(folder, "sheen.json"), "w"), indent=1)

def bands(a, m):
    """Detail of the picture a inside the mask m, by size: under 1 pixel, about 2, about 4."""
    from scipy.ndimage import gaussian_filter
    w = m.astype("f"); s = lambda r: gaussian_filter(np.where(m, a, 0), r) / np.maximum(gaussian_filter(w, r), 1e-3); b = [a, s(.7), s(1.4), s(2.8)]; return [b[i] - b[i + 1] for i in range(3)]

def grain(folder, cam, ref, picture=None):
    """Is the fine detail still there, material by material? strength: 1 = as much as in the picture. place: 1 = at the same places, 0 = noise. Written in lift/grain.json, read by gate P18. A mean colour never sees it: a cannon accepted at normal size had kept 43 % of the grain of its iron."""
    from PIL import Image
    J = Job(folder, cam, ref); f = picture or os.path.join(folder, "done.png"); A, B = [lum(np.log(v + .004)) for v in (J.ref, lin(np.asarray(Image.open(f).convert("RGB").resize(J.size), "f") / 255))]; ok = (J.edge1 > 3) & J.seen; out = {}
    for i, m in enumerate(J.mats):
        a = (J.m1 == i) & J.seen; k = ok & a
        if k.sum() < 900: continue
        X, Y = bands(A, a), bands(B, a); out[m] = dict(share=float(a.sum() / J.seen.sum()), strength=[float(y[k].std() / max(x[k].std(), 1e-6)) for x, y in zip(X, Y)], place=[float(np.corrcoef(x[k], y[k])[0, 1]) for x, y in zip(X, Y)])
    json.dump(dict(picture=os.path.basename(f), materials=out), open(os.path.join(folder, "grain_picture.json" if picture else "grain.json"), "w"), indent=1); w = sorted(out, key=lambda m: -out[m]["share"])
    print("GRAIN kept, finest first (1 = the picture; place 1 = at the same places)\n" + "\n".join(f"  {m:9s}{out[m]['share'] * 100:3.0f} % of the subject   strength {' '.join(f'{v:.2f}' for v in out[m]['strength'])}   place {' '.join(f'{v:.2f}' for v in out[m]['place'])}" for m in w[:8]))

def rest(folder, cam, ref, most=12.):
    """What the lamps still miss, per texel: for the scene only."""
    J = Job(folder, cam, ref); R = np.maximum(np.load(os.path.join(folder, "done.npy")).astype("f"), 0); eps = .0008; q = np.clip(np.log((J.ref + eps) / (R + eps)), -math.log(most), math.log(most)) * J.seen[..., None]; w = np.clip((J.edge1 - .3) / .6, .01, 1) * J.seen; calm = even(q, w, J.n1, J.wall, 6., 1.); t = np.where(J.paper, 0, np.where(J.out, np.clip((J.room - .9) / .7, 0, 1), 1)) * np.clip(lum(R) / .0015, .1, 1); q = even(q, w, J.n1, J.wall, .5, 1.) * t[..., None] + calm * (1 - t[..., None]); D = {}      # along the irons of a small opening, or in pure black, only the soft light: the rest is noise. Its middle is read on the picture
    from scipy.ndimage import distance_transform_edt
    old = dict(np.load(os.path.join(folder, "light.npz"))) if os.path.exists(os.path.join(folder, "light.npz")) else {}
    from PIL import Image
    for i, n in enumerate(J.names):
        N = max(256, Image.open(os.path.join(folder, "tex", n + "_col.png")).size[0]); x = J.texels(i, N); t = (x["seen"] * np.clip((x["face"] - .05) / .1, 0, 1))[:, None]; v = sample(q, x["uv"][:, 0], x["uv"][:, 1]) * t; B = np.zeros((N, N, 3), "f"); B[x["k"]] = v; idx = distance_transform_edt(~x["k"], return_distances=False, return_indices=True); B = np.exp(B[tuple(idx)]); D["layer_" + n] = (B * old["layer_" + n] if "layer_" + n in old else B).astype("f2")
    np.savez_compressed(os.path.join(folder, "light.npz"), **D); print("LIGHT left to the scene: half of the seen pixels within x%.2f, 90 %% within x%.2f" % tuple(np.exp(np.quantile(np.abs(lum(q))[J.seen], [.5, .9]))))

def everything(state, *steps):
    """Every step in one turn. The scene without its light layer is used to take, the layer is written back in scene.json at the end."""
    import glob, shutil, subprocess
    if not os.environ.get("CALM_TURN"): sys.exit(subprocess.run([sys.executable, os.path.join(HERE, "calm.py"), "--max", "900", "--", sys.executable, os.path.abspath(__file__), "all", state, *steps]).returncode)
    from PIL import Image
    os.chdir(os.path.dirname(os.path.abspath(state))); s = json.load(open(os.path.basename(state), encoding="utf8")); z = json.load(open(s["scene"], encoding="utf8")); z.pop("light_layer", None); bare = os.path.join(os.path.dirname(s["scene"]), "scene_plain.json"); json.dump(z, open(bare, "w", encoding="utf8"), indent=1); os.makedirs("lift", exist_ok=True); [json.dump(s.get(k, {}), open(f"lift/{k}.json", "w")) for k in ("printed", "finish")]; out = os.path.dirname(s["export"]["file"]) or "."
    exe = shutil.which("blender") or next(iter(sorted(glob.glob("C:/Program Files/Blender Foundation/*/blender.exe") + glob.glob("/Applications/Blender.app/Contents/MacOS/Blender"), reverse=True)), None) or sys.exit("Blender not found"); B = lambda file, script, *x: [exe, "-b", *([file] if file else ["--factory-startup"]), "--python-exit-code", "1", "-P", os.path.join(HERE, script), "--", *x]; P = lambda *x: [sys.executable, os.path.abspath(__file__), x[0], "lift", s["camera"], s["judge"]["image"], *x[1:]]
    C = dict(build=B(None, "kit.py", "build", s["sources"][0], out, "--plain"), unwrap=B(os.path.join(out, "plain.blend"), "lift.py", "unwrap", "lift", s["camera"]), plain=B(None, "scene.py", "lift/base.glb", s["camera"], bare, "lift/plain.png", "samples=4", "save=lift/lit.blend"), sheens=B("lift/lit.blend", "lift.py", "shoot", "lift/sheen", "sheens"), match=P("match"), flat=B("lift/lit.blend", "lift.py", "shoot", "lift/plain.npy", "flat"), take=P("take"), again=P("take", "again"), slim=P("slim"), lift=B("lift/lit.blend", "lift.py", "shoot", "lift/done.npy", "lift"), rest=P("rest"), grain=P("grain"))
    r = subprocess.run([sys.executable, os.path.join(HERE, "texture.py"), "auto", s["sources"][0]], capture_output=True, text=True, errors="replace"); print((r.stdout + r.stderr).strip()[-300:], flush=True); start = time.time()
    for n in steps or ("build", "unwrap", "plain", *(() if os.path.exists("lift/sheen.json") else ("sheens", "match")), "flat", "take", "lift", "again", "lift", "again", "slim", "lift", "grain", "rest"):
        if n == "rest" and os.path.exists("lift/light.npz"): os.remove("lift/light.npz")
        t = time.time(); r = subprocess.run(C[n], capture_output=True, text=True, errors="replace"); T = r.stdout + r.stderr; open(f"lift/{n}.log", "w", encoding="utf8").write(T); print(f"== {n} {time.time() - t:.0f} s", flush=True)
        if r.returncode: print(T[-2500:]); sys.exit(f"{n} failed")
        if n in ("match", "take", "slim", "rest", "grain"): print(T.strip()[-3500:], flush=True)
        if n in ("flat", "lift"): f = "plain" if n == "flat" else "done"; Image.fromarray((np.clip(srgb(np.clip(np.load(f"lift/{f}.npy"), 0, 1)), 0, 1) * 255 + .5).astype("u1")).save(f"lift/{f}.png")
        if n == "rest": z["light_layer"] = os.path.relpath("lift/light.npz", os.path.dirname(os.path.abspath(s["scene"]))).replace("\\", "/"); json.dump(z, open(s["scene"], "w", encoding="utf8"), indent=1)
    print(f"LIFT done in {time.time() - start:.0f} s: look at lift/matter.png and lift/done.png")

def test():
    I, B, _ = raster(np.array([[[1, 1], [9, 1], [1, 9.]]]), 10, 10); assert I[2, 2] == 0 and I[8, 8] == -1 and abs(B[2, 2].sum() - 1) < 1e-5; I, B, D = raster(np.array([[[0, 0], [10, 0], [0, 10.]], [[0, 0], [10, 0], [0, 10.]]]), 10, 10, np.array([[.5] * 3, [1.] * 3])); assert I[1, 1] == 1
    r = np.random.default_rng(0); H, W = 80, 120; tex = r.normal(0, .15, (H, W)); step = np.where(np.arange(W) < 60, 0, -1.2)[None] + np.linspace(0, .5, H)[:, None]; g = np.zeros((H, W, 1), "f"); g[:, 60:] = 3; low = even(tex + step, np.ones((H, W)), g, np.zeros((H, W)), 12, 1.)[..., 0]; assert np.corrcoef((tex + step - low).ravel(), tex.ravel())[0, 1] > .93, "a light edge stays in the matter"; assert np.abs((low - step)[:, 56:64]).mean() < .15
    A = np.tile(np.sin(np.arange(200) / 4)[None, :, None], (160, 1, 3)).astype("f"); K = np.zeros((160, 200), bool); K[:, :110] = True; B, ok = sew(A * K[..., None], K, ~K, K, block=36); assert ok and np.allclose(B[:, :110], A[:, :110]) and .5 < B[:, 120:].std() / A.std() < 1.3 and np.abs(B[:, 111:114, 0] - A[:, 111:114, 0]).mean() < .6
    assert np.allclose(sample(np.arange(12.).reshape(3, 4), np.array([1.5]), np.array([2.5]))[0], 9); assert np.allclose(srgb(lin(np.array([.2, .8]))), [.2, .8])
    n = np.random.default_rng(3).normal(0, .2, (90, 90)); k = np.ones((90, 90), bool); from scipy.ndimage import gaussian_filter; X, Y, N = bands(n, k), bands(gaussian_filter(n, .9), k), bands(np.random.default_rng(4).normal(0, .2, (90, 90)), k); assert Y[0].std() < .45 * X[0].std() and np.corrcoef(X[1].ravel(), Y[1].ravel())[0, 1] > .8 and abs(np.corrcoef(X[0].ravel(), N[0].ravel())[0, 1]) < .1, "blur and noise must show"
    g = np.full((60, 60, 3), .6, "f"); g[20:40, 20:40] = .1; q = paper(g); assert q[5, 5] and not q[30, 30] and not q[20, 30] and paper(np.random.default_rng(5).random((60, 60, 3)).astype("f")) is None; h = np.zeros((60, 60), int); h[10:20, 10:20] = 1; h[13:17, 13:17] = 0; q = holes(h); assert q[15, 15] and not q[40, 40] and not q[11, 11]
    r = np.random.default_rng(6); M = np.repeat(gaussian_filter(r.normal(0, 1, (120, 120)), 1.)[..., None], 3, -1); w = np.zeros((120, 120), int); w[50:64, 50:64] = 1; w[53:61, 53:61] = 0; o = holes(w); F_ = M.copy(); F_[o] = 0; G = borrow(F_, w, o, (w == 0) & ~o)[0]; k = G[0]; assert o.sum() == 64 and k[o].all() and k[51, 57] and .6 < G[1][o].std() / M[w == 0].std() < 1.5 and np.isfinite(G[1]).all(), "an opening gets the grain of the board"
    import tempfile; from PIL import Image
    with tempfile.TemporaryDirectory() as d:      # slim: the part whose pixels are seen stays the largest, all under the limit
        os.mkdir(d + "/tex"); r = np.random.default_rng(1); json.dump({n: dict(seen=a, picture=a, sharp=b, want=w) for n, a, b, w in (("Big", .3, 2.2, 1.9), ("Dot", .9, 1.9, 1.9), ("Back", 0., 1.8, .9))}, open(d + "/seen.json", "w")); assert side_of(1 / 1000, .2) == 2048 and side_of(1 / 1000, 0.) == 1024
        for n, k in dict(Big=512, Dot=64, Back=512).items(): [Image.fromarray(r.integers(0, 255, (k, k, 3), "uint8")).save(f"{d}/tex/{n}_{e}.png") for e in ("col", "orm", "nor")]
        slim(d, 1.3); z = {n: Image.open(f"{d}/tex/{n}_col.png").size[0] for n in ("Big", "Dot", "Back")}; assert z["Big"] > z["Back"] and z["Dot"] == 64 and sum(os.path.getsize(f"{d}/tex/{f}") for f in os.listdir(d + "/tex")) <= 1.3e6, z
    r = np.random.default_rng(2); g = np.exp(r.normal(0, .25, (4000, 1))); old = np.array([.35, .03, .03]); c = np.r_[old * g[:3800], np.array([.3, .3, .3]) * g[3800:]]; q = dyed(c, (.02, .08, .4), old); assert np.abs(q[3800:] - c[3800:]).max() < 1e-9 and np.corrcoef(lum(q[:3800]), g[:3800, 0])[0, 1] > .97 and np.abs(np.median(q[:3800], 0) - [.02, .08, .4]).max() < .03, "red paint turned blue, grey chips stay grey"
    g_ = np.full((80, 120, 3), -1., "f"); g_ += np.linspace(0, 1, 120)[None, :, None]; g_[40, 20:90] += .8; a_ = np.ones((80, 120), bool); q_ = quick(g_, a_, a_, np.array([-2., -2, -2]), 8); assert np.abs(q_[10, 20:100] + 2).max() < .06 and q_[40, 50, 0] > -1.4, "a scratch stays, a slow gradient goes"
    y_, x_ = np.mgrid[0:220, 0:320]; r = np.random.default_rng(9); w_ = np.repeat(gaussian_filter(r.normal(0, .5, (220, 320)), 1.)[..., None], 3, -1) - 1.5; d_ = np.abs(x_ - 160.) - 6; k_ = d_ > .8; s_ = np.where(x_ > 160, -.8, -.3)[..., None] * np.exp(-np.maximum(d_, 0) / 7)[..., None]; got = contact((w_ + s_).astype("f"), np.maximum(d_, 0), k_); assert np.abs((got - s_)[k_ & (d_ < 20)]).mean() < .06 and np.abs(contact(w_.astype("f"), np.maximum(d_, 0), k_)[k_]).mean() < .03, "a shadow on both sides of a strap, each its own"
    e = np.full((200, 300), 40.); e[:, 100:104] = 0; from scipy.ndimage import distance_transform_edt; e = distance_transform_edt(e > 0); assert e[clear(e)].min() > 10 and clear(np.minimum(e, 5.)).sum() > 200, "cut far from the irons, nearer when nothing else is left"
    print("lift.py OK")

if __name__ == "__main__":
    sys.path.insert(0, HERE)
    if "bpy" in sys.modules or "--" in sys.argv: a = sys.argv[sys.argv.index("--") + 1:]; {"unwrap": lambda: unwrap(*a[1:]), "shoot": lambda: shoot(a[1], a[2])}[a[0]]()
    elif len(sys.argv) < 2: test()
    else: {"take": take, "rest": rest, "match": match, "grain": grain, "slim": lambda f, *_: slim(f), "all": everything}[sys.argv[1]](*sys.argv[2:])
