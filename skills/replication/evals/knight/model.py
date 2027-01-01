"""Knight, chibi, T pose. 1 unit = 100 px of the reference. X right of the picture, the knight looks to -Y, sole at z = 0."""
from kit import *
import kit
use("camera.json", image="image.png"); C["axis"] = (np.zeros(3), np.array([1., 0, 0]))

# ---- colours, 0 to 255, one table
COLORS.update(steel=(176, 188, 194), plate=(130, 136, 139), cloth=(76, 84, 90), leather=(187, 109, 85), skin=(236, 178, 146), brow=(170, 138, 94),
              eye=(46, 47, 48), cape=(146, 31, 36), red=(203, 48, 54), white=(228, 230, 232), dark=(44, 48, 52), glint=(243, 226, 206), ring=(163, 42, 53), shine=(228, 230, 232))
LIGHT.update(dark="steel", glint="brow", shine="plate")      # only light: the hollow of the helmet, two edges that catch the lamp. The model gets the second colour

# ---- helpers: X and d (towards the front) in pixels from the axis, y = row of the picture
F0, H0, EZ, TH = 3300., 226., 3.62, math.radians(14)
def P(X, d, y):
    """y as seen at its own depth"""
    p = np.array([X / 100, -d / 100, 0.]); t = 33 + p[0] * math.sin(TH) + p[1] * math.cos(TH); p[2] = EZ - (y - H0) / F0 * t; return p
def K(X, d, y): return np.array([X / 100, -d / 100, EZ - (y - H0) / 100])      # y as seen on the axis: same y, same height
def straight(T, n): T = np.asarray(T, float); return np.array([a + (b - a) * k / n for a, b in zip(T[:-1], T[1:]) for k in range(n)] + [T[-1]])
def curve(T, n):
    """n steps between two rows, soft through every row"""
    T = np.asarray(T, float); m = len(T); s = np.r_[0, np.cumsum([max(np.linalg.norm(b - a), 1e-6) for a, b in zip(T[:-1], T[1:])])]; g = [(T[1] - T[0]) / (s[1] - s[0])] + [((T[i + 1] - T[i]) / (s[i + 1] - s[i]) * (s[i] - s[i - 1]) + (T[i] - T[i - 1]) / (s[i] - s[i - 1]) * (s[i + 1] - s[i])) / (s[i + 1] - s[i - 1]) for i in range(1, m - 1)] + [(T[-1] - T[-2]) / (s[-1] - s[-2])]; o = []
    for i in range(m - 1):
        h = s[i + 1] - s[i]
        for t in np.arange(n) / n: o.append((2 * t ** 3 - 3 * t ** 2 + 1) * T[i] + (t ** 3 - 2 * t ** 2 + t) * h * g[i] + (3 * t ** 2 - 2 * t ** 3) * T[i + 1] + (t ** 3 - t ** 2) * h * g[i + 1])
    return np.array(o + [T[-1]])
def grp(V, F, ang=32): return soften((V, F, None, None), ang)[3]      # soft faces, from the kit
def put(name, shape, ang=32, keep=False, **k): V, F, M, G = shape; add(name, V, F, M, G if keep else grp(V, F, ang), **k)
def rev(rows, mat, n=32, sub=4, X=0., power=2., line=None, turn=0.):
    """Rows (y, half width, front, back, d of the centre): rounded body, soft from top to bottom."""
    R = (line or curve)(rows, sub) if sub > 1 else np.array(rows, float); t = 2 * np.pi * (np.arange(n) + turn) / n; c, s = np.cos(t), np.sin(t); c, s = np.sign(c) * abs(c) ** (2 / power), np.sign(s) * abs(s) ** (2 / power)
    return skin([np.array([K(X + a * u, d0 + (f if v > 0 else b) * v, y) for u, v in zip(c, s)]) for y, a, f, b, d0 in R], mat)
def mirror(T): T = np.asarray(T, float); return np.concatenate([T[:0:-1] * [-1, 1, 1], T])      # first column on the axis
def sheet(A, B, mat):
    """Closed plate between two grids of points, front A and back B, [rows][columns]."""
    A, B = np.array(A), np.array(B); m, n = A.shape[:2]; V = np.concatenate([A.reshape(-1, 3), B.reshape(-1, 3)]); k = m * n; F = []; quad = lambda a, b, c, d: F.extend([(a, b, c), (a, c, d)])
    for i in range(m - 1):
        for j in range(n - 1): a = i * n + j; quad(a, a + 1, a + n + 1, a + n); quad(k + a + n, k + a + n + 1, k + a + 1, k + a)
    for j in range(n - 1): a = (m - 1) * n + j; quad(k + j, k + j + 1, j + 1, j); quad(a, a + 1, k + a + 1, k + a)
    for i in range(m - 1): a, b = i * n, i * n + n - 1; quad(k + a, a, a + n, k + a + n); quad(b, k + b, k + b + n, b + n)
    return V, F, mat, list(range(len(F)))
def laid(up, low, face, mat, off, thick, m=4, n=14):
    """Plate lying on face(x, y) between an upper and a lower line of the picture."""
    f = lambda L: np.stack([np.interp(np.linspace(0, 1, n), np.linspace(0, 1, 60), np.interp(np.linspace(0, 1, 60), np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(L, float), axis=0).T))] / np.hypot(*np.diff(np.array(L, float), axis=0).T).sum(), np.array(L, float)[:, c])) for c in (0, 1)], 1)
    a, b = f(up), f(low); g = [[a[j] + (b[j] - a[j]) * i / (m - 1) for j in range(n)] for i in range(m)]; return sheet(*[[[on(x, y, float(face(x, y)) + h) for x, y in r] for r in g] for h in (-off, thick - off)], mat)
def W3(X, d, z): return np.array([X / 100, -d / 100, z])      # world: half width and depth in pixels, height in units
def loop(R, mat):
    """Closed ring: R[column][row], both directions closed. No cap, nothing left open."""
    R = np.array(R, float); n, m = R.shape[:2]; F = []
    for i in range(n):
        for j in range(m): a, b, c, d = i * m + j, (i + 1) % n * m + j, (i + 1) % n * m + (j + 1) % m, i * m + (j + 1) % m; F += [(a, b, c), (a, c, d)]
    return R.reshape(-1, 3), F, mat, list(range(len(F)))
def head(x, y): return 110 + x / 5, 20 + y / 5      # enlarged crops used for tracing
def body(x, y): return 10 + x / 4, 290 + y / 4

# ==== Helmet: dome, crest, two horns
DOME = [(52.4, 30, 28, 32, 9), (54.8, 46, 45, 50, 11), (63.8, 68, 65, 72, 12), (84.8, 99.2, 88, 102, 14), (98.5, 111.5, 100, 113, 13), (117, 114.5, 105, 118, 13), (143, 118.6, 111.5, 124, 12), (170, 120, 112, 126, 11), (208, 119, 110, 126, 11), (250, 112, 104, 120, 8), (300, 81, 75, 90, 4), (322, 62, 56, 70, 2)]
V, F, M, G = rev([(51.8, 0, 0, 0, 9)] + DOME, "steel", n=32, sub=2, line=straight)
cut = V[:, 2] < K(0, 0, 178)[2]; rim = np.where((abs(V[:, 0]) > 1.03) & (V[:, 2] > K(0, 0, 203)[2]), -.48, -.30); cut &= V[:, 1] < rim; keep = (V[:, 2] < K(0, 0, 301)[2]) | (abs(V[:, 0]) > .78 * np.interp(-V[:, 2], [-K(0, 0, q[0])[2] for q in DOME], [q[1] / 100 for q in DOME])); V[cut & keep, 1] = rim[cut & keep]      # the sides go on up to the visor and the guard
hole = cut & ~keep; mid = K(0, 10, 0)[1]; V[hole] = np.c_[V[hole, 0] * .93, mid + (mid - V[hole, 1]) * .95, V[hole, 2]]      # really hollow: the lower front is folded on the inside of the back, the head sits in it
M = ["dark" if hole[list(f)].any() else m for f, m in zip(F, M)]
G = (np.array(grp(V, F, 60)) * 2 + (np.array(M) == "dark")).tolist(); put("Helmet", (V, F, M, G), keep=True)
# one crest from the visor to the collar: depth and height of its foot on the dome, half width, height, way out (depth, up). In front it dives UNDER the tip of the visor: no end to be seen
CREST = [(90, 82, 17, 5, 68, 63), (96, 78, 17, 5, 68, 61), (89, 77, 19.5, 2.2, 49, 46.5), (72, 67, 20.5, 8, 47, 39.3), (54, 60, 21, 11.7, 45.4, 33), (36, 57, 21.5, 11.6, 40, 31.2)]      # front: depth, foot (height, half width), shoulder (half width, height), top. Read on the picture
REAR = [(16, 58, 24, 27.9, 0, 1), (-10, 60, 24, 25.5, 0, 1), (-34, 62, 22.5, 21.5, -.1, 1), (-62, 69, 20, 20, -.3, .95), (-82, 81, 18.5, 19, -.6, .8), (-98, 96, 17, 18, -.85, .53), (-106, 118, 16, 17, -.97, .2), (-112, 143, 15.5, 16.5, -1, .05), (-114.5, 170, 14.5, 15.5, -1, 0), (-114.5, 192, 13, 13, -1, 0), (-113, 208, 11, 7, -1, 0)]      # deduced: same shape carried on over the top
ridge = [[P(-w, d, y + 4), P(-w, d, y), P(-m, d, h), P(0, d, t), P(m, d, h), P(w, d, y), P(w, d, y + 4)] for d, y, w, m, h, t in CREST] + [[K(-w, d - 4 * a, y + 4 * b), K(-w, d, y), K(-w * .48, d + h * .75 * a, y - h * .75 * b), K(0, d + h * a, y - h * b), K(w * .48, d + h * .75 * a, y - h * .75 * b), K(w, d, y), K(w, d - 4 * a, y + 4 * b)] for d, y, w, h, a, b in REAR]
put("Crest", loft(ridge, "steel"), 30, into="Helmet")
A, B, Cc, D, E_, F_, G_, G2, I1, I2 = [P(*q) for q in ((101.5, 12, 63.8), (95.4, 15, 57.9), (90.3, 57.3, 59.9), (71.5, 84.2, 78.5), (70.2, 22, 64.1), (101.5, 12, 88), (91.7, 52.2, 84.6), (98.6, 28, 82.6), (62, 10, 95), (60, 60, 79))]      # corners read on both sides of the picture: pair()
hv = np.array([A, B, Cc, D, E_, F_, G_, I1, I2, G2]); hf = [(0, 6, 2), (0, 5, 9), (0, 9, 6), (2, 6, 3), (0, 2, 1), (1, 2, 4), (2, 3, 4), (0, 1, 4), (0, 4, 7), (0, 7, 5), (5, 7, 9), (9, 7, 8), (9, 8, 6), (6, 8, 3), (3, 8, 4), (4, 8, 7)]
both("Horn*", hv, hf, "steel", [0, 0, 0, 1, 0, 2, 2, 3, 3, 3, 4, 4, 4, 4, 5, 5], into="Helmet")

# ==== Visière: one plate, three V grooves sunk in it. rows r0 upper edge ... r5 lower rim, columns from the axis to the side
VIS = np.array([
 [(0, 97, 60), (13, 99, 67), (37, 102, 81), (50, 103, 89.5), (62, 100, 96), (82, 93, 107), (115.2, 68.2, 136.5), (126.6, 44, 160), (105, 30, 161)],
 [(0, 125.4, 78), (13, 124.5, 81), (36.5, 121.5, 92), (49.1, 117.5, 98.5), (61, 110.5, 106), (87, 100, 120), (117, 71, 146), (126.4, 45, 167.5), (105, 29, 169)],
 [(0, 133.5, 93), (13.2, 132.2, 93.1), (36.3, 131.5, 106.6), (49, 130, 110.7), (60.2, 126.5, 117.3), (90.5, 109, 131), (118, 75, 154), (126, 47, 175), (105, 28, 176)],
 [(0, 151.5, 150.8), (13.3, 150.2, 150.6), (35.4, 145.8, 155.2), (48, 142.5, 155), (59.3, 136.9, 152.8), (93, 119, 158), (118, 83, 171), (123.8, 54.5, 187), (107, 26, 187.5)],
 [(0, 153.9, 168.5), (13, 153, 169.5), (36.5, 147, 171.5), (47.8, 142.3, 171.7), (60, 138, 169), (92.5, 119.5, 170), (117.5, 86, 179), (122.3, 58.5, 194), (107, 26, 195)],
 [(0, 139.8, 216.3), (13, 141.5, 208.8), (37, 144, 195.5), (48.5, 142.4, 189), (62, 137.5, 186), (88.5, 118, 181.6), (115.4, 88.1, 191), (120, 61.4, 205.4), (107, 28, 207)]], float)      # last column: the end goes INTO the dome, a plate that stops in the air is seen from the side
VIN = np.array([(0, 138, 205), (13, 138, 203), (37, 135, 199), (50, 131, 197), (62, 126, 193), (88, 108, 190), (95, 78, 197), (104, 44, 208), (98, 20, 209)], float)      # inner edge of the rim
DEEP, N_ = 10.5, 4      # depth of the grooves in px, steps per cell
def visor():
    T = straight(VIS, N_)      # rows
    top = VIS[0].copy(); top[:, :2] = (top[:, :2] - [0, 10]) * .86 + [0, 10]; top[:, 2] += 6; up = VIN.copy(); up[:, :2] = (up[:, :2] - [0, 10]) * .94 + [0, 10]; up[:, 2] -= 30
    T = np.concatenate([T, VIN[None], up[None], top[None]]); half = straight(T.transpose(1, 0, 2), N_).transpose(1, 0, 2); nr, nc = half.shape[:2]; dep = np.zeros((nr, nc))
    for c0, sides in ((0, (1,)), (3, (-1, 1))):      # column of the valley
        for s in sides:
            for i in range(N_, 4 * N_ + 1):
                v = min(1, (i - N_) / N_, (4 * N_ - i) / N_)
                for j in range(N_ + 1): dep[i, c0 * N_ + s * j] = max(0., v - j / N_) * DEEP
    q = half.copy(); r = np.hypot(half[..., 0], half[..., 1] - 10); q[..., 0] -= half[..., 0] / r * dep; q[..., 1] -= (half[..., 1] - 10) / r * dep; hollow = dep > 1e-9
    full = np.array([mirror(row) for row in q]); hol = np.array([np.r_[h[:0:-1], h] for h in hollow]); m = full.shape[1]; V = np.array([P(*p) for row in full for p in row]); F, W = [], []; mid = nc - 1
    for i in range(nr):
        for j in range(m - 1):
            a, b, c, d = i * m + j, i * m + j + 1, (i + 1) % nr * m + j + 1, (i + 1) % nr * m + j; jj = j - mid; k = jj if jj >= 0 else -jj - 1; col = k // N_; right = jj >= 0; low = i >= 3 * N_
            out = (col in (0, 3)) == right      # does the groove widen to the right, going down from its tip
            for t in (((a, b, c), (a, c, d)) if out != low else ((a, b, d), (b, c, d))): F.append(t); W.append(any(hol.ravel()[v] for v in t))
    for j in (0, m - 1): ring = [i * m + j for i in range(nr)]; F += [(ring[0], ring[i], ring[i + 1]) if not j else (ring[0], ring[i + 1], ring[i]) for i in range(1, nr - 1)]; W += [False] * (nr - 2)
    G = grp(V, F, 30); x = V[np.array(F)].mean(1)[:, 0]; val = np.array([-.5, 0, .5]); side = [int(np.argmin(abs(val - v))) * 2 + int(v > val[np.argmin(abs(val - v))]) for v in x]; G = [100000 + s if w else g for g, w, s in zip(G, W, side)]; return V, F, "steel", G
put("Visor", visor(), keep=True, parent="Helmet", joint=(0, 0, K(0, 0, 175)[2]))

# ==== Mentonnière: profile inner rim, outer rim, crease, bottom, then the inside
LOW3 = (81.4, 68, 312.6)      # solved from (174.3, 313.3) on the left and (335.3, 313) on the right, behind the shoulder plate
GUARD = np.array([      # columns from the axis to the ear: inner rim, outer rim, crease, widest place, outer lower edge, lower lip, inside. Corners solved from both sides: pair()
 [(0, 115.7, 270.3), (0, 135.8, 280.2), (0, 135.8, 300.7), (0, 121, 314), (0, 91, 340.5), (0, 70, 336), (0, 100, 290)],
 [(39.3, 105.6, 267.1), (42, 125.2, 276.4), (44, 116.2, 295.2), (44.5, 105.5, 308), (45, 83, 333.5), (36, 58, 331), (37, 92, 286)],
 [(68.7, 95, 256.1), (79.7, 107, 263), (80.6, 95.2, 280.1), (75, 87, 295), (61.5, 68, 324.5), (55, 47, 331), (64, 80, 276)],
 [(90, 67.5, 243), (103.5, 70, 247.2), (104, 68.5, 250.5), (101, 55, 286.4), LOW3, (69, 36, 328), (84, 60, 270)],
 [(99.6, 54.6, 229.3), (115.9, 47.2, 229.6), (117.5, 40, 250), (112.5, 33, 284), (86, 46, 304.5), (72, 24, 309), (95, 38, 265)],
 [(101.3, 47.2, 210), (103.8, 46, 208.6), (122.3, 28.5, 231.5), (115.5, 25, 283.5), (90, 20, 297.2), (72, 14, 300), (98, 28, 262)],
 [(108, 29, 203), (117.8, 30, 200), (127.7, 21, 230.5), (117.2, 20, 283), (93, 10, 295.4), (72, 8, 294), (102, 18, 262)],
 [(111, 12, 207), (118.7, 11, 208), (131.3, 14, 230), (118.4, 16, 282.5), (94, 5, 294), (72, 3, 291), (104, 6, 262)]], float)
RING = [(112, 118, 11, 207), (118.7, 125.6, 11, 208), (127.7, 133, 14.5, 230), (115.5, 117, 16, 282.5), (92, 96, 6, 294), (72, 76, 4, 291), (104, 110, 6, 262)]      # behind, deduced: the guard rises at the ears and joins the dome, so it goes all the way round as a collar. Half width, half depth, centre and height of the same seven lines
def guard():
    half, other = [[[P(s * p[0], *p[1:]) if s > 0 else P(p[0], *p[1:]) * [-1, 1, 1] for p in c] for c in straight(GUARD, 3)] for s in (1, -1)]
    turn = lambda s, t: [K(s * w * math.cos(t), c - b * math.sin(t), y - u * math.sin(t) ** .5) for (w, b, c, y), u in zip(RING, (0, 0, 0, 0, 22, 22, 0))]; back = np.radians(np.linspace(8, 90, 8))
    rings = half + [turn(1, t) for t in back] + [turn(-1, t) for t in back[-2::-1]] + other[:0:-1]
    return loop([np.vstack([straight(q[:6], 4), q[6:]]) for q in rings], "steel")      # rows between the lines too: a twisted strip cut one way only comes out as saw teeth
put("ChinGuard", guard(), 33, parent="Helmet", joint=(0, 0, K(0, 0, 215)[2]))

# ==== Visage: head, nose, brows, eyes
face = rev([(150, 60, 62, 60, 0), (165, 92, 92, 88, 0), (190, 105.5, 106, 100, 0), (210, 105.5, 107, 101, 0), (222, 104.4, 107, 102, 0), (233, 102.6, 107, 102, 0), (246, 100, 105, 100, 0), (262, 95.5, 102, 96, 0), (290, 82, 86, 80, 0), (315, 55, 58, 55, 0), (330, 34, 36, 34, 2)], "skin", n=32, sub=2)
put("Head", face, 60, parent="Helmet"); FACE = surface(*face)
put("Nose", rev([(198, 4, 5, 6, 100), (210, 7.5, 8, 9, 100), (224, 12.5, 13, 12, 100), (247, 20.3, 22, 18, 100), (254, 19.6, 22, 18, 100), (260.5, 13.5, 15, 14, 100), (263.4, 0, 0, 0, 100)], "skin", n=16, sub=2, line=straight), 60, into="Head")
brow = lambda up, low: laid([head(*p) for p in up], [head(*p) for p in low], FACE, "brow", .035, .1)
put("Brow_L", brow([(350, 862), (395, 842), (440, 830), (656, 905)], [(366, 922), (430, 922), (590, 943), (628, 943)]), 40, into="Head")
put("Brow_R", brow([(903, 943), (985, 885), (1060, 845), (1132, 850)], [(905, 947), (1000, 936), (1090, 918), (1126, 916)]), 40, into="Head")
put("Brow_edge", band([head(*p) for p in ((950, 941), (995, 928), (1039, 917), (1079, 924), (1105, 920), (1120, 909))], [.5, .7, 1.1, 1.9, 1.6, .8], FACE, "glint", .045, .06), 60, into="Head")      # lower edge of the brow, it catches the light
def eye(x0, x1, y0, y1):
    w, h = x1 - x0, y1 - y0; return pad([head(x0 + a * w, y0 + b * h) for a, b in ((.3, 0), (.72, 0), (.93, .1), (1, .27), (1, .73), (.93, .9), (.72, 1), (.3, 1), (.07, .9), (0, .73), (0, .27), (.07, .1))], FACE, "eye", .02, .05, dome=.015, soft=0)
put("Eye_L", eye(469, 585, 955, 1103), 40, parent="Head"); put("Eye_R", eye(938, 1034, 955, 1103), 40, parent="Head")

# ==== Torse: body, two breast plates, middle bar, shoulders, hips
torso = rev([(322, 34, 30, 34, 6), (334, 50, 42, 44, 7), (346, 62, 51, 54, 8), (362.5, 73, 58, 64, 9), (383.5, 80.5, 63, 71, 9), (402, 86, 66, 75, 9), (432, 87.2, 67, 77, 10.5), (450, 85, 66, 76, 12), (474, 79.5, 62, 72, 12)], "plate", n=32, sub=2)
put("Torso", torso, 60); BODY = surface(*torso)
for s in (-1, 1): put("Shoulder_" + "LR"[s > 0], turned((0, -.06, K(0, 0, 334)[2]), (s, 0, 0), [(.3, 0), (.3, .16), (.45, .22), (.62, .262), (.76, .276), (.86, .276), (.86, 0)], "plate", 24), 40, into="Torso")
put("Hips", rev([(466, 78, 60, 68, 8), (482, 74, 57, 64, 8), (494, 64, 52, 56, 8), (500, 46, 42, 44, 8), (501.4, 0, 0, 0, 8)], "cloth", n=24, sub=1), 60, into="Torso")
trace = lambda *q: [body(*p) for p in q]
put("Breast_L", laid(trace((838, 346), (912, 341), (962, 308)), trace((804, 632), (884, 632), (964, 632)), BODY, "plate", .02, .06, m=6, n=12), 40, into="Torso")
put("Breast_R", laid(trace((1018, 312), (1060, 351), (1130, 344)), trace((1018, 632), (1086, 632), (1155, 632)), BODY, "plate", .02, .06, m=6, n=12), 40, into="Torso")
put("Breast_edge", band(trace((1130, 345), (1143, 405), (1151, 470), (1153, 540), (1153, 602)), [.9, 1.2, 1.2, 1, .4], BODY, "shine", .03, .05), 60, into="Torso")      # right edge of the plate, it catches the light
dS = lambda x, y, h: (x, y, float(BODY(x, y)) - h / 100)      # a point h pixels in front of the body
T_, a0, a1, a2, m0, m1, m2, c0, c1, c2, w0, w1, w2 = [dS(*q) for q in ((255.5, 363.8, 6), (250, 372, 4.5), (258, 370.8, 8), (265, 373, 4.5), (250.8, 402, 4.5), (259, 402, 8), (266.6, 402, 4.5), (250.3, 448, 4.5), (258, 448, 8), (265.3, 448, 4.5), (248.4, 373, 0), (249, 402, 0), (248.6, 448, 0))]
put("Bar", solid([("steel", [T_, a1, a0]), ("steel", [T_, a2, a1]), ("steel", [a0, a1, m1, m0]), ("steel", [m0, m1, c1, c0]), ("steel", [a1, a2, m2, m1]), ("steel", [m1, m2, c2, c1]), ("steel", [T_, a0, w0]), ("steel", [a0, m0, w1, w0]), ("steel", [m0, c0, w2, w1])], 0, .09, shrink=.95), 24, into="Torso")      # one ridge, two slopes, its left wall

# ==== Cocarde: star of eight points, round heart, ribbon
cx, cy = 780, 298; tips = [(800, 209), (859, 242), (869, 308), (831, 374), (766, 390), (704, 356), (692, 291), (734, 230)]
star = []; dB = lambda x, y, h: dS(*body(x, y), h)
val = [((a[0] + b[0]) / 2 * .8 + cx * .2, (a[1] + b[1]) / 2 * .8 + cy * .2) for a, b in zip(tips, tips[1:] + tips[:1])]; c1_ = (776, 294); hub = [(c1_[0] + 53 * math.cos(math.radians(-68 + 45 * i)), c1_[1] + 53 * math.sin(math.radians(-68 + 45 * i))) for i in range(8)]; hv_ = [((hub[i][0] + hub[(i + 1) % 8][0]) / 2, (hub[i][1] + hub[(i + 1) % 8][1]) / 2) for i in range(8)]
for i in range(8): t, v0, v1 = dB(*tips[i], 8), dB(*val[i - 1], 8), dB(*val[i], 8); star += [("red", [t, dB(*hub[i], 15), dB(*hv_[i - 1], 14), v0]), ("red", [t, v1, dB(*hv_[i], 14), dB(*hub[i], 15)])]
star += [("ring", [dB(*c1_, 14), dB(*hub[i], 15), dB(*hv_[i], 14)]) for i in range(8)] + [("ring", [dB(*c1_, 14), dB(*hv_[i - 1], 14), dB(*hub[i], 15)]) for i in range(8)]
put("Rosette", solid(star, 0, .12), keep=True, parent="Torso")
ho = [on(203.3 + a * math.cos(t), 362.9 + a * math.sin(t), float(BODY(203.3, 362.9)) - h / 100) for a, h in ((9.9, 12), (9.7, 16.5), (8.2, 18.8), (4.2, 20.2)) for t in np.radians(np.arange(8) * 45 - 57)]
put("Heart", loft([ho[8 * q:8 * q + 8] for q in range(4)], "red"), 50, into="Rosette")      # eight sides, like the picture: never a ball
R_ = {n: dS(*q) for n, q in dict(a=(195.5, 382, 5), b=(202, 380, 8), c=(207.6, 383, 5), h=(192.6, 397, 6), d=(208.5, 396, 6), g=(193.7, 413, 6), e=(200.5, 407, 8.5), f=(207.9, 412.4, 6), c2=(209.7, 383, 1), d2=(211.2, 397, 1), f2=(210.1, 416, 1), e2=(201.7, 410.6, 2), g2=(194.3, 416.3, 1)).items()}
put("Ribbon", solid([("white", [R_[n] for n in q.split()]) for q in ("a b e g h", "b c d f e", "c c2 d2 d", "d d2 f2 f", "g e e2 g2", "e f f2 e2")], 0, .05, shrink=.95), 24, into="Rosette")      # it is thick: its lower and right edges are seen

# ==== Belt and buckle
put("Belt", rev([(440, 80, 62, 70, 11), (444.2, 85.2, 66, 76, 11.5), (446.8, 87.7, 69.5, 79, 11.7), (471, 87.7, 69.5, 79, 11.7), (471.8, 85, 66.5, 76, 11.5), (472.2, 76, 58, 68, 11)], "leather", n=40, sub=1), 24, parent="Torso")
def rect(x0, y0, x1, y1, d, k=3, hole=False):
    """Eight points. hole: four true corners and four points along the sides, a square opening has no chamfer"""
    return np.array([P(((x - 238.5) - d * math.sin(TH)) / math.cos(TH), d, y) for x, y in (((x0 + k, y0), (x1, y0), (x1, y0 + k), (x1, y1), (x1 - k, y1), (x0, y1), (x0, y1 - k), (x0, y0)) if hole else ((x0 + k, y0), (x1 - k, y0), (x1, y0 + k), (x1, y1 - k), (x1 - k, y1), (x0 + k, y1), (x0, y1 - k), (x0, y0 + k)))])
put("Buckle", skin([rect(233, 446.2, 281.8, 482, 68), rect(233, 446.5, 281.8, 481.8, 80), rect(235.5, 449, 279.5, 479.5, 84), rect(240.6, 454.4, 274.2, 474.4, 84, 5, True), rect(243, 456.8, 272, 472, 80, 5, True), rect(243, 456.8, 272, 472, 78.5, 5, True)], ["steel"] * 5 + ["leather"]), 28, into="Belt")
put("Prong", skin([rect(240, 461, 258.3, 467.8, 78, 1), rect(240, 460.6, 258.3, 468, 80.5, 1), rect(241, 461.8, 257, 467, 82, 1)], "steel"), 28, into="Belt")

# ==== Tassettes: wedge plates round the hip
TAS = [[(40, 65, 473.5), (45.4, 70, 483.5), (41, 65, 492.6), (36, 56, 483)], [(66, 47, 473.5), (75, 50, 483.5), (65, 46, 493), (56, 40, 483)], [(85, 16, 473), (94, 16, 483.3), (79.5, 14, 494), (71, 10, 483)], [(75, -26, 473), (80, -32, 483.3), (71, -26, 494), (62, -22, 483)], [(54, -56, 473), (60, -64, 483.3), (52, -55, 494), (44, -46, 483)]]
tv = loft([[K(*p) for p in s] for s in TAS], "plate"); both("Tasset*", *tv[:3], grp(*tv[:2], 26), parent="Torso")
for q in ("Tasset_L", "Tasset_R"): PARTS[q]["V"][:, 0] -= .013      # both sit 1.3 px further left in the picture

# ==== Cape
def cape(n=36, m=20):
    W = np.array([(330, 70), (345, 82), (364, 92.7), (381, 100), (462, 109.5), (502, 105.5), (562, 83.6)]); R_ = np.array([(330, 72), (345, 86), (364, 97.2), (372, 100.7), (381, 102.8), (400, 106.4), (440, 109.8), (462, 110.5), (490, 109.7), (502, 108.3), (530, 97.7), (562, 85.5)]); f, b = [], []; TIP = np.array([(-1, 562), (-.582, 550.4), (-.26, 561), (.07, 549.5), (.402, 559.2), (.70, 549), (1, 560)]); tt = np.concatenate([np.linspace(a, b, n // 6, endpoint=False) for a, b in zip(TIP[:-1, 0], TIP[1:, 0])] + [[1.]])      # points of the hem read on the picture, brightness lifted; right edge read apart
    for v in (np.array([330, 337, 345, 354, 364, 372, 381, 401, 421, 441, 462, 482, 502, 522, 542, 562]) - 330) / 232:
        y = 330 + v * 232; wl, wr = np.interp(y, W[:, 0], W[:, 1]), np.interp(y, R_[:, 0], R_[:, 1]); a, c = [], []
        for t in tt: w = wr if t > 0 else wl; yb = np.interp(t, TIP[:, 0], TIP[:, 1]); d = -57 - 31 * (1 - t * t) - 6 * v + 46 * max(0, 1 - v / .12); a.append(P(t * w, d, 330 + v * (yb - 330))); c.append(P(t * w * .985, d - 4 - 13 * min(1, v / .3) * (1 - t ** 8) * (.5 + .5 * math.cos(2 * math.pi * 3.5 * t)) ** .8, 330 + v * (yb - 1 - 330)))      # seven pleats outside, the inside seen in the picture does not move
        f.append(a); b.append(c)
    return sheet(f, b, "cape")
cv_, cf, cm, _ = cape(); cg = np.array(grp(cv_, cf, 40)); ct = np.array(cv_)[np.array(cf)].mean(1)[:, 0]; cg = (cg * 3 + np.digitize(ct, [-.40, .40])).tolist()      # three soft areas, so that the sides seen beside the body keep their own shade
put("Cape", (cv_, cf, cm, cg), keep=True, parent="Torso", joint=K(0, -80, 335))

# ==== Arms, gloves, legs, boots: every corner read on both sides of the picture and on top and below, then solved. Straight segments, never rounded by eye
AZ, AD = 2.49, 13.1
def twelve(rows, mat, X): e = 1 / math.cos(math.pi / 12); return rev([(y, a * e, f * e, b * e, d) for y, a, f, b, d in rows], mat, n=12, sub=1, X=X, turn=.5)      # the picture is made of twelve sided tubes, a flat in front and on top
def sleeve(s, T, mat, n=12): t = 2 * np.pi * (np.arange(n) + .5) / n; e = .985 / math.cos(math.pi / n); return loft([[np.array([s * x, -AD / 100 - e * r * (k or [1])[0] * math.cos(a), AZ + c + e * r * math.sin(a)]) for a in t] for x, r, c, *k in T], mat)      # x, radius, height off the axis, squash in depth
CUFF = [(0, 35), (7.8, 33), (11.2, 25.9), (18.7, 21.1)] + [(27.7 * math.sin(math.radians(a)), 27.7 * math.cos(math.radians(a))) for a in (57, 72.5, 88, 103.5, 119, 134.5, 150, 165, 180)]      # half outline of the cuff, shin plate included: one piece
CTOP = [.658, .630, .620, .560] + [.553] * 9; NP = 3      # its height at each point: it climbs to a point in front
def cuff(X):
    def ring(z, k=1., plate=None, up=0.):
        q = [(x * k, d * k) if i >= NP or plate is None else plate[i] for i, (x, d) in enumerate(CUFF)]; z = [z] * len(q) if np.isscalar(z) else [v + up for v in z]
        return [W3(X + x, 10 + d, v) for (x, d), v in zip(q, z)] + [W3(X - x, 10 + d, v) for (x, d), v in list(zip(q, z))[-2:0:-1]]
    front = CUFF[:NP]; low = [(0, 33.5), (7.8, 31.5), (11, 24)]; return loft([ring(.26, .72), ring(.315, .858, low), ring(.414, 1, front), ring(CTOP, 1, front), ring(CTOP, .945, None, .001), ring(.44, .86)], "plate")
SOLE = [(0, 72.3), (17, 62.2), (26.1, 48.1), (29.2, 35), (29.1, 22), (25.5, 8), (21, -9), (14, -20), (7, -24), (0, -25)]      # half outline of the foot from above: a point in front, narrow behind
FOOT_ = [(.325, [(0, 47), (12, 43.5), (19.5, 35), (22, 24), (22, 14), (20, 4), (17, -6), (11, -13), (5, -16), (0, -17)]), (.30, [(0, 58.5), (14, 52), (22.3, 41.5), (25.3, 31.5), (26, 21), (23, 8), (19, -7), (12.5, -17), (6, -21), (0, -22)]), (.25, [(0, 66.5), (16, 57.6), (24.4, 45.8), (27.5, 34.3), (27.8, 22), (24.8, 8), (20.5, -8), (13.5, -19), (7, -23), (0, -24)]), (.15, [(0, 71.6)] + SOLE[1:]), (.082, SOLE), (0., [(0, 70.7), (16.3, 60), (24.5, 45.5), (26.5, 33), (26.3, 22), (23, 9), (18.5, -6), (12, -16), (6, -20), (0, -21)])]
def foot(X):
    V, F, M, _ = loft([[W3(X + x, d, z) for x, d in h] + [W3(X - x, d, z) for x, d in h[-2:0:-1]] for z, h in FOOT_], "plate"); c = np.array(V)[np.array(F)].mean(1); g = np.array(grp(V, F, 40)); return V, F, M, (g * 4 + (c[:, 2] < .08) * 2 + (c[:, 0] > X / 100)).tolist()      # the picture shows two creases: the middle line and the sole
TOE = [(0, 45, .403), (6.35, 42.3, .384), (6.1, 57.3, .342), (0, 70.4, .295), (10, 39, .325), (10.3, 50, .285), (9.55, 62.4, .238), (0, 72.6, .205)]
def toe(X):
    v = [W3(X + x, d, z) for x, d, z in TOE] + [W3(X - x, d, z) for x, d, z in TOE] + [W3(X, 46, .24)]; f, g = [], []; q = 16
    for o, w in ((0, 1), (8, -1)):
        a, b, c, d, e, h, i, j = [o + n if n not in (0, 3, 7) else n for n in range(8)]
        for n, t in ((0, (a, b, c)), (0, (a, c, d)), (1, (b, e, h)), (1, (b, h, c)), (1, (c, h, i)), (1, (c, i, j)), (1, (c, j, d)), (2, (a, q, b)), (2, (b, q, e)), (3, (e, q, h)), (3, (h, q, i)), (3, (i, q, j))): f.append(t[::w]); g.append(n + (4 if o else 0))
    return v, f, "steel", g
for s in (-1, 1):
    n = "LR"[s > 0]; ax = (s, 0, 0)
    put("Arm_" + n, sleeve(s, [(.80, .237, .003), (1.30, .237, .003), (1.40, .2, .003)], "cloth"), 40, parent="Torso", joint=(s * .78, -.06, AZ))
    put("Pauldron_" + n, sleeve(s, [(x - .024 * (s > 0), q, .06) for x, q in ((.80, .20), (.81, .284), (.838, .322), (.932, .322), (.96 - .012 * (s < 0), .293), (.962 - .012 * (s < 0), .2))], "steel"), 34, into="Arm_" + n)
    put("Band_" + n, sleeve(s, [(1.128, .20, .002), (1.143, .234, .002), (1.178, .267, .004), (1.22, .269, .006), (1.285, .243, .008), (1.31, .22, .008)], "leather"), 34, into="Arm_" + n)      # a cone: widest towards the body, then a bevel
    put("Glove_" + n, sleeve(s, [(1.27, .19, .008), (1.287, .237, .008), (1.332, .294, .006), (1.35, .2965, .006), (1.654, .278, .005), (1.763, .252, .005), (1.82, .215, -.004), (1.888, .253, -.017), (2.072, .253, -.016), (2.171, .206, -.003), (2.216, .107, -.003, .45)], "plate"), 34, parent="Arm_" + n, joint=(s * 1.35, -.06, AZ))      # fist cut in flats, flat end
    X = s * 38.3
    put("Leg_" + n, twelve([(466, 23, 23, 23, 8), (485, 24.2, 23.6, 23.6, 10), (503, 24.6, 23.6, 23.6, 11), (508, 23.6, 23, 23, 11), (540, 22.2, 22, 22, 11.5), (556, 20, 20, 20, 10)], "cloth", X), 60, parent="Torso", joint=K(X, 8, 498))
    put("Knee_" + n, twelve([(503.6, 21.5, 22, 22, 11.5), (504.2, 23.6, 24, 24, 11.5), (506.9, 27.5, 28.2, 28, 11.5), (518, 27.1, 27.8, 27.6, 11.5), (518.8, 24.4, 25, 25, 11.5), (519, 20.5, 21, 21, 11.5)], "leather", X), 34, into="Leg_" + n)
    put("Boot_" + n, cuff(X + .5), 26, parent="Leg_" + n, joint=K(X, 10, 540)); put("Foot_" + n, foot(X), keep=True, into="Boot_" + n); put("Toe_" + n, toe(X), keep=True, into="Boot_" + n)
