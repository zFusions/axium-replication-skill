"""The last pass of the light layer: every pixel of the picture, not one smooth tone per face. The dark crease between two facets, the bottom of an eye socket, the thin lit rim: one or two pixels each, and they are what the eye compares.
python exact.py model.glb camera.json reference.png render.png light.npz [ignore=others.png] [halo=render_glow.npz] [passes=8] [out=exact.npz]
render.png: the exported model in its scene WITH its present light layer, at 1, 2 or 3 times the size of the reference (scene.py times=2). light.npz is corrected in place, or written to out; it belongs to the scene, the model keeps its clean colours.
How: each point of the render is followed back to its texel; the light of the texels is then solved so that their mean over each pixel gives the pixel of the picture. No Blender, some seconds. Both kinds of layer: one atlas (face_paint.py) or one picture per object (lift.py).
round.py runs it by itself, once with EEVEE, twice with CYCLES: a shine that lies over the colour is not multiplied, so the first answer falls short. Run after the shapes are right and the smooth layer is written. It cannot save a wrong shape: the outline stays the one of the model, the sides that the picture hides are not touched, brightness is free but hue may only slide a little. A part of another colour stays wrong, and is listed.
Pale shine over a saturated colour (yellow plastic, red paint): it is ADDED, no factor on the yellow gives it. Each pixel is cut into colour x light + a grey shine, written as shine or shine_<material> in the same file; scene.py adds it as emission. None on grey, black and pale colours, where the cut means nothing. A pale patch with a sharp rim where the model has no edge, and nothing left of the colour, is no shine but a label, a letter or a part that is missing: refused and listed.
Self-test: python exact.py"""
import hashlib, json, os, sys, time
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from camera import project
Y = np.array([.2126, .7152, .0722], "f")
lin = lambda v: np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4).astype("f")

def shapes(glb):
    """[object, material, corners in the world with Z up (n, 3, 3), corners in the picture of the material (n, 3, 2), first row at the bottom]"""
    b = open(glb, "rb").read(); n = int.from_bytes(b[12:16], "little"); j = json.loads(b[20:20 + n]); body = 28 + n; up = {c: i for i, q in enumerate(j["nodes"]) for c in q.get("children", [])}; KIND = {5121: "u1", 5123: "<u2", 5125: "<u4", 5126: "<f4"}; out = []
    def data(i):
        a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; w = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)[a["type"]]; t = np.dtype(KIND[a["componentType"]]); return np.ndarray((a["count"], w), t, b, body + v.get("byteOffset", 0) + a.get("byteOffset", 0), (v.get("byteStride") or t.itemsize * w, t.itemsize))
    def world(i):
        q = j["nodes"][i]; M = np.eye(4)
        if "matrix" in q: M = np.array(q["matrix"], float).reshape(4, 4).T
        else: x, y, z, w = q.get("rotation", [0, 0, 0, 1]); M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * q.get("scale", [1, 1, 1]); M[:3, 3] = q.get("translation", [0, 0, 0])
        return world(up[i]) @ M if i in up else M
    for i, q in enumerate(j["nodes"]):
        if "mesh" not in q: continue
        M = world(i)
        for p in j["meshes"][q["mesh"]]["primitives"]:
            a = p["attributes"]; V = np.asarray(data(a["POSITION"]), float) @ M[:3, :3].T + M[:3, 3]; F = data(p["indices"]).reshape(-1, 3).astype(int) if "indices" in p else np.arange(len(V)).reshape(-1, 3); m = j["materials"][p["material"]] if "material" in p else {}; r = m.get("pbrMetallicRoughness", {}); u = np.asarray(data(a["TEXCOORD_0"]), float) * [1, -1] + [0, 1] if "TEXCOORD_0" in a and "baseColorTexture" in r else None; out.append((q.get("name", "?"), m.get("name", ""), (V * [1, 1, -1])[:, [0, 2, 1]][F], None if u is None else u[F]))
    return out

def bilinear(a, x, y):
    """a read between its pixels, pixel centres at .5"""
    h, w = a.shape[:2]; x, y = np.clip(x - .5, 0, w - 1.001), np.clip(y - .5, 0, h - 1.001); i, j = y.astype(int), x.astype(int); f, g = (y - i).astype("f"), (x - j).astype("f")
    if a.ndim == 3: f, g = f[:, None], g[:, None]
    return (a[i, j] * (1 - g) + a[i, j + 1] * g) * (1 - f) + (a[i + 1, j] * (1 - g) + a[i + 1, j + 1] * g) * f

def mixed(out, ref, ignore=None):
    """Pixels of the outline that are half subject, half background IN THE PICTURE: read as light, they draw a pale or dark dotted line around the model from every other side."""
    from scipy.ndimage import distance_transform_edt as near
    H, W = out.shape; d, (i, j) = near(~out, return_indices=True); y, x = np.nonzero((d > 0) & (d < 2.6))
    if not len(y): return np.zeros((H, W), bool)
    v = np.stack([i[y, x] - y, j[y, x] - x], 1) / d[y, x][:, None]; at = lambda k: (np.clip(np.rint(y + v[:, 0] * k), 0, H - 1).astype(int), np.clip(np.rint(x + v[:, 1] * k), 0, W - 1).astype(int)); B, I, r = ref[at(d[y, x] + 2)], ref[at(-2.5)], ref[y, x]; e = B - I; n = (e * e).sum(1); t = ((r - I) * e).sum(1) / np.maximum(n, 1e-9); bad = (np.sqrt(n) > .04) & (t > .12) & (np.linalg.norm(r - I - t[:, None] * e, axis=1) < .25 * np.sqrt(n)); m = np.zeros((H, W), bool); m[y[bad], x[bad]] = True; return m if ignore is None else m & ~ignore

def shine(r, m, ok, line):
    """r = g x m + s in each pixel. r: picture, m: the colour of the model as lit now, ok: pixels to trust, line: edges of the model. Returns s, grey, H x W, and the pale patches refused [px, box]."""
    from scipy import ndimage as N
    w = 1 / (r + .02) ** 2; a, b, c, d, e = (w * m * m).sum(-1), (w * m).sum(-1), w.sum(-1), (w * m * r).sum(-1), (w * r).sum(-1); raw = (c * d - b * e) / np.maximum(a * c - b * b, 1e-9); g = np.maximum(raw, .25); s = np.maximum((e - g * b) / c, 0)
    soft = lambda v: (lambda t: t * t * (3 - 2 * t))(np.clip(v, 0, 1)); top = m.max(-1); hue = soft(((top - m.min(-1)) / np.maximum(top, 1e-4) - .45) / .25) * ok; off = np.abs(r - g[..., None] * m - s[..., None]).max(-1) / (r.max(-1) + .02); s = s * hue * soft((.25 - off) / .12); lab, n = N.label(s > .03); near = N.binary_dilation(line | ~ok | (hue < 1), iterations=3); step = N.maximum_filter(s, 5) - N.minimum_filter(s, 5); bad = []
    for i, q in enumerate(N.find_objects(lab), 1):
        q = tuple(slice(max(v.start - 3, 0), v.stop + 3) for v in q); L = lab[q] == i      # refused: a sharp rim all round AND the colour under it gone. A glint on a ridge is sharp too, but the paint still shows under it
        if L.sum() < 12: continue
        top = np.quantile(s[q][L], .75); half = L & (s[q] > top / 2); rim = half & ~N.binary_erosion(half); sharp = rim & ~near[q] & (step[q] > .75 * top)
        if sharp.sum() > max(12, .6 * rim.sum()) and np.median(raw[q][half]) < .35: s[q][N.binary_dilation(L, iterations=2)] = 0; bad.append((int(L.sum()), [int(v) for v in (q[1].start, q[0].start, q[1].stop, q[0].stop)]))
    k = N.gaussian_filter(hue, 1.); s = np.where(hue > 0, N.gaussian_filter(s * hue, 1.) / np.maximum(k, 1e-3), 0) * hue; return np.where(s > .004, s, 0).astype("f"), sorted(bad, reverse=True)[:5]

def spread(g, z, U, W, T, d, j, size):
    """The light read in the picture, carried on over the texels it does not show: near in space AND turned the same way, dying out over a tenth of the object. g: log of the layer, z: texels read, U, W: triangle and corner weights of each texel.
    Cut at a distance in the texture, it left a sharp line inside a horn and dark facets under a hasp as soon as the camera turned."""
    from scipy.ndimage import distance_transform_edt as near; from scipy.spatial import cKDTree
    S = len(z); q = max(1, S // 512); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a_ = np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; _, v_ = np.unique(np.round(T.reshape(-1, 3) / (1e-5 * size)).astype(np.int64), axis=0, return_inverse=True); v_ = v_.ravel(); s_ = np.stack([np.bincount(v_, np.repeat(n[:, k], 3)) for k in range(3)], 1)[v_].reshape(-1, 3, 3); n = n / a_; s_ /= np.linalg.norm(s_, axis=2, keepdims=True) + 1e-12; s_ = np.where((s_ * n[:, None]).sum(-1, keepdims=True) > .8, s_, n[:, None]); inside = U >= 0      # round where the surface is round: by flat faces, the light went down in stripes
    def where_(y, x): k = U[y, x]; w = W[y, x]; return np.concatenate([np.einsum("ij,ijk->ik", w, T[k]) / (.1 * size), np.einsum("ij,ijk->ik", w, s_[k]) * 1.3], 1)
    y, x = np.nonzero(z & inside); s = np.random.default_rng(0).permutation(len(y))[:200000]; y, x = y[s], x[s]; out = np.zeros_like(g)
    if not len(y): return out
    P = where_(y, x); _, c = np.unique(np.floor(P / .12).astype(int), axis=0, return_inverse=True); c = c.ravel(); m = np.bincount(c); mean = lambda a: np.stack([np.bincount(c, a[:, k]) / m for k in range(a.shape[1])], 1); P, V = mean(P), mean(g[y, x]); tree = cKDTree(P)
    y, x = np.nonzero(inside & ~z)
    if not len(y): return out
    b = (y // q) * S + x // q; _, first, inv = np.unique(b, return_index=True, return_inverse=True); D, I = tree.query(where_(y[first], x[first]), k=min(24, len(P)), workers=2); D, I = D.reshape(len(first), -1), I.reshape(len(first), -1); w = np.exp(-(D ** 2 - D[:, :1] ** 2) / .06); w *= np.exp(-D[:, :1] ** 2) / w.sum(1, keepdims=True); far = np.einsum("ij,ijk->ik", w, V[I])[inv.ravel()]
    k = np.exp(-(d[y, x] / 6.) ** 2) * (np.linalg.norm(n[U[y, x]] - n[np.maximum(U[j[0][y, x], j[1][y, x]], 0)], axis=1) < .45); out[y, x] = far * (1 - k[:, None]) + g[j[0][y, x], j[1][y, x]] * k[:, None]; full = z | inside      # against the edge, the very value next door
    e, h = near(~full, return_indices=True); edge = ~full & (e < 12); all_ = np.where(z[..., None], g, out); out[edge] = all_[h[0][edge], h[1][edge]]; return out
def solve(glb, cam, ref, ren, layer, ignore=None, halo=None, passes=8, most=9e6, glint=None, told=None):
    """layer: {key: (N, N, 3)}, key "layer" or "layer_material". glint: {key: (N, N)}, the shine already in the render. Returns the corrected ones, with "shine..." beside "layer..." where there is some, the seen texels, error before and after, in 255ths. told: a list that receives the refused pale patches and the pixels with a shine."""
    from lift import raster
    H, W = ref.shape[:2]; k = ren.shape[1] // W; K = k
    while K + k <= 6 and (K + k) ** 2 * W * H <= most: K += k
    G = shapes(glb); T = np.concatenate([g[2] for g in G]); q, z = project(cam, T.reshape(-1, 3)); q = q.reshape(-1, 3, 2); iz = 1 / np.maximum(z, 1e-6).reshape(-1, 3); I, B, near_ = raster(q * K, W * K, H * K, iz); own = np.concatenate([np.full(len(g[2]), i) for i, g in enumerate(G)])
    nor = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); to = np.array(cam["eye"]) - T.mean(1); face = np.abs((nor * to).sum(1)) / (np.linalg.norm(nor, axis=1) * np.linalg.norm(to, axis=1) + 1e-12); turn = np.clip((face - .06) / .2, 0, 1); turn = (turn * turn * (3 - 2 * turn)).astype("f")      # seen edge on, one pixel of the picture covers many texels: stripes from the side
    key = [("layer" if "layer" in layer else "layer_" + g[1].split(".")[0]) for g in G]
    scr = lambda a: np.abs((a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 2, 0] - a[:, 0, 0]) * (a[:, 1, 1] - a[:, 0, 1])); UV = np.concatenate([g[3] if g[3] is not None else np.zeros((len(g[2]), 3, 2)) for g in G]); fine = np.sqrt(scr(UV) / np.maximum(scr(q), 1e-6)); see = np.bincount(I[I >= 0], minlength=len(T)); layer = dict(layer)
    for n in layer:      # the layer is never in the game: at least 1.4 points for each pixel of the picture, or the grain of the iron melts
        z_ = np.isin(own, [i for i, c in enumerate(key) if c == n]) & (see > 0) & (scr(q) > 1); S = layer[n].shape[0]
        if z_.any():
            o_ = np.argsort(fine[z_]); d_ = fine[z_][o_][np.searchsorted(np.cumsum(see[z_][o_]), .3 * see[z_].sum())] * S; f_ = 1
            while d_ * f_ < 1.4 and S * f_ * 2 <= 4096 and f_ < 4: f_ *= 2
            if f_ > 1: layer[n] = np.dstack([np.asarray(Image.fromarray(layer[n][..., c].astype("f")).resize((S * f_, S * f_), Image.BILINEAR)) for c in range(3)])
    glint = {n: np.asarray(Image.fromarray(np.asarray(glint[n], "f")).resize(layer[n].shape[:2], Image.BILINEAR)) for n in layer if n in (glint or {})}
    at, start = {}, 0
    for n in layer: at[n] = start; start += layer[n].shape[0] ** 2
    ok = [i for i, g in enumerate(G) if g[3] is not None and key[i] in layer]; use = np.isin(own, ok); side = np.array([layer[n].shape[0] if n in layer else 1 for n in key]); base = np.array([at.get(n, 0) for n in key])
    v, x = np.nonzero(I >= 0); t = I[v, x]; s = use[t]; v, x, t = v[s], x[s], t[s]; w = B[v, x] * iz[t]; w /= w.sum(1, keepdims=True); uv = (w[..., None] * UV[t]).sum(1); N = side[own[t]]; c = np.clip((uv * N[:, None]).astype(int), 0, N[:, None] - 1); tex = base[own[t]] + c[:, 1] * N + c[:, 0]; pix = (v // K) * W + x // K; X, V = (x + .5) / K, (v + .5) / K
    R = ren.repeat(K // k, 0).repeat(K // k, 1)[v, x]; A = np.zeros_like(R)
    if halo is not None: q_ = halo["alpha"].astype("f"); h = q_.shape[0] // H; q_ = q_.reshape(H, h, W, h).mean((1, 3)); a = q_[v // K, x // K][:, None]; A = np.minimum(a * halo["color"].astype("f"), R); lit = a[:, 0]
    else: lit = np.zeros(len(R), "f")
    old = np.concatenate([glint[n].ravel() if n in glint else np.zeros(layer[n].shape[0] ** 2, "f") for n in layer])[tex][:, None] if glint else 0
    M = np.maximum(R - A - old, 0); count = np.bincount(pix, minlength=W * H); mean = lambda a: np.stack([np.bincount(pix, a[:, c], W * H) for c in range(3)], 1) / np.maximum(count, 1)[:, None]; full = ren.reshape(H, k, W, k, 3).mean((1, 3)).reshape(-1, 3); share = (count / K ** 2)[:, None]; rest = np.clip(full - mean(R) * share, 0, None)      # what is not the subject in a pixel of its outline
    whole = count.reshape(H, W) >= K * K; free = whole.ravel(); free &= True if ignore is None else ~ignore.ravel(); r = ref.reshape(-1, 3); free &= ~mixed(count.reshape(H, W) == 0, ref, ignore).ravel(); used, inv = np.unique(tex, return_inverse=True); sure = free[pix].astype("f"); n = np.bincount(inv, sure).astype("f"); read = n > 0; n = np.maximum(n, 1e-6); total = np.bincount(inv).astype("f");      # a pixel of the outline is half background: read there, the light draws a dotted line around the model. Its texels follow their neighbours
    unit = (nor / np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-12)).astype("f"); nI = np.where((I >= 0)[..., None], unit[I], 0); fold = np.zeros(I.shape, bool); fold[:, 1:] |= (nI[:, 1:] * nI[:, :-1]).sum(-1) < .94; fold[1:] |= (nI[1:] * nI[:-1]).sum(-1) < .94; o_ = np.where(I >= 0, own[I], -1); fold[:, 1:] |= o_[:, 1:] != o_[:, :-1]; fold[1:] |= o_[1:] != o_[:-1]; s_, pale = shine(ref, mean(M).reshape(H, W, 3), free.reshape(H, W), fold.reshape(H, K, W, K).any((1, 3))); told is not None and told.extend([pale, int((s_ > .02).sum())])
    s = bilinear(s_[..., None], X, V)[:, 0] * turn[t] * sure; pale_ = (np.bincount(inv, s, len(used)) / n).astype("f"); A = A + pale_[inv][:, None]      # the shine is laid first, the light of the colour is then solved under it
    D = np.zeros((len(used), 3), "f"); eps = .0015; tw = np.where(lit > .97, 0, turn[t])
    white = np.clip((r.min(-1, keepdims=True) - .5) / .3, 0, 1); black = np.clip(1.5 - r.max(-1, keepdims=True) / .03, 0, 1); wide = np.clip(float(os.environ.get("LIGHT_ROOM", .16)) + white + .5 * black + 1.2 * np.clip(np.bincount(pix, lit, W * H) / np.maximum(count, 1), 0, 1)[:, None], 0, 2. if "LIGHT_ROOM" in os.environ else 1.4); room = np.bincount(inv, wide.ravel()[pix], len(used)) / total
    def err(): p = mean(A + M * np.exp(D)[inv]) * share + rest; return p, np.log((r + eps) / (p + eps))
    srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055) * 255; off = lambda p: np.abs(srgb(np.clip(p, 0, 1)) - srgb(r)).max(-1)[free]; first = None
    for i in range(passes):
        p, g = err(); first = off(p) if first is None else first; g[~free] = 0; g = np.clip(g, -1.5, 1.5).reshape(H, W, 3).astype("f"); s = bilinear(g, X, V) if i < passes - 3 else g.reshape(-1, 3)[pix] * .6 + bilinear(g, X, V) * .4; s = s * (tw * sure)[:, None]; D += np.stack([np.bincount(inv, s[:, c], len(used)) for c in range(3)], 1).astype("f") / n[:, None]; y = D @ Y; D = y[:, None] + np.clip(D - y[:, None], -room[:, None], room[:, None]); D = np.clip(D, -4.5, 2.5).astype("f")
    p, g = err(); last = off(p); out, seen = {}, {}; from scipy.ndimage import distance_transform_edt as near, find_objects, gaussian_filter, label
    # beside a part in front, a pixel mixes both: the wall behind took the dark of the rim, a thin line seen from every other side. It keeps the light found a little farther in
    o_ = np.where(I >= 0, own[I], -1); f_ = np.zeros(I.shape, bool)
    for A_, B_ in ((np.s_[:, 1:], np.s_[:, :-1]), (np.s_[:, :-1], np.s_[:, 1:]), (np.s_[1:], np.s_[:-1]), (np.s_[:-1], np.s_[1:])): f_[A_] |= (o_[A_] >= 0) & (o_[B_] >= 0) & (o_[A_] != o_[B_]) & (near_[B_] > near_[A_] * 1.003)
    f_ = (near(~f_) < 1.4 * K) if f_.any() else f_; tied = np.bincount(inv, f_[v, x].astype("f") * (own[I[v, x]] == own[t]), len(used)) / total > .5
    for a, L in layer.items():
        S = L.shape[0]; m = (used >= at[a]) & (used < at[a] + S * S) & read; f = np.zeros((S * S, 3), "f"); z = np.zeros(S * S, bool); G_ = np.zeros(S * S, "f"); G_[used[m] - at[a]] = pale_[m]; G_ = G_.reshape(S, S); f[used[m] - at[a]] = D[m]; z[used[m] - at[a]] = True; f, z = f.reshape(S, S, 3), z.reshape(S, S); dim = np.zeros(S * S, bool); dim[used[(used >= at[a]) & (used < at[a] + S * S) & ~read] - at[a]] = True; dim = dim.reshape(S, S)      # seen, but only through the pixels of the outline
        k_ = np.zeros(S * S, bool); k_[used[m] - at[a]] = tied[m]; k_ = k_.reshape(S, S) & z; free_ = z & ~k_
        if k_.any() and free_.any(): j_ = near(~free_, return_distances=False, return_indices=True); c_ = f[tuple(j_)]; f = np.where(k_[..., None], c_ + np.clip((f - c_).mean(-1, keepdims=True), -.1, .1), f)
        if z.any():
            tri = np.nonzero(np.array([key[o] == a for o in range(len(G))])[own] & use)[0]; U, W_, _ = raster(UV[tri] * S, S, S); d, j = near(~z, return_indices=True); g_ = np.log(np.maximum(L, 1e-3)) + f; f = np.where(z[..., None], f, spread(g_, z, U, W_, T[tri], d, j, float(np.linalg.norm(np.ptp(T.reshape(-1, 3), 0)))) - np.log(np.maximum(L, 1e-3))); G_ = np.where(~z & (d < 30), G_[tuple(j)] * np.exp(-(np.maximum(d - 1.5, 0) / 12) ** 2), G_)
        v = np.clip(L * np.exp(f), 0, 12); m_ = np.median(v, -1, keepdims=True) + .02; top = 2.5 * np.maximum(np.stack([gaussian_filter(v[..., c] / m_[..., 0], 8) for c in range(3)], -1), 1); out[a] = (v if os.environ.get("LIGHT_RAW") else np.minimum(v, top * m_)).astype("f2"); seen[a] = z      # one channel far over the two others, unlike everything around: a red dot on black iron. A neon tints a whole area, it stays
        if G_.any(): out["shine" + a[5:]] = G_.astype("f2")
    hue = np.abs(g - (g @ Y)[:, None]).max(-1).reshape(H, W) * free.reshape(H, W); lab, nb = label(hue > .22); bad = sorted(((int((lab[b] == i + 1).sum()), b) for i, b in enumerate(find_objects(lab))), key=lambda q: -q[0])[:5]; return out, seen, first, last, [(n_, [b[1].start, b[0].start, b[1].stop, b[0].stop]) for n_, b in bad if n_ >= 40]

def main(glb, camp, refp, renp, f, *more):
    t0 = time.time(); o = dict(m.split("=", 1) for m in more); im = lambda p: lin(np.asarray(Image.open(p).convert("RGB"), "f") / 255); ref, ren = im(refp), im(renp); H, W = ref.shape[:2]; cam = json.load(open(camp))
    if list(cam["size"]) != [W, H] or ren.shape[0] % H or ren.shape[1] != ren.shape[0] // H * W: sys.exit(f"sizes: camera {cam['size']}, picture {W} x {H}, render {ren.shape[1]} x {ren.shape[0]}")
    z = dict(np.load(f)); names = [n for n in z if n == "layer" or n.startswith("layer_")]
    if "glb" in z and str(z["glb"]) != hashlib.sha256(open(glb, "rb").read()).hexdigest(): sys.exit("this layer belongs to another export: round.py --layer")
    ig = np.asarray(Image.open(o["ignore"]).convert("L").resize((W, H))) > 77 if o.get("ignore") else None; halo = np.load(o["halo"]) if o.get("halo") and os.path.exists(o["halo"]) else None
    told = []; L, seen, a, b, bad = solve(glb, cam, ref, ren, {n: z[n].astype("f") for n in names}, ig, halo, int(o.get("passes", 8)), glint={"layer" + n[5:]: z[n] for n in z if n.startswith("shine")}, told=told); z = {n: v for n, v in z.items() if not n.startswith("shine")}; z.update(L)
    if "seen" in z and "layer" in L: S = L["layer"].shape[0]; z["seen"] = np.asarray(Image.fromarray(z["seen"].astype("f")).resize((S, S), Image.BILINEAR)).astype("f2")
    np.savez_compressed(o.get("out") or f, **z)
    print(f"EXACT mean error {a.mean():.1f} -> {b.mean():.1f} of 255, pixels more than 25 off {100 * (a > 25).mean():.1f} % -> {100 * (b > 25).mean():.1f} %, {time.time() - t0:.0f} s"); told[1] and print(f"  SHINE {told[1]} px: pale light over a saturated colour, added by the scene; the base colour is not wrong"); [print(f"  PALE BUT SHARP, no shine: {n} px in {q}. A label, a letter, a line or a part is missing there") for n, q in told[0]]; [print(f"  WRONG COLOUR, light cannot give it: {n} px in {q}. A part too big, too small or of another colour") for n, q in bad]

def test():
    import struct; from tempfile import TemporaryDirectory
    r = np.random.default_rng(1); cam = dict(eye=[0, -10, 0], R=[[1, 0, 0], [0, 0, -1], [0, 1, 0]], focal_px=200., center=[32., 32.], size=[64, 64]); P = np.array([[-1, -1, 0], [1, -1, 0], [1, 1, 0], [-1, 1, 0]], "<f4"); U = np.array([[0, 1], [1, 1], [1, 0], [0, 0]], "<f4"); F = np.array([0, 1, 2, 0, 2, 3], "<u2")
    with TemporaryDirectory() as d:
        buf = P.tobytes() + U.tobytes() + F.tobytes(); j = dict(nodes=[dict(mesh=0, name="Card")], materials=[dict(name="Atlas", pbrMetallicRoughness=dict(baseColorTexture=dict(index=0)))], meshes=[dict(primitives=[dict(attributes=dict(POSITION=0, TEXCOORD_0=1), indices=2, material=0)])], accessors=[dict(bufferView=0, componentType=5126, count=4, type="VEC3"), dict(bufferView=1, componentType=5126, count=4, type="VEC2"), dict(bufferView=2, componentType=5123, count=6, type="SCALAR")], bufferViews=[dict(byteOffset=0), dict(byteOffset=48), dict(byteOffset=80)]); h = json.dumps(j).encode(); h += b" " * (-len(h) % 4); g = d + "/m.glb"; open(g, "wb").write(b"glTF" + struct.pack("<II", 2, 28 + len(h) + len(buf)) + struct.pack("<I", len(h)) + b"JSON" + h + struct.pack("<I", len(buf)) + b"BIN\0" + buf)
        ren = np.full((128, 128, 3), .02, "f"); ren[24:104, 24:104] = .3; ref = np.full((64, 64, 3), .02, "f"); ref[12:52, 12:52] = .3; ref[12:52, 30] = .03; ref[20, 12:52] = .8      # a dark crease and a lit rim, one pixel wide
        for N in (64, 160): L, seen, a, b, bad = solve(g, cam, ref, ren, dict(layer=np.ones((N, N, 3), "f"))); assert a.mean() > 4 and b.mean() < .25 * a.mean() and (b > 25).mean() < .01 and not bad, (N, a.mean(), b.mean(), (b > 25).mean(), bad)
        assert N > 64 or L["layer"].shape[0] == 128 or L["layer"].shape[0] == 64; assert seen["layer"].mean() > .5 and L["layer"][:, 5].mean() > .9
        red = ref.copy(); red[30:46, 34:50] = [.5, .02, .02]; _, _, _, b, bad = solve(g, cam, red, ren, dict(layer_Atlas=np.ones((64, 64, 3), "f"))); assert bad and bad[0][1][0] >= 32 and (b > 25).mean() > .1, "a wrong colour must not be hidden by the light"
        y_, x_ = np.mgrid[:64, :64]; card = np.zeros((64, 64), bool); card[12:52, 12:52] = True; paint = np.array([.5, .5, .08]); glow = .3 * np.exp(-((y_ - 32) / 7.) ** 2); ren[24:104, 24:104] = paint; pic = np.full((64, 64, 3), .02); pic[card] = (paint * .8 + glow[..., None])[card]; one = dict(layer=np.ones((64, 64, 3), "f"))      # a pale band over yellow: found, laid apart, and found again when it is already in the render
        L, _, a, b, bad = solve(g, cam, pic.astype("f"), ren, one); S = L["shine"][::-1][16:48].mean(1); assert not bad and b.mean() < 1.5 and abs(S.max() - .3) < .03 and L["shine"][:6].mean() < .02, (b.mean(), S.max(), bad)
        now = ren.copy(); now[24:104, 24:104] = (paint + .1)[None]; L, _, _, b, _ = solve(g, cam, pic.astype("f"), now, one, glint=dict(layer=np.full((64, 64), .1, "f"))); assert b.mean() < 1.5 and abs(L["shine"].max() - .3) < .05, (b.mean(), L["shine"].max())
        pic[card] = paint; pic[24:40, 22:44] = .6; told = []; L, _, _, _, bad = solve(g, cam, pic.astype("f"), ren, one, told=told); assert "shine" not in L and told[0] and bad, "a missing white label is not a shine"
        grey = np.where(card[..., None], .1 + glow[..., None], .02) * np.ones(3); ren[24:104, 24:104] = .1; L, _, _, b, _ = solve(g, cam, grey.astype("f"), ren, one); assert "shine" not in L and b.mean() < 2, "on grey the factor does it all"
    from lift import raster; from scipy.ndimage import distance_transform_edt as near      # the light carried on: no step at the limit of what is seen, gone farther away, nothing on a face turned another way
    uv = np.array([[[0, 0], [128, 0], [128, 60]], [[0, 0], [128, 60], [0, 60]], [[0, 68], [128, 68], [128, 128]], [[0, 68], [128, 128], [0, 128]]], float); P3 = np.array([[[0, 0, 0], [4, 0, 0], [4, 2, 0]], [[0, 0, 0], [4, 2, 0], [0, 2, 0]], [[0, 0, 0], [4, 0, 0], [4, 0, 2]], [[0, 0, 0], [4, 0, 2], [0, 0, 2]]], float); U_, W_, _ = raster(uv, 128, 128); z_ = np.zeros((128, 128), bool); z_[:60, :40] = True; d_, j_ = near(~z_, return_indices=True); s_ = spread(np.where(z_[..., None], np.log(2.), 0) * np.ones(3), z_, U_, W_, P3, d_, j_, 10.); l_ = s_[30, 40:, 0]
    assert abs(l_[0] - np.log(2.)) < .05 and np.abs(np.diff(l_)).max() < .06 and l_[-1] < .02 and np.abs(s_[80:120]).max() < .05, (l_[:4], np.abs(np.diff(l_)).max(), l_[-1], np.abs(s_[80:120]).max())
    yy, xx = np.mgrid[:80, :80]; r_ = np.hypot(yy - 40, xx - 40); k_ = np.clip(22.6 - r_, 0, 1)[..., None]; pic = k_ * [.1, .3, .6] + (1 - k_) * [.9, .9, .9]; m_ = mixed(r_ > 23.2, pic.astype("f")); half = (k_[..., 0] > .15) & (k_[..., 0] < .8) & (r_ <= 23.2); assert m_[half].mean() > .8 and not m_[r_ < 20].any(), (m_[half].mean(), m_[r_ < 20].sum())
    print("exact.py OK")

if __name__ == "__main__":
    if len(sys.argv) == 1: test()
    elif len(sys.argv) < 6: print(__doc__)
    else: main(*sys.argv[1:])
