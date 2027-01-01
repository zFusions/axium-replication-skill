"""Find the colour and strength of each light that give back the colours of the reference. Light first, paint after.
1. blender -b lit.blend -P light.py -- passes.npz     renders every light and the world alone, from the scene camera, at strength as saved
2. python light.py passes.npz reference.png out.json [--apply scene.json] [--white x0,y0,x1,y1 ...]
--view alone (python light.py passes.npz reference.png x --view): tries Standard, AgX and its looks, Filmic, PBR Neutral, and says which one made the reference. Do it once, before anything else on a realistic render, with rough materials in place; write the answer in "view" of scene.json.
--apply writes the found lights into scene.json (sun, fill, sky), nothing to copy by hand: render again with scene.py, then judge with light_match.py.
Set the camera with camera.py and the sun with shadow.py first. The passes also store the colour curve of the scene (Standard, AgX, Filmic, exposure, look): the solve goes through it, so the view of scene.json must be the one of the reference. No glow, no bloom. Area lights and the Card_ panels of scene.py are solved too, shiny materials included, as long as their materials are right: then alternate with material_fit.py.
The solve only uses flat areas inside the subject and ignores outliers. The passes stay valid as long as model, materials and places do not change: --view, then --apply, on the same file. --ignore others.png: white on what is not the subject. --white: boxes of a surface known to be white or grey, weighted five times. --neutral: each lamp keeps its colour, only its strength is solved: for a subject of ONE strong colour (yellow plastic lacks blue, so a lamp comes out blue and nothing contradicts it); --neutral Key,Fill: those lamps only, the others keep a free colour (wood under white lamps and one blue rim lamp). COLOURED LAMPS says when to think of it.
Self-test: python light.py. Multiply each light colour by its gain. Read worst: one bad material there means a wrong base colour, not a wrong light."""
import sys; sys.dont_write_bytecode = True
import json, sys
import numpy as np
srgb = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.clip(v, 1e-9, None) ** (1 / 2.4) - .055)

TOP, LOW, SPAN = 40, 2. ** -11, 20      # the curve is stored on a cube of 40 steps, logarithmic from about 0 to 500
def curve(cube):
    """Function linear -> displayed, read from the stored cube. None: Standard."""
    if cube is None: return srgb
    from scipy.ndimage import map_coordinates
    cube = np.asarray(cube, float)      # stored in 32 bits: the tiny steps of the solver vanished in it and every lamp stayed where it was
    def f(v):
        v = np.asarray(v, float); i = np.clip((np.log2(np.maximum(v, 0) + LOW) + 11) / SPAN * (TOP - 1), 0, TOP - 1); q = np.moveaxis(i, -1, 0); return np.stack([map_coordinates(cube[..., c], q, order=1, mode="nearest") for c in range(3)], -1)
    return f

def same(a, names):
    """--neutral alone: True. --neutral Key,Fill: their places in the list."""
    if "--neutral" not in a: return False
    n = (a + ["--"])[a.index("--neutral") + 1]
    if n.startswith("--"): return True
    lost = set(n.split(",")) - set(names); assert not lost, f"--neutral: no lamp {sorted(lost)}, they are {names}"; return [names.index(q) for q in n.split(",")]
def fit(passes, alpha, ref, white=(), srgb=srgb, neutral=False):
    """passes K x H x W x 3 linear, ref H x W x 3 in 0..1 display values."""
    from scipy import ndimage as N
    from scipy.optimize import least_squares
    grad = lambda m: np.max([np.hypot(N.sobel(m[..., k], 0), N.sobel(m[..., k], 1)) for k in range(3)], 0); flat = N.binary_erosion(alpha > .98, iterations=2) & (N.maximum_filter(grad(ref), 3) < .35) & (N.maximum_filter(grad(srgb(passes.sum(0))), 3) < .5)      # white pixels count: they ask for at least that much light, and more costs nothing since both are cut at 1. Left out, the rim lights that burn a horn were turned down
    if flat.sum() < 200: raise ValueError(f"only {flat.sum()} flat pixels: check the camera and the mask")
    w = np.ones(flat.shape)
    for x0, y0, x1, y1 in white: w[y0:y1, x0:x1] = 5
    P, Y, w = passes[:, flat], ref[flat], w[flat][:, None]; pick = np.random.default_rng(0).permutation(len(Y))[:5000]; K = len(P); mix = lambda v, i: srgb(np.einsum("kc,knc->nc", np.exp(v).reshape(K, 3), P[:, i]))
    calm = 1.5 if white else .12 * len(pick) ** .5      # without a surface known to be white, a coloured light and a coloured material look the same: the light stays near neutral
    own, m = [], 0      # which unknown each channel reads: one for a lamp that keeps its colour, three for the others
    for k in range(K): one = neutral is True or bool(neutral) and k in neutral; own += [m] * 3 if one else [m, m + 1, m + 2]; m += 1 if one else 3
    wide = lambda v: v[own]
    def err(v):
        v = wide(v); g = v.reshape(K, 3); return np.concatenate([(w[pick] * (mix(v, pick) - Y[pick]) / .06).ravel(), calm * (g - g.mean(1, keepdims=True)).ravel(), .3 * v])      # a light stays near neutral unless the image insists
    r = least_squares(err, np.zeros(m), bounds=(-7, 4), loss="soft_l1", max_nfev=80); r = least_squares(err, r.x, bounds=(-7, 4), loss="cauchy", max_nfev=80); r.x = wide(r.x); e = np.abs(mix(r.x, slice(None)) - Y).mean(1) * 255; full = np.zeros(flat.shape); full[flat] = e; lab, n = N.label(N.uniform_filter(full, 9) > max(12, 2 * np.median(e)))
    big = sorted(((float(full[s][lab[s] == i].mean()), [s[1].start, s[0].start, s[1].stop, s[0].stop]) for i, s in enumerate(N.find_objects(lab), 1) if (lab[s] == i).sum() > 40), reverse=True)[:8]
    return np.exp(r.x).reshape(K, 3), float(np.median(e)), big

def apply(j, gains):
    """scene.json with each light multiplied by its gain; the strength carries the brightness, the colour stays at 1 or less."""
    lin = lambda c, k, g: [round(float(a * k * b), 5) for a, b in zip(c, g)]
    if "Sun" in gains and j.get("sun"): c = lin(j["sun"].get("color", [1, 1, 1]), j["sun"].get("strength", 3), gains["Sun"]); m = max(c) or 1; j["sun"].update(color=[round(v / m, 4) for v in c], strength=round(m, 4))
    for q, kind in [(q, "energy") for q in j.get("lights", [])] + [(q, "strength") for q in j.get("cards", [])]:
        n = q["name"] if kind == "energy" else "Card_" + q["name"]
        if n in gains: c = lin(q.get("color", [1, 1, 1]), q.get(kind, 100 if kind == "energy" else 1), gains[n]); m = max(c) or 1; q.update({"color": [round(v / m, 4) for v in c], kind: round(m, 4)})
    lost = set(gains) - {"Sun", "Fill", "WORLD"} - {q["name"] for q in j.get("lights", [])} - {"Card_" + q["name"] for q in j.get("cards", [])}; lost and print("NOT APPLIED, no such lamp in scene.json:", sorted(lost))
    if "WORLD" in gains and j.get("sky_image"): j["sky_strength"] = round(j.get("sky_strength", 1) * float(np.mean(gains["WORLD"])), 4)
    elif "WORLD" in gains: j.update(sky=lin(j.get("sky", [.5] * 3), j.get("sky_strength", 1), gains["WORLD"]), sky_strength=1)
    if "Fill" in gains and max(j.get("fill") or [0]) > 0: j["fill"] = lin(j["fill"], 1, gains["Fill"])
    return j

def coloured(gains):
    """Lamps the solve has tinted strongly."""
    return [f"{n} {[round(float(v / max(g)), 2) for v in g]}" for n, g in gains.items() if max(g) > .05 and min(g) < .55 * max(g)]

def veil(j, ref, alpha):
    """A bright sky shines on every face seen edge on, and a layer that multiplies can never take a shine off: the black joints of a chest came out grey."""
    if j.get("sky_image"): return ""
    lum = lambda a: np.asarray(a, float) @ [.2126, .7152, .0722]; sky = float(lum(j.get("sky", [.5] * 3)) * j.get("sky_strength", 1)); lin = np.where(ref <= .04045, ref / 12.92, ((ref + .055) / 1.055) ** 2.4); k = alpha > .99; low = float(np.quantile(lum(lin[k]), .02)) if k.sum() > 500 else 1.
    return f"VEIL the sky is at {sky:.2f} and the picture has true blacks ({low:.4f}): faces seen edge on will turn grey. Sky under .1, a lamp for what it lit, solve again" if sky > .12 and low < .004 else ""

def test():
    k_ = np.full((60, 60, 3), .4); k_[:20] = .01; assert veil(dict(sky=[.3] * 3), k_, np.ones((60, 60))) and not veil(dict(sky=[.05] * 3), k_, np.ones((60, 60))) and not veil(dict(sky=[.3] * 3), np.full((60, 60, 3), .4), np.ones((60, 60)))
    q = apply(dict(sun=dict(color=[1, .5, .5], strength=2), sky=[.2, .2, .4], sky_strength=.5), dict(Sun=[1, 2, 1], WORLD=[2, 1, 1])); assert q["sun"]["strength"] == 2 and q["sun"]["color"] == [1, 1, .5] and q["sky"] == [.2, .1, .2]
    y, x = np.mgrid[0:90, 0:90]; box = ((x // 30) + 3 * (y // 30)); rng = np.random.default_rng(1); base = rng.uniform(.2, .8, (9, 3))[box]; P = np.stack([base * rng.uniform(.05, .5, (9, 1))[box] for _ in range(3)]).astype(float); g = np.array([[1.4, 1.2, .9], [.5, .6, .8], [.9, .9, 1.0]])
    ref = srgb(np.einsum("kc,khwc->hwc", g, P)); got, e, _ = fit(P, np.ones((90, 90)), ref); assert e < 2.5, (e, got)
    y_ = np.stack([np.full((90, 90, 3), [.5, .5, .04]) * v[..., None] for v in (.2 + .6 * x / 90, .2 + .6 * y / 90)]); got, e, _ = fit(y_, np.ones((90, 90)), srgb(np.einsum("k,khwc->hwc", [1.3, .6], y_) + [0, 0, .012]), neutral=True); assert np.ptp(got, 1).max() < 1e-9 and np.abs(got[:, 0] - [1.3, .6]).max() < .1 and not coloured(dict(a=got[0])) and coloured(dict(Key=[.28, .27, 1])), got
    got, e, _ = fit(P, np.ones((90, 90)), ref, neutral=[0]); assert np.ptp(got[0]) < 1e-9, got; assert same(["x", "--neutral", "Fill"], ["Key", "Fill"]) == [1] and same(["--neutral", "--apply"], []) is True and same([], []) is False
    ref[30:60, 30:60] = [.9, .1, .1]; got, e, worst = fit(P, np.ones((90, 90)), ref); assert e < 3.5 and worst and worst[0][1][0] in range(25, 36), (e, worst)      # a wrong material is reported, not absorbed
    t = 2. ** (np.arange(TOP) / (TOP - 1) * SPAN - 11) - LOW; c = np.stack(np.meshgrid(t, t, t, indexing="ij"), -1); f = curve(np.clip(srgb(c / (1 + c)), 0, 1)); v = np.array([[.02, .2, 1.], [3, .5, .1]]); assert np.abs(f(v) - srgb(v / (1 + v))).max() < .01
    ref = f(np.einsum("kc,khwc->hwc", g, P)); got, e, _ = fit(P, np.ones((90, 90)), ref, (), f); assert e < 2.5, (e, got)
    ref = np.minimum(f(np.einsum("kc,khwc->hwc", g * [[6], [1], [1]], P)), 1); got, e, _ = fit(P, np.ones((90, 90)), ref, (), curve(np.clip(srgb(c), 0, 1).astype("f"))); assert abs(np.log(got)).max() > .2, got      # a curve kept in 32 bits must not freeze the lamps
    q = apply(dict(lights=[dict(name="Key", energy=10, color=[1, 1, 1])], cards=[dict(name="W", strength=2)]), dict(Key=[2, 1, 1], Card_W=[3, 3, 3])); assert q["lights"][0]["energy"] == 20 and q["cards"][0]["strength"] == 6
    print("light.py OK")

def store_curve(S, tmp):
    """The colour curve of the scene as a cube, whatever the view: a picture of known values saved through it."""
    import bpy, os
    t = (2. ** (np.arange(TOP) / (TOP - 1) * SPAN - 11) - LOW).astype("f"); g = np.stack(np.meshgrid(t, t, t, indexing="ij"), -1).reshape(-1, 3); i = bpy.data.images.new("curve", TOP * TOP, TOP, float_buffer=True, alpha=False); i.colorspace_settings.name = "Linear Rec.709"; i.pixels.foreach_set(np.concatenate([g, np.ones((len(g), 1), "f")], 1).ravel()); s = S.render.image_settings; s.file_format = "PNG"; s.color_mode = "RGB"; s.color_depth = "16"; i.save_render(tmp, scene=S); j = bpy.data.images.load(tmp, check_existing=False); j.colorspace_settings.name = "Non-Color"; a = np.empty(TOP ** 3 * 4, "f"); j.pixels.foreach_get(a); bpy.data.images.remove(i); bpy.data.images.remove(j); os.remove(tmp); return a.reshape(TOP, TOP, TOP, 4)[..., :3]

def render(out):
    import bpy, os
    S = bpy.context.scene; cube = store_curve(S, os.path.abspath(out) + ".png"); V = S.view_settings; old = V.view_transform, V.look, V.exposure, V.gamma; views = {}
    for v, l in (("Standard", "None"), ("AgX", "None"), ("AgX", "AgX - Medium High Contrast"), ("AgX", "AgX - High Contrast"), ("AgX", "AgX - Punchy"), ("Filmic", "None"), ("Khronos PBR Neutral", "None")):
        try: V.view_transform = v; V.look = l; V.exposure = 0; V.gamma = 1; views[f"view:{v}|{l}"] = store_curve(S, os.path.abspath(out) + ".png").astype("f2")
        except TypeError: pass      # this Blender does not have that view
    V.view_transform = old[0]; V.look, V.exposure, V.gamma = old[1:]; W, H = S.render.resolution_x, S.render.resolution_y; tmp = os.path.abspath(out) + ".exr"; S.render.resolution_percentage = 100; S.render.film_transparent = True; S.render.image_settings.file_format = "OPEN_EXR"; S.render.image_settings.color_mode = "RGBA"; S.render.image_settings.color_depth = "32"; S.use_nodes = False; S.render.use_compositing = False
    lights = [o for o in S.objects if (o.type == "LIGHT" or o.name.startswith("Card_")) and not o.hide_render]; world = S.world; black = bpy.data.worlds.new("black"); black.use_nodes = True; black.node_tree.nodes["Background"].inputs[1].default_value = 0; res, names = [], []
    def shot():
        S.render.filepath = tmp; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(tmp, check_existing=False); a = np.empty(W * H * 4, "f"); i.pixels.foreach_get(a); bpy.data.images.remove(i); os.remove(tmp); return a.reshape(H, W, 4)[::-1]
    for one in ([None] if world else []) + lights:
        for o in lights: o.hide_render = o is not one
        S.world = world if one is None else black; a = shot(); res.append(a[..., :3]); names.append("WORLD" if one is None else one.data.name if one.type == "LIGHT" and one.name != "Sun" else one.name)      # a lamp called Rim beside a part called Rim is Rim.001 as an object, never as a lamp
    np.savez(out, passes=np.stack(res), alpha=a[..., 3], names=np.array(names), cube=cube, **views); print("passes", names, "view", S.view_settings.view_transform)

if __name__ == "__main__":
    if "--" in sys.argv and "bpy" in sys.modules: render(sys.argv[sys.argv.index("--") + 1])
    elif len(sys.argv) == 1: test()
    else:
        from PIL import Image
        a = sys.argv[1:]; z = np.load(a[0]); im = Image.open(a[1]).convert("RGB")
        if im.size != z["alpha"].shape[::-1]: sys.exit(f"render the passes at the size of the reference: {im.size} against {z['alpha'].shape[::-1]}")
        if "--ignore" in a: z = {k: z[k] for k in z.files}; z["alpha"] = np.where(np.asarray(Image.open(a[a.index("--ignore") + 1]).convert("L")) > 127, 0, z["alpha"])
        if "--view" in a:      # which colour curve made the reference: the one that leaves the smallest gap
            t = sorted((fit(z["passes"].astype(float), z["alpha"], np.asarray(im) / 255., (), curve(z[k].astype(float)))[1], k[5:]) for k in list(z) if k.startswith("view:")); [print(f"{e:6.2f}  {k}") for e, k in t]; print("close scores, under 15 % apart: not proven, look at the brightest highlights (white and hard: Standard; coloured light turning white slowly: AgX)" if t[1][0] < 1.15 * t[0][0] else f"take {t[0][1]}"); sys.exit()
        g, e, worst = fit(z["passes"].astype(float), z["alpha"], np.asarray(im) / 255., [list(map(int, b.split(","))) for b in a[a.index("--white") + 1:] if "," in b] if "--white" in a else (), curve(z["cube"] if "cube" in z else None), same(a, z["names"].tolist())); r = dict(gains={n: v.round(3).tolist() for n, v in zip(z["names"].tolist(), g)}, median_off_255=round(e, 1), worst=[dict(off=round(o), box=b) for o, b in worst]); json.dump(r, open(a[2], "w"), indent=1); print(json.dumps(r, indent=1))
        if c := coloured(r["gains"]): print("COLOURED LAMPS " + ", ".join(c) + ": is that colour SEEN on something grey or white in the picture? If not, the paint lacks it and nothing measured it: put the lamps back as they were, then --neutral")
        if "--apply" in a: p = a[a.index("--apply") + 1]; j = apply(json.load(open(p, encoding="utf8")), r["gains"]); json.dump(j, open(p, "w"), indent=1); print("written in", p); v = veil(j, np.asarray(im) / 255., z["alpha"]); v and print(v)
