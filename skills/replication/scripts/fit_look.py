"""Set the sizes of ONE part by looking: Blender renders the small zone where the part stands, compares it with the picture, moves every size a little, solves, again.
blender -b lit.blend --python-exit-code 1 -P fit_look.py -- part.py image.png out.json [rounds=6] [only=a,b,c] [start=old.json] [samples=12] [sheet=out.png] [scan=name:from:to:count;...] [grid=name=a,b;name=c,d]
part.py: BOX=(x0,y0,x1,y1) in pixels, SIZES={name:(value, step, low, high)}, REPLACES=("Wheel_FR",) prefixes taken out of the scene, build(P) fills kit.PARTS, materials(P) -> {name:{input:value}}, optional MASK(x,y)->weight.
A step should move an edge by about half a pixel. "detail": fine contrast of the render over that of the picture; under .85 the part looks blurred or flat beside the picture whatever the cost says: a shape or a material is missing, no size will bring it. sharp=2.5 is its weight. The lit scene comes from scene.py save=."""
import sys; sys.dont_write_bytecode = True
import sys, os, json, time, runpy; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.getcwd()]
import bpy, numpy as np, kit
a = sys.argv[sys.argv.index("--") + 1:]; part, image, out = a[:2] + [os.path.abspath(a[2])]; k = dict(v.split("=", 1) for v in a[3:]); D = runpy.run_path(part); S = bpy.context.scene; R = S.render
def load(p):
    i = bpy.data.images.load(os.path.abspath(p), check_existing=False); w, h = i.size; q = np.empty(w * h * i.channels, "f"); i.pixels.foreach_get(q); q = q.reshape(h, w, -1)[::-1, :, :3].copy(); bpy.data.images.remove(i); return q      # display values, not linear: both files are read the same way
ref = load(image); H, W = ref.shape[:2]; x0, y0, x1, y1 = D["BOX"]; ref = ref[y0:y1, x0:x1]
R.use_border = R.use_crop_to_border = True; R.border_min_x, R.border_max_x, R.border_min_y, R.border_max_y = x0 / W, x1 / W, 1 - y1 / H, 1 - y0 / H; R.use_persistent_data = True; S.cycles.samples = int(k.get("samples", 12)); S.cycles.seed = 1; S.cycles.use_animated_seed = False
for o in [o for o in S.objects if o.name.startswith(tuple(D["REPLACES"]))]: bpy.data.objects.remove(o)
OBJ = {}
def show(P):
    kit.PARTS.clear(); D["build"](P)
    for n, q in kit.PARTS.items():
        me = bpy.data.meshes.new(n); me.from_pydata(q["V"].tolist(), [], [tuple(map(int, f)) for f in q["F"]]); ms = sorted(set(q["M"])); [me.materials.append(bpy.data.materials[m]) for m in ms]; me.polygons.foreach_set("material_index", [ms.index(m) for m in q["M"]]); me.polygons.foreach_set("use_smooth", [True] * len(q["F"])); me.set_sharp_from_angle(angle=np.radians(q["soft"])); me.update()
        if n in OBJ: old = OBJ[n].data; OBJ[n].data = me; bpy.data.meshes.remove(old)
        else: OBJ[n] = bpy.data.objects.new("Fit_" + n, me); S.collection.objects.link(OBJ[n])
    for m, v in (D["materials"](P) if "materials" in D else {}).items():
        b = next(n for n in bpy.data.materials[m].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        for i, w in v.items(): b.inputs[i].default_value = (*w, 1) if hasattr(w, "__len__") else w
    R.filepath = out + ".tmp.png"; bpy.ops.render.render(write_still=True); return load(R.filepath)
def blur(I, s):
    r = int(3 * s + 1); g = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * s * s)); g /= g.sum(); P = np.pad(I, ((r, r), (r, r), (0, 0)), mode="edge"); P = sum(g[i] * P[i:i + I.shape[0]] for i in range(2 * r + 1)); return sum(g[i] * P[:, i:i + I.shape[1]] for i in range(2 * r + 1))
yy, xx = np.mgrid[y0:y1, x0:x1] + .5; WGT = np.ones(xx.shape) if "MASK" not in D else D["MASK"](xx, yy); tone = lambda I: np.sqrt(np.clip(I, 0, 1))
def crisp(I): t = tone(I).mean(-1, keepdims=True); d = t - blur(t, 2.5); return np.sqrt(blur(d * d, 2.5) + 1e-5)      # strength of the fine detail around each pixel, wherever exactly it falls
SHARP = float(k.get("sharp", 2.5)); CR = crisp(ref)      # without it a grey blur beats a sharp line one pixel off: the eye of a headlamp lost 40 % of its contrast while its score improved
def res(I): d = (tone(I) - tone(ref)) * WGT[..., None]; return np.concatenate([(blur(d, s) * w).ravel() for s, w in ((.7, 1.), (2., 1.6), (5., 2.5))] + [((crisp(I) - CR) * WGT[..., None] * SHARP).ravel()])
def detail(I): return float((crisp(I) * WGT[..., None]).sum() / (CR * WGT[..., None]).sum())
P = {n: v[0] for n, v in D["SIZES"].items()}; P.update({n: v for n, v in (json.load(open(k["start"])) if "start" in k else {}).items() if n in P}); names = k["only"].split(",") if "only" in k else list(P)
rob = lambda r: np.sum(np.sqrt(1 + (r / .06) ** 2) - 1) * .0072; I0 = show(P); r0 = res(I0); c0 = rob(r0); first = I0; lam = .3; t0 = time.time(); print("start", round(c0, 3), "detail", round(detail(I0), 2), flush=True)
for q in k.get("scan", "").split(";") if "scan" in k else []:      # name:from:to:count, for what turns or repeats (a wheel, the blocks of a tyre): a slope alone stops at the wrong tooth
    n, lo, hi, m = q.split(":"); T = [(rob(res(show({**P, n: float(v)}))), float(v)) for v in np.linspace(float(lo), float(hi), int(m))]; print("scan", n, [(round(c, 1), round(v, 3)) for c, v in T], flush=True)
    if min(T)[0] < c0: P[n] = min(T)[1]; I0 = show(P); r0 = res(I0); c0 = rob(r0)
if "look" in k:      # look=variants.json, a list of {size: value}: the picture, then every variant side by side, to choose by eye
    V = [ref] + [show({**P, **v}) for v in json.load(open(k["look"]))]; sh = np.concatenate(V, 1); i = bpy.data.images.new("sheet", sh.shape[1], sh.shape[0]); i.pixels.foreach_set(np.concatenate([sh, np.ones(sh.shape[:2] + (1,))], 2)[::-1].astype("f").ravel()); i.filepath_raw = out + ".png"; i.file_format = "PNG"; i.save(); os.remove(out + ".tmp.png"); sys.exit()
if "grid" in k:      # name=a,b,c;name=d,e : every combination, for sizes that only work together (where a part sits and how far it stands out)
    import itertools; L = [(q.split("=")[0], [float(v) for v in q.split("=")[1].split(",")]) for q in k["grid"].split(";")]; T = sorted(((rob(res(show({**P, **dict(zip([n for n, _ in L], v))}))), v) for v in itertools.product(*[v for _, v in L]))); print("grid", [n for n, _ in L], [(round(float(c), 1), v) for c, v in T[:7]], flush=True)
    if T[0][0] < c0: P.update(zip([n for n, _ in L], T[0][1])); I0 = show(P); r0 = res(I0); c0 = rob(r0)
for it in range(int(k.get("rounds", 6))):
    J = []
    for n in names: v, st, lo, hi = D["SIZES"][n]; s = st if P[n] + st <= hi else -st; J.append((res(show({**P, n: P[n] + s})) - r0) / np.sign(s))
    J = np.stack(J, 1); w = 1 / np.sqrt(1 + (r0 / .06) ** 2); A = (J * w[:, None]).T @ J; g = (J * w[:, None]).T @ r0; ok = False
    for tr in range(5):
        d = -np.linalg.solve(A + np.diag(np.diag(A) * lam + 1e-3 * np.trace(A) / len(A)), g); d = np.clip(d, -4, 4); Q = dict(P)
        for n, q in zip(names, d): v, st, lo, hi = D["SIZES"][n]; Q[n] = float(np.clip(P[n] + q * st, lo, hi))
        I = show(Q); r = res(I); c = rob(r)
        if c < c0: gain = 1 - c / c0; P, r0, c0, I0 = Q, r, c, I; lam = max(lam / 3, .01); ok = True; break
        lam *= 4
    print("round", it, "cost", round(c0, 3), "detail", round(detail(I0), 2), "s", round(time.time() - t0), flush=True); json.dump(P, open(out, "w"), indent=1)
    if not ok or gain < .004 or time.time() - t0 > float(k.get("stop", 1e9)): break
json.dump(P, open(out, "w"), indent=1); print("SIZES", {n: round(v, 5) for n, v in P.items()}); print("TRIANGLES", {n: sum(len(f) - 2 for f in q["F"]) for n, q in kit.PARTS.items()})
S.cycles.samples = 64; I0 = show(P); sh = np.concatenate([ref, first, I0, np.clip(.5 + (I0 - ref) * 2, 0, 1)], 1); i = bpy.data.images.new("sheet", sh.shape[1], sh.shape[0]); i.pixels.foreach_set(np.concatenate([sh, np.ones(sh.shape[:2] + (1,))], 2)[::-1].astype("f").ravel()); i.filepath_raw = os.path.abspath(k.get("sheet", out + ".png")); i.file_format = "PNG"; i.save(); os.remove(out + ".tmp.png")
