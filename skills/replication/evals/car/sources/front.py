"""Grille, air intake and number plate, built at their final weight on the bare nose M = (V, F, N). Outlines in pixels of the picture, sizes in metres."""
import math, numpy as np
import kit
from kit import add, C, ray, see, skin, box
from surf import grid, hit as hit_, round_poly
SEEN = {}
def hit(M, u, v):      # each pixel is looked up once, among the few triangles that cover it
    if SEEN.get("of") is not M[0]: q = see(M[0])[0][M[1]]; SEEN.clear(); SEEN.update(of=M[0], lo=q.min(1) - .01, hi=q.max(1) + .01)
    k = (round(float(u), 2), round(float(v), 2))
    if k not in SEEN: f = ((SEEN["lo"] <= k) & (SEEN["hi"] >= k)).all(1); SEEN[k] = hit_((M[0], M[1][f], M[2]), *k)
    return SEEN[k]
G_OUT = round_poly([(942.3, 460.5), (1057.3, 444.1), (1057.9, 446.8), (1061.4, 453.2), (1065, 461.4), (1067.7, 471.4), (1068.6, 481.6), (1069.6, 482.6), (1069, 484.7), (948.6, 506.5), (947.7, 504), (945.5, 496.8), (944.3, 485.9), (943.2, 473.2), (942.5, 463)], [.6, 1, 1, 5, 6, 6, .6, .6, .8, 1, 1, 8, 10, 10, 1])
G_IN = round_poly([(947.5, 464), (1053.8, 448.5), (1058.2, 452.3), (1061.6, 457.7), (1063.9, 465), (1065.6, 471.4), (1066, 479.3), (1064.7, 481.7), (955, 501), (950.9, 497.3), (949.5, 489.5), (948.2, 478.6), (947.6, 467)], [3, 1.5, 3, 4, 5, 5, 3, 1.5, 1.5, 2, 6, 8, 2])
SLATS = [((946.8, 472.4), (1051.8, 456.8)), ((948, 480.5), (1054.5, 463.9)), ((949.2, 488.3), (1057, 470.9)), ((950.6, 496.1), (1058, 478.3))]
I_OUT = round_poly([(919.3, 585.5), (920, 580.5), (923.2, 570.5), (927.7, 559.5), (931.4, 554.1), (935.9, 550.9), (941, 549.8), (977.7, 545), (1050.5, 529.1), (1072.6, 522.9), (1073.8, 524.6), (1074.6, 533.2), (1074.4, 545), (1073.2, 553.2), (1070.5, 558.6), (1066.8, 561.8), (1051.4, 565.6), (977.7, 584.2), (955.9, 588.2), (932, 591.9), (923.2, 590.9)], [3, 4, 8, 6, 4, 4, 5, 8, 8, 1, 1, 4, 6, 5, 4, 5, 8, 8, 8, 5, 3])
SIZES = dict(hs=(.008, .0012, .001, .02), hr=(.005, .0012, .0005, .02), ht=(.007, .0012, .001, .02), pw=(.8, .1, .4, 1.6), gb=(.002, .0008, -.006, .010), sr=(.0036, .0003, .002, .006), sb=(.012, .002, .002, .035), sx=(0., .6, -4, 4), sv=(0., .3, -2, 2),
    bb=(.020, .003, .002, .05), br=(.0045, .0004, .002, .008), bl=(571.4, .4, 566, 577), be=(563.3, .4, 558, 569), cl=(546.8, .4, 542, 551), ce=(540., .4, 535, 546), fb=(.022, .003, .004, .05), fw=(.0055, .0005, .003, .010), fd=(.016, .003, .004, .04), fx=(0., .4, -3, 3), wall=(.05, .005, .01, .08),
    xp=(3.107, .002, 3.09, 3.13), py=(-.034, .0015, -.05, -.02), pz=(.353, .0015, .34, .365), pl=(.438, .002, .42, .46), ph=(.0945, .0015, .085, .105), pr=(.010, .0015, .002, .02), hl=(.456, .002, .44, .49), hh=(.117, .0015, .10, .13), hz=(0., .0015, -.01, .01), hy=(0., .0015, -.02, .02), hx=(.004, .001, .0, .02), hd=(.066, .006, .02, .12))
def plaque(x, y, z, w, h, r, t, mat, ch=.0015):
    a = np.radians(np.arange(0, 91, 18)); O = []
    for i, (sy, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))): O += [(sy * (w / 2 - r) + r * math.cos(q + i * math.pi / 2), sz * (h / 2 - r) + r * math.sin(q + i * math.pi / 2)) for q in a]
    O = np.array(O); s = lambda k, X: np.c_[np.full(len(O), X), y + O[:, 0] * (1 - 2 * k / w), z + O[:, 1] * (1 - 2 * k / h)]; return skin([s(0, x - t), s(0, x - ch), s(ch, x), s(ch + .003, x)], mat)      # the last ring keeps the big face flat: without it the rounded rim shades it in diagonals
def front(M, P):
    eye = C["eye"]
    def at(u, v, h):
        p, m = hit(M, u, v); d = ray(u, v); return eye + d * (((p + m * h - eye) @ m) / (d @ m)), m
    def back(n, Q, h, up):      # dark sheet behind an opening: rings of the outline shrinking to the middle, following the nose
        o = Q.mean(0); K = [np.array([(lambda p, m: p - m * h)(*hit(M, *(o + (a - o) * k))) for a in Q]) for k in (1, .66, .33, .03)]; W = [x - np.array([.01, 0, 0]) for x in K]; add(n, *skin(K + W[::-1], "black"), parent=up, soft=60)
    # grille: a swept bar round the opening, slats behind it
    c = np.array([1006., 474.8]); PO, PI = np.asarray(G_OUT), np.asarray(G_IN)
    def around(Q, th):
        O = []; A = Q - c; B = np.roll(A, -1, 0); e = B - A
        for t in th: d = np.array([math.cos(t), math.sin(t)]); k0 = d[0] * e[:, 1] - d[1] * e[:, 0]; k0 = np.where(np.abs(k0) < 1e-12, 1e-12, k0); k = (A[:, 0] * e[:, 1] - A[:, 1] * e[:, 0]) / k0; u = (A[:, 0] * d[1] - A[:, 1] * d[0]) / k0; ok = (k > 0) & (u >= -1e-9) & (u <= 1 + 1e-9); O.append(c + d * k[ok].max())
        return np.array(O)
    th = np.unique(np.r_[np.linspace(-np.pi, np.pi, 72, endpoint=False), [math.atan2(*(p[::-1] - c[::-1])) for p in np.r_[PO, PI]]]); th = th[np.r_[True, np.diff(th) > .004]]; R = []
    for a, b in zip(around(PO, th), around(PI, th)):
        side = abs(a[0] - 1006) > 47 and not (a[1] < 463.5 - (a[0] - 942) * .143 or a[1] > 503 - (a[0] - 949) * .181); H = (P["hr"] if a[0] > 1006 else P["hs"]) if side else P["ht"]; (pa, ma), (pb, mb) = at(*a, 0), at(*b, 0); m = ma + mb; m /= np.linalg.norm(m)
        R.append([pa - m * .02] + [pa + (pb - pa) * (1 - math.cos(t)) / 2 + m * (P["gb"] + H * math.sin(t) ** P["pw"]) for t in np.linspace(0, np.pi, 9)] + [pb - m * .025])
    R = np.array(R); add("Grille_frame", *grid(np.concatenate([R, R[:1]])), "chrome", None, parent="Body_front", soft=60)
    back("Grille_back", PO, .050, "Grille_frame")
    for i, (a, b) in enumerate(SLATS, 1):
        a, b = np.array(a) + [0, P["sv"]], np.array(b) + [P["sx"], P["sv"]]; L = np.array([at(*(a + (b - a) * t), -P["sb"])[0] for t in np.linspace(0, 1, 16)]); r = P["sr"]; an = np.radians(np.arange(0, 360, 45)); T = np.gradient(L, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); U = np.array([0, 0, 1.]); W = np.cross(T, U); W /= np.linalg.norm(W, axis=1, keepdims=True)
        add(f"Grille_slat_{i}", *skin([p + r * (np.cos(an)[:, None] * w + np.sin(an)[:, None] * np.cross(w, t)) for p, w, t in zip(L, W, T)], "chrome"), parent="Grille_frame", soft=60)
    # intake
    back("Intake_back", np.asarray(I_OUT), P["wall"] - .004, "Bumper_front")
    # wall of the opening: one ring of quads, the edge of the bumper straight inwards
    E = np.array([[p - m * h for h in (.0015, P["wall"])] for p, m in (hit(M, *a) for a in I_OUT)]); E = np.concatenate([E, E[:1]]); mid = E[:-1].mean((0, 1)); out = E - mid; out[..., 0] = 0; out /= np.linalg.norm(out, axis=-1, keepdims=True); add("Intake_frame", *grid(np.stack([E[:, 0], E[:, 1], E[:, 1] + out[:, 1] * .006, E[:, 0] + out[:, 0] * .006], 1)), "trim", None, parent="Bumper_front", soft=30)
    def bar(a, b, h, r, mat, m=8, lo=1.):
        L = np.array([at(*(np.array(a) + (np.array(b) - a) * t), -h)[0] for t in np.linspace(0, 1, m)]); T = np.gradient(L, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); W = np.cross(T, [0, 0, 1.]); W /= np.linalg.norm(W, axis=1, keepdims=True); an = np.radians(np.arange(0, 360, 45)); add("Intake_grid", *skin([p + r * (np.cos(an)[:, None] * w + np.sin(an)[:, None] * np.cross(w, t)) for p, w, t in zip(L, W, T)], mat), parent="Bumper_front", soft=60)
    bar((920.5, P["bl"] + .55), (974, P["be"] - .35), P["bb"], P["br"], "trim"); bar((1049, P["cl"] + .9), (1072.5, P["ce"] - .6), P["bb"], P["br"], "trim")
    for u, t, b in ((926.8, 563, 591), (941.1, 550, 590), (953.5, 548, 588), (964.5, 546, 586), (1057.7, 527, 565), (1063.4, 525, 563)):
        u += P["fx"]; p = at(u, t, -P["fb"])[0]; e = at(u, b, -P["fb"])[0]; w, d = P["fw"] / 2, P["fd"]; add("Intake_grid", *skin([np.array([z + [0, -w, 0], z + [0, w, 0], z + [-d, w, 0], z + [-d, -w, 0]]) for z in (p, e)], "trim"))
    xp = P["xp"]; add("Plate_holder", *plaque(xp - P["hx"], P["py"] + P["hy"], P["pz"] + P["hz"], P["hl"], P["hh"], .006, P["hd"], "trim", .002), parent="Bumper_front", soft=40); add("Plate", *plaque(xp, P["py"], P["pz"], P["pl"], P["ph"], P["pr"], .010, "plate"), parent="Plate_holder", soft=40)
