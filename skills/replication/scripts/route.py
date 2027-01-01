"""Before anything is modelled: what is this picture made of, which path, which tools does this computer have? round.py --start runs it.
python route.py picture.png [folder]      prints SURFACE, PATH, TOOLS, and writes folder/first_look.png: the six richest zones, enlarged
python route.py zoom picture.png x0,y0,x1,y1 out.png [step]      one zone, original | enlarged by the model on this computer, both with the pixels of the picture written on them. trace.py grid calls it alone for a zone under 130 px
python route.py depth picture.png state.json out.png      Depth Anything on the picture: the large parts of the inventory from the nearest to the farthest
The path is PROPOSED from numbers; the four questions of references/route.md, answered on first_look.png, decide. Nothing is downloaded, nothing leaves the computer. Self-test: python route.py"""
import glob, json, os, shutil, subprocess, sys, tempfile
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); MODELS = os.path.join(HERE, "../models")

def subject(a, k=14):
    """False where the plain background goes on from the border."""
    from scipy.ndimage import gaussian_filter as g, label
    e = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3), a[:, -4:].reshape(-1, 3)]); near = np.abs(g(a, (1, 1, 0)) - np.median(e, 0)).max(-1) < k; lab, _ = label(near); b = np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])); return ~np.isin(lab, b[b > 0])
def surface(im):
    """Share of the subject that is one colour or a soft gradient, and share with fine grain, in squares of 8 px."""
    k = min(1, 1100 / max(im.size)); a = np.asarray(im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS), float); s = 8; H, W = a.shape[0] // s * s, a.shape[1] // s * s; a = a[:H, :W]; own = subject(a); own = own if own.mean() > .03 else np.ones((H, W), bool); cut = lambda v: v.reshape(H // s, s, W // s, s).transpose(0, 2, 1, 3).reshape(-1, s * s)
    b = cut(a.mean(-1)); y, x = np.mgrid[:s, :s]; X = np.stack([np.ones(s * s), x.ravel() - 3.5, y.ravel() - 3.5], 1); r = (b - b @ np.linalg.pinv(X).T @ X.T).std(1); m = b.mean(1); ok = (m > 25) & (m < 248) & (cut(own.astype(float)).min(1) > 0)
    if ok.sum() < 20: return dict(flat=None, grain=None)
    q = 100 * r[ok] / (m[ok] + 20); return dict(flat=round(float((q < 1).mean()), 2), grain=round(float(((q > 2) & (q < 9)).mean()), 2))
def path(s):
    if s["flat"] is None: return "?", "too dark or too small to measure: decide with the eyes"
    if s["flat"] < .15: return "B", "no plain surface: wood, iron, stone, cloth, fur. The texture is TAKEN from the picture (lift.py)"
    if s["flat"] > .35: return "A or C", "plain surfaces. A: each face has one colour or a soft gradient (toy, low poly, drawing). C: lamps, window or sky are reflected on it (car, helmet, plastic, polished metal). Scratches, stickers, printed labels, worn edges in first_look.png: B, whatever this line says"
    return "mixed", "plain and grainy matters together: the matter that covers the most pixels decides, B when in doubt"
def zones(im, n=6):
    """The richest squares, far from each other."""
    from scipy.ndimage import gaussian_filter as g, uniform_filter as u
    a = np.asarray(im, float); L = a.mean(-1); own = subject(a); d = np.abs(L - g(L, 2)) * own; z = max(48, int(max(np.ptp(np.nonzero(own)[0]), np.ptp(np.nonzero(own)[1])) / 5)) if own.any() else 64; m = u(d, z); h = z // 2; out = []; m[:h // 2], m[-h // 2:], m[:, :h // 2], m[:, -h // 2:] = 0, 0, 0, 0
    while len(out) < n and m.max() > 0: y, x = np.unravel_index(m.argmax(), m.shape); q = [int(np.clip(x - h, 0, max(0, im.width - z))), int(np.clip(y - h, 0, max(0, im.height - z)))]; out.append([*q, min(im.width, q[0] + z), min(im.height, q[1] + z)]); m[max(0, y - z):y + z, max(0, x - z):x + z] = 0
    return out
def python_with(*names):
    """A Python of this computer that has these modules, or None."""
    c = [os.environ.get("ONNX_PYTHON"), sys.executable, *(shutil.which(n) for n in ("python3", "python"))]
    if os.name == "nt":
        try: c += [l.split()[-1] for l in subprocess.run(["py", "-0p"], capture_output=True, text=True, timeout=20).stdout.splitlines() if l.strip().endswith(".exe")]
        except (OSError, subprocess.SubprocessError): pass
    for p in dict.fromkeys(q for q in c if q and os.path.isfile(q)):
        try:
            if subprocess.run([p, "-c", "import " + ", ".join(names)], capture_output=True, timeout=60).returncode == 0: return p
        except (OSError, subprocess.SubprocessError): pass
def blender(): return next((p for p in [os.environ.get("BLENDER"), shutil.which("blender"), *sorted(glob.glob("C:/Program Files/Blender Foundation/Blender*/blender.exe"), reverse=True), "/Applications/Blender.app/Contents/MacOS/Blender"] if p and os.path.isfile(p)), None)
def tools(fresh=False):
    """What this computer has, looked for once a day."""
    f = os.path.join(tempfile.gettempdir(), "replication-tools.json")
    import time
    if not fresh and os.path.isfile(f) and time.time() - os.path.getmtime(f) < 86400: return json.load(open(f, encoding="utf8"))
    import upscale
    t = dict(blender=blender(), onnx_python=python_with("onnxruntime", "numpy", "PIL"), enlarge=upscale.find(), depth=next(iter([p for p in [os.environ.get("DEPTH_ONNX"), *sorted(glob.glob(os.path.join(MODELS, "*depth*.onnx")))] if p and os.path.isfile(p)]), None)); json.dump(t, open(f, "w", encoding="utf8")); return t
def look(im, Z, out):
    from PIL import ImageDraw
    n = len(Z); o = Image.new("RGB", (3 * 520, 520 * ((n + 2) // 3)), "black"); [o.paste(im.crop(q).resize((512, 512), Image.LANCZOS), (i % 3 * 520, i // 3 * 520)) for i, q in enumerate(Z)]; d = ImageDraw.Draw(o); [d.text((i % 3 * 520 + 6, i // 3 * 520 + 6), ",".join(map(str, q)), fill=(255, 255, 0), stroke_width=2, stroke_fill="black") for i, q in enumerate(Z)]; o.save(out)
def big(im, q, pad=16):
    """That zone 4 times larger by the enlarging model, or None when the computer has none."""
    t = tools()
    if not (t["onnx_python"] and t["enlarge"]): return None
    c = [max(0, q[0] - pad), max(0, q[1] - pad), min(im.width, q[2] + pad), min(im.height, q[3] + pad)]
    with tempfile.TemporaryDirectory() as d:
        im.crop(c).save(d + "/a.png"); r = subprocess.run([sys.executable, os.path.join(HERE, "calm.py"), "--max", "110", "--", t["onnx_python"], os.path.join(HERE, "upscale.py"), d + "/a.png", d + "/b.png", "--force", "--factor", "4", "--model", t["enlarge"]], capture_output=True, text=True, errors="replace")
        if not os.path.isfile(d + "/b.png"): return None
        b = Image.open(d + "/b.png").convert("RGB"); b.load(); return b.crop([4 * (q[0] - c[0]), 4 * (q[1] - c[1]), 4 * (q[2] - c[0]), 4 * (q[3] - c[1])])
def zoom(picture, q, out, step=5):
    """Original on the left, enlarged on the right: right to see, left to believe."""
    from PIL import ImageDraw, ImageFont
    im = Image.open(picture).convert("RGB"); b = big(im, q); z = max(4, 1000 // max(q[2] - q[0], q[3] - q[1])); S = ((q[2] - q[0]) * z, (q[3] - q[1]) * z); I = [im.crop(q).resize(S, Image.NEAREST)] + ([b.resize(S, Image.LANCZOS)] if b else []); T = ImageFont.load_default(14)
    for c in I:
        d = ImageDraw.Draw(c, "RGBA")
        for i in (0, 1):
            for v in range(q[i] - q[i] % step + step, q[i + 2], step): s = (v - q[i]) * z; d.line([(s, 0), (s, c.height)] if i == 0 else [(0, s), (c.width, s)], fill=(0, 255, 255, 150 if v % (2 * step) == 0 else 70)); d.text((s + 2, 1) if i == 0 else (1, s + 1), str(v), fill=(255, 255, 0), font=T, stroke_width=2, stroke_fill="black")
    o = Image.new("RGB", (sum(c.width for c in I) + 10 * (len(I) - 1), I[0].height), "red"); x = 0
    for c in I: o.paste(c, (x, 0)); x += c.width + 10
    o.save(out); return bool(b)
def order(picture, state, out):
    t = tools()
    if not (t["onnx_python"] and t["depth"]): return print("DEPTH no model or no onnxruntime here: read the order from what covers what")
    print(subprocess.run([sys.executable, os.path.join(HERE, "calm.py"), "--max", "110", "--", t["onnx_python"], os.path.join(HERE, "depth.py"), "--order", t["depth"], picture, state, out], capture_output=True, text=True, errors="replace").stdout.strip())
def main(picture, folder=None):
    im = Image.open(picture).convert("RGB"); s = surface(im); p, why = path(s); t = tools(); folder = folder or os.path.dirname(os.path.abspath(picture)); f = os.path.join(folder, "first_look.png"); look(im, zones(im), f); has = lambda k, no: t[k] or no
    print(f"SURFACE plain {s['flat']}, grain {s['grain']} of the subject\nPATH {p}: {why}\nTOOLS Blender: {has('blender', 'NOT FOUND, see the end of references/tools.md')}\n  enlarging a small zone: {'ready, trace.py grid does it alone under 130 px' if t['enlarge'] and t['onnx_python'] else 'no model here: ask the person for a larger picture'}\n  Depth Anything: {'ready, route.py depth picture.png state.json depth.png once the inventory is written' if t['depth'] and t['onnx_python'] else 'not here, not needed'}")
    print(f"LOOK AT {f}, then answer the four questions of references/route.md in \"route\" of state.json: shape, colour, light, hard. The gate wants them before the first mesh"); return p
def test():
    r = np.random.default_rng(0); y, x = np.mgrid[:480, :480]; a = np.full((480, 480, 3), 250.); body = (x > 90) & (x < 390) & (y > 90) & (y < 390); a[body] = (60 + x[..., None] * .2 + np.array([40, 10, 0]))[body]; flat = Image.fromarray(a.astype("u1")); g = a.copy(); g[body] += r.normal(0, 9, (int(body.sum()), 3)); rough = Image.fromarray(g.clip(0, 255).astype("u1"))
    assert path(surface(flat))[0] == "A or C" and path(surface(rough))[0] == "B", (surface(flat), surface(rough)); a[200:230, 200:230] = 20; Z = zones(Image.fromarray(a.astype("u1"))); assert any(q[0] < 230 and q[2] > 200 and q[1] < 230 and q[3] > 200 for q in Z) and all(0 <= q[0] < q[2] <= 480 for q in Z)
    with tempfile.TemporaryDirectory() as d: look(flat, Z, d + "/l.png"); assert Image.open(d + "/l.png").width == 1560
    print("route.py OK")
if __name__ == "__main__":
    v = sys.argv[1:]; box = lambda s: [int(k) for k in s.split(",")]
    if not v: test()
    elif v[0] == "zoom": print("ENLARGED on the right: a guess, a detail counts only if the left shows a hint of it" if zoom(v[1], box(v[2]), v[3], int(v[4]) if len(v) > 4 else 5) else "no enlarging model here: original only")
    elif v[0] == "depth": order(*v[1:4])
    else: main(*v[:2])
