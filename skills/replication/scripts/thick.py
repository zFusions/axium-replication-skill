"""Depth of each piece, decided before building. A picture from the front does not show it: a body copied without it is a sheet seen from the side, and it cannot be thickened at the end (tried: "it took 400 kilos").
In state.json, BEFORE the first mesh, the big volumes of the subject by the name of their piece in "groups" (or of the part):
 "depth": {"Torso": [0.5, "chest of a character, shadow agrees"], "Wing left": [0.6, "opened 30 degrees backwards"], "Cape": [0.2, "cloth"]}
 the number: depth from front to back, over the smaller of width and height in the picture (the depth itself, in the units of the model, is understood too). How to choose it: references/thickness.md
python thick.py model.glb state.json [front=x,y,z]     DEPTH, planned and built, one line per piece. kit.py preview and turn.py print it too
Self-test: python thick.py"""
import fnmatch, json, math, struct, sys
import numpy as np
THIN, OFF = .45, .2

def meshes(glb):
    """Name, parent, triangles in Blender axes of every mesh of a GLB, no Blender."""
    b = open(glb, "rb").read(); n = struct.unpack_from("<I", b, 12)[0]; j = json.loads(b[20:20 + n]); D = b[28 + n:]; N = j["nodes"]; up = {c: i for i, q in enumerate(N) for c in q.get("children", [])}; R = []
    def acc(i): a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; t = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1"}[a["componentType"]]; k = {"SCALAR": 1, "VEC3": 3}[a["type"]]; w = np.dtype(t).itemsize * k; s = v.get("byteStride", w); o = v.get("byteOffset", 0) + a.get("byteOffset", 0); return np.frombuffer(np.lib.stride_tricks.as_strided(np.frombuffer(D, "u1", s * (a["count"] - 1) + w, o), (a["count"], w), (s, 1)).tobytes(), t).reshape(-1, k)
    def mat(q):
        if "matrix" in q: return np.array(q["matrix"], float).reshape(4, 4).T
        x, y, z, w = q.get("rotation", [0, 0, 0, 1]); M = np.eye(4); M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * q.get("scale", [1, 1, 1]); M[:3, 3] = q.get("translation", [0, 0, 0]); return M
    for i, q in enumerate(N):
        if "mesh" not in q: continue
        M, k = np.eye(4), i
        while k is not None: M = mat(N[k]) @ M; k = up.get(k)
        T = []
        for p in j["meshes"][q["mesh"]]["primitives"]: v = acc(p["attributes"]["POSITION"]).astype(float) @ M[:3, :3].T + M[:3, 3]; T.append(v[acc(p["indices"]).ravel().astype(int)].reshape(-1, 3, 3))
        R.append((q.get("name", str(i)), N[up[i]].get("name") if i in up else None, np.stack([(t := np.concatenate(T))[..., 0], -t[..., 2], t[..., 1]], -1)))
    return R
def measure(R, front=(0, -1, 0), table=None):
    """{piece: (ratio, share of the picture)}. R: (name, parent or None, triangles n x 3 x 3)."""
    from explode import share
    names = {r[0] for r in R}; who, _ = share([r[0] for r in R], {r[0]: r[1] if r[1] in names else None for r in R}, table); f = np.array([front[0], front[1], 0.]); f = f / np.linalg.norm(f) if np.linalg.norm(f) > .2 else np.array([0, -1., 0]); A = np.array([np.cross([0, 0, 1.], f), [0, 0, 1.], f]); G, L = {}, {}
    for n, _, T in R: G.setdefault(who[n], []).append(np.asarray(T, float) @ A.T)
    for p, T in G.items():
        T = np.concatenate(T); w = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); P = T.reshape(-1, 3); w = np.repeat(w, 3); s = []
        for k in range(3): o = np.argsort(P[:, k]); q = np.cumsum(w[o]) / max(w.sum(), 1e-12); s.append(P[o[min(np.searchsorted(q, .99), len(o) - 1)], k] - P[o[np.searchsorted(q, .01)], k])      # a spike does not count
        L[p] = (s[2] / max(min(s[:2]), 1e-9), s[0] * s[1], s[2])
    t = sum(q[1] for q in L.values()); return {p: (round(float(r), 2), a / max(t, 1e-12), float(d)) for p, (r, a, d) in L.items()}
def compare(got, plan):
    """Lines to read, and the names that are wrong."""
    O, bad = [], []
    for p, v in (plan or {}).items():
        want = float(v[0] if isinstance(v, (list, tuple)) else v); k = [n for n in got if fnmatch.fnmatchcase(n, p)]
        if not k: O.append(f"DEPTH {p}: planned {want}, no such piece"); bad.append(p)
        for n in k:
            r = got[n][0]; e = r / max(want, 1e-9) - 1; e, r = (0, f"{got[n][2]:.2f} long, the plan gives a length") if abs(e) > OFF and len(got[n]) > 2 and abs(got[n][2] / max(want, 1e-9) - 1) <= .1 else (e, r); O.append(f"DEPTH {n}: {r}, planned {want}" + ("" if abs(e) <= OFF else "  TOO THIN" if e < 0 else "  TOO FAT")); bad += [n] * (abs(e) > OFF)
    for n, (r, a, *_) in sorted(got.items(), key=lambda t: t[1][0]):
        if r < THIN and a > .02 and not any(fnmatch.fnmatchcase(n, p) for p in plan or {}): O.append(f"DEPTH {n}: {r}  A SHEET SEEN FROM THE SIDE? not planned: write its number, or fix it now"); bad.append(n)
    return O, bad
def test():
    q = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float); F = [(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)]; B = lambda x, y, z: (q * (x, y, z))[np.array(F)]
    g = measure([("Torso", None, B(2, 1, 2)), ("Wing", "Torso", B(6, .3, 5)), ("Nail", "Torso", B(.1, .01, .1))]); assert g["Torso"][0] == .5 and g["Wing"][0] == .06, g
    assert compare(measure([("Box", None, B(10, 5.66, 4.7))]), {"Box": [5.66, "measured"]})[1] == [] and compare(measure([("Box", None, B(10, 3, 4.7))]), {"Box": [5.66, "measured"]})[1] == ["Box"]; O, bad = compare(g, {"Torso": [.5, "r6"]}); assert bad == ["Wing"], O; assert compare(g, {"Torso": [.9, ""], "W*": [.06, "flat sign"]})[1] == ["Torso"] and compare(g, {"Tail": [1, ""], "Wing": [.06, ""]})[1] == ["Tail"]
    assert measure([("a", None, B(2, 1, 2))], (1, 0, 0))["a"][0] == 2 and "Body" in measure([("Torso", None, B(2, 1, 2)), ("Star", "Torso", B(.2, .1, .2))], table={"Body": ["Torso"]}); print("thick.py OK")
if __name__ == "__main__":
    if len(sys.argv) == 1: test(); sys.exit()
    s = json.load(open(sys.argv[2], encoding="utf8")); f = [float(x) for x in next((a[6:] for a in sys.argv if a.startswith("front=")), "0,-1,0").split(",")]; O, bad = compare(measure([r for r in meshes(sys.argv[1]) if not r[0].startswith("Fx")], f, s.get("groups")), s.get("depth")); print("\n".join(O)); sys.exit(2 if bad else 0)
