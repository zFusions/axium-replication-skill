"""A screenshot of Studio beside the picture: is the light the same? Seconds, no Blender. Self-test: python studio_check.py
python studio_check.py state.json shot.png exact|lamps      exact: the frozen light of the folder light; lamps: the sun and lamps of LIGHT.md
Take the shot in PLAY, window open (a minimised one gives a black picture), view placed by the script of LIGHT.md. Its height is the height of the picture, the width may differ.
Reads dark, middle and light tones apart, on the model alone: a mean hides a shadow that is too black. Writes studio/<kind>.png (picture | Studio | difference x 4) and studio/<kind>.json, and names both in state.json under "studio_try": gate P19 reads it.
Limits, from three models measured in Studio on 2026-12-31. exact: 2 to 4 of 255 off, accepted up to 10, each tone within 8. lamps: 18 to 24 off, accepted up to 30, each tone within 25. Over: exit 2, correct, take the shot again, or write "why_kept" in the report."""
import hashlib, json, os, sys
import numpy as np
LIMIT = dict(exact=(10, 8), lamps=(30, 25))
HINT = dict(exact={"dark -": "Picture_tone (ColorGradingEffect, Retro) is missing from Lighting or not alone", "all -": "a lower ExposureCompensation, or EmissiveStrength lost: run the exact light again", "all +": "a lamp, the ambient or the sun is still on: Brightness, Ambient, OutdoorAmbient at 0"},
            lamps={"dark -": "OutdoorAmbient too low", "dark +": "OutdoorAmbient too high, or lamps alone cannot draw these small hollows: that is what the exact light is for", "all -": "Brightness too low, or shot taken in the editor and not in Play", "all +": "Brightness too high, or Atmosphere, Bloom, ColorCorrection came back"})
def align(r, shot, M):
    """The shot at the size of the picture, moved by the few pixels that make the edges of the model fall together."""
    from PIL import Image; from scipy import ndimage as nd; from scipy.signal import fftconvolve
    H, W = r.shape[:2]; w, h = shot.size; a = np.asarray(shot.resize((round(w * H / h), H), Image.LANCZOS)).astype(float); x = (a.shape[1] - W) // 2
    a = a[:, x:x + W] if x >= 0 else np.pad(a, ((0, 0), (-x, W - a.shape[1] + x), (0, 0)), "edge"); e = lambda q: nd.gaussian_filter(np.hypot(nd.sobel(q.mean(2), 0), nd.sobel(q.mean(2), 1)), 1.5)
    p, q = e(r) * nd.binary_dilation(M, iterations=8), e(a); p -= p.mean(); q -= q.mean(); c = fftconvolve(q, p[::-1, ::-1], "full"); n = max(8, H // 15); c = c[H - 1 - n:H + n, W - 1 - n:W + n]; dy, dx = (int(v) - n for v in np.unravel_index(c.argmax(), c.shape)); return np.roll(a, (-dy, -dx), (0, 1)), (dx, dy)
def compare(r, a, M, kind):
    """Tones of the model in the picture and in the shot -> report."""
    from scipy.ndimage import gaussian_filter
    b = lambda x: gaussian_filter(x, (1.5, 1.5, 0))[M]; R, A = b(r), b(a); l = R.mean(1); q = np.quantile(l, [1 / 3, 2 / 3]); zones = dict(dark=l <= q[0], middle=(l > q[0]) & (l <= q[1]), light=l > q[1]); tones = {k: [round(float(l[z].mean())), round(float(A[z].mean()))] for k, z in zones.items() if z.any()}; gap = round(float(np.abs(R - A).mean()), 1); most, each = LIMIT[kind]; d = {k: v[1] - v[0] for k, v in tones.items()}
    why = [f"{k} tones {v[0]} in the picture, {v[1]} in Studio" for k, v in tones.items() if abs(d[k]) > each] + ([f"{gap} of 255 off, {most} at most"] if gap > most else [])
    say = [] if not why else [HINT[kind][k] for k in ("all -" if max(d.values()) < -4 else "all +" if min(d.values()) > 4 else "dark -" if d["dark"] < 0 else "dark +",) if k in HINT[kind]]
    return dict(kind=kind, ok=not why, gap=gap, tones=tones, why=why, look_at=say)
def main(path, shot, kind):
    from PIL import Image; from scipy.ndimage import binary_erosion; from exact import project, shapes; from lift import raster
    if kind not in LIMIT: sys.exit("exact or lamps?")
    home = os.path.dirname(os.path.abspath(path)); at = lambda p: os.path.join(home, p); s = json.load(open(path, encoding="utf8")); cam = json.load(open(at(s["camera"]))); W, H = cam["size"]; glb = at(s["export"]["file"]); r = np.asarray(Image.open(at(s["judge"]["image"])).convert("RGB").resize((W, H), Image.LANCZOS)).astype(float); G = [g for g in shapes(glb) if not g[0].startswith("Fx_")]
    q, z = project(cam, np.concatenate([g[2] for g in G]).reshape(-1, 3)); I = raster(q.reshape(-1, 3, 2), W, H, 1 / np.maximum(z, 1e-6).reshape(-1, 3))[0]; M = I >= 0; own = np.concatenate([np.full(len(g[2]), i) for i, g in enumerate(G)]); part = np.where(M, own[I], -1)
    if s.get("others") and os.path.isfile(at(s["others"])): M &= np.asarray(Image.open(at(s["others"])).convert("L").resize((W, H))) < 77
    a, move = align(r, Image.open(shot).convert("RGB"), M); M = binary_erosion(M, iterations=max(1, H // 400))
    for c in (.1, .9): x = int(W * c); M[int(H * .76):, max(0, x - int(H * .11)):x + int(H * .11)] = False      # Grey_test floats in one of these corners
    if a[M].std() < 3: sys.exit("the shot is empty: window minimised, or not in Play")
    o = compare(r, a, M, kind); o["file_sha"] = hashlib.sha256(open(glb, "rb").read()).hexdigest(); o["moved"] = move
    P = {}; [P.setdefault(g[0], np.zeros_like(M)).__ior__(part == i) for i, g in enumerate(G)]; o["parts"] = {k: [round(float(r[m & M].mean())), round(float(a[m & M].mean()))] for k, m in P.items() if (m & M).sum() > 60}; os.makedirs(at("studio"), exist_ok=True); f = f"studio/{kind}"; json.dump(o, open(at(f + ".json"), "w"), indent=1)
    d = np.clip(np.abs(r - a).mean(2, keepdims=True) * M[..., None] * 4, 0, 255).repeat(3, 2); Image.fromarray(np.concatenate([r, a, d], 1).clip(0, 255).astype("u1")).save(at(f + ".png")); s.setdefault("studio_try", {})[kind] = f + ".json"; json.dump(s, open(path, "w", encoding="utf8"), indent=1, ensure_ascii=False)
    far = sorted(o["parts"].items(), key=lambda v: -abs(v[1][0] - v[1][1]))[:4]; print(f"STUDIO {kind}: {('same light' if kind == 'exact' else 'as close as lamps come') if o['ok'] else 'NOT THE SAME LIGHT'}, {o['gap']} of 255 off; " + ", ".join(f"{k} {v[0]} > {v[1]}" for k, v in o["tones"].items()) + "; furthest parts: " + ", ".join(f"{k} {v[0]} > {v[1]}" for k, v in far) + "".join(f"\n  {w}" for w in o["why"] + o["look_at"]) + f"\n  LOOK AT {at(f + '.png')}"); return 0 if o["ok"] else 2
def test():
    from PIL import Image
    g = np.random.default_rng(0); r = np.full((200, 260, 3), 200.); M = np.zeros((200, 260), bool); M[40:160, 60:200] = True; r[M] = np.repeat(np.linspace(30, 180, 140), 3).reshape(1, 140, 3).repeat(120, 0).reshape(-1, 3); r[60:80, 90:120] = 20
    assert compare(r, r + g.normal(0, 2, r.shape), M, "exact")["ok"]; crushed = np.where(r < 80, r * .5, r); o = compare(r, crushed, M, "exact"); assert not o["ok"] and "dark" in o["why"][0] and "Picture_tone" in o["look_at"][0]; assert not compare(r, r - 40, M, "lamps")["ok"] and compare(r, r + 15, M, "lamps")["ok"]
    wide = np.pad(np.roll(r, (4, -3), (0, 1)), ((0, 0), (70, 70), (0, 0)), "edge"); a, m = align(r, Image.fromarray(wide.astype("u1")), M); assert m == (-3, 4) and np.abs(a - r)[M].mean() < 1.5, m; print("studio_check.py OK")
if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: test(); sys.exit()
    if len(a) != 3: sys.exit(__doc__)
    sys.exit(main(*a))
