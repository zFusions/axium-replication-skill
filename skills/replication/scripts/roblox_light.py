"""The light of the picture as GREY PICTURES for Roblox, apart from the model. round.py --final makes them. No Blender, about 20 s.
python roblox_light.py model.glb camera.json scene.json reference.png out/light [ignore=others.png] [skip=Fx_] [size=2048]
Writes out/light/<material>.png (grey, for the emissive mask of a SurfaceAppearance), <material>_colour.png when the picture has a pale shine, masks.json (strength and tint of each part), and preview.png: reference | what the formula of Roblox gives. Prints the difference between the two.
What the picture shows: its light, read point by point (exact.py). What it does not show: the lamps of the scene on each face, without cast shadows.
Why: Roblox draws (mask x EmissiveStrength x EmissiveTint + light of the place) x ColorMap. With the light of the place near 0 the mask IS the light: every shadow and worn edge of the picture, on clean colours. One hue of light per part, that is the limit. A pale shine over yellow is added light, this product cannot give it: <material>_colour.png is the clean colour with that shine in it, for this frozen display ONLY. The light is frozen: a showcase, a menu, a statue, an icon. A character that turns under a sun keeps the lamps of LIGHT.md.
The formula is the one Roblox announced (devforum 4034414, live in published games since 2026-02-12, 4357705). Tried in Studio on 2026-12-31 on three models, with TonemapperPreset = Retro: 2 to 4 of 255 off the picture. Self-test: python roblox_light.py"""
import json, os, sys
import numpy as np
from exact import bilinear, project, shapes, solve
lin = lambda s: np.where(s <= .04045, s / 12.92, ((np.maximum(s, 0) + .055) / 1.055) ** 2.4); srgb = lambda c: np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)
def split(T, w):
    """Light of the points of one part and what each weighs -> strength, tint, mask from 0 to 1."""
    c = (T * w[:, None]).sum(0) / max(w.sum(), 1e-9); tint = c / max(c.max(), 1e-9); g = (T * tint).sum(1) / max(tint @ tint, 1e-9); s = float(max(np.quantile(g[w > 0], .998), .05)) if (w > 0).any() else 1.; return s, tint, np.clip(g / s, 0, 1)
def paler(A, T, S):
    """A clean colour, T its light, S the pale shine over it, all linear -> a light that also carries the shine, and the colour that gives A x T + S under it."""
    L = T + (S / np.maximum(A.max(-1), .02))[..., None]; return L, lambda m: np.where(S[..., None] > .004, np.clip((A * T + S[..., None]) / np.maximum(m, 1e-4), 0, 1), A)
def colours(glb):
    """Clean colour picture of each material, first row at the bottom."""
    import io; from PIL import Image
    b = open(glb, "rb").read(); n = int.from_bytes(b[12:16], "little"); j = json.loads(b[20:20 + n]); D = {}
    for m in j.get("materials", []):
        t = m.get("pbrMetallicRoughness", {}).get("baseColorTexture")
        if t: v = j["bufferViews"][j["images"][j["textures"][t["index"]]["source"]]["bufferView"]]; o = 28 + n + v.get("byteOffset", 0); D[m["name"].split(".")[0]] = Image.open(io.BytesIO(b[o:o + v["byteLength"]])).convert("RGB").transpose(Image.FLIP_TOP_BOTTOM)
    return D
def draw(G, cam, tex, K, skip):
    """The model from the eye of the picture, K times larger: tex[material] shown as it is. Returns plain numbers and what is covered."""
    from lift import raster
    W, H = cam["size"]; q, z = project(cam, np.concatenate([g[2] for g in G]).reshape(-1, 3)); iz = 1 / np.maximum(z, 1e-6).reshape(-1, 3); I, B, _ = raster(q.reshape(-1, 3, 2) * K, W * K, H * K, iz); own = np.concatenate([np.full(len(g[2]), i) for i, g in enumerate(G)]); UV = np.concatenate([g[3] if g[3] is not None else np.zeros((len(g[2]), 3, 2)) for g in G]); P = np.zeros((H * K, W * K, 3), "f"); on = np.zeros((H * K, W * K), bool)
    for i, g in enumerate(G):
        t_ = tex.get((g[0], g[1].split(".")[0]))
        if t_ is None or g[3] is None or g[0].startswith(skip): continue
        v, x = np.nonzero((I >= 0) & (own[I] == i)); t = I[v, x]; w = B[v, x] * iz[t]; w /= w.sum(1, keepdims=True); uv = (w[..., None] * UV[t]).sum(1) * len(t_); P[v, x] = bilinear(t_, uv[:, 0], uv[:, 1]); on[v, x] = True
    return P, on
def run(glb, camp, scene, ref, out, ignore=None, skip="Fx_", size=2048):
    from PIL import Image, ImageDraw; from scipy.ndimage import distance_transform_edt as edt; from roblox import lamps
    cam = json.load(open(camp)); sc = json.load(open(scene, encoding="utf8")); Q = lamps(sc, cam); C, G = colours(glb), shapes(glb); os.makedirs(out, exist_ok=True); R = np.asarray(Image.open(ref).convert("RGB"), "f") / 255; H, W = R.shape[:2]; ig = np.asarray(Image.open(ignore).convert("L").resize((W, H))) > 77 if ignore else None; key = lambda g: g[1].split(".")[0]; G = [g for g in G if g[3] is not None and key(g) in C or g[0].startswith(skip)]; paint = [g for g in G if not g[0].startswith(skip)]; start = {}
    for k in {key(g) for g in paint}:      # each face under the lamps
        N = min(C[k].size[0], size); D = [Image.new("F", (N, N), 1.) for _ in range(3)]; P = [ImageDraw.Draw(d) for d in D]
        for g in paint:
            if key(g) != k: continue
            n = np.cross(g[2][:, 1] - g[2][:, 0], g[2][:, 2] - g[2][:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; L = Q["sky"] + sum(np.maximum(0, n @ d)[:, None] * c * e / np.pi for _, d, c, e, _ in Q["L"])
            for u, l in zip(g[3] * N, L):
                for c in range(3): P[c].polygon([tuple(p) for p in u], fill=float(l[c]), outline=float(l[c]))
        start["layer_" + k] = np.dstack([np.asarray(d) for d in D]).astype("f")
    B = {k: lin(np.asarray(C[k].resize((len(start["layer_" + k]),) * 2, Image.LANCZOS), "f") / 255).astype("f") for k in {key(g) for g in paint}}; ren, on = draw(G, cam, {(g[0], key(g)): B[key(g)] * start["layer_" + key(g)] for g in paint}, 2, skip); back = lin(R).repeat(2, 0).repeat(2, 1); ren = np.where(on[..., None], ren, back).astype("f")
    L, _, _, _, _ = solve(glb, cam, lin(R).astype("f"), ren, start, ig, None); J, mask, show = {}, {}, {}
    for k in B:
        T = L["layer_" + k].astype("f"); N = min(len(T), size); f = len(T) // N; T = T.reshape(N, f, N, f, 3).mean((1, 3)); A = lin(np.asarray(C[k].resize((N, N), Image.LANCZOS), "f") / 255); S = L.get("shine_" + k); shiny = S is not None; S = S.astype("f").reshape(N, f, N, f).mean((1, 3)) if shiny else np.zeros((N, N), "f"); T, dye = paler(A, T, S); lamp = np.ones((N, N, 3), "f"); M = np.zeros((N, N), "f"); lit = np.zeros((N, N), bool)
        for name in dict.fromkeys(g[0] for g in paint if key(g) == k):
            m = Image.new("L", (N, N)); d = ImageDraw.Draw(m); [d.polygon([tuple(p) for p in u], fill=255, outline=255) for g in paint if g[0] == name and key(g) == k for u in g[3] * N]; c = np.asarray(m) > 0; s, tint, M[c] = split(T[c], A[c].max(-1)); lamp[c] = s * tint; lit |= c; J[name] = dict(**({"colour": k + "_colour.png"} if shiny and (S[c] > .02).sum() > 50 else {}), file=k + ".png", strength=round(s, 3), tint=[int(round(255 * v)) for v in tint])
        i = edt(~lit, return_distances=False, return_indices=True); mask[k] = np.round(M[tuple(i)] * 255) / 255; Image.fromarray((mask[k][::-1] * 255).astype("u1")).save(os.path.join(out, k + ".png"), optimize=True)
        if any(q["file"] == k + ".png" and "colour" in q for q in J.values()): A = dye(mask[k][..., None] * lamp)[tuple(i)]; Image.fromarray((srgb(A)[::-1] * 255 + .5).clip(0, 255).astype("u1")).save(os.path.join(out, k + "_colour.png"), optimize=True)
        for g in paint:
            if key(g) == k: q = J[g[0]]; show[g[0], k] = (A * mask[k][..., None] * q["strength"] * np.array(q["tint"]) / 255).astype("f")
    json.dump(J, open(os.path.join(out, "masks.json"), "w"), indent=1); P, on = draw(G, cam, show, 2, skip); P = srgb(np.clip(P.reshape(H, 2, W, 2, 3).mean((1, 3)), 0, 1)); on = on.reshape(H, 2, W, 2).mean((1, 3)); full = (on > .99) & (True if ig is None else ~ig); d = 255 * np.abs(P - R).mean(-1)[full]; Image.fromarray((255 * np.concatenate([R, P + .45 * (1 - on[..., None])], 1)).clip(0, 255).astype("u1")).save(os.path.join(out, "preview.png"))
    print(f"ROBLOX LIGHT {len(J)} parts, {len(B)} grey pictures, {d.mean():.1f} of 255 off the reference, {100 * (d > 25).mean():.1f} % of the points more than 25 off, if Roblox follows its formula. LOOK AT {os.path.join(out, 'preview.png')}"); return float(d.mean())
def test():
    r = np.random.default_rng(0); g = r.random(4000); s, t, m = split(g[:, None] * np.array([2., 1.6, 1.]), np.ones(4000)); assert np.allclose(t, [1, .8, .5]) and abs(s - 2) < .02 and np.abs(m * s - np.minimum(g * 2, s)).max() < .01
    A, T, S = np.array([[.5, .5, .08]] * 2), np.array([[.8] * 3] * 2), np.array([.3, 0]); L, dye = paler(A, T, S); C_ = dye(L); assert np.allclose(C_ * L, A * T + S[:, None], atol=1e-6) and np.allclose(C_[1], A[1]) and C_.max() <= 1; print("roblox_light.py OK")
if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: test(); sys.exit()
    k = dict(v.split("=", 1) for v in a[5:]); run(*a[:5], k.get("ignore"), k.get("skip", "Fx_"), int(k.get("size", 2048)))
