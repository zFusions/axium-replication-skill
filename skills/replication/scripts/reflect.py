"""Reflections in the right place without moving a vertex: the shading normals lean a little, smoothly, until every reflection falls where the picture has it.
blender -b lit.blend --python-exit-code 1 -P reflect.py -- fit image.png lean.npz mats=paint,white box=x0,y0,x1,y1 [local=1] [step=8] [rounds=6] [samples=16] [soft=.02] [stop=seconds]
blender -b --factory-startup --python-exit-code 1 -P reflect.py -- apply in.glb lean.npz out.glb
The lit scene comes from scene.py save=. Outline, budget and materials do not change. local=1: a finer patch on top of a first pass already applied to the file, step 4 or 5. Run it last: once the shapes, the light and the materials are right, never to hide a wrong shape."""
import sys; sys.dont_write_bytecode = True
import sys, os, time; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.getcwd()]
import bpy, numpy as np, kit
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; mode, src, npz = a[0], a[1], os.path.abspath(a[2]); k = dict(v.split("=", 1) for v in a[3:] if "=" in v); S = bpy.context.scene
def load(p):
    i = bpy.data.images.load(os.path.abspath(p), check_existing=False); w, h = i.size; q = np.empty(w * h * i.channels, "f"); i.pixels.foreach_get(q); q = q.reshape(h, w, -1)[::-1, :, :3].copy(); bpy.data.images.remove(i); return q
def bilinear(shape, x, y):      # weights of the four cells around each point
    h, w = shape; x, y = np.clip(x, 0, w - 1.001), np.clip(y, 0, h - 1.001); i, j = y.astype(int), x.astype(int); fy, fx = y - i, x - j
    return np.stack([i * w + j, i * w + j + 1, (i + 1) * w + j, (i + 1) * w + j + 1]), np.stack([(1 - fy) * (1 - fx), (1 - fy) * fx, fy * (1 - fx), fy * fx])
def edge(sh, x, y, local):      # a local patch fades out over its last three cells, the rest of the body keeps what it had
    if not local: return 1.
    h, w = sh; return np.clip(np.minimum(np.minimum(x, w - 2 - x), np.minimum(y, h - 2 - y)) / 3, 0, 1)[:, None]
class Leaning:
    """Every surface of the chosen materials, its own normals, and where each corner falls in the picture."""
    def __init__(s, mats, box, step, local=False):
        R = kit.C["R"]; s.right, s.up = R[0], -R[1]; s.box, s.step, s.local, s.base = box, step, local, {}; s.M = []
        for o in [o for o in bpy.context.scene.objects if o.type == "MESH" and any(m and m.name.split(".")[0] in mats for m in o.data.materials)]:
            me = o.data; W = np.array(o.matrix_world); nl = len(me.loops); n = np.empty(nl * 3, "f"); me.corner_normals.foreach_get("vector", n); n = n.reshape(-1, 3) @ W[:3, :3].T; n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9; v = np.empty(len(me.vertices) * 3, "f"); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3) @ W[:3, :3].T + W[:3, 3]
            li = np.empty(nl, int); me.loops.foreach_get("vertex_index", li); mi = np.empty(len(me.polygons), int); me.polygons.foreach_get("material_index", mi); tot = np.empty(len(me.polygons), int); me.polygons.foreach_get("loop_total", tot); ok = np.array([bool(m) and m.name.split(".")[0] in mats for m in me.materials]); on = np.repeat(ok[mi], tot); p = v[li]; q = kit.see(p)[0]; view = kit.C["eye"] - p; view /= np.linalg.norm(view, axis=1, keepdims=True); f = np.clip((n * view).sum(1) / .12, 0, 1) * on
            A = me.color_attributes[0] if len(me.color_attributes) else None; s.base[o.name] = None      # an earlier tint is kept underneath
            if A: A.name = "Tint"; c = np.empty(nl * 4, "f"); A.data.foreach_get("color", c); s.base[o.name] = c.reshape(-1, 4)
            s.M.append((o, n, q, f, np.linalg.inv(W[:3, :3]).T.T))
    def set(s, L, extra=(0, 0)):
        x0, y0 = s.box[:2]
        for o, n, q, f, inv in s.M:
            i, w = bilinear(L.shape[:2], (q[:, 0] - x0) / s.step, (q[:, 1] - y0) / s.step); t = ((L.reshape(-1, 2)[i] * w[..., None]).sum(0) + extra) * edge(L.shape[:2], (q[:, 0] - x0) / s.step, (q[:, 1] - y0) / s.step, s.local); m = n + (f * t[:, 0])[:, None] * s.right + (f * t[:, 1])[:, None] * s.up; m /= np.linalg.norm(m, axis=1, keepdims=True); m = m @ np.array(o.matrix_world)[:3, :3]; m /= np.linalg.norm(m, axis=1, keepdims=True); o.data.normals_split_custom_set(m.tolist()); o.data.update()
    def paint(s, T):      # a light tint of the base colour, stored on the corners: colour = base * tint, tint = exp(T) / room
        x0, y0 = s.box[:2]
        for o, n, q, f, inv in s.M:
            i, w = bilinear(T.shape[:2], (q[:, 0] - x0) / s.step, (q[:, 1] - y0) / s.step); t = (T.reshape(-1, 3)[i] * w[..., None]).sum(0) * f[:, None] * edge(T.shape[:2], (q[:, 0] - x0) / s.step, (q[:, 1] - y0) / s.step, s.local); me = o.data; mi = np.empty(len(me.polygons), int); me.polygons.foreach_get("material_index", mi); tot = np.empty(len(me.polygons), int); me.polygons.foreach_get("loop_total", tot)
            room = np.array([ROOM.get(m.name, 1.) if m else 1. for m in me.materials])[np.repeat(mi, tot)]; c = np.ones((len(q), 4), "f"); c[:, :3] = np.clip(np.exp(t) / room[:, None], 0, 1); A = me.color_attributes.get("Tint"); B_ = s.base[o.name]
            if B_ is not None: c[:, :3] = np.clip(np.exp(t) * B_[:, :3], 0, 1)      # on top of an earlier tint
            A = A or me.color_attributes.new("Tint", "FLOAT_COLOR", "CORNER"); A.data.foreach_set("color", c.ravel()); me.color_attributes.active_color = A; me.update()
ROOM = {}
def wire(G, names):      # every material on these meshes reads the tint; only the chosen ones get room to become lighter
    for m in {m for o, *_ in G.M for m in o.data.materials if m}:
        t = m.node_tree; b = next(x for x in t.nodes if x.type == "BSDF_PRINCIPLED"); c = np.array(b.inputs["Base Color"].default_value); room = 1.
        if any(x.type in ("VERTEX_COLOR", "ATTRIBUTE") for x in t.nodes): ROOM[m.name] = 1.; continue
        room = float(min(1.6, 1 / max(c[:3].max(), 1e-6))) if m.name.split(".")[0] in names and not any(G.base[o.name] is not None and m.name in o.data.materials for o, *_ in G.M) else 1.; ROOM[m.name] = m["room"] = room; a_ = t.nodes.new("ShaderNodeVertexColor"); a_.layer_name = "Tint"; x = t.nodes.new("ShaderNodeMix"); x.name = "Tint_mix"; x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = 1; x.inputs[7].default_value = (*(c[:3] * room), 1); t.links.new(a_.outputs[0], x.inputs[6]); t.links.new(x.outputs[2], b.inputs["Base Color"])
if mode == "apply":
    Z = np.load(npz, allow_pickle=True); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.path.abspath(src)); bpy.context.view_layer.update(); kit.use(str(Z["camera"])); G = Leaning(str(Z["mats"]).split(","), tuple(Z["box"]), float(Z["step"]), "local" in Z and bool(Z["local"])); G.set(Z["lean"])
    if "tint" in Z: wire(G, str(Z["mats"]).split(",")); G.paint(Z["tint"])
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(a[3]), export_format="GLB", export_animations=False, export_vertex_color="MATERIAL"); print("LEAN applied to", len(G.M), "parts, up to %.1f degrees" % np.degrees(np.abs(Z["lean"]).max())); sys.exit()
kit.use(k.get("camera", "camera.json"), image=src); BOX = tuple(int(v) for v in k["box"].split(",")); st = float(k.get("step", 8)); mats = k["mats"].split(","); x0, y0, x1, y1 = BOX; ref = load(src); H, W = ref.shape[:2]; ref = ref[y0:y1, x0:x1]; R = S.render
R.use_border = R.use_crop_to_border = True; R.border_min_x, R.border_max_x, R.border_min_y, R.border_max_y = x0 / W + 1e-5, x1 / W + 1e-5, 1 - y1 / H + 1e-5, 1 - y0 / H + 1e-5; R.use_persistent_data = True; S.cycles.samples = int(k.get("samples", 16)); S.cycles.seed = 1; S.cycles.use_animated_seed = False
def show(): R.filepath = npz + ".tmp.png"; bpy.ops.render.render(write_still=True); return load(R.filepath)
def blur(I, s):
    r = int(3 * s + 1); g = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * s * s)); g /= g.sum(); P = np.pad(I, ((r, r), (r, r), (0, 0)), mode="edge"); P = sum(g[i] * P[i:i + I.shape[0]] for i in range(2 * r + 1)); return sum(g[i] * P[:, i:i + I.shape[1]] for i in range(2 * r + 1))
# which pixels show the chosen materials, two pixels inside the edges
dg = bpy.context.evaluated_depsgraph_get(); VV, FF, KK, n0 = [], [], [], 0
for o in [o for o in S.objects if o.type == "MESH" and not o.hide_render]:
    me = o.data; me.calc_loop_triangles(); v = np.empty(len(me.vertices) * 3, "f"); me.vertices.foreach_get("co", v); M4 = np.array(o.matrix_world); v = v.reshape(-1, 3) @ M4[:3, :3].T + M4[:3, 3]; t = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get("vertices", t); mi = np.empty(len(me.loop_triangles), int); me.loop_triangles.foreach_get("material_index", mi); ok = np.array([bool(m) and m.name.split(".")[0] in mats for m in me.materials] or [False]); VV.append(v); FF.append(t.reshape(-1, 3) + n0); KK.append(ok[np.minimum(mi, len(ok) - 1)]); n0 += len(v)
V, F, K_ = np.concatenate(VV), np.concatenate(FF), np.concatenate(KK); s_, d_ = kit.see(V); T = kit.first(s_ - .5, d_, F, W, H)[1][y0:y1, x0:x1]; mask = ((T >= 0) & K_[T]).astype(float)[..., None]; mask = np.clip((blur(mask, 1.2) - .9) / .1, 0, 1)
print("pixels", int(mask.sum()), flush=True); G = Leaning(mats, BOX, st, "local" in k); gh, gw = int((y1 - y0) / st) + 2, int((x1 - x0) / st) + 2; L = np.load(npz, allow_pickle=True)["lean"] if os.path.exists(npz) and "new" not in k else np.zeros((gh, gw, 2)); yy, xx = np.mgrid[y0:y1, x0:x1] + .5; I_, W_ = bilinear((gh, gw), ((xx - x0) / st).ravel(), ((yy - y0) / st).ravel()); tone = lambda I: np.sqrt(np.clip(I, 0, 1)); mu = float(k.get("soft", .02))
def dif(g): return np.concatenate([np.diff(g, axis=0).reshape(-1, 2), np.diff(g, axis=1).reshape(-1, 2)])
def difT(q): m = (gh - 1) * gw; u, v = q[:m].reshape(gh - 1, gw, 2), q[m:].reshape(gh, gw - 1, 2); o = np.zeros((gh, gw, 2)); o[1:] += u; o[:-1] -= u; o[:, 1:] += v; o[:, :-1] -= v; return o
T = np.load(npz, allow_pickle=True)["tint"] if os.path.exists(npz) and "new" not in k and "tint" in np.load(npz, allow_pickle=True) else np.zeros((gh, gw, 3)); wire(G, mats); G.paint(T)
t0 = time.time(); G.set(L); now = show(); first = now; SIG = [6, 4, 3, 2, 2, 1.5, 1.5, 1.2]
def cost(I, s): d = blur((tone(I) - tone(ref)) * mask, s); return float(np.sum(np.sqrt(1 + (d / .05) ** 2) - 1))
for it in range(int(k.get("rounds", 6))):
    s = SIG[min(it, len(SIG) - 1)]; dl = .008 + .004 * s; c0 = cost(now, s) ; G.set(L, (dl, 0)); a1 = show(); G.set(L, (0, dl)); b1 = show(); r = blur((tone(now) - tone(ref)) * mask, s); J = [blur((tone(q) - tone(now)) * mask, s) / dl for q in (a1, b1)]; w = 1 / np.sqrt(1 + (r / .05) ** 2); Aaa, Abb, Aab = [(w * p * q).sum(2).ravel() for p, q in ((J[0], J[0]), (J[1], J[1]), (J[0], J[1]))]; ga, gb = [-(w * p * r).sum(2).ravel() for p in J]
    up = lambda g: (g.reshape(-1, 2)[I_] * W_[..., None]).sum(0); dn = lambda u, v: np.stack([np.bincount(I_.ravel(), (W_ * q).ravel(), gh * gw) for q in (u, v)], 1).reshape(gh, gw, 2); sc = float(np.mean(Aaa + Abb)) * st * st; m1 = mu * sc * 60; m0 = mu * sc * .4
    def op(g): u = up(g); return dn(Aaa * u[:, 0] + Aab * u[:, 1], Aab * u[:, 0] + Abb * u[:, 1]) + m1 * difT(dif(g)) + m0 * g
    b = dn(ga, gb) - m1 * difT(dif(L)); x = np.zeros_like(L); q = b.copy(); p = q.copy(); rr = (q * q).sum()
    for _ in range(150):
        Ap = op(p); al = rr / ((p * Ap).sum() + 1e-30); x += al * p; q -= al * Ap; r2 = (q * q).sum()
        if r2 < 1e-6 * (b * b).sum(): break
        p = q + p * r2 / rr; rr = r2
    x *= np.minimum(1, .09 / (np.abs(x).max(2, keepdims=True) + 1e-9)); ok = False
    for f in (1., .5, .25):
        G.set(L + f * x); I = show(); c = cost(I, s)
        if c < c0: L = L + f * x; now = I; ok = True; break
    if "notint" not in k:
        c1 = cost(now, s); G.paint(T + .15); I = show(); Jt = (tone(I) - tone(now)) * mask / .15; r = (tone(now) - tone(ref)) * mask; wt = 1 / np.sqrt(1 + (blur(r, 2) / .04) ** 2); wide = [30, 22, 16, 12, 12, 9, 9, 8][min(it, 7)]; t = -blur(wt * Jt * r, wide) / (blur(wt * Jt * Jt, wide) + 2e-4); gy, gx = np.clip(np.arange(gh) * int(st), 0, t.shape[0] - 1), np.clip(np.arange(gw) * int(st), 0, t.shape[1] - 1); t = t[gy][:, gx]
        for f in (1., .5):
            N = np.clip(T + f * t, -.7, .47); G.paint(N); I = show(); c = cost(I, s)
            if c < c1: T = N; now = I; break
        else: G.paint(T)
    print(f"round {it} blur {s} cost {c0:.1f} -> {c:.1f} step {f} lean max {np.degrees(np.abs(L).max()):.1f} deg, s {time.time() - t0:.0f}", flush=True); np.savez(npz, lean=L, tint=T, local="local" in k, box=np.array(BOX), step=st, mats=",".join(mats), camera=os.path.abspath(k.get("camera", "camera.json")))
    if time.time() - t0 > float(k.get("stop", 1e9)): break
S.cycles.samples = 48; G.set(L); G.paint(T); now = show(); sh = np.concatenate([ref, first, now, np.clip(.5 + (now - ref) * 2, 0, 1)], 0); i = bpy.data.images.new("sheet", sh.shape[1], sh.shape[0]); i.pixels.foreach_set(np.concatenate([sh, np.ones(sh.shape[:2] + (1,))], 2)[::-1].astype("f").ravel()); i.filepath_raw = npz + ".png"; i.file_format = "PNG"; i.save(); os.remove(npz + ".tmp.png"); print("LEAN", npz)
