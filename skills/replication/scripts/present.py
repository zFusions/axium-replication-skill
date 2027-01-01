"""The boards given to the person at the end, always the same look: every picture that leaves this skill wears it. round.py --final makes them.
python present.py state.json out/show out/render.png out          1-compare.png and 3-sides.png; explode.py writes 2-parts.png with the same frame, roblox.py writes LIGHT.md
python present.py state.json --row out.png "BEFORE" a.png "AFTER" b.png ["small words" after a "|" in a label]          any other pictures to show, a correction for instance, in the same frame
1. the reference | our model in the same light | the same model without any shadow     2. the eight sides, in the light of the reference     3. the parts, without shadows
state.json: "subject": "Knight" (title). "front": [0,-1,0]: where the subject faces, when the picture was taken from an angle. A thing without a front (barrel, crate, drill): its longest or richest side. Boards, cards and part names are in English, whatever the language of the person: only the talk is in theirs. The look is Axium, for these FINAL boards only: a deep blue lit from above, a fine frame that fades, the white A, a hairline, the title in spaced Montserrat, a small A and AXIUM at the bottom right. Nothing else: no pattern, no second colour. A label stands above each picture and hides nothing, a white bar before the reference, a light blue one before ours. Nothing is ever written on the reference or on the model. Working pictures (sheet, pairs, turn, roots) stay plain. The wall behind a cut out model is snow or night, whichever its outline stands out from most. On the sides, a turntable drawn in the true perspective of each view, its coloured mark is the front.
Never put a drawn, retouched or enlarged-by-AI picture here: the reference is the file received, the rest are renders of the export.
Self-test: python present.py"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
T = dict(copy="1:1 copy of the reference", ref="REFERENCE", ref2="the picture you gave", same="OUR MODEL", same2="same light, same shadows", plain="OUR MODEL", plain2="no shadows: the file you get", sides="Every side, in the light of the reference", parts="PARTS", parts2="{n} parts to move, swap or animate", whole="ASSEMBLED", views=["FRONT", "FRONT RIGHT", "RIGHT", "BACK RIGHT", "BACK", "BACK LEFT", "LEFT", "TOP"], deduced="Sides the reference does not show are deduced from the ones it shows.", facts="{o} objects     {t} triangles",
 light="Shadows come from the light, not from the model. For the middle picture in your game, give LIGHT.md and model.glb to your agent.")

HERE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")
WHITE, PALE, SKY, BLUE, NIGHT = (255, 255, 255), (196, 214, 252), (128, 184, 255), (47, 107, 255), (7, 11, 24)
def font(z, thin=False):
    F = ImageFont.truetype(os.path.join(HERE, "Montserrat.ttf"), int(z)); F.set_variation_by_axes([500 if thin else 600]); return F
def spaced(d, x, y, text, F, fill, track):
    """Letters with air between them, middle at y. Returns the end."""
    for c in text: d.text((x, y), c, font=F, fill=fill, anchor="lm"); x += F.getlength(c) + track
    return x - track
def logo(h, fill=WHITE):
    a = Image.open(os.path.join(HERE, "axium-a.png")).convert("L"); a = a.resize((round(h * a.width / a.height), int(h)), Image.LANCZOS); i = Image.new("RGBA", a.size, (*fill, 0)); i.putalpha(a); return i
def oklab(a):
    a = np.asarray(a, float) / 255; a = np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4); m = np.cbrt(a @ np.array([[.4122, .2119, .0883], [.5363, .6807, .2817], [.0514, .1074, .6300]])); return m @ np.array([[.2105, 1.9780, .0259], [.7936, -2.4286, .7828], [-.0041, .4506, -.8087]])
def palette(im):
    """im: the model alone on transparent, without shadows. The wall it stands out from most, by its outline."""
    a = np.asarray(im.convert("RGBA").resize((260, max(1, 260 * im.height // im.width)))).astype(float); m = a[..., 3] > 200; edge = m & ~np.all([np.roll(m, d, x) for x in (0, 1) for d in (-2, 2)], 0); edge = edge if edge.any() else np.ones_like(m); o = oklab(a[..., :3][edge])[:, 0]; snow = np.quantile(np.abs(o - .93), .2) >= np.quantile(np.abs(o - .27), .2)
    wall = dict(panel=(240, 245, 255), panel2=(196, 212, 243), rim=(160, 181, 224), accent=BLUE) if snow else dict(panel=(35, 52, 98), panel2=(13, 20, 46), rim=(66, 88, 146), accent=SKY)
    return dict(wall, deep=(6, 20, 92), ink=(10, 26, 84), line=(142, 178, 255), text=WHITE, soft=PALE)

def backing(W, H, p):
    """The ground every board shares: blue, one soft light above, darker low corners, a fine frame that fades downwards."""
    y, x = np.mgrid[:H, :W].astype("f4"); a = np.zeros((H, W, 3), "f4") + (18, 56, 190)
    for cx, cy, rx, ry, c, k in ((.5, -.24, .5, .76, (62, 128, 255), 1.), (.5, -.24, .21, .36, SKY, .40), (0, 1, .38, .62, (6, 20, 92), .65), (1, 1, .38, .62, (6, 20, 92), .65)):
        g = (np.exp(-((x / W - cx) / rx) ** 2 - ((y / H - cy) / ry) ** 2) * k)[..., None]; a = a * (1 - g) + np.array(c, "f4") * g
    e = np.zeros((H, W), bool); e[24:H - 24, 24:W - 24] = True; e[26:H - 26, 26:W - 26] = False; a = np.where(e[..., None], a + (np.array((210, 228, 255), "f4") - a) * (.42 - .30 * y / H)[..., None], a); a += np.random.default_rng(0).normal(0, 1.2, (H, W, 1)); return Image.fromarray(a.clip(0, 255).astype("u1")).convert("RGBA")
def panel(w, h, p):
    """A studio wall: a wide pool of light behind the subject, darker corners."""
    y, x = np.mgrid[:h, :w]; r = np.hypot((x / w - .5) * min(w / h, 1.6), y / h - .44); t = np.clip(r / .78, 0, 1)[..., None]; t = t * t * (3 - 2 * t); a = np.array(p["panel"]) * (1 - t) + np.array(p["panel2"]) * t; a += np.random.default_rng(0).uniform(-.6, .6, (h, w, 1)); return Image.fromarray(a.clip(0, 255).astype("u1")).convert("RGBA")      # a grain finer than the eye: no bands in the grey
def header(K, p, title, sub, right="", m=60):
    d = ImageDraw.Draw(K); A = logo(84); K.alpha_composite(A, (int(m), 58)); x = m + A.width + 34; bell = Image.fromarray((np.sin(np.linspace(0, np.pi, 112))[:, None].repeat(2, 1) * 205).astype("u1")); K.paste(WHITE, (int(x), 44), bell); x += 40; R = font(27, True); end = K.width - m - d.textlength(right, font=R) - 60; z = 58
    while z > 24 and x + sum(font(z).getlength(c) + z * .24 for c in title.upper()) > end: z -= 2
    spaced(d, x, 82, title.upper(), font(z), WHITE, z * .24); d.text((x + 2, 131), sub, font=font(27, True), fill=PALE, anchor="lm"); d.text((K.width - m, 82), right, font=R, fill=PALE, anchor="rm"); return 214
def tab(K, x, y, big, small, p, kind="ours", z=27):
    """The label, above its picture: it hides nothing of the subject. A white bar: the reference; light blue: ours; no bar: the rest."""
    d = ImageDraw.Draw(K); y -= 27; bar = dict(ref=WHITE, ours=SKY).get(kind); x += 3; bar and d.rectangle([x, y - 13, x + 4, y + 13], fill=bar); x = spaced(d, x + (18 if bar else 0), y, big, font(z), WHITE, z * .10); small and d.text((x + 20, y + 1), small, font=font(z * .86, True), fill=PALE, anchor="lm")
def frame(K, x, y, w, h, p, kind="ours", ticks=True): ImageDraw.Draw(K).rectangle([x - 2, y - 2, x + w + 1, y + h + 1], outline=dict(ref=WHITE, ours=SKY, other=p["line"])[kind], width=2)
def shade(K, x, y, w, h):
    """The soft shadow under a picture."""
    s = Image.new("L", (w + 160, h + 160)); s.paste(120, (80, 80, w + 80, h + 80)); K.paste((3, 10, 52), (int(x) - 80, int(y) - 58), s.filter(ImageFilter.GaussianBlur(26)))
def footer(K, p, text, sun=True, m=60):
    d = ImageDraw.Draw(K); y = K.height - 66; cx = m + 14
    if sun and text:      # this line is about the light
        d.ellipse([cx - 7, y - 7, cx + 7, y + 7], fill=WHITE)
        for k in range(8): a = k * np.pi / 4; d.line([cx + 11 * np.cos(a), y + 11 * np.sin(a), cx + 16 * np.cos(a), y + 16 * np.sin(a)], fill=WHITE, width=2)
    F = font(24); w = sum(F.getlength(c) + 9 for c in "AXIUM") - 9; x = K.width - m - w; room = x - 110 - m - (44 if sun else 0); z = 26
    while text and font(z, True).getlength(text) > room and z > 14: z -= 1      # a tall picture leaves a narrow board: the line never runs under the mark
    d.text((m + (44 if sun else 0), y), text, font=font(z, True), fill=PALE, anchor="lm"); spaced(d, x, y, "AXIUM", F, WHITE, 9); A = logo(26); K.alpha_composite(A, (int(x - A.width - 16), y - 13))
def facts(home, J=None):
    f = os.path.join(home, "out/pieces/pieces.json")
    if not J and not os.path.isfile(f): return ""
    J = J or json.load(open(f, encoding="utf8")); return T["facts"].format(o=J["objects"], t=f"{J['triangles']:,}")
def row(items, out, title, sub, p, right="", foot="", sun=True):
    """items: [(picture, label, small words, ref | ours | other)], all of the same proportions. A transparent picture stands before the studio wall."""
    n = len(items); a = items[0][0].width / items[0][0].height; m, g = 60, 46; ph = int(min(1180, (3000 - 2 * m - (n - 1) * g) / n / a)); pw = int(ph * a); W = max(n * pw + (n - 1) * g + 2 * m, 2240); x0 = (W - n * pw - (n - 1) * g) // 2; K = backing(W, 214 + ph + 128, p); y = header(K, p, title, sub, right, x0)
    for i in range(n): shade(K, x0 + i * (pw + g), y, pw, ph)      # all the shadows first: none falls on a picture
    for i, (im, big, small, kind) in enumerate(items):
        z = panel(pw, ph, p); z.alpha_composite(im.convert("RGBA").resize((pw, ph), Image.LANCZOS)); x = x0 + i * (pw + g); K.paste(z, (x, y)); frame(K, x, y, pw, ph, p, kind); tab(K, x - 3, y, big, small if pw > 600 else "", p, kind)
    footer(K, p, foot, sun, x0)
    K.convert("RGB").save(out); return K.size
def compare(ref, render, plain, out, s, p, home="."): return row([(Image.open(ref).convert("RGB"), T["ref"], T["ref2"], "ref"), (Image.open(render).convert("RGB"), T["same"], T["same2"], "ours"), (Image.open(plain), T["plain"], T["plain2"], "other")], out, s.get("subject", "3D model"), T["copy"], p, facts(home), T["light"])
def side(folder, i):
    """One view. Where the reference never measured the light, the render with traced shadows takes over."""
    f = lambda k: os.path.join(folder, f"{i}{k}.png"); a = Image.open(f("")).convert("RGBA")
    if os.path.isfile(f("_k")): k = np.asarray(Image.open(f("_k")).convert("RGBA")); a = Image.composite(Image.open(f("_b")).convert("RGBA"), a, Image.fromarray((k[..., 0] * (k[..., 3] / 255.)).astype("u1")).filter(ImageFilter.GaussianBlur(1.5)))
    return a
def level(I, near):
    """A side in its own shadow is not a darker model: each side gets the brightness of the one the picture shows, within a third. Colour by colour: a side with more black on it is not a dark side."""
    def solid(a): v = np.asarray(a, float); v = v[v[..., 3] > 200][:, :3]; return v.max(1), v[:, :2] / np.maximum(v.sum(1), 1)[:, None]
    v, c = solid(I[near]); q = np.round(24 * c) @ [100, 1]; C = []
    for k in sorted(np.unique(q), key=lambda k: -(q == k).sum()):      # the main tints of the picture, largest first
        m = np.median(c[q == k], 0)
        if (q == k).mean() > .04 and all(np.abs(m - o).max() > .035 for o in C): C.append(m)
    def groups(a): v, c = solid(a); d = np.stack([np.abs(c - m).max(1) for m in C] or [np.ones(len(c))], 1); w = d.argmin(1); near_ = d.min(1) < .05; return {k: ((near_ & (w == k)).mean(), np.median(v[near_ & (w == k)])) for k in range(len(C)) if (near_ & (w == k)).mean() > .03}
    A = groups(I[near])
    for i, a in enumerate(I):
        if i == near: continue
        B = groups(a); both = [(min(A[k][0], B[k][0]), A[k][1] / max(B[k][1], 1)) for k in A if k in B]
        if not both: continue
        g = float(np.clip(np.exp(np.average(np.log([max(r, .01) for _, r in both]), weights=[w for w, _ in both])) ** 2.2, .75, 1.6)); v = np.asarray(a).copy(); v[..., :3] = (255 * np.clip((v[..., :3] / 255.) ** 2.2 * g, 0, 1) ** (1 / 2.2)).astype("u1"); I[i] = Image.fromarray(v)
    return I
def turntable(z, x, y, r, tilt, turned, p):
    """The disc the model stands on, at 3 times then reduced. turned: degrees between the camera and the front of the model."""
    q = 3; t = Image.new("RGBA", (z.width * q, z.height * q)); d = ImageDraw.Draw(t); e = lambda k, b=0: [(x - r * k) * q, (y + b - r * k * tilt) * q, (x + r * k) * q, (y + b + r * k * tilt) * q]; pt = lambda a, k: ((x - np.sin(a) * r * k) * q, (y + np.cos(a) * r * k * tilt) * q); edge = 9 * (1 - tilt); d.ellipse(e(1, edge), fill=(*p["rim"], 255)); d.ellipse(e(1), fill=(*p["panel"], 255)); d.ellipse(e(.93), outline=(*p["rim"], 150), width=q)
    for k in range(72): a = np.radians(5 * k + turned); d.line([pt(a, .955 if k % 9 else .93), pt(a, .985)], fill=(*p["rim"], 220), width=q if k % 9 else 2 * q)
    a = np.radians(turned + np.linspace(-7, 7, 15)); d.polygon([pt(v, 1) for v in a] + [pt(v, .90) for v in a[::-1]], fill=(*p["accent"], 255)); z.alpha_composite(t.resize(z.size, Image.LANCZOS))
def around(folder, out, s, p, home="."):
    I = [side(folder, i) for i in range(8)]; V = json.load(open(os.path.join(folder, "show.json"))); [v.update(tilt=max(v["tilt"], .06)) for v in V["views"]]; I = level(I, V.get("near", 0)); S = I[0].width; tb = I[7].getchannel("A").getbbox(); lying = tb[3] - tb[1] > 1.25 * (tb[2] - tb[0]); v = V["views"][7]
    if lying: I[7] = I[7].transpose(Image.ROTATE_270); v["x"], v["y"] = 1 - v["y"], v["x"]      # long subject: seen from the top lying down, front to the left as in RIGHT
    box = [i.getchannel("A").point(lambda v: 255 * (v > 30)).getbbox() for i in I]; low = [v["y"] * S + V["r"] * S * v["tilt"] for v in V["views"]]; bw, bh = max(max(b[2] - b[0] for b in box), 2 * V["r"] * S), max(max(b[3], l) - b[1] for b, l in zip(box[:7], low)); m, g, W = 60, 28, 2760; cw = (W - 2 * m - 3 * g) // 4; k = min(cw * .90 / bw, 760 / bh); ch = int(max(bh * k + 130, 460)); K = backing(W, 214 + 2 * ch + g + 34 + 118, p); y0 = header(K, p, s.get("subject", "3D model"), T["sides"], facts(home)); wall = panel(cw, ch, p)
    for i in range(8): shade(K, m + i % 4 * (cw + g), y0 + i // 4 * (ch + g + 34), cw, ch)
    for i, im in enumerate(I):
        if i == 7: k = min(k, (ch - 96) / (box[7][3] - box[7][1]), max((ch - 56) / (2 * V["r"] * S), .7 * k))      # never cut, nor the disc when it can be helped
        v = V["views"][i]; z = wall.copy(); q = im.resize((int(S * k),) * 2, Image.LANCZOS); r = V["r"] * S * k; oy = ch - 44 - low[i] * k if i < 7 else ch / 2 + 14 - (box[7][1] + box[7][3]) / 2 * k; oy = ch / 2 - (box[7][1] + box[7][3]) / 2 * k if i == 7 else oy; X = v["x"] * S if i < 7 else (box[7][0] + box[7][2]) / 2; ox = cw / 2 - X * k; cx, cy = cw / 2, oy + v["y"] * S * k; cy = oy + (box[7][1] + box[7][3]) / 2 * k if i == 7 else cy; turntable(z, cx, cy, r, v["tilt"], 45 * i if i < 7 else 90 * lying, p); t = Image.new("L", z.size); b = box[i]; foot = np.nonzero(np.asarray(im.getchannel("A"))[(b[1] + b[3]) // 2 if i < 7 else b[1]:b[3]] > 30)[1]; lo, hi = np.percentile(foot, [2, 98]); w = max((hi - lo) * k * .46, 9); sx = ox + (lo + hi) / 2 * k; sy = cy if i < 7 else oy + (b[1] + b[3]) / 2 * k; h = max(w * v["tilt"], 9) if i < 7 else (box[i][3] - box[i][1]) * k * .40; ImageDraw.Draw(t).ellipse([sx - w, sy - h, sx + w, sy + h], fill=125 if i < 7 else 70); z.paste(Image.new("RGBA", z.size, (*p["ink"], 255)), (0, 0), t.filter(ImageFilter.GaussianBlur(14))); big = Image.new("RGBA", z.size); big.paste(q, (int(ox), int(oy))); z.alpha_composite(big)
        x, y = m + i % 4 * (cw + g), y0 + i // 4 * (ch + g + 34); K.paste(z, (x, y)); frame(K, x, y, cw, ch, p, "ours" if i == 0 else "other"); tab(K, x - 3, y, T["views"][i], "", p, "ours" if i == 0 else "other", 25)
    footer(K, p, T["deduced"], False, m); K.convert("RGB").save(out); return K.size

def test():
    from tempfile import TemporaryDirectory
    y, k = (180, 180, 60, 255), (30, 30, 30, 255); one, two = Image.new("RGBA", (100, 100), y), Image.new("RGBA", (100, 100), k); one.paste(k, (0, 0, 30, 100)); two.paste(tuple(int(v * .9) for v in y[:3]) + (255,), (0, 0, 30, 100)); got = level([one, two], 0)[1].getpixel((5, 5)); assert abs(got[0] - 172) < 12, got      # mostly black on that side: the yellow does not get brighter for it
    im = Image.new("RGBA", (300, 300)); im.paste((125, 130, 135, 255), (60, 60, 240, 240)); im.paste((190, 20, 30, 255), (100, 100, 130, 130)); p = palette(im); dark = Image.new("RGBA", (300, 300)); dark.paste((12, 12, 14, 255), (60, 60, 240, 240)); light = Image.new("RGBA", (300, 300)); light.paste((250, 250, 250, 255), (60, 60, 240, 240)); assert min(palette(dark)["panel"]) > 190 and max(palette(light)["panel"]) < 110
    with TemporaryDirectory() as t:
        json.dump(dict(r=.4, views=[dict(x=.5, y=.8, tilt=.12)] * 7 + [dict(x=.5, y=.5, tilt=1)]), open(t + "/show.json", "w"))
        for a in ((300, 420), (420, 300)):
            Image.new("RGB", a, (9, 200, 9)).save(t + "/r.png"); [im.resize((400, 400)).save(f"{t}/{i}.png") for i in range(8)]; im.resize(a).save(t + "/plain.png"); s = dict(subject="Test"); W, H = compare(t + "/r.png", t + "/r.png", t + "/plain.png", t + "/o.png", s, p); o = np.asarray(Image.open(t + "/o.png")).astype(int); n = (np.abs(o - [9, 200, 9]).max(-1) < 3).any(0).sum(); assert W >= 2240 and abs(n / 2 / (H - 342) - a[0] / a[1]) < .03, (n, W, H); around(t, t + "/a.png", s, p); assert Image.open(t + "/a.png").width == 2760
        g = Image.new("RGBA", (400, 400)); g.paste((9, 200, 9, 255), (180, 10, 220, 330)); g.save(t + "/7.png"); json.dump(dict(r=.4, views=[dict(x=.5, y=.8, tilt=.12)] * 7 + [dict(x=.5, y=.85, tilt=.97)]), open(t + "/show.json", "w")); around(t, t + "/a.png", s, p); o = np.asarray(Image.open(t + "/a.png")).astype(int); x = np.where(((o[..., 1] > 150) & (o[..., 0] < 60) & (o[..., 2] < 60)).any(0))[0]; assert x.min() > 2100 and x.max() < 2690, ("the long one seen from the top is cut", x.min(), x.max())
    print("present.py OK")
if __name__ == "__main__":
    if len(sys.argv) == 1: test(); sys.exit()
    f = os.path.abspath(sys.argv[1]); s = json.load(open(f, encoding="utf8")); home = os.path.dirname(f); w = os.path.join(home, "out/pieces/whole.png"); w = w if os.path.isfile(w) else os.path.join(home, "out/show/plain.png")
    if sys.argv[2] == "--row": a = sys.argv[4:]; print("ROW", row([(Image.open(q), *(l + "|").split("|")[:2], "ours" if i == len(a) // 2 - 1 else "other") for i, (l, q) in enumerate(zip(a[::2], a[1::2]))], sys.argv[3], s.get("subject", "3D model"), "", palette(Image.open(w if os.path.isfile(w) else a[1]))), "LOOK AT", sys.argv[3]); sys.exit()
    show, render, out = [os.path.abspath(v) for v in sys.argv[2:5]]; p = palette(Image.open(w))
    print("BOARDS", compare(os.path.join(home, s["judge"]["image"]), render, os.path.join(show, "plain.png"), os.path.join(out, "1-compare.png"), s, p, home), around(show, os.path.join(out, "3-sides.png"), s, p, home), "LOOK AT", out)
