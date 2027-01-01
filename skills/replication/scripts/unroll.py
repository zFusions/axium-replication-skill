"""One face of the object, seen straight on with a ruler in world units: a flat face laid flat, a barrel unrolled. To READ: rings, joints, bolts and plates are traced here at their true place, then built. The texture itself is taken by lift.py, which removes the light.
python unroll.py camera.json picture.png out.png plane ORIGIN U V [--size W H] [--ppu 300]     ORIGIN corner, U and V the two directions, as x,y,z in world units; V points up on the sheet
python unroll.py camera.json picture.png out.png round CENTRE AXIS "x:r x:r ..." [--turn 0 360] [--ppu 300]     along the axis from CENTRE, radius at each place; angles in degrees, 0 = first perpendicular of the axis, 90 = up
python unroll.py camera.json picture.png out.png fold ALONG "x0,x1" "x,y,z x,y,z ..."     a surface with bends (lid, front and top of a box): the profile corner by corner, laid flat from its first point; x along, s up, each fold a white line. Same x and s as Fold in kit.py: what is traced here is built with stamp(..., Fold(...), ...)
--same "x,s x,s x,s,m" --cell W H     any sheet: the same ornament met several times (rivets, roses, bolts, corners), each centre given within a tenth of the cell, m = mirrored. Laid on each other, then averaged: one clean picture to trace ONCE, its ruler from its own middle; the true centre of each copy; LIKE under .6 = another design. Shifts that grow along the object: the camera is a little off, solve it again with these centres
Rings that come out straight prove the camera. A ring that bends has another radius than the one given; background inside the sheet: the object is smaller there.
--against render.png (with round)     dark rings of the picture beside those of our render, on the same smooth cone, and the shift of each edge in pixels: over 1, move that ring in the outline by the shift printed. A texture taken on a ring that is off lands across its edge, as a pale or orange saw line.
--gain 1.8 opens the dark places. Self-test: python unroll.py"""
import argparse, json, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

def look(c, P):
    R, e = np.array(c["R"], float), np.array(c["eye"], float); q = (P - e) @ R.T; return c["center"][0] + c["focal_px"] * q[..., 0] / q[..., 2], c["center"][1] + c["focal_px"] * q[..., 1] / q[..., 2]
def sample(im, x, y):
    h, w = im.shape[:2]; x, y = x - .5, y - .5; ok = (x >= 0) & (y >= 0) & (x < w - 1) & (y < h - 1); i, j = np.clip(x.astype(int), 0, w - 2), np.clip(y.astype(int), 0, h - 2); a, b = (x - i)[..., None], (y - j)[..., None]; return (im[j, i] * (1 - a) + im[j, i + 1] * a) * (1 - b) + (im[j + 1, i] * (1 - a) + im[j + 1, i + 1] * a) * b, ok
def flat(c, im, o, u, v, size, ppu):
    o, u, v = [np.asarray(q, float) for q in (o, u, v)]; u, v = u / np.linalg.norm(u), v / np.linalg.norm(v); s, t = np.meshgrid((np.arange(int(size[0] * ppu)) + .5) / ppu, ((np.arange(int(size[1] * ppu)) + .5) / ppu)[::-1]); return sample(im, *look(c, o + s[..., None] * u + t[..., None] * v))
def bent(c, im, along, span, pts, ppu):
    import kit; F = kit.Fold(pts, along); n = int(F.S[-1] * ppu); X = np.arange(span[0], span[1], 1 / ppu) + .5 / ppu; w = (np.arange(n)[::-1] + .5) / ppu; i = np.clip(np.searchsorted(F.S, w, "right") - 1, 0, len(F.S) - 2); L = np.array([F(0, v) for v in w]); N = np.array([(F(0, v, .01) - F(0, v)) for v in (F.S[1:] + F.S[:-1]) / 2])[i]
    P = L[:, None] + X[None, :, None] * F.a; o, ok = sample(im, *look(c, P)); return o, ok & (((np.array(c["eye"]) - P) * N[:, None]).sum(-1) > 0), F.S
def same(o, ok, x0, y1, spots, cell, ppu):
    """Copies of one ornament brought together: the mean, and (x, s, likeness) of each. Its own shade does not count: only what is finer than a fifth of the cell."""
    from scipy.ndimage import gaussian_filter as G, shift
    w, h = [int(round(v * ppu / 2)) for v in cell]; A, C = [], []; fine = lambda a: (lambda q: (q - q.mean()) / (q.std() + 1e-9))((lambda g: g - G(g, min(w, h) * .4))(G(a.mean(2), max(1, .01 * w))))
    for x, y, *m in spots:
        i, j = int(round((y1 - y) * ppu)), int(round((x - x0) * ppu)); a = np.pad(o, ((h, h), (w, w), (0, 0)), "edge")[i:i + 2 * h, j:j + 2 * w]; A.append(a[:, ::-1] if m else a); C.append((x0 + j / ppu, y1 - i / ppu, bool(m)))
    ref, out, got = fine(A[0]), [A[0]], [(C[0][0], C[0][1], 1.)]
    for turn in range(2):      # on the first, then on the mean of all
        out, got = [], []
        for a, (x, y, m) in zip(A, C):
            b = fine(a); f = np.fft.fftshift(np.fft.ifft2(np.fft.fft2(ref) * np.conj(np.fft.fft2(b))).real) / b.size; r = max(2, int(.15 * 2 * w)), max(2, int(.15 * 2 * h)); z = f[h - r[1]:h + r[1] + 1, w - r[0]:w + r[0] + 1]; p, q = np.unravel_index(z.argmax(), z.shape); sub = lambda l, k: 0. if not 0 < k < len(l) - 1 else (l[k - 1] - l[k + 1]) / (2 * (l[k - 1] - 2 * l[k] + l[k + 1]) - 1e-12); dy, dx = p - r[1] + sub(z[:, q], p), q - r[0] + sub(z[p], q)
            out.append(shift(a, (dy, dx, 0), order=1, mode="nearest")); got.append((x + dx / ppu * (1 if m else -1), y + dy / ppu, float(z.max())))
        like = [a for a, g in zip(out, got) if g[2] > .6] or out[:1]; ref = fine(np.mean(like, 0))      # another design does not blur this one
    return np.mean(like, 0), got
def barrel(c, im, o, d, prof, turn, ppu):
    o, d = np.asarray(o, float), np.asarray(d, float); d = d / np.linalg.norm(d); s = np.cross([0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0], d); s /= np.linalg.norm(s); u = np.cross(d, s); p = np.array(prof, float); r = np.abs(p[:, 1]).max()
    x, a = np.meshgrid(np.arange(p[0, 0], p[-1, 0], 1 / ppu), np.radians(np.arange(turn[1], turn[0], -np.degrees(1 / ppu / r)))); R = np.interp(x, p[:, 0], p[:, 1])[..., None]; n = np.cos(a)[..., None] * s + np.sin(a)[..., None] * u; P = o + x[..., None] * d + R * n; out, ok = sample(im, *look(c, P)); return out, ok & (((np.array(c["eye"]) - P) * n).sum(-1) > 0)
def ruler(img, ok, x0, y1, sx, sy, step, stepy, gain):
    a = 255 * (np.clip(img, 0, 255) / 255) ** (1 / gain); a[~ok] = (70, 0, 70); p = Image.fromarray(a.astype("u1")); d = ImageDraw.Draw(p); f = ImageFont.load_default(14); w, h = p.size
    for k in range(int(np.ceil(x0 / step)), int((x0 + w / sx) / step) + 1): u = (k * step - x0) * sx; d.line([(u, 0), (u, h)], fill=(255, 0, 220) if k % 5 == 0 else (90, 140, 170)); d.text((u + 2, 0), f"{k * step:g}"[:5], fill=(255, 255, 0), font=f)
    for k in range(int(np.ceil((y1 - h / sy) / stepy)), int(y1 / stepy) + 1): v = (y1 - k * stepy) * sy; d.line([(0, v), (w, v)], fill=(255, 0, 220) if k % 5 == 0 else (90, 140, 170)); d.text((1, v + 1), f"{k * stepy:g}"[:5], fill=(0, 255, 255), font=f)
    return p

def dark(l, ppu, x0):
    """Where the light of a line falls under .55 of the brightest place around: (start, end) of each dark ring, finer than a column."""
    from scipy.ndimage import gaussian_filter1d as G, maximum_filter1d as M
    l = G(l, .8); q = l / np.maximum(M(l, max(3, int(.3 * ppu))), 1); r = q < .55; i = np.flatnonzero(np.diff(r.astype(int))); at = lambda k: x0 + (k + (q[k] - .55) / (q[k] - q[k + 1]) + .5) / ppu
    return [(at(a), at(b)) for a, b in zip(i, i[1:]) if r[a + 1] and .012 * ppu < b - a < .3 * ppu]
def against(c, ours, theirs, ok, turn, ppu, x0, px):
    """Same ring in both sheets, by the nearest middle; median over the lit angles. px: pixels of the picture for one unit along the axis."""
    a, b = [v.mean(-1) for v in (theirs, ours)]; n = max(4, round(len(a) * 8 / (turn[1] - turn[0]))); lit = [(a[j:j + n].mean(), j) for j in range(0, len(a) - n, n) if ok[j:j + n].mean() > .97]; got = {}
    for m, j in lit:
        if m < .4 * max(lit)[0]: continue
        B = dark(b[j:j + n].mean(0), ppu, x0)
        for s, e in dark(a[j:j + n].mean(0), ppu, x0):
            t = min(B, key=lambda q: abs(sum(q) - s - e), default=None); k = next((k for k in got if abs(k - s) < .04), s); got.setdefault(k, []).append((s, e, *(t if t and abs(sum(t) - s - e) < .4 else (np.nan, np.nan))))
    out = []
    for k in sorted(got):
        if len(got[k]) < max(1, len([1 for m, _ in lit if m >= .4 * max(lit)[0]]) / 2): continue
        s, e, p, q = np.nanmedian(np.array(got[k]), 0) if not np.isnan(np.array(got[k])).all(0).any() else (*np.median(np.array(got[k])[:, :2], 0), np.nan, np.nan); out.append((s, e, p, q)); w = max(abs(s - p), abs(e - q)) * px
        print(f"RING {s:7.3f} to {e:7.3f}   ours {p:7.3f} to {q:7.3f}   move start {s - p:+.3f}, end {e - q:+.3f}   {w:4.1f} px" + ("" if w <= 1 else "  <- OFF")) if p == p else print(f"RING {s:7.3f} to {e:7.3f}   NOT in ours  <- OFF")
    return out

def test():
    R = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float); c = dict(R=R.tolist(), eye=[0, -10, 0], focal_px=1000., center=[200, 200], size=[400, 400]); im = np.zeros((400, 400, 3)); x, y = look(c, np.array([[.5, 0, .25]])); im[int(y[0]) - 2:int(y[0]) + 3, int(x[0]) - 2:int(x[0]) + 3] = 255
    o, ok = flat(c, im, (-1, 0, -1), (1, 0, 0), (0, 0, 1), (2, 2), 100); j, i = [q.mean() for q in np.nonzero(o[..., 0] > 128)]; assert abs(i / 100 - 1 - .5) < .02 and abs(1 - j / 100 - .25) < .02 and ok.all(), (i, j)
    o, ok = barrel(c, np.ones((400, 400, 3)), (0, 0, 0), (1, 0, 0), [(-1, .5), (1, .5)], (0, 360), 50); assert .4 < ok.mean() < .55; ruler(o, ok, -1, 360, 50, .5, .1, 30, 1.5)
    o, ok, S = bent(c, np.ones((400, 400, 3)), (1, 0, 0), (-1, 1), [(0, -1, -1), (0, -1, 0), (0, 0, .5), (0, 1, 0)], 50); h = [ok[len(ok) - 1 - int(s * 50)].mean() for s in (.5, 1.5, 2.6)]; assert h[0] == h[1] == 1 and h[2] == 0, h
    r = np.random.default_rng(2); g = np.kron(r.uniform(40, 200, (10, 10, 1)), np.ones((6, 6, 3))); o = np.full((200, 600, 3), 90.) + r.normal(0, 25, (200, 600, 3)); at = [(100, 100), (253, 97), (404, 106)]
    for k, (x, y) in enumerate(at): o[y - 30:y + 30, x - 30:x + 30] += g[:, ::-1] if k == 2 else g
    m, got = same(o, None, 0, 2, [(1, 1), (2.5, 1), (4., 1, 1)], (1, 1), 100); assert max(abs(a[0] - got[0][0] - (x - 100) / 100) + abs(a[1] - got[0][1] - (100 - y) / 100) for a, (x, y) in zip(got, at)) < .012 and min(a[2] for a in got) > .6, got
    a, b = np.full((90, 400, 3), 200.), np.full((90, 400, 3), 200.); a[:, 100:120] = 20; b[:, 112:132] = 20; (s, e, p, q), = against(c, b, a, np.ones((90, 400), bool), (0, 90), 200, 0, 100); assert abs(s - .5) < .01 and abs(e - .6) < .01 and abs(p - s - .06) < .005 and abs(q - e - .06) < .005, (s, e, p, q); print("unroll.py OK")
if __name__ == "__main__":
    if len(sys.argv) == 1: test(); sys.exit()
    p = argparse.ArgumentParser(); [p.add_argument(n) for n in ("camera", "picture", "out", "kind")]; p.add_argument("a"); p.add_argument("b"); p.add_argument("c"); p.add_argument("--size", nargs=2, type=float, default=(2, 2)); p.add_argument("--ppu", type=float, default=300); p.add_argument("--turn", nargs=2, type=float, default=(0, 360)); p.add_argument("--gain", type=float, default=1.8); p.add_argument("--same"); p.add_argument("--cell", nargs=2, type=float, default=(1, 1)); p.add_argument("--at", nargs=2, type=float, help="ruler numbers of the corner, else 0 0"); p.add_argument("--step", type=float, default=.1); p.add_argument("--against")
    g = p.parse_args([q if not (q.startswith("-") and q[1:2] in ".0123456789" and q[1:2]) else " " + q for q in sys.argv[1:]]); cam = json.load(open(g.camera, encoding="utf8")); im = np.asarray(Image.open(g.picture).convert("RGB"), float); V = lambda s: [float(q) for q in s.replace(" ", "").split(",")]
    if g.kind == "plane": o, ok = flat(cam, im, V(g.a), V(g.b), V(g.c), g.size, g.ppu); at = g.at or (0, 0); q = ruler(o, ok, at[0], at[1] + g.size[1], g.ppu, g.ppu, g.step, g.step, g.gain)
    elif g.kind == "fold":
        x0, x1 = V(g.b); o, ok, S = bent(cam, im, V(g.a), (x0, x1), [[float(z) for z in w.split(",")] for w in g.c.split()], g.ppu); at = (x0, 0); q = ruler(o, ok, x0, S[-1], g.ppu, g.ppu, g.step, g.step, g.gain); d = ImageDraw.Draw(q); [d.line([(0, (S[-1] - s) * g.ppu), (q.width, (S[-1] - s) * g.ppu)], fill=(255, 255, 255), width=3) for s in S[1:-1]]; print("FOLDS at s =", S.round(3).tolist())
    else: at = None; pr = [tuple(float(z) for z in w.split(":")) for w in g.c.split()]; o, ok = barrel(cam, im, V(g.a), V(g.b), pr, g.turn, g.ppu); q = ruler(o, ok, pr[0][0], g.turn[1], g.ppu, o.shape[0] / (g.turn[1] - g.turn[0]), g.step, 10, g.gain)
    if g.against and g.kind == "round":
        m, d = np.array(V(g.a)), np.array(V(g.b)); d = d / np.linalg.norm(d); mid = m + d * (pr[0][0] + pr[-1][0]) / 2; (x0, x1), (y0, y1) = look(cam, np.array([mid, mid + d * .1])); against(cam, barrel(cam, np.asarray(Image.open(g.against).convert("RGB"), float), V(g.a), V(g.b), pr, g.turn, g.ppu)[0], o, ok, g.turn, g.ppu, pr[0][0], np.hypot(x1 - x0, y1 - y0) * 10)
    if g.same:
        if at is None: sys.exit("--same: on a sheet made by plane or fold")
        m, got = same(o, ok, at[0], at[1] + o.shape[0] / g.ppu, [tuple(float(z) if z != "m" else 1 for z in w.split(",")) for w in g.same.split()], g.cell, g.ppu); [print(f"COPY {k + 1}: centre {x:.3f}, {y:.3f}   LIKE {l:.2f}" + ("" if l > .6 else "   <- another design, or hidden there")) for k, (x, y, l) in enumerate(got)]; q = ruler(m, np.ones(m.shape[:2], bool), -m.shape[1] / 2 / g.ppu, m.shape[0] / 2 / g.ppu, g.ppu, g.ppu, g.step, g.step, g.gain)
    q.save(g.out); print(g.out, q.size)
