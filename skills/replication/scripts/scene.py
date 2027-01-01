"""Put a finished export back in the conditions of the reference: floor, sun, sky, solved camera. Always from the exported file, never from the work scene.
blender -b --factory-startup --python-exit-code 1 -P scene.py -- model.glb camera.json scene.json render.png [mask=mask.png] [clay=folder [stripes=1]] [save=lit.blend] [ids=ids.png] [show=folder] [pieces=folder groups=state.json] [front=[0,-1,0]] [samples=32] [times=2] [hide=Fx_]
scene.json: {"sun":{"azimuth":117,"elevation":52,"color":[1,0.95,0.85],"strength":3.4,"angle":0.02,"shadow":true}, "sky":[0.36,0.5,0.68], "sky_strength":0.75, "fill":[0,0,0],
 "floor":{"z":0,"tile":1,"origin":[0,0],"colors":[[0.34,0.4,0.34],[0.27,0.32,0.28]],"size":40}}      colours in linear values. floor null: none. floor "gain":{"file":"floor_gain.npy","box":[x0,y0,x1,y1]}: brightness of the ground seen from above, row 0 at y0, when the pool of light of the picture differs
"light_layer": "out/light.npz"      written by round.py --layer: the light that a few lamps cannot give, as a factor on the colour, and the pale shine of a saturated paint, as emission. It belongs to this scene, never to the model
shadow false: once that layer holds the shadows, or every shadow counts twice and the subject gets dark in patches. The scene used for face_paint.py and the final one MUST have the same value; the ground then gets its shadow from setting_gain.
angle: size of the sun in radians, wider makes the edge of the shadows softer; light_match.py measures that edge.
azimuth and elevation as given by shadow.py. EEVEE shadows can end up to a degree short: compare the shadow end, then adjust.
"setting_gain": "file.npy" beside scene.json, written by light_match.py: correction of the ground and the sky seen by the camera, never of the subject. With this key the floor gives its own colour and receives no shadow: the traced one is in the file. Render once before the file exists, run light_match.py --gain, render again.
mask: the subject alone, white on transparent, for two_way.py. clay: grey views from the reference camera, front, right, back, left, top and below. stripes: two more, black and white bands reflected by the skin: they flow on a clean panel, they shake on a dent the eye does not see and the sun of the game will find. save: camera, lights, sky and Standard view in one file, to give to light.py AND to the person: a model file opened alone has no light and shows almost black.
Studio, photo or realistic render, all optional: "sun": null when there is none
 "view":{"transform":"AgX","look":"None","exposure":0,"gamma":1}, "engine":"CYCLES", "samples":96, "filter":1 (width of a pixel: 1.5, the value of Blender, washes a third of the fine grain away)
 "lights":[{"name":"Key","type":"AREA","at":[2,-3,4],"aim":[0,0,1],"size":[2,1],"energy":300,"color":[1,1,1]}]      POINT, SPOT ("angle", "blend") and SUN too
 "cards":[{"name":"Window","at":[-3,0,2],"aim":[0,0,1],"size":[1,2],"color":[1,1,1],"strength":4}]      bright or dark panels seen ONLY in reflections: what shiny metal, paint and glass show
 "backdrop":{"z":0,"back":3,"color":[0.5,0.5,0.5],"roughness":0.8}      studio floor curving up into a wall, "back" metres behind the origin, away from the camera
 "backdrop" may also hold "wall":[0.3,0.3,0.3], another colour for the part that stands up
 "blur":{"fstop":9,"focus":0.7}      lens blur, last of all. focus: distance in metres, or the name of the part that is sharp. A model in cm needs an fstop 100 times smaller
 "sky_image":"env.hdr", "sky_turn":90
 "paper":[0.55,0.57,0.6]      plain background seen by the camera only: a product render on a flat colour that lights nothing. "sky" stays the light of the surroundings, often close to 0
 "glow":{"of":"Fx_Eyes","color":[1,0.38,0],"fade":[[0,0.95],[15,0.55],[57,0]]}      soft light laid over the picture around a lit part (eyes, crystal, lamp): how much of the colour at each distance in pixels of the reference. "tint":[0,.6,0] adds that much of what is under it, "edge":.6 softness of the rim of the lit part in pixels. glow_fit.py measures both. In a game: a round picture facing the camera, or Bloom; never a piece of the model
 "setting":"setting/model.glb"      what is left out of the model but shows IN it: the wall that the paint reflects, the post whose shadow crosses it. Built coarse with kit.py from setting/model.py, lit and rendered, never delivered in the model
highlight.py places these lights, light.py gives their strength, material_fit.py the materials.
pieces, groups: each piece photographed alone by the lamps, light layer off, for explode.py. groups: state.json, or a file with the table alone.
ids: one flat colour per object, names in ids.json, for edges.py.
hide: leaves out objects whose name starts so (render without glow for face_paint.py)."""
import sys; sys.dont_write_bytecode = True
import bpy, json, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import camera
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; glb, cam, conf, out = [os.path.abspath(p) for p in a[:4]]; k = dict(x.split("=", 1) for x in a[4:]); J = json.load(open(conf))
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb); S = bpy.context.scene; bones = {b.custom_shape for o in S.objects if o.type == "ARMATURE" for b in o.pose.bones if b.custom_shape}; model = [o for o in S.objects if o.type == "MESH" and o not in bones]
for m in {m for o in model for m in o.data.materials if m}:      # see-through: Roblox draws the front faces only and lets the light through, so does the scene
    t = m.node_tree; b = next((n for n in t.nodes if n.type == "BSDF_PRINCIPLED"), None)
    q = b and b.inputs["Alpha"]; f = 1 if not b else q.default_value if not q.is_linked else min([v.default_value for v in q.links[0].from_node.inputs if v.type == "VALUE" and not v.is_linked and v.enabled], default=1)
    if f > .99: continue
    o_ = next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL"); g, x, w = t.nodes.new("ShaderNodeNewGeometry"), t.nodes.new("ShaderNodeMixShader"), t.nodes.new("ShaderNodeBsdfTransparent"); print("SEE-THROUGH", m.name, round(f, 2)); t.links.new(g.outputs["Backfacing"], x.inputs[0]); t.links.new(b.outputs[0], x.inputs[1]); t.links.new(w.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], o_.inputs[0])
    for o in model:
        if m.name in o.data.materials: o.visible_shadow = False
tinted = [o for o in model if o.data.color_attributes]      # a tint stored on the corners (reflect.py) multiplies the base colour; a mesh without one would turn black, so it gets white
if tinted:
    names = {o.data.color_attributes[0].name for o in tinted}; mats = {m for o in tinted for m in o.data.materials if m}
    for o in model:
        A = o.data.color_attributes
        if not A and any(m in mats for m in o.data.materials): A.new("Tint", "FLOAT_COLOR", "CORNER").data.foreach_set("color", [1.] * 4 * len(o.data.loops))
        if A: A[0].name = "Tint"
    for m in mats:
        t = m.node_tree; b = next(x for x in t.nodes if x.type == "BSDF_PRINCIPLED"); q = b.inputs["Base Color"]
        for x in [x for x in t.nodes if x.type in ("VERTEX_COLOR", "ATTRIBUTE")]:
            if x.type == "VERTEX_COLOR": x.layer_name = "Tint"
            else: x.attribute_name = "Tint"
        if not q.is_linked: v = t.nodes.new("ShaderNodeVertexColor"); v.layer_name = "Tint"; x = t.nodes.new("ShaderNodeMix"); x.data_type = "RGBA"; x.blend_type = "MULTIPLY"; x.inputs[0].default_value = 1; x.inputs[7].default_value = q.default_value; t.links.new(v.outputs[0], x.inputs[6]); t.links.new(x.outputs[2], q)
    print("TINT", len(tinted), "meshes,", len(mats), "materials", sorted(names))
LAYER, SEEN = [], None      # the light that lamps alone do not give, one factor per texel: in the scene, never in the model
def edge(m, x):
    """Metal and plastic seen edge on shine white whatever their colour: multiplying the colour never made that black again, and the side of an iron chest stayed under a grey veil. Where the layer darkens, the shine goes down with it."""
    t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); p = b.inputs.get("Specular Tint")
    if p is None or p.is_linked or p.type != "RGBA": return
    y = t.nodes.new("ShaderNodeMix"); y.data_type, y.blend_type, y.label = "RGBA", "MULTIPLY", "LIGHT LAYER on the shine, factor 0 = off"; y.clamp_factor = y.clamp_result = True; y.inputs[0].default_value = 1; y.inputs[6].default_value = p.default_value; t.links.new(x.inputs[7].links[0].from_socket, y.inputs[7]); t.links.new(y.outputs[2], p); LAYER.append(y)
f = os.path.join(os.path.dirname(conf), J["light_layer"]) if J.get("light_layer") else ""
if f and os.path.exists(f):
    import hashlib, numpy as np
    z = np.load(f)
    def shine(m, k):
        """The pale light that lies OVER the colour (exact.py): added, where the layer multiplies."""
        t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); e, p = b.inputs["Emission Color"], b.inputs["Emission Strength"]
        if k not in z.files or e.is_linked or p.default_value * max(e.default_value[:3]) > 0: return
        q = z[k].astype("f"); im = bpy.data.images.get("Shine_" + k)
        if not im: im = bpy.data.images.new("Shine_" + k, q.shape[1], q.shape[0], float_buffer=True); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.dstack([q, q, q, np.ones(q.shape, "f")] if q.ndim == 2 else [q, np.ones(q.shape[:2], "f")]).ravel()); im.pack()
        i, x = t.nodes.new("ShaderNodeTexImage"), t.nodes.new("ShaderNodeMix"); i.image = im; x.data_type, x.label = "RGBA", "SHINE, factor 0 = off"; x.clamp_result = False; x.inputs[0].default_value = 1; x.inputs[6].default_value = 0, 0, 0, 1; t.links.new(i.outputs[0], x.inputs[7]); t.links.new(x.outputs[2], e); p.default_value = 1; LAYER.append(x)
    if any(q.startswith("layer_") for q in z.files):      # lift.py: one picture per object, by the name of its material
        for m in {m for o in model for m in o.data.materials if m and "layer_" + m.name.split(".")[0] in z.files}:
            q = z["layer_" + m.name.split(".")[0]].astype("f"); im = bpy.data.images.new("Light_" + m.name, q.shape[1], q.shape[0], float_buffer=True); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.dstack([q, np.ones(q.shape[:2], "f")]).ravel()); im.pack(); t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); q = b.inputs["Base Color"]
            if not q.is_linked: continue
            i, x = t.nodes.new("ShaderNodeTexImage"), t.nodes.new("ShaderNodeMix"); i.image = im; x.data_type, x.blend_type, x.label = "RGBA", "MULTIPLY", "LIGHT LAYER, factor 0 = off"; x.clamp_result = False; x.inputs[0].default_value = 1; t.links.new(q.links[0].from_socket, x.inputs[6]); t.links.new(i.outputs[0], x.inputs[7]); t.links.new(x.outputs[2], q); LAYER.append(x); edge(m, x); shine(m, "shine_" + m.name.split(".")[0])
            if any(o.name in J.get("glow_only", []) for o in model if m in o.data.materials[:]):      # glass: its own light is laid on it, no lamp adds a second shine
                [t.links.remove(l) for n_ in ("Base Color", "Specular Tint", "Emission Color") for l in list(b.inputs[n_].links)]; b.inputs["Base Color"].default_value = 0, 0, 0, 1; b.inputs["Specular IOR Level"].default_value = 0; b.inputs["Metallic"].default_value = 0; t.links.new(i.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = .05
        print("LIGHT LAYER", len(LAYER), "objects")
    elif str(z["glb"]) != hashlib.sha256(open(glb, "rb").read()).hexdigest(): print("LIGHT LAYER of another export, left out: round.py --layer")
    else:
        SEEN = z["seen"] if "seen" in z else None; q = z["layer"].astype("f"); im = bpy.data.images.new("Light_layer", q.shape[1], q.shape[0], float_buffer=True); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.dstack([q, np.ones(q.shape[:2], "f")]).ravel()); im.pack()
        for m in {m for o in model for m in o.data.materials if m and any(n.type == "TEX_IMAGE" for n in m.node_tree.nodes)}:
            t = m.node_tree; b = next((n for n in t.nodes if n.type == "BSDF_PRINCIPLED"), None); q = b and b.inputs["Base Color"]
            if not q or not q.is_linked: continue
            i, x = t.nodes.new("ShaderNodeTexImage"), t.nodes.new("ShaderNodeMix"); i.image = im; x.data_type, x.blend_type, x.label = "RGBA", "MULTIPLY", "LIGHT LAYER, factor 0 = off"; x.inputs[0].default_value = 1; t.links.new(q.links[0].from_socket, x.inputs[6]); t.links.new(i.outputs[0], x.inputs[7]); t.links.new(x.outputs[2], q); LAYER.append(x); edge(m, x); shine(m, "shine")
SET = []
if J.get("setting"): old = set(S.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(os.path.dirname(conf), J["setting"])); SET = [o for o in S.objects if o not in old]
for o in S.objects:
    if o in bones or "hide" in k and o.name.startswith(k["hide"]): o.hide_render = True
def flat(n, c):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = 1; b.inputs["Specular IOR Level"].default_value = 0; return m
floor = None
if J.get("floor"):
    f = J["floor"]; t, n = f.get("tile", 1), int(f.get("size", 40)); ox, oy = f.get("origin", [0, 0]); V, F, I = [], [], []
    for x in range(-n, n):
        for y in range(-n, n): i = len(V); V += [(ox + (x + u) * t, oy + (y + v) * t, f.get("z", 0)) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))]; F.append((i, i + 1, i + 2, i + 3)); I.append((x + y) % len(f["colors"]))
    me = bpy.data.meshes.new("Studio_floor"); me.from_pydata(V, [], F); [me.materials.append(flat("Studio_floor", c)) for c in f["colors"]]; me.polygons.foreach_set("material_index", I); floor = bpy.data.objects.new("Studio_floor", me); S.collection.objects.link(floor)
    if f.get("gain"):      # brightness of the ground seen from above: {"file": "floor_gain.npy", "box": [x0, y0, x1, y1]}
        import numpy as np
        g = np.load(os.path.join(os.path.dirname(conf), f["gain"]["file"])); g = g if g.ndim == 3 else np.dstack([g] * 3); h_, w_ = g.shape[:2]; im = bpy.data.images.new("Floor_gain", w_, h_, float_buffer=True); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.dstack([g, np.ones((h_, w_))]).astype("f").ravel()); x0, y0, x1, y1 = f["gain"]["box"]
        for m in me.materials:
            N, L = m.node_tree.nodes, m.node_tree.links; t_, p_, i_, x_ = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeMapping"), N.new("ShaderNodeTexImage"), N.new("ShaderNodeMix"); b = N["Principled BSDF"]; p_.vector_type = "TEXTURE"; p_.inputs["Location"].default_value = (x0, y0, 0); p_.inputs["Scale"].default_value = (x1 - x0, y1 - y0, 1); i_.image = im; i_.extension = "EXTEND"; i_.interpolation = "Cubic"; x_.data_type = "RGBA"; x_.blend_type = "MULTIPLY"; x_.inputs[0].default_value = 1; x_.inputs[6].default_value = b.inputs["Base Color"].default_value
            L.new(t_.outputs["Object"], p_.inputs["Vector"]); L.new(p_.outputs["Vector"], i_.inputs["Vector"]); L.new(i_.outputs["Color"], x_.inputs[7]); L.new(x_.outputs[2], b.inputs["Base Color"])
def sun(n, az, el, c, e, shadow=True, angle=.02):
    l = bpy.data.lights.new(n, "SUN"); l.color, l.energy, l.use_shadow, l.angle = c, e, shadow, angle; o = bpy.data.objects.new(n, l); S.collection.objects.link(o); az, el = math.radians(az), math.radians(el); o.rotation_euler = Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el))).to_track_quat("Z", "Y").to_euler()
def aimed(o, at, aim): S.collection.objects.link(o); o.location = at; o.rotation_euler = (Vector(aim) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
for q in J.get("lights", []):
    l = bpy.data.lights.new(q["name"], q.get("type", "AREA")); l.color, l.energy = q.get("color", [1, 1, 1]), q.get("energy", 100); l.use_shadow = q.get("shadow", True); z = q.get("size", [1, 1])
    if l.type == "AREA": l.shape = q.get("shape", "RECTANGLE"); l.size, l.size_y = z
    elif l.type == "SUN": l.angle = q.get("angle", .02)
    else: l.shadow_soft_size = z[0] / 2
    if l.type == "SPOT": l.spot_size, l.spot_blend = q.get("angle", 1), q.get("blend", .15)
    aimed(bpy.data.objects.new(q["name"], l), q["at"], q.get("aim", [0, 0, 0]))
for q in J.get("cards", []):
    x, y = [v / 2 for v in q["size"]]; me = bpy.data.meshes.new("Card_" + q["name"]); me.from_pydata([(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)], [], [(0, 1, 2, 3)]); m = bpy.data.materials.new("Card_" + q["name"]); m.use_nodes = True; t = m.node_tree; e = t.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*q.get("color", [1, 1, 1]), 1); e.inputs[1].default_value = q.get("strength", 1); t.links.new(e.outputs[0], next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
    me.materials.append(m); o = bpy.data.objects.new("Card_" + q["name"], me); aimed(o, q["at"], q.get("aim", [0, 0, 0])); o.visible_camera = o.visible_shadow = o.visible_diffuse = False
s = J.get("sun")
if s: sun("Sun", s["azimuth"], s["elevation"], s.get("color", [1, 1, 1]), s.get("strength", 3), s.get("shadow", True), s.get("angle", .02))
if max(J.get("fill") or [0]) > 0 and s: sun("Fill", s["azimuth"] + 180, 25, J["fill"], 1, False)
w = bpy.data.worlds.new("Sky"); w.use_nodes = True; S.world = w; b = w.node_tree.nodes["Background"]; b.inputs[0].default_value = (*J.get("sky", [.5, .5, .5]), 1); b.inputs[1].default_value = J.get("sky_strength", 1)
if J.get("paper"):      # flat background seen by the camera only
    t = w.node_tree; l, p, x = [t.nodes.new("ShaderNode" + n) for n in ("LightPath", "Background", "MixShader")]; p.inputs[0].default_value = (*J["paper"], 1); t.links.new(l.outputs["Is Camera Ray"], x.inputs[0]); t.links.new(b.outputs[0], x.inputs[1]); t.links.new(p.outputs[0], x.inputs[2]); t.links.new(x.outputs[0], next(n for n in t.nodes if n.type == "OUTPUT_WORLD").inputs[0]); paper = p
if J.get("sky_image"):
    e, c, g = [w.node_tree.nodes.new("ShaderNode" + n) for n in ("TexEnvironment", "TexCoord", "Mapping")]; e.image = bpy.data.images.load(os.path.join(os.path.dirname(conf), J["sky_image"])); g.inputs["Rotation"].default_value[2] = math.radians(J.get("sky_turn", 0)); w.node_tree.links.new(c.outputs["Generated"], g.inputs[0]); w.node_tree.links.new(g.outputs[0], e.inputs[0]); w.node_tree.links.new(e.outputs[0], b.inputs[0])
S.render.engine = J.get("engine", "BLENDER_EEVEE"); S.eevee.taa_render_samples = 32; V = J.get("view", {}); S.view_settings.view_transform = V.get("transform", "Standard"); S.view_settings.look = V.get("look", "None"); S.view_settings.exposure = V.get("exposure", 0); S.view_settings.gamma = V.get("gamma", 1); S.render.image_settings.file_format = "PNG"; camera.apply(S, cam)
if S.render.engine == "CYCLES": S.cycles.samples = int(k.get("samples", J.get("samples", 96))); S.cycles.use_denoising = True; S.cycles.filter_width = float(J.get("filter", 1.)); S.cycles.use_adaptive_sampling = True; S.render.use_persistent_data = "show" in k or "pieces" in k      # up to 40 pictures of the same scene: textures and shapes are loaded once
if S.render.engine == "CYCLES" and os.environ.get("REPLICATION_GPU"):      # asked for, never by itself: its grain is not the one of the processor to the last level
    A = bpy.context.preferences.addons["cycles"].preferences; on = None
    for T in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
        try: A.compute_device_type = T; A.get_devices()
        except TypeError: continue      # not in this Blender
        if any(d.type == T for d in A.devices): on = T; break
    for d in A.devices: d.use = on is not None and d.type == on
    if on: S.cycles.device = "GPU"
    print("RENDERED BY", ", ".join(d.name for d in A.devices if d.use) if on else "the processor: no graphics card that Blender can use")
if J.get("backdrop"):
    q = J["backdrop"]; d = S.camera.matrix_world.to_quaternion() @ Vector((0, 0, -1)); d.z = 0; d.normalize(); u = Vector((-d.y, d.x, 0)); z, B, R = q.get("z", 0), q.get("back", 3), q.get("radius", 1); path = [(-12, 0), (B - R, 0)] + [(B - R + R * math.sin(t * math.pi / 32), R - R * math.cos(t * math.pi / 32)) for t in range(1, 17)] + [(B, 12)]; me = bpy.data.meshes.new("Studio_floor"); me.from_pydata([d * p + u * h + Vector((0, 0, z + y)) for p, y in path for h in (-15, 15)], [], [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(path) - 1)]); m = flat("Studio_floor", q.get("color", [.5] * 3)); m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = q.get("roughness", 1); m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = q.get("specular", .5); me.materials.append(m)
    if q.get("wall"): m = m.copy(); m.name = "Studio_wall"; m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*q["wall"], 1); me.materials.append(m); me.polygons.foreach_set("material_index", [int(abs(p.normal.z) < .8) for p in me.polygons])
    me.shade_smooth(); floor = bpy.data.objects.new("Studio_floor", me); S.collection.objects.link(floor)
if J.get("setting_gain"):
    import numpy as np
    f = os.path.join(os.path.dirname(conf), J["setting_gain"]); g = np.load(f) if os.path.exists(f) else np.ones((2, 2, 3)); h_, w_ = g.shape[:2]; im = bpy.data.images.new("Setting_gain", w_, h_, float_buffer=True); im.colorspace_settings.name = "Non-Color"; im.pixels.foreach_set(np.dstack([g, np.ones((h_, w_))])[::-1].astype("f").ravel()); im.pack()
    def corrected(t, colour):
        c, i, x = t.nodes.new("ShaderNodeTexCoord"), t.nodes.new("ShaderNodeTexImage"), t.nodes.new("ShaderNodeMix"); x.data_type, x.blend_type, i.image, i.extension = "RGBA", "MULTIPLY", im, "EXTEND"; x.inputs[0].default_value = 1; x.inputs[6].default_value = tuple(colour); t.links.new(c.outputs["Window"], i.inputs[0]); t.links.new(i.outputs[0], x.inputs[7]); return x
    for m in (floor.data.materials if floor else ()):
        t = m.node_tree; x = corrected(t, t.nodes["Principled BSDF"].inputs["Base Color"].default_value); e = t.nodes.new("ShaderNodeEmission"); t.links.new(x.outputs[2], e.inputs[0]); t.links.new(e.outputs[0], next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
    if J.get("paper"): x = corrected(w.node_tree, (*J["paper"], 1)); w.node_tree.links.new(x.outputs[2], paper.inputs[0])
    elif not J.get("sky_image"): t = w.node_tree; x = corrected(t, b.inputs[0].default_value); l = t.nodes.new("ShaderNodeLightPath"); t.links.new(l.outputs["Is Camera Ray"], x.inputs[0]); t.links.new(x.outputs[2], b.inputs[0])      # the light of the sky on the subject stays the same
if J.get("blur"):
    q = J["blur"]; c = S.camera.data.dof; c.use_dof = True; c.aperture_fstop = q["fstop"]; f = q["focus"]
    if isinstance(f, str): S.view_layers[0].update(); o = S.objects[f]; c.focus_distance = -(S.camera.matrix_world.inverted() @ (o.matrix_world @ (sum((Vector(v) for v in o.bound_box), Vector()) / 8))).z
    else: c.focus_distance = f
S.view_layers[0].update(); S.render.resolution_percentage = 100 * int(k.get("times", 1))
def shoot(p):
    S.render.filepath = os.path.abspath(p)
    try: bpy.ops.render.render(write_still=True)
    except RuntimeError as e:
        if S.cycles.device != "GPU": raise
        print("GRAPHICS CARD REFUSED BY BLENDER, the processor takes over:", str(e).strip().splitlines()[0]); S.cycles.device = "CPU"; bpy.ops.render.render(write_still=True)
def glow(p, size=1., area=None):
    """The halo of J["glow"] laid over the picture p. size: pixels of p for one pixel of the reference. area: writes where it is, light.py must not read lamps there."""
    q = J.get("glow"); fx = [o for o in model if q and o.name.startswith(q["of"]) and not o.hide_render]
    if not fx: return
    import numpy as np
    R, M = S.render, [o for o in S.objects if o.type == "MESH"]; was = R.film_transparent, R.image_settings.color_mode, {o: o.is_holdout for o in M}; R.film_transparent, R.image_settings.color_mode = True, "RGBA"
    for o in M: o.is_holdout = o not in fx
    shoot(p + ".glow.png"); R.film_transparent, R.image_settings.color_mode = was[:2]
    for o, v in was[2].items(): o.is_holdout = v
    def load(f): i = bpy.data.images.load(os.path.abspath(f), check_existing=False); i.colorspace_settings.name = "Non-Color"; v = np.empty(i.size[0] * i.size[1] * 4, "f"); i.pixels.foreach_get(v); v = v.reshape(i.size[1], i.size[0], 4); bpy.data.images.remove(i); return v
    m = load(p + ".glow.png")[..., 3] > .5; os.remove(os.path.abspath(p + ".glow.png")); e = np.argwhere(m & ~(np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)))
    if not len(e): return
    v = load(p); h, w = m.shape; x, y = zip(*q["fade"]); far = x[-1] * size; lo, hi = np.maximum(e.min(0) - int(far) - 1, 0), np.minimum(e.max(0) + int(far) + 2, (h, w)); Y, X = np.mgrid[lo[0]:hi[0], lo[1]:hi[1]]; d = np.full(Y.shape, 1e9)
    for a, b in e: d = np.minimum(d, (Y - a) ** 2 + (X - b) ** 2)
    c = v[lo[0]:hi[0], lo[1]:hi[1]]; M_ = m[lo[0]:hi[0], lo[1]:hi[1]]; a = np.interp(np.where(M_, 0, np.sqrt(d) / size), x, y)[..., None]; s = c[..., :3]; l = np.where(s <= .04045, s / 12.92, ((s + .055) / 1.055) ** 2.4); r_ = int(3 * q.get("edge", 1.5) * size) + 1; g_ = np.exp(-(np.arange(-r_, r_ + 1) / (q.get("edge", 1.5) * size)) ** 2 / 2); g_ /= g_.sum(); e_ = M_.astype(float)
    for ax in (0, 1): e_ = np.apply_along_axis(np.convolve, ax, e_, g_, "same")
    e_ = e_[..., None]; in_ = M_ & np.roll(M_, 1, 0) & np.roll(M_, -1, 0) & np.roll(M_, 1, 1) & np.roll(M_, -1, 1); lamp = np.where(in_[..., None], l, l[in_ if in_.any() else M_].mean(0)); A = a + c[..., 3:] * (1 - a); l = (l * c[..., 3:] * (1 - a) + np.minimum(np.array(q["color"]) + np.array(q.get("tint", [0, 0, 0])) * l, 1) * a) / np.maximum(A, 1e-6); l = l * (1 - e_) + lamp * e_; A = A * (1 - e_) + e_; v[lo[0]:hi[0], lo[1]:hi[1]] = np.concatenate([np.where(l <= .0031308, l * 12.92, 1.055 * np.maximum(l, 1e-9) ** (1 / 2.4) - .055), A], -1)
    n = bpy.data.images.new("with_glow", w, h, alpha=True); n.alpha_mode = "STRAIGHT"; n.pixels.foreach_set(v.astype("f").ravel()); n.filepath_raw = os.path.abspath(p); n.file_format = "PNG"; n.save(); bpy.data.images.remove(n)
    if area: f_ = np.zeros((h, w), "f"); f_[lo[0]:hi[0], lo[1]:hi[1]] = np.where(M_, 1, a[..., 0] * (1 - e_[..., 0]) + e_[..., 0]); np.savez_compressed(os.path.splitext(area)[0] + ".npz", alpha=f_[::-1], color=np.array(q["color"], float), tint=np.array(q.get("tint", [0, 0, 0]), float)); z = np.zeros((h, w, 4), "f"); z[..., 3] = 1; z[lo[0]:hi[0], lo[1]:hi[1], :3] = (a > .03) | m[lo[0]:hi[0], lo[1]:hi[1], None]; n = bpy.data.images.new("area", w, h); n.pixels.foreach_set(z.ravel()); n.filepath_raw = os.path.abspath(area); n.file_format = "PNG"; n.save(); bpy.data.images.remove(n)
shoot(out); glow(out, int(k.get("times", 1)), os.path.splitext(out)[0] + "_glow.png")
if "save" in k:
    for a in bpy.data.images:
        if a.has_data and not a.packed_file: a.pack()
        if a.packed_file:      # no folder of this computer in the file
            a.filepath_raw = "//" + os.path.basename(a.filepath_raw.replace("\\", "/"))
            for q in a.packed_files: q.filepath = a.filepath_raw
    for w in bpy.data.screens:      # the file opens through the camera, with its lights
        for v in (q.spaces.active for q in w.areas if q.type == "VIEW_3D"): v.shading.type = "RENDERED"; v.region_3d.view_perspective = "CAMERA"
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(k["save"]))
if "pieces" in k:      # each piece alone, same camera, same light: explode.py
    import explode      # clean colours: a shadow that stays on a part once its neighbour is gone is a fault
    for x in LAYER: x.inputs[0].default_value = 0
    T = json.load(open(k["groups"], encoding="utf8")) if "groups" in k else {}; explode.pieces(S, model, floor, os.path.abspath(k["pieces"]), T.get("groups") if "inventory" in T or "groups" in T else T, SET, T.get("simple") if "inventory" in T or "groups" in T else ())
    for x in LAYER: x.inputs[0].default_value = 1
if "show" in k:      # what the boards of present.py need: the light of the picture from every side, then the model without any shadow
    import turn; turn.show(S, model, floor, SET, LAYER, os.path.abspath(k["show"]), json.load(open(cam)), json.loads(k["front"]) if "front" in k else None, SEEN, after=glow)
S.camera.data.dof.use_dof = False      # measures and clay stay sharp
for o in SET: o.hide_render = True      # never in the map, the mask nor the clay
if "ids" in k:
    names = {}; S.render.engine = "BLENDER_EEVEE"; old = S.eevee.taa_render_samples, S.render.filter_size, S.view_settings.view_transform, S.render.film_transparent, S.view_settings.look, S.view_settings.exposure, S.view_settings.gamma; S.eevee.taa_render_samples = 1; S.render.filter_size = .01; S.view_settings.view_transform = "Standard"; S.view_settings.look = "None"; S.view_settings.exposure = 0; S.view_settings.gamma = 1; S.render.film_transparent = True; S.render.image_settings.color_mode = "RGBA"
    if floor: floor.hide_render = True
    for i, o in enumerate(model, 1):
        c = [(i // 14 ** e % 14 + 1) * 17 for e in range(3)]; names["%d,%d,%d" % tuple(c)] = o.name; m = bpy.data.materials.new("Id"); m.use_nodes = True; t = m.node_tree; e = t.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*[(v / 255 / 12.92) if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4 for v in c], 1); t.links.new(e.outputs[0], next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL").inputs[0])
        for q in o.material_slots: q.link = "DATA"
        o.data.materials.clear(); o.data.materials.append(m); o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
    shoot(k["ids"]); json.dump(names, open(os.path.splitext(os.path.abspath(k["ids"]))[0] + ".json", "w"), indent=1)
    S.eevee.taa_render_samples, S.render.filter_size, S.view_settings.view_transform, S.render.film_transparent, S.view_settings.look, S.view_settings.exposure, S.view_settings.gamma = old; S.render.image_settings.color_mode = "RGB"; S.render.engine = J.get("engine", "BLENDER_EEVEE")
    if floor: floor.hide_render = False
if "mask" in k or "clay" in k: grey = flat("Studio_clay", (.5, .5, .5))
if "mask" in k:
    S.render.film_transparent = True
    if floor: floor.hide_render = True
    S.render.image_settings.color_mode = "RGBA"; shoot(k["mask"]); S.render.film_transparent = False; S.render.image_settings.color_mode = "RGB"
if "clay" in k:
    S.render.engine = "BLENDER_EEVEE"; w = bpy.data.worlds.new("Clay_sky"); w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*J.get("sky", [.5] * 3), 1); w.node_tree.nodes["Background"].inputs[1].default_value = J.get("sky_strength", 1); S.world = w      # Cycles crashes on the setting_gain picture from other cameras
    for o in model: o.data.materials.clear(); o.data.materials.append(grey)
    if floor: floor.hide_render = False
    d = os.path.abspath(k["clay"]); os.makedirs(d, exist_ok=True); shoot(d + "/reference.png"); P = [o.matrix_world @ Vector(c) for o in model for c in o.bound_box]; lo, hi = [Vector([g(p[i] for p in P) for i in range(3)]) for g in (min, max)]; mid = (lo + hi) / 2; c = bpy.data.cameras.new("Clay"); c.lens = 70; c.clip_end = 1e5; o = bpy.data.objects.new("Clay", c); S.collection.objects.link(o); S.camera = o; S.render.resolution_x = S.render.resolution_y = 560; S.render.resolution_percentage = 100
    for n, v in dict(front=(0, -1, .2), right=(1, 0, .2), back=(0, 1, .2), left=(-1, 0, .2), top=(0, -.15, 1), below=(.3, -.6, -.7)).items():
        if floor: floor.hide_render = n == "below"
        v = Vector(v).normalized(); o.location = mid + v * (hi - lo).length * 2.1; o.rotation_euler = v.to_track_quat("Z", "Y").to_euler(); shoot(f"{d}/{n}.png")
    if "stripes" in k:
        m = flat("Studio_stripes", (.5, .5, .5)); t = m.node_tree; t.nodes.clear(); L = t.links; add = lambda n, **p: [q := t.nodes.new(n), [setattr(q, a, b) for a, b in p.items()]][0]
        co, sep, mul, sin, cut, em, out = add("ShaderNodeTexCoord"), add("ShaderNodeSeparateXYZ"), add("ShaderNodeMath", operation="MULTIPLY"), add("ShaderNodeMath", operation="SINE"), add("ShaderNodeMath", operation="GREATER_THAN"), add("ShaderNodeEmission"), add("ShaderNodeOutputMaterial"); mul.inputs[1].default_value = 40; cut.inputs[1].default_value = 0
        for a, b in ((co.outputs["Reflection"], sep.inputs[0]), (sep.outputs[2], mul.inputs[0]), (mul.outputs[0], sin.inputs[0]), (sin.outputs[0], cut.inputs[0]), (cut.outputs[0], em.inputs[0]), (em.outputs[0], out.inputs[0])): L.new(a, b)
        for q in model: q.data.materials.clear(); q.data.materials.append(m)
        S.render.resolution_x = S.render.resolution_y = 1120
        for n, v in dict(stripes_front=(1, -1, .35), stripes_back=(1, 1, .35)).items(): v = Vector(v).normalized(); o.location = mid + v * (hi - lo).length * 2.1; o.rotation_euler = v.to_track_quat("Z", "Y").to_euler(); shoot(f"{d}/{n}.png")
print("SCENE", glb, "objects", len(model))
