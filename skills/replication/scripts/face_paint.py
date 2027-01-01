"""The light layer: the shade of the reference, one smooth factor per visible face, kept APART from the model. Never copies pixels, so outlines and base colours stay those of the model.
round.py --layer runs it twice. out.npz: writes the layer only (kit.py save_layer), the model keeps its clean colours, `glb=` names the export it belongs to, `ignore=` a mask, white where something hides the subject (a title, a hand): nothing is read there. out.blend, old way, burns the light into the atlas: shadows then stay on the parts once taken apart, and count twice in a game. Refused by the person.
blender -b model.blend --python-exit-code 1 -P face_paint.py -- camera.json reference.png bare.png lit.png atlas-image-name out.blend [skip-prefix ...]
bare: render without glow from the solved camera. lit: the same with glow and effects (give bare twice if there is none); the light they add is removed from the reference before measuring.
Run after the light solve, twice (render again in between): the second pass corrects the first. Faces the reference does not show do not change, except the rims of a painted face, which take its brightness. A face ends at edges marked sharp.
Keep the unpainted atlas too: the painted one holds the shadows of ONE light and is right for that picture only.
Lessons in the code: a face seen for less than a quarter gets one even tone, else a cape keeps the stains of the arms in front once taken apart (demon: gap 4.3 against 4.2 of 255, nobody sees it; at 55 % the wing behind the axe went brown); hue may slide a little, only brightness is measured (else gold turns green); a channel over 1 divides all three (else yellow spots); edge pixels do not count when the face has better ones (else painted saw teeth); gaps of the atlas are filled (else black lines from far)."""
import sys; sys.dont_write_bytecode = True
import json, os, sys, time
import bpy, numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from camera import project

def bleed(a, m, n=24):
    """Extend the colours of the atlas into the gaps around the islands."""
    a = np.where(m[..., None], a, 0).astype("f"); m = m.astype("f")
    for _ in range(n):
        s = sum(np.roll(a, d, x) for x in (0, 1) for d in (-1, 1)); q = sum(np.roll(m, d, x) for x in (0, 1) for d in (-1, 1)); z = (m == 0) & (q > 0); a[z] = s[z] / q[z][:, None]; m[z] = 1
    a[m == 0] = a[m > 0].mean(0); return a

args = sys.argv[sys.argv.index("--") + 1:]; camp, refp, bare, lit = [os.path.abspath(p) for p in args[:4]]; atlas, out, skip = args[4], os.path.abspath(args[5]), [p for p in args[6:] if not p.startswith(("glb=", "ignore="))]; ign = next((os.path.abspath(p[7:]) for p in args if p.startswith("ignore=")), None); t0 = time.time(); cam = json.load(open(camp)); W_, H_ = cam["size"]
if atlas not in bpy.data.images: sys.exit(f"no image {atlas}: {[i.name for i in bpy.data.images]}")
def image(p):
    i = bpy.data.images.load(p, check_existing=False); i.colorspace_settings.name = "Non-Color"; w, h = i.size; a = np.empty(w * h * 4, "f"); i.pixels.foreach_get(a); bpy.data.images.remove(i); a = a.reshape(h, w, 4)[::-1, :, :3]
    L = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); k = w // W_
    if w % W_ or h != H_ * k: sys.exit(f"{p}: {w} x {h} is not a whole multiple of {W_} x {H_}")
    return L.reshape(H_, k, W_, k, 3).mean((1, 3))
cap, ren, fx = image(refp), image(bare), image(lit); NPZ = out.endswith(".npz"); HALO = np.zeros((H_, W_)); halo = os.path.splitext(lit)[0] + "_glow.npz"
if lit != bare and os.path.exists(halo):      # the halo of scene.py lies OVER the picture: taken off, not subtracted, or the skin around lit eyes turns orange twice
    z = np.load(halo); k = z["alpha"].shape[0] // H_; HALO = z["alpha"].astype(float).reshape(H_, k, W_, k).mean((1, 3)); q = np.where(HALO < .9, HALO, 0)[..., None]; tint = z["tint"] if "tint" in z.files else np.zeros(3); cap, fx = [np.clip((i - q * z["color"]) / (1 - q + q * tint), 0, 1) for i in (cap, fx)]
lum = fx - ren      # light added by the other effects
obs = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and o.data.uv_layers and not any(o.name.startswith(p) for p in skip)]
for o in obs:
    if any(len(p.vertices) > 3 for p in o.data.polygons): sys.exit(f"{o.name}: triangulate first")
V, T, U, G, NEXT = [], [], [], [], []; nv = ng = 0
for o in obs:
    me = o.data; m = o.matrix_world; V += [m @ v.co for v in me.vertices]; uv = me.uv_layers[0].data; parent = list(range(len(me.polygons)))
    def r(i):
        while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
        return i
    vu = {}
    for p in me.polygons:
        for e in p.edge_keys:
            if e in vu: vu[e].append(p.index)
            else: vu[e] = [p.index]
    for e in me.edges:      # two triangles share a face when their edge is not sharp
        q = vu.get(e.key, [])
        if len(q) == 2 and not e.use_edge_sharp: parent[r(q[0])] = r(q[1])
    num = {}
    for p in me.polygons: T.append([nv + i for i in p.vertices]); U.append([tuple(uv[l].uv) for l in p.loop_indices]); G.append(ng + num.setdefault(r(p.index), len(num)))
    NEXT += [(ng + num[r(q[0])], ng + num[r(q[1])]) for q in vu.values() if len(q) == 2 and r(q[0]) != r(q[1])]
    nv += len(me.vertices); ng += len(num)
T, U, G = np.array(T), np.array(U), np.array(G); P3 = np.array(V)
# smooth shapes: a face number that bends. Neighbours that go on without a crease are painted as one, and what the picture does not show takes its tone from its neighbours in 3D. Else: saw teeth and patches on the sides of a helmet
own = np.repeat(np.arange(len(obs)), [len(o.data.vertices) for o in obs]); PO = np.unique(np.c_[own, np.round(P3 / max(np.ptp(P3, 0).max(), 1e-9) * 1e5)], axis=0, return_inverse=True)[1].ravel()
Nt = np.cross(P3[T[:, 1]] - P3[T[:, 0]], P3[T[:, 2]] - P3[T[:, 0]]); mg = np.zeros((ng, 3)); np.add.at(mg, G, Nt); Nt /= np.linalg.norm(Nt, axis=1, keepdims=True) + 1e-12; mg /= np.linalg.norm(mg, axis=1, keepdims=True) + 1e-12; low = np.ones(ng); np.minimum.at(low, G, (Nt * mg[G]).sum(1)); soft = low < .994; lab = list(range(ng)); ed = {}
def top_(i):
    while lab[i] != i: lab[i] = lab[lab[i]]; i = lab[i]
    return i
cg = np.bincount(G, minlength=ng)      # a hard edge between two faces of more than a quad was wanted: the lit rim of a helmet melted into its front
for t in np.flatnonzero(soft[G]):
    k = PO[T[t]]
    for j in range(3): ed.setdefault((min(k[j], k[j - 1]), max(k[j], k[j - 1])), []).append(t)
for q in ed.values():
    if len(q) == 2 and Nt[q[0]] @ Nt[q[1]] > .94 and (G[q[0]] == G[q[1]] or min(cg[G[q[0]]], cg[G[q[1]]]) <= 2): lab[top_(G[q[0]])] = top_(G[q[1]])
lab = np.array([top_(i) for i in range(ng)]); G = lab[G]; NEXT = [(a, b) for a, b in ((int(lab[a]), int(lab[b])) for a, b in NEXT) if a != b]; soft = np.isin(np.arange(ng), lab[soft])
tree = BVHTree.FromPolygons(V, T.tolist())
eye = Vector(cam["eye"]); RT = np.array(cam["R"]).T; ID = np.full((H_, W_), -1); TI = ID.copy()
def ray(x, v): return Vector(RT @ [(x + .5 - cam["center"][0]) / cam["focal_px"], (v + .5 - cam["center"][1]) / cam["focal_px"], 1.])
for v in range(H_):
    for x in range(W_):
        q = tree.ray_cast(eye, ray(x, v))
        if q[2] is not None: ID[v, x] = G[q[2]]; TI[v, x] = q[2]
print("faces seen", len(np.unique(ID)) - 1, "of", ng, round(time.time() - t0, 1), "s")
pure = np.ones(ID.shape, bool)      # all eight neighbours belong to the same face
for dy in (-1, 0, 1):
    for dx in (-1, 0, 1): pure &= np.roll(ID, (dy, dx), (0, 1)) == ID
obsv = np.clip(cap - np.clip(lum, 0, None), 0, 1); lr = np.log(np.clip(obsv, .004, 1) / np.clip(ren, .004, 1)); y_ = lambda a: np.log(np.clip(a @ [.2126, .7152, .0722], .004, 1)); ly = np.clip(y_(obsv) - y_(ren), np.log(.2), np.log(2.4))[..., None]; n_ = np.clip(1.5 - obsv.max(-1, keepdims=True) / .03, 0, 1); h_ = np.clip(HALO / .08, 0, 1)[..., None]; w_ = np.clip((cap.min(-1, keepdims=True) - .55) / .3, 0, 1); g_ = np.clip(ly, 0, 1); lr = ly + np.clip(lr - ly, np.array([-.10, -.06, -.40]) - n_ * [.6, 0, .2] - h_ * [.1, .8, 2.] - w_ * [1., .6, 0] - g_ * [.2, 0, 0], np.array([.10, .06, .40]) + n_ * [0, .3, .2] + h_ * [.5, .3, .2] + w_ * [.4, 1., 2.] + g_ * [0, .35, .35])      # brightness is measured, hue may only slide a little; near black it may lose its red, or a hollow in a red cloth turns burgundy; beside a lit part the light has a colour, the sockets of burning eyes are orange; a burnt pixel is white whatever the colour of the thing: a horn turned pink; a highlight is paler than the thing it lies on
pure2 = pure.copy()
for dy in (-1, 0, 1):
    for dx in (-1, 0, 1): pure2 &= np.roll(pure, (dy, dx), (0, 1))
weight = np.where(ID >= 0, np.where(pure2, 1., np.where(pure, .5, .02)), 0) * np.exp(-(np.clip(lum, 0, None).max(-1) / .10) ** 2) * (1 - HALO) ** 2 * (NPZ | (cap.max(-1) < .995))      # white pixels ask for at least that much light, and a layer may give it: a burnt horn stayed grey
if ign: weight[image(ign).max(-1) > .3] = 0      # the rim of a boot, spread under a title by clean(), lit the whole hidden foot
lu = lambda a: np.clip(a @ [.2126, .7152, .0722], .004, 1); top3 = np.max([np.roll(lu(obsv), (i, j), (0, 1)) for i in (-1, 0, 1) for j in (-1, 0, 1)], 0); ROOF = np.clip(np.log(top3 / lu(ren)), -1.6, 3)      # no pixel around is this bright in the picture: how much a face of one or two pixels must lose at least, else thin plates and tops of arms keep a white line
KER = {}
def ker(n, s):
    """Blur of one axis as a matrix, zero outside: the same numbers as a convolution, many times faster on small faces."""
    if (n, s) not in KER: r = int(3 * s) + 1; d = np.arange(n)[:, None] - np.arange(n); KER[n, s] = np.exp(-(d / s) ** 2 / 2) * (abs(d) <= r) / np.exp(-(np.arange(-r, r + 1) / s) ** 2 / 2).sum()
    return KER[n, s]
def blur(a, s): return ker(a.shape[0], s) @ a @ ker(a.shape[1], s)
def taken(N):
    """Texels covered by a triangle of the atlas."""
    m = np.zeros((N, N), bool)
    for q in U * N - .5:
        x0, y0 = np.maximum(np.floor(q.min(0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(q.max(0)).astype(int) + 1, N); X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1)); d = (q[1, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (q[1, 1] - q[0, 1])
        if abs(d) < 1e-9: continue
        b = ((X - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (Y - q[0, 1])) / d; c = ((q[1, 0] - q[0, 0]) * (Y - q[0, 1]) - (X - q[0, 0]) * (q[1, 1] - q[0, 1])) / d; m[y0:y1, x0:x1] |= np.minimum(np.minimum(b, c), 1 - b - c) > -.02
    return m
CQ, pro = project(cam, P3); q = CQ[T]; ar = np.abs((q[:, 1, 0] - q[:, 0, 0]) * (q[:, 2, 1] - q[:, 0, 1]) - (q[:, 2, 0] - q[:, 0, 0]) * (q[:, 1, 1] - q[:, 0, 1])) / 2; whole = np.bincount(G, ar, minlength=G.max() + 1)      # screen size of each face, hidden part included
field, EVEN = {}, []
DECL = set()      # colours that kit.py LIGHT already gave to the light (a crease, a lit edge): the builder has read them, a line one pixel wide cannot be measured again
if NPZ and os.path.exists(out): z = np.load(out)["start"].astype("f"); at_ = np.clip((U.mean(1) * len(z)).astype(int), 0, len(z) - 1); k = abs(np.log(np.clip(z[at_[:, 1], at_[:, 0]], .01, None))).max(-1) > .05; own_a = np.bincount(G, ar, ng); DECL = {int(g) for g in np.flatnonzero(np.bincount(G, ar * k, ng) > .5 * np.maximum(own_a, 1e-9)) if ((ID == g) & pure2).sum() < 12}
look = np.array(eye) - P3[T].mean(1); look /= np.linalg.norm(look, axis=1, keepdims=True) + 1e-12; ar_ = np.linalg.norm(np.cross(P3[T[:, 1]] - P3[T[:, 0]], P3[T[:, 2]] - P3[T[:, 0]]), axis=1); SLOPE = np.bincount(G, ar_ * (Nt * look).sum(1), ng) / np.maximum(np.bincount(G, ar_, ng), 1e-12)      # how much a face looks at the camera
for g in np.unique(ID[ID >= 0]):
    if g in DECL: continue
    ys, xs = np.where(ID == g); y0, y1, x0, x1 = max(ys.min() - 3, 0), ys.max() + 4, max(xs.min() - 3, 0), xs.max() + 4; w = weight[y0:y1, x0:x1] * (ID[y0:y1, x0:x1] == g); w = np.where(w < .021, 0, w) if (w > .2).sum() > 6 else w; tot = w.sum()
    own_ = ID[y0:y1, x0:x1] == g; o_ = obsv[y0:y1, x0:x1]; c_ = lambda z, s: np.dstack([blur(z * o_[..., k], s) for k in range(3)]) / (blur(z, s) + 1e-6)[..., None]; i_, e_ = own_ & pure2[y0:y1, x0:x1], ~own_
    if i_.sum() > 6: near_ = (abs(o_ - c_(i_.astype(float), 2.)).sum(-1) > abs(o_ - c_(e_.astype(float), 1.5)).sum(-1)) & ~i_; w = np.where(near_, 0, w); tot = w.sum()      # a border pixel closer to the colour of the neighbour than to its own face is the neighbour, one pixel off: bright red spots on a cape beside grey boots
    roof = float(np.median(ROOF[ys, xs]))
    if tot < .15:
        if roof < -.05: field[g] = (y0, x0, np.full((y1 - y0, x1 - x0, 3), roof, "f"))
        continue
    l = lr[y0:y1, x0:x1]; p2 = pure2[y0:y1, x0:x1] & (ID[y0:y1, x0:x1] == g); hue = l - ly[y0:y1, x0:x1]; l = np.where(p2[..., None], l, ly[y0:y1, x0:x1] + (np.median(hue[p2], 0) if p2.sum() >= 4 else np.clip(hue, *[s * (.1 + .3 * h_ + .6 * w_)[y0:y1, x0:x1] for s in (-1, 1)])))      # the edge of a face holds the colour of its neighbour: brightness is read there, never hue (a violet line ran along a belt)
    med = np.array([np.average(np.clip(l[..., k], *np.quantile(l[w > 0][:, k], [.15, .85])), weights=w) for k in range(3)])
    num, den = np.zeros(l.shape), np.full(w.shape, .004)
    part = len(ys) / max(whole[g], 1) if whole[g] > 150 and not soft[g] else 1.      # share of the face that the picture shows
    # half hidden: its shade only, not the spots of what stands in front
    for s, f in ((1.3, 1), (4, .12), (12, .03)) if part >= .5 else ((6, 1), (14, .1)): s = s * (1 if (w > .4).sum() > 14 else 8); den += f * blur(w, s); num += f * np.dstack([blur(w * (l[..., k] - med[k]), s) for k in range(3)])
    thin = (w > .2).sum() <= 6; own_px = (ID[y0:y1, x0:x1] == g) & (w > 0); read = float(np.median(ly[y0:y1, x0:x1][own_px])) if own_px.sum() > 2 else 0.; low = max(min(read, roof, -.4), -1.6) if thin else -9; high = min(.4 if SLOPE[g] > .25 else 0., max(roof, -1.6)) if thin else 9      # a facet of one or two pixels is polluted by its neighbours: keep it close to the model. Seen edge on, it never gets lighter: the side of a horn turned white
    if part < .25: num = num * 0; tot > 60 and EVEN.append((round(float(tot)), int(g), int(np.median(np.where(w > 0)[1])) + int(x0), int(np.median(np.where(w > 0)[0])) + int(y0), round(100 * part)))      # mostly behind other parts: slivers of their shadow would stay as stains once the piece is taken apart
    field[g] = (y0, x0, np.clip(med * tot / (tot + .6) + num / den[..., None], low, high).astype("f"))
for n, g, x, v, p in sorted(EVEN, reverse=True)[:8]: print(f"ONE EVEN TONE around pixel ({x}, {v}): the picture shows {p} % of this face, {n} px. When it is a dome, split it: one face number G for the side seen, another behind")
TONE, KEY, SEEN = None, {}, {}
def between(y, x, m, v, u):
    """Mask read between its pixels: the nearest one draws a stripe per pixel on a surface seen from the side."""
    v, u = np.clip(v - y, 0, m.shape[0] - 1.001), np.clip(u - x, 0, m.shape[1] - 1.001); i, j = v.astype(int), u.astype(int); a, b = v - i, u - j
    return (m[i, j] * (1 - b) + m[i, j + 1] * b) * (1 - a) + (m[i + 1, j] * (1 - b) + m[i + 1, j + 1] * b) * a
Q = np.flatnonzero(np.isin(G, [g for g in field if soft[g]]))
if len(Q):
    key = np.unique(np.c_[np.repeat(G[Q], 3), PO[T[Q]].ravel()], axis=0, return_inverse=True)[1].reshape(-1, 3); n = key.max() + 1; tt, tc = np.zeros((len(T), 3)), np.zeros(len(T))
    for g in np.unique(G[Q]):
        ys, xs = np.where(ID == g); y0, x0, ch = field[g]; np.add.at(tt, TI[ys, xs], ch[ys - y0, xs - x0]); np.add.at(tc, TI[ys, xs], 1); Y0, X0 = ys.min() - 12, xs.min() - 12; m = np.zeros((ys.max() - Y0 + 13, xs.max() - X0 + 13), "f"); m[ys - Y0, xs - X0] = 1; z = m > 0      # around the face only: on the whole picture this loop took two minutes and 2 GB for 1,500 faces
        for k in range(6): z = z | np.roll(z, 1, 0) | np.roll(z, -1, 0) | np.roll(z, 1, 1) | np.roll(z, -1, 1); m = np.maximum(m, z * (1 - (k + 1) / 7))
        SEEN[g] = Y0, X0, np.minimum(m, blur(m, 1.5)).astype("f")      # 1 where the picture shows it, 0 six pixels further
    edge = np.bincount(TI[ID >= 0], pure[ID >= 0], len(T)); roof_ = np.bincount(TI[ID >= 0], ROOF[ID >= 0], len(T)) / np.maximum(np.bincount(TI[ID >= 0], minlength=len(T)), 1); mean_ = tt / np.maximum(tc, 1)[:, None]; mean_ = np.where(((edge < 1) & (tc > 0))[:, None], np.minimum(mean_, roof_[:, None]), mean_); tw = np.minimum(tc, 4); tt = mean_ * tw[:, None]      # every triangle counts the same, or the wide front wins over the thin top
    add_ = lambda i, v: np.stack([np.bincount(i, v[:, c], n) for c in range(3)], 1); cnt = np.bincount(key.ravel(), np.repeat(tc[Q], 3), n); TONE = add_(key.ravel(), np.repeat(tt[Q], 3, 0)) / np.maximum(np.bincount(key.ravel(), np.repeat(tw[Q], 3), n), 1e-9)[:, None]; nk = add_(key.ravel(), np.repeat(np.cross(P3[T[Q, 1]] - P3[T[Q, 0]], P3[T[Q, 2]] - P3[T[Q, 0]]), 3, 0)); at_ = add_(key.ravel(), P3[T[Q]].reshape(-1, 3)) / np.maximum(np.bincount(key.ravel(), minlength=n), 1)[:, None]; to = np.array(eye) - at_; cs = (nk * to).sum(1) / (np.linalg.norm(nk, axis=1) * np.linalg.norm(to, axis=1) + 1e-12); ct = np.array(eye) - P3[T[Q]].mean(1); ct = (Nt[Q] * ct).sum(1) / (np.linalg.norm(ct, axis=1) + 1e-12); lo = np.ones(n); np.minimum.at(lo, key.ravel(), np.repeat(ct, 3)); FACE = np.clip((np.minimum(cs, lo) - .10) / .28, 0, 1); FACE = FACE * FACE * (3 - 2 * FACE); known = (cnt >= 2) & (cs > -.35); TONE[~known] = 0      # corners on the outline count as seen: left out, every lit rim lost its last two pixels. FACE: 0 where the surface turns away from the camera. There one pixel of the picture covers many texels: stripes on the side of a visor. One soft tone per corner instead
    e = np.unique(np.sort(np.concatenate([key[:, [0, 1]], key[:, [1, 2]], key[:, [2, 0]]]), 1), axis=0); a_, b_ = np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]]; deg = np.maximum(np.bincount(a_, minlength=n), 1)[:, None] * 1.03
    KNOW = known.astype(float)[:, None]
    for _ in range(300): KNOW = np.where(known[:, None], 1, np.bincount(a_, KNOW[b_, 0], n)[:, None] / deg)      # how far the measure still speaks, same fading as the tone
    for _ in range(300): TONE = np.where(known[:, None], TONE, add_(a_, TONE[b_]) / deg)      # slowly back to the plain colour behind
    KEY = dict(zip(Q.tolist(), key)); print("smooth faces:", len(np.unique(G[Q])), "shapes,", int(known.sum()), "of", n, "points seen")
TOLD = {}      # those thin facets take the light of what lies around them, times what the builder wrote
if DECL: im = bpy.data.images[atlas]; a = np.empty(im.size[0] ** 2 * 4, "f"); im.pixels.foreach_get(a); a = a.reshape(im.size[0], -1, 4); q = np.clip((U.mean(1) * len(a)).astype(int), 0, len(a) - 1); COL = np.zeros((ng, 3)); COL[G] = a[q[:, 1], q[:, 0], :3]
for g in DECL:
    ys, xs = np.where(ID == g)
    if not len(ys): continue
    y0, x0 = max(ys.min() - 4, 0), max(xs.min() - 4, 0); I_ = ID[y0:ys.max() + 5, x0:xs.max() + 5]; m = I_ == g; z = m.copy()
    for _ in range(3): z = z | np.roll(z, 1, 0) | np.roll(z, -1, 0) | np.roll(z, 1, 1) | np.roll(z, -1, 1)
    q = [field[h][2][v + y0 - field[h][0], u + x0 - field[h][1]] for v, u in np.argwhere(z & ~m & (I_ >= 0)) for h in (int(I_[v, u]),) if h in field and h not in DECL]
    if not q: continue
    q, own = np.array(q), abs(np.array([COL[int(I_[v, u])] for v, u in np.argwhere(z & ~m & (I_ >= 0)) if int(I_[v, u]) in field and int(I_[v, u]) not in DECL]) - COL[g]).max(1) < .03; q = np.median(q[own], 0) if own.sum() > 2 else np.full(3, np.median(q.mean(1)))      # from the same material with its hue, from another one the brightness only: the rim of a helmet turned blue beside its brown lining
    TOLD[g] = np.clip(q, -.9, 1.).astype("f")
near = {}      # rims and faces too thin to measure take the brightness of the faces they touch, else thin plates keep a bright outline
for g, h in NEXT + [(h, g) for g, h in NEXT]:
    if g not in field and h in field and g not in DECL: near.setdefault(g, []).append(np.median(field[h][2].reshape(-1, 3), 0).mean())
near = {g: np.full(3, np.clip(np.mean(q), -.9, .15), "f") for g, q in near.items()} | TOLD
# every triangle of the atlas, projected on the reference
im = bpy.data.images[atlas]; N = im.size[0]; a = np.empty(N * N * 4, "f"); im.pixels.foreach_get(a); a = a.reshape(N, N, 4); F = np.zeros((N, N, 3), "f"); vu_ = np.zeros((N, N), "f"); SE = vu_.copy(); GI = np.full((N, N), -1)
Cx, Cv = CQ[:, 0] - .5, CQ[:, 1] - .5; pro = np.where(pro > 1e-6, pro, 1e-6); done = 0
for t in np.flatnonzero(np.isin(G, list(field) + list(near))):
    q = U[t] * N - .5; x0, y0 = np.maximum(np.floor(q.min(0)).astype(int) - 2, 0); x1, y1 = np.minimum(np.ceil(q.max(0)).astype(int) + 3, N); X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1)); d = (q[1, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (q[1, 1] - q[0, 1])
    if not abs(d) > 1e-9: continue      # NaN too
    b = ((X - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (Y - q[0, 1])) / d; c = ((q[1, 0] - q[0, 0]) * (Y - q[0, 1]) - (X - q[0, 0]) * (q[1, 1] - q[0, 1])) / d; de = np.minimum(np.minimum(b, c), 1 - b - c); ok = de > -1.5 / max(np.sqrt(abs(d)), 1)
    B = np.clip(np.stack([1 - b - c, b, c], -1), 0, 1); B /= B.sum(-1, keepdims=True); i = T[t]; iz = (B / pro[i]).sum(-1); px, pv = (B * (Cx[i] / pro[i])).sum(-1) / iz, (B * (Cv[i] / pro[i])).sum(-1) / iz
    if not (np.isfinite(px).all() and np.isfinite(pv).all()): print("LEFT PLAIN: triangle", t, "has no size or no place in the atlas"); continue      # one such triangle stopped the whole layer
    away = (P3[i].mean(0) - np.array(eye)) @ np.cross(P3[i[1]] - P3[i[0]], P3[i[2]] - P3[i[0]]) > 0
    if away and G[t] not in near and t not in KEY: continue
    fy, fx_, ch = field.get(G[t], (0, 0, np.zeros((2, 2, 3), "f"))); h, w = ch.shape[:2]; u_, v_ = np.clip(px - fx_, 0, w - 1.001), np.clip(pv - fy, 0, h - 1.001); iu, iv = u_.astype(int), v_.astype(int); a_, b_ = (u_ - iu)[..., None], (v_ - iv)[..., None]; iu1, iv1 = np.minimum(iu + 1, w - 1), np.minimum(iv + 1, h - 1)
    val = (ch[iv, iu] * (1 - a_) + ch[iv, iu1] * a_) * (1 - b_) + (ch[iv1, iu] * (1 - a_) + ch[iv1, iu1] * a_) * b_; ec = np.maximum(np.maximum(np.maximum(-px + fx_, px - fx_ - w + 1), np.maximum(-pv + fy, pv - fy - h + 1)), 0); val = val * np.exp(-(ec / 6) ** 2)[..., None]      # far from the seen part: back to the model
    if G[t] in near: val = np.broadcast_to(near[G[t]], val.shape)
    elif t in KEY: m = np.zeros(px.shape) if away else between(*SEEN[G[t]], pv, px) * ((px > -1) & (px < W_) & (pv > -1) & (pv < H_)) * (B @ FACE[KEY[t]]); val = val * m[..., None] + (B @ TONE[KEY[t]]) * (1 - m[..., None])
    se = (B @ KNOW[KEY[t], 0]).astype("f") if t in KEY else np.ones(px.shape, "f")
    pr = np.where(ok, de + 2, -9); z = pr > vu_[y0:y1, x0:x1]; F[y0:y1, x0:x1][z] = val[z]; SE[y0:y1, x0:x1][z] = se[z]; vu_[y0:y1, x0:x1][z] = pr[z]; GI[y0:y1, x0:x1][z] = G[t]; done += 1
G_ = bleed(F, vu_ > 0, 6)
m_ = vu_ > 0
for _ in range(6): m_ = m_ | np.roll(m_, 1, 0) | np.roll(m_, -1, 0) | np.roll(m_, 1, 1) | np.roll(m_, -1, 1)
free = m_ & ~taken(N); F = np.where(free[..., None], G_, F)      # paint also bleeds into the gaps, never onto another island
s = a[..., :3]; base = np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4); was = np.load(out) if NPZ and os.path.exists(out) else None; L = base * (1 if was is None else was["layer"].astype("f")) * np.exp(F); top = L.max(-1); L /= np.maximum(top[..., None] / (3 if NPZ else 1), 1)      # paint cannot be lighter than white, light can
if NPZ:
    from kit import save_layer
    save_layer(out, np.where(L > 0, L / np.maximum(base, 1e-4), 1), next(p[4:] for p in args if p.startswith("glb=")), np.ones_like(L) if was is None else was["start"], SE)
else:
    print("LIGHT BURNED INTO THE MODEL: give out.npz instead"); a[..., :3] = np.where(L <= .0031308, L * 12.92, 1.055 * np.maximum(L, 1e-9) ** (1 / 2.4) - .055); ne = bpy.data.images.new("painted", N, N); ne.pixels.foreach_set(a.ravel()); ne.filepath_raw = os.path.splitext(out)[0] + "_color.png"; ne.file_format = "PNG"; ne.save(); ne.pack()
    for m in bpy.data.materials:      # a new image: the old one would stay packed in the file
        for n in (m.node_tree.nodes if m.node_tree else ()):
            if n.type == "TEX_IMAGE" and n.image == im: n.image = ne
    bpy.data.images.remove(im); ne.name = atlas; bpy.ops.wm.save_as_mainfile(filepath=out)
print("PAINTED", done, "triangles", round(time.time() - t0, 1), "s ; mean factor", np.exp(F[vu_ > 0].mean(0)).round(2))
dark = []      # a texture cannot be lighter than white: these faces stay darker than the reference, their slope is wrong
for g in field:
    q = top[(GI == g) & (vu_ > 1.99)]; n = int((ID == g).sum())
    if len(q) and n >= 12 and np.median(q) > (3 if NPZ else 1.2): ys, xs = np.where(ID == g); dark.append((n, int(np.median(xs)), int(np.median(ys)), round(float(np.median(q)), 2)))
for n, x, v, k in sorted(dark, reverse=True)[:20]: print(f"TOO DARK, turn this face towards the sun: around pixel ({x}, {v}), {n} px, needs {k} times the brightest texture")
