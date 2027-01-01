"""Reopen a GLB in an empty scene and compare it with its source, rig included. For static models use verify.py.
blender -b --factory-startup --python-exit-code 1 -P rig_check.py -- model.glb source.blend rig.json [reopened.blend] [skip-prefix ...]
problems lists what must be fixed: lost parts or bones, moved pivots, changed triangles, inside-out shells, open edges, missing UVs or images. gate.py reads this file."""
import sys; sys.dont_write_bytecode = True
import bpy, hashlib, json, os, sys
import numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; glb, src, out = map(os.path.abspath, a[:3]); again = os.path.abspath(a[3]) if len(a) > 3 and a[3].endswith(".blend") else None; skip = a[4 if again else 3:]
def measure():
    bpy.context.view_layer.update(); R, B, P = {}, {}, {}
    for r in [o for o in bpy.data.objects if o.type == "ARMATURE"]:
        for b in r.data.bones: B[b.name] = r.matrix_world @ b.head_local; P[b.name] = b.parent.name if b.parent else None
    shapes = {b.custom_shape.name for o in bpy.data.objects if o.type == "ARMATURE" for b in o.pose.bones if b.custom_shape}
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name in shapes or any(o.name.startswith(p) for p in skip): continue
        me = o.data; me.calc_loop_triangles(); V = np.array([o.matrix_world @ v.co for v in me.vertices]); T = np.array([t.vertices for t in me.loop_triangles])
        if not len(T): continue
        _, u = np.unique(np.round(V, 4), axis=0, return_inverse=True); u = u.ravel(); p = list(range(u.max() + 1)); ar = {}
        def r(i):
            while p[i] != i: p[i] = p[p[i]]; i = p[i]
            return i
        for x, y, z in u[T]: p[r(x)] = r(y); p[r(y)] = r(z)
        vol = np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])) / 6; g = np.array([r(i) for i in u[T[:, 0]]])
        for t in u[T]:
            for i in range(3): e = int(t[i]), int(t[(i + 1) % 3]); ar[e] = ar.get(e, 0) + 1
        R[o.name] = dict(tri=len(T), mn=V.min(0), mx=V.max(0), inside_out=sum(vol[g == k].sum() <= 0 for k in set(g)), open=sum(ar.get((y, x), 0) != n for (x, y), n in ar.items()), uv=bool(me.uv_layers), loose=bool(B) and any(not v.groups for v in me.vertices))
    return R, B, P
bpy.ops.wm.open_mainfile(filepath=src); S, So, Sp = measure(); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb); E, Eo, Ep = measure(); both = set(S) & set(E); size = float(np.max([e["mx"] for e in E.values()], 0).max() - np.min([e["mn"] for e in E.values()], 0).min()); bad = []
def say(t, l):
    if l: bad.append(f"{t}: {sorted(l)[:12]}")
say("parts lost", set(S) - set(E)); say("parts added", set(E) - set(S)); say("bones lost or added", set(So) ^ set(Eo)); say("bone parent changed", [n for n in Eo if n in Sp and Ep[n] != Sp[n]]); say("pivot moved", [n for n in Eo if n in So and (Eo[n] - So[n]).length > size * 1e-4])
say("triangles changed", [n for n in both if S[n]["tri"] != E[n]["tri"]]); say("moved or resized", [n for n in both if max(abs(E[n]["mn"] - S[n]["mn"]).max(), abs(E[n]["mx"] - S[n]["mx"]).max()) > size * 1e-3])
for k, t in (("inside_out", "inside-out shells"), ("open", "open or badly wound edges"), ("loose", "vertices without a bone")): say(t, [n for n, e in E.items() if e[k]])
say("no UV", [n for n, e in E.items() if not e["uv"]]); say("empty image", [i.name for i in bpy.data.images if not i.size[0] and i.source == "FILE"])
r = dict(file=os.path.basename(glb), file_sha=hashlib.sha256(open(glb, "rb").read()).hexdigest(), triangles=sum(e["tri"] for e in E.values()), parts=len(E), bones=len(Eo), images=[[i.name, *i.size] for i in bpy.data.images if i.size[0]], problems=bad); json.dump(r, open(out, "w"), indent=1); print(json.dumps(r, indent=1))
if again: bpy.ops.wm.save_as_mainfile(filepath=again)
