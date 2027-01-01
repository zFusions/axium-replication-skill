"""Ship cannon on a wooden carriage. X forward (muzzle), Y away from the near cheek, Z up, ground at 0.
Sizes come from fit.py (camera, wheels, balls, steps, axles) and unroll.py (rings, joints, bolts, cracks): 1 unit is about 0.7 of a wheel."""
from kit import *
use("camera.json", image="06-canon.png"); DETAIL.update(off=.85, bevel=7)      # whole model under 20,000 triangles
# ---- sizes
F, C1, T = 1.378, 1.346, .325                # front of the cheeks, half width outside at the top front, thickness
Z0, ZF, Z1 = .806, .775, 2.87                # bottom of the cheeks behind and in front, top
LEAN, TAPER = .0308, -.0194                  # the cheeks open towards the ground, and close a little towards the back
XF, XR, R, W0, W1 = .322, -3.974, .695, 1.579, 1.914      # axles, wheels
AE, RA = 2.195, .209                         # round end of the axles
AZ, TILT = 2.8242, .0125                     # axis of the barrel at x = 0, slope
XT, BZ0, BZ1 = .643, .448, .915              # front of the planks and of the beams, bottom and top of the beams
BALL = .3338
D_ = np.array([1, 0, TILT]); D_ = D_ / np.linalg.norm(D_)
axis_at = lambda x: np.array([x, 0, AZ + TILT * x])

IR = (.22, .19, .17)
MATERIALS.update(
    black=dict(base=(.16, .18, .20), metallic=1, roughness=.4, tex="tex/black", tile=(10.6, 1), around=((0, 0, AZ), tuple(D_))),
    rust=dict(base=(.12, .07, .05), metallic=1, roughness=.75, tex="tex/rust", tile=(1.6, 1), around=((0, 0, AZ), tuple(D_))),
    muzzle=dict(base=IR, metallic=1, roughness=.42, tex="tex/face", tile=(1.6, 1), around=((0, 0, AZ), tuple(D_))),
    bore=dict(base=(.12, .09, .078), metallic=.8, roughness=.6, tex="tex/rust", tile=(1.6, 1), around=((0, 0, AZ), tuple(D_))),
    iron=dict(base=IR, metallic=1, roughness=.45, tex="tex/iron", tile=(1.6, 1.6)),
    fit=dict(base=(.10, .09, .085), metallic=1, roughness=.45, tex="tex/fit", tile=(1.6, 1.6)),
    axle=dict(base=(.16, .095, .055), roughness=.7, tex="tex/axle", tile=(6.4, 3.2), origin=(0, -3.2, 0), grain=(0, 1, 0)),
    tyreF=dict(base=(.25, .21, .19), metallic=1, roughness=.45, tex="tex/tyre", tile=(1.6, 1), around=((XF, 0, R), (0, 1, 0))),
    tyreR=dict(base=(.25, .21, .19), metallic=1, roughness=.45, tex="tex/tyre", tile=(1.6, 1), around=((XR, 0, R), (0, 1, 0))),
    cap=dict(base=(.12, .10, .09), metallic=1, roughness=.4, tex="tex/cap", tile=(3.2, 1.6), origin=(-1.6, 0, 0), grain=(1, 0, 0)),
    bed=dict(base=(.07, .042, .025), roughness=.8, tex="tex/bed", tile=(6.4, 3.2), origin=(-4.8, -1.6, 0), grain=(1, 0, 0)),
    ball=dict(base=IR, metallic=1, roughness=.45, tex="tex/ball", tile=(1.6, 1.6)),
    side=dict(base=(.10, .08, .065), roughness=.6, tex="tex/side", tile=(6.4, 3.2), origin=(-4.8, 0, 0), grain=(1, 0, 0)),
    top=dict(base=(.12, .08, .05), roughness=.7, tex="tex/top", tile=(6.4, 3.2), origin=(-4.8, -1.6, 0), grain=(1, 0, 0)),
    end=dict(base=(.30, .20, .12), roughness=.7, tex="tex/end", tile=(3.2, 3.2), origin=(0, -1.6, 0), grain=(0, 1, 0)),
    cross=dict(base=(.13, .08, .05), roughness=.65, tex="tex/cross", tile=(6.4, 3.2), origin=(0, -3.2, 0), grain=(0, 1, 0)),
    inner=dict(base=(.13, .08, .05), roughness=.65, tex="tex/cross", tile=(6.4, 3.2), origin=(-4.8, 0, -3.2), grain=(0, 0, 1)),
    strap=dict(base=(.12, .08, .06), metallic=.5, roughness=.5, tex="tex/strap", tile=(1.6, 1.6)),
    disc=dict(base=(.14, .12, .10), roughness=.6, tex="tex/disc", tile=(1.6, 6.4), origin=(XF - 1.6, 0, 0), grain=(0, 0, 1)))

# ---- both cheeks are the same one mirrored; what sits on them follows their lean
def lean(s): V = np.array(s[0], float)[:, :3]; V[:, 1] -= LEAN * (Z1 - V[:, 2]) + TAPER * (F - V[:, 0]); return (V, *s[1:])
def mir(s): V = np.array(s[0], float); V[:, 1] *= -1; return (V, *s[1:])
SKEW = lambda V: np.clip((1.267 - V[:, 0]) * .1, 0, .1)      # the far strap is not square to its cheek on the picture
def far(s, d=None): V, *q = mir(s); V[:, 1] -= SKEW(V) if d is None else d; return (V, *q)
SIDES = (("_R", lambda s: s), ("_L", mir))
def two(name, shape, into=None, straight=False, **k):
    for m, f in SIDES: add(name + m, *f(shape if straight else lean(shape)), into=into and into + m, **k)
def near(u, v, off=0.):
    """The pixel on a plane `off` in front of the near cheek, before its lean."""
    e, d = C["eye"], ray(u, v); f = lambda p: p[1] + C1 + LEAN * (Z1 - p[2]) + TAPER * (F - p[0]) + off; a = f(e); p = e - d * a / (f(e + d) - a); return np.array([p[0], -C1 - off, p[2]])
def dome(at, axis, r, h, n=None): return turned(np.asarray(at, float), axis, [(-.01, r), (h * .30, r), (h * .62, r * .82), (h * .88, r * .5), (h, r * .15)], "fit", n)
def wire(P, r, sides=None, closed=False, mat="fit"):
    P = np.asarray(P, float); n = len(P); sides = sides or max(5, sides_for(P[0], np.max(r)))
    if closed:
        V, Fc = [], []; t = np.roll(P, -1, 0) - np.roll(P, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True); m = np.linalg.svd(P - P.mean(0))[2][2]
        for p, d in zip(P, t): e = np.cross(d, m); V += [p + r * (math.cos(a) * m + math.sin(a) * e) for a in 2 * np.pi * np.arange(sides) / sides]
        for i in range(n):
            for k in range(sides): a, b, c, d = i * sides + k, i * sides + (k + 1) % sides, (i + 1) % n * sides + (k + 1) % sides, (i + 1) % n * sides + k; Fc += [(a, b, c), (a, c, d)]
        return np.array(V), Fc, mat, None
    r = np.broadcast_to(r, n); return skin([p + q * np.array([s * math.cos(a) + u * math.sin(a) for a in 2 * np.pi * np.arange(sides) / sides]) for p, q, (_, s, u) in zip(P, r, frames(P, lambda p: np.array([.3, .5, .81])))], mat)
def bar(P, x0, r, lean_=True, zoom=(1, 0, 0), rings=2):
    """Wire whose middle line was traced on an enlarged crop: (X, Y) / zoom[0] + corner, on the plane x = x0."""
    L = []
    for u, v in P:
        p = facing(u / zoom[0] + zoom[1], v / zoom[0] + zoom[2], "x", x0)
        if lean_: p[1] += LEAN * (Z1 - p[2]) + TAPER * (F - p[0])
        L.append(p)
    L = np.array(L); q = [L[0]]
    for i in range(len(L) - 1):      # Catmull-Rom: no corner at the traced points
        a, b, c, d = L[max(i - 1, 0)], L[i], L[i + 1], L[min(i + 2, len(L) - 1)]
        for t in np.arange(1, rings + 1) / rings: q.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return wire(q, r)
def oval3(c, u, v, a, b, off=.4): n = sides_for(c, max(a, b), off); u, v = [np.asarray(q, float) / np.linalg.norm(q) for q in (u, v)]; return [np.asarray(c, float) + a * math.cos(k) * u + b * math.sin(k) * v for k in 2 * np.pi * np.arange(n) / n]

# ---- body: planks between the cheeks, bed behind them, wedge under the breech
IN = C1 - T
def wall_edge(x): return IN + LEAN * 1.3 + TAPER * (F - x) + .03
cut = [(-1.1, 2.481), (-.735, 2.478), (-.700, 2.463), (-.652, 2.411), (-.601, 2.361), (-.527, 2.310), (-.453, 2.273), (-.364, 2.235), (-.230, 2.184), (-.10, 2.160)]; arc = cut + [(-y, z) for y, z in cut[::-1]]      # read on the picture, a little lower than the barrel
add("Body", *prism([(XT, y, z) for y, z in [(1.1, .99), *arc[::-1], (-1.1, .99)]], (-.95, 0, 0), "cross"), bevel=.018)
for q in (-1, 1): add("Bed", *box((-.40, q * .72, 2.22), (1.30, .60, .16), "top"), into="Body", bevel=.015)
add("Bed", *box((-2.05, 0, 1.42), (4.6, 2.04, .16), "bed"), into="Body", bevel=.015)
add("Bed", *box((-4.42, 0, 1.28), (.22, 2.0, .70), "cross"))
add("Wedge", *prism([(-4.30, -.28, 1.50), (-2.2, -.28, 1.50), (-2.2, -.28, 1.80), (-4.30, -.28, 2.06)], (0, .56, 0), "top"), into="Body", bevel=.02)
add("Wedge", *turned((-4.27, 0, 1.76), (-1, 0, 0), [(0, .05), (.10, .05), (.16, .10), (.26, .12), (.36, .09), (.40, .03)], "top"))
def strap(q):
    """Hammered by hand: the long sides wave by a pixel."""
    L = []; r = np.random.default_rng(3)
    for a, b in zip(q, q[1:] + q[:1]):
        a, b = np.array(a), np.array(b); n = max(1, round(np.linalg.norm(b - a) / .14)); L += [a + (b - a) * k / n + (r.uniform(-.007, .007, 2) if k else 0) for k in range(n)]
    return prism([(XT + .042, y, z) for y, z in L], (-.065, 0, 0), "strap")
add("Strap1", *strap([(-.94, 2.33), (-.93, 2.342), (-.73, 2.342), (-.712, 2.318), (-.452, 1.218), (-.467, 1.196), (-.652, 1.166), (-.677, 1.188)]), into="Body", bevel=.013); add("Strap2", *strap([(.605, 2.25), (.82, 2.25), (.825, 1.17), (.81, 1.155), (.615, 1.172), (.602, 1.19)]), into="Body", bevel=.013)
for i, (y, z) in enumerate(((-.76, 2.165), (-.562, 1.315), (.728, 1.32), (.71, 2.1))): add(f"BoltT{i}", *dome((XT + .042, y, z), (1, 0, 0), .044, .036), into="Body")

# ---- beams and axles, iron under the cheeks round them
for n, x in (("F", XF), ("R", XR)):
    a = "Axle_" + n; add(a, *box((x, 0, (BZ0 + BZ1) / 2), (2 * (XT - XF), 2 * 1.50, BZ1 - BZ0), "cross"), parent="Body", bevel=.014)
    for s in (-1, 1): add(a, *turned((x, s * 1.44, R), (0, s, 0), [(0, RA), (AE - 1.44 - .030, RA), (AE - 1.44, RA - .028)], "axle"), soft=20)
    h, lo = XT - XF, BZ0 - .035
    g = -1.35 if n == "F" else -1.235
    a, b = x - h - .045, x + h + .045; V, *q = prism([(p, g, w) for p, w in [(a + .03, lo), (b - .03, lo), (b, lo + .05), (b, Z0 + .02), (x + h - .02, Z0 + .02), (x + h - .02, BZ0 + .02), (x - h + .02, BZ0 + .02), (x - h + .02, Z0 + .02), (a, Z0 + .02), (a, lo + .05)]], (0, .30, 0), "fit"); V[(V[:, 1] > g + .1) & (V[:, 2] > lo + .1), 1] -= .06
    two("Under" + n, (V, *q), into="Cheek", straight=True, bevel=.012)

# ---- wheels: a wooden disc in a wide iron tyre, four nails, a key through the axle
NAILS = dict(F=((-.20, .40), (.345, .05), (.02, -.48), (-.42, -.09)), R=((-.345, .34), (.27, .235), (.19, -.395), (-.40, -.22)))
def wheel(n, x, s, R=.697):
    R += .003 * (n[0] == "F")
    w = "Wheel_" + n; o = np.array([x, 0, .690]); d = (0, s, 0); L = W1 - W0
    add(w, *turned(o + [0, s * W0, 0], d, [(.040, R - .035), (.030, R - .02), (.034, R - .004), (.046, R), (L - .018, R), (L - .006, R - .005), (L - .002, R - .013), (L - .005, R - .020), (L - .05, R - .022)], ["fit"] * 3 + ["tyre" + n[0]] + ["fit"] * 4, rings=1.2), parent="Axle_" + n[0], joint=(x, s * (W0 + W1) / 2, R))
    add(w + "wood", *turned(o + [0, s * W0, 0], d, [(.0, RA + .03), (.0, R - .016), (.006, R - .008), (.036, R - .010), (.044, R - .045), (L - .05, R - .030), (L - .010, R - .026), (L + .004, R - .042), (L + .004, RA + .02)], ["inner"] * 4 + ["disc"] * 4, rings=1.2), into=w)
    for k, (dx, dz) in enumerate(NAILS[n[0]]): add(f"{w}n{k}", *dome(o + [dx + .006, s * (W1 + .001), dz - .034], d, .020, .013), into=w)
for n, x in (("F", XF), ("R", XR)):
    for m, s in (("R", -1), ("L", 1)):
        wheel(n + m, x, s); add(f"Pin_{n}{m}", *box((x, s * (W1 + .10), R + .012), (.13, .12, 2 * RA + .205), "fit"), into="Axle_" + n, bevel=.014)

# ---- cheeks: three boards each, steps behind, arch below
up = [(-2.615, 2.105), (-.462, 2.093), (-.462, 1.872), (F, 1.866), (F, Z1), (F - .11, Z1)] + [(.2146 + .214 * math.cos(a), Z1 - .214 * math.sin(a)) for a in np.linspace(0, np.pi, 15)] + [(-1.0, Z1), (-1.10, 2.866), (-1.2, 2.853), (-1.30, 2.842), (-1.40, 2.808), (-1.488, 2.767), (-1.577, 2.712), (-1.645, 2.655), (-1.705, 2.59), (-1.762, 2.47), (-2.615, 2.47)]
main = [(-4.62, Z0), (-2.86, Z0), (-2.774, .846), (-2.607, .930), (-2.41, 1.024), (-2.147, 1.066), (-1.95, 1.088), (-1.75, 1.095), (-1.55, 1.085), (-1.40, 1.062), (-1.22, 1.028), (-1.06, .986), (-.92, .92), (-.74, .80), (-.68, ZF), (F, ZF), (F, 1.836), (-.474, 1.852), (-.474, 2.082), (-2.60, 2.092), (-2.67, 2.118), (-3.465, 2.118), (-3.465, 1.73), (-4.62, 1.73)]
def worn(V):
    """The front end of the top board is worn down, most on its inner corner: 2.5 px at one side, 7 px at the other, read on the enlarged picture."""
    V = np.array(V, float); t = np.clip((V[:, 1] + C1) / T, 0, 1); e = (abs(V[:, 0] - F) < 1e-6) & (abs(V[:, 2] - Z1) < 1e-6); m = (abs(V[:, 0] - F + .11) < 1e-6) & (abs(V[:, 2] - Z1) < 1e-6); V[:, 2] -= e * (.018 + .034 * t) + m * .014 * t; V[:, 1] += e * .012 * t; return V
def droop(s):
    """The strap follows the worn wood."""
    V = np.array(s[0], float); t = np.clip((V[:, 1] + 1.312) / .285, 0, 1); e = V[:, 0] > 1.24; low = V[:, 2] < Z1 + .01; V[:, 2] -= e * np.where(low, .002 + .014 * t, .0085 * t); return (V, *s[1:])
def board(L, a=0., b=0.):
    """Sawn ends look forward or back: their own material."""
    V, Fc, M, G = prism([(x, -C1 + a, z) for x, z in L], (0, T - a - b, 0), "top", "side"); V = worn(V); N = [np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]) for f in Fc]; return V, Fc, ["end" if m == "top" and abs(n[0]) > .9 * np.linalg.norm(n) else m for m, n in zip(M, N)], G
for L, a, b in ((up, 0, 0), (main, .004, 0), ([(.06, ZF + .004), (F + .012, ZF + .004), (F + .012, 1.424), (.06, 1.424)], -.020, .012)): two("Cheek", board(L, a, b), parent="Body", bevel=.014, clamp=False)      # the lower front board stands a little proud

# ---- iron on the cheeks
YO = -C1
for i, (x0, x1, z0, z1, bx, bz) in enumerate(((-2.79, -2.50, 1.145, 1.40, -2.62, 1.262), (.60, .88, 1.165, 1.45, .765, 1.30))): two(f"Plate{i}", box(((x0 + x1) / 2, YO + .010, (z0 + z1) / 2), (x1 - x0, .07, z1 - z0), "fit"), into="Cheek", bevel=.010); two(f"PlateB{i}", dome((bx, YO - .025, bz), (0, -1, 0), .075, .055), into="Cheek")
for n, x0, x1, y0, z in (("TopC", -2.525, -2.225, -1.262, 2.47), ("TopD", -1.0, -.74, -1.28, Z1)): two(n, box(((x0 + x1) / 2, y0 + .135, z + .012), (x1 - x0, .27, .056), "fit"), into="Cheek", straight=True, bevel=.010); two(n + "b", dome(((x0 + x1) / 2, y0 + .14, z + .04), (0, 0, 1), .080, .042), into="Cheek", straight=True)
for q in ("TopD_L", "TopDb_L"): PARTS[q]["V"][:, 1:] += (-.078, -.022)
Q = (8.245, 300, 122.42)      # crop the three eyes were traced on
c = near(374, 293, .115); two("Eye2", bar([(735, 1332), (690, 1338), (645, 1325), (600, 1322), (552, 1348), (528, 1400), (540, 1455), (575, 1485), (620, 1486), (662, 1462), (690, 1428), (738, 1428)], c[0], .024, True, Q), into="Cheek")
two("Eye2s", wire([(c[0], YO + .04, c[2]), (c[0], YO - .02, c[2]), (c[0], YO - .035, c[2])], .042), into="Cheek"); two("Ring2", wire(oval3(near(374.9, 316.0, .115), (0, .06, 1), (1, .1, 0), .144, .100), .034, None, True), into="Cheek")
c = near(330.5, 336.5, .165); two("Eye3", bar([(410, 1738), (345, 1733), (292, 1703), (238, 1688), (195, 1712), (181, 1765), (200, 1815), (245, 1836), (292, 1824), (330, 1795), (365, 1783), (410, 1785)], c[0], .024, True, Q), into="Cheek")
two("Eye3s", wire([(c[0], YO + .04, c[2]), (c[0], YO - .04, c[2]), (c[0], YO - .06, c[2])], .040), into="Cheek"); two("Ring3", wire(oval3(near(331.8, 355.3, .165), (0, .06, 1), (1, .1, 0), .144, .100), .034, None, True), into="Cheek")
b = ground(335.5, 271, 1.73); two("Eye1", bar([(292, 1262), (268, 1218), (232, 1150), (204, 1083), (222, 1028), (262, 995), (305, 988), (352, 1010), (384, 1055), (389, 1105), (365, 1150), (332, 1190), (312, 1225), (306, 1262)], b[0], .026, False, Q), into="Cheek", straight=True)
h = near(398.5, 420, 0.); two("Hook", wire([h + [0, .04, 0], h + [0, -.05, .004], h + [0, -.13, .003], h + [.004, -.175, -.004], h + [.008, -.200, -.012], h + [.010, -.212, -.018]], [.040, .040, .043, .045, .038, .018]), into="Cheek")

# ---- straps over the trunnions: one bent bar from the eye behind to the plate in front
cx, cz, ro, th = .238, 2.903, .270, .045
def bow(r, foot_z, a1): return [(cx + r * math.cos(a), cz + r * math.sin(a)) for a in np.radians(np.linspace(180, a1, 18))] + [(cx + r + .035, foot_z + .03), (cx + r + .075, foot_z + .004)]
o_ = [(-.62, Z1 + .042), (cx - ro - .05, Z1 + .042), (cx - ro - .012, Z1 + .055)] + bow(ro, Z1 + .042, 8) + [(1.250, Z1 + .042), (1.267, Z1 + .028), (1.267, Z1 + .002)]
i_ = [(-.62, Z1 + .002), (cx - ro + th, Z1 + .002)] + [(cx + (ro - th) * math.cos(a), cz + (ro - th) * math.sin(a)) for a in np.radians(np.linspace(178, 2, 16))] + [(cx + ro - th + .01, Z1 + .002)]
for m, f in (("_R", lambda s: s), ("_L", lambda s: far(s))): add("Cap" + m, *f(droop(prism([(x, -1.312, z) for x, z in o_ + i_[::-1]], (0, .285, 0), "cap"))), parent="Cheek" + m, bevel=.010, joint=(-.46, (-1 if m == "_R" else 1) * 1.17, Z1 + .02))
for m, f, z, u, a, b, w in (("_R", lambda s: s, .108, (-.866, .5, 0), .070, .078, .043), ("_L", lambda s: far(s), .070, (-.866, -.5, 0), .068, .078, .040)): add("CapEye" + m, *f(wire(oval3((-.46, -1.155, Z1 + z), u, (0, 0, 1), a, b), w, None, True)), into="Cap" + m)      # both seen nearly on their edge
KX, KY = 1.045, -1.185
for m, f in (("_R", lambda s: s), ("_L", lambda s: far(s, .065))):
    add("KeyEye" + m, *f(wire([(KX - .080, KY, Z1 + .02), (KX - .080, KY, Z1 + .10), (KX - .070, KY, Z1 + .150), (KX - .042, KY, Z1 + .193), (KX, KY, Z1 + .206), (KX + .042, KY, Z1 + .193), (KX + .070, KY, Z1 + .150), (KX + .080, KY, Z1 + .10), (KX + .080, KY, Z1 + .02)], .034)), into="Cap" + m)
    add("Key" + m, *f(prism([(KX - .03, KY - .085, Z1 + .046), (KX - .03, KY + .118, Z1 + .046), (KX - .03, KY + .118, Z1 + .078), (KX - .03, KY + .11, Z1 + .098), (KX - .03, KY - .085, Z1 + .110)], (.06, 0, 0), "fit")), into="Cap" + m, bevel=.008)

# ---- the chain of the key: every link traced: pixel, distance of its plane, direction on the picture, flat (1) or on edge (0), half length
TOP = [((1.0374, -1.3076, 2.9948), (-0.1006, -0.0918, -0.9907), (-0.2116, 0.9749, -0.0688), 0.0683), ((1.0161, -1.3618, 2.9368), (-0.5061, -0.5674, -0.6496), (0.7166, 0.1426, -0.6828), 0.0864)]      # centre, length, width, half length: the first one holds the wedge, the second goes over the edge of the strap. On a plane along the barrel the second came out three times too long
def down(s): V, *q = far(s); return (V + (.14, .027, .015), *q)      # the part of the far chain nobody sees, moved so that it hangs from the three links that are seen
CH = [((499, 309), -1.389, (-0.12, 1), 1, 11, 6.5, 1), ((490.5, 317), -1.406, (-0.8, 0.62), 1, 13, 4.6, -1), ((480, 330), -1.42, (-0.12, 1), 1, 11, 8, 1), ((480.5, 346), -1.411, (0.05, 1), 0, 13, 0, 1), ((480.5, 361), -1.411, (0, 1), 1, 11, 8, -1), ((480, 376.5), -1.411, (0, 1), 0, 12, 0, 1), ((479.5, 392), -1.414, (0, 1), 1, 11, 8, -1), ((477, 406.5), -1.426, (-0.03, 1), 0, 12, 0, 1), ((478, 421), -1.412, (-0.15, 1), 1, 11, 7.6, -1), ((468.5, 421.5), -1.46, (0.15, 1), 1, 10.5, 7.4, -1), ((466.5, 407), -1.46, (0.03, 1), 0, 13.5, 0, 1), ((463.5, 393.5), -1.477, (-0.08, 1), 1, 13, 6.4, -1)]
# last number: which side leans to the eye. Distances solved so that each link really passes through the next (`hooked` of kit.py), in front of the strap
FAR = [((846.5, 274), (.15, 1), 1, 8.5, 6), ((856.5, 280.5), (1, .60), 0, 11, 0), ((865.5, 289.5), (.18, 1), 1, 10.5, 6)]      # first links of the far chain, read on their own, on a plane across the cheek
for m, f in SIDES:
    for k, (p, y, d, flat_, a, b, s) in enumerate(CH):
        g, ax = f if m == '_R' else down, "y"
        if m == '_L' and k < 3: (p, d, flat_, a, b), y, ax, g, s = FAR[k], 1.10, "x", lambda s: s, 1
        d = np.array(d) / np.hypot(*d); q = facing(*p, ax, y); e = facing(*(np.array(p) + 8 * d), ax, y) - q; u = np.linalg.norm(e) / 8; e /= u * 8; w = np.array(C["eye"]) - q; w /= np.linalg.norm(w)
        if flat_: v = np.cross(e, w); v = v * math.cos(.3) + s * w * math.sin(.3); b = (b - 1.6) * u / math.cos(.3)
        else: v, b = w * math.cos(.12) + s * np.cross(e, w) * math.sin(.12), 4.6 * u
        a = (a - 1.6) * u
        if m == "_R" and k < 2: q, e, v, a = TOP[k]; b = .042
        add("Chain" + m, *g(wire(oval3(q, e, v, a, b, .5), .0150, None, True)), parent="Cap" + m)
    c = near(463.5, 352, .118); s = [bar([(395, 985), (330, 962), (252, 966), (180, 1012), (138, 1080), (142, 1155), (186, 1196), (256, 1188), (318, 1140), (362, 1088), (395, 1062)], c[0], .0215, True, (12.09, 445, 259.99)), wire([(c[0], YO + .04, c[2]), (c[0], YO - .02, c[2]), (c[0], YO - .03, c[2])], .032), wire(oval3(near(463.5, 371, .118), (0, .05, 1), (1, .1, 0), .126, .100), .026, None, True)]
    for q in s: add("Chain" + m, *(f if m == "_R" else down)(lean(q)))
    if m == "_L": add("Chain_L", *wire(oval3((1.076, 1.39, 2.828), (-.497, .182, -.848), (.867, .145, -.477), .080, .038, .5), .0150, None, True))      # the link that joins the three seen ones to the hidden ones

# ---- barrel: one outline turned round its axis, ring by ring (unroll.py): a raised line, then a rusty step that looks forward
B = [(-4.02, .40), (-3.97, .60), (-3.93, .72), (-3.90, .765), (-3.875, .787), (-3.84, .797), (-3.790, .795), (-3.770, .784), "r", (-3.757, .766), (-3.748, .748), "b", (-3.740, .754), (-3.582, .754), "r", (-3.567, .728), (-3.510, .728), "b", (-3.495, .752), (-3.17, .752), (-3.13, .758), (-3.062, .758), "r", (-3.048, .720), (-3.035, .716), "b", (-3.022, .738), (-1.475, .704), (-1.455, .714), (-1.40, .715), "r", (-1.385, .680), (-1.340, .678), "b", (-1.325, .698), (-.51, .700), (-.48, .727), (-.43, .733), (-.36, .730), "r", (-.29, .714), (-.225, .694), (-.215, .666), (-.180, .666), "b", (-.165, .686), (.58, .668), (.61, .684), (.66, .688), (.71, .685), "r", (.785, .668), (.830, .652), (.838, .622), (.872, .620), "b", (.885, .645), (.915, .645), (.935, .654), (.985, .651), "r", (1.004, .640), (1.010, .612), (1.030, .611), "b", (1.042, .627),
     (2.6, .575), (4.435, .514), (4.46, .526), (4.52, .526), "r", (4.555, .512), (4.565, .488), (4.598, .487), "b", (4.612, .502), (4.665, .501), (4.685, .515), (4.755, .513), "r", (4.785, .500), (4.795, .474), (4.825, .473), "b", (4.838, .493), (4.92, .492), (5.06, .497), (5.20, .511), (5.33, .532), (5.45, .561), (5.56, .593), (5.64, .620), (5.68, .634), (5.705, .6400), "m", (5.724, .6385), (5.739, .622), (5.764, .576), (5.799, .520), (5.840, .474), (5.850, .461), (5.868, .452), (5.892, .447), (5.908, .438), (5.918, .420), (5.922, .398), (5.921, .380), (5.916, .368), (5.905, .359), (5.80, .352), (5.40, .352), "o", (4.7, .352), (4.7, .02)]
prof, mats, m = [], [], "black"
for q in B:
    if isinstance(q, str): m = dict(r="rust", b="black", m="muzzle", o="bore")[q]; continue
    if prof: mats.append(m)
    prof.append((q[0] / D_[0], q[1]))
add("Barrel", *turned(axis_at(0), D_, prof, mats + ["bore"], off=.6, rings=1.7), parent="Body", joint=(.2146, 0, AZ), soft=26)
add("Knob", *turned(axis_at(-3.98), -D_, [(0, .24), (.10, .17), (.20, .145), (.27, .19), (.36, .235), (.46, .24), (.56, .19), (.62, .08)], "black"), into="Barrel", soft=60)
for s in (-1, 1): add("Arms", *turned((.2146, s * .55, 2.8649), (0, s, 0), [(0, .252), (.085, .258), (.122, .264), (.139, .254), (.137, .230), (.135, .210), (.142, .208), (.152, .216), (.168, .225), (.195, .229), (.36, .227), (.42, .214), (1.327 - .55 - .02 - .10 * (s > 0), .206), (1.327 - .55 - .10 * (s > 0), .190)], ["black"] * 5 + ["rust"] * 7 + ["black"] * 2, rings=1.3), into="Barrel")

# ---- the three balls of the picture
for i, (x, y) in enumerate(((-3.8247, -3.24), (-1.7563, -2.7537), (.4464, -3.268))): add(f"Ball_{i + 1}", *turned((x, y, BALL), (.35, -.5, .8), [(-BALL * math.cos(a), max(BALL * math.sin(a), .004)) for a in np.linspace(0, np.pi, 17)], "ball", rings=.9), parent="Body", soft=60, joint=(x, y, BALL))
