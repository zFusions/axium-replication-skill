"""Enlarged pairs, reference | render, one image per zone, 4 to 8 times. This is where the eyes find what the numbers miss.
python pairs.py reference.png render.png zones.json out-folder
zones.json: {"face":[205,120,300,215], "belt buckle":[230,270,280,300], ...} boxes in reference pixels, 8 zones or more that together cover the whole subject, plus the ground shadow and each glow.
Writes one PNG per zone and pairs.json with an empty "verdict" each. Open every PNG, write the largest difference left in that zone ("none seen" is allowed only after looking). gate.py refuses empty verdicts.
python pairs.py reference.png render.png --ruler x0,y0,x1,y1 out.png [zoom]
--ruler: one zone, reference over render, dark areas lifted, a line every 10 reference pixels: read both outlines as numbers. Shows what the eye misses in the dark (a hem 7 px off, a boot 1 px too wide).
python pairs.py reference.png render.png --look out.png x0,y0,x1,y1 x0,y0,x1,y1 ... [gain=1.6]
--look: any zones on ONE sheet, reference | render, enlarged to the same size, gain= to open up the dark ones. For every look during the work: never write a crop script. Give the reference twice to read it alone.
Self-test: python pairs.py"""
import json, os, re, sys
from PIL import Image, ImageDraw
from two_way import sha

def ruler(ref, new, box, out, zoom=8):
    a, b = (Image.open(f).convert("RGB") for f in (ref, new)); b = b.resize(a.size, Image.BOX); x0, y0, x1, y1 = box; w, h = (x1 - x0) * zoom, (y1 - y0) * zoom; o = Image.new("RGB", (w, 2 * h + 10), "red"); lift = [round(255 * min(1, v / 255 * 1.4) ** .62) for v in range(256)] * 3
    for n, i in enumerate((a, b)):
        c = i.crop(box).point(lift).resize((w, h), 3); d = ImageDraw.Draw(c)
        for x in range(-(-x0 // 10) * 10, x1, 10): d.line([((x - x0) * zoom, 0), ((x - x0) * zoom, h)], fill=(90, 90, 90)); d.text(((x - x0) * zoom + 2, 2), str(x), fill="yellow")
        for y in range(-(-y0 // 10) * 10, y1, 10): d.line([(0, (y - y0) * zoom), (w, (y - y0) * zoom)], fill=(90, 90, 90)); d.text((2, (y - y0) * zoom + 2), str(y), fill="yellow")
        o.paste(c, (0, n * (h + 10)))
    o.save(out); print(f"open {out}: reference above, render below, one square = 10 reference pixels")

def look(ref, new, boxes, out, gain=1., width=1800):
    a, b = (Image.open(f).convert("RGB") for f in (ref, new)); k = b.width / a.width; n = min(len(boxes), 3 if len(boxes) > 4 else 2); s = (width - 12 * n) // (2 * n); open_ = [round(255 * min(1, v / 255 * gain) ** (1 if gain == 1 else .75)) for v in range(256)] * 3; T = []
    for q in boxes:
        z = min(s / (q[2] - q[0]), s / (q[3] - q[1])); t = Image.new("RGB", (2 * s + 4, s + 16), "white"); ImageDraw.Draw(t).text((2, 2), f"{q}  x{z:.1f}", fill="black"); size = round((q[2] - q[0]) * z), round((q[3] - q[1]) * z)
        for i, (im, m) in enumerate(((a, 1), (b, k))): t.paste(im.crop([round(v * m) for v in q]).resize(size, Image.LANCZOS).point(open_), (i * (s + 4), 16))
        T.append(t.crop((0, 0, 2 * s + 4, size[1] + 16)))
    R = [T[i:i + n] for i in range(0, len(T), n)]; o = Image.new("RGB", (width, sum(max(t.height for t in r) + 6 for r in R)), "white"); y = 0
    for r in R: [o.paste(t, (i * (2 * s + 12), y)) for i, t in enumerate(r)]; y += max(t.height for t in r) + 6
    o.save(out); print(f"open {out}: reference | render, {len(boxes)} zones")

def main(ref, new, zones, out):
    a, b = (Image.open(f).convert("RGB") for f in (ref, new)); os.makedirs(out, exist_ok=True); k = b.width / a.width
    if k != int(k) or b.height != a.height * k: sys.exit("render at the reference size or a whole multiple")
    rows = []
    for n, q in json.load(open(zones, encoding="utf8")).items():
        x0, y0, x1, y1 = q; w, h = x1 - x0, y1 - y0
        if min(w, h) <= 0 or x0 < 0 or y0 < 0 or x1 > a.width or y1 > a.height: sys.exit(f"{n}: box {q} is outside the image")
        z = max(4, min(8, 900 // max(w, h))) if max(w, h) <= 260 else max(1, 1100 // max(w, h)); o = Image.new("RGB", (w * z * 2 + 10, h * z), "red"); o.paste(a.crop(q).resize((w * z, h * z), 1), (0, 0)); o.paste(b.crop([round(v * k) for v in q]).resize((w * z, h * z), 1), (w * z + 10, 0))
        f = re.sub(r"[^a-z0-9]+", "-", n.lower()).strip("-") + ".png"; o.save(f"{out}/{f}"); rows.append(dict(zone=n, image=f, scale=z, verdict="" if z >= 4 else "TOO WIDE: split this zone, the scale is under 4"))
    json.dump(dict(reference_sha=sha(ref), render_sha=sha(new), zones=rows), open(out + "/pairs.json", "w", encoding="utf8"), indent=1, ensure_ascii=False); print(len(rows), "pairs in", out)

def test():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as d:
        Image.new("RGB", (300, 300), "white").save(d + "/a.png"); Image.new("RGB", (600, 600), "white").save(d + "/b.png"); json.dump({"Eye L": [10, 10, 60, 40], "all": [0, 0, 300, 300]}, open(d + "/z.json", "w")); main(d + "/a.png", d + "/b.png", d + "/z.json", d + "/o"); r = json.load(open(d + "/o/pairs.json"))["zones"]
        assert Image.open(d + "/o/eye-l.png").size == (810, 240) and r[0]["verdict"] == "" and "TOO WIDE" in r[1]["verdict"]
        ruler(d + "/a.png", d + "/b.png", (10, 10, 60, 40), d + "/r.png", 8); r = Image.open(d + "/r.png"); assert r.size == (400, 490) and r.getpixel((80, 50)) == (90, 90, 90) and r.getpixel((85, 55)) == (255, 255, 255)
        look(d + "/a.png", d + "/b.png", [[10, 10, 60, 40], [0, 0, 300, 300], [5, 5, 9, 9]], d + "/l.png", 1.6); assert Image.open(d + "/l.png").width == 1800
    print("pairs.py OK")

if __name__ == "__main__":
    if len(sys.argv) == 1: test()
    elif "--ruler" in sys.argv: a = sys.argv[1:]; i = a.index("--ruler"); ruler(a[0], a[1], tuple(int(v) for v in a[i + 1].split(",")), a[i + 2], int(a[i + 3]) if len(a) > i + 3 else 8)
    elif "--look" in sys.argv: a = sys.argv[1:]; i = a.index("--look"); look(a[0], a[1], [[int(v) for v in q.split(",")] for q in a[i + 2:] if "=" not in q], a[i + 1], next((float(q[5:]) for q in a if q.startswith("gain=")), 1.))
    else: main(*sys.argv[1:5])
