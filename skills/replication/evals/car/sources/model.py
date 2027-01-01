"""Green city car, white cabin. Built with the kit; surfaces in surf.py. Metres, x forward (0 = rear axle), right side y < 0, z up."""
import kit
from kit import *
from surf import *
import os, json
sizes = lambda n: json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), n + ".json")))      # sizes read from the picture by fit_look.py
use("camera.json", image="image.png")

# ---- colours: linear values, one name per real material
PAINT = dict(metallic=0, roughness=.3); PAINT.update({"Coat Weight": 1., "Coat Roughness": .02})
MATERIALS.update(
    paint=dict(base=(.0054, .0515, .0505), **{**PAINT, "Coat Weight": .66}), white=dict(base=(.96, .92, .815), **PAINT), mirror=dict(base=(1., .97, .87), **{**PAINT, "Emission Color": (1., .95, .85, 1.), "Emission Strength": .13}),
    screen=dict(base=(.0035, .0055, .0085), metallic=0, roughness=.02, **{"Specular IOR Level": .42}), glass=dict(base=(.0035, .0055, .0085), metallic=0, roughness=.02), black=dict(base=(.003, .003, .003), metallic=0, roughness=.9, **{"Specular IOR Level": 0.}), cowl=dict(base=(.0135, .0135, .0145), metallic=0, roughness=.42),
    trim=dict(base=(.0065, .0065, .007), metallic=0, roughness=.40), well=dict(base=(.004, .004, .004), metallic=0, roughness=.8), tube=dict(base=(.35, .35, .35), metallic=1, roughness=.4), under=dict(base=(.03, .027, .023), metallic=0, roughness=.9), lens=dict(base=(1, 1, 1), metallic=0, roughness=0, **{"Transmission Weight": 1., "IOR": 1.45}), chrome=dict(base=(.75, .76, .78), metallic=1, roughness=.07),
    alloy=dict(base=(.80, .81, .83), metallic=1, roughness=.21), tyre=dict(base=(.021, .021, .0215), metallic=0, roughness=.75),
    lamp=dict(base=(.95, .95, .95), metallic=0, roughness=.3, **{"Coat Weight": 1., "Coat Roughness": .02, "Emission Color": (1., 1., 1., 1.), "Emission Strength": 2.2}), barrel=dict(base=(.80, .81, .83), metallic=1, roughness=.17), tread=dict(base=(.012, .012, .0125), metallic=0, roughness=.75), amber=dict(base=(.95, .262, .012), metallic=0, roughness=.45, **{'Specular IOR Level': .3}),
    aerial=dict(base=(.16, .16, .165), metallic=0, roughness=.5), eye=dict(base=(.004, .005, .007), metallic=0, roughness=.02), red=dict(base=(.92, .014, .008), metallic=0, roughness=.35), steel=dict(base=(.93, .92, .90), metallic=1, roughness=.24), backing=dict(base=(.004, .004, .004), metallic=0, roughness=.9), disc=dict(base=(.45, .43, .42), metallic=1, roughness=.35),
    plate=dict(base=(.98, .97, .95), metallic=0, roughness=.4), tail=dict(base=(.35, .01, .01), metallic=0, roughness=.15))

# ---- sizes people ask to change
WB, TYRE_R, RIM_R, TYRE_W, TRACK, STEER = 2.391, .315, .2175, .175, .82, -15.45
XC, HALF, NOSE, TAIL = 2.2, .832, .875, .80            # straight side ends, half width, length of nose and tail beyond it
ZC = .737                                              # character line
DOOR_TILT = [(.23, 0), (.26, 0), (.28, .06), (.30, .08), (.32, .095), (.339, .05), (.358, .12), (.376, .125), (.393, .105), (.411, .05), (.43, .085), (.448, .065), (.466, .045), (.485, .01), (.50, .005), (.52, .01), (.54, .04), (.56, .055), (.577, .07), (.595, .075), (.613, .07), (.632, .04), (.65, .03), (.67, .04), (.69, .03), (.71, 0)]      # how much the door skin looks up at each height, read from its brightness
af = pchip([.1, .2, .235, .27, .36, .49, .56, .7, .8, 1.1], [.80, .825, .862, .8822, .8835, .8775, .876, .836, .830, .82]); _af = af; af = lambda z: _af(z) + 0.03233
ar = pchip([.1, .22, .35, .6, .75, .87, .90, .92, .95, 1.1], [.70, .74, .785, .782, .746, .682, .645, .590, .52, .45])
bz = pchip([.1, .18, .24, .3, .45, .6, .70, ZC - .005, ZC + .002, ZC + .009, .78, .84, .90, .94, 1.1], [.77, .789, .803, .811, .816, .819, .820, .8213, .8206, .8186, .8065, .787, .762, .744, .68])
bq = pchip([.1, .18, .24, .3, .45, .6, .70, ZC, .78, .84, .90, .94, 1.1], [.77, .789, .803, .811, .814, .817, .819, .820, .808, .787, .762, .744, .68])      # the same without the line
bp = pchip([.1, .18, .24, .3, .45, .6, .68, .737, .78, .84, .90, 1.1], [.77, .789, .803, .811, .814, .8165, .8150, .8080, .7965, .7770, .7590, .7073])     # same, without the line
_z = np.linspace(.2, .75, 221); _t = (1.05 * pchip(*zip(*DOOR_TILT))(_z) + .022 * (1 - step(.45, .70, _z))) * (_z > .26); _d = np.r_[np.cumsum((_t * (_z[1] - _z[0]))[::-1])[::-1], 0][:-1]
def swell(z): return np.interp(z, _z, _d, right=0)      # the door grows outwards going down
dbp = pchip([0.1, 0.28, 0.295, 0.31, 0.325, 0.34, 0.355, 0.37, 0.385, 0.4, 0.415, 0.43, 0.445, 0.46, 0.475, 0.49, 0.505, 0.52, 0.535, 0.55, 0.565, 0.58, 0.595, 0.61, 0.625, 0.64, 0.655, 0.67, 0.685, 0.7, 0.715, 0.73, 0.745, 0.76, 0.775, 0.79, 0.805, 0.82, 0.835, 0.85, 0.865, 0.88, 0.895, 0.91, 0.925, 0.94, 0.955, 0.97, 0.985, 1.0, 1.1], [-0.00324, -0.00324, -0.00334, -0.00361, -0.00384, -0.00387, -0.0038, -0.00371, -0.00368, -0.00378, -0.00385, -0.00378, -0.00365, -0.00352, -0.0034, -0.00331, -0.00323, -0.00313, -0.00294, -0.00261, -0.00222, -0.00183, -0.00143, -0.00104, -0.00061, -0.00011, 0.0003, 0.00052, 0.00059, 0.00056, 0.0004, 0.00012, 1e-05, 0.0003, 0.00091, 0.00178, 0.0025, 0.00276, 0.00261, 0.00211, 0.00135, 0.00039, -0.00042, -0.00083, -0.001, -0.00105, -0.00105, -0.00105, -0.00105, -0.00105, -0.00105]); bz0 = bz; bz = lambda z: bz0(z) + dbp(np.clip(z, .1, 1.1))
ztop = pchip([-.7, -.3, .1, 1.3, 1.7, 1.95, 2.2, 2.45, 2.7, 2.83, 3.2], [.985, 1.01, 1.02, 1.010, 0.985, 0.9745, 0.9505, 0.91247, 0.883, 0.87004, 0.89527])
Z0 = .5; blend = lambda a, b, x: a + (b - a) * step(1.12267, 1.93936, x); CROWN, PF = lambda x: blend(-.012, -0.06581, x), lambda x: blend(5.5, 3.61793, x)      # the shoulder gets rounder towards the nose

def flare(dx, z, R, top, h, h2=0., p=2., low=.02, w=.022, g=.011, lip=0., lw=.03, lo=0.):
    """Swelling over a wheel: from the opening (circle R) to an eyebrow, flatter and centred lower. Soft on both sides."""
    a = np.hypot(dx, np.minimum(z, 9) - .33) - R; b = np.maximum((np.abs(dx) ** p + np.maximum(np.minimum(z, 9) - low, 0) ** p) ** (1 / p) - top, a - .14); u = np.clip((a + w) / np.maximum(a + w - b, 1e-6), 0, 1)
    return (g + h * np.clip(np.abs(dx) / .30, 0, 1) + h2 * step(.20, .34, dx)) * (1 - u * u * (3 - 2 * u)) + lip * (1 - step(lo, lo + lw, a))
def body():
    nr, ns, nf = 34, 130, 66; t = np.linspace(0, 1, nr, endpoint=False); a = t * np.pi / 2; e = 2 / 3.2
    R = np.stack([.2 - .8 * np.cos(a) ** e, -np.sin(a) ** e], 1); S = np.stack([np.linspace(.2, 2.2, ns), -np.ones(ns)], 1); a = np.linspace(np.pi / 2, 0, nf + 1)[1:]; Fp = np.stack([2.2 + .875 * np.cos(a) ** e, -np.sin(a) ** e], 1)
    q = np.concatenate([R, S, Fp]); q = np.concatenate([q[:1], q[1:]]); d = np.r_[0, np.cumsum(np.hypot(*np.diff(q * [1, .83], axis=0).T))]; _x = np.interp(np.linspace(0, d[-1], 2000), d, q[:, 0]) - 1.2; _w = 1 + 1.8 * step(1.72, 1.86, _x) + 1.2 * step(-.02, .08, _x) * (1 - step(.45, .55, _x)); _c = np.cumsum(_w); u = np.interp(np.linspace(_c[0], _c[-1], 560), _c, np.linspace(0, d[-1], 2000)); half = np.stack([np.interp(u, d, q[:, 0]), np.interp(u, d, q[:, 1])], 1); E = np.concatenate([half, (half * [1, -1])[-2:0:-1]]); E[:, 1] *= .83; E[:, 0] -= 1.2
    lo = -np.concatenate([np.linspace(1, .66, 6, endpoint=False), np.linspace(.66, .53, 20, endpoint=False), np.linspace(.53, .05, 92, endpoint=False), np.linspace(.05, 0, 11, endpoint=False)]) * 1.25; up = np.concatenate([np.linspace(0, .1, 12, endpoint=False), np.linspace(.1, 1.45, 62, endpoint=False), [1.5, 1.57]])
    psi = np.r_[lo, up]; h = np.where(psi < 0, .55, .26)
    D = np.stack([np.cos(psi)[:, None] * E[None, :, 0], np.cos(psi)[:, None] * E[None, :, 1], (np.sin(psi) * h)[:, None] * np.ones(len(E))[None]], -1); O = np.array([1.2, 0, ZC])
    def G(P):
        x, y, z = P[..., 0], np.abs(P[..., 1]), P[..., 2]; w = step(.28, .42, x) * (1 - step(2.34, 2.60, x)); b = (bz(z) * w + bq(z) * (1 - w) + (bp(z) - bq(z)) * step(1.34328, 2.27105, x)) * (HALF / .82) + swell(z) * step(.42, .75, x) * (1 - step(1.75, 2.05, x))
        k = np.where(x > XC, np.maximum(x - XC, 0) / af(z), np.maximum(.2 - x, 0) / ar(z)); e = np.where(x > XC, 2.67142, 3.2); A = (k ** e + (y / b) ** e) ** (1 / e); B = np.maximum(z - Z0, 0) / (ztop(x) - Z0 - CROWN(x) * (y / .7) ** 2); p = PF(x); Br = np.clip((z - Z0) / .52, 0, .97); A = A * ((1 - Br ** 5) / (1 - (Br * .65) ** 5)) ** (.2 * (1 - step(1.58368, 2.38368, x))); L = np.maximum(ZC - z, 0) / (ZC - .05)
        return (A ** p + B ** p + L ** 14) ** (1 / p)
    lo, hi = np.zeros(D.shape[:2]), np.full(D.shape[:2], 2.5)
    for _ in range(40): m = (lo + hi) / 2; g = G(O + D * m[..., None]) < 1; lo, hi = np.where(g, m, lo), np.where(g, hi, m)
    P = O + D * lo[..., None]; x, y, z = P[..., 0], P[..., 1], P[..., 2]; side = step(.62, .76, np.abs(y)); f = 0
    f = np.maximum(flare(x - WB - .02, z, 0.36657, 0.67476, 0.02102, 0.00134, 2.20101, 0.16415, 0.04442, 0.00301, 0.02007, 0.05092, 0.0152), flare(x, z, .361, .6288, .0276, 0., 4.27, .1331, .0417, .0212))
    P[..., 1] += np.sign(y) * f * side * step(-.36, -.10, x) * (1 - step(.80, .90, z)); P[..., 2] = np.where(x < -.12, np.minimum(z, .927), z); P[..., 2] += .009 * np.exp(-((x - 2.08) / .11) ** 2) * (1 - step(.38, .54, np.abs(y))) * (z > .8); return P

BODY_P = body(); 
for f_ in ('relief_wing.npy', 'relief_rear.npy'):
    if os.path.exists(f_): BODY_P = BODY_P + np.load(f_)      # fine relief read from the reflections, by relief.py
x_, y_ = BODY_P[..., 0], BODY_P[..., 1]; BODY_P[..., 2] = BODY_P[..., 2] - (.008 + .009 * step(-.48, -.2, y_) + .004 * step(-.1, .3, y_) + .009 * step(.15, .42, y_)) * step(1.6, 1.9, x_) * (1 - step(1.99, 2.22 + .2 * step(.1, .4, y_), x_)) * (1 - step(.62, .75, np.abs(y_))) * (BODY_P[..., 2] > .8)      # the bonnet dips under the cowl
b_ = pchip([0, .158, .287, .435, .507, .566, .606, .623], [2.127, 2.118, 2.108, 2.087, 2.058, 2.011, 1.952, 1.885])(np.minimum(np.abs(BODY_P[..., 1]), .623)) - BODY_P[..., 0]; w_ = step(.008, .06, b_) * step(1.55, 1.65, BODY_P[..., 0]) * (1 - step(.585, .615, np.abs(BODY_P[..., 1]))); l_ = .962 + .05 * (1 - w_); e_ = .006; BODY_P[..., 2] = np.where(w_ > 0, BODY_P[..., 2] - w_ * e_ * np.logaddexp(0, (BODY_P[..., 2] - l_) / e_), BODY_P[..., 2])      # hidden metal stays under the cowl, without a fold
s_ = (np.abs(BODY_P[..., 1]) - .507) / .857; f_ = .042 * s_ * np.exp(-s_ ** 2 / (2 * .07 ** 2)) * (BODY_P[..., 0] > 2.7) * step(.14, .24, BODY_P[..., 2]) * (1 - step(.50, .59, BODY_P[..., 2])); BODY_P = BODY_P + f_[..., None] * np.stack([np.full(s_.shape, .857), .515 * np.sign(BODY_P[..., 1]), 0 * s_], -1)      # bumper corner turned 2.4 degrees: the cone is mirrored 7 px further left
V, F_ = grid(BODY_P); c = V.mean(0); 
if np.sum(np.cross(V[F_[:, 1]] - V[F_[:, 0]], V[F_[:, 2]] - V[F_[:, 0]]) * (V[F_[:, 0]] - c)) < 0: F_ = F_[:, ::-1]
BODY = (V, F_, normals(V, F_))

def cabin(z):
    """Plan curve of the cabin at heights z: [m, n, 3]."""
    tt = np.clip((z - .992) / .417, 0, 1); xf = np.interp(z, [.93, .992, 1.409], [2.0, 1.9235, 1.365]) - .0290 * tt * (1 - tt) + .0025 * (tt - tt ** 7) + .0141 * tt * (1 - tt) * (1 - 2 * tt); xr = pchip([.93, 1.05, 1.25, 1.409], [-.412, -.364, -.302, -.25])(z); b = pchip([.93, .975, 1.1, 1.25, 1.409], [.752, .741, .712, .670, .615])(z); a = np.linspace(0, np.pi / 2, 40); e = 2 / 3.2
    e2 = 2 / np.interp(z, [.992, 1.409], [2.382, 2.6])[:, None]; c, s, c2, s2 = np.cos(a) ** e, np.sin(a) ** e, np.maximum(np.cos(a), 0)[None] ** e2, np.sin(a)[None] ** e2; X = np.concatenate([xr[:, None] + .5 - .5 * c[None], (xr[:, None] + .5) + (xf - xr - 1.)[:, None] * np.linspace(0, 1, 62)[None, 1:-1], xf[:, None] - .5 + .5 * c2[:, ::-1]], 1); Y = -b[:, None] * np.concatenate([np.repeat(s[None], len(z), 0), np.ones((len(z), 60)), s2[:, ::-1]], 1); P = np.stack([X, Y, np.repeat(z[:, None], X.shape[1], 1)], -1); return np.concatenate([P, (P * [1, -1, 1])[:, -2:0:-1]], 1)
def sheet_of(P):
    V, F = grid(P); c = V.mean(0); F = F if np.sum(np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * (V[F[:, 0]] - c)) > 0 else F[:, ::-1]; return V, F, normals(V, F)
CABIN = sheet_of(cabin(np.linspace(.895, 1.4065, 80)) + (np.load('relief_wind.npy') if os.path.exists('relief_wind.npy') else 0))
ring = cabin(np.array([1.4125]))[0]; k = np.r_[np.linspace(1, .97, 7)[:-1], np.linspace(.97, .8, 8)[:-1], np.linspace(.8, 0, 12)]; mid = np.array([.61, 0, 0])
ROOF_P = np.stack([np.stack([mid[0] + (ring[:, 0] - mid[0]) * r, ring[:, 1] * r, np.full(len(ring), 1.4125 + .087 * (1 - r ** 2.3) ** (1 / 2.0))], 1) for r in k]); ROOF_P[..., 2] -= .0135 * step(.93, 1.12, ROOF_P[..., 0]) * (1 - k[:, None] ** 8); ROOF = sheet_of(ROOF_P)

# ---- lines traced on the picture, right side, in pixels
DOOR = np.r_[line([(386, 366), (379, 378), (372.5, 396), (368.6, 414), (368.3, 440), (370, 460), (372.8, 482), (373, 500), (371.8, 512), (373.5, 524), (380, 531.5), (400, 536), (450, 544.5), (500, 552.5), (550, 560), (570, 562.3), (578, 561), (585, 553), (591, 535), (594.5, 510), (593.5, 485), (591, 460), (589.5, 440), (591, 420), (595, 400), (600, 385), (608, 375)], 6), [(612, 366), (612, 340), (386, 340)]]
HOOD = np.r_[[(636, 340), (633, 374)], line([(640, 376.3), (670, 380.4), (700, 385.6), (730, 391.4), (760, 398), (790, 404.6), (820, 411.7), (850, 420.8), (870, 427), (882, 430), (895, 431), (912, 430), (940, 427.8), (965, 427), (985, 424.8), (1005, 419.5), (1022, 415.5), (1032, 413), (1035, 409)], 6), [(1020, 340)]]
BELT = [(200, 354), (269, 356), (272.5, 359.4), (275.4, 362.4), (283, 364), (340, 365.2), (386, 366.4), (470, 370.6), (545, 373.6), (580, 374.6), (637, 374.6), (637, 200), (200, 200)]
WIN_R = round_poly([(316, 254), (404.5, 249), (384.5, 353.5), (288, 345), (292, 310)], [18, 4, 4, 16, 30])
WIN_F = np.r_[round_poly([(411.5, 249.5), (488, 253.6), (496, 256.5), (556.5, 321), (574.2, 340.8), (578, 356), (573, 364.5), (500, 359.5), (396.5, 354)], [9, 6, 12, 8, 6, 6, 2, 0, 3])]
WIND = np.r_[round_poly([(517.5, 247.6), (713, 247.3), (817, 349), (800, 350.6), (760, 353.6), (720, 356.4), (680, 358.8), (655, 360.2), (630, 360.3), (605, 357), (588, 350), (571.8, 341.1), (555.2, 321.7), (535.0, 282)], [23, 1, 1, 0, 0, 0, 0, 8, 8, 8, 8, 2, 1, 3])]
ARCH_F = np.r_[line([(636, 602), (635.2, 594), (633.4, 588.2), (630, 582), (627.3, 577.3), (625.2, 563), (624, 545), (629, 516), (641, 491), (659, 473.5), (680, 465), (703, 462), (725, 464), (745, 470.5), (765, 482.5), (784, 501), (799, 527), (809, 556), (815, 585), (817, 598.6), (820, 607), (823.6, 611.6), (830, 614)], 5), [(836, 720), (636, 720)]]
ARCH_R = np.r_[[(200, 640), (222, 520), (223, 492), (227, 464), (240, 462)], line([(247, 452), (250, 440), (254, 430), (259, 423.5), (266, 419), (274, 416.8), (285, 418), (298, 424.5), (310, 441), (318, 462), (323, 490), (326, 515), (328, 530)], 6), [(330, 640)]]
from front import G_OUT as GRILLE, I_OUT as INTAKE
FLAP = curve([(275, 376.5), (277.5, 383), (276, 392), (271, 401), (265.5, 407), (262.6, 405), (262.5, 397), (265, 388), (270, 379.5)], 5)
LINES = dict(ARCH_F=ARCH_F, ARCH_R=ARCH_R, BELT=BELT, DOOR=DOOR, HOOD=HOOD, WIN_R=WIN_R, WIN_F=WIN_F, WIND=WIND, FLAP=FLAP); FIX = json.load(open("lines_fix.json")) if os.path.exists("lines_fix.json") else {}; LINES.update({k: np.array(v) for k, v in FIX.items()}); ARCH_F, ARCH_R, BELT, DOOR, HOOD, WIN_R, WIN_F, WIND, FLAP = [np.asarray(LINES[k], float) for k in ("ARCH_F", "ARCH_R", "BELT", "DOOR", "HOOD", "WIN_R", "WIN_F", "WIND", "FLAP")]; json.dump({k: np.asarray(v).tolist() for k, v in LINES.items()}, open("lines_now.json", "w"))      # traced lines after relines.py
LIGHT_C, LIGHT_N = np.array([2.9162, -.5629, .6145]), np.array([math.cos(math.radians(14.07)) * math.cos(math.radians(3.72)), -math.sin(math.radians(14.07)) * math.cos(math.radians(3.72)), math.sin(math.radians(3.72))])

t_ = np.linspace(0, 2 * np.pi, 48, endpoint=False); LAMP_HOLE = np.c_[882.7 + 40.2 * np.cos(t_), 489.9 + 38.3 * np.sin(t_)]

# ---- body panels
q = px_of(V := BODY[0]); y, x, z = np.abs(V[:, 1]), V[:, 0], V[:, 2]; K = 320.
near_f, near_r = (y > .55) & (np.abs(x - WB) < .56), (y > .5) & (np.abs(x) < .52)
s_arch = np.minimum(np.where(near_f, sdf(q, ARCH_F), 60), np.where(near_r, sdf(q, ARCH_R), 60))
sidey = np.where((y > .5) & (x > -.25) & (x < 2.6), 0, 80)
s_door, s_hood = sdf(q, DOOR) + sidey, np.where((z > .74) & (x > 1.5), sdf(q, HOOD), 80)
s_belt = np.where(x < 2.02, np.where((x > -.13) & (y > .55), sdf(q, BELT), np.where(x < .4, (.925 - z) * K, (.945 - z) * K)), 80); s_flap = np.where((x < .3) & (y > .5), sdf(q, FLAP), 80)
zs = .243 + .026 * step(2.5, 2.9, x)
PX = see(np.c_[x, -y, z + .01])[0][:, 1] - q[:, 1]; PX = -PX / .01      # pixels for one metre of height, here
zs = zs + np.interp(q[:, 0], [225, 332, 356, 380, 404, 428, 440, 500, 524, 548, 584, 596, 608, 620, 627, 800, 822, 834, 846, 870, 894, 918, 930, 942, 954, 966, 978, 990, 1010], [0, 3.1, 3.2, 4.8, 4.6, 5, 4.6, 4.7, 5, 4.6, 4.9, 4.7, 4, 2, 1.6, 0, -.3, -1.7, -1.9, -2.3, -2.3, -2.7, -2.5, -1.8, -1.1, -.3, .3, .6, .6]) / PX + np.interp(q[:, 0], [806, 812, 822, 834, 846, 870, 894, 918, 930, 942, 954, 966, 978, 990, 1010, 1030, 1050, 1066, 1080], [0, -.93, -1.36, -1.43, -1.45, -2.01, -2.24, -1.9, -1.78, -1.43, -.98, -.42, 0, .54, .87, .75, .48, -.45, 0]) / PX      # read on the seam, column by column, twice
zb = .194 + .016 * step(2.45, 2.7, x) + np.interp(q[:, 0], [225, 332, 356, 380, 416, 440, 464, 488, 524, 584, 620, 632, 640, 800, 840, 900, 930, 960], [0, 1, 3, 4, 5, 5.5, 5, 4.6, 4.8, 4, 3.4, 1.4, 0, 0, -.2, -.8, -.3, 0]) / PX
s_low = (zs - z) * K; s_bump = np.where(x > 2.5, (z - .491) * K, 80)
r_l = np.linalg.norm(np.cross(np.c_[x, -y, z] - LIGHT_C, LIGHT_N), axis=1); s_light = np.where((x > 2.6) & (y > .3) & (z > .47), sdf(q, LAMP_HOLE), 80); qs = see(V)[0]; seen = (BODY[2] * (C['eye'] - V)).sum(1) > 0; s_gr = np.where((x > 2.7) & (z > .5), sdf(qs, GRILLE), 80); s_in = np.where((x > 2.7) & (z < .5) & seen, sdf(qs, INTAKE), 80); g = .6
def seq(L): return np.stack(np.broadcast_arrays(*L), 1)      # cut one line after the other: a strip thinner than a cell survives
def cut(M, s):
    V, F, N = M; s = s[:, None] if s.ndim == 1 else s; N = np.c_[N, s]; k = (s[F] <= 0).any(1).all(1); F = F[k]; u = np.unique(F); m = np.zeros(len(V), int); m[u] = np.arange(len(u)); V, F, N = V[u], m[F], N[u]      # faces fully outside one line go first: ten times less to cut
    for i in range(s.shape[1]): V, F, N = clip(V, F, N[:, 3 + i], N)
    return V, F, N[:, :3]
def panel(name, M, s, mat, thick=.022, lift=0., **k): v, f, n = cut(M, s); add(name, *shell(v, f, n, thick, mat, "black" if mat in ("paint", "white") else None, lift), soft=40, **k)
hide = np.where((z > .80) & (x < 1.935) & (y < np.where(x > 1.85, .597, .55)) & (x > -.10), 50., -80.)      # under the cabin: nothing
g_h = g * np.where((q[:, 0] < 658) & (q[:, 1] < 374.7), .6, .5 * step(672, 700, q[:, 0]))      # the joint of the bonnet closes near the cowl, as in the picture
for n_, w_, l_ in (("Body", 1, 1), ("Body_front", -1, 1), ("Body_left", 1, -1), ("Body_front_left", -1, -1)): panel(n_, BODY, seq([V[:, 1] * l_ * K, -s_belt, -s_door + g, -s_hood + g_h, s_low + 1., -s_bump + .9, -s_arch, -s_light, -s_gr - 1, -s_flap + .35, hide, w_ * (x - 1.79) * K]), "paint", **(dict(parent={"Body_front": "Body", "Body_left": "Body", "Body_front_left": "Body_front"}[n_]) if n_ != "Body" else {}))      # wings and nose apart: their reflections need their own triangles
for S, w in (("R", V[:, 1]), ("L", -V[:, 1])):
    panel("Door_" + S, BODY, seq([s_door + g, -s_belt, w * K]), "paint", parent="Body")
    panel("Fuel_flap" if S == "R" else "Fuel_flap_L", BODY, seq([s_flap + .35, w * K]), "paint", parent="Body")
[add("Body_front", *box((1.89, w * .57, .885), (.17, .13, .02), "paint")) for w in (-1, 1)]      # closes the corner between wing, screen and cowl
panel("Hood", BODY, np.maximum(s_hood + g_h, (1.80 - x) * K), "paint", parent="Body_front")
panel("Bumper_front", BODY, seq([s_bump + .9, s_low + 1., -s_arch, -s_in, (2.42 - x) * K]), "paint", parent="Body_front")
s_skirt = np.maximum.reduce([(z - zs) * K + 1.4, (zb - z) * K, -s_arch])
panel("Lip_front", BODY, np.maximum(s_skirt, (WB - x) * K), "trim", lift=-.004, parent="Bumper_front"); panel("Lip_rear", BODY, np.maximum(s_skirt, x * K), "trim", lift=-.004, parent="Body")
for S, w in (("R", V[:, 1]), ("L", -V[:, 1])): panel("Sill_" + S, BODY, seq([s_skirt, -x * K, (x - WB) * K, w * K]), "trim", lift=-.004, parent="Body")
# dark tub behind the gaps, with the wheel wells
v, f = grid(BODY_P[::3, ::3]); f = f if np.sum(np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]) * (v[f[:, 0]] - v.mean(0))) > 0 else f[:, ::-1]; nn = normals(v, f); TUB = (v - nn * .035, f, nn)
bq, qs, bx, by, bz_ = px_of(v), see(v)[0], v[:, 0], np.abs(v[:, 1]), v[:, 2]; t_arch = np.minimum(np.where((by > .5) & (np.abs(bx - WB) < .56), np.hypot(bx - WB - .02, bz_ - .33) - .40, 9), np.where((by > .5) & (np.abs(bx) < .52), np.hypot(bx, bz_ - .33) - .40, 9)) * K; t_l = np.linalg.norm(np.cross(np.c_[bx, -by, bz_] - LIGHT_C, LIGHT_N), axis=1); t_open = np.minimum(np.where((bx > 2.6) & (by > .3), (t_l - .125) * K, 80), np.where(bx > 2.8, np.minimum(sdf(qs, GRILLE), sdf(qs, INTAKE)), 80))
panel("Tub", TUB, seq([-t_arch, (.20 - bz_) * K, (bz_ - .86) * K, -t_open - 2]), "black", .01, parent="Body")
k_ = (y > .45) & (V[:, 1] < 0) & (z < .85); k_ = k_[BODY[1]].all(1); SIDE = (V, BODY[1][k_], BODY[2]); u_ = (np.abs(z - zs) < .006) & (V[:, 1] < 0) & (y > .45); o_ = np.argsort(q[u_, 0]); SEAM = (q[u_, 0][o_], zs[u_][o_])
for S, w in (("R", -1), ("L", 1)):
    for n, xc in (("front", WB + .02), ("rear", 0.)):
        # the wall of the arch starts on the very edge of the wing, read in the picture, and goes straight inwards: one sheet above the seam, one below
        A_ = np.asarray(ARCH_F if n == "front" else ARCH_R); A_ = A_[(A_[:, 1] < (616 if n == "front" else 533)) & (A_[:, 0] > (623 if n == "front" else 246)) & (A_[:, 0] < (832 if n == "front" else 329.5))]; E_ = []
        for a_ in A_:
            try: E_.append(hit(SIDE, *a_)[0])
            except SystemExit: pass
        E_ = np.array(E_); E_ = E_[np.r_[True, np.linalg.norm(np.diff(E_, axis=0), axis=1) > .004]]; D_ = E_ - [xc, 0, .33]; D_[:, 1] = 0; D_ /= np.linalg.norm(D_, axis=1, keepdims=True); sm_ = np.interp(see(E_)[0][:, 0], *SEAM)
        for lo, hi, kind in ((sm_ + .004, 9, "well"), (.198, sm_ - .003, "trim")):
            m_ = np.flatnonzero((E_[:, 2] >= lo) & (E_[:, 2] <= hi))
            for run in np.split(m_, np.flatnonzero(np.diff(m_) > 1) + 1):
                if len(run) > 1: add(f"Well_{n}_{S}", *skin([np.array([[x_, w * y_, z_] for x_, y_, z_ in (p - o * .001 + [0, .0015, 0], [p[0] - o[0] * .001, -.42, p[2] - o[2] * .002], [p[0] + o[0] * .008, -.42, p[2] + o[2] * .008], p + o * .004 + [0, .012, 0])]) * [1, -1, 1] for p, o in zip(E_[run], D_[run])], kind), parent="Tub", soft=30)
        cs = [(math.cos(t), math.sin(t)) for t in np.radians(np.linspace(-15, 195, 30))]; add(f"Well_{n}_{S}", *skin([np.array([(xc + .42 * a, w * v, .33 + .42 * b) for a, b in cs]) for v in (.42, .41)], "black"))
[add("Floor", *box((x_, 0, .240), (w_, d_, .02), "under"), parent="Tub") for x_, w_, d_ in ((1.16, 1.64, 1.52), (1.88, .20, 1.58), (2.45, 1.05, .84), (2.80, .42, .86), (0, .9, .84), (.15, .50, 1.44))]; [add("Floor", *box((x_, y_, z_), w_, "under"), None) for x_, y_, z_, w_ in ((2.79, .575, .24, (.09, .27, .07)), (.15, -.68, .255, (.40, .07, .05)), (.15, .68, .255, (.40, .07, .05)), (2.895, .40, .28, (.10, .12, .03)))]      # stops the sun from slipping between wheel and body

# ---- cabin
V = CABIN[0]; q = px_of(V); y, x, z = np.abs(V[:, 1]), V[:, 0], V[:, 2]; k_side = (y > .45) & (x > -.22); s_wr, s_wf = np.where(k_side & (x < .9), sdf(q, WIN_R), 80), np.where(k_side & (x > .4), sdf(q, WIN_F), 80); s_ws = np.where((x > 1.15) & (z > .96), sdf(q, WIND), 80); s_back = np.maximum((np.abs(y) - .47 + .1 * (z - 1.1)) * K, np.abs(z - 1.19) * K - .15 * K) + np.where(x < .3, 0, 80)
s_low_c = np.where((y > .45) & (x > -.13) & (z < .985), q[:, 1] - np.interp(q[:, 0], *np.array([v for v in BELT if v[1] > 300]).T) - .5, -80); panel("Cabin", CABIN, seq([s_low_c, -s_wr, -s_wf, -s_ws, -s_back]), "white", .025, parent="Body")
SEAL = (CABIN[0] - CABIN[2] * .016, CABIN[1], CABIN[2]); panel("Seal", SEAL, np.where((SEAL[0][:, 0] < .02) & (SEAL[0][:, 2] < .985), 40, (.93 - SEAL[0][:, 2]) * K), "black", .008, parent="Cabin")
panel("Glass_front", CABIN, s_ws + 2.3, "screen", .006, lift=-.003, parent="Cabin"); panel("Glass_rear", CABIN, s_back + 1.5, "glass", .006, lift=-.003, parent="Cabin")
for S, w in (("R", V[:, 1]), ("L", -V[:, 1])): panel("Glass_door_" + S, CABIN, np.maximum(s_wf + 1.1, w * K), "glass", .006, lift=-.003, parent="Cabin"); panel("Glass_quarter_" + S, CABIN, np.maximum(s_wr + 1.1, w * K), "glass", .006, lift=-.003, parent="Cabin")
panel("Roof", ROOF, np.full(len(ROOF[0]), -1.), "white", .02, parent="Cabin")

# ---- small parts, placed on the surfaces by their pixels
def on_body(u, v, lift=0.): return hit(BODY, u, v, lift)
def sweep(P, r, mat, sides=10, flat=1., up=(0, 0, 1.)):
    P = np.asarray(P, float); r = np.full(len(P), r, float) if np.isscalar(r) else np.asarray(r, float); a = 2 * np.pi * np.arange(sides) / sides; return skin([p + (np.cos(a)[:, None] * s + np.sin(a)[:, None] * u * flat) * max(k_, 1e-7) for p, k_, (t, s, u) in zip(P, r, frames(P, lambda _: np.array(up)))], mat)
def pill(P, r, mat, **k): P = smooth(P, 33); t = np.linspace(-1, 1, 33); return sweep(P, r * np.maximum(1 - np.abs(t) ** 14, 1e-4) ** .5, mat, **k)
def mirrored(name, V, F, M, G, **k): both(name + "*", V, F, M, G, **k)
C["axis"] = (np.zeros(3), np.array([0., 1, 0]))
# chrome strip under the windows
P = [hit(CABIN, u, v, .005)[0] for u, v in ((278, 346.1), (281.5, 346.4), (290, 346.9), (310, 348.4), (345, 351.6), (385, 354.3), (420, 356.7), (455, 359.1), (500, 361.9), (545, 363.6), (575, 364.6), (606, 366))]; mirrored("Strip", *sweep(smooth(P, 40), .0042, "chrome", 8), parent="Cabin", soft=60)
# door handle
a, n = on_body(386.4, 397.2, .012); b, _ = on_body(420.2, 401.3, .008); [mirrored("Handle", *turned(on_body(u, v)[0], n, [(-.012, 0), (-.012, .006), (.014, .006), (.014, 0)], "chrome", 10), parent="Door*") for u, v in ((390, 398), (403, 399.8))]; mirrored("Handle", *pill([a, (a + b) / 2 + n * .003, b], .0148, "chrome", sides=16), parent="Door*", soft=60)
# indicator on the wing, lamp in the bumper
def button(u, v, r, mat, dome=.5, ring=None, name=None, parent=None):
    p, n = on_body(u, v); pr = [(-.01, r), (0, r)] + [(r * dome * math.sin(t), r * math.cos(t)) for t in np.linspace(.2, 1.4, 6)] + [(r * dome, 0)]; mirrored(name, *turned(p, n, [(-.01, 0)] + pr, mat, None), parent=parent, soft=50)
    if ring: mirrored(name + "_ring", *turned(p, n, [(-.01, 0), (-.01, ring), (.0035, ring), (.0046, ring - .0008), (.0046, r + .0008), (.004, r), (-.004, r), (-.004, 0)], "chrome", None), parent=parent, soft=50)
button(622.3, 447.3, .0195, "amber", .5, name="Side_repeater", parent="Body_front"); button(850, 568.7, .0285, "amber", .2, .035, name="Fog_lamp", parent="Bumper_front")
# badge
p, n = on_body(954.84, 412.98); n = n + [0.175, -0.187, 0]; n /= np.linalg.norm(n); t = np.array([0, 1., 0]); t -= n * (t @ n); o = np.cross(t, n); a = 2 * np.pi * np.arange(36) / 36; pr = [(0, 1.), (.013, 1.), (.0165, .97), (.0175, .91), (.0165, .85), (.0150, .80), (.0158, .45), (.0165, 0)]; add("Badge", *skin([p + n * (h - .002) + (np.cos(a)[:, None] * t * 0.0282 + np.sin(a)[:, None] * o * 0.0400) * max(r, 1e-6) for h, r in [(-.02, 0), (-.02, 1.)] + pr], "chrome"), parent="Hood", soft=60)
# mirrors
MC, MS = np.array([1.5770, -0.9187, 1.0269]), np.array([.072, .117, .065]); u_, v_ = np.meshgrid(np.linspace(-np.pi / 2, np.pi / 2, 9), np.linspace(0, 2 * np.pi, 16, endpoint=False), indexing="ij"); se = lambda c, e: np.sign(c) * np.abs(c) ** e
P = np.stack([se(np.cos(u_), .74) * se(np.cos(v_), .74), se(np.cos(u_), .74) * se(np.sin(v_), .74), se(np.sin(u_), .74)], -1) * MS; P[..., 0] = np.where(P[..., 0] < 0, P[..., 0] * .55, P[..., 0]); vv, ff = grid(P + MC); mirrored("Mirror", vv, ff, "mirror", None, parent="Mirror_arm*", soft=180)
mirrored("Mirror_arm", *sweep(smooth([(1.5791, -0.85, 0.9831), (1.6147, -0.79, 0.9761), (1.636, -0.746, 0.9796), (1.647, -0.7, 0.988)], 12), [.0225] * 12, "cowl", 14, .8), parent="Cabin", soft=60); mirrored("Mirror_glass", *box(MC + [-.032, 0, 0], (.018, .135, .065), "chrome"), parent="Mirror*")
for n_ in ("Mirror_L", "Mirror_glass_L", "Mirror_arm_L"): q_ = kit.PARTS[n_]["V"]; q_ += np.clip((np.abs(q_[:, 1]) - .70) / .16, 0, 1)[:, None] * ([.0255, .0240, .0021] if n_ != "Mirror_arm_L" else [.0255, .0240, -.0035])      # the far mirror stands 2 cm further out in the picture
# cowl
yy = np.interp(np.sin(np.linspace(-np.pi / 2, np.pi / 2, 61)), [-1, 0, 1], [-.611, 0, .387]); ya = np.abs(yy); xs = pchip([0, .158, .287, .435, .507, .566, .606, .623], [2.127, 2.118, 2.108, 2.087, 2.058, 2.011, 1.952, 1.885])(ya); xb = 1.885 - .02 * (ya / .622) ** 4
add("Cowl", *skin([np.array([(b_, y_, .94), (b_, y_, .9865 + h_), ((b_ + X) / 2, y_, .9825 + h_), (X - .016, y_, .9842 + h_), (X - .006, y_, .9855 + h_), (X - .0012, y_, .9795 + h_), (X, y_, .975 + h_), (X, y_, l_ + .0035), (X - .004, y_, l_), (b_, y_, l_)]) for X, b_, y_, l_, h_ in zip(xs, np.minimum(xb, xs - .024), yy, np.interp(-yy, [.575, .612], [.9535, .925]) - .0055 * step(-.53, -.40, yy) - .009 * step(-.42, -.18, yy) - .004 * step(.05, .38, yy), .003 * step(.25, .387, yy))], "cowl"), parent="Body_front", soft=40)
# wipers
for n_, L_ in (("Wiper_R", ((667, 351.5), (678, 346), (690, 341.2), (702, 338), (715, 336.6), (728, 336.8), (742, 338.2), (760, 341.5))), ("Wiper_L", ((766.5, 351), (769, 344), (774, 337), (781, 330.5), (789, 326.8), (797, 326.6), (804, 330), (810, 335.5)))): p0, n0 = hit(CABIN, *((715, 345) if n_ == "Wiper_R" else (778, 345)), .009); P = [C["eye"] + ray(u, v) * (((p0 - C["eye"]) @ n0) / (ray(u, v) @ n0)) for u, v in L_]; d_ = P[0] - C['eye']; P = [P[0] + d_ / np.linalg.norm(d_) * .035] + P; add(n_, *sweep(smooth(P, 24), .0052, "trim", 8), parent="Cowl", soft=60)
# aerial
r0 = hit(ROOF, 428, 226.5)[0]; add("Aerial", *turned(r0 - [0, 0, .004], (0, 0, 1), [(0, 0), (0, .014), (.012, .012), (.018, .006), (.018, 0)], "trim", 16), parent="Roof", soft=40)
def at_plane(u, v, p): d = ray(u, v); n = np.array([C["eye"][0] - p[0], C["eye"][1] - p[1], 0]); n /= np.linalg.norm(n); return C["eye"] + d * (((p - C["eye"]) @ n) / (d @ n))
tip = at_plane(407.5, 179.5, r0) + 0; add("Aerial", *sweep([r0 + [0, 0, .012], (r0 + tip) / 2, tip], [.0042, .0036, .003], "aerial", 8))

# ---- headlights, grille, air intake, plate: headlamp.py and front.py, sizes read from the picture
import wheel as wheel_, headlamp, front
for S in "RL": headlamp.lamp(S, sizes("headlamp"))
front.front(BODY, sizes("front"))

# ---- wheels: wheel.py builds one at its final weight, wheel.json holds its sizes, read from the picture
P_ = sizes("wheel"); a_ = math.radians(P_["steer"]); ax_ = np.array([math.sin(a_), -math.cos(a_), 0]); off = P_["axis"] - P_["W"] / 2
FR = np.array([WB, -TRACK, P_["R"]]); FL = (FR + ax_ * off) * [1, -1, 1] + ax_ * off + [P_.get("flx", 0), P_.get("fly", 0), 0]
if not os.path.exists("tex/tread_col.png"): wheel_.tread(P_)      # needs Pillow: run kit.py preview once before the build in Blender
wheel_.wheel("Wheel_FR", FR, P_["steer"], False, P_); wheel_.wheel("Wheel_FL", FL, P_["steer"], True, P_, .3, 28, sides=14)      # far side: 14 are enough
for n_, y_, left_, sp_, ca_ in (("Wheel_RR", -TRACK + P_.get("ry", 0), False, P_.get("spin_r", .47), P_.get("cal_r", 17)), ("Wheel_RL", TRACK, True, .3, 13)): wheel_.wheel(n_, (P_.get("rx", 0), y_, P_["R"] + P_.get("rz", 0)), P_.get("toe", 0) * (-1 if left_ else 1), left_, {**P_, "phase": P_.get("phase_r", .1), "calx": P_.get("r_calx", P_["calx"]), "cr1": P_.get("r_cr1", P_["cr1"]), "cspan": P_.get("r_cspan", P_["cspan"])}, sp_, ca_, sides=14 if left_ else None)

# ---- small closers seen in the picture: end of the sill in the wheel arch, white corner beside the cowl, bright trim of the door post
for S, w in (("R", -1), ("L", 1)):
    for n_, a_, b_ in (("front", 1.995, 1.90), ("rear", .416, .51)): a_ > 1 and (add(f"Well_{n_}_{S}", *box((2.02, w * .535, .2203), (.05, .47, .0505), "trim")), add(f"Well_{n_}_{S}", *box((1.99, w * .55, .264), (.045, .50, .042), "well")))
o_ = np.array([1.885, -.635, .955]); f_ = np.array([.39, -.73, .54]); f_ /= np.linalg.norm(f_); q_ = np.array([C["eye"] + ray(u, v) * (((o_ - C["eye"]) @ f_) / (ray(u, v) @ f_)) for u, v in ((621, 358.9), (637.3, 361.2), (637.3, 374.2), (621, 373.2))]); add("Cabin", *skin([q_ - f_ * .012, q_], "white"))
P = [hit(CABIN, u, v, .004)[0] for u, v in ((543.5, 313.6), (553, 322.6), (563, 332), (571.5, 340.4))]; add("Door_post_trim", *sweep(smooth(P, 8), .0022, "chrome", 6), parent="Cabin", soft=60)

q_ = next(h_ for h_ in (hit(CABIN, u, v, 0)[0] for u, v in ((275.5, 360), (277, 359), (279, 358), (282, 357))) if h_ is not None); add("Cabin", *box(q_ + ray(275, 360) * .02, (.03, .03, .03), "white"))
# ---- foot of the nose: pushed back along the lines of sight (the picture does not move, the shadow on the ground does): the shadow is a second view and says how far the foot stands
for n_ in [n_ for n_ in kit.PARTS if n_ in ("Lip_front", "Bumper_front") or n_.startswith("Intake")]:
    V_ = np.asarray(kit.PARTS[n_]["V"], float); r_ = V_ - C["eye"]; r_ /= np.linalg.norm(r_, axis=1, keepdims=True); u_ = np.clip((V_[:, 1] + .40) / .42, 0, 1); z_ = np.clip((.42 - V_[:, 2]) / .13, 0, 1); kit.PARTS[n_]["V"] = V_ + r_ * (sizes("wheel").get("foot", .05) * u_ * u_ * (3 - 2 * u_) * z_ * z_ * (3 - 2 * z_) * (V_[:, 0] > 2.6))[:, None]

# ---- hidden rear, deduced
for S, w in (("R", -1), ("L", 1)): add("Tail_lamp_" + S, *turned((-.555, w * .47, .74), (-1, w * .2, 0), [(-.06, 0), (-.06, .058), (.018, .058), (.028, .045), (.03, 0)], "tail", 32), parent="Body", soft=40)
add("Plate_rear", *box((-.596, 0, .50), (.040, .45, .105), "plate"), parent="Body", bevel=.004)
