"""Metal or not, how rough, which colour: measured, not guessed. Tries every material of the model in the solved light and keeps what gives back the reference.
1. blender -b lit.blend --python-exit-code 1 -P material_fit.py -- passes.npz [percent=40] [samples=24] [skip=Studio_floor]      lit.blend: scene.py save=, engine CYCLES. About 20 small renders, a few minutes
2. python material_fit.py passes.npz reference.png materials.json
Per material: metallic (0 or 1), roughness, base colour (linear), "off" the remaining gap out of 255, "second" the best answer of the other kind. "sure": false when both are close: the visible area is too flat or too small to tell, then decide with the table of realistic.md.
Order: light.py, this, light.py again, until nothing moves (two turns). It reads one flat value per material: a drawing, dirt or a gradient of the reference comes out as its mean, paint it after. Coat, glass and glow are not solved: leave them out with skip=.
Self-test: python material_fit.py"""
import sys; sys.dont_write_bytecode = True
import json, os, sys
import numpy as np
ROUGH, LOWB, HIGHB = (.08, .2, .35, .55, .8), .1, .7

def solve(stack, ids, names, ref, view):
    """stack [metal, rough, low/high, H, W, 3] linear, ids H x W (0 nothing), ref H x W x 3 in 0..1."""
    from scipy import ndimage as N
    from scipy.optimize import least_squares
    R = {}
    for k, name in enumerate(names, 1):
        m = N.binary_erosion(ids == k); m = m if m.sum() > 60 else ids == k; i = np.flatnonzero(m.ravel())
        if len(i) < 25: R[name] = dict(note="too small to measure"); continue
        i = i[np.random.default_rng(0).permutation(len(i))[:900]]; Y = ref.reshape(-1, 3)[i]; best = []
        for a in (0, 1):
            errs = []
            for b in range(stack.shape[1]):
                L, H = stack[a, b, 0].reshape(-1, 3)[i], stack[a, b, 1].reshape(-1, 3)[i]; B = (H - L) / (HIGHB - LOWB); A = L - LOWB * B; f = lambda c: ((view(np.maximum(A + c * B, 0)) - Y) * 255 / 8).ravel(); r = least_squares(f, [.3] * 3, bounds=(0, 1), loss="soft_l1", max_nfev=25); errs.append((float(np.abs(f(r.x)).mean() * 8), r.x))
            j = int(np.argmin([e for e, _ in errs])); g = ROUGH[j]
            if 0 < j < len(ROUGH) - 1:      # between two trials: a parabola through the three gaps
                q = np.polyfit(ROUGH[j - 1:j + 2], [errs[n][0] for n in (j - 1, j, j + 1)], 2); g = float(np.clip(-q[1] / (2 * q[0]), ROUGH[j - 1], ROUGH[j + 1])) if q[0] > 0 else g
            best.append(dict(metallic=a, roughness=round(g, 3), base=errs[j][1].round(4).tolist(), off=round(errs[j][0], 2)))
        best.sort(key=lambda d: d["off"]); R[name] = dict(best[0], sure=bool(best[1]["off"] > best[0]["off"] * 1.15 + .3), second=best[1], pixels=len(i))
    return R

def test():
    from light import curve
    rng = np.random.default_rng(3); H, W = 40, 80; D, S = rng.uniform(.2, 1, (H, W, 1)), [np.tile(np.exp(-((np.arange(W) % 40 - 20) / (2 + 25 * r)) ** 2)[None, :, None] * (.6 / (.2 + r)) + .15, (H, 1, 1)) for r in ROUGH]; stack = np.array([[[(b * D + .04 * s if not a else b * s) * np.ones(3) for b in (LOWB, HIGHB)] for s in S] for a in (0, 1)]); ids = np.ones((H, W), int); ids[:, W // 2:] = 2; v = curve(None); c1, c2 = np.array([.6, .2, .1]), np.array([.9, .7, .3])
    ref = np.where((ids == 1)[..., None], v(c1 * D + .04 * S[1]), v(c2 * S[2])); R = solve(stack, ids, ["paint", "gold"], ref, v); p, g = R["paint"], R["gold"]
    assert p["metallic"] == 0 and np.abs(np.array(p["base"]) - c1).max() < .03 and abs(p["roughness"] - .2) < .08 and g["metallic"] == 1 and np.abs(np.array(g["base"]) - c2).max() < .04 and abs(g["roughness"] - .35) < .08 and g["sure"], R
    print("material_fit.py OK")

def render(out, k):
    import bpy
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from light import store_curve
    S = bpy.context.scene; tmp = os.path.abspath(out) + ".exr"; cube = store_curve(S, tmp + ".png"); S.render.resolution_percentage = int(k.get("percent", 40)); W, H = [int(v * S.render.resolution_percentage / 100) for v in (S.render.resolution_x, S.render.resolution_y)]; S.render.image_settings.file_format = "OPEN_EXR"; S.render.image_settings.color_mode = "RGBA"; S.render.image_settings.color_depth = "32"; S.render.use_compositing = False
    if S.render.engine != "CYCLES": print("WARNING: engine is not CYCLES, reflections are approximate")
    else: S.cycles.samples = int(k.get("samples", 24)); S.cycles.use_denoising = True
    skip = tuple(["Studio_floor", "Card_"] + k.get("skip", "Studio_floor").split(",")); M = []
    for m in bpy.data.materials:
        b = m.users and m.node_tree and next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if b and not m.name.startswith(skip):
            for s in ("Base Color", "Metallic", "Roughness"):
                for l in list(b.inputs[s].links): m.node_tree.links.remove(l)
            M.append((m, b, next(n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL")))
    def shot():
        S.render.filepath = tmp; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(tmp, check_existing=False); w, h = i.size; a = np.empty(w * h * 4, "f"); i.pixels.foreach_get(a); bpy.data.images.remove(i); os.remove(tmp); return a.reshape(h, w, 4)[::-1, :, :3]
    P = []
    for metal in (0, 1):
        for r in ROUGH:
            for b0 in (LOWB, HIGHB):
                for m, b, _ in M: b.inputs["Base Color"].default_value = (b0, b0, b0, 1); b.inputs["Metallic"].default_value = metal; b.inputs["Roughness"].default_value = r
                P.append(shot())
    engine, S.render.engine = S.render.engine, "BLENDER_EEVEE"; S.eevee.taa_render_samples = 1; S.render.filter_size = .01; w = bpy.data.worlds.new("none"); S.world = w; w.node_tree and [setattr(n.inputs[1], "default_value", 0) for n in w.node_tree.nodes if n.type == "BACKGROUND"]; w.color = (0, 0, 0); chosen = {m.name for m, _, _ in M}
    for m in bpy.data.materials:
        if not m.node_tree or m.name.startswith("Card_"): continue
        o = next((n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"), None); e = m.node_tree.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (1, 1, 1, 1); e.inputs[1].default_value = [q[0].name for q in M].index(m.name) + 1 if m.name in chosen else 0
        if o: m.node_tree.links.new(e.outputs[0], o.inputs[0])
    i = np.rint(shot()[..., 0]).astype(int); q = np.stack(P); np.savez_compressed(out, stack=q.reshape(2, len(ROUGH), 2, *q.shape[1:]).astype("f"), ids=i, names=np.array([m.name for m, _, _ in M]), cube=cube); print("MATERIAL PASSES", len(M), "materials", q.shape)

if __name__ == "__main__":
    if "--" in sys.argv and "bpy" in sys.modules: a = sys.argv[sys.argv.index("--") + 1:]; render(a[0], dict(x.split("=", 1) for x in a[1:]))
    elif len(sys.argv) == 1: test()
    else:
        from PIL import Image
        from light import curve
        z = np.load(sys.argv[1]); h, w = z["ids"].shape; ref = np.asarray(Image.open(sys.argv[2]).convert("RGB").resize((w, h), Image.BOX)) / 255.; R = solve(z["stack"].astype(float), z["ids"], z["names"].tolist(), ref, curve(z["cube"])); json.dump(R, open(sys.argv[3], "w"), indent=1)
        for n, r in R.items(): print(f"{n[:26]:26}", r.get("note") or f"metal {r['metallic']} rough {r['roughness']} base {r['base']} off {r['off']} {'sure' if r['sure'] else 'UNSURE, other kind: ' + str(r['second']['off'])}")
