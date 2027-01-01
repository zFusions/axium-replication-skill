"""After a CHANGE of an accepted replica: give the new model the light layer of the accepted one, face by face, for its lit scene. The model itself keeps its clean colours. Never use face_paint.py for that: it reads the reference where the new shape stands, and a longer horn takes the colour of the sky.
blender -b new/model.blend --python-exit-code 1 -P repaint.py -- accepted/model.blend accepted/light.npz ATLAS new/light.npz glb=new/model.glb [skip-prefix ...]
Old way, light burned into the atlas: -- accepted_painted.blend accepted_plain.png ATLAS out.blend
new_plain: the changed model with its plain atlas (image named ATLAS). accepted_plain: the plain atlas of the accepted model, same layout as its painted one.
Faces are matched by object name and vertex numbers, so a scaled, moved or recoloured part keeps its shade. New faces take the tone of the nearest accepted face that looks the same way, and are listed. Seconds, no render, no reference. Self-test: blender -b --factory-startup --python-exit-code 1 -P repaint.py"""
import sys; sys.dont_write_bytecode = True
import os, sys
import bpy, numpy as np
lin = lambda s: np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4)
def pixels(i): N = i.size[0]; a = np.empty(N * i.size[1] * 4, "f"); i.pixels.foreach_get(a); return a.reshape(i.size[1], N, 4)
def model(objects, skip=()):
    R = {}
    for o in objects:
        if o.type != "MESH" or not o.data.uv_layers or any(o.name.startswith(p) for p in skip): continue
        me = o.data; uv = me.uv_layers[0].data
        if any(len(p.vertices) != 3 for p in me.polygons): sys.exit(f"{o.name}: triangulate first")
        R[o.name] = [(tuple(p.vertices), np.array([uv[l].uv[:] for l in p.loop_indices]), np.array(o.matrix_world @ p.center), np.array((o.matrix_world.to_3x3() @ p.normal).normalized())) for p in me.polygons]
    return R
def sample(F, uv):
    h, w = F.shape[:2]; x, y = np.clip(uv[..., 0] * w - .5, 0, w - 1.001), np.clip(uv[..., 1] * h - .5, 0, h - 1.001); i, j = x.astype(int), y.astype(int); a, b = (x - i)[..., None], (y - j)[..., None]; return (F[j, i] * (1 - a) + F[j, i + 1] * a) * (1 - b) + (F[j + 1, i] * (1 - a) + F[j + 1, i + 1] * a) * b
def transfer(new, old, F, N):
    """Factor image for the new layout: F is painted over plain in the accepted layout."""
    out, best, fresh = np.ones((N, N, 3), "f"), np.full((N, N), -9.), {}; every = [t for q in old.values() for t in q]; C, D = np.array([t[2] for t in every]), np.array([t[3] for t in every]); size = np.ptp(C, 0).max() + 1e-9
    for name, faces in new.items():
        known = {tuple(sorted(t[0])): t for t in old.get(name, [])}
        for v, uv, c, n in faces:
            q = uv * N - .5; x0, y0 = np.maximum(np.floor(q.min(0)).astype(int) - 2, 0); x1, y1 = np.minimum(np.ceil(q.max(0)).astype(int) + 3, N); X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1)); d = (q[1, 0] - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (q[1, 1] - q[0, 1])
            if abs(d) < 1e-9: continue
            b = ((X - q[0, 0]) * (q[2, 1] - q[0, 1]) - (q[2, 0] - q[0, 0]) * (Y - q[0, 1])) / d; e = ((q[1, 0] - q[0, 0]) * (Y - q[0, 1]) - (X - q[0, 0]) * (q[1, 1] - q[0, 1])) / d; m = np.minimum(np.minimum(b, e), 1 - b - e); ok = m > -2 / max(np.sqrt(abs(d)), 1); t = known.get(tuple(sorted(v)))
            if t: B = np.clip(np.stack([1 - b - e, b, e], -1), 0, 1); B /= B.sum(-1, keepdims=True); val = sample(F, B @ np.array([t[1][t[0].index(k)] for k in v]))
            else: t = every[int(np.argmin(((C - c) ** 2).sum(1) / size ** 2 + .05 * (1 - D @ n)))]; val = np.broadcast_to(np.median(sample(F, np.random.default_rng(0).dirichlet([1, 1, 1], 24) @ t[1]), 0), (*m.shape, 3)); fresh[name] = fresh.get(name, 0) + 1
            z = ok & (m > best[y0:y1, x0:x1]); out[y0:y1, x0:x1][z] = val[z]; best[y0:y1, x0:x1][z] = m[z]
    return out, best > -9, fresh
def test():
    tri = lambda i, s=1., u=0.: ((3 * i, 3 * i + 1, 3 * i + 2), np.array([[.1, .1], [.4, .1], [.1, .4]]) + [u, 0], np.array([i * 5., 0, 0]) * s, np.array([0, 0, 1.])); F = np.ones((64, 64, 3)); F[:, :32] = .5; F[:, 32:] = .8; old = dict(a=[tri(0)], b=[tri(1, u=.5)]); out, seen, fresh = transfer(dict(a=[tri(0, 2, .5)], b=[tri(1, 2, 0)], c=[((7, 8, 9), tri(0)[1] + [0, .5], np.array([5., 0, 0]), np.array([0, 0, 1.]))]), old, F, 64); assert abs(out[10, 42, 0] - .5) < .02 and abs(out[10, 10, 0] - .8) < .02 and abs(out[42, 10, 0] - .8) < .02 and fresh == dict(c=1) and not seen[60, 60], (out[10, 42], out[10, 10], out[42, 10], fresh)
    print("repaint.py OK")
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if not a: test(); sys.exit()
    acc, plain, atlas, out = os.path.abspath(a[0]), os.path.abspath(a[1]), a[2], os.path.abspath(a[3]); own = out.endswith(".npz"); skip = [p for p in a[4:] if not p.startswith("glb=")]
    if atlas not in bpy.data.images: sys.exit(f"no image {atlas}: {[i.name for i in bpy.data.images]}")
    im = bpy.data.images[atlas]; new = model(bpy.data.objects, skip); keep = set(bpy.data.images)
    with bpy.data.libraries.load(acc) as (src, dst): names = list(src.objects); dst.objects = src.objects; dst.images = [n for n in src.images if n == atlas]
    if not dst.images: sys.exit(f"no image {atlas} in {acc}")
    P = pixels(dst.images[0])[..., :3]; Q = np.load(plain)["layer"].astype("f") if own else pixels(bpy.data.images.load(plain))[..., :3]
    small = lambda v: v.reshape(len(P), len(v) // len(P), len(P), len(v) // len(P), -1).mean((1, 3)) if len(v) > len(P) and len(v) % len(P) == 0 else v; Q = small(Q)      # exact.py enlarges the layer: back to the grid of the atlas, exact.py runs again on the new model
    if P.shape != Q.shape: sys.exit("the two atlases do not have the same size")
    holder = bpy.data.collections.new("accepted"); bpy.context.scene.collection.children.link(holder); [holder.objects.link(o) for o in dst.objects if o]; bpy.context.view_layer.update()
    old = {n: q for n, o in zip(names, dst.objects) if o and not any(n.startswith(p) for p in skip) for q in model([o]).values()}; F = Q if own else np.clip(lin(P) / np.maximum(lin(Q), .002), .05, 6)
    f, seen, fresh = transfer(new, old, F, im.size[0])
    if own:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from kit import save_layer
        f = np.where(seen[..., None], f, 1); f /= np.maximum((lin(pixels(im)[..., :3]) * f).max(-1, keepdims=True), 1); K = np.load(plain); K = np.repeat(small(K["seen"].astype("f")[..., None]), 3, -1) if "seen" in K.files else np.zeros_like(F); save_layer(out, f, next(p[4:] for p in a if p.startswith("glb=")), np.ones_like(f), transfer(new, old, K, im.size[0])[0][..., 0] * seen); print("LIGHT CARRIED", sum(map(len, new.values())), "faces ; new faces", fresh or "none"); sys.exit()
    A = pixels(im).copy(); L = lin(A[..., :3]) * f; L /= np.maximum(L.max(-1, keepdims=True), 1); s = np.where(L <= .0031308, L * 12.92, 1.055 * np.maximum(L, 1e-9) ** (1 / 2.4) - .055); A[..., :3] = np.where(seen[..., None], s, A[..., :3])
    for o in [o for o in dst.objects if o]: bpy.data.objects.remove(o)
    bpy.data.collections.remove(holder); N = im.size[0]; ne = bpy.data.images.new("painted", N, N); ne.pixels.foreach_set(A.ravel()); ne.filepath_raw = os.path.splitext(out)[0] + "_color.png"; ne.file_format = "PNG"; ne.save(); ne.pack()
    for m in bpy.data.materials:
        for n in (m.node_tree.nodes if m.node_tree else ()):
            if n.type == "TEX_IMAGE" and n.image == im: n.image = ne
    [bpy.data.images.remove(i) for i in list(bpy.data.images) if i == im or i not in keep and i != ne]; ne.name = atlas; bpy.data.orphans_purge(do_recursive=True); bpy.ops.wm.save_as_mainfile(filepath=out)
    print("REPAINTED", sum(map(len, new.values())), "faces ; new faces", fresh or "none", "; parts gone", sorted(set(old) - set(new)) or "none")
