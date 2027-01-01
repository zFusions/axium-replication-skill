"""Is the LIGHT the same as in the reference? Shapes left aside: soft brightness and colour, highlights, blacks, ground shadow, setting. Shapes and drawing: two_way.py and patches.py.
python light_match.py reference.png render.png mask.png out.png [--shadow shadow.png] [--ignore others.png] [--limit 4] [--gain setting_gain.npy --cast shadow_cast.png]
mask: the subject alone (scene.py mask=). shadow: white where the reference ground is in shadow (the one of shadow.py). ignore: white on other characters, interface, scenery left out on purpose; without it they count as faults.
out.png: reference, render, map. Blue: the render is darker, red: lighter, white: the same. out.json: one line per zone, write a verdict in each (fixed, or why it stays). The gate reads it.
--gain: LAST, once shadow.py says the model throws the right shadow (.7 shared or more, red and blue explained). Writes the correction of the SETTING only (ground and sky, never the subject) for the view of the reference: soft tones, plus the outline of the traced shadow. Put its name in "setting_gain" of scene.json and render again; a second run improves the same file. Say to the person that the ground of this view is traced. In a game the engine draws its own shadow.
--cast: shadow of the model, the _cast.png of shadow.py, used where the subject or an ignored part hides the ground. Without it the shadow is cut there.
Order: 1. setting and ground shadow, 2. subject, 3. highlights and blacks. The eye judges the whole picture: a good model on a wrong ground looks wrong.
Exit 2 when the light is not the same. Self-test: python light_match.py"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as N
from patches import load_mask
from two_way import sha
Y = np.array([.2126, .7152, .0722])

def soft(d, m, s):
    """Mean of d around each pixel, counting only the pixels of m."""
    w = N.gaussian_filter(m.astype(float), s); f = lambda z: N.gaussian_filter(z * m, s) / np.maximum(w, .05); return f(d) if d.ndim == 2 else np.dstack([f(d[..., k]) for k in range(d.shape[2])])
def edge(l, sh, ok, r=14):
    """Mean brightness against the distance to the shadow edge (inside below 0), depth of the shadow and width of its edge in pixels."""
    d = np.where(sh, .5 - N.distance_transform_edt(sh), N.distance_transform_edt(~sh) - .5); c = [l[ok & (d >= k) & (d < k + 1)] for k in range(-r, r)]
    while r > 5 and min(map(len, c)) < 15: r -= 1; c = c[1:-1]      # thin shadow: measure closer to its edge
    if min(map(len, c)) < 15: return None
    p = np.array([np.median(q) for q in c]); a, b = p[:4].mean(), p[-4:].mean()
    q = N.gaussian_filter(l, .7); g = N.maximum_filter(np.where(ok, np.hypot(N.sobel(q, 0), N.sobel(q, 1)) / 8, 0), 9); near = ok & (np.abs(d) < 1)      # steepest slope near the edge: a shadow moved by 2 px is not a softer one
    return dict(inside=round(a, 1), outside=round(b, 1), depth=round(a / b, 3), width_px=round(float((b - a) / max(np.median(g[near]), .1)), 1) if b - a >= 5 else 0)

def compare(ref, new, m, ignore=None, shadow=None, limit=4.):
    a, b = ref.astype(float), new.astype(float); la, lb = a @ Y, b @ Y; h, w = m.shape; s = max(3, w * .01); free = ~m if ignore is None else ~m & ~ignore; free &= ~N.binary_dilation(m, iterations=3); zones, D = [], np.zeros((h, w)); r = {}; inner = N.binary_erosion(m); inner = inner if inner.sum() > 200 else m      # on the outline the picture is half background: a matter of shape, for edges.py. Its gap is written, never refused
    if (m & ~inner).any(): r["outline"] = dict(median=round(float(np.median((lb - la)[m & ~inner])), 1), pixels=1)
    for name, z, lim in (("subject", inner, limit), ("setting", free, limit * 1.5)):
        if z.sum() < 200: continue
        d = soft(lb - la, z, s); D = np.where(z, d, D); r[name] = dict(median=round(float(np.median(d[z])), 1), p95=round(float(np.percentile(np.abs(d[z]), 95)), 1), limit=lim); lab, n = N.label((np.abs(d) > lim) & z)
        for i, q in enumerate(N.find_objects(lab), 1):
            k = lab[q] == i
            if k.sum() > (s * s): zones.append((float(np.abs(d[q][k]).sum()), dict(where=name, box=[q[1].start, q[0].start, q[1].stop, q[0].stop], render="darker" if d[q][k].mean() < 0 else "lighter", gap=round(float(d[q][k].mean()), 1), reference_rgb=a[q][k].mean(0).round().astype(int).tolist(), render_rgb=b[q][k].mean(0).round().astype(int).tolist(), verdict="")))
    qa, qb = N.gaussian_filter(la, 1.2), N.gaussian_filter(lb, 1.2)      # grain is not contrast
    for t, k in (("blacks", (1, 5)), ("middle", (50,)), ("highlights", (95, 99))): r[t] = {f"p{i}": [round(float(np.percentile(x[m], i)), 1) for x in (qa, qb)] for i in k}
    if shadow is not None and shadow.any(): r["ground_shadow"] = dict(reference=edge(la, shadow, free), render=edge(lb, shadow, free))
    why = [f"{n}: p95 of the gap {r[n]['p95']}, limit {r[n]['limit']}" for n in ("subject", "setting") if n in r and r[n]["p95"] > r[n]["limit"]]
    why += [f"{t} {k}: {x} in the reference, {y} in the render" for t in ("blacks", "highlights") for k, (x, y) in r[t].items() if abs(x - y) > limit * 1.5]
    g = r.get("ground_shadow", {})
    if g and g["reference"] and g["render"]:
        x, y = g["reference"], g["render"]
        if abs(x["depth"] - y["depth"]) > .06: why.append(f"ground shadow {'too light' if y['depth'] > x['depth'] else 'too dark'}: {y['depth']} of the lit ground, {x['depth']} in the reference")
        if abs(x["width_px"] - y["width_px"]) > 2.5: why.append(f"edge of the ground shadow {y['width_px']} px wide, {x['width_px']} in the reference: change the angle of the sun, or the blur")
    r.update(why=why, ok=not why, zones=[z for _, z in sorted(zones, key=lambda t: -t[0])[:25]]); return r, D

def gain(ref, new, m, ignore, old=None, shadow=None, cast=None):
    """Linear factor per pixel that brings the ground and the sky to the reference. Averaged apart inside and outside the traced shadow, so its edge stays clean and no drawing is copied; filled under the subject and the ignored parts, where the shadow of the model (cast) completes the traced one."""
    lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); free = ~N.binary_dilation(m, iterations=2 if shadow is not None else max(4, m.shape[1] // 100)) & (True if ignore is None else ~ignore); s = max(3, m.shape[1] * .012); full = np.zeros(m.shape, bool) if shadow is None else np.where(free | (cast is None), shadow, cast).astype(bool); out = []
    for side in (full, ~full):
        k = free & N.binary_erosion(side, iterations=2)
        if k.sum() < 50: out.append(np.zeros(ref.shape)); continue
        a, b = (soft(lin(x / 255.), k, s) for x in (ref, new)); g = np.log((a + .001) / (b + .001)); w = N.gaussian_filter(k.astype(float), s); near = np.clip(w / .3, 0, 1)[..., None]; wide = np.median(g[k], 0); far = soft(g, k, 5 * s); q = np.clip(N.gaussian_filter(k.astype(float), 5 * s) / .05, 0, 1)[..., None]; out.append(g * near + (far * q + wide * (1 - q)) * (1 - near))
    e = edge(ref.astype(float) @ Y, shadow, free) if shadow is not None else None; t = N.gaussian_filter(full.astype(float), max(.6, (e or {}).get("width_px", 2.) / 3))[..., None]
    return np.exp(np.clip(out[0] * t + out[1] * (1 - t) + (0 if old is None else np.log(old)), np.log(.02), np.log(8))).astype("f")

def picture(ref, new, D, ignore, out, r):
    from PIL import ImageDraw
    f = D * 10; o = np.full((*D.shape, 3), 245.); o[..., 0] -= np.clip(-f, 0, 245); o[..., 2] -= np.clip(f, 0, 245); o[..., 1] -= np.clip(abs(f), 0, 245)
    if ignore is not None: o[ignore] = 170
    h, w = D.shape; im = Image.new("RGB", (3 * w + 20, h)); [im.paste(Image.fromarray(np.clip(x, 0, 255).astype("u1")), (k * (w + 10), 0)) for k, x in enumerate((ref, new, o))]; d = ImageDraw.Draw(im)
    for k, z in enumerate(r["zones"]): b = z["box"]; d.rectangle([b[0] + 2 * w + 20, b[1], b[2] + 2 * w + 20, b[3]], outline="black"); d.text((b[0] + 2 * w + 23, b[1] + 1), str(k), fill="black")
    im.save(out)

def test():
    y, x = np.mgrid[:240, :320]; ref = np.dstack([120 + 40 * np.sin(x / 40), 100 + 30 * np.sin(y / 30), 90 + 0. * x]); m = np.hypot(x - 160, y - 90) < 60; sh = (y > 180) & (x > 60) & (x < 260); ref = ref * np.where(N.gaussian_filter(sh.astype(float), 2)[..., None] > 0, 1 - .5 * N.gaussian_filter(sh.astype(float), 2)[..., None], 1); ref = ref.clip(0, 255); go = lambda n, **k: compare(ref, n, m, shadow=sh, **k)[0]
    assert go(ref)["ok"] and go(ref + np.random.default_rng(0).normal(0, 9, ref.shape))["ok"]      # grain is not a light fault
    n = ref.copy(); n[60:110, 130:180] -= 12; r = go(n); assert not r["ok"] and r["zones"][0]["render"] == "darker" and r["zones"][0]["where"] == "subject", r
    n = ref.copy(); n[:60, 250:] += 40; assert not go(n)["ok"] and go(n, ignore=(y < 70) & (x > 240))["ok"]
    n = ref.copy(); n[sh] *= 1.25; assert any("too light" in w for w in go(n)["why"]); hard = ref.copy(); hard[~m] = (np.dstack([120 + 40 * np.sin(x / 40), 100 + 30 * np.sin(y / 30), 90 + 0. * x]) * np.where(sh, .5, 1)[..., None])[~m]; q = go(hard)["ground_shadow"]; assert q["reference"]["width_px"] > q["render"]["width_px"], q
    n = ref.copy(); n[~m] *= .8; lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); g = gain(ref, n, m, None); z = lin(n / 255.) * g; z = np.where(z <= .0031308, z * 12.92, 1.055 * z ** (1 / 2.4) - .055) * 255; assert not go(n)["ok"] and go(np.where(m[..., None], n, z))["setting"]["p95"] < 2
    flat = np.where(m[..., None], ref, np.dstack([120 + 40 * np.sin(x / 40), 100 + 30 * np.sin(y / 30), 90 + 0. * x])); g = gain(ref, flat, m, None, None, sh); z = lin(flat / 255.) * g; z = np.where(z <= .0031308, z * 12.92, 1.055 * z ** (1 / 2.4) - .055) * 255; r = go(np.where(m[..., None], flat, z)); assert not go(flat)["ok"] and r["ok"] and r["setting"]["p95"] < 3, r      # a ground drawn without any shadow gets it back
    print("light_match.py OK")

if __name__ == "__main__":
    a = sys.argv[1:]; opt = lambda k: a[a.index(k) + 1] if k in a else None
    if not a: test(); sys.exit()
    R = Image.open(a[0]).convert("RGB"); B = Image.open(a[1]).convert("RGB")
    if B.width * R.height != B.height * R.width: sys.exit("the render and the reference do not have the same shape")
    x, y = np.asarray(R), np.asarray(B.resize(R.size, Image.BOX)); m = load_mask(a[2], R.size); q = lambda k: load_mask(opt(k), R.size) if opt(k) else None; ig = q("--ignore"); r, D = compare(x, y, m, ig, q("--shadow"), float(opt("--limit") or 4)); picture(x, y, D, ig, a[3], r)
    r.update(reference_sha=sha(a[0]), render_sha=sha(a[1])); json.dump(r, open(os.path.splitext(a[3])[0] + ".json", "w"), indent=1); print(json.dumps({k: v for k, v in r.items() if k not in ("zones", "reference_sha", "render_sha")}, indent=1))
    if opt("--gain"): p = opt("--gain"); np.save(p, gain(x, y, m, ig, np.load(p) if os.path.exists(p) else None, q("--shadow"), q("--cast")))
    for k, z in enumerate(r["zones"][:12]): print(k, z["where"], z["box"], z["render"], z["gap"], "reference", z["reference_rgb"], "render", z["render_rgb"])
    sys.exit(0 if r["ok"] else 2)
