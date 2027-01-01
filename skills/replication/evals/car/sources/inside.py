"""Inside of the green car: a real cabin and engine bay, in the style of the car itself (small British hatchback: body-coloured metal dash, one big round clock in the middle, three-spoke wheel,
two-tone leather with lengthwise pleats and light piping). Metres, x forward, y towards the driver's left, z up. DRIVE = 1: wheel on the left, -1: on the right.
blender -b --factory-startup --python-exit-code 1 -P inside.py -- lean.glb out.glb"""
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector
DRIVE = 1; SEAT_Y = .355; GLB, OUT = sys.argv[sys.argv.index("--") + 1:][:2]
COL = dict(leather=(.012, .080, .072, .5), cream=(.62, .53, .39, .55), piping=(.80, .74, .62, .5), carpet=(.022, .024, .026, .95), pad=(.014, .014, .015, .62), rubber=(.010, .010, .010, .8), lining=(.50, .47, .40, .9), dial=(.86, .83, .73, .5),
           bay=(.010, .070, .066, .45), iron=(.055, .058, .062, .55), cover=(.012, .11, .055, .35), milk=(.72, .76, .74, .4), copper=(.55, .20, .06, .4))      # linear colour, roughness

# ---- shapes: (vertices, triangles, material of each)
def loft(rings, mat, caps=True, closed=True):
    """rings (m, n, 3). mat: name, or f(segment, column). Ends closed on their middle."""
    R = np.asarray(rings, float); m, n = R.shape[:2]; V = R.reshape(-1, 3); F, M = [], []; f = mat if callable(mat) else lambda i, k: mat
    for i in range(m - 1):
        for k in range(n if closed else n - 1): a, b = i * n + k, i * n + (k + 1) % n; F += [(a, b, b + n), (a, b + n, a + n)]; M += [f(i, k)] * 2
    if caps:
        for i, o in ((0, 1), (m - 1, -1)):
            if n < 11: F += [(i * n, i * n + k + 1, i * n + k)[::o] for k in range(1, n - 1)]; M += [f(min(i, m - 2), -1)] * (n - 2); continue      # few points, all on a soft outline: no middle
            c = len(V); V = np.vstack([V, R[i].mean(0)]); F += [(c, i * n + (k + 1) % n, i * n + k)[::o] for k in range(n)]; M += [f(min(i, m - 2), -1)] * n
    return V, F, M
def axes(d):
    d = np.asarray(d, float) / np.linalg.norm(d); s = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]); s /= np.linalg.norm(s); return d, s, np.cross(s, d)
def lathe(at, axis, profile, mat, sides=12):
    """profile (along, radius); mat: name or one per band. A radius of 0 at an end closes it."""
    d, s, u = axes(axis); a = 2 * np.pi * np.arange(sides) / sides; return loft([np.asarray(at) + d * z + max(r, 1e-4) * (np.cos(a)[:, None] * s + np.sin(a)[:, None] * u) for z, r in profile], mat if isinstance(mat, str) else (lambda i, k: mat[i]))
def rod(points, r, mat, sides=5, squash=1.):
    P = np.asarray(points, float); r = np.broadcast_to(np.asarray(r, float), len(P)); a = 2 * np.pi * np.arange(sides) / sides; T = np.gradient(P, axis=0); s0 = axes(T[0])[1]; O = []
    for p, t, q in zip(P, T, r): t = t / np.linalg.norm(t); s0 = s0 - (s0 @ t) * t; s0 /= np.linalg.norm(s0); u = np.cross(t, s0); O.append(p + q * (np.cos(a)[:, None] * s0 + squash * np.sin(a)[:, None] * u))
    return loft(O, mat)
def ringed(at, axis, R, r, mat, around=16, sides=4):
    d, s, u = axes(axis); A = 2 * np.pi * np.arange(around) / around; a = 2 * np.pi * np.arange(sides) / sides; e = np.cos(A)[:, None] * s + np.sin(A)[:, None] * u; P = np.asarray(at) + (R + r * np.cos(a))[None, :, None] * e[:, None] + (r * np.sin(a))[None, :, None] * d; P = np.concatenate([P, P[:1]]); return loft(P, mat, caps=False)
def block(at, size, mat, top=1., lean=(0, 0)):
    x, y, z = np.asarray(size) / 2; q = np.array([(-x, -y), (x, -y), (x, y), (-x, y)]); return loft([np.c_[q, np.full(4, -z)] + at, np.c_[q * top + lean, np.full(4, z)] + at], mat)
def slab(outline, thick, mat, face=None):
    """Closed plate: outline (n, 3), pushed by the vector thick."""
    P = np.asarray(outline, float); return loft([P, P + thick], lambda i, k: (face or mat) if k < 0 else mat)
def cushion(spine, half, up, puff, deep, pleats=5, roll=1):
    """One seat cushion. spine: middle of the top, back to front. half: half width. Pleats run along it, between two rolls edged with piping; the last `roll` segments are plain leather."""
    c = [(-1, -.55, "l"), (-1, .30, "l"), (-.90, .92, "l"), (-.72, 1.12, "l"), (-.585, .80, "p"), (-.55, .80, "c")]; w = 1.1 / pleats
    for i in range(pleats): c += [(-.55 + w * (i + .5), 1.06, "c")] + ([(-.55 + w * (i + 1), .80, "c")] if i < pleats - 1 else [])
    c += [(.55, .80, "p"), (.585, .80, "l"), (.72, 1.12, "l"), (.90, .92, "l"), (1, .30, "l"), (1, -.55, "l")]; name = dict(l="leather", p="piping", c="cream"); m = len(spine)
    R = [[np.asarray(p) + np.array([0, s * h, 0]) + np.asarray(u) * (z * q if z > 0 else z * d / .55) for s, z, _ in (c if e < m - 1 - roll else [(a_, 1.02 if k_ == "c" else b_, k_) for a_, b_, k_ in c])] for e, (p, h, u, q, d) in enumerate(zip(spine, np.broadcast_to(half, m), up, np.broadcast_to(puff, m), np.broadcast_to(deep, m)))]
    return loft(R, lambda i, k: "leather" if k < 0 or (i >= m - 1 - roll and c[k][2] != "p") else name[c[k][2]])

P = {}      # name: [shapes, parent, origin]
def add(name, shape, on=None, at=None): q = P.setdefault(name, [[], on, at]); q[0].append(shape)
def pair(name, make, on=None, at=None):
    for t, s in (("L", 1), ("R", -1)): add(f"{name}_{t}", make(s), on and on.replace("*", t), at and (at[0], at[1] * s, at[2]))

# ---- floor, sides, roof lining
F_ = [(-.80, .335), (-.76, .325), (-.70, .30), (-.15, .30), (-.10, .37), (.10, .37), (.15, .30), (.70, .30), (.76, .325), (.80, .335), (.78, .27), (-.78, .27)]
add("Carpet", loft([[(x, y * w, z + dz * (z > .28)) for y, z in F_] for x, w, dz in ((.02, .56, 0), (.44, .95, 0), (1.62, 1, 0), (1.90, .985, .19))], "carpet"))
add("Bulkhead", block((1.925, 0, .62), (.03, 1.56, .68), "carpet", top=.86))
pair("Side_box", lambda s: loft([[(x, s * min(a, w), z) for a, z in ((.385, .29), (.385, .775), (.695, .785), (.695, .92), (.715, .92), (.722, .768), (.402, .762), (.402, .29))] for x, w in ((-.30, .47), (-.10, .70), (.30, 9), (.47, 9))], lambda i, k: "cream" if k in (2, 3) else "leather"))      # it lines the wheel arch, the tyre turns under it
for c_, z_, k_ in (((-.335, 0, .435), (.37, .86, .02), 1), ((-.158, 0, .67), (.012, .80, .47), 1)): add("Boot", block(c_, z_, "carpet"))
for s_ in (1, -1): add("Boot", loft([[(x, s_ * y, z) for y, z in ((w, .43), (w, .90), (w + .012, .90), (w + .012, .43))] for x, w in ((-.50, .375), (-.16, .395))], "carpet"))
pair("Splash", lambda s: block((1.955, s * .64, .48), (.02, .34, .56), "rubber"))      # closes the wheel arch towards the cabin
add("Parcel_shelf", loft([[(x, y * w, z) for y, z in ((-1, .935), (1, .935), (1, .905), (-1, .905))] for x, w in ((-.365, .36), (-.27, .56), (-.10, .69))], "carpet"))
add("Headliner", loft([[(x, y * w, z - dz) for y, dz in ((-1, .040), (-.6, .005), (0, 0), (.6, .005), (1, .040), (0, -.012))] for x, w, z in ((-.235, .44, 1.405), (.05, .565, 1.432), (.80, .60, 1.436), (1.25, .54, 1.412), (1.35, .44, 1.392))], "lining"))
pair("Sun_visor", lambda s: slab([(1.245, s * .10, 1.385), (1.245, s * .44, 1.365), (1.115, s * .44, 1.385), (1.115, s * .10, 1.405)], (0, 0, -.016), "lining"), at=(1.245, .27, 1.375))
add("Rear_mirror", loft([[(1.385 + dx, y, 1.305 + z) for y, z in ((-.105, -.022), (.105, -.022), (.115, 0), (.105, .024), (-.105, .024), (-.115, 0))] for dx in (0, .022)], lambda i, k: "disc" if k < 0 else "pad")); add("Rear_mirror", rod([(1.40, 0, 1.32), (1.40, 0, 1.385)], .008, "pad", 4))

for t, s in (("L", 1), ("R", -1)):      # what the door closes on: sill with its chrome plate, front post, middle post
    n = f"Door_frame_{t}"; add(n, block((1.24, s * .74, .252), (1.36, .15, .040), "bay")); add(n, block((1.24, s * .738, .275), (1.02, .055, .006), "chrome")); [add(n, loft([[(x + a, s * y, z) for a, y in ((-.022, .66), (.022, .66), (.022, w), (-.022, w))] for z, w in ((.27, .79), (.72, .785), (.92, .70))], "bay")) for x in (1.905, .578)]

# ---- seats. The back tips forward to let people in behind: two parts
Yd = SEAT_Y * DRIVE
def seat(s):
    y = s * SEAT_Y; q = cushion([(.74, y, .47), (1.12, y, .50), (1.215, y, .485), (1.235, y, .425)], [.225, .232, .228, .215], [(0, 0, 1), (0, 0, 1), (.55, 0, .83), (.98, 0, .2)], .055, [.12, .12, .15, .06]); return q
pair("Seat", seat, at=(.98, SEAT_Y, .30)); pair("Seat", lambda s: block((.98, s * SEAT_Y, .325), (.40, .34, .06), "pad", top=1.08), at=(.98, SEAT_Y, .30))
n_ = lambda a: (math.cos(math.radians(a)), 0, math.sin(math.radians(a)))
pair("Seat_back", lambda s: cushion([(.745, s * SEAT_Y, .50), (.665, s * SEAT_Y, .80), (.615, s * SEAT_Y, .985), (.592, s * SEAT_Y, 1.03)], [.222, .218, .185, .150], [n_(12), n_(14), n_(24), n_(72)], [.055, .055, .045, .02], [.085, .075, .06, .03]), "Seat_*", (.735, SEAT_Y, .49))
pair("Seat_back", lambda s: loft([[(x + c * math.sin(a) * .036 + .0, s * SEAT_Y + w * math.cos(a), z + .0 * a) for a in np.pi * np.arange(8) / 4] for x, w, z, c in ((.590, .100, 1.075, .9), (.575, .125, 1.12, 1.1), (.560, .115, 1.185, 1.), (.555, .075, 1.205, .5))], "leather"), "Seat_*")
pair("Seat_back", lambda s: rod([(.592, s * SEAT_Y - .055, 1.02), (.585, s * SEAT_Y - .055, 1.09)], .006, "chrome", 3)); pair("Seat_back", lambda s: rod([(.592, s * SEAT_Y + .055, 1.02), (.585, s * SEAT_Y + .055, 1.09)], .006, "chrome", 3))
add("Rear_seat", cushion([(.02, 0, .47), (.36, 0, .50), (.445, 0, .485), (.465, 0, .40)], .38, [(0, 0, 1), (0, 0, 1), (.55, 0, .83), (.98, 0, .2)], .05, [.17, .19, .19, .08], pleats=6))
add("Rear_seat", cushion([(.025, 0, .50), (-.05, 0, .78), (-.09, 0, .90), (-.115, 0, .932)], [.38, .40, .40, .38], [n_(10), n_(12), n_(25), n_(75)], [.05, .05, .04, .012], [.10, .09, .06, .02], pleats=6))
pair("Belt", lambda s: rod([(.575, s * .655, 1.14), (.585, s * .672, .80), (.62, s * .700, .34)], .022, "pad", 4, .16)); pair("Belt", lambda s: block((.578, s * .650, 1.14), (.035, .02, .05), "pad"))
pair("Belt_buckle", lambda s: block((.80, s * .095, .455), (.03, .022, .15), "pad", top=.8)); pair("Belt_buckle", lambda s: block((.80, s * .095, .535), (.026, .019, .012), "red"))

# ---- dash: a black pad under the glass, a painted face, an open shelf with a rolled edge
D_ = [(1.875, .925, "pad"), (1.66, .950, "pad"), (1.605, .938, "pad"), (1.592, .912, "pad"), (1.625, .895, "paint"), (1.655, .790, "pad"), (1.605, .782, "leather"), (1.595, .750, "leather"), (1.625, .730, "pad"), (1.89, .720, "pad")]
add("Dash", loft([[(x - (e if i == 0 else .035 * (e > 0)), y, z) for i, (x, z, _) in enumerate(D_)] for y, e in ((-.655, .115), (-.33, 0), (.33, 0), (.655, .115))], lambda i, k: "pad" if k < 0 else D_[k][2]))
C_, A_ = np.array([1.565, 0, .868]), np.array([-.97, 0, .24]); A_ /= np.linalg.norm(A_); Y_, U_ = np.array([0, 1., 0]), np.cross(A_, [0, 1., 0]); U_ *= np.sign(U_[2])
add("Clock", lathe(C_, A_, [(-.09, .085), (-.005, .108), (.012, .108), (.014, .094), (.004, .092), (.004, 0)], ["pad", "chrome", "chrome", "pad", "dial"], 14), "Dash")
def tick(c, r0, r1, w, a, n=(A_, Y_, U_), mat="pad"): t = math.radians(a); e = -math.sin(t) * n[1] + math.cos(t) * n[2]; f = np.cross(e, n[0]); q = [c + e * r0 - f * w, c + e * r0 + f * w, c + e * r1 + f * w, c + e * r1 - f * w]; return (np.array(q), [(0, 1, 2), (0, 2, 3)], [mat] * 2)
def face_to(shape, d): V, F, M = shape; g = np.cross(V[1] - V[0], V[2] - V[0]) @ d; return (V, F if g > 0 else [f[::-1] for f in F], M)
for a in np.linspace(-120, 120, 9): add("Clock", face_to(tick(C_ + A_ * .0055, .066, .084, .0035, a), A_), "Dash")
def needle(c, n, l, w): e = n[2]; f = np.cross(e, n[0]); q = np.array([c - e * l * .22 - f * w, c - e * l * .22 + f * w, c + e * l]); return loft([q, q + n[0] * .003], "red")
def turned(shape, c, d, a):
    d = d / np.linalg.norm(d); a = math.radians(a); K = np.array([[0, -d[2], d[1]], [d[2], 0, -d[0]], [-d[1], d[0], 0]]); R = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K; return ((shape[0] - c) @ R.T + c, *shape[1:])
add("Clock_needle", turned(needle(C_ + A_ * .0075, (A_, Y_, U_), .072, .005), C_, A_, 120), "Clock", tuple(C_ + A_ * .008)); add("Clock_needle", lathe(C_ + A_ * .006, A_, [(0, .010), (.006, .008), (.006, 0)], "pad", 6), "Clock")
for i, y in enumerate((-.062, -.031, 0, .031, .062)): add("Switches", rod([(1.598, y, .766), (1.572, y, .772 + .004 * (i % 2))], [.0035, .0065], "chrome", 3), "Dash")
add("Switches", block((1.592, 0, .766), (.006, .17, .030), "disc"), "Dash")
pair("Vent", lambda s: lathe((1.603, s * .50, .845), (-1, 0, .28), [(-.03, .046), (.012, .048), (.006, .036), (.004, 0)], ["chrome", "chrome", "pad"], 9), "Dash"); pair("Vent", lambda s: block((1.594, s * .50, .846), (.004, .066, .006), "chrome"), "Dash")
add("Glove_box", slab([(1.6175, -DRIVE * a, z) for a, z in ((.17, .885), (.43, .885), (.43, .800), (.17, .800))], (.012, 0, 0), "paint"), "Dash"); 
P["Glove_box"][0][0][0][:, 0] += np.interp(P["Glove_box"][0][0][0][:, 2], [.79, .895], [.032, 0]); add("Glove_box", block((1.622, -DRIVE * .30, .872), (.012, .05, .010), "chrome"), "Dash")

# ---- steering: column fixed, wheel turns on it
W_, X_ = np.array([1.315, Yd, .800]), np.array([-.90, 0, .43]); X_ /= np.linalg.norm(X_); d, s, u = axes(X_); u = u if u[2] > 0 else -u
add("Steering_wheel", ringed(W_, X_, .178, .0125, "rubber"), "Steering_column", tuple(W_))
for a in (90, 210, 330):
    t = math.radians(a); e = math.cos(t) * Y_ + math.sin(t) * u; f = np.cross(e, X_); add("Steering_wheel", loft([[W_ + X_ * (h + k) + e * r + f * w * j for j, k in ((-1, 0), (1, 0), (1, .004), (-1, .004))] for r, w, h in ((.030, .020, -.020), (.172, .011, -.002))], "chrome"), "Steering_column")
add("Steering_wheel", lathe(W_, X_, [(-.045, .030), (-.020, .043), (-.004, .043), (.004, .030), (.004, 0)], ["pad", "pad", "chrome", "paint"], 10), "Steering_column")
add("Steering_column", rod([W_ - X_ * .045, W_ - X_ * .20, (1.70, Yd, .62)], [.030, .032, .026], "pad", 7), "Dash")
for q, m in ((1, .17), (-1, .15)): add("Steering_column", rod([W_ - X_ * .075, W_ - X_ * .070 + Y_ * q * m], [.007, .005], "rubber", 4), "Dash")
T_ = W_ - X_ * .10 + u * .078; B_ = X_ * .9 + u * .25; B_ /= np.linalg.norm(B_); uB = u - (u @ B_) * B_; uB /= np.linalg.norm(uB)
add("Rev_counter", lathe(T_, B_, [(-.05, .030), (.0, .052), (.008, .052), (.008, .044), (.002, .043), (.002, 0)], ["pad", "chrome", "chrome", "pad", "dial"], 10), "Steering_column")
for a in np.linspace(-120, 120, 6): add("Rev_counter", face_to(tick(T_ + B_ * .0032, .029, .039, .002, a, (B_, Y_, uB)), B_), "Steering_column")
add("Rev_needle", turned(needle(T_ + B_ * .004, (B_, Y_, uB), .035, .003), T_, B_, 120), "Rev_counter", tuple(T_ + B_ * .005))

# ---- pedals, levers
for n, y, w in (("clutch", .10, .030), ("brake", .0, .034), ("throttle", -.10, .022)):
    y = Yd + y; add(f"Pedal_{n}", rod([(1.73, y, .66), (1.695, y, .50), (1.665, y, .455)], .007, "iron", 4), "Bulkhead", (1.735, y, .665)); q = np.array([1.655, y, .445]); e = np.array([.45, 0, .89]); f = np.array([-.89, 0, .45]); h = .036 if n != "throttle" else .055
    add(f"Pedal_{n}", loft([[q + Y_ * a * w + e * b * h + f * k for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k in (-.006, .008)], "rubber"), "Bulkhead")
add("Pedal_box", block((1.755, Yd, .675), (.07, .26, .06), "pad"), "Bulkhead")
add("Gear_lever", lathe((1.30, 0, .365), (-.05, 0, 1), [(0, .060), (.035, .046), (.075, .016), (.085, 0)], "rubber", 7), "Carpet", (1.30, 0, .37)); add("Gear_lever", rod([(1.297, 0, .43), (1.275, 0, .60)], .007, "chrome", 3), "Carpet"); add("Gear_lever", lathe((1.275, 0, .592), (-.1, 0, 1), [(0, .010), (.014, .024), (.034, .020), (.044, 0)], "rubber", 6), "Carpet")
add("Handbrake", rod([(.80, 0, .385), (.93, 0, .425), (1.02, 0, .452)], [.013, .012, .016], "rubber", 5), "Carpet", (.79, 0, .385)); add("Handbrake", rod([(1.02, 0, .452), (1.034, 0, .456)], .008, "chrome", 5), "Carpet"); add("Handbrake_base", block((.80, 0, .375), (.12, .06, .03), "pad"), "Carpet")

# ---- doors: panel, armrest, pull, winder, pocket
def card(s):
    o = [(.665, .335), (.665, .915), (1.60, .915), (1.76, .86), (1.79, .70), (1.79, .335)]; y0, y1 = .665, .683; f = lambda z: "x"
    lo, hi = slab([(x, s * y0, min(z, .60)) for x, z in o[:1]] + [(.665, s * y0, .60), (1.79, s * y0, .60), (1.79, s * y0, .335)], (0, s * (y1 - y0), 0), "leather"), slab([(.665, s * y0, .60), (.665, s * y0, .915), (1.60, s * y0, .915), (1.76, s * y0, .86), (1.79, s * y0, .70), (1.79, s * y0, .60)], (0, s * (y1 - y0), 0), "leather", "cream"); return lo, hi
for t, s in (("L", 1), ("R", -1)):
    n = f"Door_card_{t}"; [add(n, q, f"Door_{t}") for q in card(s)]; add(n, block((1.2275, s * .6625, .60), (1.125, .008, .014), "chrome"))
    add(n, loft([[(x, s * (.665 - w * a), z + h * b) for a, b in ((0, -.75), (.75, -.6), (1, .1), (.85, .5), (0, .5))] for x, w, h, z in ((.80, .02, .03, .665), (.86, .055, .05, .665), (1.18, .055, .05, .675), (1.28, .03, .03, .69))], "leather"))
    add(n, loft([[(x, s * (.665 - w * a), z) for a, z in ((0, .36), (1, .37), (1.25, .50), (0, .50))] for x, w in ((.98, .035), (1.70, .035))], "leather")); add(n, rod([(1.36, s * .662, .775), (1.37, s * .642, .775), (1.47, s * .642, .775), (1.48, s * .662, .775)], .007, "chrome", 4))
    c = (1.50, s * .655, .665); add(f"Winder_{t}", lathe((1.50, s * .665, .665), (0, -s, 0), [(0, .017), (.016, .013)], "chrome", 6), n, c); add(f"Winder_{t}", rod([(1.50, s * .651, .665), (1.44, s * .645, .625)], [.007, .005], "chrome", 3), n); add(f"Winder_{t}", rod([(1.44, s * .649, .625), (1.44, s * .622, .625)], [.007, .009], "rubber", 4), n)

# ---- under the bonnet
S_ = [(-1, .800), (-.56, .768), (-.50, .31), (.50, .31), (.56, .768), (1, .800), (1, .775), (.60, .745), (.54, .285), (-.54, .285), (-.60, .745), (-1, .775)]
add("Engine_bay", loft([[(x, y * w, z - .02 * (z > .7) * k) for y, z in S_] for x, w, k in ((1.955, .665, -1), (2.40, .60, 0), (2.70, .55, 1), (2.93, .47, 3))], "bay")); add("Engine_bay", block((1.965, 0, .575), (.03, 1.10, .56), "bay", top=1.05)); add("Engine_bay", block((2.925, 0, .50), (.02, .62, .40), "bay"))
E_ = lambda x, y, z: (2.36 + x, y, z)
add("Engine", loft([[(2.36 + x * w, y * w, z) for x, y in ((-.115, -.25), (.115, -.25), (.135, -.20), (.135, .20), (.115, .25), (-.115, .25))] for z, w in ((.34, .80), (.44, 1), (.58, 1), (.60, .92), (.675, .90))], "iron"), "Engine_bay")
add("Engine", loft([[(2.385 + x, y * w, z) for x, z in ((-.062, .675), (-.062, .725), (-.035, .752), (.035, .752), (.062, .725), (.062, .675))] for y, w in ((-.21, 1), (.21, 1))], "cover"), "Engine_bay")
for y in (-.10, .10): add("Engine", lathe((2.385, y, .750), (0, 0, 1), [(0, .013), (.010, .013), (.014, 0)], "chrome", 6), "Engine_bay")
add("Engine", lathe((2.385, -.165, .750), (0, 0, 1), [(0, .022), (.012, .024), (.015, 0)], "rubber", 7), "Engine_bay")
add("Air_filter", lathe((2.215, .02, .700), (0, 0, 1), [(-.03, .040), (-.03, .118), (.030, .118), (.040, .110), (.042, 0)], ["pad", "pad", "chrome", "chrome"], 11), "Engine"); add("Air_filter", rod([(2.215, .02, .74), (2.215, .02, .757)], [.012, .010], "disc", 6), "Engine"); add("Air_filter", rod([(2.24, -.09, .70), (2.33, -.20, .69), (2.45, -.235, .67)], [.026, .022, .020], "pad", 5), "Engine")
add("Engine", block((2.215, .02, .625), (.10, .14, .09), "disc"), "Engine_bay")
for i, y in enumerate((-.15, .05, .15)): add("Engine", rod([(2.49, y, .610), (2.53, y * .7, .665), (2.525, .02 + y * .2, .690)], .007, "rubber", 3), "Engine_bay")
add("Engine", lathe((2.515, .02, .64), (.2, 0, 1), [(0, .036), (.045, .034), (.062, 0)], "copper", 8), "Engine_bay")
add("Radiator", block((2.80, .03, .555), (.05, .44, .36), "iron"), "Engine_bay"); add("Radiator", block((2.80, .03, .752), (.056, .46, .04), "disc"), "Engine_bay"); add("Radiator", lathe((2.80, .17, .770), (0, 0, 1), [(0, .024), (.014, .024), (.018, 0)], "chrome", 8), "Engine_bay")
add("Fan", lathe((2.735, .03, .555), (-1, 0, 0), [(0, .034), (.035, .030), (.042, 0)], "pad", 8), "Radiator", (2.715, .03, .555))
for a in np.arange(4) * 90: t = math.radians(a); e = np.array([0, math.cos(t), math.sin(t)]); f = np.array([0, -math.sin(t), math.cos(t)]); q = np.array([2.715, .03, .555]); add("Fan", loft([[q + e * r + f * w * j + np.array([.012 * j + k, 0, 0]) for j, k in ((-1, 0), (1, 0), (1, .004), (-1, .004))] for r, w in ((.028, .018), (.145, .036))], "pad"), "Radiator")
add("Radiator", rod([(2.79, .19, .72), (2.68, .24, .73), (2.56, .22, .70), (2.45, .20, .66)], .018, "rubber", 6), "Engine_bay")
add("Battery", block((2.12, -.215, .60), (.15, .17, .19), "pad"), "Engine_bay"); add("Battery", block((2.12, -.215, .705), (.155, .175, .025), "iron"), "Engine_bay"); add("Battery", rod([(2.16, -.27, .71), (2.16, -.27, .738)], [.014, .012], "red", 6), "Engine_bay"); add("Battery", rod([(2.16, -.16, .71), (2.16, -.16, .738)], [.014, .012], "disc", 6), "Engine_bay")
add("Washer_bottle", block((2.12, .235, .61), (.13, .13, .20), "milk", top=.9), "Engine_bay"); add("Washer_bottle", lathe((2.12, .235, .705), (0, 0, 1), [(0, .026), (.022, .026), (.024, 0)], "cover", 8), "Engine_bay")
pair("Strut_top", lambda s: lathe((2.36, s * .46, .762), (0, 0, 1), [(0, .070), (.014, .060), (.018, .022), (.032, .020), (.034, 0)], ["disc", "disc", "iron", "iron"], 7), "Engine_bay")

# ---- into the car. The black tub closed the empty shell: the real floor, walls and bay take its place
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=GLB); bpy.context.view_layer.update(); O = bpy.data.objects
for o in list(O["Tub"].children): w = o.matrix_world.copy(); o.parent = None; o.matrix_world = w; made_on = O["Body"]; bpy.context.view_layer.update(); o.parent = made_on; o.matrix_parent_inverse = made_on.matrix_world.inverted()
bpy.data.objects.remove(O["Tub"]); bpy.context.view_layer.update()
def material(n):
    if n in COL or n not in bpy.data.materials:
        r, g, b, q = COL[n]; m = bpy.data.materials.get(n) or bpy.data.materials.new(n); m.use_nodes = True; s = m.node_tree.nodes["Principled BSDF"]; s.inputs["Base Color"].default_value = (r, g, b, 1); s.inputs["Roughness"].default_value = q; s.inputs["Metallic"].default_value = 0; return m
    return bpy.data.materials[n]
made, count = {}, 0
for n, (shapes, on, at) in P.items():
    V, F, M = [], [], []
    for v, f, m in shapes: b = len(V); V += np.asarray(v).tolist(); F += [tuple(i + b for i in t) for t in f]; M += m
    me = bpy.data.meshes.new(n); me.from_pydata(V, [], F); names = list(dict.fromkeys(M)); [me.materials.append(material(q)) for q in names]; me.polygons.foreach_set("material_index", [names.index(q) for q in M]); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=2e-4); bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges)
    thin = [f for f in bm.faces if all(e.is_boundary for e in f.edges if len(e.link_faces) < 2) and any(len(e.link_faces) < 2 for e in f.edges)]; whole = [f for f in bm.faces if f not in set(thin)]; bmesh.ops.recalc_face_normals(bm, faces=whole); bmesh.ops.triangulate(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(38)); o = bpy.data.objects.new(n, me); bpy.context.scene.collection.objects.link(o); c = Vector(at) if at else sum((Vector(b) for b in o.bound_box), Vector()) / 8; me.transform(__import__("mathutils").Matrix.Translation(-c)); o.location = c; made[n] = on; count += len(me.polygons)
bpy.context.view_layer.update()

# the rail and the rubber under the door window belong to the door: cut out of the cabin, both sides of the cut closed
def cut_out(src, new, on, s, x0, x1, z1):
    o = O[src]; keep = o.matrix_world.copy(); a = o.data.copy(); W = [((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (-1, 0, 0)), ((0, 0, z1), (0, 0, -1)), ((0, s * .3, 0), (0, s, 0))]
    def inside(c): return all((c - Vector(p)).dot(Vector(d)) > 0 for p, d in W)
    out = []
    for want in (True, False):
        bm = bmesh.new(); bm.from_mesh(a); bm.transform(keep)
        for p, d in W[:2]:
            near = [f for f in bm.faces if s * f.calc_center_median().y > .3 and max(v.co.x for v in f.verts) > x0 and min(v.co.x for v in f.verts) < x1 and min(v.co.z for v in f.verts) < z1]; g = {*near, *(e for f in near for e in f.edges), *(v for f in near for v in f.verts)}; bmesh.ops.bisect_plane(bm, geom=list(g), plane_co=p, plane_no=d, dist=1e-5)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if inside(f.calc_center_median()) != want], context="FACES")
        for p, d in W[:2]:      # each end closed on its own middle
            E = [e for e in bm.edges if e.is_boundary and all(abs((v.co - Vector(p)).dot(Vector(d))) < 2e-4 and s * v.co.y > .3 for v in e.verts)]      # this side only: both together made one blade across the cabin
            if E: c = bm.verts.new(sum((v.co for e in E for v in e.verts), Vector()) / (2 * len(E))); [bm.faces.new((*(e.link_loops[0].link_loop_next.vert, e.link_loops[0].vert), c)).__setattr__("material_index", e.link_faces[0].material_index) for e in E]
        bmesh.ops.triangulate(bm, faces=bm.faces); out.append(bm)
    n = bpy.data.meshes.new(new); [n.materials.append(m) for m in a.materials]; out[0].to_mesh(n); q = bpy.data.objects.new(new, n); bpy.context.scene.collection.objects.link(q); made[new] = on; out[1].transform(keep.inverted()); out[1].to_mesh(o.data); print("CUT", new, len(n.polygons), "left", len(o.data.polygons)); [b.free() for b in out]
for t, s in (("L", 1), ("R", -1)): cut_out("Cabin", f"Door_rail_{t}", f"Door_{t}", s, .632, 1.63, .985); cut_out(f"Strip_{t}", f"Door_strip_{t}", f"Door_{t}", s, .632, 1.63, .985)

# the seal was one black shell behind every window, it hid the cabin: a thin gasket around each glass takes its place. Under a door window there is none, the door goes away with that side
V_, T_all = [], []
def gasket(n, skip=None, wide=.016, over=.012, tol=.008):
    o = O[n]; bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4); bm.normal_update(); C = Vector((.75, 0, 1.12)); out = {f for f in bm.faces if (f.calc_center_median() - C).normalized().dot(f.normal) > .25}
    nxt = {}
    for f in out:
        for l in f.loops:
            if not any(g in out for g in l.edge.link_faces if g is not f): nxt.setdefault(l.vert, []).append(l.link_loop_next.vert)
    best = []
    for v in nxt:      # the longest way round: a pinched corner gives small loops too
        for w in nxt[v]:
            L, a = [v], w
            while a in nxt and a not in L: L.append(a); a = nxt[a][-1]
            if a in L and len(L) - L.index(a) > len(best): best = L[L.index(a):]
    L, a = best, best[0]
    L = [q.co.copy() for q in L[L.index(a) if a in L else 0:]]; N = sum((f.normal * f.calc_area() for f in out), Vector()).normalized(); again = True
    while again and len(L) > 6:      # a point on the line of its neighbours says nothing
        e = [((L[i] - L[i - 1]) - (d := (L[(i + 1) % len(L)] - L[i - 1]).normalized()) * (L[i] - L[i - 1]).dot(d)).length for i in range(len(L))]; i = min(range(len(L)), key=e.__getitem__); again = e[i] < tol
        if again: L.pop(i)
    m = len(L); R = []
    for i in range(m): a, b = (L[i] - L[i - 1]).normalized(), (L[(i + 1) % m] - L[i]).normalized(); x, y = a.cross(N), b.cross(N); d = (x + y).normalized(); d /= max(d.dot(x), .5); R.append((L[i] + d * wide - N * .011, L[i] - d * over - N * .011))
    for i in range(m):
        j = (i + 1) % m
        if skip and L[i].z < skip and L[j].z < skip: continue
        k = len(V_); V_.extend([*R[i], *R[j]]); T_all.extend([(k, k + 2, k + 3), (k, k + 3, k + 1), (k, k + 3, k + 2), (k, k + 1, k + 3)])
    bm.free(); return m
print("GASKETS", [gasket(n, .99 if "door" in n else None) for n in ("Glass_door_L", "Glass_door_R", "Glass_quarter_L", "Glass_quarter_R", "Glass_front", "Glass_rear")], len(T_all))
bpy.data.objects.remove(O["Seal"]); me = bpy.data.meshes.new("Seal"); me.from_pydata([tuple(v) for v in V_], [], T_all); me.materials.append(bpy.data.materials["black"]); o = bpy.data.objects.new("Seal", me); bpy.context.scene.collection.objects.link(o); made["Seal"] = "Cabin"

for n in ("Fog_lamp_L", "Fog_lamp_ring_L"): O[n].matrix_world.translation += Vector((.024, .012, 0))      # it was buried in the bumper on the side the picture hides

# tinted glass: one sees in from close by, the picture hardly changes
for n in ("glass", "screen"): m = bpy.data.materials[n]; s = m.node_tree.nodes["Principled BSDF"]; s.inputs["Alpha"].default_value = .80; m.surface_render_method = "BLENDED"; m.use_backface_culling = False
for n, on in made.items(): o, p = O[n], O[on or "Body"]; w = o.matrix_world.copy(); o.parent = p; o.matrix_parent_inverse = p.matrix_world.inverted(); 
bpy.context.view_layer.update(); total = sum(len(p.vertices) - 2 for o in O if o.type == "MESH" for p in o.data.polygons); print("INSIDE", count, "triangles, whole car", total)
bpy.ops.object.select_all(action="SELECT"); bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", export_animations=False, use_selection=True)
