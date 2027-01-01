"""Real materials whose look is in the surface (wood, cast iron, rust, stone): pictures drawn by calculation, never a piece of the photo. Colour, roughness and metal, relief.
from texture import Sheet
S = Sheet((6.4, 3.2), 160, seed=1)                  size in world units, pixels per unit; every noise repeats at the edges
S.wood((.10,.07,.05), (.03,.02,.015), plank=.8)     light and dark colour (linear), grain along the first axis, a joint every .8 (0: none)
S.iron((.35,.36,.38), rough=.42, pit=.5, rust=.3)   metal with cloudy roughness, small hits, brown in the hollows
S.crack([(u, v), ...], width=.02)                   one crack, a line in world units: trace the ones you SEE with kit.py at(), they are what the eye compares
S.cracks(n, box, length=.4, width=.012, turn=.9)    n more of the same kind inside box (u0, v0, u1, v1), for the sides nobody showed
S.wear([(u, v), ...], width=.03, colour, chip=.6)   pale worn line along an edge, broken in chips
S.stain((u, v), radius, colour, strength=.5)        rust or dirt under a bolt
S.save("tex/side")                                  tex/side_col.png, tex/side_orm.png (roughness green, metal blue), tex/side_nor.png
Then in model.py: MATERIALS.update(side=dict(base=(.1,.07,.05), roughness=.6, tex="tex/side", tile=(6.4,3.2), origin=(-4.8,0,0), grain=(1,0,0)))
grain: the axis of the world that the first side of the picture follows; around=((0,0,2.8),(1,0,0)): wrapped round that axis, for a barrel. The place (u, v) in a Sheet = (along the grain, across it) - origin, so what is traced falls where it is seen.
FASTEST, and enough whenever lift.py follows: python texture.py auto model.py      draws a plain sheet for every material whose tex= does not exist yet: iron when metallic >= .5, wood with grain=, plastic or enamel when roughness <= .5, else sawn end or stone; colour and roughness are those of the material. No crack, no stain by hand: lift.py takes the real ones from the picture. lift.py all does it by itself.
Shadows never go in a Sheet: only colour, roughness, metal and relief. Self-test: python texture.py"""
import os, sys
import numpy as np
from PIL import Image

class Sheet:
    def __init__(s, size, ppu=160, seed=0):
        s.size, s.ppu = size, ppu; s.w, s.h = [int(round(v * ppu)) for v in size]; s.r = np.random.default_rng(seed); s.col = np.ones((s.h, s.w, 3)) * .5; s.rough, s.metal, s.z = np.full((s.h, s.w), .6), np.zeros((s.h, s.w)), np.zeros((s.h, s.w)); s.Y, s.X = np.mgrid[:s.h, :s.w]
    def noise(s, u, v=None, octaves=4, fall=.5):
        """Clouds from 0 to 1 whose largest spots measure u by v world units. Repeats at the edges."""
        v = v or u; o, t = np.zeros((s.h, s.w)), 0.
        for k in range(octaves):
            nx, ny = max(1, round(s.size[0] / u * 2 ** k)), max(1, round(s.size[1] / v * 2 ** k))
            if nx > s.w / 2 and ny > s.h / 2: break
            nx, ny = min(nx, s.w), min(ny, s.h); g = s.r.random((ny, nx)); x, y = s.X * nx / s.w, s.Y * ny / s.h; i, j = x.astype(int), y.astype(int); a, b = x - i, y - j; a, b = a * a * (3 - 2 * a), b * b * (3 - 2 * b); q = lambda m, n: g[(j + m) % ny, (i + n) % nx]
            o += fall ** k * ((q(0, 0) * (1 - a) + q(0, 1) * a) * (1 - b) + (q(1, 0) * (1 - a) + q(1, 1) * a) * b); t += fall ** k
        o /= t; lo, hi = np.quantile(o, [.02, .98]); return np.clip((o - lo) / max(hi - lo, 1e-9), 0, 1)
    def blend(s, k, colour=None, rough=None, metal=None, q=np.s_[:]):
        k = np.clip(k, 0, 1)
        if colour is not None: s.col[q] = s.col[q] * (1 - k[..., None]) + np.asarray(colour, float) * k[..., None]
        if rough is not None: s.rough[q] = s.rough[q] * (1 - k) + rough * k
        if metal is not None: s.metal[q] = s.metal[q] * (1 - k) + metal * k
    def wood(s, light, dark, plank=0, grain=1., rough=.62, streak=1.6):
        f, m, c = s.noise(streak, .028, 4, .7), s.noise(1.5 * streak, .16, 3), s.noise(1.1, .7, 3); k = np.clip(.45 * f + .35 * m + .35 * c - .08, 0, 1) ** 1.2; s.col = np.asarray(dark, float) * (1 - k[..., None]) + np.asarray(light, float) * k[..., None]; s.rough = rough + .16 * (.5 - m); s.metal[:] = 0; s.z += .006 * grain * f + .004 * grain * m
        pore = np.clip((s.noise(.5, .012, 2, .8) - .8) * 5, 0, 1); s.blend(.55 * pore, np.asarray(dark) * .35); s.z -= .006 * grain * pore
        if plank:
            for v in np.arange(plank, s.size[1] - 1e-6, plank): s.crack([(0, v), (s.size[0], v)], .014, .012)
    def end(s, light, dark, rough=.7):
        """End of a beam, sawn across: no long grain, blotches."""
        k = .55 * s.noise(.35, .5, 4) + .3 * s.noise(.05, None, 2) + .15 * s.noise(.9); s.col = np.asarray(dark, float) * (1 - k[..., None]) + np.asarray(light, float) * k[..., None]; s.rough[:] = rough; s.metal[:] = 0; s.z += .004 * s.noise(.05, None, 2)
    def iron(s, colour, rough=.42, pit=.5, rust=.2, metal=1., brush=.4):
        c, f = s.noise(.9, None, 4), s.noise(.10, None, 3); s.col = np.asarray(colour, float) * (.82 + .3 * c + .12 * f - .06)[..., None]; s.metal[:] = metal; s.rough = rough + .20 * (c - .5) + .10 * (f - .5) + brush * .1 * (s.noise(.5, .012, 2) - .5); s.z += .0025 * pit * f
        h = np.clip((s.noise(.045, None, 2) - .86) * 7, 0, 1); s.z -= .003 * pit * h; s.rough += .08 * h; k = np.clip((s.noise(.7, None, 4) - (1 - .55 * rust)) * 4, 0, 1); s.blend(.6 * k, (.10, .045, .022), .62, metal * .55)
    def smooth(s, colour, rough=.35):
        """Plastic, enamel, rubber, clean paint: one colour, hardly anything on it."""
        c = s.noise(.8, None, 3); s.col = np.asarray(colour, float) * (.97 + .06 * c)[..., None]; s.rough = rough + .06 * (c - .5); s.metal[:] = 0; s.z += .0004 * s.noise(.06, None, 2)
    def rag(s, u, v=None, k=2):
        """One cloud kept and shifted: a new one for each stroke costs a second."""
        if not hasattr(s, "kept"): s.kept = {}
        if (u, v, k) not in s.kept: s.kept[u, v, k] = s.noise(u, v, k)
        return np.roll(s.kept[u, v, k], (int(s.r.integers(s.h)), int(s.r.integers(s.w))), (0, 1))
    def near(s, line, reach):
        """The window round a line, the distance of its pixels to the line in world units, and the share of the way along it."""
        P = np.asarray(line, float) * s.ppu; m = reach * s.ppu + 2; x0, y0 = np.clip((P.min(0) - m).astype(int), 0, [s.w, s.h]); x1, y1 = np.clip((P.max(0) + m).astype(int) + 1, 0, [s.w, s.h]); q = np.s_[y0:y1, x0:x1]; X, Y = s.X[q] + .5, s.Y[q] + .5; best, way = np.full(X.shape, 1e9), np.zeros(X.shape); L = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        for a, b, l in zip(P[:-1], P[1:], L): d = b - a; n = max(d @ d, 1e-9); t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1]) / n, 0, 1); e = np.hypot(X - a[0] - t * d[0], Y - a[1] - t * d[1]); k = e < best; best[k] = e[k]; way[k] = (l + t[k] * np.sqrt(n)) / max(L[-1], 1e-9)
        return q, best / s.ppu, way
    def crack(s, line, width=.02, depth=.02, colour=(.012, .008, .006), rag=.5):
        q, d, t = s.near(line, width * 4); w = width / 2 * (.45 + .55 * np.sin(np.pi * np.clip(t, .04, .96)) ** .5) * (1 + rag * (s.rag(.06)[q] - .5) * 2); k = np.clip((w - d) * s.ppu + .5, 0, 1); s.blend(.92 * k, colour, .85, 0, q); s.z[q] -= depth * np.clip(1 - d / np.maximum(w * 1.6, 1e-6), 0, 1)
        lip = np.exp(-((d - w * 1.7) / (width * .6)) ** 2) * (1 - k); s.col[q] *= (1 + .22 * lip)[..., None]; s.z[q] += depth * .12 * lip
    def cracks(s, n, box, length=.4, width=.012, turn=.9, heading=0., **k):
        for _ in range(n):
            p = np.array([s.r.uniform(box[0], box[2]), s.r.uniform(box[1], box[3])]); a = heading + s.r.normal(0, .35); Q = [p]
            for _ in range(5): a += s.r.normal(0, turn * .6); p = p + length / 5 * np.array([np.cos(a), np.sin(a)]); Q.append(np.clip(p, box[:2], box[2:]))
            s.crack(Q, width * s.r.uniform(.6, 1.2), **k)
    def wear(s, line, width=.03, colour=(.35, .33, .30), chip=.6, rough=.5, metal=None):
        """metal=1 with a colour near 0: soot, tar, a deep hole. As plain dark paint it would shine grey under a grazing lamp."""
        q, d, _ = s.near(line, width * 2.5); w = width * (1 - chip + chip * 1.6 * s.rag(.12, None, 3)[q]); s.blend(.85 * np.clip((w - d) / (.35 * width) + .5, 0, 1), colour, rough, metal, q)
    def stain(s, at, radius, colour, strength=.5):
        q, d, _ = s.near([at, at], radius * 1.8); s.blend(strength * np.clip(1.2 - d / radius * (.7 + .6 * s.rag(.15, None, 3)[q]), 0, 1), colour, q=q)
    def save(s, path, relief=1.):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True); g = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype("u1")[::-1]; c = np.clip(s.col, 0, 1); Image.fromarray(g(np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055))).save(path + "_col.png"); Image.fromarray(g(np.stack([np.ones_like(s.rough), np.clip(s.rough, .04, 1), s.metal], -1))).save(path + "_orm.png")
        dx, dy = [(np.roll(s.z, -1, a) - np.roll(s.z, 1, a)) / 2 * s.ppu * relief for a in (1, 0)]; n = np.stack([-dx, -dy, np.ones_like(dx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); Image.fromarray(g(n / 2 + .5)).save(path + "_nor.png")      # row 0 of the arrays is the bottom, as v in Blender

def auto(materials, most=2048):
    """A plain sheet for each material that names one and has none. Returns the names drawn."""
    done = []
    for i, (n, m) in enumerate(materials.items()):
        t = m.get("tex")
        if not t or t in done or os.path.exists(t + "_col.png"): continue
        b = m.get("base", (.2, .2, .2)); b = b[0][1] if isinstance(b[0], (tuple, list)) else b; b = np.asarray(b, float); w, h = m.get("tile", (1.6, 1.6)); h = max(h, w / 4); S = Sheet((w, h), min(300, most / max(w, h)), i + 1); r = m.get("roughness", .6)
        if m.get("metallic", 0) >= .5: S.iron(b, r, .3, .25, m["metallic"])
        elif m.get("grain"): S.wood(b * 1.35, b * .5, rough=r)
        elif r <= .5: S.smooth(b, r)
        else: S.end(b * 1.25, b * .7, r)
        S.save(t); done.append(t)
    return done

def test():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as t:
        M = dict(a=dict(base=(.2, .1, .05), tex=t + "/a", tile=(2, 1), grain=(1, 0, 0)), b=dict(base=(.2, .2, .2), metallic=1, tex=t + "/b"), c=dict(base=(.1, .1, .1))); assert auto(M, 128) == [t + "/a", t + "/b"] and auto(M, 128) == [] and np.asarray(Image.open(t + "/b_orm.png"))[..., 2].mean() > 200 > 9 > np.asarray(Image.open(t + "/a_orm.png"))[..., 2].mean()
    S = Sheet((2, 1), 100, 3); S.wood((.3, .2, .1), (.05, .03, .02), plank=.5); a = S.col.copy(); assert S.col.shape == (100, 200, 3) and np.abs(a[:, 0] - a[:, -1]).mean() < .06, "does not repeat"
    S.crack([(.5, .25), (1.5, .25)], .04); assert S.col[25, 100].max() < .05 and abs(S.col[80, 100] - a[80, 100]).max() < 1e-9 and S.z[25, 100] < S.z[80, 100]
    S.iron((.4, .4, .4)); assert S.metal.mean() > .8 and .2 < S.rough.mean() < .7; S.cracks(3, (0, 0, 2, 1)); S.wear([(0, .9), (2, .9)]); S.stain((1, .5), .2, (.2, .1, .05))
    with TemporaryDirectory() as t:
        S.save(t + "/a"); n = np.asarray(Image.open(t + "/a_nor.png")).astype(int); assert n[..., 2].min() > 120 and Image.open(t + "/a_orm.png").size == (200, 100)
    print("texture.py OK")
if __name__ == "__main__":
    if sys.argv[1:2] == ["auto"]:
        import contextlib, io, kit
        with contextlib.redirect_stdout(io.StringIO()): kit.load(sys.argv[2])
        print("SHEETS drawn:", ", ".join(auto(kit.MATERIALS)) or "none, all there")
    else: test()
