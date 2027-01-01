"""Is the reference too small to trace? Decide, enlarge it 2 or 4 times on this computer, check that it is still the same picture, and mark what the enlarging invented.
<python with onnxruntime> upscale.py reference.png out_big.png [--parts state.json] [--factor 2|4] [--model file.onnx] [--force]     only the decision: add --judge
python upscale.py --doubt reference.png big.png doubt.png      the same marks on a picture enlarged by someone else
--factor: the smallest that is enough, chosen alone when absent: 2 when every listed part then reaches 100 px, else 4. 2 is the result at 4 reduced by half: thin invented lines fade, less detail.
doubt.png: red where the enlarged picture has fine drawing and the original is flat. Red: check it on the original before tracing it. A repeated pattern (fabric, scales, bricks) can come out mixed or bent without being red: count and direction are read on the original.
Enlarges when the picture is under 1,000 px, or the subject alone (all the boxes of the inventory together) under 600 px, or the picture is blurred, or a seen part is under 40 px on its small side (then only the squares around such parts). The rules are printed, look at the picture too.
Models, first found: --model, UPSCALE_ONNX, models/*x4*.onnx next to this skill, the "Upscal" app of Windows. Any Real-ESRGAN x4 ONNX file works (BSD licence). None found: ask the person to enlarge it with their own tool, or for their agreement to download one. Never send the picture to a website.
Writes out_big.json and out_big_doubt.png. ok false: moved, or colours changed: do not use it.
The enlarged picture is for TRACING. It invents fine lines and textures: a detail counts only if the original shows at least a hint of it. The original stays the judge for every number and for the gate.
About 1 to 3 minutes for 800 x 600: start it through calm.py. Self-test: python upscale.py"""
import glob, json, os, subprocess, sys, time
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))

def app():
    """Folder of the Upscal app. Windows forbids listing WindowsApps, so ask it for the exact path."""
    if os.name != "nt": return ""
    try: return subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-AppxPackage *Upscal*).InstallLocation"], capture_output=True, text=True, timeout=60).stdout.strip().split("\n")[0].strip()
    except (OSError, subprocess.SubprocessError): return ""

def find(given=None):
    """First enlarging model on this computer."""
    for p in [given, os.environ.get("UPSCALE_ONNX"), *sorted(glob.glob(os.path.join(HERE, "../models/*x4*.onnx")))]:
        if p and os.path.isfile(p): return p
    d = app(); return next((p for n in ("photo_x4_fp16.onnx", "anime_x4_fp16.onnx") if d and os.path.isfile(p := os.path.join(d, "models/onnx", n))), None)

def lost(a):
    """Detail lost when the picture is halved then doubled, against its contrast. Low: it was already soft, its real size is smaller than its file."""
    i = Image.fromarray(a); b = np.asarray(i.resize((max(1, i.width // 2), max(1, i.height // 2)), Image.BOX).resize(i.size, Image.BICUBIC), float); return sharpest(np.abs(b - a), a)
def sharpest(d, a, t=48):
    """Judged on the sharpest squares: a smooth wall or a lens blur behind the subject says nothing about the file."""
    h, w = (v // t * t for v in a.shape[:2])
    if not h or not w: return float(d.mean() / (a.std() + 1e-6))
    q = lambda x: x[:h, :w].reshape(h // t, t, w // t, t, -1).swapaxes(1, 2).reshape(h // t, w // t, -1); s = q(a.astype(float)).std(-1); ok = s > .15 * s.max(); return float(np.percentile((q(d).mean(-1) / (s + 1e-6))[ok], 90)) if ok.any() else 1.

SMALL = 40      # px, small side of a part: under it a bar of 5 px was built with 2, twice accepted by every number
def tiny(parts): return [p for p in parts if p.get("seen", True) and min(p["box"][2] - p["box"][0], p["box"][3] - p["box"][1]) < SMALL]
def judge(a, parts=()):
    why = []; h, w = a.shape[:2]; t = tiny(parts)
    if t: why.append(f"{len(t)} parts under {SMALL} px (" + ", ".join(str(p.get("part")) for p in t[:6]) + ")")
    if max(w, h) < 1000: why.append(f"picture of {w} x {h} px")
    if len(parts): b = [p["box"] for p in parts]; w, h = max(q[2] for q in b) - min(q[0] for q in b), max(q[3] for q in b) - min(q[1] for q in b)
    if len(parts) and max(w, h) < 600: why.append(f"subject of {w} x {h} px")
    s = lost(a)
    if s < .03: why.append(f"soft picture (detail {s:.3f})")
    return why

def enlarge(a, run, tile=192, pad=16, only=None):
    """Four times larger, by overlapping tiles so memory stays low. run: (1, 3, h, w) in 0..1 -> four times larger. only: boxes that matter, the other tiles are resized plainly."""
    h, w = a.shape[:2]; x = np.pad(a.astype("f") / 255, ((pad, pad), (pad, pad), (0, 0)), "reflect"); out = np.zeros((h * 4, w * 4, 3), "u1")
    for y0 in range(0, h, tile):
        for x0 in range(0, w, tile):
            hh, ww = min(tile, h - y0), min(tile, w - x0)
            if only is not None and not any(q[0] < x0 + ww and q[2] > x0 and q[1] < y0 + hh and q[3] > y0 for q in only): q = np.asarray(Image.fromarray(a).resize((ww * 4, hh * 4), Image.BICUBIC, box=(x0, y0, x0 + ww, y0 + hh))); out[y0 * 4:(y0 + hh) * 4, x0 * 4:(x0 + ww) * 4] = q; continue
            t = x[y0:y0 + hh + 2 * pad, x0:x0 + ww + 2 * pad]; o = np.clip(run(t.transpose(2, 0, 1)[None])[0].transpose(1, 2, 0), 0, 1); p = pad * 4
            out[y0 * 4:(y0 + hh) * 4, x0 * 4:(x0 + ww) * 4] = (o[p:p + hh * 4, p:p + ww * 4] * 255 + .5).astype("u1")
    return out

def same(a, b):
    """Reduced again, is it still the original? Median colour gap out of 255, and shift in pixels."""
    r = np.asarray(Image.fromarray(b).resize((a.shape[1], a.shape[0]), Image.BOX), float); f = np.fft.fft2; g = lambda q: q.mean(-1) - q.mean(); c = np.abs(np.fft.ifft2(f(g(a.astype(float))) * np.conj(f(g(r))))); d = np.unravel_index(c.argmax(), c.shape); s = max(min(v, n - v) for v, n in zip(map(int, d), c.shape)); m = float(np.median(np.abs(a - r))); return dict(gap_255=round(m, 2), shift_px=s, ok=m <= 4 and s == 0)

def doubt(a, b, q=.35):
    """Fine drawing of the enlarged picture that the original does not support: per source pixel, 0 to 1, and the boxes to look at."""
    from scipy import ndimage as N
    k = b.shape[1] // a.shape[1]; g = b[:a.shape[0] * k, :a.shape[1] * k].astype(float) @ [.3, .59, .11]; h = g - N.gaussian_filter(g, k * .8); fine = np.sqrt((h ** 2).reshape(a.shape[0], k, a.shape[1], k).mean((1, 3))); l = a.astype(float) @ [.3, .59, .11]; near = N.maximum_filter(l, 3) - N.minimum_filter(l, 3); d = np.clip((fine - 2 - .22 * near) / 6, 0, 1); d = N.gaussian_filter(d, 1); lab, n = N.label(d > q); o = N.find_objects(lab); size = N.sum(d, lab, range(1, n + 1)) if n else []
    return d, [[int(v) for v in (o[i][1].start, o[i][0].start, o[i][1].stop, o[i][0].stop)] for i in np.argsort(-np.asarray(size))[:15] if size[i] > 4]
def already(a):
    """Largest whole reduction that loses nothing: over 1, the file was enlarged before it came here, with its own possible faults."""
    from PIL import Image as I
    i = I.fromarray(a); ok = [k for k in (2, 3, 4) if min(i.size) // k > 30 and sharpest(np.abs(np.asarray(i.resize((i.width // k, i.height // k), I.BOX).resize(i.size, I.BICUBIC), float) - a), a) < .03]; return max(ok, default=1)
def factor(parts):
    """2 is enough when the smallest listed part then shows 100 px on its small side."""
    s = [min(p["box"][2] - p["box"][0], p["box"][3] - p["box"][1]) for p in parts]; return 2 if s and min(s) * 2 >= 100 else 4
def mark(a, b, out):
    d, boxes = doubt(a, b); o = np.asarray(Image.fromarray(b).resize((a.shape[1] * 2, a.shape[0] * 2), Image.BOX), float); r = np.asarray(Image.fromarray((d * 255).astype("u1")).resize((a.shape[1] * 2, a.shape[0] * 2)), float)[..., None] / 255; Image.fromarray((o * (1 - .7 * r) + np.array([255, 0, 0]) * .7 * r).astype("u1")).save(out); return dict(doubt_share=round(float((d > .35).mean()), 4), doubt_boxes=boxes)

def test():
    rng = np.random.default_rng(0); a = np.asarray(Image.fromarray(rng.integers(0, 255, (40, 60, 3), "u1")).resize((300, 200), Image.NEAREST)); near = lambda t: t.repeat(4, 2).repeat(4, 3); b = enlarge(a, near, 64, 8)
    assert b.shape == (800, 1200, 3) and (b[::4, ::4] == a).all() and same(a, b)["ok"] and not same(a, np.roll(b, 12, 1))["ok"] and not same(a, 255 - b)["ok"]
    calls = []; c = enlarge(a, lambda t: calls.append(1) or near(t), 64, 8, only=[[0, 0, 10, 10]]); assert len(calls) == 1 and (c[:256, :256] == b[:256, :256]).all() and np.abs(c[300:, 300:].astype(float).mean() - b[300:, 300:].mean()) < 1
    n_ = rng.integers(0, 255, (1200, 1800, 3), "u1"); body = dict(part="body", box=[0, 0, 1700, 1100]); assert not judge(n_, [body]) and "under" in judge(n_, [body, dict(part="bolt", box=[9, 9, 23, 23])])[0] and not judge(n_, [body, dict(part="bolt", seen=False, box=[9, 9, 23, 23])])
    big = np.asarray(Image.fromarray(a).resize((1800, 1200), Image.NEAREST)); assert judge(a) and not judge(rng.integers(0, 255, (1200, 1800, 3), "u1")) and judge(big, [dict(part="eye", box=[0, 0, 30, 90])]) and judge(np.asarray(Image.fromarray(a[:20, :30]).resize((1800, 1200), Image.BICUBIC)))
    y, x = np.mgrid[:120, :160]; f = np.dstack([90 + 50 * (x > 80)] * 3).astype("u1"); up = np.asarray(Image.fromarray(f).resize((640, 480), Image.BICUBIC)).copy(); assert not doubt(f, up)[1]; up[40:120:4, 40:160] = 160; q = doubt(f, up)[1]; assert q and 5 <= q[0][0] <= 14 and q[0][3] <= 34, q      # scratches on a flat wall are found, a real edge is not
    assert factor([dict(box=[0, 0, 60, 50])]) == 2 and factor([dict(box=[0, 0, 60, 20])]) == 4 and factor([]) == 4 and already(rng.integers(0, 255, (300, 300, 3), "u1")) == 1 and already(np.asarray(Image.fromarray(np.asarray(Image.fromarray(rng.integers(0, 255, (30, 30, 3), "u1")).resize((300, 300), Image.BICUBIC))).resize((600, 600), Image.BICUBIC))) > 1
    print("upscale.py OK")

if __name__ == "__main__":
    v = sys.argv[1:]; opt = lambda n: v[v.index(n) + 1] if n in v else None
    if not v: test(); sys.exit()
    if v[0] == "--doubt": print(mark(*(np.asarray(Image.open(p).convert("RGB")) for p in v[1:3]), v[3])); sys.exit()
    parts = [p for p in json.load(open(opt("--parts"), encoding="utf8")).get("inventory", []) if len(p.get("box") or []) == 4] if opt("--parts") else []; k = int(opt("--factor") or factor(parts)); a = np.asarray(Image.open(v[0]).convert("RGB")); why = judge(a, parts); old = already(a)
    if k not in (2, 4): sys.exit("--factor 2 or 4")
    if old > 1: print(f"ALREADY ENLARGED about {old} times before it came here: ask for the original file. Its melted or mixed zones are faults of the picture, see enlarge.md")
    print("ENLARGE: " + " ; ".join(why) if why else "large enough, trace on the original" + ("" if parts else " (picture only: add --parts state.json once the inventory is written, to judge the subject)"))
    if "--judge" in v or not (why or "--force" in v): sys.exit()
    m = find(opt("--model"))
    if not m: sys.exit("no enlarging model on this computer: ask the person to enlarge it, or to agree to a download")
    try: import onnxruntime as ort
    except ImportError:      # another Python of this computer may have it
        import route, subprocess; py = route.python_with("onnxruntime", "numpy", "PIL")
        if py and os.path.realpath(py) != os.path.realpath(sys.executable): sys.exit(subprocess.run([py, os.path.abspath(__file__), *sys.argv[1:]]).returncode)
        sys.exit(f"model found ({m}), onnxruntime missing: use the environment described in depth.py")
    o = ort.SessionOptions(); o.intra_op_num_threads = max(1, (os.cpu_count() or 2) // 2); s = ort.InferenceSession(m, o, providers=["CPUExecutionProvider"]); n = s.get_inputs()[0].name; t0 = time.time(); only = [p["box"] for p in tiny(parts)] if len(why) == 1 and tiny(parts) else None; b = enlarge(a, lambda t: s.run(None, {n: t})[0], only=only)      # a large sharp picture with small bolts: only their squares, minutes saved
    if k == 2: b = np.asarray(Image.fromarray(b).resize((a.shape[1] * 2, a.shape[0] * 2), Image.BOX))
    Image.fromarray(b).save(v[1])
    try: marked = mark(a, b, os.path.splitext(v[1])[0] + "_doubt.png")
    except ImportError: marked = dict(doubt=f"no SciPy in this Python: run upscale.py --doubt {v[0]} {v[1]} doubt.png with one that has it")
    r = dict(source=v[0], model=os.path.basename(m), factor=k, already_enlarged=old, why=why, seconds=round(time.time() - t0), **same(a, b), **marked); json.dump(r, open(os.path.splitext(v[1])[0] + ".json", "w"), indent=1); print(r); sys.exit(0 if r["ok"] else 2)
