"""Skeleton warrior, chibi, axe and shield. 1 unit = 100 px of the reference. X right of the picture, the warrior looks to -Y.
Every corner was read on the enlarged picture (x, y in pixels of the original); the third number is how far the point comes out of the middle plane of its part."""
import json
from kit import *
import kit
use("camera.json", image="image.png")
PAIRS.update({'cheek': ((223.5, 297), (413, 301)), 'cuffbot': ((210, 197), (436, 204)), 'cuffin': ((250, 145), (402, 150)), 'cuffout': ((187, 184), (466, 193)), 'cufftop': ((232, 129), (422, 134)), 'cuffouttop': ((187, 173), (467, 180)), 'hoodlow': ((213, 334), (432, 338)), 'hoodside': ((202, 262), (444, 272)), 'archlow': ((302, 268), (329, 267)), 'archbev': ((258, 219), (391, 224)), 'sockout': ((241, 268), (396, 272)), 'bandend': ((187, 248), (459, 257))})      # the same points left and right of the head, read on the picture
_, N = symmetry(); YAW = math.atan2(N[1], N[0])      # the head looks a little to the left

# ---- colours, 0 to 255, one table
COLORS.update(iron=(166, 162, 158), leather=(162, 137, 125), bone=(228, 180, 130), strap=(152, 81, 65), cloth=(135, 60, 74), tunic=(111, 112, 116),
              trousers=(82, 74, 70), wood=(126, 108, 97), lining=(74, 58, 52), boot=(80, 83, 85), dark=(46, 34, 30), eye=(255, 252, 78), glove=(128, 131, 134))

# lit so strongly that the picture is white: the colour of the piece stays bone or iron, the rest goes to the light layer
COLORS.update(iron_hi=(240, 238, 238), iron_dk=(58, 60, 62), gap=(112, 80, 55), horn_hi=(252, 226, 200), notch=(238, 172, 124), tooth_=(120, 120, 122), crease=(84, 56, 36), pale=(246, 208, 162), knob=(208, 178, 152), strap_hi=(170, 94, 75), leather_lt=(190, 162, 148), iron_lt=(200, 197, 193), tooth=(108, 108, 110), toe=(78, 80, 83), brown=(72, 58, 50), hollow=(134, 113, 103), seam=(92, 78, 70), boot_hi=(140, 142, 145), glove_hi=(206, 208, 212), iron_md=(108, 108, 110), tunic_dk=(50, 51, 54), joint_=(112, 78, 52), glove_dk=(48, 50, 52), boot_dk=(40, 42, 44), cloth_hi=(222, 84, 104), bone_hi=(255, 250, 240)); LIGHT.update(iron_hi="iron", iron_dk="iron", gap="bone", horn_hi="bone", notch="bone", tooth_="iron", crease="bone", tunic_dk="tunic", joint_="bone", glove_dk="glove", boot_dk="boot", cloth_hi="cloth", bone_hi="bone", pale="bone", knob="bone", strap_hi="strap", leather_lt="leather", iron_lt="iron", tooth="iron", toe="boot", brown="glove", hollow="leather", seam="leather", boot_hi="boot", glove_hi="glove", iron_md="iron")
# ---- helpers
Rc = C["R"]
class Frame:
    """Middle plane of a part: away = direction going into the picture (camera: right, down, into), through the pixel (x, y) at world depth d."""
    def __init__(s, away, x, y, d, world=False): v = np.array(away, float); v = v if world else v @ Rc; s.L = v / np.linalg.norm(v); s.base = float(on(x, y, d) @ s.L)
    def at(s, x, y, F=0.): r = ray(x, y); return C["eye"] + r * (s.base - F - C["eye"] @ s.L) / (r @ s.L)
def tilt(yaw, deg): a = math.radians(deg); return (-math.sin(yaw) * math.cos(a), math.cos(yaw) * math.cos(a), -math.sin(a))      # world: into the picture, leaning back
HEAD = Frame(tilt(YAW, 20), 324, 262, 0, True); BODY = Frame(tilt(YAW, 0), 300, 480, 0, True)
def even(Q, T):
    """Same facet, better cut: flips the inner edges until no triangle is a splinter (Delaunay)."""
    T = [list(t) for t in T]; o = lambda a, b, c: (Q[b][0] - Q[a][0]) * (Q[c][1] - Q[a][1]) - (Q[b][1] - Q[a][1]) * (Q[c][0] - Q[a][0])
    ang = lambda p, a, b: math.acos(max(-1, min(1, float((Q[a] - Q[p]) @ (Q[b] - Q[p]) / (np.linalg.norm(Q[a] - Q[p]) * np.linalg.norm(Q[b] - Q[p]) + 1e-12)))))
    for _ in range(200):
        E = {}; done = True
        for i, t in enumerate(T):
            for j in range(3): E.setdefault(frozenset((t[j], t[(j + 1) % 3])), []).append((i, t[(j + 2) % 3], t[j], t[(j + 1) % 3]))
        for e in E.values():
            if len(e) != 2: continue
            (i, p, a, b), (j, q, _a, _b) = e
            if ang(p, a, b) + ang(q, a, b) > math.pi + 1e-6 and o(p, a, q) > 1e-3 and o(p, q, b) > 1e-3: T[i], T[j] = [p, a, q], [p, q, b]; done = False; break
        if done: break
    return [tuple(int(v) for v in t) for t in T]
def whole(g, n):
    """Face numbers where the triangles of one traced polygon always go together."""
    n = list(n); up = {}
    def top(i):
        while up.get(i, i) != i: i = up[i]
        return i
    first = {}
    for a, b in zip(g, n): i, j = top(math.floor(first.setdefault(a, b))), top(math.floor(b)); up[j] = i
    return [top(math.floor(b)) + b % 1 for b in n]
def dup(name, facets, fr, thick=.1, f=None, k=.94, relief=1., back=None, side=None, soft=0, by=None, sharp=False, keep=False, **kw):
    """Traced facets in front, the same planes behind, walls between. f(x, y): how far out when the point does not say it. k: the hidden side is that much smaller. relief 1: the same behind the middle plane, 0 flat just behind the deepest point, -1 parallel."""
    I, Q, H = {}, [], []; key = lambda p: (round(p[0], 1), round(p[1], 1)); polys = []
    for m, q in facets:
        for p in q:
            if len(p) > 2: I.setdefault(key(p), [p[0], p[1], None])[2] = p[2]
            else: I.setdefault(key(p), [p[0], p[1], None])
    names = list(I); num = {n: i for i, n in enumerate(names)}; Q = np.array([I[n][:2] for n in names], float); H = np.array([I[n][2] if I[n][2] is not None else (float(f(*I[n][:2])) if f else 0.) for n in names])
    F, M, G = [], [], []
    for g, (m, q) in enumerate(facets):
        L = []; q = [num[key(p)] for p in q]
        for a, b in zip(q, q[1:] + q[:1]):      # a corner of the neighbour lying on this edge joins it
            L.append(a); d = Q[b] - Q[a]; n = np.hypot(*d); t = (Q - Q[a]) @ d / max(n * n, 1e-9); e = abs((Q - Q[a]) @ np.array([-d[1], d[0]])) / max(n, 1e-9)
            L += [i for i in sorted(np.flatnonzero((t > .02) & (t < .98) & (e < .3)), key=lambda i: t[i]) if i not in q and i not in L]
        L = L if sum(Q[L[i - 1]][0] * Q[L[i]][1] - Q[L[i]][0] * Q[L[i - 1]][1] for i in range(len(L))) > 0 else L[::-1]
        for t in even(Q, ears(Q, L)): F.append(t); M.append(m); G.append(g)
    V = np.array([fr.at(*q, h) for q, h in zip(Q, H)]); E = {}; nf = len(F); nv = len(V); L = np.array(by, float) if by is not None else fr.L
    for t in F:
        for i in range(3): e = (t[i], t[(i + 1) % 3]); E.setdefault(frozenset(e), []).append(e)
    rim = [e[0] for e in E.values() if len(e) == 1]; r_ = sorted({i for e in rim for i in e}); P0 = V + H[:, None] * L; c = P0[r_].mean(0)
    B = c + (P0 - c) * k + L * ((np.where(H < 0, .004, thick) if sharp else thick) + (-H if relief < 0 else np.where(H < 0, -H, np.minimum(H, .07)) if sharp else abs(H) * relief if relief else np.full(nv, -H.min())))[:, None]
    F += [t[::-1] for t in [tuple(i + nv for i in t) for t in F]]; M += [back if back else m for m in M]; G += [g + len(facets) for g in G]; g = 2 * len(facets)
    for a, b in rim: F += [(b, a, a + nv), (b, a + nv, b + nv)]; M += [side(*((Q[a] + Q[b]) / 2)) if callable(side) else side or back or facets[0][0]] * 2; G += [g, g]; g += 1
    S = (np.vstack([V, B]), F, M, G); T_ = soften(S, soft) if soft else S; S = (S[0], S[1], S[2], whole(G[:nf], T_[3])) if soft and keep else T_; add(name, *S, **kw); return S
def sheet(A, B, mat):
    """Closed plate between two grids of points, front A and back B, [rows][columns]."""
    A, B = np.array(A), np.array(B); m, n = A.shape[:2]; V = np.concatenate([A.reshape(-1, 3), B.reshape(-1, 3)]); k = m * n; F = []; quad = lambda a, b, c, d: F.extend([(a, b, c), (a, c, d)])
    for i in range(m - 1):
        for j in range(n - 1): a = i * n + j; quad(a, a + 1, a + n + 1, a + n); quad(k + a + n, k + a + n + 1, k + a + 1, k + a)
    for j in range(n - 1): a = (m - 1) * n + j; quad(k + j, k + j + 1, j + 1, j); quad(a, a + 1, k + a + 1, k + a)
    for i in range(m - 1): a, b = i * n, i * n + n - 1; quad(k + a, a, a + n, k + a + n); quad(b, k + b, k + b + n, b + n)
    return V, F, [mat] * len(F), list(range(len(F)))
def line(name, pts, w, mat, fr, f, **kw):
    """A crease or a lit edge one or two pixels wide, thinner at both ends, on the left of the way it is drawn."""
    P = np.array([p[:2] for p in pts], float)
    if hasattr(f, "names"): s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; q = np.unique(np.r_[s, np.arange(0, s[-1], 4.)]); q = q[np.r_[True, np.diff(q) > 1.2]]; P = np.c_[np.interp(q, s, P[:, 0]), np.interp(q, s, P[:, 1])]; f = hug(f.names, f.fr, f.lift, 1.2)      # on a curved shape a long straight piece dives under it
    d = np.gradient(P, axis=0); n = np.c_[-d[:, 1], d[:, 0]] / np.linalg.norm(d, axis=1)[:, None]; e = np.full(len(P), float(w)); e[[0, -1]] = .45; O = P + n * e[:, None]
    dup(name, [(mat, [tuple(P[i]), tuple(P[i + 1]), tuple(O[i + 1]), tuple(O[i])]) for i in range(len(P) - 1)], fr, by=Rc[2], thick=.01, f=f, k=1, relief=-1, **kw)
def hug(names, fr, lift=.012, near=0.):
    """Height of what is already built under the pixel. near: the highest of the points around, for a line that runs along a joint."""
    def f(x, y):
        q = [hit(x + a * near, y + b * near, names) for a, b in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1))[:5 if near else 1]]; q = [fr.base - float(p @ fr.L) for p in q if p is not None]
        return (max([h for h in q if h < q[0] + .12]) if q else 0.) + lift
    f.names = names; f.fr = fr; f.lift = lift; return f
def decal(name, facets, fr, on_=None, lift=.012, **kw): dup(name, facets, fr, by=Rc[2], thick=.01, f=hug(on_ or name, fr, lift), k=1, relief=-1, **kw)
def round_(cx, a, top, low=0.): return lambda x, y: low + (top - low) * math.sqrt(max(0., 1 - ((x - cx) / a) ** 2))
def ringed(rows, mat, fr, n=16, power=2.2, soft=40, name=None, start=0., **kw):
    """Body of revolution read row by row: (x of the middle, y, half width px, front, behind) in the frame."""
    R = []
    for x, y, a, f, b in rows:
        c = fr.at(x, y, 0); s = np.cross(fr.L, [0, 0, 1.]); s /= np.linalg.norm(s); u = 2 * np.pi * (np.arange(n) + start) / n; w = a * px(c)
        R.append(np.array([c + s * w * np.sign(math.cos(t)) * abs(math.cos(t)) ** (2 / power) + fr.L * (b if math.sin(t) > 0 else f) * np.sign(math.sin(t)) * abs(math.sin(t)) ** (2 / power) for t in u]))
    S = soften(loft(R, mat), soft); add(name, *S, **kw); return S

# ==== HEAD ============================================================
sk = round_(318, 99, 1.12, .60)
T0, T1, T2, T3 = (271, 311), (277, 326), (294.5, 324.5), (302, 309.5)
o = [(246.5, 248.5), (275.5, 247), (290, 253.5), (298, 268.5), (288, 281.5), (275, 288), (262, 289), (250, 283.5), (242, 267.5)]
p = [(366, 239.5), (388.5, 246.5), (396, 271), (387, 288), (371, 295), (352, 291), (337, 271.5), (342.5, 252)]
i1, i2, i3 = (250, 253.5, .86), (272, 252, .96), (291.5, 261.5, .92); c1, c2, c3, c4 = (261, 266.5, .66), (289, 267.5, .76), (354, 270.5, .72), (377, 270.5, .66)
SKULL = [
 ("bone", [(240, 212, .6), (316, 212), (316, 250), o[2], o[1], o[0], (234, 248, .80), (239, 232, .70)]), ("bone", [(234, 248), o[0], o[8], (231, 268)]), ("bone", [(231, 268), o[8], o[7], (241, 286), (229.3, 288)]),
 ("bone", [(316, 250), (316.5, 292.5), (309, 285.5), o[4], o[3], o[2]]), ("bone", [(309, 285.5), (295.5, 300.5), o[5], o[4]]),
 ("bone", [(229.3, 288), (241, 286), o[7], o[6], o[5], (295.5, 300.5), T3, T2, T1, T0, (260, 302.7), (247, 307), (234, 302.5)]), ("bone", [(229.3, 288), (224, 296, .5), (234, 302.5)]),
 ("bone", [(295.5, 300.5), (306, 296.5), (316.5, 292.5), (331, 301), (337, 307.3), (330, 315.5), (322.5, 325.5), (309.5, 322), T3]),
 ("bone", [(316, 212), (402, 212), (401, 239), p[1], p[0], p[7], (316, 250)]), ("bone", [(401, 239), (405, 262), p[2], p[1]]), ("bone", [(405, 262), (407, 284), (404, 300), p[3], p[2]]),
 ("bone", [(316, 250), p[7], p[6], (324, 285.5), (316.5, 292.5)]), ("bone", [p[6], p[5], p[4], (337, 307.3), (324, 285.5)]),
 ("bone", [p[4], p[3], (404, 300), (398, 309.5), (373, 313.5), (364, 321), (354, 341), (337.5, 335), (330, 315.5), (337, 307.3)]), ("bone", [(407, 284), (412, 301, .64), (398, 309.5), (404, 300)]),
 # sockets
 ("bone", [o[0], o[1], i2, i1]), ("bone", [o[8], o[0], i1]), ("bone", [o[1], o[2], o[3], i3, i2]), ("bone", [o[8], i1, i2, i3, o[3], c2, c1]), ("bone", [o[3], o[4], o[5], o[6], o[7], o[8], c1, c2]),
 ("bone", [p[6], p[7], p[0], p[1], p[2], c4, c3]), ("bone", [p[2], p[3], p[4], p[5], p[6], c3, c4]),
 # two holes of the nose
 ("bone", [(309, 285.5), (316.5, 292.5), (308.5, 292.5, .92)]), ("bone", [(316.5, 292.5), (306, 296.5), (295.5, 300.5), (308.5, 292.5, .92)]), ("bone", [(295.5, 300.5), (309, 285.5), (308.5, 292.5, .92)]),
 ("bone", [(324, 285.5), (337, 307.3), (325.5, 293, .92)]), ("bone", [(337, 307.3), (331, 301), (316.5, 292.5), (325.5, 293, .92)]), ("bone", [(316.5, 292.5), (324, 285.5), (325.5, 293, .92)]),
 # under the cheeks, and the thickness of the upper teeth
 ("bone", [(234, 302.5), (247, 307), (260, 302.7), T0, (267, 318, .62), (267, 327, .50), (250, 326.5, .42), (244, 322, .38)]),
 ("bone", [(373, 313.5), (398, 309.5), (412, 301, .5), (398.5, 317, .40), (391.5, 328.5, .40), (372, 327, .52), (364.5, 322, .72), (364, 321)]),
 ("bone", [T0, T1, (279, 330, .9), (268.5, 316, .62)]), ("bone", [T1, T2, (293.5, 330, .95), (286, 329, .93), (279, 330, .9)]), ("bone", [T2, T3, (303.5, 317, 1.0), (293.5, 330, .95)]), ("bone", [T3, (309.5, 322), (310.5, 326, 1.0), (303.5, 317, 1.0)]),
 ("bone", [(309.5, 322), (322.5, 325.5), (323, 330, 1.0), (316, 330.3, 1.0), (310.5, 326, 1.0)]), ("bone", [(322.5, 325.5), (330, 315.5), (329, 324, 1.0), (323, 330, 1.0)]), ("bone", [(330, 315.5), (337.5, 335), (336, 337, .98), (329, 324, 1.0)]),
 ("bone", [(337.5, 335), (354, 341), (354.3, 344.6, .95), (336, 337, .98)]), ("bone", [(354, 341), (364, 321), (364.5, 322, .72), (354.3, 344.6, .95)])]
dup("Skull", SKULL, HEAD, thick=.05, f=sk, k=.9, relief=0, parent="Tunic", soft=22, keep=True)
# the whole head, finished under the helmet: one round cranium from the brow to the base, two vertebrae, a crack. The person takes the helmet off
ring_ = lambda y, w, f, b, e=.8: np.array([HEAD.at(318 + w * math.copysign(abs(math.cos(a)) ** e, math.cos(a)), y, (f + b) / 2 + (f - b) / 2 * math.copysign(abs(math.sin(a)) ** e, math.sin(a))) for a in 2 * np.pi * (np.arange(14) + .5) / 14])
add("Skull", *soften(skin([ring_(*q) for q in ((150, 14, .25, -.05), (153.5, 37, .52, -.30), (162, 57, .78, -.44), (176, 73, .98, -.58), (194, 82, 1.07, -.67), (208, 86, 1.08, -.73), (217, 86.5, 1.03, -.77), (238, 86, .60, -.83, .6), (270, 86, .60, -.82, .6), (300, 80, .56, -.66, .6), (322, 62, .45, -.46, .7), (341, 40, .30, -.26), (350, 18, .12, -.12))], "bone"), 30))
nk = lambda t: np.array([.25, -.20 + .20 * t, .10 - .72 * t])      # from the base of the skull down into the chest
def spine(name, t0, n, step=.235):
    P, R = [], []
    for k in range(n): a = t0 + k * step; P += [nk(a), nk(a + .05), nk(a + .15), nk(a + .20)]; R += [.115, .175, .175, .115]; add(name, *soften(wire([nk(a + .10) + [0, .10, 0], nk(a + .14) + [0, .27, -.05]], [.06, .028], "bone", sides=6), 30))
    add(name, *soften(wire(P, R, "bone", sides=9), 30))
spine("Skull", .0, 3)
for q in ([(243, 286), (253, 287), (262, 289), (272, 292.5), (281.5, 298), (270, 295.2), (258, 290.8)], [(352.5, 306), (365, 299), (372, 295.5), (382, 293), (394, 291), (386, 295.2), (374, 300.2), (362, 303.8)]): decal("Skull", [("pale", q)], HEAD)      # the crease of each cheek, it catches the light
jw = round_(316, 74, 1.04, .62)
dup("Jaw", [("bone", [T0 + (.6,), (282, 318), (291.5, 336.5), (300, 314), (308, 320), (315.5, 340.5), (315, 361.5), (290, 357.5), (264, 346.5), (268, 333), (266.5, 327), (267, 318, .55)]),
 ("bone", [(315.5, 340.5), (325, 322), (331, 322), (339, 345.5), (341.5, 355), (357, 338), (365, 345), (368, 357.5), (340, 365), (315, 361.5)]), ("bone", [(339, 345.5), (344, 338), (352, 325), (357, 338), (341.5, 355)]),
 ("bone", [(352, 325), (364, 320), (368, 326, .6), (370.5, 331, .55), (365, 345), (357, 338)]),
 ("bone", [(264, 346.5), (290, 357.5), (315, 361.5), (316, 370.5, .78), (290, 366, .7), (264.5, 351.5, .5)]), ("bone", [(315, 361.5), (340, 365), (368, 357.5), (368.5, 358.5, .5), (341, 371.5, .76), (316, 370.5, .78)])], HEAD, thick=.1, f=jw, k=.9, relief=0, parent="Skull")
dup("Jaw", [("gap", [(272, 318), (360, 322), (356, 343), (339, 349), (315, 346), (292, 342), (273, 332)])], HEAD, thick=.12, f=lambda x, y: jw(x, y) - .1, k=1, relief=-1)      # the dark between the lower teeth
line("Jaw", [(x, y - 1.6) for x, y in [(277.4, 327.6), (279.6, 330), (286.3, 328.8), (291.4, 330.5), (295.3, 328), (302.5, 317.5), (310, 327), (316.3, 331.5), (322.5, 329.4), (328.8, 324), (333, 329.5), (338, 337.2), (342.5, 339.4), (354.4, 344.8)]], 2.4, "crease", HEAD, lambda x, y: jw(x, y) + .03)
line("Skull", [(262, 206), (271, 194), (268, 184), (281, 173)], -2.2, "crease", HEAD, hug("Skull", HEAD, .004)); line("Skull", [(266.2, 183.2), (257, 179), (254, 172)], 1.6, "crease", HEAD, hug("Skull", HEAD, .004))      # the crack, under the helmet
line("Skull", [(364, 322.5), (354.6, 343.6)], -1.2, "bone_hi", HEAD, lambda x, y: sk(x, y) + .012)
decal("Jaw", [("gap", [(287, 330), (296, 329), (291.5, 336)]), ("gap", [(310.5, 328), (321.5, 330), (315.8, 339.2)]), ("gap", [(334, 333), (342.8, 340.2), (339.3, 345)])], HEAD)      # the dark between the lower teeth
EL = [(265.6, 264.0), (267.4, 259.3), (269.7, 255.8), (274.0, 254.7), (278.0, 255.4), (282.2, 257.2), (286.1, 259.4), (290.7, 263.0), (291.0, 271.9), (288.5, 278.0), (284.7, 282.3), (280.9, 283.3), (276.1, 282.8), (270.5, 281.5), (267.1, 277.2), (265.6, 270.0)]
ER = [(348.8, 265.1), (351.3, 259.9), (355.8, 255.2), (366.3, 254.9), (371.0, 259.1), (373.7, 266.1), (372.6, 275.6), (370.1, 282.6), (364.4, 286.2), (356.0, 285.9), (350.5, 279.9), (348.7, 272.0)]
for q, d in ((EL, 1.07), (ER, .98)): dup("Fx_Eyes", [("eye", q)], HEAD, thick=.08, f=lambda x, y, d=d: d, k=.95, relief=-1, parent="Skull")

# ==== HELMET
bf = round_(324, 139, 1.40)
bt = lambda x, y: bf(x, y) + (.05 if 299 < x < 334 and y > 236 else 0)
arch_l = [(316, 287), (303, 267), (301, 240), (298, 232), (290, 225), (275, 221.5), (256.5, 218)]; in_l = [(316.5, 292.5), (309, 285), (298, 269), (296.5, 246), (291, 237), (284, 232), (267, 230), (258, 220.5)]
arch_r = [(316, 287), (329, 266.5), (330, 250), (331.5, 240), (336, 232), (344, 226.7), (391.5, 224), (418.5, 229.5), (442.7, 240)]; in_r = [(316.5, 292.5), (324, 285.5), (336, 271.5), (339.5, 246), (345, 237.5), (352, 234), (365, 234.3), (382, 235.5), (401, 239), (410.5, 241), (428, 249), (435.5, 244.7)]
deep = lambda q, d=.2: [(x, y, bf(x, y) - d) for x, y in q]
A_, B_ = deep(in_l), deep(in_r)
BAND = [
 ("iron", [(192.2, 209.4), (199.5, 201.2), (211, 195.3), (226, 188.2), (248, 183.8), (301, 180), (301, 188), (244, 191.8), (220, 196.5)]), ("iron", [(301, 180), (336, 180.7), (333, 189), (301, 188)]), ("iron", [(336, 180.7), (390.5, 188), (387.3, 196), (333, 189)]),
 ("iron", [(390.5, 188), (414, 193), (436, 204), (446, 208), (453, 217.5), (419.5, 202), (398, 197.2)]), ("iron", [(390.5, 188), (398, 197.2), (393.3, 215)]),
 ("iron", [(192.2, 209.4), (220, 196.5), (244, 191.8), (301, 188), (298, 232), (290, 225), (275, 221.5), (256.5, 218), (243, 203.7), (219, 223), (190.5, 236.5), (188.8, 222)]),
 ("iron", [(301, 188), (333, 189), (336, 232), (331.5, 240), (330, 250), (329, 266.5), (316, 287), (303, 267), (301, 240), (298, 232)]),
 ("iron", [(333, 189), (387.3, 196), (390.5, 188), (393.3, 215), (391.5, 224), (344, 226.7), (336, 232)]),
 ("iron", [(393.3, 215), (398, 197.2), (419.5, 202), (453, 217.5), (460.3, 229.5, .12), (459.4, 255.5, .1), (454.7, 248.5), (452.5, 228), (442.7, 240), (418.5, 229.5), (391.5, 224)]),
 ("iron", [(452.5, 228), (454.7, 248.5), (440.3, 257.3, .42), (435.5, 244.7) + (bf(435.5, 244) - .2,), (442.7, 240)]), ("iron", [(454.7, 248.5), (459.4, 255.5, .1), (453, 267, .1), (444, 272.6, .15), (444.5, 263.5, .3), (440.3, 257.3, .42)]),
 ("iron", [(190.5, 236.5), (219, 223), (227, 235.7, .62), (204.5, 246.7, .4), (202, 262.5, .2), (188, 248.5, .1)]), ("iron", [(188.8, 222), (190.5, 236.5), (188, 248.5, .1)]), ("iron", [(219, 223), (243, 203.7), (256.5, 218), (258, 220.5), (239, 231.6, .80), (227, 235.7, .62)]),
 ("iron", [arch_l[0], arch_l[1], A_[2], A_[1], A_[0]]), *[("iron", [arch_l[i], arch_l[i + 1], A_[i + 2], A_[i + 1]]) for i in range(1, 6)],
 ("iron", [arch_r[0], arch_r[1], B_[2], B_[1], B_[0]]), ("iron", [arch_r[1], arch_r[2], B_[3], B_[2]]), ("iron", [arch_r[2], arch_r[3], B_[4], B_[3]]), ("iron", [arch_r[3], arch_r[4], B_[5], B_[4]]), ("iron", [arch_r[4], arch_r[5], B_[6], B_[5]]),
 ("iron", [arch_r[5], arch_r[6], B_[8], B_[7], B_[6]]), ("iron", [arch_r[6], arch_r[7], B_[9], B_[8]]), ("iron", [arch_r[7], arch_r[8], B_[11], B_[10], B_[9]])]
dup("Helmet_Band", BAND, HEAD, thick=.2, f=lambda x, y: bt(x, y) - (.10 if (x, y) == (390.5, 188) else 0), k=.985, relief=-1, soft=0, by=Rc[2], parent="Skull", joint=HEAD.at(318, 250, 0))
OVER = .095
def half(name, rows, mat, n=11, wall=.16, over=.06, **kw):
    """Behind: a shell going round from one side to the other. rows (y left, y right, half width px, depth behind), from the top down."""
    S = []
    for t in np.r_[[-over] if over > .06 else [], np.linspace(-.06, 1.06, n), [1 + over] if over > .06 else []] * np.pi:
        w_ = lambda r: (r[4] if len(r) > 4 and math.cos(t) > 0 else r[2]) * (.955 if t < -.2 or t > math.pi + .2 else 1)
        e = lambda r, k: HEAD.at(324, (r[0] + r[1]) / 2, 0) + (HEAD.at(324 + 100, (r[1] - r[0]) / 200 * 100 + (r[0] + r[1]) / 2, 0) - HEAD.at(324, (r[0] + r[1]) / 2, 0)) * w_(r) / 100 * k * math.copysign(abs(math.cos(t)) ** .6, math.cos(t)) + HEAD.L * r[3] * k * math.sin(t); S.append([[e(r, k) for r in rows] for k in (1, 1 - wall)])
    q = soften(sheet([s[0] for s in S], [s[1] for s in S], mat), 24); add(name, *q, **kw)
half("Helmet_Band", [(207, 214, 124, 1.24), (214, 222, 134, 1.34), (240, 249, 135, 1.35), (254, 263, 122, 1.22)], "iron")
# the hood round the face
HL = [("iron_hi", [(203.8, 296, .36), (212.9, 334.4, .4), (212, 335.6, .36), (202.4, 296, .3)]), ("iron_md", [(212.9, 334.4, .4), (245.9, 355.3, .74), (245.4, 356.4, .7), (212, 335.6, .36)]), ("iron", [(204.5, 246.7, .34), (227, 235.7, .84), (225.5, 252, .84), (203.8, 296, .36), (202.4, 296, .3), (201.8, 262, .3)]), ("lining", [(227, 235.7, .84), (236, 230, .62), (224, 262, .58), (219.5, 296, .54), (229, 330, .6), (268, 348, .62), (245.9, 355.3, .74), (212.9, 334.4, .4), (203.8, 296, .36), (225.5, 252, .84)])]
HR = [("iron", [(410.5, 240, .84), (428, 247.5, .6), (436, 243, .5), (441, 256, .34), (444.5, 263.5, .3), (443, 300, .3), (432, 338, .36), (415, 342, .5), (427.5, 301.5, .62)]), ("lining", [(400, 238, .62), (410.5, 240, .84), (427.5, 301.5, .62), (415, 342, .5), (388, 356, .72), (366, 350, .6), (400, 332, .56), (413, 300, .52), (407.5, 270, .56)])]
for h in (HL, HR): dup("Helmet_Sides", h, HEAD, by=Rc[2], thick=.35, k=1, relief=0, soft=0, side=lambda x, y: "iron" if x < 212 or x > 420 or y > 343 else "lining", back="iron", parent="Helmet_Band")
half("Helmet_Sides", [(236, 244, 120, 1.18, 113), (262, 268, 122, 1.2, 116.5), (296, 302, 122.6, 1.18, 115), (333, 338, 111, 1.06, 101), (346, 352, 84, .8, 76)], "iron", over=OVER)      # its two ends slide under the front plates: no slit from the side
dup("Helmet_Sides", [("dark", [(222, 226), (420, 230), (424, 300), (408, 342), (366, 352), (264, 350), (232, 332), (215, 296)])], HEAD, thick=.3, f=lambda x, y: .1, k=.95, relief=0)
for q in ([(222, 296), (272, 296), (276, 352), (264, 350), (229, 329)], [(360, 296), (414, 296), (404, 334), (370, 353), (356, 352)]): dup("Helmet_Sides", [("dark", q)], HEAD, thick=.2, f=lambda x, y: .33, k=.97, relief=0)
for q in ([(200, 226), (246, 202), (239, 230), (227, 234.5), (204.5, 245.5), (199, 243)], [(400, 206), (450, 222), (456, 250), (441, 255), (430, 246), (411, 238.5), (402, 236)]): dup("Helmet_Sides", [("iron", q)], HEAD, by=Rc[2], thick=.45, f=lambda x, y: max(.02, bf(x, y) - .38), k=1, relief=-1, soft=30)
# dome
u1, u2, u3, u4 = (250, 145, .10), (303, 118, .42), (350, 119.5, .42), (403, 150, .10); d1, d2, d3, d4, d5, d6 = (358, 149), (372, 143.5), (395, 151), (396, 165.5), (381, 171.5), (367, 164)
def df(x, y): t = np.clip((y - 112) / 74, 0, 1); return (.40 + .95 * t ** .8) * math.sqrt(max(.02, 1 - ((x - 325) / 122) ** 2))
c0, cA, cB, cC = (326, 116, .40), (326, 134, .92), (326, 160, 1.20), (326, 203, 1.32)
CAP = [("leather", [u1, (258, 148), (267, 152), (258, 178), (252, 203), (226, 203), (213, 204, .62)]), ("leather", [u1, u2, (267, 152), (258, 148)]), ("leather", [(267, 152), u2, c0, cA]), ("leather", [(267, 152), cA, cB, (258, 178)]), ("leather", [(258, 178), cB, cC, (294, 203), (252, 203)]),
 ("leather", [c0, u3, d1, cA]), ("leather", [d1, d6, cB, cA]), ("leather", [d6, (347, 203), cC, cB]), ("leather", [u3, u4, d3, d2, d1]), ("leather", [u4, (436, 211, .5), (414, 206), d4, d3]), ("leather", [(414, 206), (390.5, 204), d5, d4]), ("leather", [(390.5, 204), (347, 203), d6, d5]),
 ("leather", [d1, d2, d3, d6]), ("leather", [d6, d3, d4, d5])]
dup("Helmet_Cap", CAP, HEAD, thick=.0, f=df, k=1., relief=1, soft=34, parent="Helmet_Band")
decal("Helmet_Cap", [("hollow", [d1, d2, d3, d6]), ("leather_lt", [d6, d3, d4, d5])], HEAD)      # the dark plane of the dent, one crisp facet
# ridge over the dome, front then deduced to the back
RIDGE = [("iron", [(300.5, 180.4, 1.45), (336.6, 181, 1.45), (340, 162, 1.36), (343, 125, 1.0), (347, 109.5, .74), (337, 107, .74), (306, 107.5, .74), (303, 121.5, .98), (300.5, 143.5, 1.2), (299.3, 163, 1.36)]),
 ("iron", [(345, 181.4, 1.2), (347, 140, .96), (350, 119, .56), (347, 109.5, .74), (343, 125, 1.0), (340, 162, 1.36), (336.6, 181, 1.45)]), ("iron", [(294.5, 180, 1.2), (298, 141, .98), (300.5, 143.5, 1.2), (299.3, 163, 1.36), (300.5, 180.4, 1.45)]), ("iron", [(298, 141, .98), (298.3, 134, .92), (303, 121.5, .98), (300.5, 143.5, 1.2)]), ("iron", [(298.3, 134, .92), (302.8, 118, .6), (306, 107.5, .74), (303, 121.5, .98)])]
dup("Helmet_Ridge", RIDGE, HEAD, thick=.25, k=.9, relief=-1, soft=0, into="Helmet_Cap")
decal("Helmet_Ridge", [("iron_md", [(303, 121.3), (312, 128), (303.5, 136)]), ("iron_md", [(303, 121.3), (303.5, 136), (304, 140.4), (300.6, 142), (299.6, 133.5)])], HEAD, lift=.03)
mid = lambda x, y, F: HEAD.at(x, y, F); sx = np.cross(HEAD.L, [0, 0, 1.]); sx /= np.linalg.norm(sx)
def arc(P, w, h, n=1):      # strip of the ridge: stations on the sagittal line, outward normal
    P = np.array(P); g = np.gradient(P, axis=0); S = []
    for q, t in zip(P, g): t = t / np.linalg.norm(t); u = np.cross(sx, t); u = u if u @ (q - HEAD.at(325, 190, 0)) > 0 else -u; S.append([q - sx * w * 1.35 - u * .12, q - sx * w * 1.25, q - sx * w + u * h, q + sx * w + u * h, q + sx * w * 1.25, q + sx * w * 1.35 - u * .12])
    return loft(S, "iron")
rear = lambda y, F: HEAD.at(326, y, F) + HEAD.L * 2 * F
BACK = [mid(326, 117, .76), mid(326, 118, .40), rear(118, .40), rear(134, .92), rear(160, 1.20), rear(184, 1.28), rear(206, 1.33)]
add("Helmet_Ridge", *arc(BACK, .18, .10))
# studs: a point on a block
S1 = [("iron", [(328, 74.5, .3), (312.5, 93, .32), (327, 93, .5)]), ("iron", [(328, 74.5, .3), (327, 93, .5), (343, 94, .32)]), ("iron", [(312.5, 93, .32), (327, 93, .5), (327, 110, .5), (311.5, 108, .32)]), ("iron", [(327, 93, .5), (343, 94, .32), (343, 110, .32), (327, 110, .5)])]
S2 = [("iron", [(308.5, 102.5, .84), (324.5, 97.7, .66), (338, 109, .84), (339.5, 111, .86), (322.5, 108.3, 1.02)]), ("iron", [(308.5, 102.5, .84), (322.5, 108.3, 1.02), (322, 123, 1.1), (307.7, 119, .92)]), ("iron", [(322.5, 108.3, 1.02), (339.5, 111, .86), (339.7, 119.5, .93), (322, 123, 1.1)])]
S3 = [("iron", [(319.3, 121, 1.12), (303.5, 135.5, 1.18), (319.3, 145.5, 1.46)]), ("iron", [(319.3, 121, 1.12), (319.3, 145.5, 1.46), (336, 136, 1.18)]), ("iron", [(303.5, 135.5, 1.18), (319.3, 145.5, 1.46), (320, 162.3, 1.42), (304.3, 151, 1.41)]), ("iron", [(319.3, 145.5, 1.46), (336, 136, 1.18), (336.6, 152, 1.41), (320, 162.3, 1.42)])]
S4 = [("iron", [(317.2, 171, 1.49), (300, 186, 1.51), (316, 178, 1.60)]), ("iron", [(317.2, 171, 1.49), (316, 178, 1.60), (333, 186.3, 1.50)]), ("iron", [(316, 178, 1.60), (300, 186, 1.51), (301, 188, 1.50), (316, 200, 1.66)]), ("iron", [(316, 178, 1.60), (316, 200, 1.66), (333, 186.3, 1.50)]), ("iron", [(301, 188, 1.50), (316, 200, 1.66), (317, 211.3, 1.5), (303, 195.5, 1.44)]), ("iron", [(316, 200, 1.66), (333, 186.3, 1.50), (333.8, 194, 1.44), (317, 211.3, 1.5)])]
for q, t in ((S1, .3), (S2, .3), (S3, .15), (S4, .15)): dup("Ridge_Studs", q, HEAD, thick=t, k=.95, relief=0, into="Helmet_Cap")
for i in (3, 4, 5):      # the same points go on behind, deduced
    q = BACK[i]; t = BACK[i + 1] - BACK[i - 1]; t /= np.linalg.norm(t); u = np.cross(sx, t); u = u if u @ (q - HEAD.at(325, 190, 0)) > 0 else -u; b = q + u * .08; r = [b + t * .19, b + sx * .16, b - t * .19, b - sx * .16]; add("Ridge_Studs", *loft([[p - u * .08 for p in r], [p + u * .08 for p in r], [b + u * .27] * 4], "iron"))
# horn cuffs, horns, cloth
def cam(x, y, z): v = np.array([x, y, z], float) @ Rc; return v / np.linalg.norm(v)
def cone(name, at, F, axis, prof, mat, n=14, soft=40, **kw):
    c = HEAD.at(*at, F); k = px(c); d = cam(*axis); s = np.cross(d, [0, 0, 1.]); s /= np.linalg.norm(s); u = np.cross(d, s); a = 2 * np.pi * np.arange(n) / n; add(name, *soften(skin([c + d * z * k + (np.cos(a)[:, None] * s + np.sin(a)[:, None] * u) * r * k for z, r in prof], mat), soft), **kw)
cone("Horn_Cuff_Left", (211, 157), 0, (-.808, -.563, .17), [(-52, 31.4), (-50, 32.6), (-27, 32.2), (0, 34.6), (8, 27.2), (8, 22)], "iron", into="Helmet_Cap")
cone("Horn_Cuff_Right", (444, 163), 0, (.835, -.55, .0), [(-54, 29.5), (-52, 30.4), (-28.9, 30.8), (0, 35.7), (8, 27.2), (8, 22)], "iron", into="Helmet_Cap")
cuffs = ["Helmet_Cap", "Horn_Cuff_Left", "Horn_Cuff_Right"]
for q in ([(249.8, 145.8), (239, 161), (227.8, 177), (217, 192.2), (221.5, 190.5), (233, 175.5), (243.5, 160.5), (251, 148)], [(403.4, 149.6), (412, 165), (421, 181.4), (431, 199), (427, 197), (415.5, 178), (407, 166.5), (402.5, 156)]): dup("Helmet_Cap", [("leather", q)], HEAD, by=Rc[2], thick=.01, f=hug(cuffs, HEAD, .012, 1.5), k=1, relief=-1)
line("Helmet_Cap", [(249.4, 145.6), (238.6, 160.6), (227.4, 176.6), (216.6, 192)], 1.3, "seam", HEAD, hug(["Helmet_Cap", "Horn_Cuff_Left"], HEAD)); line("Helmet_Cap", [(403.6, 149.6), (412.4, 165), (421.4, 181.4), (431.4, 199)], -1.2, "seam", HEAD, hug(["Helmet_Cap", "Horn_Cuff_Right"], HEAD))      # the dark joint under each cuff
HNL = [("bone", [(165.5, 113.5, .02), (181.5, 120.5, .18), (186, 142, .27), (198, 153, .27), (190, 166, .2), (187, 176, 0), (167.5, 151, 0), (158.5, 123, 0), (160, 119.5, 0)]), ("bone", [(181.5, 120.5, .18), (183, 106, .06), (190, 104, 0), (205, 118, 0), (222, 131, 0), (209, 140.5, .2), (198, 153, .27), (186, 142, .27)]),
 ("bone", [(165.5, 113.5, .02), (175, 112.5, -.04), (181.5, 120.5, .18)]), ("bone", [(175, 112.5, -.04), (183, 106, .06), (181.5, 120.5, .18)])]
dup("Horn_Left", HNL, HEAD, thick=.0, k=.96, relief=1, soft=70, into="Helmet_Cap", peg=True, f=None)
decal("Horn_Left", [("horn_hi", [(165.8, 113.7), (174.8, 112.7), (181.2, 120.2)]), ("notch", [(175.2, 112.5), (182.8, 106.3), (181.6, 120)])], HEAD)      # the notch, two crisp planes
HNR = [("bone", [(434, 137, 0), (448, 126, 0), (461, 113, 0), (474, 98, 0), (483, 81, 0), (491, 60.5, 0), (489, 95, .11), (481, 118, .17), (463, 145, .26), (451, 159.5, .2), (443, 148, .16)]), ("bone", [(491, 60.5, 0), (499.5, 87, 0), (501, 106.5, 0), (496, 129, 0), (481, 118, .17), (489, 95, .11)]), ("bone", [(496, 129, 0), (489, 142, 0), (482, 159, 0), (466, 183, 0), (458.5, 172, .16), (451, 159.5, .2), (463, 145, .26), (481, 118, .17)])]
dup("Horn_Right", HNR, HEAD, thick=.0, k=.96, relief=1, soft=130, into="Helmet_Cap", peg=True)
rf = lambda x, y: .30 * math.sqrt(max(0., 1 - (((x - 473) * .66 + (y - 128) * .75) / 33) ** 2))
CL = [("cloth", [(446, 118.5), (461, 105.5), (468, 105.3), (478, 111), (489, 122), (496, 131), (500, 138), (489, 149.6), (477, 138.7), (465, 128.6), (453, 120.7)]), ("cloth", [(446, 118.5), (453, 120.7), (465, 128.6), (477, 138.7), (489, 149.6), (481, 152.5, .15), (474.3, 143.6, .235), (466, 136.2, .255), (458, 130, .235), (451, 125.6, .14), (446.3, 124.5, 0)])]
dup("Horn_Cloth", CL, HEAD, by=Rc[2], joint=HEAD.at(472, 128, 0), thick=.05, f=rf, k=.98, relief=1, soft=20, parent="Helmet_Cap")
dup("Horn_Cloth", [("cloth", [(481.5, 152.5), (489, 149.5), (492.3, 156.5), (494, 177), (486, 179.5), (484, 165)]), ("cloth", [(489, 149.5), (500, 137.5), (492.3, 156.5)])], HEAD, thick=.05, f=lambda x, y: .12 - (.1 if y > 170 else 0), k=.95, relief=-1)

line("Horn_Cloth", [(500, 138), (496, 130.5), (489, 122), (478, 111), (468, 105.3)], 1.8, "cloth_hi", HEAD, lambda x, y: rf(x, y) + .012)
# ==== BODY ============================================================
sf = lambda x, y: (.52 + .36 * np.clip((y - 350) / 70, 0, 1)) * math.sqrt(max(0., 1 - ((x - 300) / 80) ** 2))
g_up = [(261, 381.5), (275, 401), (293.5, 414), (313, 418), (333, 416), (346, 409), (366, 390)]; g_lo = [(261, 381.5), (268, 395), (275, 404.5), (292, 418), (313, 422.3), (334, 420.5), (346, 411.8), (369, 394)]
SC = [("cloth", [(221.5, 363, 0), (237, 349.8), (261, 381.5), (268, 395), (275, 404.5), (241, 417), (235, 402), (229, 388)]), ("cloth", [(241, 417), (275, 404.5), (292, 418), (309, 462.5), (285, 458.5), (272, 451.5), (260, 444.5), (253, 437)]),
 ("cloth", [(292, 418), (313, 422.3), (334, 420.5), (346, 411.8), (369, 394, .1), (366, 430, .1), (356, 452), (346, 457.5), (338, 461), (326, 463), (309, 462.5)]),
 ("cloth", [(237, 349.8), (250, 340, .5), (316, 338, .5), (380, 342, 0), (380, 366, 0), (369, 394, .1)] + g_lo[-2:0:-1] + [(261, 381.5)])]
dup("Scarf", SC, BODY, thick=.12, f=lambda x, y: sf(x, y), k=.97, relief=1, soft=12, parent="Tunic")
G2 = [(x, y, sf(x, y) + .005) for x, y in g_lo]; g_uq = [(x, y) for x, y in g_up]
dup("Scarf", [("cloth", [g_uq[i], g_uq[i + 1], G2[i + 2], G2[i + 1]] if i else [g_uq[0], g_uq[1], G2[2], G2[1]]) for i in range(6)] + [("cloth", [(237, 351), (250, 341), (316, 339), (378, 343), (378, 365), (366, 390)] + g_up[-2::-1])], BODY, thick=.1, f=lambda x, y: sf(x, y) + .07, k=1., relief=-1, soft=30)      # the upper fold lies on the lower one
tf = lambda x, y: .70 * math.sqrt(max(0., 1 - ((x - 300) / 80) ** 2))
low_ = [(239.5, 452.3), (250, 457), (256, 457), (262, 461), (282, 468), (297, 476), (306, 481)]
TU = [("tunic", [(222.5, 464, 0), (240, 469.5), (240, 500.5), (222, 497, 0), (220.8, 478, 0)]), ("tunic", [(240, 469.5), (260, 474.5), (290, 479), (306, 481), (333, 487), (357, 481), (376, 478, 0), (376, 508, 0), (357, 516), (331, 516), (310, 514), (280, 512), (260, 507), (240, 500.5)]),
 ("tunic", low_ + [(290, 479), (260, 474.5), (240, 469.5), (222.5, 464, 0)]), ("tunic", [(306, 481), (300, 455), (300, 441), (346, 441), (370, 450, 0), (376, 478, 0), (357, 481), (333, 487)]), ("tunic", [(239.5, 452.3), (238, 430, .1), (300, 441), (300, 455), (306, 481)] + low_[-2:0:-1])]
dup("Tunic", TU, BODY, thick=.06, f=tf, k=.97, relief=1, soft=30)
t2 = lambda x, y: tf(x, y) + .07
dup("Tunic", [("tunic", [(243, 414), (256, 430), (268, 440), (300, 452), (328, 455), (326, 464), (325.5, 474), (332, 486), (306, 481), (297, 476), (282, 467), (262, 460.3), (255.3, 455), (254.5, 441), (253.5, 438)])], BODY, thick=.1, f=t2, k=1, relief=-1, soft=40)      # upper layer, its edge is the long fold
dup("Tunic", [("tunic", [(243, 415, .1), (254, 438, .42), (254.5, 441, .42), (244, 449.5, .30), (238.5, 450, .22), (230.5, 442.5, .1), (235, 431.5, .1)]), ("tunic", [(230.5, 442.5, .1), (238.5, 450, .22), (244, 449.5, .30), (254.5, 441, .42), (255.3, 454, .40), (256, 457, .38), (250, 457, .32), (239.5, 452.3, .16)])], BODY, thick=.1, k=.95, relief=1)      # torn sleeve
line("Tunic", [(254.3, 438.6), (255.4, 456), (262, 460.8), (268, 463.4), (283.6, 469), (295, 476), (306, 481.6)], -1.6, "tunic_dk", BODY, lambda x, y: t2(x, y) + .012)
line("Tunic", [(325.7, 465), (325.8, 474), (332.4, 486.5)], 1.2, "tunic_dk", BODY, lambda x, y: tf(x, y) + .10)
TR = lambda q: [(600 - p[0], *p[1:]) for p in q]      # the other sleeve, behind the shield, deduced
dup("Tunic", [("tunic", TR([(243, 415, .1), (254, 438, .42), (254.5, 441, .42), (244, 449.5, .30), (238.5, 450, .22), (230.5, 442.5, .1), (235, 431.5, .1)])), ("tunic", TR([(230.5, 442.5, .1), (238.5, 450, .22), (244, 449.5, .30), (254.5, 441, .42), (255.3, 454, .40), (256, 457, .38), (250, 457, .32), (239.5, 452.3, .16)]))], BODY, thick=.1, k=.95, relief=1)
dup("Tunic", [("tunic", [(241, 486), (258.5, 489.5), (253, 496), (240.5, 494)]), ("tunic", [(258.5, 489.5), (259.7, 504), (253, 496)]), ("tunic", [(240.5, 494), (253, 496), (259.7, 504), (242, 500.8)])], BODY, thick=.1, f=lambda x, y: tf(x, y) + (.10 if (x, y) in ((253, 496), (240.5, 494)) else .01), k=1, relief=-1)
dup("Tunic", [("tunic", [(328.5, 463.5), (340, 462), (342.5, 469), (332, 471.5)]), ("tunic", [(332, 471.5), (342.5, 469), (346, 480), (349, 483), (333, 487)]), ("tunic", [(326, 463.5), (328.5, 463.5), (332, 471.5), (333, 487), (325.5, 474)]), ("tunic", [(340, 462), (346, 456), (349, 472), (357, 481), (349, 483), (346, 480), (342.5, 469)])], BODY, thick=.12, f=lambda x, y: tf(x, y) + (.17 if (x, y) in ((332, 471.5), (342.5, 469)) else .08), k=1, relief=-1)
br = lambda x, y: .66 * math.sqrt(max(0., 1 - ((x - 300) / 74) ** 2)) * (1 - .55 * np.clip((y - 520) / 36, 0, 1) ** 2)
MB = [(228.6, 514.5, 0), (250, 531), (276, 536), (303, 538), (333, 537), (354, 533), (373, 527, 0)]; LB = [(229, 520.5, 0), (243, 535.5), (261, 547.5), (290, 554.5), (324, 555), (347, 552), (364, 546.5)]; TB = [(228, 508, 0), (250, 514), (276, 518), (303, 520), (333, 519), (354, 515), (373, 508, 0)]
dup("Breeches", [("trousers", [TB[i], TB[i + 1], MB[i + 1], MB[i]]) for i in range(6)] + [("trousers", [MB[0], MB[1], LB[1], LB[0]]), ("trousers", [MB[1], MB[2], LB[2], (250, 541), LB[1]]), ("trousers", [MB[2], MB[3], LB[3], (272, 552), LB[2]]), ("trousers", [MB[3], MB[4], LB[4], (310, 555.2), LB[3]]), ("trousers", [MB[4], MB[5], LB[5], (335, 554.7), LB[4]]), ("trousers", [MB[5], MB[6], LB[6], (357, 549), LB[5]])], BODY, thick=.0, f=br, k=.97, relief=1, soft=60, into="Tunic")
be = round_(300, 77.5, .76)
BE = [("strap", [(226, 498.5, 0), (241, 501.2), (260, 505), (279, 509), (279, 512.2), (256, 507.6), (241, 504.3), (226, 501, 0)]), ("strap", [(226, 501, 0), (241, 504.3), (256, 507.6), (279, 512.2), (303, 514), (328, 515.5), (356, 515), (377, 511, 0), (379, 529, 0), (361, 533.5), (345, 533.5), (327, 535), (303, 534), (277.5, 531.6), (260, 527), (244, 524), (230, 520.5), (223, 517.5, 0)]), ("strap", [(279, 509), (303, 511), (328, 512), (356, 511.5), (377, 508, 0), (377, 511, 0), (356, 515), (328, 515.5), (303, 514), (279, 512.2)])]
dup("Belt", BE, BODY, thick=.04, f=be, k=1, relief=1, soft=30, parent="Tunic")
FR = .84; bk = lambda x, y, d: BODY.at(x, y, d)
OUT = [(282, 504.6), (326, 507.4), (328.8, 510.2), (326.8, 539.5), (325, 541.6), (280.2, 539.2), (277.6, 536.3), (279.3, 507.3)]; TOP = [(284.4, 507.3), (324.2, 509.8), (326, 511.6), (324.2, 537.2), (322.8, 538.6), (282.4, 536.6), (280.6, 534.8), (282.2, 509.2)]
RIM = [(287.4, 513), (318.6, 515), (319.8, 516.2), (318.8, 531.6), (318, 532.6), (287, 530.9), (286, 530), (286.6, 513.8)]; WIN = [(289.4, 515), (317.2, 516.9), (318, 517.6), (317.4, 530.2), (316.8, 531), (288.6, 529.4), (287.9, 528.8), (288.6, 515.6)]
rg = lambda q, d: np.array([bk(x, y, d) for x, y in q])
add("Buckle", *skin([rg(OUT, FR - .17), rg(OUT, FR - .03), rg(TOP, FR), rg(RIM, FR), rg(WIN, FR - .02), rg(WIN, FR - .09)], ["iron"] * 5 + ["strap"]), into="Belt")
add("Buckle", *skin([rg(q, d) for q, d in (([(286, 518.1), (303.4, 519.4), (305.4, 521.4), (305.4, 524.4), (303.2, 527), (286, 525.8)], FR - .1), ([(286, 518.1), (303.4, 519.4), (305.4, 521.4), (305.4, 524.4), (303.2, 527), (286, 525.8)], FR - .02), ([(287, 519), (303, 520.3), (304.2, 521.8), (304.2, 524), (302.8, 526), (287, 525)], FR - .005))], "iron"))

# ==== LEGS, BOOTS
LEG = Frame(tilt(YAW, 0), 265, 560, -.05, True); LEGR = Frame(tilt(YAW, 0), 355, 560, -.12, True)
lf = lambda c, a, t: round_(c, a, t)
ringed([(267.5, 515, 24, .24, .24), (266.8, 536, 23.6, .24, .24), (264, 552, 22.6, .24, .24), (263.8, 567, 23.8, .23, .23), (263, 574, 20.6, .2, .2), (262, 590, 18, .18, .18)], "trousers", LEG, n=12, name="Leg_Left", parent="Tunic")
GA = [("strap", [(236.7, 554), (241, 551), (265, 554.2), (289, 558.8), (292.7, 561.3), (284, 560), (263, 556.8), (241, 553.6)]), ("strap", [(236.7, 554), (241, 553.6), (263, 556.8), (284, 560), (292.7, 561.3), (290.3, 570.8), (286, 571), (270, 569.6), (240.5, 566), (236, 564.7)]), ("strap", [(236, 564.7), (240.5, 566), (270, 569.6), (286, 571), (290.3, 570.8), (286, 572.2), (270, 571), (240.5, 567.2)])]
dup("Leg_Left", GA, LEG, by=Rc[2], thick=.02, f=lf(264.5, 29.5, .36), k=.93, relief=1, soft=16)
kn = [("bone", [(333, 558, 0), (333.5, 555.8, 0), (340, 550), (353, 547), (354, 558.5), (348, 563), (344, 571), (337, 566.5, 0), (335.5, 564, 0)]), ("bone", [(353, 547), (366, 544), (371, 554, 0), (372, 557, 0), (371.7, 561, 0), (366.5, 564.8), (362, 562), (354, 558.5)])]
dup("Leg_Right_Bone", kn, LEGR, by=Rc[2], thick=.0, f=lambda x, y: .05 if x not in (353, 354) else .0, k=.93, relief=1, soft=80, parent="Tunic")
ringed([(355, 558.6, 6.4, .19, .06), (355, 559.8, 9, .22, .10), (355.2, 562.6, 10.8, .24, .12), (355.5, 567, 11.5, .22, .14), (355.9, 571, 11.7, .13, .15), (356.2, 576, 11.6, .05, .15), (356.4, 584, 11.4, .04, .15), (356.6, 594, 11, .04, .14)], "bone", LEGR, n=16, power=2, name="Leg_Right_Bone")
ringed([(354, 526, 6, .03, .14), (354, 540, 6.5, .03, .14), (354.5, 557, 7, .03, .14)], "bone", LEGR, n=8, name="Leg_Right_Bone")      # hidden end, deep in the tunic: the leg may turn
line("Leg_Right_Bone", [(343.6, 568), (344.8, 563), (348.4, 559.6), (354.5, 558), (361.4, 559), (365, 562.6), (366.4, 566.6)], -1.3, "joint_", LEGR, hug("Leg_Right_Bone", LEGR)); line("Leg_Right_Bone", [(353, 550.6), (353.4, 554), (353.8, 557.6)], 1.4, "joint_", LEGR, hug("Leg_Right_Bone", LEGR)); line("Leg_Right_Bone", [(362.6, 560.4), (365, 564), (366.2, 570), (366.8, 575.6)], 1.1, "bone_hi", LEGR, hug("Leg_Right_Bone", LEGR))
ZS = float(LEG.at(251, 639.5, .54)[2])      # height of the sole
FL = Frame(tilt(YAW, 0), 262, 600, 0, True); FRr = Frame(tilt(YAW, 0), 358, 600, -.05, True)
def floor(fr, x, y): return float(fr.base - ground(x, y, ZS) @ fr.L)      # how far out is this pixel on the ground
bh = Rc[2] * [1, 1, 0]; bh /= np.linalg.norm(bh)      # the way we look, level: the soles stay on the ground
def boot(side, fr, cuff, foot, claws, spike, ca, cx, w, bottom):
    """cuff, foot, claws and spike traced, sole flat on the ground; behind, straight back at the same height."""
    cf = lambda x, y: .31 * math.sqrt(max(0., 1 - ((x - ca) / 28.5) ** 2)) + .02; n = "Boot_" + side; bx, by = zip(*bottom)
    dup(n, cuff, fr, thick=.1, f=cf, k=.8, relief=1, soft=20, by=Rc[2], parent="Leg_Left" if side == "Left" else "Leg_Right_Bone")
    def ff(x, y):
        toe = floor(fr, x, float(np.interp(x, bx, by))) - .05
        return floor(fr, x, y) if y > 631 else .12 + (toe - .12) * float(np.clip((y - 600) / 26, 0, 1)) ** .7 * (1 - .5 * abs((x - cx) / (w + 6)) ** 4)
    y0 = next(y for y in np.arange(600, 660, .25) if fr.at(cx, y, 0)[2] <= ZS); up = y0 - 631
    ringed([(cx - 4, 618 + up, w * .5, .02, .22), (cx - 4, 624 + up, w * .6, .04, .28), (cx - 4, 630 + up, w * .66, .06, .31), (cx - 4, y0, w * .66, .06, .30)], "boot", fr, n=14, name=n, soft=30)      # heel, behind
    dup(n, foot, fr, by=bh, thick=.05, f=ff, k=np.array([.6, .6, 1]), relief=.001, soft=44); dup(n, claws, fr, by=bh, thick=.06, f=lambda x, y: floor(fr, x, y) + (0 if x in (226, 244, 375, 393.3) else .10) if y > 631 else ff(x, y) + .13, k=.9, relief=0); dup(n, spike, fr, by=Rc[2], thick=.02, f=lambda x, y: ff(x, y) + (.26 if y < 600 else .10), k=.75, relief=0)
def toes(n, fr, q): line(n, q, 1.3, "toe", fr, hug(n, fr, .03))
CUL = [("boot", [(234, 578), (240.7, 574), (245, 576), (252, 577), (260, 577), (265.5, 576), (270, 580.5), (263, 582), (255, 582.8), (245, 582.3), (238, 580.5)]), ("boot", [(234, 578), (238, 580.5), (245, 582.3), (255, 582.8), (263, 582), (270, 580.5), (265.5, 576), (276, 582.5), (280, 583.5), (281.2, 591.3), (288.5, 587.5), (288.7, 594), (285, 602), (280.5, 605), (277, 606), (262, 604.5), (250, 603.5), (237.5, 601), (235.3, 596), (235.7, 590)]), ("boot", [(280, 583.5), (286, 585), (288.5, 587.5), (281.2, 591.3)])]
FOL = [("boot", [(237, 602), (260, 598), (284, 602.5), (286.5, 609), (287.4, 619), (286.8, 626), (280, 627.3), (275, 626), (264, 626.5), (255, 627.5), (240, 627.8), (226, 626.2), (222.2, 625), (223, 618), (225.5, 611), (230, 606.5)]), ("boot", [(222.2, 625), (226, 626.2), (240, 627.8), (255, 627.5), (264, 626.5), (275, 626), (280, 627.3), (286.8, 626), (284.3, 633), (278, 636), (262, 638.6), (254, 637.5), (244, 636.5), (230.5, 636), (222, 634)])]
CLL = [("boot", [(217.5, 625.5), (222.2, 624.3), (226.3, 627), (213.5, 638)]), ("boot", [(226.3, 627), (226, 637.8), (213.5, 638)]), ("boot", [(226.3, 627), (244.3, 628), (230.3, 639)]), ("boot", [(226.3, 627), (230.3, 639), (226, 637.8)]), ("boot", [(244.3, 628), (244, 639.2), (230.3, 639)]), ("boot", [(244.3, 628), (255, 627.5), (263, 627.5), (251, 639.6)]), ("boot", [(244.3, 628), (251, 639.6), (244, 639.2)])]
SPL = [("boot", [(240.5, 598), (253.5, 609), (240, 614), (238, 613.6)]), ("boot", [(240.5, 598), (238, 613.6), (235.7, 612.7), (233, 608), (237, 604.3)])]
boot("Left", FL, CUL, FOL, CLL, SPL, 262, 255, 34, [(213, 638), (251, 639.4), (262, 638.6), (278, 636), (287, 632)])
CUR = [("boot", [(331.3, 588), (335, 585), (338, 584), (334.5, 590)]), ("boot", [(338, 584), (345, 579.3), (351.5, 575.5), (357, 576.5), (363, 576.5), (372, 575.5), (377, 573.7), (384.2, 578), (383.5, 588), (384.2, 596), (382, 602), (371, 603), (355, 605), (345, 606), (340, 605.5), (336, 603.5), (333, 598), (331.5, 592), (331.3, 588), (334.5, 590)])]
FOR = [("boot", [(336.3, 602), (358, 598), (384, 603), (390, 607), (394.5, 612.5), (396.5, 619), (397, 626), (380, 626.6), (357, 626.5), (342, 625.5), (334, 626), (333.2, 618), (334, 609)]), ("boot", [(334, 626), (342, 625.5), (357, 626.5), (380, 626.6), (397, 626), (397, 634), (389, 636), (375, 636.6), (364, 638), (352, 638), (343, 636.8), (336.5, 634)])]
CLR = [("boot", [(355, 627), (374.5, 628), (368, 639.4)]), ("boot", [(374.5, 628), (375, 639), (368, 639.4)]), ("boot", [(374.5, 628), (393, 627), (388.5, 639)]), ("boot", [(374.5, 628), (388.5, 639), (375, 639)]), ("boot", [(393, 627), (397.5, 624.5), (402, 626), (406, 638)]), ("boot", [(393, 627), (406, 638), (393.3, 638)]), ("boot", [(393, 627), (393.3, 638), (388.5, 639)])]
SPR = [("boot", [(378.5, 598), (365.5, 609), (379, 613.5), (381, 613.2)]), ("boot", [(378.5, 598), (381, 613.2), (386, 608), (382, 604)])]
boot("Right", FRr, CUR, FOR, CLR, SPR, 358, 365, 34, [(333, 632), (343, 636.8), (352, 638), (368, 639.4), (406, 638)])

toes("Boot_Left", FL, [(223, 624.6), (232, 626.2), (244, 627.2), (255, 626.6), (268, 626)]); toes("Boot_Right", FRr, [(343, 625.6), (355, 625.6), (366, 626.4), (376, 626.4)]); line("Boot_Right", [(331.6, 587.6), (337.6, 583.8), (345, 579.4), (351, 575.8)], 1.3, "boot_hi", FRr, hug("Boot_Right", FRr)); line("Boot_Right", [(365.8, 609.4), (372.6, 611.8), (380.4, 614)], 1.2, "toe", FRr, hug("Boot_Right", FRr)); line("Boot_Left", [(239, 614), (246, 612), (253.6, 609.4)], 1.1, "toe", FL, hug("Boot_Left", FL)); line("Boot_Left", [(268.4, 579.4), (274, 582), (280.4, 584.4)], 1.1, "boot_hi", FL, hug("Boot_Left", FL))

# ==== ARM of the axe ==================================================
ARM = Frame(tilt(YAW, 0), 215, 415, -.12, True)
dup("Arm_Left_Bone", [("knob", [(216, 406.5), (216, 399.7), (222.3, 393.6), (233, 393), (246, 398), (240, 410), (222, 408)]), ("bone", [(240, 410), (246, 398), (252, 420), (236, 432), (229.5, 428.3), (224.5, 424), (222, 408)])], ARM, by=Rc[2], thick=.0, f=lambda x, y: .05, k=.92, relief=1, soft=0, parent="Tunic")
AB = [("bone", [(190, 415.6, .05), (216, 407.6, .06), (217, 403, .08), (221, 400.5, .1), (227, 400, .1), (233, 403, .12), (236, 408, .14), (234.5, 415, .2), (231, 421, .2), (224.5, 424, .2), (219, 420.5, .24), (190, 427, .2)]), ("bone", [(190, 427, .2), (219, 420.5, .24), (224.5, 424, .2), (229, 428.3, .1), (219, 433.3, .05), (211, 430.3, .05), (190, 434.5, .05)])]
dup("Arm_Left_Bone", AB, Frame(tilt(YAW, 0), 215, 415, -.24, True), by=Rc[2], thick=.0, k=.93, relief=1, soft=0)
line("Arm_Left_Bone", [(217, 403.5), (221, 400.3), (227, 399.7), (232.8, 402.6), (235.8, 408.3), (234.3, 415), (230.8, 421), (224.5, 424.5)], -1.4, "joint_", ARM, lambda x, y: .065); line("Arm_Left_Bone", [(200, 424.8), (210, 422.4), (219, 420.6), (224.5, 424.2), (228.5, 427.5)], .8, "joint_", ARM, hug("Arm_Left_Bone", ARM))
# behind, deduced: the elbow is a whole round knob, and the upper arm goes from it, under the scarf, INTO the chest
add("Arm_Left_Bone", *soften(wire([ARM.at(218, 412, -.10), ARM.at(228, 406, -.12), ARM.at(238, 405, -.14), ARM.at(246, 405, -.17), ARM.at(256, 405, -.24), ARM.at(272, 404, -.36), on(292, 418, .0)], [.05, .115, .15, .135, .095, .095, .16], "bone", sides=8), 50))
GL = Frame((-.35, 0, .94), 186, 427, -.42)      # cuff of the glove, a ring seen half from the side
inner = [(171.5, 403.3), (180, 407), (185.5, 416), (190, 428), (191, 437), (187.5, 450)]; outer = [(172.3, 402.8), (181, 400.5), (188, 404.5), (196, 416), (200, 431), (198, 441), (191.5, 450.5), (184.5, 452.3)]
GC = [("glove", [(171.5, 403.3, .02), (180, 407, .16), (185.5, 416, .20), (190, 428, .20), (191, 437, .16), (187.5, 450.5, .04), (183.3, 451, .02), (175, 440, .05), (170, 415, .05)]),
 ("glove", [(171.5, 403.3, .02), (172.3, 402.8, .0), (181, 400.5, .0), (188, 404.5, .0), (196, 416, .06), (200, 431, .06), (198, 441, .02), (191.5, 450.5, 0), (187.5, 450.5, .04), (191, 437, .16), (190, 428, .20), (185.5, 416, .20), (180, 407, .16)])]
dup("Gauntlet", GC, GL, thick=.42, k=.96, relief=0, soft=26, parent="Arm_Left_Bone")
dup("Gauntlet", [("strap", [(190, 407.4), (191.4, 408.6), (196.7, 413), (200.4, 421), (201.3, 430), (199.6, 435.6), (197.6, 438), (199, 431), (196.8, 420.5), (193.4, 412.5)])], GL, thick=.3, f=lambda x, y: .10, k=.96, relief=0)
HDL = Frame((-.2387, -.495, .833), 157, 424, -.80)      # plane of the shaft
HAND = HDL.at(156.8, 443.4)
hs = [np.array([HAND + (Rc[0] * math.cos(t) * 25.7 + Rc[1] * math.sin(t) * 26.8) * px(HAND) * math.cos(s) + Rc[2] * math.sin(s) * .262 for t in 2 * np.pi * np.arange(18) / 18]) if abs(s) < 1.5 else np.array([HAND + Rc[2] * math.sin(s) * .262] * 18) for s in np.radians([-90, -62, -38, -15, 5, 30, 60, 90])]
add("Gauntlet", *soften(skin(hs, "glove"), 60))
add("Gauntlet", *soften(skin([np.array([GL.at(181 + 21 * math.cos(t) * k, 426 + 25 * math.sin(t) * k, .02) + GL.L * z for t in 2 * np.pi * np.arange(12) / 12]) for z, k in ((-.02, .8), (.3, .8))], "glove"), 60))

# ==== AXE =============================================================
hr = lambda r: (lambda x, y: r / 100 * 1.02 * math.sqrt(max(0., 1 - ((x * .90 - y * .434 + 43.0) / r) ** 2)))
SH = [("wood", [(110, 366), (118.5, 384.5), (121, 389), (128.5, 396), (139, 393), (126, 362)]), ("wood", [(126, 362), (139, 393), (148, 381), (150, 371), (146, 355)])]
HA, HB = HDL.at(95.3, 295.6), HDL.at(183, 478)      # middle line of the shaft: cap and pommel
def rod(name, stations, mat, n=6, phase=-9., soft=0, **kw):
    """Straight shaft. stations: (place, 0 at the cap, 1 at the pommel, radius in units)."""
    a = HB - HA; s = np.cross(a, HDL.L); s /= np.linalg.norm(s); s = s if s @ Rc[0] > 0 else -s
    S = skin([HA + a * t + np.array([s * math.sin(q) - HDL.L * math.cos(q) for q in np.radians(phase) + 2 * np.pi * np.arange(n) / n]) * r for t, r in stations], mat); add(name, *(soften(S, soft) if soft else S), **kw)
rod("Axe_Handle", [(.12, .163), (.60, .163), (.63, .10), (.80, .10), (.82, .163), (.97, .163)], "wood", parent="Gauntlet")
def wrap2(facets): dup("Axe_Handle", facets, HDL, by=Rc[2], thick=.05, f=lambda x, y: hr(24.5)(x, y) + .02, k=1, relief=1, soft=24)
def wrap(facets, **kw): dup("Axe_Handle", facets, HDL, by=Rc[2], thick=.05, f=hr(24.5), k=1, relief=1, soft=24, **kw)
wrap([("strap", [(118.3, 384), (116.2, 398), (121, 404.6), (126, 406), (142, 402), (139.5, 393), (128.5, 394), (121, 387)]), ("strap", [(121, 404.6), (126.3, 413), (130, 416.6), (134.5, 425), (140.5, 430), (145, 431.7), (157.5, 429), (142, 402), (126, 406)]),
 ("strap", [(139.5, 393), (142, 402), (157.5, 429), (165, 424), (168, 412), (164.5, 402), (165.2, 394), (166, 385), (156, 370), (148, 362.5), (149, 371), (147, 381)])])
wrap2([("strap", [(165.2, 394.2), (168.3, 396.5), (173, 408.6), (170.5, 417), (165, 424), (160.5, 418), (157, 410.6), (162.6, 405), (164.6, 400)])])      # the last turn of leather, over the rest
line("Axe_Handle", [(157, 410.8), (162.4, 405.4), (164.4, 400.4), (165.2, 394.6)], 1.2, "strap_hi", HDL, hug("Axe_Handle", HDL))
dup("Axe_Handle", [("wood", [(114.5, 366), (118.4, 381), (121, 388.4), (128.5, 396), (139.5, 393.2), (131, 376), (126, 362)]), ("wood", [(126, 362), (131, 376), (139.5, 393.2), (148.6, 381.6), (150.6, 371), (147, 355)])], HDL, by=Rc[2], thick=.05, f=lambda x, y: hr(24.5)(x, y) + .012, k=1, relief=1)      # wood up to the leather, no gap
dup("Axe_Handle", [("wood", [(141, 430.4), (145, 434), (150, 437.8), (160, 437.7), (157.5, 428.6), (143.5, 431.4)]), ("wood", [(157.5, 428.6), (160, 437.7), (163, 436.6), (170.5, 429.5), (173.7, 418), (171.4, 415), (165, 423.6)]), ("wood", [(164.6, 435.2), (170.5, 429.5), (170.8, 437)])], HDL, by=Rc[2], thick=.06, f=lambda x, y: .37, k=1, relief=-1)
AX = Frame((-.7187, -.1506, .6788), 101, 299, -.80 - .86)
AX.base = float(HDL.at(103, 312, 0) @ AX.L)      # the plane of the blades holds the shaft
hb = [(65, 316, -.14), (69, 307, -.2), (80, 295, -.24), (94, 285, -.24), (117, 277.7, -.18)]; hq = [(77, 322, .20), (103.5, 321, .22), (119, 312.5, .22), (129.5, 300.5, .22), (132, 288.5, .20)]
up = [(143, 242.5, .10), (156, 248, .08), (167, 258, .06), (175, 271, .05), (180.5, 282, .04)]; eu = [(118, 221.5, -.14), (134, 221.5, -.08), (143, 225, -.06), (152, 235, -.02), (156, 233, -.03), (164, 240, -.03), (175, 258, 0), (179.5, 271, .0)]
# two blades with a double bevel, each one closed, and the socket: the traced top drawn along the shaft
BR = [("iron", eu + up[::-1] + [(130, 242.5, .12)]), ("iron", [(118, 221.5, -.14), (130, 242.5, .12), (107.5, 240.5, -.16)]), ("iron", [(107.5, 240.5, -.16), (130, 242.5, .12), (131, 260, .14), (117, 277.7, -.18), (108.3, 258, -.17)]), ("iron", [(131, 260, .14), (140.5, 283, .18), (117, 277.7, -.18)]), ("iron", [(117, 277.7, -.18), (140.5, 283, .18), (132, 288.5, .20)]),
 ("iron", [(130, 242.5, .12)] + up + [(181, 287, .02), (183.3, 290, .02), (185, 303, .0), (184, 327, 0), (179, 349, .0), (169, 341.5, .03), (157.5, 319, .18), (150, 310, .18), (140.5, 283, .18), (131, 260, .14)]), ("iron", [(132, 288.5, .20), (140.5, 283, .18), (150, 310, .18), (157.5, 319, .18), (156.8, 343, .20)]),
 ("iron", [(157.5, 319, .18), (169, 341.5, .03), (158.2, 338.8, .0)]), ("iron", [(158.2, 338.8, .0), (169, 341.5, .03), (179, 349, .0), (179, 351, -.06), (157.6, 344.2, -.06)])]
BL = [("iron", [(65, 316, -.04), (77, 322, .185), (90.5, 350, .18), (105, 380, .16), (55, 378, .07), (60, 350, .08), (62, 330, .07)]), ("iron", [(77, 322, .185), (83, 321.8, .15), (96, 349, .14), (112, 376, .12), (117.5, 377.6, .12), (111, 381, .13), (104.1, 381.6, .14), (105, 380, .16), (90.5, 350, .18)]), ("iron", [(40, 307.5, -.02), (65, 316, -.04), (62, 330, .07), (60, 350, .08), (55, 378, .07), (38, 375.5, 0), (36, 373, 0), (33.5, 358, 0), (35, 333, 0)]), ("iron", [(55, 378, .07), (38, 375.5, 0), (40, 391, -.06)]),
 ("iron", [(55, 378, .07), (105, 380, .16), (104.1, 381.6, .14), (113.6, 403, .02), (115, 419.5, 0), (105, 438, 0), (88, 439, 0), (72, 434, 0), (57, 422.5, 0), (46, 406, 0), (40, 391, -.06)])]
for q in (BR, BL): dup("Axe_Head", q, AX, by=Rc[2], thick=.13, k=.97, relief=1, sharp=True, soft=24, into="Axe_Handle")
top = np.array([AX.at(*p) for p in hb] + [AX.at(*p) for p in hq[::-1]]); mt = top.mean(0); nt = np.linalg.svd(top - mt)[2][2]; on_top = lambda x, y: C["eye"] + ray(x, y) * float((mt - C["eye"]) @ nt / (ray(x, y) @ nt)); top = [on_top(*p[:2]) for p in hb + hq[::-1]]; a_ = (HB - HA) / np.linalg.norm(HB - HA)
def run(p, y):
    lo, hi = 0., 2.
    for _ in range(40): mid_ = (lo + hi) / 2; lo, hi = (mid_, hi) if see(p + a_ * mid_)[0][0][1] < y else (lo, mid_)
    return lo
ln = run(AX.at(103.5, 321, .22), 375.5); add("Axe_Head", *soften(skin([np.array([p + a_ * z for p in top]) for z in (0, ln)], "iron"), 30))
line("Axe_Head", [(76.8, 322.6), (81.5, 332), (87, 343.3)], 1.4, "iron_dk", AX, hug("Axe_Head", AX))
line("Axe_Head", [(182.6, 288.5), (185, 303), (184, 327), (179.6, 348)], 1.3, "iron_hi", AX, hug("Axe_Head", AX))
dup("Axe_Head", [("iron", [(77.5, 322.5, .26), (103, 321.7, .25), (87, 343, .205)])], AX, by=a_, thick=.03, k=1, relief=-1)      # the chip under the rim
cp = lambda x, y, z=0.: C["eye"] + ray(x, y) * float((HA - C["eye"]) @ a_ / (ray(x, y) @ a_)) + a_ * z      # end of the shaft, traced
CA = [(80, 299), (82, 291.7), (93.3, 286.2), (104.5, 284.7), (110.3, 290), (109.7, 297.5), (102.5, 302.3), (92.5, 307.5), (83.5, 307.5)]; CB = [(80.4, 304), (82, 297), (95, 291), (109, 289.5), (115.4, 295.8), (111.7, 303.3), (101.7, 311.7), (91, 315), (82, 310.5)]
add("Axe_Handle", *skin([np.array([cp(*p) for p in CA]), np.array([on_top(*p) for p in CB]), np.array([on_top(*p) + a_ * .2 for p in CB])], "wood"))
PM = Frame((-.2387, -.495, .833), 183, 478, float(HDL.at(181, 478, 0)[1]) - .08)
pf = lambda x, y: .22 * math.sqrt(max(0., 1 - ((x - 180) / 22) ** 2 - ((y - 476) / 26) ** 2))
dup("Axe_Handle", [("glove", [(161, 470.5), (168, 468), (175, 462), (184, 450), (188, 455), (191, 461.5), (187, 468), (180, 474), (170, 474.5)]), ("glove", [(161, 470.5), (170, 474.5), (180, 474), (184, 487), (180, 484.5), (168, 479.5), (165.5, 481.5)]), ("glove", [(180, 474), (187, 468), (191, 470.5), (189, 475.5), (184, 487)]), ("glove", [(187, 468), (191, 461.5), (196.5, 466), (194.5, 470.7), (191, 470.5)]), ("glove", [(191, 470.5), (194.5, 470.7), (189, 475.5)]), ("glove", [(196.5, 466), (201, 478), (198.5, 485), (189, 493.5), (184, 487), (189, 475.5), (194.5, 470.7)]), ("glove", [(168, 479.5), (180, 484.5), (184, 487), (189, 493.5), (176, 495), (174, 493.5), (166, 488), (165.5, 481.5)])], PM, thick=.05, f=pf, k=.95, relief=1, soft=16)
dup("Axe_Handle", [("glove", [(188, 455, .02), (199, 453, .1), (194, 460, .16), (191, 461.3, .1)]), ("glove", [(199, 453, .1), (199, 461, .06), (196.5, 466, .08), (191, 461.3, .1), (194, 460, .16)])], PM, by=Rc[2], thick=.06, k=.8, relief=0)
dup("Axe_Handle", [("glove", [(168, 479.5, .2), (180, 484.5, .24), (175, 490, .24), (171, 487, .28)]), ("glove", [(168, 479.5, .2), (171, 487, .28), (163, 496.5, .24), (163.3, 487.5, .16)]), ("glove", [(171, 487, .28), (175, 490, .24), (163, 496.5, .24)])], PM, by=Rc[2], thick=.12, k=.7, relief=0)
decal("Axe_Handle", [("brown", [(182.8, 452.4), (184.2, 456.8), (181.4, 460.8), (173.6, 466.2), (176.6, 460), (180, 454.4)]), ("glove_dk", [(184, 450.4), (190.4, 454.6), (187.6, 455.6), (184.4, 454.6)])], PM, ["Axe_Handle", "Gauntlet"], lift=.05); decal("Axe_Handle", [("glove_dk", [(190.2, 469.7), (195.8, 470.2), (188.8, 476.3)])], PM); line("Axe_Handle", [(167, 480.5), (165, 485), (163.4, 487.6), (163.2, 495.6)], 1.2, "glove_hi", PM, hug("Axe_Handle", PM))

# ==== SHIELD ==========================================================
SD = Frame((-.2, -.12, .97), 450, 468, -1.12)
ro = [(432.5, 337), (473, 338), (499, 351.5), (497.5, 370.5), (515, 363.5), (534.5, 383.5), (551.5, 450.5), (553, 466), (555.3, 520), (539, 554.5), (512.5, 584.5), (474, 599), (433, 598), (393, 578.5), (367, 550), (360, 522), (353.5, 494), (361.8, 482.4), (350.5, 473), (349.3, 455), (347.6, 414), (364.5, 379.5), (392.3, 352.3)]
ri = [(437.5, 356.5), (470, 357), (498, 373.2), (519.5, 394.5), (532.5, 450), (535, 466), (537.5, 516), (524.5, 544.5), (501, 568.5), (471.5, 580), (439, 580), (409, 565.5), (386, 542), (371.5, 480), (370, 455), (367, 420), (382, 390), (406, 367.5)]
bi = [(440, 365.7), (470, 365.7), (496, 379), (516.5, 400), (530, 457), (533.5, 512), (520, 541), (499, 563.5), (472, 573.7), (443, 573.5), (416, 559), (394.5, 537), (381, 478), (377.5, 422), (391, 396), (413, 374.5)]
R0 = lambda q, d: [(x, y, d) for x, y in q]
RI = [("iron", [ro[0], ro[1], ri[1], ri[0]]), ("iron", [ro[1], ro[2], ro[3], ri[2], ri[1]]), ("iron", [ro[4], ro[5], ri[3], ri[2], ro[3]]), ("iron", [ro[5], ro[6], ri[4], ri[3]]), ("iron", [ro[6], ro[7], ro[8], ri[6], ri[5], ri[4]]), ("iron", [ro[8], ro[9], ri[7], ri[6]]), ("iron", [ro[9], ro[10], ri[8], ri[7]]), ("iron", [ro[10], ro[11], ri[9], ri[8]]), ("iron", [ro[11], ro[12], ri[10], ri[9]]),
 ("iron", [ro[12], ro[13], ri[11], ri[10]]), ("iron", [ro[13], ro[14], ri[12], ri[11]]), ("iron", [ro[14], ro[15], ro[16], ro[17], ri[13], ri[12]]), ("iron", [ro[17], ro[18], ro[19], ro[20], ri[15], ri[14], ri[13]]), ("iron", [ro[20], ro[21], ri[16], ri[15]]), ("iron", [ro[21], ro[22], ri[17], ri[16]]), ("iron", [ro[22], ro[0], ri[0], ri[17]])]
SI = [("iron", [ro[22], (391.5, 351, -.07), (432.5, 336.7, -.07), ro[0]]), ("iron", [ro[21], (363, 378.5, -.07), (391.5, 351, -.07), ro[22]]), ("iron", [ro[20], (345, 413.5, -.09), (363, 378.5, -.07), ro[21]]), ("iron", [ro[18], (347.5, 472.5, -.09), (346.5, 455, -.09), (345, 413.5, -.09), ro[20], ro[19]]), ("iron", [ro[17], (359.6, 482.8, -.09), (347.5, 472.5, -.09), ro[18]]), ("iron", [ro[16], (351.5, 493, -.08), (359.6, 482.8, -.09), ro[17]]), ("iron", [ro[14], (365.6, 550, -.07), (358, 522, -.08), (351.5, 493, -.08), ro[16], ro[15]]), ("iron", [ro[3], (498.2, 367, -.09), (512.5, 362.8, -.09), ro[4]])]
dup("Shield_Rim", RI + SI, SD, thick=.09, f=lambda x, y: 0., k=.985, relief=-1, soft=8, parent="Arm_Right")
near = lambda q, P: min(P, key=lambda a: math.dist(a, q))
BV = []; up6 = lambda q: .11 if q in (bi[0], bi[8]) else .055      # the board is folded along its middle
for a, b in zip(ri, ri[1:] + ri[:1]):
    c, d = near(b, bi), near(a, bi); BV.append(("leather", [a, b, c + (up6(c),)] + ([d + (up6(d),)] if c != d else [])))
left = [bi[i] for i in (8, 9, 10, 11, 12, 13, 14, 15, 0)]; right = [bi[i] for i in range(0, 9)]
dup("Shield_Board", BV + [("leather", [q + (up6(q),) for q in left]), ("leather", [q + (up6(q),) for q in right])], SD, thick=.1, f=lambda x, y: -.01, k=.98, relief=-1, soft=0, into="Shield_Rim")
# skull of the shield
s0 = .06; hi = .22; RL = {(446.8, 472): .28, (458.5, 461.5): .235, (469.5, 468.5): .28, (486, 455.5): .30, (503, 452): .25, (439.5, 440): .29, (437, 447): .31, (431, 464): .29, (426, 463.6): .21, (435, 440.3): .21, (423, 418): .25, (456, 448): .25, (475, 436): .31, (462, 452): .27, (450.5, 420): .27, (499.5, 432): .26,
      (458.8, 474): .20, (450, 501.5): .23, (476.5, 497): .23, (461.5, 490): .25, (440.5, 491.5): .23, (482, 485): .23, (445, 398): .17, (474, 396): .16, (497, 403): .16, (511.5, 422.5): .16, (511.5, 444): .17, (419, 406): .18, (400, 420.5): .17, (391.8, 444): .17, (410.5, 467): .26, (522, 487.5): .16, (449.5, 413.2): .24, (475, 406.3): .22, (494.5, 409): .20}      # relief read on the light: brow over the eyes, groove of the crack, nose
m2 = lambda x, y: .22 + .6 * (RL.get((x, y), .22) - .22)
el = [(419, 406), (400, 420.5), (391.8, 444), (401, 468), (402.3, 490), (402.3, 507.5)]; eo = [(417.5, 405, s0), (398, 419, s0), (388, 443, s0), (394, 462, s0), (396.5, 500, s0), (402.3, 508.7, s0)]
lo = [(402.3, 507.5), (412, 510), (421, 509), (427, 506), (433, 509), (437, 513), (442.5, 521), (450, 521.5), (454, 519), (456.5, 511), (457, 516.5), (461, 519), (466, 518.5), (471, 514), (473.5, 507), (479, 512.5), (490.5, 508.5), (493, 501), (498, 494), (508.5, 495.2), (517, 491), (522, 487.5)]
q1 = [(410.5, 467), (425, 463.5), (431, 464), (446.8, 472), (440.5, 491.5), (421, 487), (410, 484)]; q2 = [(469.5, 468.5), (486, 455.5), (503, 452), (507, 467.5), (504, 481), (482, 485)]
n3 = [(458.8, 474), (450, 501.5), (461.5, 490), (476.5, 497)]
def sock(q, c, d, k):      # sunk with walls and a flat floor
    f = [(c[0] + (p[0] - c[0]) * k, c[1] + (p[1] - c[1]) * k, d) for p in q]; n = len(q); return [("iron", [q[i], q[(i + 1) % n], f[(i + 1) % n], f[i]]) for i in range(n)] + [("iron", f)]
SS = [("iron", [eo[i], eo[i + 1], el[i + 1], el[i]]) for i in range(5)] + [
 ("iron", [el[0], (445, 398), (450.5, 420), (456, 448), (439.5, 440), (423, 418), (435, 440.3), (426, 463.6), q1[0], (402.3, 490), (401, 468), el[2], el[1]]),
 ("iron", [(445, 398), (474, 396), (497, 403), (511.5, 422.5), (499.5, 432), (494.5, 409), (475, 406.3), (449.5, 413.2), (450.5, 420)]), ("iron", [(449.5, 413.2), (470, 411.5), (492, 414), (499.5, 432), (475, 436), (462, 452), (458.5, 461.5), (456, 448), (450.5, 420)]),
 ("iron", [(475, 436), (499.5, 432), (511.5, 422.5), (511.5, 444), (503, 452), (486, 455.5), q2[0], (458.5, 461.5), (462, 452)]),
 ("iron", [(439.5, 440), (456, 448), (458.5, 461.5), (446.8, 472), (431, 464), (437, 447)]), ("iron", [(439.5, 440), (437, 447), (431, 464), (426, 463.6), (435, 440.3)]),
 ("iron", [(511.5, 444), (522, 487.5), (504, 481), (507, 467.5), (503, 452)]), ("iron", [(522, 487.5)] + lo[-2:-6:-1] + [(476.5, 497), (482, 485), (504, 481)]),
 ("iron", [q2[0], (482, 485), (476.5, 497), (458.8, 474), (458.5, 461.5)]), ("iron", [(458.5, 461.5), (458.8, 474), (450, 501.5), (440.5, 491.5), (446.8, 472)]),
 ("iron", [(450, 501.5), (461.5, 490), (476.5, 497)] + lo[17:0:-1] + [(402.3, 507.5), (402.3, 490), (414, 498), (440.5, 491.5)]), ("iron", [(402.3, 490), (410, 484), (421, 487), (440.5, 491.5), (414, 498)]), ("iron", [q1[0], (410, 484), (402.3, 490)]),
 ("iron", [n3[0], n3[1], (460, 486, .13)]), ("iron", [n3[1], n3[2], n3[3], (460, 486, .13)]), ("iron", [n3[3], n3[0], (460, 486, .13)]),
 ("iron", [(402.3, 507.5), (412, 510), (421, 509), (427, 506), (433, 509), (430, 515, .1), (430, 519, .05), (420, 518, .05), (410, 516, .05), (402.3, 508.7, s0)]), ("iron", [(493, 501), (498, 494), (508.5, 495.2), (517, 491), (511, 500, .06), (494.5, 507.5, .08)]),
 ("iron", [(423, 418), (439.5, 440), (435, 440.3)])]
dup("Shield_Skull", SS, SD, thick=.02, f=m2, k=.97, relief=0, soft=20, into="Shield_Rim")
dup("Shield_Skull", [("iron", [(449.5, 413.2), (475, 406.3), (494.5, 409), (499.5, 432), (491.5, 414.5), (470, 411.8)])], SD, by=Rc[2], thick=.1, f=lambda x, y: m2(x, y) - .05, k=1, relief=-1)
dup("Shield_Skull", [("iron", [(414, 498), (421.5, 487.5), (417.5, 497, .16)]), ("iron", [(414, 498), (417.5, 497, .16), (421.5, 487.5), (424, 498)])], SD, by=Rc[2], thick=.06, f=lambda x, y: .235, k=1, relief=0)
for q, c in (([q1[0], (426, 463.6)] + q1[2:], (429, 469, .155)), (q2, (493.5, 461.5, .155))): dup("Shield_Skull", [("iron", [q[i], q[(i + 1) % len(q)], c]) for i in range(len(q))], SD, thick=.02, f=m2, k=.97, relief=0, soft=85)      # hollows without a floor: the dark fades downwards
JW = [("iron", [(431, 507), (430, 515), (434, 523.5), (435.5, 532), (452, 537.3), (462, 537), (475, 534), (482, 531.3), (495.7, 521), (494.5, 505), (492, 500), (486, 505), (480.5, 520), (475, 504), (470, 510), (466.5, 525), (463, 512), (457, 508), (451.5, 527.5), (446, 512), (438, 505)])]
dup("Shield_Skull", JW, SD, thick=.12, f=lambda x, y: .175, k=.98, relief=-1); dup("Shield_Skull", [("iron_dk", [(436, 508), (490, 504), (488, 518), (466, 527), (450, 529), (440, 520)])], SD, thick=.06, f=lambda x, y: .125, k=1, relief=-1)
line("Shield_Skull", [(431.5, 508.4), (434.6, 510.4), (440, 518.4), (442.4, 520.6), (449.5, 521), (453.6, 520.4), (456, 516.8), (458.2, 517), (461, 519), (466, 518.4), (470, 514.6), (473.2, 507.4), (478, 511.8), (480, 512), (484, 510.4), (490, 508.8)], 1.9, "tooth_", SD, hug("Shield_Skull", SD))
decal("Shield_Skull", [("tooth", [(446.6, 521), (450.6, 521), (451.6, 528)]), ("iron_md", [(450.6, 521), (454.8, 519.6), (451.6, 528)]), ("tooth", [(463.6, 519), (467.4, 517.6), (466.5, 525.2)]), ("iron_md", [(467.4, 517.6), (470.2, 515), (466.5, 525.2)]), ("tooth", [(476.6, 511.4), (480.4, 512), (480.8, 520.2)]), ("iron_md", [(480.4, 512), (484.4, 510.6), (480.8, 520.2)]), ("tooth", [(455.2, 517.4), (456.3, 510.8), (457.8, 517.2)]), ("tooth", [(471, 512.6), (473.3, 506.4), (476.4, 510.8)])], SD, lift=.02)
decal("Shield_Skull", [("iron_md", [(414.2, 497.6), (421.8, 487), (420, 493.4), (416.8, 497.2)])], SD, lift=.02)
line("Shield_Skull", [(452.5, 413.4), (462, 412.2), (471, 411.9), (481, 412.8), (490, 414), (494, 420), (499, 430.4)], 1.3, "iron_lt", SD, hug("Shield_Skull", SD, .02))
# behind the shield, deduced: arm, glove, strap
spine("Tunic", .60, 2)      # the rest of the neck stays with the chest, shoulders under the scarf
add("Tunic", *soften(skin([np.array([[.25 + a * math.cos(t), .02 + b * math.sin(t), z] for t in 2 * np.pi * np.arange(12) / 12]) for a, b, z in ((.60, .64, -1.05), (.60, .64, -.80), (.53, .58, -.60), (.38, .43, -.44), (.19, .21, -.33), (.17, .19, -.34), (.10, .10, -.42))][::-1], "tunic"), 30))
sl = [on(336, 412, .18), on(362, 431, -.12), on(374, 441, -.27), on(379, 446, -.33)]; add("Tunic", *soften(wire(sl, [.30, .27, .235, .205], "tunic", sides=9), 40)); add("Tunic", *soften(wire([on(376, 443, -.29), on(380, 447, -.345)], [.19, .165], "tunic_dk", sides=9), 40))      # a short sleeve, as on the other shoulder: the bone comes out of something
for q, r in (([on(352, 420, .0), on(388, 455, -.45), on(430, 462, -.72)], [.13, .11, .13]),): add("Arm_Right", *soften(wire(q, r, "bone", sides=8), 50), parent="Tunic")
c5 = SD.at(436, 464, -.30); add("Arm_Right", *soften(turned(c5, cam(1, .2, .0), [(-.30, .2), (-.26, .26), (-.06, .26), (-.04, .2), (.0, .24), (.2, .26), (.34, .2), (.4, .0)], "glove", 12), 40))
for x0 in (405, 470): add("Shield_Rim", *wire([SD.at(x0, 420, -.10), SD.at(x0, 432, -.42), SD.at(x0, 494, -.42), SD.at(x0, 508, -.10)], .055, "strap", sides=6))
LOOK[:] = [0, 1, 0]
