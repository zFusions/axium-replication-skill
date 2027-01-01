"""Building kit: you write only model.py (parts and colours), the rest is done: closed pieces, joints, parents, atlas, export, fast preview.
python kit.py preview model.py out.png [x0,y0,x1,y1 zoom] [--ids ids.png]     seconds, no Blender, no queue: reference | model | from the right | from behind, and DEPTH of each big piece against "depth" of state.json: LOOK at the side from the first preview, thickness cannot be added at the end. Magenta: a face turned inside out. --ids: map for edges.py. Shape and place only: metal shows flat and pale, no reflection here
blender -b --factory-startup --python-exit-code 1 -P kit.py -- build model.py out-folder     model.glb, model.blend, plain.png (atlas "atlas"), joints.json
python kit.py preview model.py out.png x0,y0,x1,y1 [x0,y0,x1,y1 ...] 9 --lines     the picture enlarged | the same with the edges of the model on it (magenta: end of a part, green: fold): every corner of the picture must have its line. Several zones at once, on one sheet: give them all, at each loop
The whole preview also says OUTLINE: where each part is really off the picture, side, px, box (edges.py), worst first; and the place of each BAD EDGE and SAW TOOTH
python kit.py pixel camera.json at=0,0,0 along=1,0,0 [out=0,-1,0] [plane=0] [round=.76] x,y x,y ...     before model.py exists: where these pixels fall on that plane, or on that cylinder. See Frame
python kit.py sides model.py out.png [Part,Part] [alone]   four large views round a part (alone: without what covers it): its joints from the sides and behind. Before the first render, for each plate, guard, visor, collar
python kit.py geo model.py geo.npz     what shadow.py needs, without Blender: change a depth, geo, shadow.py, keep the depth whose shadow overlaps most
python kit.py state model.py state.json     writes the box, material and carrier of every part that the inventory does not have yet: list the 15 main ones by hand first, then let it add the locks and rivets
python kit.py axis model.py [pair on the ground]     symmetry plane from the pairs of points in PAIRS, with the error of each pair

model.py, next to camera.json (camera.py):
  from kit import *
  use("camera.json", image="reference.png")
  COLORS.update(skin=(50,48,60), gold=(224,118,50))          0 to 255 as seen: one flat colour per face in the atlas
  LIGHT.update(inside="steel", edge="brow")      colours that are only light: a hollow in the shade, an edge that catches the sun. The model gets the second one, the first goes to the light layer (out/light.npz)
  MATERIALS.update(steel=dict(base=(.67,.64,.6), metallic=1, roughness=.3))      linear values, real material, any Principled input by its name too
  MATERIALS.update(hair=dict(base=[(0,(.12,.02,.09)),(.45,(.3,.05,.12)),(1,(.85,.35,.15))], roughness=.3))      several colours: soft gradient from root to tip of a lock or tube
  MATERIALS.update(oak=dict(base=(.1,.07,.05), roughness=.6, tex="tex/oak", tile=(6.4,3.2), origin=(-4.8,0,0), grain=(1,0,0)))      wood, cast iron, rust: pictures drawn by texture.py, laid by themselves; around=(centre, axis) instead of grain for a barrel
  model.py runs in the Python of Blender too: NumPy only, neither SciPy nor PIL (preview warns)
  RECOLOUR.update(paint=(30,90,200))      LATER, when someone wants another colour: 0 to 255, by the name in COLORS or MATERIALS. Grain, scratches and rust stay, `--build` is enough, the colours read on the picture are never touched. Empty for the 1:1
  PAIRS.update(horn=((385,98),(432,98)), eye=((407,211),(434,211)))      same point on the left and the right OF THE PICTURE, 8 or more: exact depth of a symmetric subject, whatever its angle
  symmetry(floor="boot")     floor: the pair that stands on the ground, it gives the distance. No such pair: C["distance"] = 20 (any number, it only sets the size), then symmetry(). then pair("horn") gives the 3D point of the right one, flip(point) the left one
  add("Torso", *solid([("skin", [(388,246,2.7), (424,247,2.6), ...]), ...], depth=2.4, thick=.9))
  both("Wing*", *solid(...), parent="Torso", peg=True)       Wing_R as traced, Wing_L mirrored
Shapes, all closed. A point is (x, y) or (x, y, depth): pixels of the reference, depth along the look of the world, axis Y by default (LOOK).
  solid(facets, depth, thick, shrink=.85, holes=(), relief=1, back=None, deepest=None)     holes=[(0, [(x, y), ...])]: an opening through facet number 0, inside its outline. facets traced one by one, one per plane you see, welded by equal numbers. The hidden back has the same planes and colours as the front, bulging the other way: relief=.3 flatter, -1 parallel sheet (cape). back: one colour or one per facet. deepest: nothing goes behind that depth (body in front of a cape)
  other_side("AxeCross")                                the same ornament on the hidden face of its parent: cross of an axe, stripe of a wing, rivets, rim. See references/back.md
  tube(points, materials, sides=6, squash=1)            horn, limb, handle: (x, y, depth, radius in pixels)
  lock(points, widths, material, out=centre, thick=.35, sides=4, rings=8)      lock of hair, feather, tentacle: middle line, widths in pixels from root to tip, wide side facing away from the point "out"
  link(x, y, depth, dx, dy, a, b, e, p, turn, material)      chain link, see trace.py
  turned(centre, axis, profile, material)               wheel, barrel, bottle: 3D centre and axis, profile [(along, radius), ...]. Sides and rings: as few as the picture allows. sides=24 to force
  wire(points, radius, material, closed=False)          rod, hook, handle, cable through 3D points; radius one or one per point
  hoop(centre, u, v, a, b, radius, material)            ring, eye, chain link: u, v its two directions, a, b its half sizes. A chain: one hoop per link, every second one turned a quarter
  hooked(A, B)      -> (True, gap): do two links really hold each other? The picture cannot tell, the side view can
  stud(at, axis, radius, height, material)              rivet, nail, bolt head
  coil(tops, lows, "y", value, radius, material)       phone cord, spring: one point per turn on its upper edge, one on its lower edge, read on trace.py grid (a black cord is lightened there)
  trace_wire(pixels, "x", value, radius, material, crop=(1, 0, 0))      hook or bent rod traced on the picture, on the plane x = value; crop=(zoom, left, top) when it was traced on an enlarged crop
  object square to the world: C["axis"] = (np.zeros(3), np.array([0, 1., 0])) and both("Wheel*", ...) mirrors it across y = 0
  sides_for(centre, radius)                             the same count for a tube, a ring, a link of your own: never a number by habit, that is where the 20,000 triangles go
  DETAIL.update(off=.8)                                 ONE lever for all of them: pixels allowed between the flat sides and the true curve (.45). Raise it until the build says "under 20,000", then give back to what the eye goes to: turned(..., off=.4)
  loft(sections, material)                              torso, bag, simple body: lists of 3D points, same count each, in order
  box(centre, size, material, turn=0)                   3D
  prism(outline, by, material, ends=None)               board, bracket, strap: a flat outline of 3D points pushed by the vector `by`; ends: another material for its two faces
  facing(x, y, "y", -1.47)                              the 3D point seen at that pixel on the plane y = -1.47: once a face is placed, trace on it everything it carries
  F = Frame(at, along, out=None)      a tilted battery, a barrel that lies, a slanted plate. F(a, b, c): its 3D point; F.on(x, y, c): (a, b) of a PIXEL on the plane c in front; F.round(x, y, r): (a, degrees) of a pixel on the cylinder of radius r round it; F.polar(a, degrees, r): the 3D point. Before model.py exists: `kit.py pixel`
  hollow(S, A, T, holes, material)      turned, lofted or any round body with REAL flutes, slots, grooves, vents, pockets, or ribs (depth under 0); slot(a0, a1, t, half, ends) draws their outline
  carve(shape, holes, depth, inset=.8, mat=None)      the same in one FLAT face of any shape: pocket, slot, screw hole, boss
  limb(stations, material, depth)       handle, arm, leg, tail between its two lines of the picture: (pixel, pixel, half thickness, squareness)
  stamp(mark, place, material)          letters, numbers, logo traced by `trace.py marks`, on a plate, a tilted plate or a barrel
  given(part, material)                                 a shape made by hand.py, wrap.py, mouth.py or your own (vertices, faces)
  smooth body cut into doors, hood, windows, plates: panels.py
  bead(x, y, depth, a, b, material, turn=0)             ball, gem, lobe of a braid: half sizes in pixels
  rev(rows, material, x, depth, sub=1, power=2, yaw=0)  head, hood, torso, sleeve, vase standing on pixel column x: rows (y, half width, front, back) in pixels
  sheet(front, back, material)                          closed plate between two grids of 3D points [rows][columns]: cape, brim, page
  loop(columns, material)                               closed ring, one section per place round it: collar, belt, cuff, thick edge of a helmet
  laid(upper, lower, face, material, off=.01, thick=.05)     plate between two lines of the picture, lying on another piece
  rim(pixels, depth)    -> centre, normal, radius       the true circle behind an oval of the picture: brim, crown, jar, belt, whatever its tilt
  traced(shape, pixels, start)                          the a, b of YOUR function shape(a, b) -> 3D that fall on each pixel: to draw on a tilted hat, a book, a curved plate
Lying on another piece, whose depth is face = surface(*head) or plane((x, y, depth), three times):
  pad(outline, face, material, off=.01, thick=.05, dome=0)      eye, badge, button, scale: a plate that follows the surface. Eye = white, iris, pupil, shine, each a little more in front
  band(points, widths, face, material, off=.01)         brow, eyelash, trim, scar
  ribbon([(x, y, depth, x, y, depth), ...], material)   bow, flag, strap in the air: its two edges
soften(shape, angle=32)      toy render: a round body without facets, hard edges only where it turns by more than the angle. See references/styles.md
shade(shape, (y, t), ...)      gradient by height in the picture instead of along the lock
add(name, V, F, M, G, parent=, joint=, peg=, bevel=, cuts=, into=): into="Head": a detail that never leaves its carrier (rivet, tooth, trim, scale, claw): its own block here, one object with the head in Blender and Roblox. 6 to 22 objects in the end, see editable.md. joint left out = middle of the contact with the parent, found at build. peg=True: hidden pin through the joint, so that the part does not come off when it turns. bevel: width in world units, 1 to 3 segments by its size on the picture (the light stays round), real materials; one short edge anywhere narrows it on the whole piece: clamp=False keeps it wide, then look for folds. cuts: list of (V, F, M, G) taken out by boolean. soft: angle in degrees under which an edge stays smooth, real materials only (180 for hair or skin without edges).
Parts named Fx_ keep their own glowing material. Self-test: python kit.py"""
import json, math, os, re, sys
import numpy as np
PARTS, COLORS, MATERIALS, PAIRS, LIGHT, RECOLOUR = {}, {}, {}, {}, {}, {}; DETAIL = dict(off=.45, bevel=2.5); LOOK = np.array([0., 1, 0]); C = {}
if __name__ == "__main__": sys.modules["kit"] = sys.modules["__main__"]      # model.py imports this very module

# ---- from the picture to space
def use(camera, image=None, look=None):
    c = json.load(open(camera, encoding="utf8")) if isinstance(camera, str) else camera; C.update(R=np.array(c["R"], float), eye=np.array(c["eye"], float), f=c["focal_px"], c=c["center"], size=c["size"], image=image)
    if look is not None: LOOK[:] = np.array(look, float) / np.linalg.norm(look)
def see(P): q = (np.atleast_2d(np.asarray(P, float)) - C["eye"]) @ C["R"].T; return np.stack([C["c"][0] + C["f"] * q[:, 0] / q[:, 2], C["c"][1] + C["f"] * q[:, 1] / q[:, 2]], 1), q[:, 2]
def ray(x, y): return np.array([(x - C["c"][0]) / C["f"], (y - C["c"][1]) / C["f"], 1.]) @ C["R"]
def on(x, y, depth): r = ray(x, y); return C["eye"] + r * (depth - C["eye"] @ LOOK) / (r @ LOOK)
def facing(x, y, axis, value): r, i = ray(x, y), "xyz".index(axis); return C["eye"] + r * (value - C["eye"][i]) / r[i]
def ground(x, y, z=0.): r = ray(x, y); return C["eye"] + r * (z - C["eye"][2]) / r[2]
def px(p): """World size of one pixel at this place."""; return float((np.asarray(p) - C["eye"]) @ C["R"][2] / C["f"])

# ---- symmetric subject: two views in one picture
def flip(P): x, n = C["axis"]; P = np.array(P, float); return P - 2 * ((P - x) @ n)[..., None] * n if P.ndim > 1 else P - 2 * ((P - x) @ n) * n
def pair(l, r=None):
    """3D point seen at r on the right of the picture and, mirrored, at l on the left."""
    l, r = PAIRS[l] if r is None else (l, r); x0, n = C["axis"]; A, b = [], []; m = np.eye(3) - 2 * np.outer(n, n); s = 2 * (x0 @ n) * n
    for q, M, t in ((r, np.eye(3), np.zeros(3)), (l, m, s)):
        for k in (0, 1): v = (q[k] - C["c"][k]) / C["f"]; a = C["R"][k] - v * C["R"][2]; A.append(a @ M); b.append(a @ (C["eye"] - t))
    return np.linalg.lstsq(np.array(A), np.array(b), rcond=None)[0]
def symmetry(floor=None, z=0., yaw=0., show=False):
    """Plane of symmetry, vertical, from PAIRS: its place and its angle. floor: name of a pair that touches the ground at height z, it gives the size (a bigger subject farther away makes the same picture). Without it: C["distance"]."""
    k = list(PAIRS); mid = np.mean([p for v in PAIRS.values() for p in v], 0); side = np.cross(LOOK, [0, 0, 1.]); far = C["eye"] @ LOOK
    def cost(a, d, full=False):
        n = side * math.cos(a) + LOOK * math.sin(a); r = ray(*mid); C["axis"] = (C["eye"] + r / (r @ LOOK) * d, n); e = []
        for q in k: P = pair(q); e.append(max(np.hypot(*(see(P)[0][0] - PAIRS[q][1])), np.hypot(*(see(flip(P))[0][0] - PAIRS[q][0])))); e[-1] += 0 if (P - C["eye"]) @ C["R"][2] > 0 else 999
        return e if full else float(np.minimum(e, 20).mean())
    d = C.get("distance") or -far if abs(far) > 1e-6 else 10.; g = min((cost(a, d), a) for a in np.linspace(yaw - 1.2, yaw + 1.2, 97)); a, s = g[1], .025; best = g[0]; o = 0.
    while s > 1e-5:
        t = [(cost(a + i * s, d), a + i * s) for i in (-1, 1)]; m = min(t)
        if m[0] < best: best, a = m
        else: s /= 2
    cost(a, d)
    if floor: h = pair(floor)[2]; d *= (C["eye"][2] - z) / (C["eye"][2] - h)
    e = cost(a, d, True)
    if show: print(f"plane turned by {math.degrees(a):.2f} degrees, mean {np.mean(e):.2f} px"); [print(f"  {n:18} {v:5.2f} px" + ("   read again" if v > 2 else "")) for n, v in sorted(zip(k, e), key=lambda t: -t[1])[:12]]
    return C["axis"]

# ---- the list of parts
def line_of():
    """Where model.py asks for this part: the outermost line, for the card and for the next person."""
    f, o = sys._getframe(2), ""
    while f: n = f.f_code.co_filename; o = f"{os.path.basename(n)}:{f.f_lineno}" if n.endswith(".py") and os.path.dirname(os.path.abspath(n)) != os.path.dirname(os.path.abspath(__file__)) else o; f = f.f_back
    return o
def add(name, V, F, M, G=None, parent=None, joint=None, peg=False, bevel=0, cuts=(), soft=30, into=None, clamp=True, open=False):
    """F triangles, G number of the flat face of each, M material of each. The same name twice: the pieces go together. open: a shape left open under it, its faces already the right way (stamp with deep=None); gate final wants the reason in "parts_ok": {"Strap_*: open": "why"}."""
    V = np.array(V, float); T = V[:, 3] if V.shape[1] > 3 else np.zeros(len(V)); V = V[:, :3]; F = np.asarray(F, int).reshape(-1, 3); a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]; F = [tuple(f) for f in (F if open or (a * np.cross(b, c)).sum() > 0 else F[:, ::-1]).tolist()]; G = list(range(len(F))) if G is None else list(G); parent = parent or into; M = [M] * len(F) if isinstance(M, str) else list(M)
    if name in PARTS: p = PARTS[name]; n, g = len(p["V"]), math.floor(max(p["G"])) + 1; p["V"] = np.vstack([p["V"], V]); p["T"] = np.r_[p["T"], T]; p["F"] += [tuple(i + n for i in f) for f in F]; p["M"] += M; p["G"] += [i + g for i in G]; p["cuts"] += list(cuts)
    else: PARTS[name] = dict(V=V, T=T, soft=soft, F=F, M=M, G=G, at=line_of(), parent=parent, joint=None if joint is None else np.array(joint, float), peg=peg, bevel=bevel, cuts=list(cuts), into=into, clamp=clamp)
def both(name, V, F, M, G=None, parent=None, joint=None, peg=False, bevel=0, cuts=(), soft=30, into=None):
    """name ends with *: _R on the right of the picture as given, _L mirrored."""
    s = lambda n, e: n[:-1] + e if n and n.endswith("*") else n; add(s(name, "_R"), V, F, M, G, s(parent, "_R"), joint, peg, bevel, cuts, soft, s(into, "_R")); add(s(name, "_L"), np.c_[flip(np.asarray(V)[:, :3]), np.asarray(V)[:, 3:]], [f[::-1] for f in F], M, G, s(parent, "_L"), None if joint is None else flip(joint), peg, bevel, [(flip(v), [f[::-1] for f in h], *r) for v, h, *r in cuts], soft, s(into, "_L"))

# ---- shapes
def even(P, T):
    """Same polygon, better cut: inner edges are flipped until no triangle is a splinter. A shield skull cut in splinters looked scratched under every light."""
    P = [(float(p[0]), float(p[1])) for p in P]; T = [list(t) for t in T]; ar = lambda a, b, c: (P[b][0] - P[a][0]) * (P[c][1] - P[a][1]) - (P[c][0] - P[a][0]) * (P[b][1] - P[a][1]); s = 1 if sum(ar(*t) for t in T) > 0 else -1
    def corner(p, a, b): u, v = (P[a][0] - P[p][0], P[a][1] - P[p][1]), (P[b][0] - P[p][0], P[b][1] - P[p][1]); return math.atan2(abs(u[0] * v[1] - u[1] * v[0]), u[0] * v[0] + u[1] * v[1])
    for _ in range(20 * len(T)):
        E = {}
        for i, t in enumerate(T):
            for j in range(3): E.setdefault(frozenset((t[j], t[(j + 1) % 3])), []).append((i, t[j], t[(j + 1) % 3], t[(j + 2) % 3]))
        for (i, a, b, p), (j, _, _, q) in (e for e in E.values() if len(e) == 2):
            if p != q and corner(p, a, b) + corner(q, a, b) > math.pi + 1e-6 and s * ar(p, a, q) > 1e-9 and s * ar(p, q, b) > 1e-9: T[i], T[j] = [p, a, q], [p, q, b]; break
        else: break
    return [tuple(t) for t in T]
def ears(P, L):
    """Triangles of a simple polygon, L indices into P."""
    L = list(L); ar = lambda a, b, c: (P[b][0] - P[a][0]) * (P[c][1] - P[a][1]) - (P[c][0] - P[a][0]) * (P[b][1] - P[a][1]); s = 1 if sum(P[L[i - 1]][0] * P[L[i]][1] - P[L[i]][0] * P[L[i - 1]][1] for i in range(len(L))) > 0 else -1; T = []
    while len(L) > 3:
        best = None
        for i in range(len(L)):
            a, b, c = L[i - 1], L[i], L[(i + 1) % len(L)]; w = s * ar(a, b, c)
            if w <= 1e-9 or any(s * ar(a, b, q) >= -1e-9 and s * ar(b, c, q) >= -1e-9 and s * ar(c, a, q) >= -1e-9 for q in L if q not in (a, b, c)): continue
            k = w / max(math.dist(P[a], P[b]), math.dist(P[b], P[c]), math.dist(P[c], P[a])) ** 2; best = (k, i) if best is None or k > best[0] else best
        i = best[1] if best else 1; T.append((L[i - 1], L[i], L[(i + 1) % len(L)])); L.pop(i)
    return even(P, T + [tuple(L)])
def keyhole(P, loop, holes):
    """One loop out of a polygon and its holes."""
    area = lambda q: sum(P[q[i - 1]][0] * P[q[i]][1] - P[q[i]][0] * P[q[i - 1]][1] for i in range(len(q))); o = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (r[0] - p[0]) * (q[1] - p[1]); cross = lambda a, b, c, d: o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0; L = list(loop) if area(loop) > 0 else list(loop)[::-1]
    wide = lambda a, b, c, q: (o(a, b, q) > 0 and o(b, c, q) > 0) if o(a, b, c) > 0 else (o(a, b, q) > 0 or o(b, c, q) > 0)      # a corner met twice: leave it on the side that is inside
    on_it = lambda a, b, q: abs(o(a, b, q)) < 1e-9 * math.dist(a, b) and 1e-12 < (q[0] - a[0]) * (b[0] - a[0]) + (q[1] - a[1]) * (b[1] - a[1]) < math.dist(a, b) ** 2 * (1 - 1e-9)
    for h in holes:
        h = list(h) if area(h) < 0 else list(h)[::-1]; E = [(L[i - 1], L[i]) for i in range(len(L))] + [(g[i - 1], g[i]) for g in holes for i in range(len(g))]
        for _, i, j in sorted((math.dist(P[a], P[b]), i, j) for i, a in enumerate(L) for j, b in enumerate(h)):
            if wide(P[L[i - 1]], P[L[i]], P[L[(i + 1) % len(L)]], P[h[j]]) and not any(cross(P[L[i]], P[h[j]], P[a], P[b]) or on_it(P[L[i]], P[h[j]], P[a]) for a, b in E if not {a, b} & {L[i], h[j]}): break
        L = L[:i + 1] + h[j:] + h[:j + 1] + L[i:]
    return L
def solid(facets, depth, thick, shrink=.85, holes=(), side=None, back=None, inset=1.6, relief=1., deepest=None):
    """facets: [(material, [points]), ...]. holes: [(number of the facet, [points])]: openings through the piece. inset: pixels by which the hidden back stays inside the outline."""
    I, P2, V, F, M, G = {}, [], [], [], [], []
    def pt(p):
        p = tuple(p)
        if p[:2] not in I: I[p[:2]] = len(V); V.append(on(p[0], p[1], p[2] if len(p) > 2 else depth)); P2.append(np.array(p[:2], float))
        return I[p[:2]]
    for g, (m, q) in enumerate(facets):
        L = [pt(p) for p in q]; L = L if sum(P2[L[i - 1]][0] * P2[L[i]][1] - P2[L[i]][0] * P2[L[i - 1]][1] for i in range(len(L))) > 0 else L[::-1]; hs = [[pt(p) for p in h] for k, h in holes if k == g]
        for t in ears(P2, keyhole(P2, L, hs) if hs else L): F.append(t); M.append(m); G.append(g)
    n, k, V, Q, E, nx = len(V), len(F), np.array(V), np.array(P2, float), {}, {}
    for f in F:
        for i in range(3): e = frozenset((f[i], f[(i + 1) % 3])); E.setdefault(e, []).append((f[i], f[(i + 1) % 3]))
    rim = [e[0] for e in E.values() if len(e) == 1]; cen, small = Q.mean(0), Q.copy()
    for a, b in rim: d = Q[b] - Q[a]; d /= np.hypot(*d) + 1e-9; w = np.array([-d[1], d[0]]); nx[a] = nx.get(a, 0) + w; nx[b] = nx.get(b, 0) + w
    for i, w in nx.items(): small[i] += w / max(np.hypot(*w), .5) * inset
    small = cen + (small - cen) * shrink; d = V @ LOOK; r_ = sorted(nx); A = np.c_[Q, np.ones(n)]; bulge = d - A @ np.linalg.lstsq(A[r_], d[r_], rcond=None)[0]; g = len(facets)      # what comes out in front of the outline comes out behind it too
    far = np.maximum(d + min(thick, .5 * thick + .02), d + thick - (1 + relief) * bulge * (relief > -1)); far = far if deepest is None else np.minimum(far, np.maximum(deepest, d + .1 * thick)); B = np.array([on(*small[i], far[i]) for i in range(n)])
    F += [(c + n, b + n, a + n) for a, b, c in F[:k]]; M += [back[G[i]] if isinstance(back, (list, tuple)) else back or M[i] for i in range(k)]; G += [i + g for i in G[:k]]; g *= 2
    for a, b in rim: F += [(b, a, a + n), (b, a + n, b + n)]; M += [side or facets[0][0]] * 2; G += [g, g]; g += 1
    return np.vstack([V, B]), F, M, G
def other_side(name, k=.97, deep=0.):
    """Mirrors a finished ornament through the middle plane of its parent, exactly behind itself, so the front does not change. deep: pushed further out."""
    p = PARTS[name]; C_ = PARTS[p["parent"]]["V"]; u, w = see(C_)[0], C_ @ LOOK; one = np.ones(len(u)); A = np.c_[u, one]; a = np.linalg.lstsq(A, w, rcond=None)[0]; q = see(p["V"])[0]; c = (q.min(0) + q.max(0)) / 2; q2 = c + (q - c) * k
    V = np.array([on(*b, 2 * m - v @ LOOK + deep) for b, m, v in zip(q2, np.c_[q2, np.ones(len(q2))] @ a, p["V"])]); add(name, V, [f[::-1] for f in p["F"]], list(p["M"]), list(p["G"]))
def skin(rings, mats, close=True, along=False):
    """Closed skin over rings with the same number of points; a ring of one repeated point makes a tip."""
    n, m = len(rings[0]), len(rings); V = np.concatenate(rings); F, M, G = [], [], []; mat = lambda i: mats if isinstance(mats, str) else mats[min(i, len(mats) - 1)]
    for i in range(m - 1):
        for k in range(n): a, b = i * n + k, i * n + (k + 1) % n; F += [(a, b, b + n), (a, b + n, a + n)]; M += [mat(i)] * 2; G += [i * n + k] * 2
    g, z = m * n, (m - 1) * n
    if close:
        for k in range(1, n - 1): F += [(0, k + 1, k), (z, z + k, z + k + 1)]; M += [mat(0), mat(m)]; G += [g, g + 1]
    _, first, same = np.unique(np.round(V, 9), axis=0, return_index=True, return_inverse=True); same = first[same.ravel()]; keep = [i for i, f in enumerate(F) if len({same[v] for v in f}) == 3]; F = [tuple(int(same[v]) for v in F[i]) for i in keep]; used = sorted({v for f in F for v in f}); new = {v: i for i, v in enumerate(used)}      # tips welded, empty triangles gone
    return (np.c_[V, np.repeat(np.linspace(0, 1, m), n)] if along else V)[used], [tuple(new[v] for v in f) for f in F], [M[i] for i in keep], [G[i] for i in keep]
def frames(P, up):
    """Direction, side and top at each point of a line; up(p): wanted top. Carried from ring to ring, it never flips."""
    d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-12; R, last = [], None
    for p, t in zip(P, d):
        w = np.asarray(up(p), float); w = w - t * (w @ t); w = w if np.linalg.norm(w) > .15 * np.linalg.norm(up(p)) + 1e-9 or last is None else last - t * (last @ t); w = w / (np.linalg.norm(w) + 1e-12)
        if last is not None: w = w if w @ last > -.2 else -w
        last = w; R.append((t, np.cross(w, t), w))
    return R
def smooth(P, n):
    """n points on a soft line through P."""
    P = np.asarray(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; o = []
    for v in np.linspace(0, s[-1], n):
        i = min(int(np.searchsorted(s, v, "right")) - 1, len(P) - 2); t = (v - s[i]) / (s[i + 1] - s[i] + 1e-12); a, b, c, d = Q[i:i + 4]; o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(o)
def tube(points, mats, sides=6, squash=1., turn=0.):
    P = np.array([on(*p[:3]) for p in points]); r = [p[3] * px(q) for p, q in zip(points, P)]; return skin([p + np.array([s * k * math.cos(a) + u * k * squash * math.sin(a) for a in 2 * np.pi * (np.arange(sides) + turn) / sides]) if k > 1e-9 else np.repeat(p[None], sides, 0) for p, k, (t, s, u) in zip(P, r, frames(P, lambda p: C["eye"] - p))], mats, along=True)
def lock(points, widths, mats, out=None, thick=.35, sides=4, rings=8, twist=0.):
    P = smooth([on(*p) for p in points], rings); w = np.interp(np.linspace(0, 1, rings), np.linspace(0, 1, len(widths)), widths); up = (lambda p: p - np.asarray(out, float)) if out is not None else (lambda p: C["eye"] - p); R = []
    for i, (p, (t, s, u)) in enumerate(zip(P, frames(P, up))):
        k = w[i] * px(p) / 2; a = math.radians(twist) * i / (rings - 1); s, u = s * math.cos(a) + u * math.sin(a), u * math.cos(a) - s * math.sin(a); R.append(p + np.array([s * k * math.cos(b) + u * k * thick * math.sin(b) for b in 2 * np.pi * np.arange(sides) / sides]) if k > 1e-9 else np.repeat(p[None], sides, 0))
    return skin(R, mats, along=True)
def link(x, y, depth, dx, dy, a, b, e, p, turn, mat):
    import trace as T; T = T if hasattr(T, "Cam") else __import__("importlib").import_module("trace"); at = lambda u, v, h=0.: on(u, v, depth + h); at.eye = C["eye"]; k = px(on(x, y, depth)); V, F = T.link(at, x, y, dx, dy, a * k, b * k, e * k, p * k, turn); return np.array(V), [t for q in F for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))], mat, [i for i in range(len(F)) for _ in (0, 1)]
def sides_for(at, radius, off=None):
    """Fewest sides of a circle nobody can count at the size of the picture: its flat sides stay within "off" pixels of the curve."""
    off = off or DETAIL["off"]; r = radius / px(at); return max(5, math.ceil(math.pi / math.acos(max(1 - off / max(r, off), -1)))) if r > off else 4
def fewer(profile, keep, tol):
    """Rings of a turned shape that change nothing within tol are dropped (Douglas-Peucker), those of a change of material stay."""
    P = np.array(profile, float); out = {0, len(P) - 1, *keep}
    def cut(a, b):
        if b - a < 2: return
        d = P[b] - P[a]; n = math.hypot(*d); e = [abs(d[0] * (P[i][1] - P[a][1]) - d[1] * (P[i][0] - P[a][0])) / n if n > 1e-9 else math.dist(P[i], P[a]) for i in range(a + 1, b)]; k = int(np.argmax(e)) + a + 1
        if e[k - a - 1] > tol: out.add(k); cut(a, k); cut(k, b)
    q = sorted(out); [cut(a, b) for a, b in zip(q, q[1:])]; return sorted(out)
def turned(centre, axis, profile, mats, sides=None, off=None, rings=None):
    """sides None: as few sides and rings as the picture allows, see sides_for(). rings: pixels allowed along the profile. Both ends are closed by a flat disc: a rim, a tyre, a mouth is a profile that comes back inside and ends where it began."""
    if sides is None:
        off = off or DETAIL["off"]; c = np.asarray(centre, float); sides = sides_for(c, max(r for _, r in profile), off); M_ = [mats] * (len(profile) - 1) if isinstance(mats, str) else list(mats); q = fewer(profile, [i for i in range(1, len(M_)) if i < len(profile) and M_[i] != M_[i - 1]], (rings or off * .7) * px(c)); extra = M_[len(profile) - 1:]; mats = mats if isinstance(mats, str) else [M_[i] for i in q[:-1]] + extra; profile = [profile[i] for i in q]
    d = np.asarray(axis, float) / np.linalg.norm(axis); s = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]); s /= np.linalg.norm(s); u = np.cross(d, s); a = 2 * np.pi * np.arange(sides) / sides; return skin([np.asarray(centre, float) + d * z + (np.cos(a)[:, None] * s + np.sin(a)[:, None] * u) * r for z, r in profile], mats)
def wire(points, radius, mat, closed=False, sides=None):
    P = np.asarray(points, float); r = np.broadcast_to(np.asarray(radius, float), len(P)); n = sides or max(5, sides_for(P[0], r.max())); A = 2 * np.pi * np.arange(n) / n
    if not closed: return skin([p + q * (np.cos(A)[:, None] * s + np.sin(A)[:, None] * u) for p, q, (_, s, u) in zip(P, r, frames(P, lambda p: np.array([.3, .5, .81])))], mat)
    t = np.roll(P, -1, 0) - np.roll(P, 1, 0); t /= np.linalg.norm(t, axis=1, keepdims=True); m = np.linalg.svd(P - P.mean(0))[2][2]; V = np.concatenate([p + q * (np.cos(A)[:, None] * m + np.sin(A)[:, None] * np.cross(d, m)) for p, q, d in zip(P, r, t)]); F, G = [], []
    for i in range(len(P)):
        for k in range(n): a, b, c, d = i * n + k, i * n + (k + 1) % n, (i + 1) % len(P) * n + (k + 1) % n, (i + 1) % len(P) * n + k; F += [(a, b, c), (a, c, d)]; G += [i * n + k] * 2
    return V, F, [mat] * len(F), G
def hoop(centre, u, v, a, b, radius, mat, off=None):
    c = np.asarray(centre, float); u, v = [np.asarray(q, float) / np.linalg.norm(q) for q in (u, v)]; k = 2 * np.pi * np.arange(n := max(6, sides_for(c, max(a, b), off))) / n; return wire(c + a * np.cos(k)[:, None] * u + b * np.sin(k)[:, None] * v, radius, mat, True)
def cable(P, radius, mat, sides=6):
    """wire() holds its section by one fixed direction: a coil passes by that direction at every turn and the tube twists there. Here the section is carried from point to point."""
    P = np.asarray(P, float); r = np.broadcast_to(np.asarray(radius, float), len(P)); t = np.gradient(P, axis=0); t /= np.linalg.norm(t, axis=1, keepdims=True); s = np.linalg.svd(t[:1])[2][1]; A = 2 * np.pi * np.arange(sides) / sides; R = []
    for p, q, d in zip(P, r, t): s = s - d * (s @ d); s /= np.linalg.norm(s); R.append(p + q * (np.cos(A)[:, None] * s + np.sin(A)[:, None] * np.cross(d, s)))
    return skin(R, mat)
def through(P, at):
    """A soft line through P, read at point numbers: 2.5 is half way between the third and the fourth."""
    P = np.asarray(P, float); Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); i = np.clip(np.floor(at).astype(int), 0, len(P) - 2); t = (at - i)[:, None]; a, b, c, d = (Q[i + k] for k in range(4)); return .5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)
def coil(tops, lows, axis, value, radius, mat, steps=11, sides=6, front=1):
    """Phone cord, spring. tops, lows: in pixels, in order, where each turn touches the outer edge above and below (lows[i] between tops[i] and tops[i + 1]); read them on trace.py grid, one point per turn. axis, value: the plane of its middle line, as in facing(); value may be a list, one per turn. front=-1: it goes down behind. sides x 2 x steps triangles for each turn: 40 turns at 11 and 6 = 5,300."""
    T, L = np.asarray(tops, float), np.asarray(lows, float); n = len(T); u = np.arange((n - 1) * steps + 1) / steps; t, l = through(T, u), through(L, u - .5); v = l - t; h = np.linalg.norm(v, axis=1); v /= h[:, None]; y = np.interp(u, np.arange(n), np.broadcast_to(np.asarray(value, float), n)); f = 2 * np.pi * u; P = []
    for a, b, d, w, k, z in zip(t, l, v, h, f, y): m = (a + b) / 2; one = px(facing(*m, axis, z)); half = w / 2 - radius / one; q = m - math.cos(k) * half * d; i = "xyz".index(axis); s = np.sign(C["eye"][i] - z) * front; P.append(facing(*q, axis, z + s * math.sin(k) * half * one))
    return cable(P, radius, mat, sides)
def hooked(A, B):
    """Two centre lines of links (points of each loop): does one really pass through the other, and the distance between the two wires, which should be the sum of their radii. Moving a link along the eye changes this and nothing on the picture."""
    fine = lambda P: (P + (np.roll(P, -1, 0) - P) * (np.arange(6)[:, None, None] / 6)).transpose(1, 0, 2).reshape(-1, 3)
    A, B = fine(np.asarray(A, float)), fine(np.asarray(B, float)); a, b = np.roll(A, -1, 0) - A, np.roll(B, -1, 0) - B; r = (A + a / 2)[:, None] - (B + b / 2)[None]
    return bool(abs(((np.cross(a[:, None], b[None]) * r).sum(-1) / np.linalg.norm(r, axis=-1) ** 3).sum()) / (4 * np.pi) > .5), float(np.linalg.norm(A[:, None] - B[None], axis=-1).min())
def stud(at, axis, radius, height, mat): return turned(np.asarray(at, float), axis, [(-.01, radius), (height * .30, radius), (height * .62, radius * .82), (height * .88, radius * .5), (height, radius * .15)], mat)
def trace_wire(pixels, axis, value, radius, mat, crop=(1, 0, 0), rings=2):
    P = np.array([facing(u / crop[0] + crop[1], v / crop[0] + crop[2], axis, value) for u, v in pixels]); return wire(smooth(P, (len(P) - 1) * rings + 1), radius, mat)
def first(s, d, F, W, H):
    """What is seen first in each pixel: its distance, and its triangle (-1: nothing). s pixels, d distances. Small triangles by batches, large ones one by one."""
    D, T = np.full(W * H, np.inf), np.full(W * H, -1); F = np.asarray(F, int).reshape(-1, 3); a, b, c = s[F[:, 0]], s[F[:, 1]], s[F[:, 2]]; ar = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1]); lo, hi = np.minimum(np.minimum(a, b), c), np.maximum(np.maximum(a, b), c); lo, hi = np.maximum(np.ceil(np.nan_to_num(lo)), 0).astype(int), np.minimum(np.floor(np.nan_to_num(hi)), [W - 1, H - 1]).astype(int); n = hi - lo + 1; ok = (n > 0).all(1) & (np.abs(ar) > 1e-9) & (d[F] > 1e-9).all(1); big = n.max(1)
    def put(k, X, Y):
        A, B, E, q = a[k], b[k], c[k], ar[k]; u = ((X - A[:, :1]) * (E[:, 1:] - A[:, 1:]) - (E[:, :1] - A[:, :1]) * (Y - A[:, 1:])) / q[:, None]; v = ((B[:, :1] - A[:, :1]) * (Y - A[:, 1:]) - (X - A[:, :1]) * (B[:, 1:] - A[:, 1:])) / q[:, None]; z = 1 / np.maximum((1 - u - v) / d[F[k, 0], None] + u / d[F[k, 1], None] + v / d[F[k, 2], None], 1e-12); m = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (X < W) & (Y < H); w = (Y * W + X)[m]; z = z[m]; t = np.broadcast_to(k[:, None], m.shape)[m]; o = np.lexsort((z, w)); w, z, t = w[o], z[o], t[o]; f = np.r_[True, w[1:] != w[:-1]][:len(w)]; w, z, t = w[f], z[f], t[f]; g = z < D[w]; D[w[g]] = z[g]; T[w[g]] = t[g]
    for r in (2, 4, 8, 16):
        k = np.flatnonzero(ok & (big <= r) & (big > (r // 2 if r > 2 else 0))); y, x = np.mgrid[:r, :r].reshape(2, -1); step = 400000 // (r * r)
        for h in range(0, len(k), step): e = k[h:h + step]; put(e, lo[e, :1] + x, lo[e, 1:] + y)
    for k in np.flatnonzero(ok & (big > 16)): y, x = np.mgrid[lo[k, 1]:hi[k, 1] + 1, lo[k, 0]:hi[k, 0] + 1].reshape(2, -1); put(np.array([k]), x[None], y[None])
    return D.reshape(H, W), T.reshape(H, W)
def raster(V, F):
    """Distance along the look of the camera, per pixel, of what is seen first."""
    s, d = see(np.asarray(V)[:, :3]); return first(s - .5, d, F, *C["size"])[0]
def nearest(ok):
    """For each pixel, row and column of the closest true one (jump flooding). Blender has no SciPy."""
    H, W = ok.shape; y, x = np.mgrid[:H, :W]; R, Q = np.where(ok, y, -10 ** 6), np.where(ok, x, -10 ** 6); k = 1 << int(max(H, W) - 1).bit_length() - 1
    while k:
        best = (R - y) ** 2 + (Q - x) ** 2
        for a in (-k, 0, k):
            for b in (-k, 0, k): u, v = np.clip(y + a, 0, H - 1), np.clip(x + b, 0, W - 1); r, q = R[u, v], Q[u, v]; d = (r - y) ** 2 + (q - x) ** 2; m = d < best; R, Q, best = np.where(m, r, R), np.where(m, q, Q), np.where(m, d, best)
        k //= 2
    return R, Q
def surface(V, F, *_):
    """depth(x, y) of a piece already made, as seen: what lies ON it (eye, brow, badge, trim, scar) follows it. Goes on smoothly outside. surface(*head)"""
    D = raster(V, F); hit = np.isfinite(D)
    if not hit.any(): raise SystemExit("surface: this piece is not in the picture")
    r, q = np.flatnonzero(hit.any(1)), np.flatnonzero(hit.any(0)); y0, y1, x0, x1 = max(r[0] - 40, 0), r[-1] + 41, max(q[0] - 40, 0), q[-1] + 41; D, hit = D[y0:y1, x0:x1], hit[y0:y1, x0:x1]; h, w = D.shape; X, Y = np.meshgrid(np.arange(w) + x0 + .5, np.arange(h) + y0 + .5); r = np.stack([(X - C["c"][0]) / C["f"], (Y - C["c"][1]) / C["f"], np.ones_like(X)], -1) @ (C["R"] @ LOOK); Z = (C["eye"] @ LOOK + r * np.where(hit, D, 0))[nearest(hit)]
    def depth(x, y): x, y = np.broadcast_arrays(np.asarray(x, float) - .5 - x0, np.asarray(y, float) - .5 - y0); x, y = np.clip(x, 0, w - 1), np.clip(y, 0, h - 1); a, b = np.minimum(x.astype(int), max(w - 2, 0)), np.minimum(y.astype(int), max(h - 2, 0)); u, v = x - a, y - b; c, d = np.minimum(a + 1, w - 1), np.minimum(b + 1, h - 1); return (Z[b, a] * (1 - u) + Z[b, c] * u) * (1 - v) + (Z[d, a] * (1 - u) + Z[d, c] * u) * v
    return depth
def plane(*p):
    """depth(x, y) of the plane through three points (x, y, depth)."""
    m = np.linalg.solve([[a, b, 1] for a, b, _ in p], [c for *_, c in p]); return lambda x, y: m[0] * np.asarray(x) + m[1] * np.asarray(y) + m[2]
def rounded(P, n):
    """n points on a soft closed outline through P."""
    P = np.asarray(P, float); m = len(P); o = []
    for v in np.arange(n) * m / n: i = int(v); t = v - i; a, b, c, d = (P[(i + k) % m] for k in (-1, 0, 1, 2)); o.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(o)
def oval(x, y, a, b, n=28): t = 2 * np.pi * np.arange(n) / n; return np.c_[x + a * np.cos(t), y + b * np.sin(t)]
def lift(q, d): return np.array([on(x, y, v) for (x, y), v in zip(q, np.broadcast_to(d, len(q)))])
def pad(outline, depth, mats, off=0., thick=.05, dome=0., soft=48, rim=1.):
    """Plate lying on depth(x, y) (surface or plane): off in front of it, thick behind, dome swells the middle, rim = small bevel in pixels. soft: points of a rounded outline, 0 keeps the corners. The outline must be seen whole from its middle."""
    P = rounded(outline, soft) if soft else np.asarray(outline, float); c = P.mean(0); r = np.linalg.norm(P - c, axis=1).mean(); at = lambda k, h: lift(c + (P - c) * k, depth(*(c + (P - c) * k).T) + h); return skin([at(k, h) for k, h in [(0, thick - off), (1, thick - off), (1, min(px(on(*c, float(depth(*c)))) * rim, thick / 2) - off)] + [(max(0., (1 - rim / r)) * k, -off - dome * (1 - k * k)) for k in (1, .8, .55, .28, 0)]], mats)
def band(points, widths, depth, mats, off=0., thick=.03, dome=0., rings=24):
    """Line with a width lying on depth(x, y): brow, eyelash, trim, scar, cable on a wall. dome 0: flat with a small bevel, else rounded."""
    P = smooth(np.asarray(points, float), rings); w = np.interp(np.linspace(0, 1, rings), np.linspace(0, 1, len(widths)), widths) / 2; d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); m = np.c_[-d[:, 1], d[:, 0]]; S = [(-1, thick), (-1, .1 * thick), (-.85, 0), (.85, 0), (1, .1 * thick), (1, thick)] if not dome else [(-1, thick), (-1, 0), (-.8, -.36 * dome), (-.4, -.84 * dome), (0, -dome), (.4, -.84 * dome), (.8, -.36 * dome), (1, 0), (1, thick)]
    return skin([lift(q := np.array([p + u * k * v for v, _ in S]), depth(*q.T) - off + ([h for _, h in S] if k > 1e-6 else thick / 2)) for p, u, k in zip(P, m, w)], mats, along=True)
def ribbon(stations, mats, thick=.03, rings=24):
    """Cloth band, bow, flag, strap in the air: stations (x, y, depth of one edge, x, y, depth of the other), in order along the band; a loop comes back behind itself."""
    A, B = [smooth([on(*s[k:k + 3]) for s in stations], rings) for k in (0, 3)]; t = np.gradient((A + B) / 2, axis=0); n = np.cross(t, B - A); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    for i in range(1, len(n)): n[i] = n[i] if n[i] @ n[i - 1] > 0 else -n[i]
    return skin([np.array([a + h, b + h, b - h, a - h]) for a, b, h in zip(A, B, n * thick / 2)], mats, along=True)
def bead(x, y, depth, a, b, mats, turn=0., deep=None, tip=0., sides=18):
    """Ball or egg: a and b half sizes in pixels along and across, turn in degrees in the picture, deep = half size away from us (b), tip leans its top to the front. Balls, gems, lobes of a braid, knuckles."""
    c = on(x, y, depth); k = px(c); R = C["R"]; r, q = math.radians(turn), math.radians(tip); e = math.cos(r) * R[0] + math.sin(r) * R[1]; f = math.cos(r) * R[1] - math.sin(r) * R[0]; w = np.cross(e, f); f, w = f * math.cos(q) + w * math.sin(q), w * math.cos(q) - f * math.sin(q); deep = b if deep is None else deep
    return skin([c + e * a * k * math.sin(s) + np.array([f * b * math.cos(u) + w * deep * math.sin(u) for u in 2 * np.pi * np.arange(sides) / sides]) * k * max(0, math.cos(s)) if abs(s) < 1.57 else np.repeat((c + e * a * k * math.sin(s))[None], sides, 0) for s in np.linspace(-np.pi / 2, np.pi / 2, sides // 2 + 2)], mats)
def hit(x, y, names, far=3.):
    """The point of the parts already built (one name or several) that the pixel (x, y) shows, or the nearest one within far pixels; None when there is nothing. For what must LIE on a shape: a crease, a lit edge, a badge. A height typed by hand floats like a wire once seen from the side."""
    names = [names] if isinstance(names, str) else names; K = hit.__dict__.setdefault("K", {}); key = tuple((n, len(PARTS[n]["F"])) for n in names)
    if key not in K: K[key] = np.concatenate([np.asarray(PARTS[n]["V"], float)[:, :3][np.asarray(PARTS[n]["F"])] for n in names])
    T = K[key]; a, e, g = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; s = C["eye"] - a; q = np.cross(s, e)
    for r in np.arange(0, far + .1, .5):
        best = None
        for w in np.arange(0, 2 * np.pi, 2 * np.pi / 8) if r else (0.,):
            d = np.asarray(ray(x + r * math.cos(w), y + r * math.sin(w)), float); h = np.cross(d, g); k = (e * h).sum(1); k = np.where(abs(k) < 1e-12, np.nan, k); u = (s * h).sum(1) / k; v = q @ d / k; t = (g * q).sum(1) / k; ok = (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-6)
            if ok.any() and (best is None or t[ok].min() < best): best = float(t[ok].min())
        if best is not None: return C["eye"] + np.asarray(ray(x, y), float) * best
    return None
def soften(shape, angle=32):
    """The same shape with face numbers that follow the curve: one whole number until an edge turns by more than angle. Its decimals tell the islands of the atlas apart (front, back, and what turns away from their middle): no hard edge there."""
    V, F, M, _ = shape; P = np.asarray(V, float)[:, :3]; f = np.asarray(F); N = np.cross(P[f[:, 1]] - P[f[:, 0]], P[f[:, 2]] - P[f[:, 0]]); a = np.linalg.norm(N, axis=1, keepdims=True); N = N / (a + 1e-12); front = N @ LOOK < .05; k = math.cos(math.radians(angle)); E = {}
    for i, t in enumerate(f.tolist()):
        for j in range(3): E.setdefault((min(t[j], t[j - 1]), max(t[j], t[j - 1])), []).append(i)
    pairs = [q for q in E.values() if len(q) == 2 and N[q[0]] @ N[q[1]] > k]
    def groups(same):
        up = list(range(len(f)))
        def r(i):
            while up[i] != i: up[i] = up[up[i]]; i = up[i]
            return i
        for x, y in pairs:
            if same(x, y): up[r(x)] = r(y)
        return np.array([r(i) for i in range(len(f))])
    def middle(g): m = np.zeros((len(f), 3)); np.add.at(m, g, N * a); return m[g] / (np.linalg.norm(m[g], axis=1, keepdims=True) + 1e-12)
    curve = groups(lambda x, y: True); m = middle(groups(lambda x, y: front[x] == front[y])); u = np.cross(m, np.where(abs(m[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]])); u /= np.linalg.norm(u, axis=1, keepdims=True) + 1e-12
    side = np.where((N * m).sum(1) > .55, 0, 1 + np.floor(np.arctan2((N * np.cross(m, u)).sum(1), (N * u).sum(1)) / (math.pi / 2) + .5).astype(int) % 4) * 2 + front      # seen from the middle of the front, a side is flat as a blade: one texel would cover eight and draw scratches
    isle = groups(lambda x, y: side[x] == side[y]); n, c = {}, {}
    return V, F, M, [n.setdefault(int(i), len(n)) + c.setdefault(int(i), {}).setdefault(int(o), len(c[int(i)])) / 65536 for i, o in zip(curve, isle)]
def shade(shape, *stops):
    """Place on the gradient by height in the picture: (y, t), ... instead of along the lock. add("Lock", *shade(lock(...), (200, 0), (400, 1)))"""
    V = np.asarray(shape[0])[:, :3]; k = sorted(stops); return (np.c_[V, np.interp(see(V)[0][:, 1], [y for y, _ in k], [t for _, t in k])], *shape[1:])
def loft(sections, mats): return skin([np.asarray(s, float) for s in sections], mats)
def box(centre, size, mat, turn=0.):
    t = math.radians(turn); R = np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]]); q = np.array([(x, y) for x, y in ((-.5, -.5), (.5, -.5), (.5, .5), (-.5, .5))]); return skin([(np.c_[q, np.full(4, z)] * size) @ R.T + centre for z in (-.5, .5)], mat)

def outward(V, F): P = np.asarray(V, float)[:, :3]; f = np.asarray(F); return F if (P[f[:, 0]] * np.cross(P[f[:, 1]], P[f[:, 2]])).sum() > 0 else [t[::-1] for t in F]
def grid(q, n, m, wrap):
    """Triangles over n columns of m rows; wrap: the last column meets the first. q(i, j) gives the number of a point."""
    return [t for i in range(n if wrap else n - 1) for j in range(m - 1) for a, b, c, d in [(q(i, j), q((i + 1) % n, j), q((i + 1) % n, j + 1), q(i, j + 1))] for t in ((a, b, c), (a, c, d))]
def sheet(front, back, mat):
    """Closed plate between two grids of 3D points, [rows][columns]: cape, brim, curved plate, page."""
    A, B = np.array(front, float), np.array(back, float); m, n = A.shape[:2]; k = m * n; F = grid(lambda i, j: j * n + i, n, m, False); F += [tuple(v + k for v in t[::-1]) for t in F]; edge = [j for j in range(n)] + [i * n + n - 1 for i in range(1, m)] + [(m - 1) * n + j for j in range(n - 2, -1, -1)] + [i * n for i in range(m - 2, 0, -1)]
    for a, b in zip(edge, edge[1:] + edge[:1]): F += [(b, a, a + k), (b, a + k, b + k)]
    return (V := np.concatenate([A.reshape(-1, 3), B.reshape(-1, 3)])), outward(V, F), mat, list(range(len(F)))
def loop(columns, mats):
    """Closed ring: columns[i][j], one closed section per place round the ring: collar, belt, helmet rim, cuff. mats: one, or one per point of the section."""
    R = np.array(columns, float); n, m = R.shape[:2]; F = grid(lambda i, j: i * m + j % m, n, m + 1, True); V = R.reshape(-1, 3); return V, outward(V, F), [mats if isinstance(mats, str) else mats[i // 2 % m] for i in range(len(F))], list(range(len(F)))
def laid(upper, lower, face, mat, off=.01, thick=.05, rows=4, columns=14):
    """Plate between two lines traced on the picture, lying on face (surface(*head), plane(...)): visor, breastplate, moustache, hem."""
    def along(L): L = np.array(L, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(L, axis=0), axis=1))]; t = np.linspace(0, s[-1], columns); return np.stack([np.interp(t, s, L[:, c]) for c in (0, 1)], 1)
    a, b = along(upper), along(lower); g = [a + (b - a) * i / (rows - 1) for i in range(rows)]; return sheet(*[[[on(x, y, float(face(x, y)) + h) for x, y in q] for q in g] for h in (-off, thick - off)], mat)
def rev(rows, mats, x, depth, n=None, sub=1, power=2., yaw=0., turn=0.):
    """Rounded upright body on the line of pixel column x at that depth. rows: (y, half width, front, back[, forward]), all in pixels: head, torso, hood, sleeve, vase. power 3: squarer. yaw: degrees, a body turned away from the camera. sub: rows added between two."""
    R = np.array([[*q, 0][:5] for q in rows], float); R = smooth(R, (len(R) - 1) * sub + 1) if sub > 1 else R; a = math.radians(yaw); f = -C["R"][2] * [1, 1, 0]; f = f / np.linalg.norm(f); f = np.array([f[0] * math.cos(a) - f[1] * math.sin(a), f[0] * math.sin(a) + f[1] * math.cos(a), 0]); s = np.array([-f[1], f[0], 0]); P = [on(x, q[0], depth) for q in R]; n = n or sides_for(P[0], max(R[:, 1:4].max(0)) * px(P[0])); t = 2 * np.pi * (np.arange(n) + turn) / n; c, u = [np.sign(v) * abs(v) ** (2 / power) for v in (np.cos(t), np.sin(t))]
    return skin([p + px(p) * (np.outer(c * max(w, 0), s) + np.outer(np.where(u > 0, u * max(fr, 0), u * max(bk, 0)) + d, f)) for p, (_, w, fr, bk, d) in zip(P, R)], mats)
def traced(shape, pixels, start, most=4.):
    """shape(a, b) gives a 3D point (angle and height on a hat, u and v on a cover). Returns the a, b that fall on each pixel, one after the other from start: draw on ANY surface what the picture shows."""
    o, g = [], np.array(start, float); e = lambda v, q: see(shape(*v))[0][0] - q
    for q in pixels:
        for _ in range(60): w = e(g, q); J = np.stack([(e(g + d, q) - w) / .001 for d in np.eye(2) * .001], 1); g = g - np.clip(np.linalg.solve(J.T @ J + 1e-6 * np.trace(J.T @ J) * np.eye(2), J.T @ w), -most, most)
        o.append(g.copy())
    return np.array(o)
def rim(pixels, depth, top=True):
    """The true circle behind an oval of the picture: 6 points or more read on it, spread all round. Brim, crown, plate, wheel, mouth of a jar, belt. Returns centre, normal, radius: turned(centre, normal, ...), hoop(...). top: its upper face is seen. Two or three points on one side only: it cannot be known."""
    Q = np.array(pixels, float); m = (Q.min(0) + Q.max(0)) / 2; E, W, _ = np.linalg.svd(Q - Q.mean(0), full_matrices=False); flat = float(np.clip(W[1] / max(W[0], 1e-9), .05, .999)); c = on(*m, depth); look = unit3(C["eye"] - c); up = unit3(np.cross(look, np.cross([0, 0, 1.], look))); r0 = np.linalg.norm(Q - m, axis=1).max() * px(c); best = None
    for s in (1, -1):
        g = np.array([0, 0, 1., s * math.acos(flat), 0.]); D = np.array([ray(*q) for q in Q]); side = np.cross(up, look)
        def ask(g): c_ = on(m[0] + g[0], m[1] + g[1], depth); n_ = unit3(look * math.cos(g[3]) + (up * math.cos(g[4]) + side * math.sin(g[4])) * math.sin(g[3])); h = C["eye"] + D * (((c_ - C["eye"]) @ n_) / (D @ n_))[:, None]; return (np.linalg.norm(h - c_, axis=1) - r0 * g[2]) / px(c_), c_, n_
        for _ in range(80): w = ask(g)[0]; J = np.stack([(ask(g + d)[0] - w) / 1e-4 for d in np.eye(5) * 1e-4], 1); g = g - np.clip(np.linalg.lstsq(np.vstack([J, 1e-3 * np.eye(5)]), np.r_[w, np.zeros(5)], rcond=None)[0], -.3 * np.array([30, 30, 1, 1, 1]), .3 * np.array([30, 30, 1, 1, 1]))
        w, c_, n_ = ask(g); n_ = n_ if n_ @ look > 0 else -n_; q = ((n_[2] > 0) == top, -float(np.abs(w).max())); best = max(best, (q, (c_, n_, r0 * g[2])), key=lambda v: v[0]) if best else (q, (c_, n_, r0 * g[2]))
    if best[0][1] < -2: print(f"rim: {-best[0][1]:.1f} px off, these points are not on one circle")
    return best[1]
def unit3(v): v = np.asarray(v, float); return v / max(np.linalg.norm(v), 1e-12)
def given(part, mat):
    """Shape of hand.py, wrap.py, mouth.py: dict or (vertices, faces, ...). Equal points become one, faces of any size are cut in triangles."""
    v, f = (part["verts"], part["faces"]) if isinstance(part, dict) else part[:2]; v, n = np.unique(np.round(np.asarray(v, float), 9), axis=0, return_inverse=True); n = n.ravel(); T = [(n[g[0]], n[g[i]], n[g[i + 1]], k) for k, g in enumerate(f) for i in range(1, len(g) - 1)]; T = [q for q in T if len(set(q[:3])) == 3]; return v, [tuple(int(a) for a in q[:3]) for q in T], mat, [q[3] for q in T]
def prism(outline, by, mat, ends=None):
    P = np.array(outline, float); n = len(P); u = P[1] - P[0]; w = np.cross(np.asarray(by, float), u); q = np.stack([P @ u / np.linalg.norm(u), P @ w / np.linalg.norm(w)], 1); T = ears(q.tolist(), range(n)); s = 1 if sum(q[i - 1][0] * q[i][1] - q[i][0] * q[i - 1][1] for i in range(n)) > 0 else -1; T = [t[::s] for t in T]; F = [t[::-1] for t in T] + [tuple(i + n for i in t) for t in T]; G = [0] * len(T) + [1] * len(T); M = [ends or mat] * len(F)
    for i in range(n): a, b = (i, (i + 1) % n)[::s]; F += [(a, b, b + n), (a, b + n, a + n)]; G += [i + 2] * 2; M += [mat] * 2
    return np.vstack([P, P + by]), F, M, G

class Frame:
    """A direction of your own: a cylinder that lies, a tilted battery, a slanted plate. a runs along it, c comes out of it (towards the eye when out is not given), b crosses both."""
    def __init__(s, at, along, out=None): s.at = np.array(at, float); s.a = unit3(along); o = C["eye"] - s.at if out is None else np.asarray(out, float); s.c = unit3(o - s.a * (o @ s.a)); s.b = np.cross(s.c, s.a)
    def __call__(s, a, b=0., c=0.): return s.at + s.a * a + s.b * b + s.c * c
    def polar(s, a, t, r): t = math.radians(t); return s(a, r * math.sin(t), r * math.cos(t))
    def on(s, x, y, c=0.):
        """(a, b) of a pixel on the plane at height c."""
        r = ray(x, y); p = C["eye"] + r * ((c - (C["eye"] - s.at) @ s.c) / (r @ s.c)) - s.at; return float(p @ s.a), float(p @ s.b)
    def round(s, x, y, r):
        """(a, degrees) of a pixel on the near side of a cylinder of radius r round this direction; 0 degrees is c, 90 is b. Beside the cylinder: its outline."""
        d, e = ray(x, y), C["eye"] - s.at; u, w = [np.array([v @ s.b, v @ s.c]) for v in (d, e)]; k = u @ w; t = (-k - math.sqrt(max(k * k - (u @ u) * (w @ w - r * r), 0))) / (u @ u); q = w + u * t; return float((e + d * t) @ s.a), math.degrees(math.atan2(*q))

# ---- hollows, ribs, limbs, letters
def turns(L): return sum(L[i - 1][0] * L[i][1] - L[i][0] * L[i - 1][1] for i in range(len(L)))
def holed(P, loop, holes=()): return ears(P, keyhole(P, loop, holes) if holes else loop if turns([P[i] for i in loop]) > 0 else loop[::-1])
def slot(a0, a1, t, half, ends=(0, 0), n=4):
    """Outline (a, t) of a flute, groove, slot or rib from a0 to a1, half wide on each side of t. ends: length of its rounded ends along a, 0 = square."""
    o = []
    for a, e, s in ((a1, ends[1], 1), (a0, ends[0], -1)): o += [(a - s * e + s * e * math.sin(q), t + s * half * math.cos(q)) for q in np.linspace(0, math.pi, n + 1)] if e else [(a, t + s * half), (a, t - s * half)]
    return o
def hollow(S, A, T, holes, mats):
    """Closed body with real hollows or ribs. S(a, t, d): the 3D point at place a, t degrees round, d under the skin; a turned body: lambda a, t, d: F.polar(a, t, R(a) - d) with F = Frame(...), a lofted one: any function that closes after 360. A: the lines along it, T: the lines round it, in degrees, both rising.
    holes: (outline [(a, t), ...], depth, (share of its length, of its width) kept at the bottom[, material]); see slot(). depth under 0: it stands out, a rib. Two that touch the same cells share one patch; the lines A must go past every outline."""
    n, V, F, M, G, I, g = len(T), [], [], [], [], {}, [0]; tt = lambda j: T[j % n] + 360 * (j // n); mat = mats if isinstance(mats, str) else mats[0]
    def at(a, t, d=0.):
        q = (round(float(a), 6), round(float(t) % 360, 4) % 360, round(float(d), 6))
        if q not in I: I[q] = len(V); V.append(np.asarray(S(a, t, d), float))
        return I[q]
    def put(tr, m=mat): F.extend(tuple(t) for t in tr); M.extend([m] * len(tr)); G.extend([g[0]] * len(tr)); g[0] += 1
    B = []
    for h in holes:
        L = [(float(a), float(t)) for a, t in h[0]]; L = L if turns(L) > 0 else L[::-1]; k = math.floor((np.mean([t for _, t in L]) - T[0]) / 360) * 360; L = [(a, t - k) for a, t in L]; lo, hi = np.min(L, 0), np.max(L, 0)
        if lo[0] <= A[0] or hi[0] >= A[-1]: raise SystemExit(f"hollow: an outline goes from {lo[0]:.3f} to {hi[0]:.3f}, the lines A from {A[0]} to {A[-1]}: they must go past it")
        B.append([max(i for i, a in enumerate(A) if a < lo[0] - 1e-9), min(i for i, a in enumerate(A) if a > hi[0] + 1e-9), max(j for j in range(-n, 2 * n) if tt(j) < lo[1] - 1e-9), min(j for j in range(-n, 3 * n) if tt(j) > hi[1] + 1e-9), [(L, *h[1:])]])
    i = 0
    while i < len(B):      # cells asked twice: one patch
        for j in range(i + 1, len(B)):
            k = next((k for k in (-n, 0, n) if B[i][0] < B[j][1] and B[j][0] < B[i][1] and B[i][2] < B[j][3] + k and B[j][2] + k < B[i][3]), None)
            if k is not None: q = B.pop(j); B[i] = [min(B[i][0], q[0]), max(B[i][1], q[1]), min(B[i][2], q[2] + k), max(B[i][3], q[3] + k), B[i][4] + [([(a, t + 360 * (k // n)) for a, t in h[0]], *h[1:]) for h in q[4]]]; i = -1; break
        i += 1
    if any(b[3] - b[2] >= n for b in B): raise SystemExit("hollow: the hollows go all round without a gap: make it a ring of the profile, or put a line of T between them")
    taken = {(i, j % n) for i0, i1, j0, j1, _ in B for i in range(i0, i1) for j in range(j0, j1)}
    for i in range(len(A) - 1):
        for j in range(n):
            if (i, j) not in taken: a, b, c, d = [at(A[p], tt(q)) for p, q in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]; put([(a, b, c), (a, c, d)])
    def follow(L):
        """The outline cut where it crosses a line of the body, when a straight edge would leave the curve."""
        o = []
        for (a, t), (b, u) in zip(L, L[1:] + L[:1]):
            o.append((a, t)); p, q = [np.asarray(S(*v, 0.), float) for v in ((a, t), (b, u))]
            for k in sorted({(v - a) / (b - a) for v in A if min(a, b) < v < max(a, b)} | {(tt(j) - t) / (u - t) for j in range(-n, 3 * n) if min(t, u) < tt(j) < max(t, u)}):
                r = np.asarray(S(a + (b - a) * k, t + (u - t) * k, 0.), float)
                if 1e-3 < k < 1 - 1e-3 and np.linalg.norm(r - p - (q - p) * k) > (DETAIL["off"] * px(r) if C else 1e-6): o.append((a + (b - a) * k, t + (u - t) * k))
        return o
    for i0, i1, j0, j1, H in B:
        out = [(A[i], tt(j0)) for i in range(i0, i1)] + [(A[i1], tt(j)) for j in range(j0, j1)] + [(A[i], tt(j1)) for i in range(i1, i0, -1)] + [(A[i0], tt(j)) for j in range(j1, j0, -1)]; m = ((A[i0] + A[i1]) / 2, (tt(j0) + tt(j1)) / 2); e = (A[i1] - A[i0]) * 1e-3; k = np.linalg.norm(np.subtract(S(m[0], m[1] + .1, 0.), S(*m, 0.))) / .1 / max(np.linalg.norm(np.subtract(S(m[0] + e, m[1], 0.), S(*m, 0.))) / e, 1e-12); R = [follow(h[0]) for h in H]; P = [p for L in [out, *R] for p in L]; s = np.cumsum([0, len(out)] + [len(L) for L in R]); put([tuple(at(*P[v]) for v in t) for t in holed([(a, t * k) for a, t in P], list(range(len(out))), [list(range(a, b)) for a, b in zip(s[1:], s[2:])])])
        for L, (_, d, keep, *own) in zip(R, H):
            c = (np.min(L, 0) + np.max(L, 0)) / 2; low = [tuple(c + (np.array(p) - c) * keep) for p in L]; top, deep, w = [at(*p) for p in L], [at(*p, d) for p in low], own[0] if own else mat
            for a in range(len(L)): b = (a + 1) % len(L); put([(top[a], top[b], deep[b]), (top[a], deep[b], deep[a])], w)
            put([tuple(deep[v] for v in t) for t in holed([(a, t * k) for a, t in low], list(range(len(L))))], w)
    for i, s, m in ((0, -1, mat), (len(A) - 1, 1, mat if isinstance(mats, str) else mats[-1])): L = [at(A[i], t) for t in T]; V.append(np.mean([V[v] for v in L], 0)); put([(len(V) - 1, L[j], L[(j + 1) % n])[::-s] for j in range(n)], m)
    return welded(V, F, M, G)
def welded(V, F, M, G):
    """Equal points become one, triangles without surface go."""
    V, n = np.unique(np.round(np.asarray(V, float), 9), axis=0, return_inverse=True); n = n.ravel(); K = [(tuple(int(n[v]) for v in f), m, g) for f, m, g in zip(F, M, G) if len({int(n[v]) for v in f}) == 3]; return V, [k[0] for k in K], [k[1] for k in K], [k[2] for k in K]
def carve(shape, holes, depth, inset=.8, mat=None):
    """Pocket, slot, screw hole, or boss (depth under 0) in one FLAT face of a shape already made: holes, outlines of 3D points lying on that face. inset: size of the bottom against the rim. Several times on the same face if you like; before soften()."""
    V, F, M, G = np.asarray(shape[0], float)[:, :3], [tuple(f) for f in shape[1]], shape[2], [int(math.floor(g)) for g in shape[3]]; M = [M] * len(F) if isinstance(M, str) else list(M); F = outward(V, F); holes = [np.array(h, float) for h in holes]; c = holes[0].mean(0); f = np.asarray(F); a, b, d = V[f[:, 0]], V[f[:, 1]], V[f[:, 2]]; N = np.cross(b - a, d - a); s = np.linalg.norm(N, axis=1) + 1e-15; N = N / s[:, None]; p = c - N * ((c - a) * N).sum(1)[:, None]; inside = np.min([(np.cross(y - x, p - x) * N).sum(1) for x, y in ((a, b), (b, d), (d, a))], 0) > -1e-9 * s; far = np.where(inside, np.abs(((c - a) * N).sum(1)), np.inf); i = int(far.argmin()); size = np.linalg.norm(np.ptp(V, 0))
    if far[i] > .02 * size: raise SystemExit(f"carve: no face of the shape under {c.round(3).tolist()}")
    n, own = N[i], {k for k in range(len(F)) if G[k] == G[i] and N[k] @ N[i] > .999}; m = M[i]; z = V[F[i][0]] @ n; u = unit3(V[F[i][1]] - V[F[i][0]]); w = np.cross(n, u); flat = lambda q: (float(q @ u), float(q @ w)); E = {(F[k][j], F[k][(j + 1) % 3]) for k in own for j in range(3)}; nx = {a: b for a, b in E if (b, a) not in E}; L = []
    while nx:
        q = [next(iter(nx))]
        while nx[q[-1]] != q[0]: q.append(nx.pop(q[-1]))
        nx.pop(q[-1]); L.append(q)
    L.sort(key=lambda q: -abs(turns([flat(V[v]) for v in q]))); g0 = G[i]; keep = [k for k in range(len(F)) if k not in own]; F, M, G = [F[k] for k in keep], [M[k] for k in keep], [G[k] for k in keep]; g = max([*G, g0]) + 1; V = list(V); H = L[1:]
    def odd(p, q): return sum((x[1] > p[1]) != (y[1] > p[1]) and p[0] < (y[0] - x[0]) * (p[1] - x[1]) / (y[1] - x[1]) + x[0] for x, y in zip(q, q[1:] + q[:1])) % 2
    rim = [flat(V[v]) for v in L[0]]
    for h in holes:
        h = h - np.outer(h @ n - z, n); h = h if turns([flat(p) for p in h]) > 0 else h[::-1]
        if not all(odd(flat(p), rim) for p in h): raise SystemExit(f"carve: the outline near {h.mean(0).round(3).tolist()} leaves its face")
        k, c, i0 = len(h), h.mean(0), len(V); V += [*h, *(c + (h - c) * inset - n * depth)]; H.append(list(range(i0, i0 + k)))
        for a in range(k): b = (a + 1) % k; F += [(i0 + a, i0 + b, i0 + k + b), (i0 + a, i0 + k + b, i0 + k + a)]; M += [mat or m] * 2; G += [g, g]; g += 1
        t = holed([flat(p) for p in h], list(range(k))); F += [tuple(i0 + k + v for v in r) for r in t]; M += [mat or m] * len(t); G += [g] * len(t); g += 1
    ids = [v for q in [L[0], *H] for v in q]; s = np.cumsum([0] + [len(q) for q in [L[0], *H]]); t = holed([flat(V[v]) for v in ids], list(range(s[1])), [list(range(a, b)) for a, b in zip(s[1:], s[2:])]); return np.array(V), F + [tuple(ids[v] for v in r) for r in t], M + [m] * len(t), G + [g0] * len(t)
def limb(stations, mats, depth=0., n=None):
    """Closed handle, arm, leg, tail between its two lines of the picture, standing at that depth: stations (pixel on one side, pixel on the other, half thickness along the look[, squareness 2 = round, 5 = box]). Each ring is moved until its OUTLINE, not its middle, falls on both pixels."""
    P = [(np.array(a, float), np.array(b, float), w, *(r or (2.,))) for a, b, w, *r in stations]; R = []; n = n or max(6, max(sides_for(on(*(a + b) / 2, depth), max(w, math.dist(a, b) / 2 * px(on(*(a + b) / 2, depth)))) for a, b, w, _ in P))
    for a, b, w, p in P:
        A_, B_ = on(*a, depth), on(*b, depth); s = np.linalg.norm(b - a)
        if s < 1e-6: R.append(np.repeat(A_[None], n, 0)); continue
        t = 2 * np.pi * (np.arange(n) + .5) / n; c, u = [np.sign(v) * abs(v) ** (2 / p) for v in (np.cos(t), np.sin(t))]; e = (b - a) / s; d = B_ - A_; k = np.linalg.norm(d) / s; d = d / np.linalg.norm(d)
        for _ in range(8): r = (A_ + B_) / 2 + np.outer(c, (B_ - A_) / 2) + np.outer(u, LOOK * w); q = see(r)[0] @ e; A_ = A_ + d * (a @ e - q.min()) * k; B_ = B_ + d * (b @ e - q.max()) * k
        R.append((A_ + B_) / 2 + np.outer(c, (B_ - A_) / 2) + np.outer(u, LOOK * w))
    V, F, *q = skin(R, mats); return (V, outward(V, F), *q)
class Fold:
    """Irons, straps, hinges and ornaments that go over bends (lid of a chest, step, box): drawn flat, folded by this. points: the profile corner by corner in world space; along: the way its folds run. at(x, s, h): x along, s the way walked on the profile from its first point, h out of it (out: a direction, when the profile is not a simple bump). `unroll.py fold` lays the picture flat with the same x and s."""
    def __init__(s, points, along, out=None):
        s.P, s.a = np.array(points, float), unit3(along); d = np.diff(s.P, axis=0); n = np.linalg.norm(d, axis=1); s.S = np.r_[0, np.cumsum(n)]; N = np.cross(d / n[:, None], s.a); N *= 1 if (N * (np.asarray(out, float) if out is not None else (s.P[1:] + s.P[:-1]) / 2 - s.P.mean(0))).sum() >= 0 else -1; s.M = np.array([N[0], *[(a + b) / (1 + a @ b) for a, b in zip(N, N[1:])], N[-1]])      # a corner stays closed at any height
    def __call__(s, x, w, h=0.): i = int(np.clip(np.searchsorted(s.S, w, "right") - 1, 0, len(s.S) - 2)); t = (w - s.S[i]) / (s.S[i + 1] - s.S[i]); return (s.P[i] + s.M[i] * h) * (1 - t) + (s.P[i + 1] + s.M[i + 1] * h) * t + s.a * x
def creased(V, F, G, at):
    """Triangles of a flat drawing cut where y crosses each fold, one new corner for both neighbours; each panel is a flat face of its own."""
    V = [tuple(p) for p in V]
    for w in at:
        side = [0 if abs(p[1] - w) < 1e-7 else 1 if p[1] > w else -1 for p in V]; new, f, g = {}, [], []
        def mid(a, b):
            q = (min(a, b), max(a, b))
            if q not in new: A, B = V[q[0]], V[q[1]]; k = (w - A[1]) / (B[1] - A[1]); V.append((A[0] + (B[0] - A[0]) * k, w, A[2] + (B[2] - A[2]) * k)); side.append(0); new[q] = len(V) - 1
            return new[q]
        for t, k in zip(F, G):
            L = [v for i in range(3) for v in ([t[i], mid(t[i], t[(i + 1) % 3])] if side[t[i]] * side[t[(i + 1) % 3]] < 0 else [t[i]])]
            if len(L) == 3: f.append(tuple(L)); g.append(k); continue
            j = next(i for i, v in enumerate(L) if side[v] == 0); L = L[j:] + L[:j]; f += [(L[0], L[i], L[i + 1]) for i in range(1, len(L) - 1)]; g += [k] * (len(L) - 2)
        F, G = f, g
    n = {}; return np.array(V), F, [n.setdefault((k, int(np.searchsorted(at, sum(V[v][1] for v in t) / 3))), len(n)) for t, k in zip(F, G)]
def stamp(mark, place, mat, high=.01, deep=.03):
    """A letter, number or logo of `trace.py marks`, or a pierced plate (iron, hinge, lock: high = its thickness), laid on ANY surface: mark = {"out": outline, "holes": [outlines]}, place(x, y, h) = the 3D point of that pixel h above the surface. Flat or tilted plate: lambda x, y, h: F(*F.on(x, y), h). Cylinder: lambda x, y, h: F.polar(*F.round(x, y, R), R + h). Over bends: a Fold, the outline in its x and s; it is cut at each fold. deep=None: no underside, for what is glued for ever on a part and when triangles are short (a third less): add(name, *stamp(...), open=True)."""
    L = [list(map(tuple, mark["out"])), *[list(map(tuple, h)) for h in mark.get("holes", ())]]; L = [q if (turns(q) > 0) == (i == 0) else q[::-1] for i, q in enumerate(L)]; P = [p for q in L for p in q]; k = len(P); s = np.cumsum([0] + [len(q) for q in L]); I = [list(range(a, b)) for a, b in zip(s, s[1:])]; T = holed(P, I[0], I[1:]); F = [tuple(t) for t in T] + [tuple(v + k for v in t[::-1]) for t in T]; G = [0] * len(T) + [1] * len(T); g = 2
    for q in I:
        for a, b in zip(q, q[1:] + q[:1]): F += [(b, a, a + k), (b, a + k, b + k)]; G += [g, g]; g += 1
    V = [(*p, h) for h in (high, -(deep or 0)) for p in P]; low = deep is None
    if isinstance(place, Fold): V, F, G = creased(V, F, G, place.S[1:-1])
    n = np.array([p[2] for p in V]); V = np.array([place(*p) for p in V]); F = outward(V, F); k = [i for i, f in enumerate(F) if not (low and n[list(f)].max() == 0)]; return V, [F[i] for i in k], mat, [G[i] for i in k]

# ---- preview, without Blender
def ramp(b, t):
    """Colour at t, 0 root to 1 tip, from [(t, colour), ...]."""
    b = sorted(b); return np.stack([np.interp(t, [k for k, _ in b], [c[i] for _, c in b]) for i in range(3)], -1)
def recolour():
    """RECOLOUR laid over the tables, once model.py has been read. What was only light keeps its gain over the colour it belongs to."""
    lin = lambda c: (lambda v: np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4))(np.array(c, float) / 255); back = lambda b: (255 * np.where(b <= .0031308, b * 12.92, 1.055 * np.clip(b, 0, 1) ** (1 / 2.4) - .055)).tolist()
    for m, c in RECOLOUR.items():
        if m in COLORS:
            k = lin(c) / np.maximum(lin(COLORS[m]), 1e-3)
            for q in [q for q, own in LIGHT.items() if own == m]: COLORS[q] = back(np.minimum(lin(COLORS[q]) * k, 1))
            COLORS[m] = tuple(c)
        elif m in MATERIALS:
            q = MATERIALS[m]; q["was"] = q["base"]
            if graded(m): mean = ramp(q["base"], np.linspace(0, 1, 32)).mean(0); q["base"] = [(t, tuple(np.minimum(np.array(b) * lin(c) / np.maximum(mean, 1e-3), 1))) for t, b in q["base"]]
            else: q["base"] = tuple(lin(c))
        else: sys.exit(f"RECOLOUR: no colour named {m}. There are: {', '.join([*COLORS, *MATERIALS])}")
def graded(m): return m in MATERIALS and isinstance(MATERIALS[m]["base"][0], (tuple, list))
def colour(m, t=0.):
    if m in COLORS: return np.array(COLORS[m], float)
    b = np.clip(ramp(MATERIALS[m]["base"], t) if graded(m) else np.array(MATERIALS[m]["base"], float), 0, 1); return 255 * np.where(b <= .0031308, b * 12.92, 1.055 * b ** (1 / 2.4) - .055)
def draw(box=None, zoom=1, normals=False):
    q = box or [0, 0, *C["size"]]; W, H = (q[2] - q[0]) * zoom, (q[3] - q[1]) * zoom; img, ids = np.full((H, W, 3), -1.), np.zeros((H, W), int); S = np.array([.5, -.5, .75]); S = S / np.linalg.norm(S); P = [(n, p) for n, (name, p) in enumerate(PARTS.items(), 1) if not name.startswith("Fx_")]
    way = np.zeros((H, W, 3))
    if not P: return (img, ids, way) if normals else (img, ids)
    k = np.cumsum([0] + [len(p["V"]) for _, p in P]); V = np.vstack([p["V"] for _, p in P]); F = np.vstack([np.array(p["F"]) + i for (_, p), i in zip(P, k)]); own = np.concatenate([np.full(len(p["F"]), n) for n, p in P]); M = [m for _, p in P for m in p["M"]]; t = np.concatenate([p["T"] for _, p in P])[F].mean(1); s, d = see(V); I = first((s - q[:2]) * zoom - .5, d, F, W, H)[1]; seen = I >= 0; u, at = np.unique(I[seen], return_inverse=True)
    if not len(u): return (img, ids, way) if normals else (img, ids)
    w = V[F[u]]; N = np.cross(w[:, 1] - w[:, 0], w[:, 2] - w[:, 0]); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-12; flat = {m: colour(m) for m in set(M) if not graded(m)}; c = np.array([flat[M[i]] if M[i] in flat else colour(M[i], t[i]) for i in u]); c = np.clip(c * (.65 + .5 * np.maximum(0, N @ S) - .15 * np.maximum(0, -N[:, 2]))[:, None] * 1.1, 0, 255); c[((C["eye"] - w[:, 0]) * N).sum(1) <= 0] = (255, 0, 255); img[seen] = c[at.ravel()]; ids[seen] = own[I[seen]]; way[seen] = N[at.ravel()]; return (img, ids, way) if normals else (img, ids)
def lines(r, box=None, zoom=1, turn=14):
    """The picture r with the edges of the model on it: magenta where a part ends, green where a face turns by more than turn degrees. A corner of the picture without its green corner is a shape to correct."""
    _, I, N = draw(box, zoom, True); r = r.copy(); fold, end = np.zeros(I.shape, bool), np.zeros(I.shape, bool)
    for a, b in ((np.s_[:, 1:], np.s_[:, :-1]), (np.s_[1:], np.s_[:-1])): e = I[a] != I[b]; end[a] |= e; fold[a] |= ~e & (I[a] > 0) & ((N[a] * N[b]).sum(-1) < math.cos(math.radians(turn)))
    r[fold] = (0, 255, 60); r[end] = (255, 0, 220); return r
def around(h):
    """The model from the right of the picture and from behind, far camera: what the picture does not show."""
    P = [p for n, p in PARTS.items() if not n.startswith("Fx_")]; V = np.vstack([p["V"] for p in P]); m = (V.min(0) + V.max(0)) / 2; f = C["R"][2] * [1, 1, 0]; f = f / np.linalg.norm(f) if np.linalg.norm(f) > .2 else np.array([0., 1, 0]); r = np.cross(f, [0, 0, 1.]); O, keep = [], dict(C)
    for d in (-r, -f):
        R = np.array([np.cross(d, [0, 0, 1.]), [0, 0, -1.], d]); s = np.ptp((V - m) @ R.T, 0); k = .94 * h / s[1]; L = 60 * s.max(); C.update(R=R, eye=m - d * L, f=k * L, size=[int(s[0] * k / .94) + 2, h], c=[(s[0] * k / .94 + 2) / 2, h / 2]); i = draw()[0]; O.append(np.where(i < 0, 128., i))
    C.clear(); C.update(keep); return O
def pokes(h=420):
    """What comes OUT through its cover, seen all round: a small island of one piece inside another, at the same depth on its edge (behind a hole it would be farther), while nearly all the rest of the piece is hidden. A new skull came out at the back of its helmet, one bone triangle, invisible from the front."""
    from scipy import ndimage as nd
    names = [n for n in PARTS if not n.startswith("Fx_")]; up = lambda n: up(PARTS[n]["into"]) if PARTS[n].get("into") in PARTS else n; g = {n: names.index(up(n)) for n in names}; k = np.cumsum([0] + [len(PARTS[n]["V"]) for n in names]); V = np.vstack([PARTS[n]["V"] for n in names]); F = np.vstack([np.array(PARTS[n]["F"]) + i for n, i in zip(names, k)]); own = np.concatenate([np.full(len(PARTS[n]["F"]), g[n]) for n in names]); at = np.concatenate([np.full(len(PARTS[n]["V"]), g[n]) for n in names])
    m = (V.min(0) + V.max(0)) / 2; f = C["R"][2] * [1, 1, 0]; f = f / np.linalg.norm(f) if np.linalg.norm(f) > .2 else np.array([0., 1, 0]); size = np.linalg.norm(np.ptp(V, 0)); keep, O = dict(C), {}
    for tilt, a in [(0, i * 45) for i in range(8)] + [(50, 0), (50, 180)]:
        t, a_ = math.radians(tilt), math.radians(a); d = np.array([f[0] * math.cos(a_) - f[1] * math.sin(a_), f[0] * math.sin(a_) + f[1] * math.cos(a_), 0]) * math.cos(t) - [0, 0, math.sin(t)]; r = np.cross(d, [0, 0, 1.]); r /= np.linalg.norm(r); C.update(R=np.array([r, np.cross(d, r), d]), eye=m - d * 60 * size, f=60 * h * .96, size=[h, h], c=[h / 2, h / 2]); s, z = see(V); I = first(s - .5, z, F, h, h)[1]; J = np.where(I >= 0, own[I], -1); Z = np.where(I >= 0, z[F[I]].mean(-1), 0.)
        for n in np.unique(J[J >= 0]):
            q = J == n; lab, c = nd.label(q); hull = np.ptp(s[at == n], 0).prod()
            if q.sum() > .3 * hull: continue
            for i, box in enumerate(nd.find_objects(lab), 1):
                b = tuple(slice(max(0, e.start - 1), e.stop + 1) for e in box); e = lab[b] == i; ring = nd.binary_dilation(e, np.ones((3, 3))) & ~e; o = np.unique(J[b][ring])
                if e.sum() < 4 or len(o) > 1 or o[0] < 0: continue
                gap = np.median(Z[b][e & nd.binary_dilation(ring, np.ones((3, 3)))]) - np.median(Z[b][ring])
                if abs(gap) < .02 * size: p = V[F[I[b][e]]].mean((0, 1)); O.setdefault((names[n], names[o[0]]), []).append((int(e.sum()), a, tilt, p.round(2).tolist()))
    C.clear(); C.update(keep); return [f"POKES THROUGH: {n} comes out of {o}, {max(L)[0]} px at 3D {max(L)[3]}, seen from {', '.join('above' if t else str(a) for _, a, t, _ in L[:4])} degrees (0 = side of the picture, 180 = behind): make what is inside smaller there" for (n, o), L in O.items()]
def sides(out, part=None, alone="", yaws=(90, -60, 50, 160), h=620):
    """Four large views round one part and what touches it, to judge the JOINTS: a plate that stops in the air, a gap, a blunt end. 0 is the front of the picture side, 90 the left of the subject. alone: without what covers it, front view first: the head under the helmet, the body under the cape."""
    from PIL import Image
    if alone:
        rest = {n: p for n, p in PARTS.items() if n not in part.split(",")}; [PARTS.pop(n) for n in rest]; sides(out, part, "", (0, 60, 90, 180)); PARTS.update(rest); return
    V = np.vstack([p["V"] for n, p in PARTS.items() if (n in part.split(",") if part else not n.startswith("Fx_"))]); m = (V.min(0) + V.max(0)) / 2; e = np.ptp(V, 0) * 1.12; w = max(math.hypot(e[0], e[1]) * .8, e[2] * .6); k = h / e[2]; W = int(w * k); L = 60 * e.max(); f = C["R"][2] * [1, 1, 0]; f = f / np.linalg.norm(f); O, keep = [], dict(C)
    for a in np.radians(yaws):
        d = np.array([f[0] * math.cos(a) - f[1] * math.sin(a), f[0] * math.sin(a) + f[1] * math.cos(a), 0]); C.update(R=np.array([np.cross(d, [0, 0, 1.]), [0, 0, -1.], d]), eye=m - d * L, f=k * L, size=[W, h], c=[W / 2, h / 2]); i = draw()[0]; O += [np.where(i < 0, 60., i), np.full((h, 6, 3), 255.)]
    C.clear(); C.update(keep); Image.fromarray(np.concatenate(O[:-1], 1).astype("u1")).save(out)
def spots(P, V, most=4):
    """Where, not only how many: the middle of each cluster in 3D and its pixel."""
    P = np.array(P, float).reshape(-1, 3); r = .08 * np.linalg.norm(np.ptp(V, 0)); O = []
    while len(P): m = np.linalg.norm(P - P[np.argmin([np.linalg.norm(P - p, axis=1).sum() for p in P[:200]])], axis=1) <= r; O.append((int(m.sum()), P[m].mean(0))); P = P[~m]
    O.sort(key=lambda q: -q[0]); return ". WHERE: " + ", ".join(f"{k} near {c.round(2).tolist()} (pixel {', '.join(str(int(v)) for v in see(c)[0][0])})" for k, c in O[:most]) + (f" and {len(O) - most} more places" if len(O) > most else "")
def faults():
    """Edges that are not shared by two faces turned the same way: a hole, or a face inside out that the picture does not show."""
    O = []
    for n, p in PARTS.items():
        F = np.asarray(p["F"]); a = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); N = len(p["V"]); q, c = np.unique(a[:, 0] * N + a[:, 1], return_counts=True); w, e = np.unique(a[:, 1] * N + a[:, 0], return_counts=True); k = len(np.setxor1d(q, w)) + int((c > 1).sum())
        X = np.asarray(p["V"], float)[:, :3]
        if k: J = {}; [J.setdefault((min(i, j), max(i, j)), []).append(i < j) for i, j in a.tolist()]; e_ = [X[list(e)].mean(0) for e, w in J.items() if len(w) != 2 or w[0] == w[1]]; O.append(f"BAD EDGES {n}: {len(e_)}, a hole or a face inside out, seen from behind too{spots(e_, X)}")
        P = np.asarray(p["V"], float)[:, :3][F]; z = int((np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) < 1e-10).sum())
        if z: O.append(f"EMPTY FACES {n}: {z} triangles without surface, two corners at the same place: a tip closed twice")
        g = np.floor(np.asarray(p["G"], float)).astype(int); c = np.bincount(g - g.min())[g - g.min()]; e = {}
        for i, t in enumerate(F.tolist()):
            for j in range(3): e.setdefault((min(t[j], t[j - 1]), max(t[j], t[j - 1])), []).append(i)
        q_ = [X[list(k_)].mean(0) for k_, q in e.items() if len(q) == 2 and c[q[0]] == c[q[1]] == 1] if c.max() > 24 else []
        if len(q_) > 8: O.append(f"SAW TEETH {n}: {len(q_)} pairs of lone triangles on a soft shape, seen as scratches from the side: the strip is twisted, cut it in both directions{spots(q_, X)}")
    return O
def preview(out, box=None, zoom=1, ids=None, edges=False, last=True):
    from PIL import Image
    if box and len(box) > 1 and not isinstance(box[0], int):      # several zones, one sheet
        for b in box: preview(out, b, zoom, None, edges, b is box[-1]); I_ = [*(I_ if b is not box[0] else []), Image.open(out).copy()]
        o = Image.new("RGB", (max(i.width for i in I_), sum(i.height + 6 for i in I_) - 6), "red"); y = 0
        for i in I_: o.paste(i, (0, y)); y += i.height + 6
        o.save(out); return
    img, I = draw(box, zoom); q = box or [0, 0, *C["size"]]; r = Image.open(C["image"]).convert("RGB").crop(q).resize((img.shape[1], img.shape[0]), Image.LANCZOS); r = np.asarray(r, float); o = lines(r, box, zoom) if edges else np.where(img < 0, r, img); w = np.full((len(r), 6, 3), 255.); Image.fromarray(np.concatenate([r, w, o] + [v for i in ([] if box else around(len(r))) for v in (w, i)], 1).astype("u1")).save(out)
    for n, name in enumerate(PARTS, 1):      # by name, or the magenta is seen and nobody knows whose it is
        y, x = np.where((I == n) & (img == (255, 0, 255)).all(-1))
        if len(x) > 3 * zoom * zoom: print(f"INSIDE OUT {name}: {len(x) // zoom ** 2} px near {int(np.median(x) / zoom + q[0])},{int(np.median(y) / zoom + q[1])}: a back plate crosses the front, or the piece is so flat that its volume is negative")
    if ids:
        k = {n: tuple((n // 14 ** e % 14 + 1) * 17 for e in range(3)) for n in range(1, len(PARTS) + 1)}; a = np.zeros((*I.shape, 3), "u1"); [a.__setitem__(I == n, c) for n, c in k.items()]; Image.fromarray(a).save(ids); json.dump({"%d,%d,%d" % c: list(PARTS)[n - 1] for n, c in k.items()}, open(os.path.splitext(ids)[0] + ".json", "w")); Image.fromarray(o.astype("u1")).save(os.path.splitext(ids)[0] + "_render.png")
    if not box:
        import edges as E
        print(*E.told(E.stretches(r, o, np.where([False, *(n.startswith("Fx_") for n in PARTS)], 0, np.arange(len(PARTS) + 1))[I], {n: k for n, k in enumerate(PARTS, 1) if not k.startswith("Fx_")})) or ["OUTLINE nothing over 1.5 px"], sep="\n")
    for l in [] if box else pokes(): print(l)
    if last: f = faults(); print(len(PARTS), "parts", sum(len(p["F"]) for p in PARTS.values()), "triangles", *(["\n" + "\n".join(f)] if f else []))
    if not box:
        import thick
        q = next((q for q in ("state.json", "../state.json") if os.path.isfile(q)), None); s = json.load(open(q, encoding="utf8")) if q else {}; print("\n".join(thick.compare(thick.measure([(n, p["parent"], p["V"][np.array(p["F"])]) for n, p in PARTS.items() if not n.startswith("Fx_")], -C["R"][2], s.get("groups")), s.get("depth"))[0]))

# ---- build, in Blender
def flat(o):
    """Applies the modifiers of o."""
    import bpy; bpy.context.view_layer.update(); D = bpy.context.evaluated_depsgraph_get(); d = bpy.data.meshes.new_from_object(o.evaluated_get(D), preserve_all_data_layers=True, depsgraph=D); o.modifiers.clear(); o.data = d
def clean(me):
    import bmesh; b = bmesh.new(); b.from_mesh(me); bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5); bmesh.ops.dissolve_limit(b, angle_limit=.02, verts=b.verts, edges=b.edges, delimit={"MATERIAL", "UV"}); b.to_mesh(me); b.free()
def hidden_pin(V, F, q, tree, scene, eye, r):
    """Pin of a loose part, from behind one of its faces into its parent, by the way the camera sees least. Returns start, end, radius, spots still seen. Going through the joint once put sticks on the chest of a character."""
    from mathutils import Vector
    V = np.asarray(V, float)[:, :3]; T = np.array([V[list(f[:3])] for f in F]); c = np.array([V[list(f)].mean(0) for f in F]); e = np.linalg.norm(T - np.roll(T, 1, 1), axis=2); inner = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / np.maximum(e.sum(1), 1e-9); size = float(np.ptp(V, 0).max())
    Q = np.asarray(q["V"], float)[:, :3]; Q = np.concatenate([np.array([Q[list(f)].mean(0) for f in q["F"]]), *[np.array([(Q[list(f)].mean(0) + Q[f[i % len(f)]]) / 2 for f in q["F"]]) for i in range(3)]])
    def seen(p): d = Vector(p - eye); L = d.length; h = scene.ray_cast(Vector(eye), d / L); return h[0] is None or h[3] > L - 1e-4 * L
    I = np.flatnonzero(inner >= .35 * inner.max()); I = I[np.argsort([tree.find_nearest(Vector(c[i]))[3] for i in I])][:: max(1, len(I) // 14)][:14]; best = None
    for i in I:
        d = c[i] - eye; d /= np.linalg.norm(d); k = min(r, .8 * float(inner[i])); s = c[i] + d * .3 * k; h = tree.ray_cast(Vector(s), Vector(d)); E = Q[np.argsort(np.linalg.norm(Q - s, axis=1))[:40]]
        for z in ([np.array(h[0])] if h[0] is not None else []) + list(E):
            a = z - s; L = float(np.linalg.norm(a)); a /= max(L, 1e-9); L += max(3 * k, .05 * size); w = np.cross(a, d); w /= max(np.linalg.norm(w), 1e-9)
            if best and best[0] == 0 and L >= best[1]: continue
            n = sum(seen(s + a * L * t + w * o) for t in np.linspace(.05, 1, 9) for o in (-1.15 * k, 0., 1.15 * k))
            if best is None or (n, L) < best[:2]: best = n, L, s, s + a * L, k
    return best[2], best[3], best[4], best[0]
def join():
    """Joint of each part, and its hidden pin."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    for p in PARTS.values():      # hung on a detail: hung on what carries it
        while p["parent"] in PARTS and PARTS[p["parent"]].get("into"): p["parent"] = PARTS[p["parent"]]["into"]
    T = {n: BVHTree.FromPolygons(p["V"].tolist(), p["F"]) for n, p in PARTS.items()}; size = float(np.ptp(np.vstack([p["V"] for p in PARTS.values()]), 0).max()); J = {}
    solid = [p for n, p in PARTS.items() if not n.startswith("Fx")]; at = np.cumsum([0] + [len(p["V"]) for p in solid]); scene = BVHTree.FromPolygons([tuple(v[:3]) for p in solid for v in p["V"]], [tuple(int(i + a) for i in f) for p, a in zip(solid, at) for f in p["F"]])
    def zone(V, t):
        o = []
        for v in V:
            c, n, _, d = t.find_nearest(Vector(v))
            if d < size * .004 or (Vector(v) - c).dot(n) < 0 and d < size * .1: o.append(v)
        return o
    for n, p in PARTS.items():
        q = PARTS.get(p["parent"])
        if not q:
            if p["joint"] is None: p["joint"] = p["V"].mean(0)
            continue
        z = zone(p["V"], T[p["parent"]]) + zone(q["V"], T[n]); far = 0.
        if z and p["joint"] is None: p["joint"] = np.mean(z, 0)
        if not z:
            a = min(((T[p["parent"]].find_nearest(Vector(v)), v) for v in p["V"]), key=lambda t: t[0][3]); b = min(((T[n].find_nearest(Vector(v)), v) for v in q["V"]), key=lambda t: t[0][3]); u, v = (np.array(a[1]), np.array(a[0][0])) if a[0][3] < b[0][3] else (np.array(b[0][0]), np.array(b[1])); far = float(np.linalg.norm(u - v)); p["joint"] = (u + v) / 2 if p["joint"] is None else p["joint"]
        if p["peg"]:      # from behind a face of the part to inside the parent
            r = min(.06 * float(np.ptp(p["V"], 0).max()), .03 * size) if p["peg"] is True else p["peg"]; s, z, r, seen = hidden_pin(p["V"], p["F"], q, T[p["parent"]], scene, C["eye"], r); s = np.linspace(s, z, 3); seen and print(f"PIN SHOWS {n}: {seen} of 27 spots, bring it nearer to {p['parent']} or behind it"); V, F, _, G = skin([c + np.array([x * r * math.cos(t) + y * r * math.sin(t) for t in 2 * np.pi * np.arange(6) / 6]) for c, (_, x, y) in zip(s, frames(s, lambda _: np.array([.3, .5, 1.])))], "x"); vol = sum(np.dot(V[a], np.cross(V[b], V[c])) for a, b, c in F); F = F if vol > 0 else [f[::-1] for f in F]; k, g = len(p["V"]), math.floor(max(p["G"])) + 1; p["V"] = np.vstack([p["V"], V]); p["T"] = np.r_[p["T"], np.zeros(len(V))]; p["F"] += [tuple(i + k for i in f) for f in F]; p["M"] += [p["M"][0]] * len(F); p["G"] += [i + g for i in G]
        J[n] = dict(parent=p["parent"], gap=round(far, 4), joint=p["joint"].round(4).tolist())
        if far > size * (.02 if p["peg"] else .004): print(f"GAP {n}: {far:.3f} from {p['parent']}, push it in" + ("" if p["peg"] else " or peg=True"))
    return J

def save_layer(f, layer, glb, start, seen=None):
    """The light of the picture, apart from the model: one factor per texel of the atlas, for this very export only. scene.py multiplies the colours by it, nothing else reads it. seen: 1 where the picture really measured it; the boards trace the shadows of the rest (turn.py show)."""
    import hashlib
    np.savez_compressed(f, seen=np.asarray(np.zeros(np.shape(layer)[:2]) if seen is None else seen).astype("f2"), layer=np.asarray(layer).astype("f2"), start=np.asarray(start).astype("f2"), glb=hashlib.sha256(open(glb, "rb").read()).hexdigest())
def build(out, N=2048):
    import bpy
    from mathutils import Vector
    os.makedirs(out, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene; lin = lambda v: np.where(np.asarray(v) <= .04045, np.asarray(v) / 12.92, ((np.asarray(v) + .055) / 1.055) ** 2.4); J = join(); cells, UV = [], {}
    for n, p in PARTS.items():      # one island per flat face, its size follows its size on screen
        if n.startswith("Fx_"): continue
        g = {}; [g.setdefault(k, []).append(i) for i, k in enumerate(p["G"]) if p["M"][i] in COLORS]; dot = 1.6 / px(p["V"].mean(0))
        for tr in g.values():
            idx = sorted({v for i in tr for v in p["F"][i]}); V = p["V"][idx]; nor = sum(np.cross(p["V"][b] - p["V"][a], p["V"][c] - p["V"][a]) for a, b, c in (p["F"][i] for i in tr)); nor = nor / (np.linalg.norm(nor) or 1); u = np.cross(nor, [0, 0, 1] if abs(nor[2]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); w = np.cross(nor, u); q = np.stack([V @ u, V @ w], 1); q -= q.min(0); ext = q.max(0) + 1e-9; cells.append((n, tr, idx, q / ext, ext * dot, p["M"][tr[0]]))
    M = {}; im = None
    if cells:
        k = 1.
        while True:      # shrink until the shelves hold
            z = [np.clip(np.ceil(c[4] * k), 3, 256).astype(int) + 3 for c in cells]; o = sorted(range(len(z)), key=lambda i: -z[i][1]); x = y = h = 0; at = {}
            for i in o:
                if x + z[i][0] > N: x, y, h = 0, y + h, 0
                h = max(h, z[i][1]); at[i] = (x, y); x += z[i][0]
            if y + h <= N: break
            k *= .88
            if k < .02: sys.exit("atlas full: fewer faces or a larger N")
        img, lit = np.ones((N, N, 4), "f"), np.ones((N, N, 3), "f")
        for i, (n, tr, idx, q, _, m) in enumerate(cells):
            (x, y), (w, h) = at[i], z[i]; own = np.array(COLORS[LIGHT.get(m, m)]) / 255; img[y:y + h, x:x + w, :3] = own; lit[y:y + h, x:x + w] = lin(np.array(COLORS[m]) / 255) / np.maximum(lin(own), 1e-4); pos = {v: ((x + 1.5 + a * (w - 3)) / N, (y + 1.5 + b * (h - 3)) / N) for v, (a, b) in zip(idx, q)}
            for t in tr: UV[n, t] = [pos[v] for v in PARTS[n]["F"][t]]
        im = bpy.data.images.new("atlas", N, N); im.pixels.foreach_set(img.ravel()); im.filepath_raw = os.path.join(out, "plain.png"); im.file_format = "PNG"; im.save(); im.pack()
    def material(m, fx=False):
        k = m if fx or m in MATERIALS else "Atlas"
        if k in M: return M[k]
        r = M[k] = bpy.data.materials.new(("Glow_" if fx else "") + k); r.use_nodes = True; b = r.node_tree.nodes["Principled BSDF"]; put = lambda s, v: setattr(b.inputs[s], "default_value", v)
        if fx: put("Base Color", (0, 0, 0, 1)); put("Specular IOR Level", 0); put("Emission Color", (*lin(np.array(COLORS[m]) / 255), 1)); put("Emission Strength", 1)
        elif k == "Atlas": put("Roughness", 1); put("Specular IOR Level", 0); t = r.node_tree.nodes.new("ShaderNodeTexImage"); t.image = im; r.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
        else:
            q = dict(MATERIALS[m]); c = q.pop("base"); tex = q.pop("tex", None); tex = tex if tex and os.path.isfile(f"{tex}_col.png") else tex and print(f"NO SHEET YET {tex}: {m} is built in its base colour, lift.py all draws it"); [q.pop(z, None) for z in ("tile", "origin", "grain", "around", "was")]
            if tex:      # texture.py: the three pictures, as glTF and SurfaceAppearance want them
                N_, K = r.node_tree.nodes, r.node_tree.links; I = []
                for e in ("col", "orm", "nor"):
                    t = N_.new("ShaderNodeTexImage"); t.image = bpy.data.images.load(os.path.abspath(f"{tex}_{e}.png"), check_existing=True); t.image.pack(); I.append(t)
                    if e != "col": t.image.colorspace_settings.name = "Non-Color"
                    elif m in RECOLOUR and "--plain" not in sys.argv: import lift; lift.dye(t.image, [(None, c)])
                z, w = N_.new("ShaderNodeSeparateColor"), N_.new("ShaderNodeNormalMap"); K.new(I[0].outputs[0], b.inputs["Base Color"]); K.new(I[1].outputs[0], z.inputs[0]); K.new(z.outputs[1], b.inputs["Roughness"]); K.new(z.outputs[2], b.inputs["Metallic"]); K.new(I[2].outputs[0], w.inputs["Color"]); K.new(w.outputs[0], b.inputs["Normal"]); [q.pop(e, None) for e in ("roughness", "metallic")]
            if tex: pass
            elif graded(m):      # a strip read from root to tip
                a = np.ones((256, 8, 4), "f"); v = np.clip(ramp(c, (np.arange(256) + .5) / 256), 0, 1); a[..., :3] = np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055)[:, None]; g = bpy.data.images.new("ramp_" + m, 8, 256); g.pixels.foreach_set(a.ravel()); g.filepath_raw = os.path.join(out, f"ramp_{m}.png"); g.file_format = "PNG"; g.save(); g.pack(); t = r.node_tree.nodes.new("ShaderNodeTexImage"); t.image, t.extension = g, "EXTEND"; r.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
            else: put("Base Color", (*c, 1))
            r.use_backface_culling = q.get("Alpha", 1) < 1      # glass: one side only, as Roblox draws it
            [put({"metallic": "Metallic", "roughness": "Roughness"}.get(s, s), v) for s, v in q.items()]
        return r
    def mesh(n, V, F, Mt, G, fx=False, soft=30):
        me = bpy.data.meshes.new(n); me.from_pydata(np.asarray(V).tolist(), [], F); ms = [material(m, fx) for m in Mt]; u = list(dict.fromkeys(ms)); [me.materials.append(m) for m in u]; me.polygons.foreach_set("material_index", [u.index(m) for m in ms]); me.polygons.foreach_set("use_smooth", [True] * len(F)); E = {}
        for i, f in enumerate(me.polygons):
            for e in f.edge_keys: E.setdefault(e, set()).add(math.floor(G[i]))      # decimals: islands of one curve, see soften()
        flat = all(m in COLORS for m in Mt)
        if flat:
            for e in me.edges: e.use_edge_sharp = len(E[e.key]) > 1
        else: me.set_sharp_from_angle(angle=math.radians(soft))
        return me
    def lay(o):
        """Places in the pictures of texture.py, once cuts and bevels are done: flat faces straight on, by the nearest axis; round ones wrapped."""
        me = o.data; W = np.array([v.co[:] for v in me.vertices]) + np.array(o.location); uv = me.uv_layers[0].data
        for f in me.polygons:
            q = MATERIALS.get(me.materials[f.material_index].name, {})
            if not q.get("tex"): continue
            P = W[list(f.vertices)] - np.asarray(q.get("origin", (0, 0, 0)), float); t = q["tile"]
            if "around" in q:
                c, d = [np.asarray(v, float) for v in q["around"]]; d = d / np.linalg.norm(d); s_ = np.cross(d, [0, 0, 1.] if abs(d[2]) < .9 else [1., 0, 0]); s_ /= np.linalg.norm(s_); w = P + np.asarray(q.get("origin", (0, 0, 0)), float) - c; l = w @ d; w = w - l[:, None] * d; a = np.arctan2(w @ np.cross(d, s_), w @ s_); a0 = math.atan2(w.mean(0) @ np.cross(d, s_), w.mean(0) @ s_) % (2 * np.pi) if q.get("Alpha", 1) < 1 else a[0]; a = a0 + (a - a0 + np.pi) % (2 * np.pi) - np.pi; Q = np.c_[(l - np.linalg.norm(w, axis=1)) / t[0] - (.26 if q.get("Alpha", 1) < 1 else 0) + (.5 if q.get("Alpha", 1) < 1 and np.array(f.normal[:]) @ w.mean(0) < 0 else 0), a / (2 * np.pi)]      # a wall of glass: the inner skin takes the other half of the picture
            else:
                g = np.asarray(q.get("grain", (1, 0, 0)), float); i = int(np.abs(g).argmax()); n_ = np.abs(np.array(f.normal[:])); j = [k for k in range(3) if k != i]; k = j[0] if n_[j[1]] >= n_[j[0]] else j[1]
                if n_[i] > max(n_[j[0]], n_[j[1]]): i, k = j
                Q = np.c_[P[:, i] / t[0], P[:, k] / t[1]]
            for l_, v in zip(f.loop_indices, Q): uv[l_].uv = v
    O = {}
    for n, p in PARTS.items():
        fx = n.startswith("Fx_"); me = mesh(n, p["V"] - p["joint"], p["F"], p["M"], p["G"], fx, p["soft"]); uv = me.uv_layers.new(name="UV")
        for i, f in enumerate(me.polygons):
            for l, v in zip(f.loop_indices, UV.get((n, i)) or [(.5, p["T"][w]) for w in p["F"][i]]): uv.data[l].uv = v
        o = O[n] = bpy.data.objects.new(n, me); o.location = p["joint"]; S.collection.objects.link(o); tmp = []
        for v, f, *r in p["cuts"]:
            v = np.asarray(v, float)[:, :3]; f = f if sum(np.dot(v[a], np.cross(v[b], v[c])) for a, b, c in f) > 0 else [t[::-1] for t in f]
            c = bpy.data.objects.new("cut", mesh("cut", np.asarray(v) - p["joint"], f, [r[0]] * len(f) if isinstance(r[0], str) else r[0], r[1] if len(r) > 1 and r[1] is not None else list(range(len(f))))); c.location = p["joint"]; S.collection.objects.link(c); m = o.modifiers.new("cut", "BOOLEAN"); m.operation, m.solver, m.object, m.material_mode = "DIFFERENCE", "EXACT", c, "TRANSFER"; tmp.append(c)
        if p["bevel"] and tmp: flat(o); [bpy.data.objects.remove(c) for c in tmp]; tmp = []; clean(o.data)      # a bevel on the crumbs of a cut disappears
        if p["bevel"]: m = o.modifiers.new("bevel", "BEVEL"); w_ = p["bevel"] / px(p["V"].mean(0)); m.width, m.segments, m.limit_method, m.angle_limit, m.harden_normals = p["bevel"], 1 if w_ < DETAIL["bevel"] else 2 if w_ < 3 * DETAIL["bevel"] else 3, "ANGLE", math.radians(30), True; m.use_clamp_overlap = p.get("clamp", True); o.modifiers.new("normals", "WEIGHTED_NORMAL").keep_sharp = True
        if o.modifiers:
            o.modifiers.new("tri", "TRIANGULATE").keep_custom_normals = True; flat(o); o.data.name = n; [bpy.data.objects.remove(c) for c in tmp]
            if not o.data.polygons: sys.exit(f"{n}: nothing left after its cuts, a cut is larger than the part")
        lay(o)
    S.view_layers[0].update(); COST = {n: sum(len(f.vertices) - 2 for f in O[n].data.polygons) for n in O}; home = {}      # details that never leave their carrier: written apart, delivered inside it
    for n in PARTS:
        q, k = n, 0
        while PARTS[q].get("into") and k < 20: q, k = PARTS[q]["into"], k + 1
        home[n] = q
    for q in set(home.values()):
        L = [O[n] for n in PARTS if home[n] == q and n != q]
        if L:
            with bpy.context.temp_override(active_object=O[q], object=O[q], selected_objects=[O[q], *L], selected_editable_objects=[O[q], *L]): bpy.ops.object.join()
    O = {n: O[n] for n in PARTS if home[n] == n}; S.view_layers[0].update()
    for n in O:
        p = dict(PARTS[n]); p["parent"] = home.get(p["parent"])
        if p["parent"]: O[n].parent = O[p["parent"]]; O[n].matrix_parent_inverse = O[p["parent"]].matrix_world.inverted()
    json.dump(J, open(os.path.join(out, "joints.json"), "w"), indent=1); json.dump({n: p["at"] for n, p in PARTS.items()}, open(os.path.join(out, "lines.json"), "w"), indent=1); 
    if any(m.get("tex") for m in MATERIALS.values()): bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "plain.blend"), copy=True)      # what lift.py unfolds
    if os.path.isdir("lift/tex") and not os.path.exists("lift/mesh.npz") and "--plain" not in sys.argv: print("NOT DRESSED: lift/tex is there without lift/mesh.npz, the model comes out in its plain sheets")
    if os.path.exists("lift/mesh.npz") and "--plain" not in sys.argv: import lift; lift.dress(O, "lift", {m: lin(np.array(c) / 255) for m, c in RECOLOUR.items()})
    [bpy.data.meshes.remove(q) for q in list(bpy.data.meshes) if not q.users]      # one name for the part and its mesh: what the joining left behind held it, hence the .001
    for n in O: O[n].data.name = n + "_"
    for n in O: O[n].data.name = n
    for i in bpy.data.images:      # packed: no folder of this computer in the files
        if i.packed_file:
            i.filepath_raw = "//" + os.path.basename(i.filepath_raw.replace("\\", "/"))
            for q in i.packed_files: q.filepath = i.filepath_raw      # the packed copy keeps a path of its own
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, "model.blend")); bpy.ops.export_scene.gltf(filepath=os.path.join(out, "model.glb"), export_format="GLB", export_animations=False); im and save_layer(os.path.join(out, "light.npz"), lit, os.path.join(out, "model.glb"), lit); T_ = sum(COST.values()); print("BUILT", len(O), "parts", T_, "triangles, under 20,000" if T_ < 20000 else "triangles, RULE ONE: the whole model stays under 20,000"); print("COST " + ", ".join(f"{n} {c}" for n, c in sorted(COST.items(), key=lambda t: -t[1])[:16]))

def gate_word(folder):
    """The proofs still missing before the first mesh, said at each preview: nobody runs a gate that nothing mentions."""
    f = os.path.join(folder, "state.json")
    if not os.path.exists(f): return
    import gate
    try: b = gate.check(f, "mesh")
    except Exception as x: b = [f"{type(x).__name__}: {x}"]
    k_ = lambda v: re.sub(r"[^a-z0-9]", "", str(v).lower()); have = {k_(n) for n in PARTS}
    try: z = [i for i in json.load(open(f, encoding="utf8")).get("inventory", []) if not i.get("one_piece") and k_(i.get("object") or i.get("part")) not in have]
    except ValueError: z = []
    if z: print("NOT BUILT YET, in the inventory: " + ", ".join(f'{i.get("part")}' + (f' ({i["object"]})' if i.get("object") else "") for i in z) + ". Build it, write the \"object\" that holds it, or \"one_piece\": why")
    if b: print(f"GATE mesh SHUT, {len(b)} missing: draft only. {b[0]}" + (f" | {b[1]}" if len(b) > 1 else ""))

def load(path):
    import importlib.util
    path = os.path.abspath(path); home = d = os.path.dirname(path); home = os.path.dirname(os.path.dirname(d)) if os.path.basename(os.path.dirname(d)) == ".turn" else d      # round.py builds a copy taken when it was asked
    sys.dont_write_bytecode = True; sys.path[:0] = [d, home, os.path.dirname(os.path.abspath(__file__))]; os.chdir(home); s = importlib.util.spec_from_file_location("model", path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    if "bpy" not in sys.modules and (q := re.findall(r"^\s*(?:import|from) (scipy|PIL|cv2|skimage)", open(path, encoding="utf8").read(), re.M)): print(f"WARNING model.py uses {', '.join(sorted(set(q)))}: this preview works, the build in Blender will fail. NumPy only; traced(), rim(), smooth() of this kit solve and interpolate")
    if "--plain" not in sys.argv: recolour()

def test():
    Z = [(0, 0), (10, 0), (20, .5), (30, 0), (30, 9), (20, 9.5), (10, 9), (0, 9)]; T = ears(Z, list(range(8))); A = lambda t: abs((Z[t[1]][0] - Z[t[0]][0]) * (Z[t[2]][1] - Z[t[0]][1]) - (Z[t[2]][0] - Z[t[0]][0]) * (Z[t[1]][1] - Z[t[0]][1])) / 2; assert len(T) == 6 and abs(sum(map(A, T)) - 270) < 1e-6 and max(abs(Z[a][0] - Z[b][0]) for t in T for a in t for b in t) <= 10      # six near squares cut once each, no triangle across
    assert "scipy" not in sys.modules and "PIL" not in sys.modules, "Blender has neither"; m = np.zeros((40, 60), bool); m[5, 7] = m[30, 50] = True; r, q = nearest(m); assert (r[0, 0], q[0, 0], r[39, 59], q[39, 59]) == (5, 7, 30, 50)
    closed = lambda V, F: (lambda E: all(E.get((b, a), 0) == n == 1 for (a, b), n in E.items()))((lambda E: [E.__setitem__(e, E.get(e, 0) + 1) for f in F for e in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0]))] and E)({})); vol = lambda V, F: sum(np.dot(V[a], np.cross(V[b], V[c])) for a, b, c in F) / 6
    a = .35; R = np.array([[math.cos(a), -math.sin(a) * 0, 0], [0, 0, -1], [0, 1, 0]]); f = np.array([math.sin(a), math.cos(a), 0]); r = np.array([math.cos(a), -math.sin(a), 0]); R = np.array([r, [0, 0, -1.], f]); use(dict(R=R, eye=-f * 20 + [0, 0, 2], focal_px=900, center=[400, 300], size=[800, 600])); assert np.allclose(see(on(500, 200, .5))[0], [[500, 200]]) and abs(on(500, 200, .5)[1] - .5) < 1e-9
    n = np.array([1., 0, 0]); P = np.random.default_rng(1).uniform([.3, -1, 0], [2, 1, 4], (12, 3)); m = P * [-1, 1, 1]; PAIRS.update({f"p{i}": (see(q)[0][0], see(p)[0][0]) for i, (p, q) in enumerate(zip(P, m))}); C["distance"] = 20 * math.cos(a); symmetry(); x, d = C["axis"]; assert abs(abs(d @ n) - 1) < 1e-4, d; symmetry("p3", P[3][2]); got = np.array([pair(k) for k in PAIRS]); assert np.abs(got - P).max() < .02, np.abs(got - P).max()
    ring = [(300, 200), (400, 200), (400, 300), (300, 300)]; S = dict(solid=solid([("a", ring), ("b", [(400, 200), (480, 250), (400, 300)])], 0, .5, holes=[(0, [(330, 230), (360, 230), (360, 260), (330, 260)])]), tube=tube([(300, 200, 0, 20), (320, 300, .2, 15), (400, 380, 0, 0)], ["a", "b"]), lock=lock([(300, 200, 0), (340, 260, -.3), (330, 340, -.2), (380, 400, 0)], [18, 26, 14, 0], "a", out=(0, 0, 2)), link=link(400, 300, 0, 0, 1, 10, 6, 3, 2, 40, "a"), turned=turned((0, 0, 1), (1, 0, 0), [(0, 0), (0, 1), (.4, 1), (.4, 0)], "a"), box=box((0, 0, 1), (1, 2, 3), "a", 20))
    f = surface(*S["solid"][:2]); assert abs(float(f(350, 220)) - 0) < 1e-6, f(350, 220); f = surface(*S["box"][:2]); w = f(400, 300); S.update(pad=pad(oval(400, 300, 30, 20), f, "a", .01, dome=.02), corner=pad([(380, 280), (420, 280), (420, 320), (380, 320)], plane((0, 0, 0), (800, 0, 1), (0, 600, 0)), "a", soft=0), band=band([(380, 300), (400, 290), (420, 300)], [2, 6, 0], f, "a", .01), dome=band([(380, 300), (420, 300)], [6, 6], f, "a", dome=.03), ribbon=ribbon([(300, 200, 0, 300, 230, 0), (350, 200, -.3, 350, 230, -.3), (400, 200, 0, 400, 230, 0), (350, 200, .3, 350, 230, .3)], "a"), bead=bead(400, 300, 0, 30, 20, "a", 30, tip=20)); q = see(S["bead"][0])[0]; assert 53 < np.ptp(q[:, 0]) < 58, np.ptp(q, 0); assert (shade(S["lock"], (200, 0), (400, 1))[0][:, 3] <= 1).all()
    for k, (V, F, M, G) in S.items(): assert closed(V, F), k; assert len(G) == len(F), k
    lid = Fold([(0, 0, 0), (0, 0, 2), (0, 2, 4), (0, 4, 2)], (1, 0, 0)); a, b = 2., 2 * 2 ** .5; V, F, M, G = stamp(dict(out=[(0, .5), (1, .5), (1, a + b + .5), (0, a + b + .5)], holes=[[(.3, 1.8), (.7, 1.8), (.7, 2.4), (.3, 2.4)]]), lid, "a", .1, 0.); assert closed(V, F), "folded plate"; assert abs(lid(3, 1, .1)[1] + .1) < 1e-9; assert abs(vol(V, F) - .4678) < .0005, vol(V, F); W, E, *_ = stamp(dict(out=[(0, .5), (1, .5), (1, 3), (0, 3)]), lid, "a", .1, None); assert sum(abs(q[0] @ np.cross(q[1] - q[0], q[2] - q[0])) < 1e9 for q in W[np.array(E)]) == len(E) and not closed(W, E) and all(np.cross(W[f[1]] - W[f[0]], W[f[2]] - W[f[0]])[1] <= 1e-9 for f in E if max(W[v][2] for v in f) < 2.1 and np.ptp([W[v][1] for v in f]) < 1e-9), "the open plate shows its back"; n = {}; [n.setdefault(g, []).append(unit3(np.cross(V[f[1]] - V[f[0]], V[f[2]] - V[f[0]]))) for f, g in zip(F, G)]; assert all(np.ptp(q, 0).max() < 1e-6 for q in n.values()), "a face that is not flat"
    assert abs(abs(vol(*S["box"][:2])) - 6) < 1e-9 and abs(vol(*S["turned"][:2])) > 1.2
    k = np.linspace(0, 2 * np.pi, 16, endpoint=False); one = np.c_[np.cos(k), np.sin(k), 0 * k]; two = lambda x: np.c_[x + np.cos(k), 0 * k, np.sin(k)]; assert hooked(one, two(1))[0] and not hooked(one, two(2.5))[0] and abs(hooked(one, two(2.5))[1] - .5) < .03, "links"
    for k, s in dict(wire=wire([(0, 0, 1), (1, 0, 1), (1, 0, 2)], [.1, .1, .05], "a"), hoop=hoop((0, 0, 1), (1, 0, 0), (0, .2, 1), .5, .3, .06, "a"), stud=stud((0, 0, 1), (0, -1, 0), .2, .1, "a"), trace_wire=trace_wire([(300, 200), (340, 220), (360, 300)], "y", 0, .05, "a")).items(): assert closed(*s[:2]) and len(s[3]) == len(s[1]) and abs(vol(*s[:2])) > 1e-4, k
    assert np.abs(see(trace_wire([(300, 200), (340, 220), (360, 300)], "y", 0, 1e-6, "a")[0])[0] - [360, 300]).sum(1).min() < .01
    up_, dn_ = [[(300 + 20 * i, y + 3 * i) for i in range(9)] for y in (200, 260)]; dn_ = [(x + 10, y) for x, y in dn_[:-1]]; V, F, *_ = coil(up_, dn_, "y", 0, .06, "a"); q_ = see(V)[0]; assert closed(V, F) and len(F) == 8 * 11 * 12 + 8 and max(abs(q_[np.abs(q_[:, 0] - x) < 7][:, 1].min() - y) for x, y in up_[1:-1]) < 1.5 and max(abs(q_[np.abs(q_[:, 0] - x) < 7][:, 1].max() - y) for x, y in dn_[1:-1]) < 1.5, "every turn touches the two edges read on the picture"
    p_ = px((0, 0, 1)); n_ = [sides_for((0, 0, 1), r * p_) for r in (.3, 5, 40, 160)]; assert n_ == sorted(n_) and n_[0] < 6 and n_[-1] < 60 and all(r * (1 - math.cos(math.pi / n)) <= DETAIL["off"] + 1e-6 for r, n in zip((5, 40, 160), n_[1:])) and sides_for((0, 0, 1), 40 * p_, 2) < n_[2], n_
    assert fewer([(0, 0), (1, .01), (2, 0), (3, 2)], [], .1) == [0, 2, 3] and fewer([(0, 0), (1, .01), (2, 0), (3, 2)], [1], .1) == [0, 1, 2, 3]
    s = turned((0, 0, 1), (0, 0, 1), [(0, 0), (0, 1), (1, 1), (1, 0)], "a"); assert len({math.floor(g) for g in soften(s)[3]}) == 3 and len(set(soften(s)[3])) < 20; assert 8 < len(set(s[3])) and len(set(soften(S["box"])[3])) == 6
    hump = [("a", [(300, 200), (400, 200), (350, 250, -.4)]), ("b", [(400, 200), (400, 300), (350, 250, -.4)]), ("a", [(400, 300), (300, 300), (350, 250, -.4)]), ("a", [(300, 300), (300, 200), (350, 250, -.4)])]
    v, f, *_ = prism([(0, 0, 0), (2, 0, 0), (2, 0, 1), (1, 0, .4), (0, 0, 1)], (0, .3, 0), "a"); assert closed(v, f) and abs(sum(np.dot(v[a], np.cross(v[b], v[c])) for a, b, c in f) / 6 - 1.4 * .3) < 1e-9; p = facing(210.5, 180.5, "y", 1.); assert abs(p[1] - 1) < 1e-9 and np.abs(see(p)[0] - [210.5, 180.5]).max() < 1e-6
    for rel, want in ((1, .9), (-1, .5)): V, F, M, G = solid(hump, 0, .5, relief=rel); assert closed(V, F) and abs(max(V @ LOOK) - want) < .03 and M.count("b") == 2, (rel, max(V @ LOOK))      # the bump of the front comes out behind, or the sheet stays parallel
    assert max(solid(hump, 0, .5, deepest=.3)[0] @ LOOK) < .31
    COLORS.update(a=(200, 100, 50), b=(90, 90, 90)); add("Blade", *solid([("a", [(100, 100), (200, 100), (200, 200), (100, 200)])], 0, .4)); add("Cross", *solid([("b", [(130, 130), (170, 130), (170, 170), (130, 170)])], -.06, .1), parent="Blade"); n0 = draw()[1]; other_side("Cross"); p = PARTS["Cross"]; assert closed(p["V"], p["F"]) and max(p["V"] @ LOOK) > max(PARTS["Blade"]["V"] @ LOOK) and vol(p["V"], p["F"]) * vol(*[PARTS["Blade"][k] for k in "VF"]) > 0 and (draw()[1] == n0).all(); PARTS.clear()      # seen behind, never in front
    t = S["lock"][0][:, 3]; assert t.min() == 0 and t.max() == 1; MATERIALS["h"] = dict(base=[(0, (1, 0, 0)), (1, (0, 0, 1))]); assert colour("h", 0)[0] > 250 and colour("h", 1)[2] > 250; COLORS.update(a=(200, 100, 50), b=(90, 90, 90)); add("Plate", *S["solid"]); img, ids = draw(); a, b = around(200); assert len(a) == 200 and (a != 128).any() and (b != 128).any() and C["size"] == [800, 600] and not faults(); PARTS["Plate"]["F"][0] = PARTS["Plate"]["F"][0][::-1]; assert faults(); PARTS["Plate"]["F"][0] = PARTS["Plate"]["F"][0][::-1]; assert (ids > 0).sum() > 9000 and ids[245, 345] == 0 and not (img[ids > 0] == [255, 0, 255]).all(1).any(); import tempfile; g = os.path.join(tempfile.mkdtemp(), "s.png"); k0 = dict(C); sides(g, "Plate"); assert os.path.getsize(g) > 500 and list(C) == list(k0); q = lines(np.zeros((600, 800, 3))); assert (q[..., 0] == 255).any() and not q[245, 345].any(); import hand, wrap; h_ = hand.demo(); q = given(h_["Palm"], "a"); assert len(q[1]) == hand.triangles({"p": h_["Palm"]}) == len(q[3]); add("Palm", *q); b_ = wrap.band(PARTS["Palm"]["V"], PARTS["Palm"]["F"], np.mean(PARTS["Palm"]["V"], 0), (0, 0, 1), .1, .02, .03); add("Cuff", *given(b_, "b"), parent="Palm"); assert not faults(); assert "scipy" not in sys.modules, "Blender has no SciPy"
    ball = lambda x, r, m: skin([np.array([[x + r * math.sin(v) * math.cos(u), r * math.sin(v) * math.sin(u), r * math.cos(v)] for u in 2 * np.pi * np.arange(16) / 16]) for v in np.linspace(.12, 3.02, 9)][::-1], m)
    for x, n in ((0, 0), (.21, 1)):      # a head inside its helmet, then coming out of its side
        PARTS.clear(); add("Shell", *ball(0, 1, "a")); add("Core", *ball(x, .8, "b"), parent="Shell"); q = pokes(200); assert len(q) == n and all("Core comes out of Shell" in l for l in q), q
    vol = lambda S: (lambda P, f: (P[f[:, 0]] * np.cross(P[f[:, 1]], P[f[:, 2]])).sum() / 6)(np.asarray(S[0], float)[:, :3], np.asarray(S[1])); G_ = lambda z: [[(x, z + .1 * x * x, y) for x in (0, .5, 1.)] for y in (0, 1.)]; q = 2 * np.pi * np.arange(9) / 9
    for S in (sheet(G_(0), G_(.2), "a"), sheet(G_(.2), G_(0), "a"), loop([[(math.cos(a) * r_, math.sin(a) * r_, z) for r_, z in ((1, 0), (1.2, 0), (1.2, .3), (1, .3))] for a in q], "a"), rev([(200, 0, 0, 0), (240, 40, 30, 20), (300, 50, 40, 20), (330, 0, 0, 0)], "a", 320, 0.), laid([(300, 200), (380, 210)], [(300, 260), (380, 250)], lambda x, y: 0., "a")): assert closed(S[0], S[1]) and vol(S) > 0, vol(S)
    n_ = unit3([.2, -.35, .9]); c_ = on(330, 220, 0.); u_ = unit3(np.cross(n_, [1, 0, 0])); w_ = np.cross(n_, u_); O_ = [see(c_ + 60 * px(c_) * (math.cos(a) * u_ + math.sin(a) * w_))[0][0] for a in q]; c2, n2, r2 = rim(O_, 0.); assert n2 @ n_ > .9995 and abs(r2 / (60 * px(c_)) - 1) < .01 and np.linalg.norm(c2 - c_) < px(c_), (n2, n_, r2, 60 * px(c_)); T_ = traced(lambda a, b: c_ + b * (math.cos(a) * u_ + math.sin(a) * w_), [O_[2]], (1.2, 30 * px(c_)), .3)[0]; assert abs(T_[0] - q[2]) < 1e-3 and abs(T_[1] - 60 * px(c_)) < 1e-3
    F_ = Frame((.2, 0, 1), (1, .2, .1)); near = lambda a, b: np.allclose(a, b, atol=1e-6); assert near(F_.on(*see(F_(.3, -.2, .1))[0][0], .1), (.3, -.2)) and near(F_.round(*see(F_.polar(.3, 25, .5))[0][0], .5), (.3, 25)) and abs(np.linalg.det([F_.a, F_.b, F_.c]) - 1) < 1e-9
    R_ = lambda a: .5 + .1 * a; S_ = lambda a, t, d: F_.polar(a, t, R_(a) - d); A_, T_ = np.linspace(-1, 1, 5), np.arange(0, 360, 30.); plain = hollow(S_, A_, T_, [], "a"); K = [(slot(-.6, .6, 20, 6, (.1, .1)), .08, (.95, .7)), (slot(-.6, .6, 34, 5), .08, (.95, .7), "b"), (slot(-.3, .3, 359, 7), -.06, (.9, .6)), (slot(-.8, -.7, 180, 60), .05, (.6, .98))]; cut_ = hollow(S_, A_, T_, K, "a")
    for S in (plain, cut_): assert closed(S[0], S[1]) and vol(S) > 0 and len(S[1]) == len(S[2]) == len(S[3]), "hollow"
    one = hollow(S_, A_, T_, K[:1], "a"); rib = hollow(S_, A_, T_, K[2:3], "a"); assert vol(one) < vol(plain) - .002 < vol(plain) + .002 < vol(rib) and "b" in cut_[2], (vol(one), vol(plain), vol(rib))
    B_ = box((0, 0, 0), (2, 2, 2), "a"); hole = lambda x, r, n=8: [(x + r * math.cos(q), r * math.sin(q), 1.) for q in 2 * np.pi * np.arange(n) / n]; c1 = carve(B_, [hole(-.5, .3), hole(.5, .3)], .5, 1., "b"); area_ = .09 * 4 * math.sin(math.pi / 4); assert closed(*c1[:2]) and abs(vol(c1) - (8 - 2 * .5 * area_)) < 1e-6 and c1[2].count("b") == 2 * (16 + 6); c2 = carve(c1, [hole(0, .1)], -.2, 1., "b"); assert closed(*c2[:2]) and abs(vol(c2) - vol(c1) - .2 * area_ / 9) < 1e-6; c3 = carve(c1, [[(x, y, .5) for x, y, _ in hole(.5, .1)]], .1, 1.); assert closed(*c3[:2]) and vol(c3) < vol(c1), "a hole in the bottom of a hole"
    for bad_ in ([hole(1., .3)], [[(x, y, 3.) for x, y, _ in hole(0, .2)]]):
        try: carve(B_, bad_, .1); assert 0, "carve took a hole outside its face"
        except SystemExit: pass
    l_ = [((300, 200), (380, 190), .2), ((320, 300), (390, 310), .15, 4), ((340, 400), (420, 420), .2)]; L_ = limb(l_, "a", .3); assert closed(*L_[:2]) and vol(L_) > 0; X_ = see(np.asarray(L_[0])[:, :3])[0]; Y_ = X_[np.abs(X_[:, 1] - 305) < 25]; assert abs(X_[:, 0].min() - 300) < 3 and abs(Y_[:, 0].min() - 320) < 3 and abs(Y_[:, 0].max() - 390) < 3, (X_.min(0), Y_.min(0), Y_.max(0))      # the outline, not the middle, on both lines
    c_ = see(F_.at)[0][0]; sq_ = lambda k: [tuple(c_ + v) for v in ((-k, -k), (k, -k), (k, k), (-k, k))]; m_ = dict(out=sq_(9), holes=[sq_(4)])
    for f_ in (lambda x, y, h: F_(*F_.on(x, y), h), lambda x, y, h: F_.polar(*F_.round(x, y, .5), .5 + h)): D_ = stamp(m_, f_, "a", 1e-6); q_ = see(D_[0][:8])[0]; assert closed(*D_[:2]) and vol(D_) > 0 and all(np.hypot(*(q_ - q).T).min() < .01 for q in m_["out"] + m_["holes"][0]), "stamp"
    w_ = spots([(0, 0, 1)] * 3 + [(1, 0, 1)], np.array([(0, 0, 0), (2, 2, 2.)])); assert "3 near [0.0, 0.0, 1.0] (pixel" in w_ and "1 near [1.0" in w_, w_
    PARTS.clear(); V_, F__, M_, G__ = box((0, 0, 1), (1, 1, 1), "a"); add("Open", V_, F__[:-1], "a", G__[:-1]); w_ = faults(); assert any("BAD EDGES Open: 3" in l and "WHERE" in l for l in w_), w_
    print("kit.py OK")

if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
    if not a: test(); sys.exit()
    if a[0] == "build": out = os.path.abspath(a[2]); load(a[1]); build(out)
    elif a[0] == "geo":
        out = os.path.abspath(a[2]); load(a[1]); P = {n: p for n, p in PARTS.items() if not n.startswith("Fx_")}; k = np.cumsum([0] + [len(p["V"]) for p in P.values()]); np.savez(out, V=np.vstack([p["V"] for p in P.values()]), T=np.vstack([np.array(p["F"]) + i for p, i in zip(P.values(), k)]), G=np.array([n for n, p in P.items() for _ in p["F"]])); print("geometry of", len(P), "parts")
    elif a[0] == "state":
        p = os.path.abspath(a[2]); load(a[1]); s = json.load(open(p, encoding="utf8")); have = {i.get("object") or i["part"] for i in s.setdefault("inventory", [])}; W, H = C["size"]; I = draw()[1]; new = 0
        for k, (n, q) in enumerate(PARTS.items(), 1):
            b = see(q["V"])[0]; l, h = np.clip(b.min(0), 0, [W, H]), np.clip(b.max(0), 0, [W, H]); box = [int(l[0]), int(l[1]), int(math.ceil(h[0])), int(math.ceil(h[1]))]
            if n not in have: new += 1; s["inventory"].append(dict(part=n, box=box, material=str(q["M"][0]), relief="raised", attached_to=q["parent"] or "root", seen=n.startswith("Fx_") or bool((I == k).sum() > 15), **({"one_piece": "in " + q["into"]} if q.get("into") else {})))
        json.dump(s, open(p, "w", encoding="utf8"), indent=1, ensure_ascii=False); print(new, "parts added to the inventory,", len(have), "were there")
    elif a[0] == "pixel":
        use(a[1]); k = dict(v.split("=") for v in a[2:] if "=" in v); v3 = lambda s: [float(v) for v in s.split(",")]; F = Frame(v3(k.get("at", "0,0,0")), v3(k.get("along", "1,0,0")), v3(k["out"]) if "out" in k else None); r = float(k["round"]) if "round" in k else None; print(f"a along {F.a.round(4).tolist()}, " + ("degrees from" if r else "b") + f" {(F.c if r else F.b).round(4).tolist()}" + (f" towards {F.b.round(4).tolist()}" if r else ""))
        for b in (v3(v) for v in a[2:] if "=" not in v): q = F.round(*b, r) if r else F.on(*b, float(k.get("plane", 0))); p = F.polar(*q, r) if r else F(*q, float(k.get("plane", 0))); d = np.abs(see(p)[0][0] - b).max(); print(f"{b}  a {q[0]:.4f}  {'degrees' if r else 'b'} {q[1]:.4f}  3D {p.round(4).tolist()}" + ("  BESIDE the cylinder, this is its outline" if d > .5 else ""))
    elif a[0] == "axis": load(a[1]); symmetry(a[2] if len(a) > 2 else None, show=True)
    elif a[0] == "sides": out = os.path.abspath(a[2]); load(a[1]); sides(out, *a[3:5]); gate_word(os.getcwd())
    elif a[0] == "preview": edges = "--lines" in a; a = [v for v in a if v != "--lines"]; i = a.index("--ids") if "--ids" in a else None; ids = os.path.abspath(a[i + 1]) if i else None; a = a[:i] if i else a; out = os.path.abspath(a[2]); load(a[1]); q = [[int(v) for v in b.split(",")] for b in a[3:] if "," in b]; preview(out, q if len(q) > 1 else q[0] if q else None, next((int(v) for v in a[3:] if "," not in v), 1), ids, edges); gate_word(os.getcwd())
    else: sys.exit(__doc__)
