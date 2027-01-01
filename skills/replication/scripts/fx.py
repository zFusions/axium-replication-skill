#!/usr/bin/env python3
"""The effects of a movement: flash, smoke, dust, sparks, on the marks of motion.py. See references/effects.md.
python fx.py fx.json OUT [--scene scene.blend] [--conf conf.json] [--quick | --fast]
fx.json needs "from", as anim.json does (motion.py): the clip or the picture that is copied. An effect is never invented.
OUT: the folder of rig.py, with OUT/anim/<movement>/anim.json. Writes OUT/fx/<name>/: the pictures to upload, <name>.luau, draft.png, sheet.png, <name>.mp4.
What is drawn here follows the numbers of a Roblox ParticleEmitter one by one: the same table makes the film and the emitter."""
import json, math, os, shutil, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import motion, rig
HZ = motion.HZ
KEYS = {"name", "mark", "delay", "at", "to", "on", "sheet", "count", "during", "life", "speed", "drag", "pull", "spread", "size", "clear", "colour", "turn", "spin", "add", "lit", "bright", "along", "front", "ball", "gather", "fly", "locked", "why"}
# ---- the pictures: real volumes, lit from above
def noise(n=64, seed=0, power=1.9):
    r = np.random.default_rng(seed); f = np.fft.fftn(r.normal(size=(n,) * 3)); k = np.sqrt(sum(np.square(x) for x in np.meshgrid(*[np.fft.fftfreq(n) * n] * 3, indexing="ij"))); k[0, 0, 0] = 1; v = np.real(np.fft.ifftn(f * k ** -power * (k > 1.5))); v = (v - v.mean()) / v.std(); return .5 + .5 * np.tanh(v * .75)
def look(V, p):
    from scipy.ndimage import map_coordinates
    return map_coordinates(V, [q * V.shape[0] for q in p], order=1, mode="grid-wrap")
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
FIRE = [.25, .75, 1, 1, 1], [.02, .12, .42, .80, .97], [0, .01, .05, .28, .80]      # by heat: dark red, red, orange, yellow, cream
def burn(h, cold=FIRE): return np.stack([np.interp(h, [0, .18, .5, .95, 1.5], v) for v in cold], -1)
def puff(kind, cells, px, seed=0, res=72, ramp=FIRE, fill=.2):
    """smoke, dust or fire, from birth to rags: (cells * cells, px, px, rgba), 0 to 1."""
    from scipy.ndimage import gaussian_filter, zoom
    n = cells * cells; A, B = noise(seed=seed), noise(seed=seed + 1); g = (np.arange(res) + .5) / res * 2 - 1; X, Y, Z = np.meshgrid(g, g, g, indexing="ij"); r = np.sqrt(X * X + Y * Y + Z * Z) + 1e-6; out = np.zeros((n, px, px, 4), "f4"); off = np.random.default_rng(seed + 7).random(3)
    for i in range(n):
        t = i / max(1, n - 1)
        if kind == "fire":      # a ball that swells at once, tears, cools from outside
            R = .42 + .34 * (1 - np.exp(-5 * t)); s = 1.05 / (1 + .8 * t); w = look(A, [X * .25 * s + off[0], Y * .25 * s + off[1], Z * .25 * s + off[2] - .12 * t]); d = look(B, [X * .55 * s + off[1] + .35 * w, Y * .55 * s + off[2], Z * .55 * s + off[0] + .35 * w - .2 * t]); f = 1 - np.abs(2 * d - 1); heat = np.clip((R + .42 * (w - .5) + .26 * (f - .55) - r) / .34, 0, 1) * smooth(-.35 + 1.15 * t, .1 + 1.15 * t, .62 * d + .38 * w); h = np.clip(heat.sum(1) / res * 5.2 * (1 - t) ** .8, 0, 1.6); c = burn(h, ramp); a = np.clip(h * 1.25, 0, 1)
        else:      # a ball pushed out in lumps, that opens into rags as it ages
            dust = kind == "dust"; R = (.4 if dust else .46) + .22 * (1 - np.exp(-2.6 * t)); s = 1 / (1 + .55 * t); w = look(A, [X * .26 * s + off[0] + .05 * t, Y * .26 * s + off[1], Z * .26 * s + off[2] - .16 * t]); d = look(B, [X * .5 * s + off[1] + .22 * w, Y * .5 * s + off[2] + .1 * t, Z * .5 * s + off[0] + .22 * w - .1 * t]); small = look(B, [X * 1.15 * s + off[2] + .3 * d, Y * 1.15 * s + off[0], Z * 1.15 * s + off[1] - .2 * t]); lump = np.abs(2 * d - 1) * (1 - .3 * t); D = np.clip((R + .50 * (w - .5) + .40 * (lump - .35) + .17 * (np.abs(2 * small - 1) - .35) - r) / (.10 + .32 * t + .12 * dust), 0, 1); D *= smooth(-.55 + 1.35 * t ** 1.3, .15 + 1.35 * t ** 1.3, .55 * d + .45 * w); D *= (9 if dust else 22) * (1 - .55 * t) / res
            top = np.exp(-1.15 * (np.cumsum(D[:, :, ::-1], 2)[:, :, ::-1] - D)); left = np.exp(-.8 * (np.cumsum(D, 0) - D)); sky = np.exp(-1.6 * gaussian_filter(D, res / 14) * res / 14); T = np.exp(-(np.cumsum(D, 1) - D)); e = T * (1 - np.exp(-D)); sky = sky * (.45 + .55 * smooth(-.8, .6, Z)); left = left * (.6 + .4 * smooth(.8, -.6, X)); a = e.sum(1); c = (e * (fill + (1.12 - fill) * (.64 * top + .26 * left + .10 * sky))).sum(1) / np.maximum(a, 1e-4); c = np.repeat(np.clip(c, 0, 1)[..., None], 3, -1)
        im = np.concatenate([c, a[..., None]], -1).transpose(1, 0, 2)[::-1]; u = px - 6; k = zoom(im, (u / res, u / res, 1), order=1)[:u, :u]; out[i, 3:3 + k.shape[0], 3:3 + k.shape[1]] = np.clip(k, 0, 1)
    out[..., 3] *= 1 - smooth(.86, .98, np.hypot(*np.meshgrid(*[(np.arange(px) + .5) / px * 2 - 1] * 2))); return out
def tongue(cells, px, seed=0, ramp=FIRE):
    """A jet of fire seen from the side, thrown towards the top of the picture. Each cell is another one."""
    y, x = np.meshgrid(1 - (np.arange(px) + .5) / px, (np.arange(px) + .5) / px * 2 - 1, indexing="ij"); V = noise(96, seed); out = []
    for i in range(cells * cells): o = np.random.default_rng(seed * 97 + i).random(3); f = look(V, [x * .3 + o[0], y * .45 + o[1], np.full_like(x, o[2])]); g = look(V, [x * .9 + o[1] + .3 * f, y * 1.1 + o[2], np.full_like(x, o[0])]); h = np.clip(1 - np.abs(x + .35 * (f - .5) * y) / (.07 + .5 * y ** .8), 0, 1) ** .7 * smooth(0, .05, y) * (1.75 - 1.55 * y) - 1.15 * np.clip(y - .12, 0, 1) * (1 - g); h = np.clip(h, 0, 1.5) * (1 - smooth(.8, .97, y)); out.append(np.concatenate([burn(h, ramp), np.clip(h * 1.3, 0, 1)[..., None]], -1))
    return np.stack(out).astype("f4")
def spot(kind, px):
    """streak: a spark, along its way. glow: a soft round light."""
    y, x = np.meshgrid(*[(np.arange(px) + .5) / px * 2 - 1] * 2, indexing="ij"); r = np.hypot(x, y); a = np.clip(np.exp(-(x / .1) ** 2) * np.clip(1 - np.abs(y), 0, 1) ** .7 * 1.2, 0, 1) if kind == "streak" else np.clip(1 - r, 0, 1) ** 2.2; return np.concatenate([np.ones((px, px, 3)), a[..., None]], -1)[None].astype("f4")
def picture(s, folder, name):
    """The cells of a sheet, made once: {"kind": "smoke", "cells": 8, "px": 1024, "seed": 1}. ramp: five colours by heat, [r, g, b] each. fill: light inside the smoke, .2 coal to .5 steam."""
    res = {8: 72, 4: 104}.get(int(s.get("cells", 1)), 120); k, c, px, seed = s["kind"], int(s.get("cells", 1)), int(s.get("px", 1024)), int(s.get("seed", 0)); assert px in (64, 128, 256, 512, 1024) and px % c == 0, f"{name}: px is 64 to 1024 and a multiple of the cells"; assert c in (1, 2, 4, 8), f"{name}: cells is 1, 2, 4 or 8"
    f = os.path.join(folder, f"{name}.png"); tag = os.path.join(folder, f"{name}.json"); from PIL import Image
    s = dict(s, v=3)      # v: up by one when the drawing changes
    if not (os.path.isfile(f) and os.path.isfile(tag) and json.load(open(tag, encoding="utf8")) == s):
        ramp = np.array(s["ramp"], float).T.tolist() if "ramp" in s else FIRE; F = puff(k, c, px // c, seed, res, ramp=ramp, fill=s.get("fill", .2)) if k in ("smoke", "dust", "fire") else tongue(c, px // c, seed, ramp) if k == "tongue" else spot(k, px); g = np.concatenate([np.concatenate(list(F[r * c:(r + 1) * c]), 1) for r in range(c)], 0); q = np.asarray(g); q = np.where(q[..., 3:] > 0, q, np.r_[q[..., :3][q[..., 3] > .3].mean(0), 0]); Image.fromarray((np.clip(q, 0, 1) * 255 + .5).astype("u1")).save(f, optimize=True); json.dump(s, open(tag, "w", encoding="utf8"))
    a = np.asarray(Image.open(f).convert("RGBA")).astype("f4") / 255; p = px // c; return np.stack([a[r * p:(r + 1) * p, q * p:(q + 1) * p] for r in range(c) for q in range(c)])
# ---- the particles, as Roblox moves them
def line(K, t):      # a NumberSequence or a ColorSequence
    K = K if isinstance(K, list) else [[0, K], [1, K]]; x = [k[0] for k in K]; v = [np.array([int(k[1][i:i + 2], 16) / 255 for i in (1, 3, 5)]) if isinstance(k[1], str) else k[1] for k in K]; return np.stack([np.interp(t, x, [q[i] for q in v]) for i in range(3)], -1) if isinstance(v[0], np.ndarray) else np.interp(t, x, v)
def pair(v): return v if isinstance(v, list) else [v, v]
def leaves(L, A, G, n):
    """Where a thing that flies starts, how fast it goes, when, for how long: {"fly": {"to": [1, 0, 0], "speed": 30, "seconds": .4}}."""
    t = A["marks"][L["mark"]]; g = G[L["on"]][min(n - 1, round(t * HZ))]; return g[:3, :3] @ np.array(L["at"], float) + g[:3, 3], rig.unit(np.array(L["fly"]["to"], float)) * L["fly"]["speed"], t, L["fly"]["seconds"]
def born(L, A, J, C, n, seed):
    """Every particle of a layer: when, from where, how fast. One table for the whole effect, the same at each run."""
    r = np.random.default_rng(seed); t0 = A["marks"][L["mark"]] + L.get("delay", 0) if "mark" in L else L.get("delay", 0); m = int(L["count"]); D = L.get("during", 0); start = t0 + (np.arange(m) + .5) / m * D if D else np.full(m, t0); G = motion.frames(J, C); i = np.clip(np.round(start * HZ).astype(int), 0, n - 1); on = L["on"]; g = G[on][i] @ np.linalg.inv(G[on][:1] * 0 + np.eye(4)); p = np.einsum("nij,j->ni", g[:, :3, :3], np.array(L["at"], float)) + g[:, :3, 3]; d = np.einsum("nij,j->ni", g[:, :3, :3], rig.unit(np.array(L.get("to", [0, 0, 1]), float)))
    if L.get("fly"): p0, way, tm, sec = leaves(L, A, G, n); p = p0 + way * np.clip(start - tm, 0, sec)[:, None]; d = np.tile(rig.unit(np.array(L.get("to") or L["fly"]["to"], float)), (m, 1))
    if L.get("gather"): u = r.normal(size=(m, 3)); u /= np.linalg.norm(u, axis=1)[:, None]; p = p + u * float(L["ball"]); d = -u      # from all around, towards the middle
    q = np.where(np.abs(d[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); x = np.cross(q, d); x /= np.linalg.norm(x, axis=1)[:, None]; z = np.cross(d, x); sx, sz = (np.radians(v) for v in pair(L.get("spread", 0))); a, b = r.uniform(-1, 1, m) * sx, r.uniform(-1, 1, m) * sz; w = d * (np.cos(a) * np.cos(b))[:, None] + x * (np.sin(a) * np.cos(b))[:, None] + z * np.sin(b)[:, None]
    if L.get("ball") and not L.get("gather"): u = r.normal(size=(m, 3)); p = p + np.einsum("nij,nj->ni", g[:, :3, :3], u / np.linalg.norm(u, axis=1)[:, None] * r.random(m)[:, None] ** (1 / 3) * np.array(L["ball"], float))
    U = lambda k, e=0: r.uniform(*pair(L.get(k, e)), m); return dict(t=start, p=p, v=w * U("speed")[:, None], life=U("life", 1), turn=U("turn"), spin=U("spin"), cell=r.integers(0, 64, m), g=np.linalg.inv(G[on][i]) if L.get("locked") and not L.get("fly") else None, fly=(way, tm, sec) if L.get("locked") and L.get("fly") else None)
def where(L, P, t, g=None):
    a = t - P["t"]; o = (a >= 0) & (a < P["life"]); a = a[o]; k = float(L.get("drag", 0)) * math.log(2); s = (1 - np.exp(-k * a)) / k if k > 1e-6 else a; f = np.array(L.get("pull", [0, 0, 0]), float); p = P["p"][o] + P["v"][o] * s[:, None] + .5 * f * a[:, None] ** 2; v = P["v"][o] * np.exp(-k * a)[:, None] + f * a[:, None]
    if P.get("fly"): way, tm, sec = P["fly"]; p = p + way * (np.clip(t - tm, 0, sec) - np.clip(P["t"][o] - tm, 0, sec))[:, None]
    if P["g"] is not None: M = g @ P["g"][o]; p = np.einsum("nij,nj->ni", M[:, :3, :3], p) + M[:, :3, 3]; v = np.einsum("nij,nj->ni", M[:, :3, :3], v)
    return o, a, a / P["life"][o], p, v
def stamp(im, tex, x, y, size, ang, col, a, add, hide):
    """One particle on the picture. add: 0 covers, 1 lights, between: both, as LightEmission does."""
    h, w = im.shape[:2]; c, s = math.cos(ang), math.sin(ang); R = size * (abs(c) + abs(s)) / 2 + 1; x0, x1, y0, y1 = max(0, int(x - R)), min(w, int(x + R) + 1), max(0, int(y - R)), min(h, int(y + R) + 1)
    if x1 <= x0 or y1 <= y0 or a < .003 or size < .5: return
    n = tex.shape[0]; T = tex
    while n > 2.2 * size and n >= 16: T = T[: n // 2 * 2, : n // 2 * 2].reshape(n // 2, 2, n // 2, 2, 4).mean((1, 3)); n = T.shape[0]
    Y, X = np.mgrid[y0:y1, x0:x1].astype("f4"); X = X + .5 - x; Y = Y + .5 - y; u = (X * c + Y * s) / size * n + n / 2 - .5; v = (-X * s + Y * c) / size * n + n / 2 - .5; ui, vi = np.floor(u).astype(int), np.floor(v).astype(int); fu, fv = (u - ui)[..., None], (v - vi)[..., None]; pick = lambda i, j: np.where(((i >= 0) & (i < n) & (j >= 0) & (j < n))[..., None], T[np.clip(j, 0, n - 1), np.clip(i, 0, n - 1)], 0); q = (pick(ui, vi) * (1 - fu) + pick(ui + 1, vi) * fu) * (1 - fv) + (pick(ui, vi + 1) * (1 - fu) + pick(ui + 1, vi + 1) * fu) * fv; al = q[..., 3:] * a * (1 if hide is None else hide(slice(y0, y1), slice(x0, x1))[..., None]); im[y0:y1, x0:x1] = q[..., :3] * col * al + im[y0:y1, x0:x1] * (1 - al * (1 - add))
class Over:
    """What the film of motion.py asks: how far the effect goes, the lamps, and the drawing on each picture."""
    dark = True
    def __init__(o, F, A, rep, J, C, S, folder):
        o.F, o.J, o.C, o.S, o.n, o.rep = F, J, C, S, len(next(iter(C.values()))), rep; o.T = {k: picture(s, folder, k) for k, s in F["sheets"].items()}; o.P = [born(L, A, J, C, o.n, 11 * i + F.get("seed", 1)) for i, L in enumerate(F["layers"])]; o.A = A
    def points(o):
        X = []
        for L, P in zip(o.F["layers"], o.P):
            if L.get("add", 0) >= .99 and o.F["sheets"][L["sheet"]]["kind"] in ("streak", "glow"): continue
            for t in np.linspace(0, o.n / HZ, 40):
                q, a, u, p, v = where(L, P, t, motion.frames(o.J, o.C)[L["on"]][min(o.n - 1, int(t * HZ))] if P["g"] is not None else None)
                if len(p): s = line(L["size"], u) * .3 * (1 - line(L.get("clear", 0), u) > .25); X += [p + np.array(e) * s[:, None] for e in np.eye(3).tolist() + (-np.eye(3)).tolist()]
        return np.concatenate(X) if X else np.zeros((0, 3))
    def lamps(o, idx):
        G = motion.frames(o.J, o.C); R = []
        for L in o.F.get("lights", []):
            t0 = o.A["marks"][L["mark"]] + L.get("delay", 0); t = idx / HZ - t0; p = np.einsum("nij,j->ni", G[L["on"]][idx][:, :3, :3], np.array(L["at"], float)) + G[L["on"]][idx][:, :3, 3]
            if L.get("fly"): p0, way, tm, sec = leaves(L, o.A, G, o.n); p = p0 + way * np.clip(idx / HZ - tm, 0, sec)[:, None]
            R.append(dict(at=p.tolist(), colour=line([[0, L["colour"]], [1, L["colour"]]], np.array([0.]))[0].tolist(), power=(np.interp(t, [k[0] for k in L["bright"]], [k[1] for k in L["bright"]], left=0, right=0) * 150 * (L["range"] / 10) ** 2 * (o.rep["size"] / 10) ** 0).tolist(), size=.05 * L["range"]))
        return R
    def draw(o, im, i, cam, G=None):
        """im: (h, w, 3) 0 to 1. cam: mid, M (its rows of axes), m (middle on the picture), k (pixels for one unit)."""
        h, w = im.shape[:2]; t = i / HZ; M, mid, m, k = np.array(cam["M"]), np.array(cam["mid"]), np.array(cam["m"]), cam["k"]; Z = None; G = G or {q: g[i:i + 1] for q, g in motion.frames(o.J, o.C).items()}; todo = []
        for L, P in zip(o.F["layers"], o.P):
            q, a, u, p, v = where(L, P, t, G[L["on"]][0] if P["g"] is not None else None)
            if len(p): b = (p - mid) @ M; todo.append((-L.get("front", 0) * 1e3 - b[:, 2].mean(), L, P, q, a, u, b, v @ M))
        if not todo: return im
        s = 4; dh, dw = h // s + 1, w // s + 1; Z = np.full(dh * dw, -1e9)
        for q in o.S: c = (motion.cloud(o.dense[q], G)[0] - mid) @ M; x = ((c[:, 0] - m[0]) * k + w / 2) // s; y = (h / 2 - (c[:, 1] - m[1]) * k) // s; z_ = (x >= 0) & (x < dw) & (y >= 0) & (y < dh); np.maximum.at(Z, (y[z_] * dw + x[z_]).astype(int), c[z_, 2])
        from scipy.ndimage import grey_closing, zoom
        Z = grey_closing(Z.reshape(dh, dw), 3); Z = np.kron(Z, np.ones((s, s), "f4"))[:h, :w]; Y = m[1] + (h / 2 - np.arange(h) - .5) / k; Z = np.maximum(Z, ((o.rep["floor"] - mid[2] - Y * M[2, 1]) / M[2, 2])[:, None]) if M[2, 2] > .02 else np.where((Y * M[2, 1] + mid[2] < o.rep["floor"])[:, None], 1e9, Z);      # the floor hides what sinks into it
        H = .06 * o.rep["size"]
        for _, L, P, q, a, u, b, v in sorted(todo, key=lambda e: -e[0]):
            tex = o.T[L["sheet"]]; nc = len(tex); size, clear, col = line(L["size"], u) * k, line(L.get("clear", 0), u), line(L.get("colour", "#ffffff"), u) * L.get("bright", 1); kind = o.F["sheets"][L["sheet"]]["kind"]; still = kind == "tongue"; soft = kind in ("smoke", "dust", "fire")
            for j in np.argsort(b[:, 2]):
                cell = P["cell"][q][j] % nc if still else min(nc - 1, int(u[j] * nc)); mix = u[j] * nc - int(u[j] * nc) if soft and not still else 0; T_ = tex[cell] if mix < .02 else tex[cell] * (1 - mix) + tex[min(nc - 1, cell + 1)] * mix; ang = math.radians(P["turn"][q][j] + P["spin"][q][j] * a[j]) if not L.get("along") else math.atan2(v[j, 0], v[j, 1]); stamp(im, T_, (b[j, 0] - m[0]) * k + w / 2, h / 2 - (b[j, 1] - m[1]) * k, size[j], ang, col[j], 1 - clear[j], L.get("add", 0), lambda ys, xs, z=b[j, 2]: np.clip((z - Z[ys, xs]) / H + .5, 0, 1))
        return im
    def paint(o, sd, wall, jobs, idx, res):      # on the pictures of the film, over the wall: light needs something behind it
        from PIL import Image
        cams = {}; W = np.asarray(wall.convert("RGB")).astype("f4") / 255; from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(3, initializer=hold, initargs=(o, W)) as ex: list(ex.map(one, [(os.path.join(sd, f"{v}_{q:04}.png"), os.path.join(sd, f"cam{v}.json"), int(idx[q]), res) for v, q in jobs], chunksize=8))
    def ready(o, F):      # points thick on the faces: what hides the smoke
        o.dense = {}
        for q, (V, B, W) in o.S.items():
            f = F[q]; p = V[f]; k = np.clip(np.ceil(np.linalg.norm(p - np.roll(p, 1, 1), axis=2).max(1) / (.025 * o.rep["size"])), 1, 24).astype(int); X, Y = [p.reshape(-1, 3)], [W[f].reshape(-1, W.shape[1])]
            for n in np.unique(k[k > 1]): g = np.array([[a / n, b / n, (n - a - b) / n] for a in range(n + 1) for b in range(n + 1 - a)]); X.append(np.einsum("ab,nbc->nac", g, p[k == n]).reshape(-1, 3)); Y.append(np.einsum("ab,nbc->nac", g, W[f][k == n]).reshape(-1, W.shape[1]))
            o.dense[q] = np.concatenate(X), B, np.concatenate(Y)
HELD = []
def hold(o, W): HELD[:] = [o, W]
def one(j):
    from PIL import Image
    f, c, i, res = j; o, W = HELD; im = Image.open(f).convert("RGBA"); k = json.load(open(c)); k["k"] *= res[0] / im.width; im = np.asarray(im if im.size == tuple(res) else im.resize(res, Image.LANCZOS)).astype("f4") / 255; a = im[..., 3:]; Image.fromarray((np.clip(o.draw(im[..., :3] * a + W * (1 - a), i, k), 0, 1) * 255 + .5).astype("u1")).save(f, compress_level=2)
def wide(b):
    """The radius of a ball, or the three half lengths of an oval, in the axes of Roblox."""
    x, y, z = b if isinstance(b, list) else [b] * 3; return "{%g, %g, %g}" % (x, z, y) if b else "false"
def luau(F, A, rep):
    y = lambda v: "{%s}" % ", ".join(f"{q:.5g}" for q in (v[0], v[2], -v[1])); num = lambda K: "{" + ", ".join(f"{{{a:.4g}, {b:.4g}}}" for a, b in (K if isinstance(K, list) else [[0, K], [1, K]])) + "}"; fly = lambda L: "{to = %s, speed = %g, seconds = %g}" % (y(L["fly"]["to"]), L["fly"]["speed"], L["fly"]["seconds"]) if L.get("fly") else "false"; col = lambda K: "{" + ", ".join(f"{{{a:.4g}, \"{b}\"}}" for a, b in (K if isinstance(K, list) else [[0, K], [1, K]])) + "}"; two = lambda v: "{%g, %g}" % tuple(pair(v)); R = []
    for L in F["layers"]:
        s = F["sheets"][L["sheet"]]; c = int(s.get("cells", 1)); R.append(f"\t{{name = \"{L['name']}\", mark = {json.dumps(L.get('mark', ''))}, delay = {L.get('delay', 0):g}, during = {L.get('during', 0):g}, count = {int(L['count'])}, on = \"{L['on']}\", at = {y(L['at'])}, to = {y(L.get('to') or (L.get('fly') or {}).get('to') or [0, 0, 1])}, fly = {fly(L)}, sheet = \"{L['sheet']}\", cells = {c}, still = {str(s['kind'] == 'tongue').lower()}, life = {two(L['life'])}, speed = {two(L.get('speed', 0))}, drag = {L.get('drag', 0):g}, pull = {y(L.get('pull', [0, 0, 0]))}, spread = {two(L.get('spread', 0))}, size = {num(L['size'])}, clear = {num(L.get('clear', 0))}, colour = {col(L.get('colour', '#ffffff'))}, turn = {two(L.get('turn', 0))}, spin = {two(L.get('spin', 0))}, add = {L.get('add', 0):g}, lit = {L.get('lit', 0):g}, bright = {L.get('bright', 1):g}, along = {str(bool(L.get('along'))).lower()}, front = {L.get('front', 0):g}, ball = {wide(L.get('ball'))}, gather = {str(bool(L.get('gather'))).lower()}, locked = {str(bool(L.get('locked'))).lower()}}},")
    Q = [f"\t{{mark = \"{L['mark']}\", delay = {L.get('delay', 0):g}, on = \"{L['on']}\", at = {y(L['at'])}, fly = {fly(L)}, colour = \"{L['colour']}\", range = {L['range']:g}, bright = {num(L['bright'])}}}," for L in F.get("lights", [])]; text = open(os.path.join(HERE, "fx.luau"), encoding="utf8").read()
    for a, b in (("%NAME%", F["name"]), ("%WHAT%", str(F.get("what", "")).replace("\n", " ")), ("%ANIM%", F["anim"]), ("%SHEETS%", "\n".join(f"\t{k} = \"\",      -- {k}.png" for k in F["sheets"])), ("%LAYERS%", "\n".join(R)), ("%LIGHTS%", "\n".join(Q))): text = text.replace(a, b)
    return text
def check(F, A, rep, J):
    """What makes an effect heavy, invisible or false in the game."""
    bad, note = [], []; own = set(); live = 0; T = np.linspace(0, A["seconds"], 60)
    for L in F["layers"]:
        n = L.get("name", "?"); extra = set(L) - KEYS; extra and bad.append(f"{n}: unknown {sorted(extra)}"); L.get("mark") in (None, *A.get("marks", {})) or bad.append(f"{n}: {A['name']} has no mark {L.get('mark')}: {sorted(A.get('marks', {}))}"); L.get("on") in J or bad.append(f"{n}: no joint {L.get('on')}"); L["sheet"] in F["sheets"] or bad.append(f"{n}: no sheet {L['sheet']}"); len(L["size"]) <= 20 if isinstance(L["size"], list) else True or bad.append(f"{n}: 20 points at most in a sequence"); max(pair(L["life"])) <= 20 or bad.append(f"{n}: a particle lives 20 s at most")
        for k in ("size", "clear", "colour"): v = L.get(k); isinstance(v, list) and (v[0][0] != 0 or v[-1][0] != 1) and bad.append(f"{n}: {k} starts at 0 and ends at 1")
        c = L.get("clear", 0); end = c[-1][1] if isinstance(c, list) else c; end >= .97 or F["sheets"].get(L["sheet"], {}).get("kind") in ("smoke", "dust", "fire") or bad.append(f"{n}: POPS OUT, still {100 * (1 - end):.0f} % there when it dies"); r = L["count"] / L["during"] if L.get("during") else 0; r <= 100 or bad.append(f"{n}: {r:.0f} a second, a phone gives 100 at most"); own.add((n)); L.get("ball") and not L.get("during") and bad.append(f"{n}: ball needs during, the particles are born one after the other in the game"); L.get("ball") and r > 60 and bad.append(f"{n}: ball gives one particle a picture, 60 a second at most"); L.get("gather") and not isinstance(L.get("ball"), (int, float)) and bad.append(f"{n}: gather needs ball, one number, the distance it comes from")
        if L.get("fly"): set(L["fly"]) == {"to", "speed", "seconds"} or bad.append(f"{n}: fly is to, speed, seconds"); (L.get("ball") or L.get("delay", 0) < 0 or "mark" not in L) and bad.append(f"{n}: what flies leaves on its mark, without ball or a delay under 0"); L.get("delay", 0) + L.get("during", 0) <= L["fly"].get("seconds", 0) + 1e-6 or note.append(f"{n}: goes on after the end of the flight, at the place where it stopped")
    len(own) == len(F["layers"]) or bad.append("two layers have the same name"); len(F["layers"]) <= 16 or bad.append(f"{len(F['layers'])} emitters: 16 at most for one effect"); len(F.get("lights", [])) <= 2 or bad.append("2 lights at most"); return bad, note
def main(a):
    fast, quick = "--fast" in a, "--quick" in a; opt = {k: a[a.index(k) + 1] for k in ("--scene", "--conf") if k in a}; p = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] not in opt)]; F = json.load(open(p[0], encoding="utf8")); out = p[1]
    if no := motion.source(F, os.path.dirname(os.path.abspath(p[0]))): print("PROBLEM", no); return 2
    if not fast and not os.environ.get("CALM_TURN"): import subprocess; return subprocess.run([sys.executable, os.path.join(HERE, "calm.py"), "--max", "900", "--", sys.executable, os.path.abspath(__file__), *a]).returncode
    t = time.time(); A = json.load(open(os.path.join(out, "anim", F["anim"], "anim.json"), encoding="utf8")); rep, J = motion.skeleton(out); S, faces = motion.skin_of(os.path.join(out, "rigged.glb")); C, _, _, _ = motion.build(A, rep, J, S); bad, note = check(F, A, rep, J); [print("PROBLEM", b) for b in bad]
    if bad: return 2
    od = os.path.abspath(os.path.join(out, "fx", F["name"])); os.makedirs(od, exist_ok=True); O = Over(F, A, rep, J, C, S, od); O.ready(faces); open(os.path.join(od, f"{F['name']}.luau"), "w", encoding="utf8", newline="\n").write(luau(F, A, rep)); json.dump(F, open(os.path.join(od, "fx.json"), "w", encoding="utf8"), indent=1, ensure_ascii=False)
    n = O.n; G = motion.frames(J, C); live = [sum(int(((i / HZ >= P["t"]) & (i / HZ < P["t"] + P["life"])).sum()) for P in O.P) for i in range(n)]; print(f"MEASURED {len(F['layers'])} emitters, {sum(L['count'] for L in F['layers'])} particles, {max(live)} at once at most")
    if fast:
        from PIL import Image, ImageDraw
        X = np.concatenate([motion.cloud(v, {k: g[[0, n - 1]] for k, g in G.items()}).reshape(-1, 3)[::7] for q, v in S.items() if "Ground" not in v[1]] + [O.points()]); mid = (X.min(0) + X.max(0)) / 2; f = np.array(rep["front"], float); cw, ch = 520, 360; m0 = min(L_ for L_ in (A["marks"][L["mark"]] + L.get("delay", 0) for L in F["layers"])); pick = [max(0, min(n - 1, round((m0 + d) * HZ))) for d in F.get("look", [0, .034, .067, .1, .15, .25, .4, .6, .9, 1.3, 1.8, 2.5])]; views = [v or [-35, 14] for v in (F.get("views") or A.get("views") or [None, [62, 8]])[:2]]; sheet = Image.new("RGB", (cw * 4, ch * math.ceil(len(pick) / 4) * len(views)))
        for vi, (az, el) in enumerate(views):
            d = rig.unit((rig.spinmat([0, 0, 1], az) @ np.r_[f[:2], 0]) * math.cos(math.radians(el)) + np.array([0, 0, math.sin(math.radians(el))])); x = rig.unit(np.cross([0, 0, 1.], d)); M = np.stack([x, np.cross(d, x), d], 1); b = (X - mid) @ M; m = (b.min(0) + b.max(0)) / 2; k = min(cw / np.ptp(b[:, 0]), ch / np.ptp(b[:, 1])) * .94; cam = dict(mid=mid, M=M, m=m[:2], k=k)
            for i, w in enumerate(pick):
                im = Image.new("RGB", (cw, ch), (30, 38, 62)); D = ImageDraw.Draw(im); g = {q: v[w:w + 1] for q, v in G.items()}; Q = []
                for q in S: t_ = ((motion.cloud(S[q], g)[0] - mid) @ M)[faces[q]]; nn = np.cross(t_[:, 1] - t_[:, 0], t_[:, 2] - t_[:, 0]); s = nn[:, 2] > 1e-9; lit = np.clip(.3 + .6 * (nn @ rig.unit([-.45, .65, .6])) / np.maximum(np.linalg.norm(nn, axis=1), 1e-12), .2, 1); xy = np.stack([(t_[..., 0] - m[0]) * k + cw / 2, ch / 2 - (t_[..., 1] - m[1]) * k], 2); Q += list(zip(t_[s][..., 2].mean(1), xy[s].reshape(-1, 6).tolist(), lit[s]))
                [D.polygon(e, fill=(int(112 * l), int(116 * l), int(128 * l))) for _, e, l in sorted(Q, key=lambda v: v[0])]; r = O.draw(np.asarray(im).astype("f4") / 255, w, cam, g); im = Image.fromarray((np.clip(r, 0, 1) * 255).astype("u1")); ImageDraw.Draw(im).text((10, 8), f"{w / HZ:.2f} s   {live[w]} particles", fill=(255, 255, 255)); sheet.paste(im, (i % 4 * cw, (vi * math.ceil(len(pick) / 4) + i // 4) * ch))
        sheet.save(os.path.join(od, "draft.png")); print(f"FX {F['name']}: {time.time() - t:.0f} s. LOOK AT {os.path.join(od, 'draft.png')}"); return 0
    A = dict(A, name=F["name"], what=F.get("what", A["what"]), views=F.get("views") or A.get("views")); mp = motion.film(A, C, out, od, rep, J, S, quick, os.path.abspath(opt["--conf"]) if "--conf" in opt else None, os.path.abspath(opt["--scene"]) if "--scene" in opt else None, O); print(f"FX {F['name']}: {time.time() - t:.0f} s. LOOK AT {os.path.join(od, 'sheet.png')}, then {mp}"); return 0
def test():
    L = dict(name="a", on="Root", at=[0, 0, 0], to=[1, 0, 0], sheet="s", count=1, life=1, speed=10, drag=1, size=1, pull=[0, 0, -2]); J = {"Root": dict(up=None, at=np.zeros(3), dofs=[])}; C = {}; P = dict(t=np.zeros(1), p=np.zeros((1, 3)), v=np.array([[10., 0, 0]]), life=np.array([2.]), g=None); o, a, u, p, v = where(L, P, 1.); assert abs(v[0, 0] - 5) < 1e-6 and abs(v[0, 2] + 2) < 1e-6 and abs(p[0, 0] - 5 / math.log(2)) < 1e-6 and abs(p[0, 2] + 1) < 1e-6 and u[0] == .5, (p, v)      # drag 1: half the speed after one second
    assert np.allclose(line([[0, "#ff0000"], [1, "#0000ff"]], np.array([.5])), [[.5, 0, .5]]) and line([[0, 1], [.5, 3], [1, 0]], np.array([.25]))[0] == 2
    im = np.full((40, 40, 3), .5, "f4"); T = np.ones((8, 8, 4), "f4"); stamp(im, T, 20, 20, 16, 0, np.ones(3), .5, 0, None); assert abs(im[20, 20, 0] - .75) < 1e-5 and im[2, 2, 0] == .5; im[:] = .5; stamp(im, T, 20, 20, 16, .3, np.ones(3), .25, 1, None); assert abs(im[20, 20, 0] - .75) < 1e-5      # 0 covers, 1 adds
    G1 = dict(name="x", seconds=1, marks={"Go": .5}); J1 = {"Root": dict(up=None, at=np.zeros(3), dofs=[])}; far = born(dict(L, mark="Go", count=4, during=.4, speed=0, drag=0, pull=[0, 0, 0], fly=dict(to=[0, 1, 0], speed=10, seconds=.2)), G1, J1, {("Root", "up"): np.zeros(61)}, 61, 1); assert np.allclose(far["p"][:, 1], [.5, 1.5, 2, 2]) and abs(far["p"][:, [0, 2]]).max() < 1e-9, far["p"]      # it leaves, then stays where it stopped
    F = puff("smoke", 2, 32, 1, 24); assert F.shape == (4, 32, 32, 4) and F[0, 16, 16, 3] > .8 and F[-1, ..., 3].max() < F[0, ..., 3].max() and F[0, 9, 16, 0] > F[0, 22, 16, 0], F[0, :, 16, 0]      # solid at birth, gone at the end, lit from above
    bad, _ = check(dict(layers=[dict(L, mark="No", sheet="s", during=.1, count=30)], sheets={"s": dict(kind="streak")}), dict(name="x", seconds=1, marks={"Fire": 0}), {}, J); assert len(bad) == 3, bad; print("fx.py OK")
if __name__ == "__main__": sys.exit(main(sys.argv[1:]) if sys.argv[1:] else test())
