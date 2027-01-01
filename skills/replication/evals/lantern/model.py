"""Old oil storm lantern. Z up, axis of the lantern on x = y = 0, bottom rim at z = 0; the two air tubes and the bail lie in the plane y = 0, the filler cap in front (-Y).
1 unit is about 91 pixels. Camera from cam.py (circles and mirrored pairs, .4 px), profile from env.py (outline, .3 px)."""
import os
from kit import *
use("camera.json", image=os.environ.get("REF", "lantern.png")); DETAIL.update(off=.62, bevel=2)
AX = ((0, 0, 0), (0, 0, 1)); O = (0, 0, 0); UP = (0, 0, 1)
MATERIALS.update(
    bronze=dict(base=(.060, .036, .022), metallic=1, roughness=.47, tex="tex/bronze", tile=(6, 3), around=AX),      # tank, chimney, cap: old brown bronze
    tube=dict(base=(.060, .034, .020), metallic=1, roughness=.45, tex="tex/tube", tile=(3, 3), grain=(0, 0, 1)),     # air tubes
    wirework=dict(base=(.085, .055, .028), metallic=1, roughness=.40, tex="tex/wirework", tile=(2, 2)),              # bail, guard, lever, ring
    burner=dict(base=(.045, .032, .022), metallic=1, roughness=.45, tex="tex/burner", tile=(3, 3), around=AX),       # under the globe
    glass=dict(base=(.03, .03, .031), roughness=.2, tex="tex/glass", tile=(6, 3), around=AX, Alpha=.82))      # one matter, both skins: each lets 18 % through
GLASS = os.environ.get("GLASS", "1") == "1"

def ring(prof, mat, n=None, off=None):      # turned and OPEN in the middle: turned() closes its ends with a disc
    n = n or sides_for((0, 0, prof[0][0]), max(r for _, r in prof), off or DETAIL["off"]); return loop([[(r * math.cos(q), r * math.sin(q), z) for z, r in prof] for q in 2 * np.pi * np.arange(n) / n], mat)

# ---- tank: rolled rim, sloping wall, bead, groove, dome, stepped plate
DOME = [(1.355, 1.848), (1.42, 1.765), (1.52, 1.665), (1.62, 1.535), (1.70, 1.35), (1.735, 1.15), (1.74, 1.075)]
def dome(r): return float(np.interp(r, [q for _, q in DOME[::-1]] + [1.905], [z for z, _ in DOME[::-1]] + [1.27]))
add("Tank", *turned(O, UP, [(.03, 1.98), (-.012, 2.03), (-.018, 2.07), (.0, 2.098), (.045, 2.108), (.085, 2.10), (.115, 2.082), (.15, 2.068), (.28, 2.062), (.42, 2.032), (.55, 1.988), (.63, 1.962), (.70, 1.957), (.84, 1.96), (.89, 1.958), (.935, 1.942), (.975, 1.918), (1.02, 1.906), (1.10, 1.903), (1.20, 1.907), (1.255, 1.905), (1.30, 1.888)]
    + DOME + [(1.755, 1.068), (1.782, 1.062), (1.792, 1.04), (1.795, .98), (1.80, .60)], "bronze", rings=.3), soft=40)

# ---- burner: neck, dish, dome with its slot, flat wick tube
add("Burner", *turned(O, UP, [(1.78, .895), (1.815, .893), (1.842, .885), (1.858, .862), (1.872, .835), (1.895, .822), (1.918, .812), (1.945, .79), (2.0, .771), (2.12, .762), (2.30, .757), (2.40, .748), (2.462, .74), (2.475, .80), (2.487, .92), (2.52, 1.035), (2.585, 1.125), (2.665, 1.187), (2.725, 1.214), (2.755, 1.232), (2.785, 1.236), (2.805, 1.222), (2.808, 1.20), (2.79, 1.182), (2.72, 1.155), (2.65, 1.09), (2.615, 1.0), (2.60, .80), (2.60, .52)],
    ["bronze"] * 23 + ["burner"] * 5, rings=.3), parent="Tank", soft=40)
def cap_(a, t, d):
    r = [(2.58, .485), (2.86, .485), (2.96, .472), (3.05, .435), (3.12, .375), (3.18, .27), (3.215, .14), (3.222, .02)]; z = [q[0] for q in r]; s = np.array([q[1] for q in r]); k = float(np.interp(a, z, s)) - d; q = math.radians(t); return np.array([k * math.cos(q), k * math.sin(q), a])
add("Burner", *turned(O, UP, [(2.56, .485), (2.84, .485), (2.95, .474), (3.04, .44), (3.115, .378), (3.175, .28), (3.21, .15), (3.22, .03)], "burner"), soft=60)
W = math.radians(13); wu, wv = np.array([math.cos(W), math.sin(W), 0]), np.array([-math.sin(W), math.cos(W), 0])
def slab(c, a, b, z0, z1, mat): c = np.array(c, float); return loft([[c + s * a * wu + t * b * wv + [0, 0, z] for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for z in (z0, z1)], mat)
add("Burner", *slab((0, 0, 0), .245, .055, 3.10, 3.60, "burner"))

BD = [(2.56, .485), (2.84, .485), (2.95, .474), (3.04, .44), (3.115, .378), (3.175, .28), (3.21, .15), (3.22, .03)]
def on_dome(x, y):
    e, d = C["eye"], ray(x, y); d = d / np.linalg.norm(d); t = np.linspace(60, 68, 16000); Q = e + t[:, None] * d; i = np.nonzero(np.hypot(Q[:, 0], Q[:, 1]) < np.interp(Q[:, 2], [z for z, _ in BD], [r for _, r in BD], right=0))[0]; return Q[i[0]]
SL = np.array([on_dome(x, y) for x, y in ((274, 917), (268, 919.5), (261, 927), (255.5, 936), (254, 942), (257, 943.5), (262, 938), (269, 929), (276, 921))])
for m in (1, -1): add("Burner", *wire(SL * [m, m, 1], .014, "burner", sides=5), soft=70)

# ---- chimney: neck with four air slots, shoulder, body, bell, dome, collar over the glass
add("Chimney", *turned(O, UP, [(5.60, .9), (5.60, 1.12), (5.42, 1.165), (5.405, 1.19), (5.402, 1.215), (5.415, 1.229), (5.44, 1.231), (5.475, 1.224), (5.52, 1.215), (5.545, 1.195), (5.56, 1.172), (5.60, 1.166), (5.67, 1.166), (5.735, 1.150), (5.80, 1.10), (5.86, 1.035), (5.905, .965), (5.93, .925), (5.96, .912), (6.20, .912), (6.36, 1.30), (6.395, 1.49), (6.405, 1.512), (6.425, 1.525), (6.45, 1.525), (6.475, 1.51),
    (6.50, 1.488), (6.55, 1.43), (6.64, 1.346), (6.74, 1.268), (6.85, 1.216), (6.98, 1.176), (7.15, 1.153), (7.33, 1.15), (7.355, 1.163), (7.385, 1.166), (7.412, 1.156), (7.432, 1.142), (7.48, 1.141), (7.88, 1.142), (7.98, 1.133), (8.055, 1.108), (8.105, 1.06), (8.145, .985), (8.165, .90), (8.175, .83), (8.20, .80), (8.30, .795), (8.31, .60)], "bronze", rings=.3), parent="Burner", soft=42)
RV = .851
def vent(a, t, d): q = math.radians(t); r = RV - d - (.012 if a < 8.2905 or a > 8.6595 else 0); return np.array([r * math.cos(q), r * math.sin(q), a])
def hole(c, h=30.5, z0=8.437, z1=8.572, k=2.2): return [(z0, c - h + k), (z0, c + h - k), (z0 + .03, c + h), (z1 - .03, c + h), (z1, c + h - k), (z1, c - h + k), (z1 - .03, c - h), (z0 + .03, c - h)]
add("Chimney", *hollow(vent, [8.283, 8.298, 8.655, 8.668], [i * 7.5 for i in range(48)], [(hole(c), .12, (.98, .98)) for c in (45, 135, 225, 315)], "bronze"), soft=40)

# ---- cap and its wire ring
add("Cap", *turned(O, UP, [(8.64, .80), (8.64, 1.18), (8.632, 1.235), (8.638, 1.258), (8.66, 1.268), (8.715, 1.268), (8.748, 1.260), (8.768, 1.24), (8.785, 1.19), (8.832, 1.03), (8.848, .965), (8.868, .935), (8.90, .92), (8.925, .905), (8.948, .885), (8.964, .855), (8.974, .80), (8.984, .60), (8.988, .05)], "bronze", rings=.3), parent="Chimney", soft=38)
Y = -.05
add("Cap", *wire([(-.232, -.055, 9.03), (.232, -.055, 9.03)], .062, "wirework", sides=10), soft=60)
add("Cap", *prism([(-.235, -.06, 8.975), (.235, -.06, 8.975), (.235, -.185, 8.975), (-.235, -.185, 8.975)], (0, 0, .022), "wirework"))
HR = [(0, 9.03), (.20, 9.03), (.262, 9.032), (.325, 9.085), (.39, 9.15), (.462, 9.215), (.488, 9.29), (.513, 9.42), (.555, 9.67), (.581, 9.835), (.575, 9.90), (.537, 9.957), (.38, 10.085), (.19, 10.222), (.10, 10.268), (0, 10.284)]
add("Ring", *wire([(-x - .014, Y, z) for x, z in HR[1:]] + [(x - .014, Y, z) for x, z in HR[-2:0:-1]], .040, "wirework", sides=8), parent="Cap", joint=(0, Y, 9.03), soft=60)

# ---- air tubes: pressed in two halves, a raised seam in front and behind; they end on the dome, in a flattened foot
RT = .300
MID = [(1.05, 7.295), (1.40, 7.293), (1.535, 7.255), (1.655, 7.175), (1.755, 7.06), (1.832, 6.93), (1.870, 6.78), (1.910, 6.45), (2.265, 3.10), (2.310, 2.68), (2.330, 2.45), (2.308, 2.23), (2.238, 2.035), (2.122, 1.89), (1.985, 1.79), (1.845, 1.72), (1.655, 1.655)]
MID_R = MID[:3] + [(1.672, 7.188), (1.776, 7.072), (1.848, 6.935), (1.874, 6.78), (1.909, 6.45)] + [(2.265, 3.10), (2.303, 2.70), (2.313, 2.48), (2.283, 2.265), (2.205, 2.075), (2.095, 1.925), (1.965, 1.815), (1.84, 1.733), (1.655, 1.66)]
A_ = [-7, -4, 4, 7, 27, 47, 67, 90, 113, 133, 153, 173, 176, 184, 187, 207, 227, 247, 270, 293, 313, 333]      # degrees from the front; 0 and 180: the seams
def tube_(s):
    P = np.array(MID if s < 0 else MID_R); k = [i for i, p in enumerate(P[:-1]) if p[0] > 1.9 and 1.7 < P[i + 1][1] < 2.3]; M_ = [(9 * (P[i] + P[i + 1]) - P[i - 1] - P[min(i + 2, len(P) - 1)]) / 16 for i in k]; P = np.insert(P, [i + 1 for i in k], M_, axis=0); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); L = []
    for (x, z), (tx, tz) in zip(P, T):
        n = np.array([-tz, 0, tx]); L.append([np.array([x, 0, z]) + (RT + (.017 if g in (-4, 4, 176, 184) else 0)) * (math.cos(math.radians(g)) * np.array([0, -1, 0]) + math.sin(math.radians(g)) * n) for g in A_])
    for i, ((x, z), (tx, tz)) in enumerate(zip(P, T)):
        w = max(0, (1 - abs(z - 6.95) / .28) * (s < 0), 1 - abs(z - 2.66) / .36 if s < 0 else 1.35 * (1 - abs(z - 2.5) / .48)) if x > 1.7 else 0; n = np.array([-tz, 0, tx])
        L[i] = [p + n * .032 * w * max(0, -math.sin(math.radians(g))) for p, g in zip(L[i], A_)]      # inner side of the two bends
    d = np.array([-.94, 0, -.34]); last = L[-1]; cut = []
    for p in last: k = ((1.485 - p[0]) * .44 + (1.654 - p[2])) / (d[2] + .44 * d[0]); cut.append(p + d * k)       # plane z = 1.654 - .44 (x - 1.485), along the tube
    L[-1] = cut; X0, X1 = min(p[0] for p in cut), max(p[0] for p in cut); foot = []
    for p in cut: x, y = 1.02 + .82 * (p[0] - X0) / (X1 - X0), p[1] * 1.02; foot.append(np.array([x, y, dome(math.hypot(x, y)) - .015]))
    L.append([np.array([p[0], p[1], q[2] + .05 if q[2] + .05 < p[2] else p[2] - .004]) * .5 + q * .5 for p, q in zip(cut, foot)]); L.append(foot); L.append([q - [0, 0, .06] for q in foot]); return [[q * [s, 1, 1] for q in r] for r in L], foot
for s, n in ((-1, "Tube_L"), (1, "Tube_R")):
    L, foot = tube_(s); add(n, *loft(L, "tube"), parent="Chimney", soft=44)
    fl = [(s * (math.sqrt(1.143 ** 2 - (.318 * math.sin(q)) ** 2) + .012), .318 * math.sin(q), 7.295 + .318 * math.cos(q)) for q in 2 * np.pi * np.arange(20) / 20]
    add(n, *wire(fl, .024, "tube", True, sides=5), soft=70)
    add(n, *wire([q * [s, 1, 1] + [0, 0, .018] for q in foot][::2], .020, "tube", True, sides=5), soft=70)

# ---- filler: cap on a threaded neck, tilted 15 degrees to the front, over the edge of the dome
C0, FN = np.array([-.01, -1.598, 1.904]), np.array([0, -.2697, .9629])
cap = [(-.30, .34), (-.30, .372), (-.262, .385), (-.225, .372), (-.20, .38), (-.178, .40), (-.172, .436), (-.12, .452), (-.045, .468), (-.018, .477), (0, .468), (.004, .45), (-.004, .43), (-.022, .395), (-.030, .37), (-.030, .05)]
add("Filler_cap", *turned(C0, FN, cap, "bronze", sides=40, rings=.3), parent="Tank", joint=C0 - FN * .2, soft=40)
add("Tank", *turned(C0, FN, [(-.75, .33), (-.42, .355), (-.385, .372), (-.35, .358), (-.29, .355), (-.285, .30)], "bronze", sides=32), soft=40)
fu = np.array([1., 0, 0]); fw = np.cross(FN, fu); bead_ = []
for q in 2 * np.pi * np.arange(30) / 30:
    p = C0 + .405 * (math.cos(q) * fu + math.sin(q) * fw); k = next(i for i in range(900) if (p - FN * i * .001)[2] < dome(math.hypot(*(p - FN * i * .001)[:2]))); bead_.append(p - FN * (k * .001 - .012))
add("Tank", *wire(bead_, .030, "bronze", True, sides=6), soft=70)

# ---- wick knob: rod out of the neck, wheel with two rims
az = math.radians(-30.5); kd = np.array([math.cos(az), math.sin(az), 0]); ZK = 2.046; K0 = np.array([0, 0, ZK])
add("Knob", *wire([K0 + kd * .70, K0 + kd * 1.97], .037, "wirework", sides=8), parent="Burner", joint=K0 + kd * .76, soft=60)
add("Knob", *turned(K0, kd, [(1.935, .05), (1.922, .20), (1.910, .235), (1.915, .268), (1.936, .286), (1.954, .272), (1.963, .276), (1.972, .272), (1.990, .286), (2.011, .268), (2.016, .235), (2.004, .20), (1.991, .05)], "wirework", sides=28, rings=.2), soft=50)
add("Burner", *wire([facing(361, 1021, "y", -.40), facing(361.5, 1031, "y", -.42), facing(367, 1036, "y", -.46)], .018, "bronze", sides=5), soft=70)

# ---- guard of the globe: two crossed wires, each round both sides; the same wire mirrored
GA = np.array([(-1.392, 0, 5.295), (-1.355, -.34, 5.19), (-1.165, -.80, 4.985), (-.679, -1.518, 4.627), (-.006, -1.746, 4.037), (.314, -1.663, 3.787), (.675, -1.415, 3.466), (.715, -1.35, 3.40), (.80, -1.03, 3.05), (.86, -.84, 2.80)])
GF = GA.copy(); GF[0], GF[1], GF[2] = facing(167.8, 749.5, "y", 0), facing(178.2, 761, "y", -.34), facing(206, 785.5, "y", -.80)      # front half of the first wire: an open round loop at its left end
GB = np.vstack([[(-1.335, 0, 5.165), (-1.322, -.34, 5.10), (-1.185, -.80, 4.945)], GA[3:]])      # the second wire stands a little lower
def guard(m):
    q, f = (GA, GF) if m > 0 else (GB, GB); P = np.vstack([q[:0:-1] * [1, -1, 1], f]); return smooth(P, 43) * [m, 1, 1]
for m, n in ((1, "Guard_A"), (-1, "Guard_B")): add(n, *wire(guard(m), .038, "wirework", sides=6), parent="Burner", soft=70)

# ---- lever: rod under the dish, crank to the right tube, spring hook on the left one
def P_(L): return [facing(x, y, "y", v) for x, y, v in L]
add("Lever", *wire(smooth(np.array(P_([(352, 970, 0), (380, 969, 0), (400, 968.5, 0), (432, 967, 0), (438, 965.5, 0), (442, 959, -.01), (449.5, 938, -.05), (453.5, 923, -.10), (459.5, 915, -.17), (468.5, 912.5, -.27), (477, 916, -.35), (482.5, 924, -.37), (487.5, 930.5, -.38), (494, 931.5, -.38), (512, 929, -.38)])), 34), .046, "wirework", sides=7), parent="Burner", soft=60)
c = facing(506, 929, "y", -.375); add("Lever", *turned(c, (1, 0, 0), [(-.03, .04), (-.028, .095), (0, .108), (.028, .095), (.03, .04)], "wirework", sides=14), soft=50)
add("Lever", *wire(P_([(212, 980.4, 0), (100, 986.5, 0)]), .041, "wirework", sides=8), soft=60)
add("Hook", *wire(smooth(np.array(P_([(100, 953, 0), (118, 949, 0), (127, 945, 0), (130.3, 936, 0), (139.6, 899, 0), (148, 864, 0), (149.6, 853, -.02), (145.5, 846.5, -.05), (138, 845, -.10), (129, 847, -.19), (121, 853, -.29), (118.5, 860, -.335), (121.5, 869, -.33), (127, 879, -.31), (131.5, 885, -.30)])), 32), .047, "wirework", sides=8), parent="Tube_L", soft=60)
add("Hook", *bead(66.5, 969, 0, 5.5, 12, "wirework"), soft=60)

# ---- bail
BH = [(2.02, 6.885), (2.15, 6.88), (2.225, 6.89), (2.268, 6.93), (2.278, 7.0), (2.252, 7.20), (2.165, 7.90), (2.035, 9.01), (1.930, 9.86), (1.854, 10.52), (1.803, 10.92), (1.788, 11.008), (1.770, 11.093), (1.748, 11.174), (1.720, 11.25), (1.688, 11.332), (1.653, 11.408), (1.568, 11.569), (1.475, 11.716), (1.340, 11.878), (1.162, 12.045), (.922, 12.217), (.68, 12.341), (.565, 12.384), (.487, 12.422), (.403, 12.486), (.315, 12.572), (.21, 12.645), (.10, 12.684), (0, 12.690)]
add("Bail", *wire([(-x, 0, z) for x, z in BH] + [(x + .012 * (11.2 < z < 12.4), 0, z + .012 * (11.2 < z < 12.4)) for x, z in BH[-2::-1]], .051, "wirework", sides=8), parent="Tube_L", joint=(0, 0, 6.885), soft=60)

# ---- glass: a real wall, two skins; the outer one clear, the inner one smoky (what is behind the globe is much darker than what is in it)
if GLASS:
    G = [(5.50, 1.09), (5.2, 1.222), (4.98, 1.338), (4.78, 1.416), (4.5, 1.480), (4.2, 1.511), (3.75, 1.530), (3.60, 1.518), (3.42, 1.465), (3.2, 1.352), (2.97, 1.230), (2.75, 1.08)]
    I_ = [(z, r - .054) for z, r in G[:1] + G[2:5] + G[6:9:2] + G[10:]]
    add("Globe", *ring(I_[::-1] + G, ["glass"] * (len(G) + len(I_)), 40), parent="Burner", soft=60)
