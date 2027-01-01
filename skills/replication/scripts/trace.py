"""Trace on the enlarged picture, in reference pixels, and check a tracing in seconds without Blender.
python trace.py grid reference.png picture_x4.png x0,y0,x1,y1 [more zones] out.png [step]          the zone enlarged (several: out_1.png, out_2.png...), with the pixel coordinates of the reference written on it: read corners from it. Picture given twice and zone under 130 px: enlarged alone, original beside it (route.py zoom)
python trace.py trio reference.png picture_x4.png render.png x0,y0,x1,y1 out.png      reference | enlarged | render: the comparison that shows what a pair at 4 times hides
python trace.py marks picture.png marks.json check.png x0,y0,x1,y1 [box ...] [colour=R,G,B] [off=.4]      letters, numbers, arrows, logos read into outlines with their holes, at a fraction of a pixel. One box per word, a little of the background all round it, on one plain background. LOOK at check.png. Then in model.py, one line each: `for m in json.load(open("marks.json")): add("Label", *stamp(m, place, "ink"))`, see stamp() of kit.py. colour: the ink, when the box holds two
In your build script (R, eye, focal_px, center: camera.json of camera.py):
  C = Cam("camera.json"); at = C.on((0, 1, 0), distance)       at(x, y, h): the 3D point seen at pixel x, y, h in front (h < 0) or behind this plane
  mosaic([[(x, y), ...], ...], at, h)      neighbouring facets traced one by one: points written with the same numbers are welded. One facet per plane you SEE: paint is one gradient per facet, so a missing facet is a missing detail
  link(at, x, y, dx, dy, a, b, e, p, turn, h)      chain link: middle, long axis in the picture, half length a, half width b, bar width e, thickness p. turn: 0 seen flat, 90 seen on edge, above 0 right bar near, below 0 left bar near. Real chains alternate, often near +55 / -35
  overlay(C, [(verts, faces), ...], "picture_x4.png", box, "out.png", 4)      draws them beside the picture. Correct the numbers until the outline fits, only then render
Self-test: python trace.py"""
import json, math, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

class Cam:
    def __init__(s, c): c = json.load(open(c, encoding="utf8")) if isinstance(c, str) else c; s.R, s.eye, s.f, s.c = np.array(c["R"], float), np.array(c["eye"], float), c["focal_px"], c["center"]
    def on(s, n, d):
        n = np.asarray(n, float) / np.linalg.norm(n)
        def at(x, y, h=0.): r = np.array([(x - s.c[0]) / s.f, (y - s.c[1]) / s.f, 1.]) @ s.R; return s.eye + r * ((d + h - n @ s.eye) / (n @ r))
        at.eye = s.eye; return at
    def see(s, P): q = (np.atleast_2d(P) - s.eye) @ s.R.T; return np.stack([s.c[0] + s.f * q[:, 0] / q[:, 2], s.c[1] + s.f * q[:, 1] / q[:, 2]], 1)

def mosaic(polys, at, h=0.):
    I = {}; F = [[I.setdefault((round(x, 2), round(y, 2)), len(I)) for x, y in q] for q in polys]; return [at(x, y, h(x, y) if callable(h) else h) for x, y in I], F

def link(at, x, y, dx, dy, a, b, e, p, turn, h=0.):
    C = at(x, y, h); u = at(x + dx, y + dy, h) - C; u /= np.linalg.norm(u); v = at.eye - C; v -= u * (u @ v); v /= np.linalg.norm(v); w = np.cross(v, u); w *= 1 if w @ (at(x + 1, y, h) - C) > 0 else -1; t = math.radians(turn); w = w * math.cos(t) + v * math.sin(t); z = np.cross(u, w); d = min(a, b) / 2
    O = [(a, b - d), (a, d - b), (a - d, -b), (d - a, -b), (-a, d - b), (-a, b - d), (d - a, b), (a - d, b)]; I = [(i * (a - e) / a, j * max(b - e, .1 * b) / b) for i, j in O]
    return [C + u * i + w * j + z * k for q, k in ((O, -p / 2), (O, p / 2), (I, p / 2), (I, -p / 2)) for i, j in q], [[8 * i + j, 8 * i + (j + 1) % 8, 8 * ((i + 1) % 4) + (j + 1) % 8, 8 * ((i + 1) % 4) + j] for i in range(4) for j in range(8)]

def crop(img, q, k, z): return img.crop([round(v * k) for v in q]).resize(((q[2] - q[0]) * z, (q[3] - q[1]) * z), Image.LANCZOS if k > 1 else Image.NEAREST)

def overlay(cam, shapes, picture, q, out, k):
    z = max(4, 1000 // max(q[2] - q[0], q[3] - q[1])); a = crop(Image.open(picture).convert("RGB"), q, k, z); b = a.copy(); D = ImageDraw.Draw(b); f = []
    for v, F in shapes: f += [(np.linalg.norm(np.mean([v[i] for i in g], 0) - cam.eye), np.array([v[i] for i in g])) for g in F]
    for _, p in sorted(f, key=lambda t: -t[0]):
        n = np.cross(p[1] - p[0], p[2] - p[0]); g = int(60 + 110 * abs(n[2]) / (np.linalg.norm(n) or 1)); D.polygon([((x - q[0]) * z, (y - q[1]) * z) for x, y in cam.see(p)], fill=(g, g, g + 12), outline=(0, 255, 255))
    o = Image.new("RGB", (a.width * 2 + 8, a.height), "red"); o.paste(a, (0, 0)); o.paste(b, (a.width + 8, 0)); o.save(out)

def seen(c):
    """A dark crop, lightened: the turns of a black cord, the folds of a boot are there and nobody sees them. For reading shapes, never colours."""
    a = np.asarray(c.convert("RGB"), float) / 255; m = float(np.median(a))
    if m > .28: return c
    g = max(.4, np.log(.45) / np.log(max(m, .02))); print(f"LIGHTENED (gamma {g:.2f}), shapes only, the colours are not those of the picture"); return Image.fromarray((a ** g * 255 + .5).astype("u1"))

def grid(ref, big, q, out, step=5):
    if ref == big and max(q[2] - q[0], q[3] - q[1]) <= 130:      # too few pixels to read a corner: original | enlarged here
        import route; return route.zoom(ref, q, out, step)
    r, b = Image.open(ref), Image.open(big).convert("RGB"); z = max(4, 1400 // max(q[2] - q[0], q[3] - q[1])); c = seen(crop(b, q, b.width / r.width, z)); D = ImageDraw.Draw(c, "RGBA"); T = ImageFont.load_default(14)
    for i in (0, 1):
        for v in range(q[i] - q[i] % step + step, q[i + 2], step): s = (v - q[i]) * z; D.line([(s, 0), (s, c.height)] if i == 0 else [(0, s), (c.width, s)], fill=(0, 255, 255, 200 if v % (2 * step) == 0 else 100)); D.text((s + 2, 1) if i == 0 else (1, s + 1), str(v), fill=(255, 255, 0), font=T, stroke_width=2, stroke_fill="black")
    c.save(out)

def trio(ref, big, new, q, out):
    w = Image.open(ref).width; I = [Image.open(f).convert("RGB") for f in (ref, big, new)]; z = max(2, 780 // (q[2] - q[0])); C = [crop(i, q, i.width / w, z) for i in I]; o = Image.new("RGB", (C[0].width * 3 + 20, C[0].height), "red"); [o.paste(c, (n * (c.width + 10), 0)) for n, c in enumerate(C)]; o.save(out)

def contours(f, t):
    """Closed lines where f crosses t (marching squares), pixel centres at .5; what is over t is on their right in a picture."""
    g = np.pad(f - t, 1, constant_values=-1e-3); s = g > 0; X = lambda a, b: a / (a - b); E = {}; m = s[:-1, :-1].astype(int) + s[:-1, 1:] + s[1:, 1:] + s[1:, :-1]
    for j, i in zip(*np.where((m > 0) & (m < 4))):
        a, b, c, d = g[j, i], g[j, i + 1], g[j + 1, i + 1], g[j + 1, i]; q = [v > 0 for v in (a, b, c, d)]; e = []
        if q[0] != q[1]: e.append((("h", j, i), (i + X(a, b), j)))
        if q[1] != q[2]: e.append((("v", j, i + 1), (i + 1, j + X(b, c))))
        if q[2] != q[3]: e.append((("h", j + 1, i), (i + X(d, c), j + 1)))
        if q[3] != q[0]: e.append((("v", j, i), (i, j + X(a, d))))
        if len(e) == 4 and q[0]: e = [e[0], e[3], e[1], e[2]]
        for k, l in zip(e[::2], e[1::2]): E.setdefault(k[0], []).append(l); E.setdefault(l[0], []).append(k)
    at, out, left = dict(v for L in E.values() for v in L), [], set(E)
    while left:
        k = s0 = min(left, key=str); left.discard(k); L = [at[k]]; last = None
        while True:
            n = [l for l, _ in E[k] if l != last]; last, k = k, n[0]
            if k == s0: break
            left.discard(k); L.append(at[k])
        out.append(np.array(L) - .5)
    return out

def thin(P, off):
    """Fewer points on a closed line, never more than off away from it."""
    P = np.roll(P, -int(((P - P.mean(0)) ** 2).sum(1).argmax()), 0); k = int(((P - P[0]) ** 2).sum(1).argmax()); Q = np.vstack([P, P[:1]]); keep, todo = {0, k}, [(0, k), (k, len(P))]
    while todo:
        a, b = todo.pop()
        if b - a < 2: continue
        d = Q[b] - Q[a]; e = np.abs(d[0] * (Q[a + 1:b, 1] - Q[a, 1]) - d[1] * (Q[a + 1:b, 0] - Q[a, 0])) / (np.hypot(*d) + 1e-9); m = int(e.argmax()) + a + 1
        if e.max() > off: keep.add(m); todo += [(a, m), (m, b)]
    Q = [q for q in Q[sorted(keep)]]; i = 0
    while i < len(Q) and len(Q) > 4:      # a sharp corner comes out cut: the two long sides are drawn to their meeting point
        a, b, c, d = [Q[(i + k) % len(Q)] for k in range(4)]; u, w = b - a, c - d; x = u[0] * w[1] - u[1] * w[0]
        if math.dist(b, c) < 1.2 and min(np.hypot(*u), np.hypot(*w)) > 2 and abs(x) > .3 * np.hypot(*u) * np.hypot(*w):
            m = a + u * ((d - a)[0] * w[1] - (d - a)[1] * w[0]) / x
            if max(math.dist(m, b), math.dist(m, c)) < 1.2: Q[(i + 1) % len(Q)] = m; Q.pop((i + 2) % len(Q)); continue
        i += 1
    return np.array(Q)

def marks(img, boxes, colour=None, off=.4, least=5):
    """[{"out", "holes", "zone"}] in pixels of the picture. The line is half way between the background (the rim of the box) and the ink."""
    A = np.asarray(img.convert("RGB"), float); O = []; area = lambda P: abs((P[:, 0] * np.roll(P[:, 1], 1) - P[:, 1] * np.roll(P[:, 0], 1)).sum()) / 2; into = lambda p, P: sum((a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0] for a, b in zip(P, np.roll(P, 1, 0))) % 2
    for z, (x0, y0, x1, y1) in enumerate(boxes):
        c = A[y0:y1, x0:x1]; bg = np.median(np.concatenate([c[0], c[-1], c[:, 0], c[:, -1]]), 0); d = np.linalg.norm(c - bg, axis=-1); far = d >= np.quantile(d, .97); ink = np.array(colour, float) if colour else np.median(c[far], 0); n = ink - bg
        if np.linalg.norm(n) < 24: print(f"zone {z}: nothing stands out from the background ({np.linalg.norm(n):.0f} of 255), give colour=R,G,B or a smaller box"); continue
        w = c - bg; f = w @ n / (n @ n); L = sorted((P for P in contours(f, .5) if area(P) > least), key=area, reverse=True); G = []; n = len(L); L = [P for P in L if P.min() > .6 and P[:, 0].max() < x1 - x0 - .6 and P[:, 1].max() < y1 - y0 - .6]
        if len(L) < n: print(f"zone {z}: {n - len(L)} shapes cut by the rim of the box, dropped; a letter among them? take a wider box")
        for P in L:
            o = next((g for g in G if into(P[0], g[0])), None); q = (thin(P, off) + [x0, y0]).round(2).tolist()
            if len(q) < 3: continue
            if o and not any(into(P[0], np.array(h) - [x0, y0]) for h in o[1]["holes"]): o[1]["holes"].append(q)
            else: G.insert(0, (P, dict(out=q, holes=[], zone=z)))
        O += [g for _, g in sorted(G, key=lambda g: min(p[0] for p in g[1]["out"]))]
    return O

def proof(img, M, boxes, out):
    """The outlines drawn on the enlarged zones."""
    S = []
    for i, q in enumerate(boxes):
        z = max(3, min(12, 1300 // (q[2] - q[0]))); a = crop(img.convert("RGB"), q, 1, z).resize(((q[2] - q[0]) * z, (q[3] - q[1]) * z), Image.LANCZOS); D = ImageDraw.Draw(a)
        for g in M:
            for P in [g["out"], *g["holes"]] if g["zone"] == i else []: L = [((x - q[0]) * z, (y - q[1]) * z) for x, y in P]; D.line(L + L[:1], fill="red", width=1); [D.ellipse((x - 2, y - 2, x + 2, y + 2), fill="cyan") for x, y in L]
        S.append(a)
    o = Image.new("RGB", (max(i.width for i in S), sum(i.height + 6 for i in S)), "white"); y = 0
    for i in S: o.paste(i, (0, y)); y += i.height + 6
    o.save(out)

def test():
    from tempfile import TemporaryDirectory
    c = Cam(dict(R=[[1, 0, 0], [0, 0, -1], [0, 1, 0]], eye=[0, -100, 0], focal_px=100, center=[50, 50])); at = c.on((0, 1, 0), 0); assert np.allclose(c.see(at(20, 70, -5)), [[20, 70]]) and np.allclose(at(20, 70), [-30, 0, -20])
    v, F = mosaic([[(0, 0), (9, 0), (9, 9)], [(0, 0), (9, 9), (0, 9)]], at); assert len(v) == 4 and F == [[0, 1, 2], [0, 2, 3]]
    size = lambda *k: np.ptp(c.see(np.array(link(at, 50, 50, 0, 1, 10, 6, 3, 2, *k)[0])), 0); f, e = size(0), size(90); assert abs(f[0] - 12) < .4 and abs(f[1] - 20) < .6 and e[0] < 2.6
    v, F = link(at, 50, 50, 0, 1, 10, 6, 3, 2, 55); E = {}
    for g in F:
        for i in range(4): k = tuple(sorted((g[i], g[(i + 1) % 4]))); E[k] = E.get(k, 0) + 1
    assert set(E.values()) == {2} and max(v, key=lambda p: -p[1])[0] > 0
    with TemporaryDirectory() as d:
        assert seen(Image.new("RGB", (9, 9), (20, 20, 20))).getpixel((4, 4))[0] > 60 and seen(Image.new("RGB", (9, 9), "gray")).getpixel((4, 4))[0] == 128
        Image.new("RGB", (100, 100), "gray").save(d + "/r.png"); Image.new("RGB", (400, 400), "gray").save(d + "/b.png"); q = [30, 30, 70, 70]; grid(d + "/r.png", d + "/b.png", q, d + "/g.png"); trio(d + "/r.png", d + "/b.png", d + "/b.png", q, d + "/t.png"); overlay(c, [(v, F)], d + "/b.png", q, d + "/o.png", 4); assert Image.open(d + "/g.png").width == 1400
    i = Image.new("RGB", (400, 240), (60, 50, 40)); D = ImageDraw.Draw(i); D.ellipse((40, 40, 160, 200), fill=(170, 180, 60)); D.ellipse((70, 80, 130, 160), fill=(60, 50, 40)); D.ellipse((90, 110, 110, 130), fill=(170, 180, 60)); D.rectangle((240, 60, 299, 179), fill=(170, 180, 60)); i = i.resize((100, 60), Image.BOX); M = marks(i, [(4, 4, 90, 56)]); assert [len(g["holes"]) for g in M] == [1, 0, 0] and len(M) == 3, M
    b = np.array(M[2]["out"]); assert len(b) == 4 and np.abs(np.sort(b, 0) - [[60, 15], [60, 15], [75, 45], [75, 45]]).max() < .3, b; e = np.array(M[0]["out"]); assert abs(np.hypot((e[:, 0] - 25) / 15, (e[:, 1] - 30) / 20) - 1).max() < .06 and len(e) < 24 and not marks(Image.new("RGB", (40, 40), "gray"), [(2, 2, 30, 30)])
    print("trace.py OK")

if __name__ == "__main__":
    v = sys.argv[1:]; box = lambda s: [int(k) for k in s.split(",")]
    if not v: test()
    elif v[0] == "grid" and len(v) > 4 and any(a.endswith(".png") for a in v[4:]):
        k = next(i for i in range(4, len(v)) if v[i].endswith(".png")); step = int(v[k + 1]) if len(v) > k + 1 else 5
        for n, q in enumerate(v[3:k], 1): o = v[k] if k == 4 else v[k][:-4] + f"_{n}.png"; grid(v[1], v[2], box(q), o, step); print("LOOK AT", o)
    elif v[0] == "marks" and len(v) > 4:
        k = dict(a.split("=") for a in v[4:] if "=" in a); Q = [box(a) for a in v[4:] if "=" not in a]; I = Image.open(v[1]); M = marks(I, Q, box(k["colour"]) if "colour" in k else None, float(k.get("off", .4))); json.dump(M, open(v[2], "w")); proof(I, M, Q, v[3]); n = sum(len(P) for g in M for P in [g["out"], *g["holes"]]); print(len(M), "marks,", sum(len(g["holes"]) for g in M), "holes,", n, "points, about", 4 * n, "triangles once stamped. LOOK AT", v[3])
    elif v[0] == "trio" and len(v) == 6: trio(v[1], v[2], v[3], box(v[4]), v[5])
    else: sys.exit(__doc__)
