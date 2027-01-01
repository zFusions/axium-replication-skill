"""All the way round. The picture shows one side, the game shows all of them: a model that is only good from the front is refused.
1. blender -b --factory-startup --python-exit-code 1 -P turn.py -- model.glb round/2/turn [camera=camera.json | front=x,y,z] [skip=Fx_]      turn_0.png to turn_7.png, front = side seen by the picture
2. python turn.py round/2/turn round/2/turn.png [--glb model.glb] [--state state.json]          sheet, and turn.json with one verdict to write per view          (round.py does both)
--state: DEPTH of each big piece against the plan (thick.py), and for every side that a picture shows ("sides" in state.json) turn_vs.png, picture | model at the same height: SIDE right 0.86 as wide = too thin
Sheet: front, front right, right, back right / BACK, back left, left, top.
BACK n %: fine detail of the three back views over that of the two front ones. Measured: two demons whose back the person found flat 56 and 58, a pistol 81, an angel 93. Under 65: TOO PLAIN. Those were read with a cast shadow in the studio, since removed: the same knight went from 39 to 45. Over 65 proves nothing about holes, stains or floating parts: look. It counts dirt as detail too: a smooth toy knight fell from 51 to 40 once its back was cleaned AND given pleats, crest and rim. Smooth subject: look, then write the reason in back_ok. How to build it: references/back.md
roots.png: each part and what carries it, large, from the hidden side where the joint shows best. An arm glued to the outside of a coat is invisible at 200 px on the sheet and seen at once by the person who turns around the model. LOOK at it at every round: what holds this part, and does it go in?
Self-test: python turn.py"""
import sys; sys.dont_write_bytecode = True
import hashlib, json, math, os, sys
import numpy as np
W, H = 760, 760
NAMES = ["front", "front right", "right", "back right", "BACK", "back left", "left", "top"]
def studio(S):
    import bpy
    # no cast shadow: this sheet shows the model, a dark patch on it is a fault of the model
    # studio: a grey room with a bright ceiling, so that paint, chrome and black rubber all have a shape
    S.render.engine = "BLENDER_EEVEE"; S.eevee.taa_render_samples = 48; w = bpy.data.worlds.new("w"); w.use_nodes = True; nt = w.node_tree; bg = nt.nodes["Background"]; co = nt.nodes.new("ShaderNodeTexCoord"); se = nt.nodes.new("ShaderNodeSeparateXYZ"); ra = nt.nodes.new("ShaderNodeValToRGB"); mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = -1; nt.links.new(co.outputs["Generated"], se.inputs[0]); nt.links.new(se.outputs[2], mr.inputs[0]); nt.links.new(mr.outputs[0], ra.inputs[0]); nt.links.new(ra.outputs[0], bg.inputs[0]); E = ra.color_ramp.elements; E[0].color = (.10, .10, .11, 1); E[1].color = (.95, .97, 1, 1); k = E.new(.52); k.color = (.30, .31, .33, 1); k = E.new(.72); k.color = (.62, .64, .67, 1); bg.inputs[1].default_value = .75; S.world = w; S.view_settings.view_transform = "Standard"; S.render.film_transparent = True

def views(front):
    a0 = math.atan2(front[1], front[0]); r = [(math.cos(a0 + math.radians(d)), math.sin(a0 + math.radians(d)), z) for d, z in ((0, .12), (45, .3), (90, .12), (135, .3), (180, .12), (225, .3), (270, .12))]
    return r + [(front[0] * .25, front[1] * .25, 1.)]
def shoot(glb, out, front, skip):
    import bpy; from mathutils import Vector, Euler
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb); S = bpy.context.scene; O = [o for o in S.objects if o.type == "MESH"]
    for o in O: o.hide_render = bool(skip) and o.name.startswith(skip)
    O = [o for o in O if not o.hide_render]; studio(S); P = np.concatenate([np.array([o.matrix_world @ Vector(c) for c in o.bound_box]) for o in O]); mid = (P.min(0) + P.max(0)) / 2; V = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in O]); C = bpy.data.objects.new("c", bpy.data.cameras.new("c")); S.collection.objects.link(C); S.camera = C; C.data.type = "ORTHO"; S.render.resolution_x, S.render.resolution_y = W, H; L = []
    for en, t, sh in ((2.6, (.6, .45, .2), False), (1.1, (-.5, -1.0, 0), False), (.9, (2.4, .5, 0), False)): l = bpy.data.lights.new("s", "SUN"); l.energy = en; l.angle = .5; l.use_shadow = sh; h = bpy.data.objects.new("s", l); S.collection.objects.link(h); L.append((h, t))
    size = 0
    for v in views(front):
        M = np.array(Vector(v).to_track_quat("Z", "Y").to_matrix()); size = max(size, *np.ptp((V - mid) @ M[:, :2], 0))
    for k, v in enumerate(views(front)):
        v = Vector(v).normalized(); q = v.to_track_quat("Z", "Y"); C.rotation_euler = q.to_euler(); M = np.array(q.to_matrix()); u = (V - mid) @ M; c = (u.min(0) + u.max(0)) / 2; C.data.ortho_scale = 1.08 * size; C.data.clip_end = size * 9; C.location = Vector(mid + M @ [c[0], c[1], 0]) + v * size * 3
        for h, t in L: h.rotation_euler = (q @ Euler(t).to_quaternion()).to_euler()
        S.render.filepath = f"{out}_{k}.png"; bpy.ops.render.render(write_still=True)
    K = [o for o in O if o.parent and o.parent.type == "MESH" and o.parent in O]; dg = bpy.context.evaluated_depsgraph_get(); J = []; S.render.resolution_x = S.render.resolution_y = 460; back = [Vector(v).normalized() for v in views(front)[2:7]]; back += [Vector((v.x, v.y, z)).normalized() for v in back[1:4] for z in (-.5, .9)]
    for i, o in enumerate(sorted(K, key=lambda o: -max(o.dimensions))[:20]):      # the joint is the origin of the part
        at = o.matrix_world.translation.copy(); d = np.sort(np.array(o.dimensions))[::-1]; side = float(np.clip(2.1 * d[1], .16 * size, .75 * size)); own = {o.name, o.parent.name}; best = None
        for v in back:
            q = v.to_track_quat("Z", "Y").to_matrix(); n = 0
            for x in (-.25, 0, .25):
                for y in (-.25, 0, .25): h = S.ray_cast(dg, at + q @ Vector((x * side, y * side, 0)) + v * size * 2, -v); n += bool(h[0] and h[4].name in own) + (h[0] and h[4].name == o.name)
            n += 2.5 * float(v.dot((at - Vector(mid)).normalized()))
            if best is None or n > best[0]: best = n, v
        v = best[1]; q = v.to_track_quat("Z", "Y"); C.rotation_euler = q.to_euler(); C.data.ortho_scale = side * 1.7; C.location = at + v * size * 3
        for h, t in L: h.rotation_euler = (q @ Euler(t).to_quaternion()).to_euler()
        S.render.filepath = f"{out}_r{i:02}.png"; bpy.ops.render.render(write_still=True); J.append([o.name, o.parent.name])
    json.dump(J, open(f"{out}_roots.json", "w")); print("TURN", len(O), "objects")
def show(S, model, floor, setting, layer, out, cam, front=None, seen_map=None, size=840, after=None):
    """Inside scene.py, for the boards of present.py, transparent. 0.png to 7.png: the eight sides. The lamps turn with the camera, or the rim light of the picture burns the back.
    The side nearest to the picture shows its light to the pixel; within 25 degrees of it, it is taken from the very direction of the picture, or the light read from there slides over the shapes. A shadow is only true for the side it was read on: every OTHER side gets the shadows its own shape throws, traced: lamps with soft shadows, less sky, hollows and joints darkened. Never the flat light of a file without shadows: the person sees one beautiful side and seven dull ones.
    What the picture hides on that first side is laid over it the same way: i_b.png where i_k.png is white (present.py). plain.png: camera of the picture, neither shadow nor light layer."""
    import bpy; from mathutils import Matrix, Vector
    os.makedirs(out, exist_ok=True); r, C0, w = S.render, S.camera, S.world; was = r.film_transparent, r.image_settings.color_mode, r.resolution_x, r.resolution_y, r.resolution_percentage, C0.data.dof.use_dof; around = [*setting, *([floor] if floor else [])]; hid = {o: o.visible_camera for o in around}; r.film_transparent = True; r.image_settings.color_mode = "RGBA"; C0.data.dof.use_dof = False
    for o in hid: o.visible_camera = False
    yaw = lambda f: math.atan2(f[1], f[0]) if math.hypot(*f[:2]) > .2 else -math.pi / 2
    q = cam["R"][2]; seen = yaw([-q[0], -q[1]]); f = front or [math.cos(seen), math.sin(seen)]; f = [math.cos(yaw(f)), math.sin(yaw(f)), 0]
    O = [o for o in model if not o.hide_render]; V = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in O]); mid = (V.min(0) + V.max(0)) / 2; C = bpy.data.objects.new("Show", bpy.data.cameras.new("Show")); S.collection.objects.link(C); C.data.type = "ORTHO"; S.camera = C; D = float(np.linalg.norm(np.ptp(V, 0))); side_ = views(f); near = min(range(7), key=lambda i: abs(math.remainder(yaw(side_[i]) - seen, 2 * math.pi)) + .01 * i); exact_ = abs(math.remainder(yaw(side_[near]) - seen, 2 * math.pi)) < math.radians(25) and abs(q[2]) < .6; side_[near] = tuple(-np.array(q)) if exact_ else side_[near]; R = [np.array(Vector(v).to_track_quat("Z", "Y").to_matrix()) for v in side_]; B = [(V - mid) @ M for M in R]; C.data.ortho_scale = 1.04 * max(max(np.ptp(b[:, :2], 0)) for b in B); C_scale = C.data.ortho_scale; C.data.clip_start, C.data.clip_end = D * .01, D * 9; r.resolution_x = r.resolution_y = size; r.resolution_percentage = 100
    move = {o: o.matrix_world.copy() for o in S.objects if o.type == "LIGHT" or o.name.startswith("Card_") or o in around and not o.parent}; sky = [(n, n.inputs["Rotation"].default_value[2]) for n in w.node_tree.nodes if n.type == "MAPPING"]; added = []
    for x in layer if seen_map is not None else ():
        t = x.id_data; N = t.nodes; im = next(n for n in N if n.type == "TEX_IMAGE" and n.image and n.image.name.startswith("Light_layer")).image; im2 = bpy.data.images.get("Not_measured")
        if not im2: k = 1 - np.clip(np.asarray(seen_map, "f").ravel(), 0, 1); im2 = bpy.data.images.new("Not_measured", *im.size, float_buffer=True); im2.colorspace_settings.name = "Non-Color"; im2.pixels.foreach_set(np.c_[k, k, k, np.ones(len(k))].astype("f").ravel())
        to = [l.to_socket for l in x.outputs[2].links]; i, o, m = N.new("ShaderNodeTexImage"), N.new("ShaderNodeAmbientOcclusion"), N.new("ShaderNodeMix"); i.image = im2; o.samples = 16; o.inputs["Distance"].default_value = D * .16; G = N.new("ShaderNodeGamma"); G.inputs[1].default_value = 1.5; t.links.new(o.outputs["Color"], G.inputs[0]); m.data_type, m.blend_type = "RGBA", "MULTIPLY"; t.links.new(x.outputs[2], m.inputs[6]); t.links.new(G.outputs[0], m.inputs[7]); [t.links.new(m.outputs[2], v) for v in to]; m.inputs[0].default_value = 0; added.append((t, x, to, (i, o, m, G)))
    if added: K = bpy.data.materials.new("Not_measured"); K.use_nodes = True; t = K.node_tree; e, i = t.nodes.new("ShaderNodeEmission"), t.nodes.new("ShaderNodeTexImage"); i.image = im2; t.links.new(i.outputs[0], e.inputs[0]); t.links.new(e.outputs[0], next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL").inputs[0]); lamps = {l: (l.use_shadow, l.energy, getattr(l, "angle", None)) for l in bpy.data.lights}; airs = {n: n.inputs[1].default_value for n in w.node_tree.nodes if n.type == "BACKGROUND" and n.name == "Background"}; vl = S.view_layers[0]; vt = S.view_settings.view_transform
    tops = []      # a highlight belongs to the view it was read in: from the side it is white paint. There the layer is grey and stays between .6 and 1.1: a nose guard turned green, a heel black
    for x in layer:
        t = x.id_data
        for k in x.inputs:
            for l in list(k.links):
                if l.from_node.type == "TEX_IMAGE" and l.from_node.image and l.from_node.image.name.startswith("Light_"): s_ = l.from_socket; g_, m = t.nodes.new("ShaderNodeRGBToBW"), t.nodes.new("ShaderNodeClamp"); m.inputs["Min"].default_value, m.inputs["Max"].default_value = .6, 1.1; t.links.new(s_, g_.inputs[0]); t.links.new(g_.outputs[0], m.inputs["Value"]); tops.append((t, (g_, m), s_, k))
    def traced(on):
        """The light of the picture, with the shadows this side throws on itself."""
        for l, (z, e, a) in lamps.items():
            l.use_shadow, l.energy = (True, e * 1.35) if on else (z, e)
            if l.type == "SUN": l.angle = max(a, .22) if on else a
        for n, z in airs.items(): n.inputs[1].default_value = z * (.65 if on else 1)
        for _, x, _, n in added: x.inputs[0].default_value, n[2].inputs[0].default_value = (0, 1) if on else (1, 0)
    cy = S.cycles; old = cy.samples, cy.use_denoising; cy.samples, cy.use_denoising = min(old[0], 24), True      # shown at a third of their size on the board: more samples are never seen
    for i, (v, M, b) in enumerate(zip(side_, R, B)):
        for t, (_, m), s_, k in tops: t.links.new(m.outputs[0] if i != near else s_, k)
        for x in layer:
            if x.label.startswith("SHINE"): x.inputs[0].default_value = float(i == near)      # a shine is only true from where it was read
        g = yaw(v) - seen if i < 7 else yaw(f) - seen; T = Matrix.Translation(Vector(mid)) @ Matrix.Rotation(g, 4, "Z") @ Matrix.Translation(-Vector(mid))
        for o, m in move.items(): o.matrix_world = T @ m
        for n, z in sky: n.inputs["Rotation"].default_value[2] = z - g
        c = (b.min(0) + b.max(0)) / 2; C.rotation_euler = Vector(v).to_track_quat("Z", "Y").to_euler(); C.location = Vector(mid + M @ [c[0], c[1], 0]) + Vector(v).normalized() * D * 3; added and traced(i != near); r.filepath = os.path.join(out, f"{i}.png"); bpy.ops.render.render(write_still=True); after and after(r.filepath, r.resolution_x / C.data.ortho_scale * float((mid - cam["eye"]) @ np.array(cam["R"][2])) / cam["focal_px"])
        if not added or i != near: continue
        traced(True)
        r.filepath = os.path.join(out, f"{i}_b.png"); bpy.ops.render.render(write_still=True); fx = [o for o in O if o.name.startswith("Fx")]; vl.material_override = K; S.view_settings.view_transform = "Raw"; cy.samples, cy.use_denoising = 4, False      # a flat map, no light in it
        for o in fx: o.hide_render = True
        r.filepath = os.path.join(out, f"{i}_k.png"); bpy.ops.render.render(write_still=True); cy.samples, cy.use_denoising = min(old[0], 24), old[1]; vl.material_override = None; S.view_settings.view_transform = vt
        for o in fx: o.hide_render = False
        traced(False)
    if added: traced(False)
    cy.samples, cy.use_denoising = old
    for t, ns, s_, k in tops: t.links.new(s_, k); [t.nodes.remove(x) for x in ns]
    for o, m in move.items(): o.matrix_world = m
    for n, z in sky: n.inputs["Rotation"].default_value[2] = z
    for t, x, to, n in added: [t.links.new(x.outputs[2], v) for v in to]; [t.nodes.remove(v) for v in n]
    S.camera = C0; r.resolution_x, r.resolution_y = was[2:4]; r.resolution_percentage = int(np.clip(100 * 1400 / max(was[2:4]), 100, 300)); L = {l: l.use_shadow for l in bpy.data.lights}
    for l in L: l.use_shadow = False
    for x in layer: x.inputs[0].default_value = 0
    cy.samples = min(old[0], 32); r.filepath = os.path.join(out, "plain.png"); bpy.ops.render.render(write_still=True); cy.samples = old[0]
    for l, v in L.items(): l.use_shadow = v
    for x in layer: x.inputs[0].default_value = 1
    for o, v in hid.items(): o.visible_camera = v
    bpy.data.objects.remove(C); r.film_transparent, r.image_settings.color_mode, r.resolution_x, r.resolution_y, r.resolution_percentage, C0.data.dof.use_dof = was; print("SHOW", out)
    o = C_scale; foot = np.array([*mid[:2], V[:, 2].min()]) - mid; at = lambda M, b: (foot @ M)[:2] - (b.min(0) + b.max(0))[:2] / 2; json.dump(dict(near=near, r=1.05 * float(np.hypot(*(V - mid)[:, :2].T).max()) / o, views=[dict(x=.5 + float(at(M, b)[0]) / o, y=.5 - float(at(M, b)[1]) / o, tilt=abs(float(Vector(v).normalized().z))) for v, M, b in zip(side_, R, B)]), open(os.path.join(out, "show.json"), "w"))      # where the model stands, for the turntable of the board
def rich(I):
    """Share of the subject that has a line, an edge or a change of tone near it."""
    from scipy.ndimage import gaussian_filter as g, binary_erosion
    A = np.asarray(I).astype(float); m = binary_erosion(A[..., 3] > 200, iterations=4); return float((np.abs(A[..., :3] - g(A[..., :3], (2, 2, 0))).max(-1)[m] > 4).mean()) if m.any() else 0.
def cut(I):
    """The subject alone and its box: from the transparency, else from the colour of the border."""
    A = np.asarray(I.convert("RGBA")).astype(float); m = A[..., 3] > 40
    if m.all(): b = np.concatenate([A[0], A[-1], A[:, 0], A[:, -1]])[:, :3]; m = np.abs(A[..., :3] - np.median(b, 0)).max(-1) > 24
    y, x = np.where(m)
    if not len(x): return None
    return I.convert("RGBA").crop((int(x.min()), int(y.min()), int(x.max()) + 1, int(y.max()) + 1))
def against(raw, out, s, home):
    """Sides that a picture shows, beside the model at the same height. {view: width of the model over width of the picture}."""
    from PIL import Image
    R, L = {}, []
    for k, n in ((2, "right"), (4, "back"), (6, "left"), (7, "top")):
        q = s.get("sides", {}).get(n)
        if not q or q == "deduced": continue
        q = [q] if isinstance(q, str) else q; I = Image.open(os.path.join(home, q[0])); a, b = cut(I.crop(q[1]) if len(q) > 1 else I), cut(Image.open(f"{raw}_{k}.png"))
        if a is None or b is None: print(f"SIDE {n}: nothing found in the picture"); continue
        a, b = [v.resize((max(round(v.width * 700 / v.height), 1), 700)) for v in (a, b)]; R[n] = round(b.width / a.width, 2); L.append((a, b)); print(f"SIDE {n}: {R[n]} as wide as the picture" + (" TOO THIN" if R[n] < .95 else " TOO FAT" if R[n] > 1.05 else ""))
    if L:
        B = Image.new("RGB", (sum(a.width + b.width + 60 for a, b in L), 740), (112, 121, 134)); x = 20
        for p in L:
            for v in p: B.paste(v, (x, 20), v); x += v.width + 20
            x += 20
        B.save(os.path.splitext(out)[0] + "_vs.png"); print("LOOK AT", os.path.splitext(out)[0] + "_vs.png")
    return R
def sheet(raw, out, glb=None, state=None):
    from PIL import Image, ImageDraw, ImageFont
    B = Image.new("RGB", (W * 4, H * 2), (112, 121, 134)); d = ImageDraw.Draw(B)
    try: F = ImageFont.truetype("arialbd.ttf", 30)
    except OSError: F = ImageFont.load_default(30)
    for k in range(8):
        I = Image.open(f"{raw}_{k}.png").convert("RGBA"); z = np.asarray(I).astype(float); a = I.getchannel("A"); z[..., :3] += 34 * (1 - z[..., :3] / 255) ** 6; I = Image.fromarray(z.clip(0, 255).astype(np.uint8)); x, y = k % 4 * W, k // 4 * H; B.paste(I, (x, y), a); d.text((x + 16, y + 12), NAMES[k], font=F, fill=(255, 255, 255))
    if os.path.isfile(f"{raw}_roots.json"):
        Q = json.load(open(f"{raw}_roots.json")); f_ = os.path.join(os.path.dirname(out) or ".", "roots.png"); g = ImageFont.truetype("arialbd.ttf", 19) if os.name == "nt" else F; M = Image.new("RGB", (5 * 380, -(-len(Q) // 5) * 408 or 1), (112, 121, 134)); e = ImageDraw.Draw(M)
        for i, (a, b) in enumerate(Q): I = Image.open(f"{raw}_r{i:02}.png").convert("RGBA").resize((376, 376), Image.LANCZOS); x, y = i % 5 * 380, i // 5 * 408; M.paste(I, (x + 2, y + 28), I); e.rectangle([x + 1, y + 27, x + 379, y + 405], outline=(70, 76, 86)); e.text((x + 6, y + 4), f"{a} in {b}"[:38], font=g, fill=(255, 255, 255))
        Q and (M.save(f_), print("LOOK AT", f_, "what holds each part, and does it go in?"))
    R = [rich(Image.open(f"{raw}_{k}.png").convert("RGBA")) for k in range(8)]; n = round(100 * np.mean([R[3], R[4], R[5]]) / max(np.mean(R[:2]), 1e-6)); B.save(out); old = os.path.splitext(out)[0] + ".json"; s = json.load(open(state, encoding="utf8")) if state else {}; home = os.path.dirname(os.path.abspath(state)) if state else ""; D, S = {}, against(raw, out, s, home) if state else {}
    if glb and state:
        import thick
        try: c = -np.array(json.load(open(os.path.join(home, s["camera"])))["R"][2])
        except (KeyError, TypeError, OSError): c = (0, -1, 0)
        D = thick.measure([r for r in thick.meshes(glb) if not r[0].startswith("Fx")], c, s.get("groups")); print("\n".join(thick.compare(D, s.get("depth"))[0]))
    json.dump(dict(file_sha=hashlib.sha256(open(glb, "rb").read()).hexdigest() if glb else None, back_percent=n, depth=D, sides=S, views=[dict(view=v, verdict="") for v in NAMES[2:]]), open(old, "w"), indent=1); print(f"BACK {n} % of the detail of the front", "" if n >= 65 else "TOO PLAIN: the back is not finished, references/back.md", "LOOK AT", out); return n

def test():
    import tempfile; from PIL import Image
    with tempfile.TemporaryDirectory() as t:
        r = np.random.default_rng(0); full = np.zeros((H, W, 4), np.uint8); full[100:660, 100:660, 3] = 255; full[..., :3] = np.kron(r.integers(0, 255, (W // 10, W // 10, 3)), np.ones((10, 10, 1))); flat = full.copy(); flat[..., :3] = 90
        for k in range(8): Image.fromarray(flat if k in (3, 4, 5) else full).save(f"{t}/a_{k}.png"); Image.fromarray(full).save(f"{t}/b_{k}.png")
        assert sheet(t + "/a", t + "/a.png") < 20 and sheet(t + "/b", t + "/b.png") == 100 and len(json.load(open(t + "/a.json"))["views"]) == 6
        x = Image.new("RGB", (600, 400), "white"); x.paste((90, 60, 40), (100, 50, 200, 350)); x.save(t + "/side.png"); q = Image.new("RGBA", (W, H)); q.paste((90, 60, 40, 255), (300, 100, 380, 400)); q.save(t + "/a_2.png"); q.save(t + "/a_4.png"); z = against(t + "/a", t + "/a.png", dict(sides=dict(right="side.png", back=["side.png", [0, 0, 600, 400]], left="deduced")), t); assert z == dict(right=.8, back=.8) and os.path.isfile(t + "/a_vs.png"), z
    v = views([0, -1, 0]); assert v[4][1] > .9 and v[2][0] > .9, v      # "right" of the sheet is the right of the picture
    print("turn.py OK")

if __name__ == "__main__":
    if len(sys.argv) == 1: test(); sys.exit()
    if "--" in sys.argv:
        a = sys.argv[sys.argv.index("--") + 1:]; k = dict(x.split("=", 1) for x in a[2:]); f = [float(x) for x in k.get("front", "0,-1,0").split(",")]
        if "camera" in k: q = json.load(open(k["camera"]))["R"][2]; f = [-q[0], -q[1], 0]; n = math.hypot(*f); f = [v / n for v in f] if n > .2 else [0, -1, 0]      # a picture taken from above keeps the usual front
        shoot(os.path.abspath(a[0]), os.path.abspath(a[1]), f, k.get("skip")); sys.stdout.flush(); os._exit(0)
    opt = lambda n: sys.argv[sys.argv.index(n) + 1] if n in sys.argv else None; sheet(sys.argv[1], sys.argv[2], opt("--glb"), opt("--state"))
