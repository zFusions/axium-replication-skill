"""One headlight, built at its final weight: chrome bezel, white bowl, steel ring, dark eye, and the solid domed glass in front that bends all of it. Sizes in metres along the axis n, read from the picture by fit_look.py."""
import math, numpy as np
import kit
from kit import add, turned
from surf import grid
C0, YAW, PITCH = np.array([2.9162, -.5629, .6145]), 14.07, 3.72
SHELL = np.array([(-.1000, .0800), (-.0700, .0980), (-.0500, .1116), (-.0300, .1221), (-.0100, .1253), (.0040, .1261), (.0140, .1251), (.0240, .1237), (.0340, .1206), (.0405, .1160), (.0425, .1116)])
SIZES = dict(cx=(0, .0012, -.02, .02), cy=(0, .0012, -.02, .02), cz=(0, .0012, -.02, .02), yaw=(14., .7, 6, 24), pitch=(3.7, .7, -3, 10),
    bs=(1., .006, .95, 1.06), nose=(1., .04, .7, 1.4), bi=(.1015, .0008, .094, .108), lipw=(.0095, .0008, .004, .016),
    gx=(.024, .002, .0, .045), gh=(.014, .002, -.01, .07), gt=(.012, .002, .003, .04), gb=(.0, .002, -.07, .03), shell_=(0., .1, 0, 1), ior=(1.45, .03, 1.2, 1.7),
    dz=(-.030, .003, -.09, .02), de=(.008, .003, -.02, .03), dp=(2., .15, 1.0, 4.), s0=(.047, .001, .040, .058), s1=(.062, .001, .048, .090), sx=(-.004, .002, -.04, .06), sy=(-.018, .003, -.06, .05),
    sb=(.002, .0015, -.02, .02), bw=(.006, .002, .0, .03), st=(.0, .0008, -.006, .006),
    sp=(.5, .05, .1, 1.), wg=(.99, .01, .9, 1.05), wb=(.96, .01, .8, 1.05), tr=(.5, .1, .1, 1.),
    rb=(.075, .001, .055, .095), cz_=(.0, .002, -.043, .03), lb=(.002, .001, -.01, .04),
    yaw2=(0., 1., -16, 40), pitch2=(2., 1., -12, 14), eo=(.006, .0015, -.02, .05), eu=(0., .0012, -.02, .02),
    ex=(-.004, .002, -.05, .07), er=(.0425, .0008, .036, .050), ed=(.020, .002, .004, .043), wr=(.0045, .0005, .001, .016), em=(2.2, .15, 1., 5.), rs=(.05, .01, .0, .4), rl=(.02, .02, .0, .3), trimw=(.0025, .0006, .0004, .008))
def lamp(side, P):
    m = 1 if side == "R" else -1; a, b = math.radians(P["yaw"]), math.radians(P["pitch"]); n = np.array([math.cos(a) * math.cos(b), -m * math.sin(a) * math.cos(b), math.sin(b)]); c = (C0 + [P["cx"], P["cy"], P["cz"]]) * [1, m, 1]; t = lambda pr, mat, s: turned(c, n, pr, mat, s); N, G = None, kit.sides_for(c, P["bi"])
    a, b = math.radians(P["yaw2"]), math.radians(P["pitch2"]); n2 = np.array([math.cos(a) * math.cos(b), -m * math.sin(a) * math.cos(b), math.sin(b)]); o_ = np.array([n[1], -n[0], 0]) * m; o_ /= np.linalg.norm(o_); c2 = c + o_ * P["eo"] + np.array([0, 0, P["eu"]]); t2 = lambda pr, mat, s: turned(c2, n2, pr, mat, s)      # the projector looks straight ahead and sits a little outwards
    S = SHELL * [1, P["bs"]]; S[:, 0] = np.where(S[:, 0] > 0, S[:, 0] * P["nose"], S[:, 0]); x1, ri = S[-1, 0], P["bi"]; q = P["lipw"]; ang = np.linspace(20, 90, 4)
    add("Headlight_" + side, *t([(-.10, 0)] + [tuple(v) for v in S] + [(x1 - q * (1 - math.cos(math.radians(g))), S[-1, 1] - (S[-1, 1] - ri) * math.sin(math.radians(g))) for g in ang] + [(-.045, ri), (-.045, 0)], "chrome", N), parent="Body_front", soft=50)
    rd = ri - .0006; w = P["trimw"]; rb = P["rb"]; lm = np.linspace(0, 1, 7); cup = [(P["dz"] + (P["cz_"] - P["dz"]) * v ** P["dp"], P["s0"] + (rb - P["s0"]) * v) for v in np.linspace(1, 0, 13)]
    add("Headlight_bowl_" + side, *t([(-.0435, rb), (-.044, rd)] + [(P["de"] + P["lb"] * math.sin(math.pi * v), rd + (rb - rd) * v) for v in lm] + [(-.0435, rb)], "lamp", N), parent="Headlight_" + side, soft=60)      # the ring that gives the light
    add("Headlight_ring_" + side, *t([(P["dz"] - .004, 0), (P["dz"] - .004, rb + .0004), (P["cz_"], rb + .0004)] + cup + [(P["dz"], 0)], "steel", N), parent="Headlight_" + side, soft=50)      # polished cup: the lines inside the lamp are what it reflects
    x0, x1 = P["de"] - .004, max(P["gx"] - P["gt"] - .0005, P["de"] + .001); e1 = np.cross(n, [0, 0, 1.]); e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1); g = 2 * np.pi * np.arange(G) / G; ring = [c + n * x + r * (np.cos(g)[:, None] * e1 + np.sin(g)[:, None] * e2) for x, r in ((x0, rd - .001), (x0, rd + .0003), (x1, rd + .0003), (x1, rd - w), (P["de"] + .0005, rd - w), (x0, rd - .001))]
    add("Headlight_bowl_" + side, *grid(np.array(ring)), "trim", None)
    r = P["er"]; ex = P["ex"]; W = P["wr"]; add("Headlight_ring_" + side, *t2([(min(ex, P["dz"]) - .006, 0), (min(ex, P["dz"]) - .006, r + W)] + [(ex + .002 + W * P["tr"] * math.sin(v), r + W / 2 + W / 2 * math.cos(v)) for v in np.radians([0, 45, 90, 135, 180])] + [(ex - .004, r - .0002), (ex - .004, 0)], "steel", N))
    add("Headlight_eye_" + side, *t2([(ex - .006, 0), (ex - .006, r)] + [(ex + P["ed"] * math.sin(v), r * math.cos(v)) for v in np.linspace(.02, 1.5, 11)] + [(ex + P["ed"], 0)], "eye", N), parent="Headlight_ring_" + side, soft=60)
    rg = ri - .0004; u = np.linspace(1, 0, 13); front = [(P["gx"] + P["gh"] * (1 - v * v), rg * v) for v in u]; back = [(P["gx"] - P["gt"] - (P["gb"] - P["shell_"] * P["gh"]) * (1 - v * v), rg * v) for v in u[::-1]]
    add("Headlight_glass_" + side, *t(back + front, "lens", N), parent="Headlight_" + side, soft=40)
def materials(P): return dict(eye={"Base Color": (.004, .005, .007), "Roughness": .02, "Metallic": 0, "Specular IOR Level": P["sp"]}, lens={"IOR": P["ior"], "Roughness": 0.}, lamp={"Emission Strength": P["em"], "Emission Color": (1, P["wg"], P["wb"])}, steel={"Roughness": P["rs"]})
