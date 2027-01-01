"""Everything the reference has and the model lacks, AND everything the model has and the reference lacks.
python two_way.py reference.png render.png mask.png out-folder [--previous old_render.png] [--materials materials.json] [--parts state.json] [--ignore x0,y0,x1,y1 ...]
render: from the solved camera, same size as the reference or a whole multiple. mask: white (or opaque) where the subject is.
materials.json: {"gold":{"hue":[33,50],"sat":[0.45,1],"val":[0.45,1]}, ...} as in marks.py, measured on the reference. Use it: a part of the wrong material hides from edges.
--parts: also measures each inventory box on its own. Always give it: a small invented part (a belt) hides behind bigger differences in the general lists, which stop at ten. Parts under 400 square pixels are always listed: numbers cannot judge them, look at their pair.
Writes report.json, edges.png (red: missing from the model, blue: added by the model, grey: agreed), tiles.png (reference | render, worst squares framed),
gaps.png (every line of the report enlarged, reference | render, numbered): open it before writing a verdict.
Every listed difference has an empty "verdict". Look at it enlarged, then write what it is and what was done. gate.py refuses empty verdicts and a report made from another render.
Self-test: python two_way.py"""
import hashlib, json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as N
from marks import pick
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
EDGE, TILE = 110, 14

def load(p, size):
    i = Image.open(p).convert("RGB")
    if i.width % size[0] or i.width * size[1] != i.height * size[0]: sys.exit(f"{p} is {i.size}: render at {size} or a whole multiple, never stretch")
    return np.asarray(i.resize(size, Image.LANCZOS) if i.size != tuple(size) else i).astype(float)
def mask(p, size):
    i = Image.open(p); a = i.convert("RGBA"); i = a.split()[3] if a.getextrema()[3][0] < 255 else i.convert("L"); return np.asarray(i.resize(size)) > 127
def edges(a): return np.max([np.hypot(N.sobel(c, 0), N.sobel(c, 1)) for c in [N.gaussian_filter(a[..., k], .8) for k in range(3)]], 0) > EDGE
def blobs(m, kind, least=12, top=10):
    lab, n = N.label(N.binary_dilation(m, iterations=2)); out = []
    for i, s in enumerate(N.find_objects(lab), 1):
        c = int((m[s] & (lab[s] == i)).sum())
        if c >= least: out.append(dict(kind=kind, pixels=c, box=[int(v) for v in (s[1].start, s[0].start, s[1].stop, s[0].stop)], verdict=""))
    return sorted(out, key=lambda d: -d["pixels"])[:top]
def gap(p, q): return np.min([np.abs(p - np.roll(q, (dy, dx), (0, 1))).mean(-1) for dy in (-1, 0, 1) for dx in (-1, 0, 1)], 0)

def compare(A, B, M, materials=None, parts=()):
    near = N.binary_dilation(M, iterations=3); a, b = edges(A), edges(B); da, db = N.distance_transform_edt(~a), N.distance_transform_edt(~b); miss, extra = a & (db > 2) & near, b & (da > 2) & near
    inside = b & N.binary_erosion(M, iterations=2); agree = lambda m, dx=0, dy=0: float((da[np.roll(m, (dy, dx), (0, 1))] <= 1).mean()) if m.any() else 0.; rows = blobs(miss, "edge missing") + blobs(extra, "edge added")
    for n, r in (materials or {}).items():
        p, q = pick(A, r) & near, pick(B, r) & near; ring = np.ones((3, 3)); rows += blobs(p & ~N.binary_dilation(q, ring), n + " missing", 8, 5) + blobs(q & ~N.binary_dilation(p, ring), n + " added", 8, 5)
    e = np.maximum(gap(A, B), gap(B, A)); T = []
    for y in range(0, M.shape[0] - TILE + 1, TILE):
        for x in range(0, M.shape[1] - TILE + 1, TILE):
            z = M[y:y + TILE, x:x + TILE]
            if z.mean() > .3: T.append((float(e[y:y + TILE, x:x + TILE][z].mean()), x, y))
    T.sort(reverse=True); v = np.array([t[0] for t in T]) if T else np.zeros(1); rows += [dict(kind="square", off_255=round(t), box=[x, y, x + TILE, y + TILE], verdict="") for t, x, y in T[:10] if t > 12]
    for n, (x0, y0, x1, y1) in parts:
        c = slice(max(y0, 0), y1), slice(max(x0, 0), x1); z = near[c]; t = max(int((a[c] & z).sum()), 12); lo, up, off = int(miss[c].sum()), int(extra[c].sum()), float(e[c][z].mean()) if z.any() else 0.
        if lo > .15 * t or up > .15 * t or off > 14 or (x1 - x0) * (y1 - y0) < 400: rows.append(dict(kind="part", part=n, missing=round(lo / t, 2), added=round(up / t, 2), off_255=round(off), box=[x0, y0, x1, y1], verdict=""))
    s = dict(edges_within_1px=round(agree(inside), 3), same_render_shifted_6px=round(float(np.mean([agree(inside, *t) for t in ((6, 0), (-6, 0), (0, 6), (0, -6))])), 3), squares_median_255=round(float(np.median(v)), 1), squares_under_10=round(float((v < 10).mean()), 3), squares_under_20=round(float((v < 20).mean()), 3), edge_missing_px=int(miss.sum()), edge_added_px=int(extra.sum()))
    return s, rows, (a, b, miss, extra)

def sheet(rows, ref, new, out, side=176):
    """Every reported gap enlarged side by side, from the full size files."""
    if not rows: return
    I = [Image.open(f).convert("RGB") for f in (ref, new)]; k = I[1].width / I[0].width; o = Image.new("RGB", (6 * (2 * side + 8), (side + 24) * -(-len(rows) // 6))); d = ImageDraw.Draw(o)
    for n, r in enumerate(rows):
        x0, y0, x1, y1 = r["box"]; h = max(x1 - x0, y1 - y0) / 2 + 10; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; X, Y = n % 6 * (2 * side + 8), n // 6 * (side + 24); d.text((X + 2, Y + 4), f'{n} {r["kind"]} {r.get("part", "")}'[:52].encode("latin-1", "replace").decode("latin-1"), fill="white")
        for j, (i, f) in enumerate(zip(I, (1, k))): o.paste(i.crop([round(v * f) for v in (cx - h, cy - h, cx + h, cy + h)]).resize((side, side), 1), (X + j * (side + 2), Y + 20))
    o.save(out + "/gaps.png")

def test():
    from tempfile import TemporaryDirectory
    A = np.full((140, 140, 3), 40.); A[30:110, 30:110] = 200; A[50:60, 50:90] = (225, 165, 40); M = np.zeros((140, 140), bool); M[28:112, 28:112] = 1; g = {"gold": dict(hue=[33, 50], sat=[.45, 1], val=[.45, 1])}
    s, r, _ = compare(A, A.copy(), M, g); assert not r and s["edges_within_1px"] == 1, (s, r)
    B = A.copy(); B[80:88, 40:100] = (225, 165, 40); k = {d["kind"] for d in compare(A, B, M, g)[1]}; assert {"edge added", "gold added", "square"} <= k and not k & {"edge missing", "gold missing"}, k      # invented belt
    k = {d["kind"] for d in compare(B, A, M, g)[1]}; assert {"edge missing", "gold missing"} <= k and "edge added" not in k, k
    assert [d["part"] for d in compare(A, B, M, None, [("chest", [40, 45, 100, 65]), ("belly", [40, 76, 100, 92])])[1] if d["kind"] == "part"] == ["belly"]
    assert not compare(A, np.roll(A, 1, 1), M)[1]      # one pixel of drift is not a difference
    with TemporaryDirectory() as t:
        for n, i in (("a", A), ("b", np.kron(B, np.ones((2, 2, 1))))): Image.fromarray(i.astype("u1")).save(f"{t}/{n}.png")
        sheet(compare(A, B, M, g)[1], t + "/a.png", t + "/b.png", t); q = np.asarray(Image.open(t + "/gaps.png")); assert q.shape[1] == 2160 and np.abs(q[20:196, :176].astype(int) - q[20:196, 178:354]).max() > 60      # the belt shows in the first pair
    print("two_way.py OK")

def main(a):
    opt = lambda k: a[a.index(k) + 1] if k in a else None; ref, new, mk, out = a[:4]; os.makedirs(out, exist_ok=True); size = Image.open(ref).size; A, B, M = load(ref, size), load(new, size), mask(mk, size)
    if "--ignore" in a:
        for b in a[a.index("--ignore") + 1:]:
            if b.startswith("--"): break
            x0, y0, x1, y1 = map(int, b.split(",")); M[y0:y1, x0:x1] = 0
    mat = json.load(open(opt("--materials"))) if opt("--materials") else None; parts = [(i["part"], i["box"]) for i in json.load(open(opt("--parts"), encoding="utf8"))["inventory"]] if opt("--parts") else []; s, rows, (ea, eb, miss, extra) = compare(A, B, M, mat, parts); rep = dict(reference=ref, reference_sha=sha(ref), render=new, render_sha=sha(new), summary=s, differences=rows)
    if opt("--previous"): rep["previous"] = compare(A, load(opt("--previous"), size), M, mat)[0]
    json.dump(rep, open(out + "/report.json", "w"), indent=1); o = np.full((*M.shape, 3), 255, "u1"); near = N.binary_dilation(M, iterations=3); o[ea & near] = 170; o[miss] = (225, 0, 0); o[extra] = (0, 60, 255); Image.fromarray(o).resize((size[0] * 2, size[1] * 2), 0).save(out + "/edges.png")
    o = Image.new("RGB", (size[0] * 2, size[1])); d = ImageDraw.Draw(o)
    for k, i in enumerate((A, B)): o.paste(Image.fromarray(i.round().clip(0, 255).astype("u1")), (k * size[0], 0))
    for r in rows:
        if r["kind"] == "square": x0, y0, x1, y1 = r["box"]; [d.rectangle((x0 + k, y0, x1 + k, y1), outline="red") for k in (0, size[0])]
    o.resize((size[0] * 4, size[1] * 2), 1).save(out + "/tiles.png"); sheet(rows, ref, new, out); print("now     ", s)
    if "previous" in rep: print("previous", rep["previous"])
    for r in rows: print(f'{r["kind"]:22s} {r.get("pixels", r.get("off_255"))!s:>5}  {r["box"]}' + (f'  {r["part"]}: missing {r["missing"]:.0%}, added {r["added"]:.0%}' if "part" in r else ""))

if __name__ == "__main__": test() if len(sys.argv) == 1 else main(sys.argv[1:])
