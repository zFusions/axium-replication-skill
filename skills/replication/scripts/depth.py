"""Depth Anything V2 on the reference and on the render, side by side. A hint about which large part is in front, never a proof.
<env python> depth.py model.onnx reference.png render.png mask.png out-folder [x0,y0,x1,y1 ...]
<env python> depth.py --order model.onnx reference.png state.json out.png      BEFORE building, on the reference alone: the large parts from the nearest to the farthest (route.py depth finds the model and the Python)
One sheet per box (whole picture first): reference | render | gap. Red: our model is nearer than the reference suggests, blue: farther. White: agreed.
Runs on this computer only, the picture is never sent. Setup, once, after the person agreed to the download (99 MB, Apache 2.0, the SMALL weights only: Base and Large forbid commercial use):
  python -m venv --system-site-packages env ; env/Scripts/python -m pip install onnxruntime      (env/bin/python on Mac and Linux)
  https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx
Crops of 100 to 200 px tell more than the whole picture. Values are relative: compare the ORDER of neighbouring parts. Thin or shiny parts are often wrong."""
import os, sys
import numpy as np
from PIL import Image

def main(model, ref, new, mask, out, *boxes):
    import onnxruntime as ort
    run = ort.InferenceSession(model, providers=["CPUExecutionProvider"]); os.makedirs(out, exist_ok=True); A, B = (Image.open(f).convert("RGB") for f in (ref, new)); m = Image.open(mask).convert("RGBA"); m = m.split()[3] if m.getextrema()[3][0] < 255 else m.convert("L"); W, H = A.size
    def crop(i, q): k = i.width / W; return i.crop([round(v * k) for v in q])
    def depth(i, q):
        w, h = q[2] - q[0], q[3] - q[1]; e = 770 / max(w, h); t = [max(14, round(v * e / 14) * 14) for v in (w, h)]; x = (np.asarray(crop(i, q).resize(t, 3), "f") / 255 - [.485, .456, .406]) / [.229, .224, .225]; return run.run(None, {run.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype("f")})[0][0]
    for q in [(0, 0, W, H)] + [tuple(map(int, b.split(","))) for b in boxes]:
        a, b = depth(A, q), depth(B, q); w = np.asarray(crop(m, q).resize(a.shape[::-1])) > 127
        if w.sum() < 50: print(q, "no subject in this box"); continue
        n = lambda v: (v - np.median(v[w])) / (np.abs(v[w] - np.median(v[w])).mean() + 1e-6); a, b = n(a), n(b)      # unknown scale and shift: align on the subject alone
        lo, hi = np.percentile(a[w], [1, 99]); g = [np.dstack([np.clip((v - lo) / (hi - lo + 1e-6), 0, 1)] * 3) for v in (a, b)]; e = np.clip((b - a) / 1.5, -1, 1); e[~w] = 0; g.append(np.dstack([np.where(e > 0, 1, 1 + e), 1 - np.abs(e), np.where(e < 0, 1, 1 - e)])); Image.fromarray((np.hstack(g) * 255).astype("u1")).save(f"{out}/{'_'.join(map(str, q))}.png"); print(q, "same order on the subject:", round(float(np.corrcoef(a[w], b[w])[0, 1]), 3))

def order(model, ref, state, out, n=16):
    """A part is read in the middle of its box, on the median: neighbours in the box do not decide."""
    import json, onnxruntime as ort
    run = ort.InferenceSession(model, providers=["CPUExecutionProvider"]); i = Image.open(ref).convert("RGB"); W, H = i.size; e = 770 / max(W, H); t = [max(14, round(v * e / 14) * 14) for v in (W, H)]; x = (np.asarray(i.resize(t, 3), "f") / 255 - [.485, .456, .406]) / [.229, .224, .225]; d = run.run(None, {run.get_inputs()[0].name: x.transpose(2, 0, 1)[None].astype("f")})[0][0]
    P = [p for p in json.load(open(state, encoding="utf8")).get("inventory", []) if p.get("seen") and len(p.get("box") or []) == 4]; P = sorted(P, key=lambda p: -(p["box"][2] - p["box"][0]) * (p["box"][3] - p["box"][1]))[:n]; k = np.array([d.shape[1] / W, d.shape[0] / H] * 2); R = []
    for p in P: x0, y0, x1, y1 = np.array(p["box"]) * k; a, b = (x1 - x0) * .3, (y1 - y0) * .3; R.append((float(np.median(d[int(y0 + b):max(int(y0 + b) + 1, int(y1 - b)), int(x0 + a):max(int(x0 + a) + 1, int(x1 - a))])), p["part"]))
    lo, hi = np.percentile(d, [2, 99.5]); Image.fromarray((np.clip((d - lo) / (hi - lo + 1e-6), 0, 1) * 255).astype("u1")).resize(i.size, 3).save(out); print("DEPTH nearest first, a hint for large parts only, never a proof: " + " > ".join(f"{n_} {100 * (v - lo) / (hi - lo):.0f}" for v, n_ in sorted(R, reverse=True)))

if __name__ == "__main__": order(*sys.argv[2:]) if sys.argv[1:2] == ["--order"] else main(*sys.argv[1:]) if len(sys.argv) > 5 else print(__doc__)
