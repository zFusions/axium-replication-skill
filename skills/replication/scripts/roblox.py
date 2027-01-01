"""What Roblox asks of the file, and the guide that puts the model and the light of the picture in Studio.
python roblox.py state.json          checks the export of state.json, writes LIGHT.md beside it (round.py --final does it)
python roblox.py model.glb           checks only. Exit 2 with problems. gate.py asks the same questions again on the file itself: no report to edit
RULE ONE: the WHOLE model under 20,000 triangles. When the 1:1 really cannot be had under it, "over_20000" in state.json, and then every PART under 20,000, without exception.
state.json:
 "over_20000": ["what is lost under 20,000, seen at normal size", "both.png"]      the picture shows the light version beside the full one. No picture, no exception
 "studs": 14      longest side of the model in the game, in studs (a character is about 5 high, 1 stud = 0.28 m). Not said by the person: leave it out, the guide says how to change it
 "content": {"blood": "none seen", "owned": ["logo of a car maker on the grille", "the person: it is my own brand"], "hate": "removed: flag on the sleeve"}      every question of CONTENT, answered BEFORE the first mesh
Self-test: python roblox.py"""
import io, json, math, os, re, sys
import numpy as np
from PIL import Image
from rig import other_side
LAW, MEGA, SIDE = 20000, 20, 2048
NEVER = ("body", "hate", "drugs", "words")
CONTENT = dict(blood="blood, gore, an open wound, a corpse, a torn limb", body="nudity, a sexual pose or shape", hate="a symbol of hate or terror, a real tragedy, a politician or a party", drugs="drugs, tobacco, vape", adult="alcohol, gambling the player can play", weapon="a modern firearm that looks real, a weapon aimed at a real person", owned="a brand, a logo, a character of a film or a game, the face of a real person, a model somebody sells", words="a swear word, a web address, a phone number, a QR code")

def content(s):
    """What can get an upload removed or an account punished: asked before the first mesh, never after."""
    c, bad = s.get("content") or {}, []
    for k, what in CONTENT.items():
        v = c.get(k)
        if v == "none seen" or isinstance(v, str) and v.startswith("removed:") and len(v) > 12: continue
        if not v: bad.append(f'content "{k}": is there {what}? "none seen", or ask the person')
        elif k in NEVER: bad.append(f'content "{k}": Roblox forbids it whatever the age label. Offer the person a version without it, then "removed: what"')
        elif not (isinstance(v, list) and len(v) == 2 and all(isinstance(x, str) and len(x.strip()) > 3 for x in v)): bad.append(f'content "{k}": warn the person, ask if they are sure, then ["what is seen", "their answer"]')
    return bad

# ---- the file itself
def read(glb):
    """[part]: name, triangles, materials, uv sets, uv out of the square, middle and size (Y up, as in the file), sides of its pictures, metal. And the strings of the file."""
    b = open(glb, "rb").read(); n = int.from_bytes(b[12:16], "little"); head = b[20:20 + n]; j = json.loads(head); body = 28 + n; view = lambda i: j["bufferViews"][i]; start = lambda i: body + view(i).get("byteOffset", 0); KIND = {5120: "i1", 5121: "u1", 5122: "<i2", 5123: "<u2", 5125: "<u4", 5126: "<f4"}
    def data(i):
        a = j["accessors"][i]; w = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)[a["type"]]; t = np.dtype(KIND[a["componentType"]]); o = start(a["bufferView"]) + a.get("byteOffset", 0); step = view(a["bufferView"]).get("byteStride") or t.itemsize * w
        return np.ndarray((a["count"], w), t, b, o, (step, t.itemsize))
    seen = {}
    def picture(t):
        i = j["textures"][t["index"]]["source"]
        if i not in seen: q = j["images"][i]; v = view(q["bufferView"]); im = Image.open(io.BytesIO(b[start(q["bufferView"]):][:v["byteLength"]])); seen[i] = (max(im.size), im)
        return seen[i]
    P, up = [], {c: i for i, q in enumerate(j.get("nodes", [])) for c in q.get("children", [])}
    def world(i):
        q = j["nodes"][i]; M = np.eye(4)
        if "matrix" in q: M = np.array(q["matrix"], float).reshape(4, 4).T
        else: x, y, z, w = q.get("rotation", [0, 0, 0, 1]); M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * q.get("scale", [1, 1, 1]); M[:3, 3] = q.get("translation", [0, 0, 0])
        return world(up[i]) @ M if i in up else M
    for i, q in enumerate(j.get("nodes", [])):
        if "mesh" not in q: continue
        me = j["meshes"][q["mesh"]]; M = world(i); tri, lo, hi, out, sides, metal, sets, tris = 0, [], [], False, set(), 0., 0, []
        for p in me["primitives"]:
            a = p["attributes"]; tri += j["accessors"][p["indices"] if "indices" in p else a["POSITION"]]["count"] // 3; V = data(a["POSITION"]); tris.append(V[data(p["indices"]).reshape(-1, 3) if "indices" in p else np.arange(len(V)).reshape(-1, 3)] @ M[:3, :3].T + M[:3, 3]); lo.append(V.min(0)); hi.append(V.max(0)); sets = max(sets, sum(k.startswith("TEXCOORD") for k in a)); m = j["materials"][p["material"]] if "material" in p else {}; r = m.get("pbrMetallicRoughness", {}); T = [t for t in (m.get("normalTexture"), r.get("baseColorTexture"), r.get("metallicRoughnessTexture"), m.get("emissiveTexture")) if t]; sides |= {picture(t)[0] for t in T}
            if T and "TEXCOORD_0" in a: u = data(a["TEXCOORD_0"]); out |= bool(u.min() < -.01 or u.max() > 1.01)
            metal = max(metal, r.get("metallicFactor", 1.) * (np.asarray(picture(r["metallicRoughnessTexture"])[1].convert("RGB").resize((16, 16)))[..., 2].mean() / 255 if "metallicRoughnessTexture" in r else 1.))
        lo, hi = np.min(lo, 0), np.max(hi, 0); size = (hi - lo) * np.linalg.norm(M[:3, :3], axis=0); P.append(dict(name=q.get("name", me.get("name", "?")), mesh=me.get("name", ""), tri=tri, mats=len(me["primitives"]), sets=sets, out=out, at=(M @ [*((lo + hi) / 2), 1])[:3], size=size, turn=M[:3, :3], sides=sides, metal=metal, root=i not in up, faces=np.concatenate(tris)))
    return P, head.decode("utf8", "replace"), len(b) / 1e6, sum(i[1].size[0] * i[1].size[1] for i in seen.values())

def blades(T, size):
    """Points a flat fan pulls far from all their neighbours: a point that flew away while the mesh was crushed, or two holes closed as one. [(where, how far)]"""
    u, i = np.unique(np.round(T.reshape(-1, 3) / size, 5), axis=0, return_inverse=True); F = i.reshape(-1, 3); a, b, c = u[F[:, 0]], u[F[:, 1]], u[F[:, 2]]; L = np.stack([np.linalg.norm(x - y, axis=1) for x, y in ((a, b), (b, c), (c, a))], 1); thin = (L.min(1) < .12 * L.max(1)) & (L.max(1) > .08); near = np.full(len(u), 9.)
    for k in range(3): np.minimum.at(near, F[:, k], np.where(L[:, k] < 1e-6, 9, L[:, k])); np.minimum.at(near, F[:, (k + 1) % 3], np.where(L[:, k] < 1e-6, 9, L[:, k]))
    out = []
    for v in np.unique(F[thin]):
        if near[v] < .08 or near[v] > 8: continue
        f = F[(F == v).any(1)]; f = f[[len({*q}) == 3 for q in f]]
        if len(f) < 2 or not thin[(F == v).any(1)].all(): continue
        r = u[np.unique(f)]; w = np.linalg.svd(r - r.mean(0))[1]
        if w[2] < .002 * len(r) ** .5 and w[1] > .004: out.append((np.round(u[v] * size, 2).tolist(), float(near[v])))
    return out

def check(glb, s=None, base="."):
    """(problems, notes, parts). Problems shut the final gate, nothing waives them."""
    s = s or {}; P, text, mega, dots = read(glb); bad, note = [], []
    if not P: return ["no mesh in the file"], ["empty"], P
    total = sum(p["tri"] for p in P); why = s.get("over_20000"); ok = isinstance(why, list) and len(why) == 2 and len(str(why[0]).strip()) > 11 and isinstance(why[1], str) and os.path.isfile(os.path.join(base, why[1])) and len(P) > 1
    bad += [f'RULE ONE: {p["name"]} has {p["tri"]:,} triangles, Roblox refuses a mesh of {LAW:,}. Cut it where the real object comes apart, or build it lighter' for p in P if p["tri"] >= LAW]
    if total >= LAW and not ok: bad.append(f'RULE ONE: {total:,} triangles in all, the whole model stays under {LAW:,}. kit.py count shows what costs the most. Really impossible in 1:1: "over_20000": ["what is lost", "both.png"]')
    if total >= LAW and ok: note.append(f"{total:,} triangles in {len(P)} parts, over {LAW:,} because: {why[0]}. TELL THE PERSON: cut in parts it goes in, a phone still draws them all")
    if mega >= MEGA: bad.append(f"file of {mega:.0f} MB, {MEGA} at most for one upload: smaller pictures (lift.py most=1024)")
    for p in P:
        n = p["name"]
        if p["sides"] and max(p["sides"]) > SIDE: bad.append(f"{n}: picture of {max(p['sides'])} px, {SIDE} at most here")
        if p["out"]: bad.append(f"{n}: its unfolding leaves the 0 to 1 square, Roblox wants it inside")
        if p["sets"] > 1: bad.append(f"{n}: {p['sets']} unfoldings, Roblox reads one")
        if p["mats"] > 1: note.append(f"{n}: {p['mats']} materials, Studio makes {p['mats']} MeshParts of it")
        if p["mesh"] != n: note.append(f'{n}: its mesh is called "{p["mesh"]}", give both the same name')
    pts = np.concatenate([p["faces"].reshape(-1, 3) for p in P]); big = float(np.linalg.norm(np.ptp(pts, 0)))
    for p in P:
        for at, far in blades(p["faces"], big): bad.append(f'BLADE {p["name"]}: a flat sliver runs {far:.0%} of the model to a lone point at {[at[0], round(-at[2], 2), at[1]]} (the axes of model.py): two holes closed as one, or a point lost while crushing')
    twice = sorted({p["name"] for p in P if sum(q["name"] == p["name"] for q in P) > 1})
    if twice: bad.append(f"same name on several parts: {twice[:6]}")
    who = os.path.basename(os.path.expanduser("~"))
    if re.search(r"[A-Za-z]:[\\/]{1,2}Users|/home/|/Users/", text) or len(who) > 3 and who.lower() in text.lower(): bad.append("the file carries a folder or a name of this computer")
    note.append(f"{len(P)} parts, {total:,} triangles, largest {max(p['tri'] for p in P):,}, {mega:.1f} MB, pictures about {dots * 4 / 3 / 1e6:.0f} MB on the graphics card"); return bad, note, P

# ---- the light of the picture, in words and in numbers
def screen(c): c = np.clip(np.asarray(c, float), 0, 1); return tuple(int(round(255 * v)) for v in np.where(c <= .0031308, c * 12.92, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055))
up_y = lambda v: np.array([v[0], v[2], -v[1]], float)      # Z up of Blender, Y up of the file and of Roblox
FROM = ["the camera", "the front right", "the right", "behind, on the right", "behind the subject", "behind, on the left", "the left", "the front left"]
TO = ["away from you", "away from you and to the left", "to the left", "towards you and to the left", "towards you", "towards you and to the right", "to the right", "away from you and to the right"]

SEEN, UNDER = [0, 6, 25, 40, 54, 72, 90, 118, 142, 170, 183, 195, 255], [0, .021, .105, .194, .264, .388, .524, .8, 1.066, 1.553, 1.87, 2.25, 6]      # what a mid grey shows in Studio, under how much light: read in Play on 2026-12-31. A curve, not a line
def powers(k, L):
    """(Brightness of the sun, OutdoorAmbient): the pair that brings the grey block closest to the picture. A Brightness of 1 gives .48 of light, an ambient gives its own linear value."""
    need = lambda c: np.interp(np.mean(screen(c)), SEEN, UNDER); up = np.array([0, 0, 1.]); faces = [(up, k["top"]), ((-k["look"] - k["right"]) / 2 ** .5, k["left"]), ((-k["look"] + k["right"]) / 2 ** .5, k["right_"])]
    A = [[.48 * sum(max(0, n @ q[1]) * q[3] for q in L) / L[0][3], 1] for n, _ in faces] + [[0, .5]]; b = [need(c) for _, c in faces] + [.5 * need(k["shade"])]; power, sky = np.linalg.lstsq(np.array(A), np.array(b), rcond=None)[0]
    return float(np.clip(power, .3, 10)), np.clip(max(sky, 0) * k["sky"] / max(float(np.mean(k["sky"])), 1e-6), 0, 1)

def lamps(scene, cam):
    """Everything about the light, seen from the camera: lamps from the strongest, sky, and what a grey 128 face shows under them."""
    R = np.array(cam["R"], float); flat = lambda v: v * [1, 1, 0] / np.linalg.norm(v * [1, 1, 0]); right = flat(R[0]); look = flat(R[2]) if np.linalg.norm(R[2][:2]) > .2 else np.array([-right[1], right[0], 0]); L = []
    if scene.get("sun"): q = scene["sun"]; a, e = np.radians([q["azimuth"], q["elevation"]]); L.append(["Sun", np.array([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)]), np.array(q.get("color", [1, 1, 1]), float), q.get("strength", 3), q.get("angle", .02)])
    for q in scene.get("lights", []):      # watts to light received: a lit panel sends them forward, a bulb all around
        v = np.subtract(q["at"], q.get("aim", [0, 0, 0])).astype(float); n = np.linalg.norm(v); k = q.get("type", "AREA"); e = q.get("energy", 100); L.append([q.get("name", k), v / n, np.array(q.get("color", [1, 1, 1]), float), e if k == "SUN" else e / (np.pi * n * n * (1 if k == "AREA" else 4)), q.get("angle", .3) if k == "SUN" else max(q.get("size", [1, 1]) if k == "AREA" else [.1]) / n])
    face = lambda l: l[3] * (.25 + max(0, -(l[1] @ look)) + .5 * max(0, l[1][2])); L.sort(key=face, reverse=True); sky = np.array(scene.get("sky", [.5] * 3), float) * scene.get("sky_strength", 1); grey = lambda n: .2159 * (sky + sum(max(0, n @ d) * c * e / np.pi for _, d, c, e, _ in L)); far = (look * -1 - right) / 2 ** .5, (look * -1 + right) / 2 ** .5
    return dict(L=L, sky=sky, right=right, look=look, top=grey(np.array([0, 0, 1.])), left=grey(far[0]), right_=grey(far[1]), shade=.2159 * sky)
def where(d, k, words): return words[int(round(np.degrees(np.arctan2(d @ k["right"], -(d @ k["look"]))) / 45)) % 8]

LUA = r'''-- Puts the light of the picture around the model. Safe to run twice. To undo: last block of this file.
local STUDS = @studs@ -- longest side wanted, in studs. nil keeps the size of the file
local MAIN = @main@
local PART = { -- middle of each part in the file
@parts@
}
local OTHER = {@other@} -- parts.glb and rigged.glb may name left and right from the character, not from the picture
local SUN = Vector3.new(@sun@)
local LAMPS = { -- the other lamps: name, side it comes from, colour, strength against the sun, shadows
@lamps@
}
local EYE, RIGHT, UP, FOV = Vector3.new(@eye@), Vector3.new(@right@), Vector3.new(@up@), @fov@
local BLOCK, BLOCK_SIDE, BLOCK_SIZE = Vector3.new(@block@), Vector3.new(@side@), @size@

local Lighting, Store = game:GetService("Lighting"), game:GetService("ServerStorage")
local History = game:GetService("ChangeHistoryService")
History:SetWaypoint("before the light")
local wrong = 0
local function bad(text) wrong = wrong + 1; warn("[light] " .. text) end
local function set(object, key, value)
	local ok = pcall(function() object[key] = value end)
	if not ok then bad("set by hand in Properties: " .. object.Name .. "." .. key .. " = " .. tostring(value)) end
end

-- 1. the model: the selected one, else the one that holds these parts
local function look_in(m, swap)
	local t, n = {}, 0
	for _, d in ipairs(m:GetDescendants()) do
		if d:IsA("MeshPart") then
			local name = string.gsub(d.Name, "_Geo$", ""); name = swap and OTHER[name] or name
			if PART[name] and not t[name] then t[name] = d; n = n + 1 end
		end
	end
	return t, n
end
local tries, model, part, found = {}, nil, nil, 0
for _, m in ipairs(game:GetService("Selection"):Get()) do if m:IsA("Model") then table.insert(tries, m) end end
for _, m in ipairs(workspace:GetDescendants()) do if m:IsA("Model") then table.insert(tries, m) end end
for _, m in ipairs(tries) do for _, swap in ipairs({false, true}) do local t, n = look_in(m, swap); if n > found then model, part, found = m, t, n end end end
assert(model, "[light] model not found: import model.glb first, then select it")

-- 2. assembled: one Model, one main part, everything welded to it. A model that has its rig keeps its joints as they are
if STUDS then local b = model:GetExtentsSize(); model:ScaleTo(model:GetScale() * STUDS / math.max(b.X, b.Y, b.Z)) end
local main = part[MAIN] or select(2, next(part))
local rigged = model:FindFirstChildWhichIsA("Motor6D", true) or model:FindFirstChildWhichIsA("Bone", true)
if not rigged then model.PrimaryPart = main end
for _, d in ipairs(model:GetDescendants()) do
	if d:IsA("BasePart") then
		d.CastShadow = true
		if not rigged then
			d.Anchored = true
			if d ~= main and not d:FindFirstChildWhichIsA("WeldConstraint") then
				local w = Instance.new("WeldConstraint"); w.Name = "LightWeld"; w.Part0, w.Part1, w.Parent = main, d, d -- Rig.luau takes it away
			end
		end
	end
end
local names = {}
for name in pairs(PART) do
	local p = part[name]
	if not p then bad("part missing: " .. name)
	else
		table.insert(names, name)
		if not p:FindFirstChildWhichIsA("SurfaceAppearance") and p.TextureID == "" then bad("no texture on " .. name) end
	end
end
table.sort(names)
@clear@
-- 3. how it was imported: three parts far from each other give its turn and its size
local function file(name) local q = PART[name]; return Vector3.new(q[1], q[2], q[3]) end
local a, b, c, far, wide = names[1], names[1], nil, 0, 0
for i, n in ipairs(names) do for k = i + 1, #names do local d = (file(n) - file(names[k])).Magnitude; if d > far then a, b, far = n, names[k], d end end end
for _, n in ipairs(names) do local h = (file(n) - file(a)):Cross(file(b) - file(a)).Magnitude; if h > wide then c, wide = n, h end end
local turn, scale = CFrame.new(), 1
local function place(v) return part[a].Position + turn * ((v - file(a)) * scale) end
local function fit()
	if c and wide > .001 * far * far then
		local function frame(p, q, r) local x = (q - p).Unit; local z = x:Cross(r - p).Unit; return CFrame.fromMatrix(Vector3.new(0, 0, 0), x, z:Cross(x), z) end
		local A, B, C = part[a].Position, part[b].Position, part[c].Position
		turn = frame(A, B, C) * frame(file(a), file(b), file(c)):Inverse(); scale = (B - A).Magnitude / far
	end
	local g = 0
	for _, n in ipairs(names) do g = math.max(g, (place(file(n)) - part[n].Position).Magnitude) end
	return g
end
local gap = fit()
local same, count = look_in(model, false); local other, count2 = look_in(model, true)
if count == found and count2 == found then -- both namings are possible: the one where every part is at its place
	part = other; local g = fit()
	if g < gap - 1e-4 then gap = g else part = same; gap = fit() end
end
for _, n in ipairs(names) do part[n]:SetAttribute("Light_name", n) end -- its name in model.glb: the exact light reads it
if not (c and wide > .001 * far * far) then bad("too few parts to know how the model is turned: its front must look at " .. "-Z, else turn it and run again") end
local box = model:GetExtentsSize(); local size = math.max(box.X, box.Y, box.Z)
if gap > .02 * size then bad(string.format("a part is %.2f studs away from its place: import again with Merge Meshes OFF", gap)) end
if (turn * Vector3.new(0, 1, 0)).Y < .99 then bad("the model is not upright: import again with World Up = Top") end

-- 4. what was there before, kept once
local keep = Store:FindFirstChild("Light_before")
if not keep then
	keep = Instance.new("Folder"); keep.Name = "Light_before"
	for _, k in ipairs({"ClockTime", "GeographicLatitude", "Brightness", "Ambient", "OutdoorAmbient", "ColorShift_Top", "ColorShift_Bottom", "EnvironmentDiffuseScale", "EnvironmentSpecularScale", "ExposureCompensation", "GlobalShadows", "ShadowSoftness"}) do keep:SetAttribute(k, Lighting[k]) end
	keep.Parent = Store
end
for _, e in ipairs(Lighting:GetChildren()) do
	if e.Name == "Picture_tone" then e:Destroy() -- of the exact light
	elseif e:IsA("PostEffect") and e.Enabled then e:SetAttribute("Light_off", true); e.Enabled = false end
	if e:IsA("Atmosphere") and e:GetAttribute("Light_density") == nil then e:SetAttribute("Light_density", e.Density); e.Density = 0 end
end

-- 5. the sun: every latitude and every hour, the closest to the main light wins, noon preferred for its white
local want = turn * SUN
if want.Y < .05 then want = Vector3.new(want.X, .05, want.Z).Unit end
local best, off, hour, latitude = 1e9, 0, 720, 0
local function seek(l0, l1, dl, m0, m1, dm)
	for l = l0, l1, dl do
		Lighting.GeographicLatitude = l
		for m = m0, m1, dm do
			Lighting:SetMinutesAfterMidnight(m)
			local d = math.deg(math.acos(math.clamp(Lighting:GetSunDirection():Dot(want), -1, 1)))
			local cost = d + math.abs(m - 720) / 240
			if cost < best then best, off, hour, latitude = cost, d, m, l end
		end
	end
end
seek(-90, 90, 5, 0, 1435, 5); seek(math.max(latitude - 5, -90), math.min(latitude + 5, 90), 1, math.max(hour - 5, 0), hour + 5, 1)
Lighting.GeographicLatitude = latitude; Lighting:SetMinutesAfterMidnight(hour)
if off > 8 then bad(string.format("the sun is %.0f degrees off: turn the model by 90 degrees and run again", off)) end

-- 6. shadows and the light of the sky
set(Lighting, "GlobalShadows", true)
set(Lighting, "Brightness", @power@)
set(Lighting, "ShadowSoftness", @soft@)
set(Lighting, "Ambient", Color3.new(0, 0, 0))
set(Lighting, "OutdoorAmbient", Color3.fromRGB(@ambient@))
set(Lighting, "ColorShift_Top", Color3.fromRGB(@tint@))
set(Lighting, "ColorShift_Bottom", Color3.new(0, 0, 0))
set(Lighting, "EnvironmentDiffuseScale", 0)
set(Lighting, "EnvironmentSpecularScale", @mirror@)
set(Lighting, "ExposureCompensation", 0)
if not pcall(function() Lighting.LightingStyle = Enum.LightingStyle.Realistic end) then print("[light] LightingStyle: a script may not change it, do step 3 by hand") end

-- 7. the other lamps, and the grey block to measure on
local old = workspace:FindFirstChild("Picture_light"); if old then old:Destroy() end
local folder = Instance.new("Folder"); folder.Name = "Picture_light"; folder.Parent = workspace
local middle = model:GetBoundingBox().Position; local reach = math.min(size * 3.7, 80) -- far enough to light the whole model evenly, sides included
if size > 90 then bad("over 90 studs the small lamps do not reach the whole model: sun and sky only") end
for _, q in ipairs(LAMPS) do
	local at = middle + (turn * q.from) * reach
	at = Vector3.new(at.X, math.max(at.Y, middle.Y - box.Y / 2 + .1 * size), at.Z)
	local p = Instance.new("Part"); p.Name = q.name; p.Size = Vector3.new(1, 1, 1); p.Transparency = 1
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch, p.CastShadow = true, false, false, false, false
	p.CFrame = CFrame.lookAt(at, middle); p.Parent = folder
	local s = Instance.new("SpotLight"); s.Face = Enum.NormalId.Front; s.Color = q.color; s.Shadows = q.shadows
	s.Angle = math.clamp(2 * math.deg(math.atan(1.4 * size / reach)), 20, 170); s.Range = 1.5 * reach; s.Brightness = @power@ * .9 * q.share; s.Parent = p -- .9: measured in Studio, at this distance and range
end
local g = Instance.new("Part"); g.Name = "Grey_test"; g.Anchored = true; g.Material = Enum.Material.SmoothPlastic; g.Color = Color3.fromRGB(128, 128, 128)
g.Size = Vector3.new(1, 1, 1) * (BLOCK_SIZE * scale); g.CFrame = CFrame.fromMatrix(place(BLOCK), turn * BLOCK_SIDE, turn * Vector3.new(0, 1, 0)); g.Parent = folder

-- 8. the eye of the picture. The type of the camera is not touched: Studio stays free
local camera = workspace.CurrentCamera
camera.CFrame = CFrame.fromMatrix(place(EYE), turn * RIGHT, turn * UP); camera.Focus = CFrame.new(middle); camera.FieldOfView = FOV
History:SetWaypoint("light of the picture")
print(string.format("[light] %d of @count@ parts, worst gap %.3f studs, longest side %.1f studs, sun %.1f degrees off at %.2f h, latitude %d, %d thing(s) to fix", found, gap, size, off, hour / 60, latitude, wrong))'''
EXACT = r'''### The exact light, frozen (showcase, menu, icon, statue)

The lamps above follow the model when it turns, but they cannot draw every small shadow and worn edge of the picture. The folder `light` holds what they miss: one grey picture per texture, that says how much light falls on each point. Roblox shows `(mask x EmissiveStrength x EmissiveTint + light of the place) x ColorMap`: with the light of the place at 0, the model keeps its clean colours AND shows the light of the picture. `light/preview.png` is what this formula gives, beside the reference. The light no longer follows the sun: for a character that walks in a map, keep the lamps.
{shine}
1. Upload {files} (Asset Manager > Images), copy the asset id of each.
2. Write the ids in the first lines, select the model, paste in the command bar, press Enter.

```lua
local ID = {{ {ids} }} -- the asset ids of the pictures
local LIGHT = {{ -- grey picture, strength, colour of the light on each part, colour picture when it has a pale shine
{rows}
}}
local model = game:GetService("Selection"):Get()[1]; assert(model, "[light] select the model first")
game:GetService("ChangeHistoryService"):SetWaypoint("before the exact light")
local done = 0
for _, p in ipairs(model:GetDescendants()) do
	local q = p:IsA("MeshPart") and LIGHT[p:GetAttribute("Light_name") or p.Name] -- step 2 wrote its name in model.glb
	if q then
		local s = p:FindFirstChildWhichIsA("SurfaceAppearance")
		if not s then s = Instance.new("SurfaceAppearance"); s.ColorMap = p.TextureID; s.Parent = p end
		local ok = pcall(function() s.EmissiveMaskContent = Content.fromUri("rbxassetid://" .. ID[q[1]]) end)
		if not ok then warn("[light] set by hand on " .. p.Name .. ": EmissiveMask = " .. ID[q[1]]) end
		if q[4] and not pcall(function() s.ColorMapContent = Content.fromUri("rbxassetid://" .. ID[q[4]]) end) then warn("[light] set by hand on " .. p.Name .. ": ColorMap = " .. ID[q[4]]) end
		s.EmissiveStrength, s.EmissiveTint = q[2], q[3]; done = done + 1
	end
end
local L = game:GetService("Lighting")
L.Brightness, L.Ambient, L.OutdoorAmbient, L.EnvironmentDiffuseScale, L.EnvironmentSpecularScale, L.ExposureCompensation = 0, Color3.new(), Color3.new(), 0, 0, 0
local tone = L:FindFirstChild("Picture_tone") or Instance.new("ColorGradingEffect"); tone.Name, tone.TonemapperPreset, tone.Parent = "Picture_tone", Enum.TonemapperPreset.Retro, L -- the default one crushes the dark tones
local f = workspace:FindFirstChild("Picture_light"); if f then for _, d in ipairs(f:GetDescendants()) do if d:IsA("Light") then d.Enabled = false end end end
print("[light] exact light on " .. done .. " parts of {n}")
```

**Check**: the model looks like the right half of `light/preview.png`. Too pale or too dark everywhere: multiply every strength by the same number. Dark tones black, colours too strong: `Picture_tone`, the ColorGradingEffect of this script, must be in Lighting, enabled and alone. Want the rest of the map lit as usual? Put the model alone in its own place, or in the scene of your menu: this needs a dark place. Off again: `EmissiveStrength = 0` on each part{back}, and step 8.

'''
SHINE = """
**The pale shine.** In the picture a white shine lies OVER {who}. The game can show it, not in the same way everywhere:

- Lamps alone: a shine appears where the lamps of the place reflect, only if the part is smooth enough (`RoughnessMap` of its SurfaceAppearance: black is smooth, white is rough). It moves with the camera and will not have the exact place nor shape of the picture.
- Emissive mask alone: no. Roblox multiplies the light by the colour, so a white shine over yellow comes out yellow.
- This frozen display: yes. {files} is the clean colour WITH the shine in it, and replaces the ColorMap here only. Never on a model that moves or that other lamps light: the shine would stay painted on it. The file of the model keeps its clean colours. Judge it beside `light/preview.png`.
"""
UNDO = r'''local Lighting, keep = game:GetService("Lighting"), game:GetService("ServerStorage"):FindFirstChild("Light_before")
if keep then for k, v in pairs(keep:GetAttributes()) do pcall(function() Lighting[k] = v end) end; keep:Destroy() end
for _, e in ipairs(Lighting:GetChildren()) do
	if e:GetAttribute("Light_off") then e.Enabled = true; e:SetAttribute("Light_off", nil) end
	if e:GetAttribute("Light_density") then e.Density = e:GetAttribute("Light_density"); e:SetAttribute("Light_density", nil) end
end
for _, w in ipairs({workspace, Lighting}) do for _, n in ipairs({"Picture_light", "Picture_tone"}) do local f = w:FindFirstChild(n); if f then f:Destroy() end end end
workspace.CurrentCamera.FieldOfView = 70'''
CARD = """# Put this model in Roblox, with the light of the picture

**For the person.** Give your agent this file and `model.glb`, and say: *"Import this model in my place and set its light, following LIGHT.md from top to bottom. Stop and tell me when a number does not match."* No agent: do the same steps by hand, about ten minutes.

**For the agent.** Do the steps in order. Each one ends with something to check: do not go on while it is wrong. Work in the place that is open, publish nothing, and change nothing that is not named here.

**Why a light at all.** The model has NO shadow in its texture, on purpose: a painted shadow stays put when the object turns or the sun moves, and then it is wrong. In `1-compare.png` the middle picture is this very file under the light of the reference, the right one is the same file without shadows. In your place it first looks like the right one. This guide brings the middle one.

## What you have

{facts}

## 1. Import

In Studio: **File > Import 3D** (or the Importer in the Home tab), choose `model.glb`. An agent that cannot click in that window asks the person for this step only.

| Setting | Value | If not |
|---|---|---|
| Import Only As Model | on | the parts are loose in the Workspace |
| Merge Meshes | **OFF** | the {n} parts become one block, nothing can be moved or animated |
| Anchored | **ON** (off by default) | the model falls apart when you press Play |
| Scale Unit | Studs | the model is tiny or huge |
| World Up / World Forward | Top / Front | the model lies on its side |
| Double Sided | off | drawn twice for nothing: every part is closed |

**Check**: the list on the left shows **{n} meshes**, none with a red mark. White textures: they are still being uploaded, wait. Error 429: too many uploads at once, wait 20 seconds, try again. The same model twice in the place: copy the one that is there (Ctrl+D), do not import it again, Roblox then draws both in one go.

## 2. Assemble and light, one script

Select the model in the Explorer, paste all this in the **command bar** (View > Command Bar), press Enter.

It finds the {n} parts, welds them to `{main}`, understands alone how the model was turned and scaled, keeps your old light aside, looks for the hour and the latitude whose sun matches the picture, places the other lamps, a grey block to measure on, and puts your view at the very place of the picture.

```lua
{lua}
```

**Check**: the Output window ends with `[light] {n} of {n} parts`, a gap close to 0, the sun less than 8 degrees off, `0 thing(s) to fix`. Every orange line says what to do.

## 3. One setting by hand

Click **Lighting** in the Explorer. In Properties: **LightingStyle = Realistic**. The Roblox documentation says a script may not change it, and without it the shadows stay blocky and `ShadowSoftness` does nothing. Leave **PrioritizeLightingQuality** on.

## 4. The light to obtain

{light}

{layer}

### Where the shadows must be

{shadows}

{exact}## 5. Compare and tune

Put `1-compare.png` beside the view: same framing, same side lit, same side dark. Then read the colour of the grey block on a screenshot (`Picture_light > Grey_test`, floating in the lower corner, its edge points at you) and change ONE value at a time:

| Face of the grey block | Must read about | Too dark | Too bright |
|---|---|---|---|
| Top | RGB {top} | Lighting.Brightness up by a quarter | down by a quarter |
| Left face | RGB {left} | {fixl} | the same, down |
| Right face | RGB {right} | {fixr} | the same, down |
| A place no lamp reaches | RGB {shade} | OutdoorAmbient a little lighter | a little darker |

Within 10 on each number is enough: the eye no longer sees it. Order: Brightness, then OutdoorAmbient, then the lamps, last the tint (`ColorShift_Top` colours the faces in the sun, `OutdoorAmbient` the ones in the shade). Then delete `Grey_test`.

## 6. When it looks wrong

| You see | Cause | Do |
|---|---|---|
| No shadow at all | graphics quality under 4, or GlobalShadows off | Studio Settings > Rendering > Quality Level 21, GlobalShadows on |
| Shadows in big squares | LightingStyle is not Realistic | step 3 |
| Lit from the wrong side | the view of the editor draws the lamps wrong, or the model was turned after the script | press Play and judge there; else run step 2 again, it follows the model |
| Dark paint turns blue | it mirrors the sky of the place | a neutral sky, or EnvironmentSpecularScale lower, 0 at the end |
| Metal looks like plastic or like coal | nothing to mirror | EnvironmentSpecularScale higher, 1 at most, and a sky in Lighting |
| Everything pale, washed out | Atmosphere, Bloom or ColorCorrection came back | off while comparing |
| Colours stronger than the picture, small hollows not dark | what lamps cannot do in Roblox | the exact light |
| A lamp lights your map too | the small lamps are for the show | in the game, delete `Picture_light`, keep the sun and the ambient |
| Slow on a phone | lamps with shadows | keep one at most, or none |

## 7. What Roblox cannot do

- One sun only, and its colour is not free: the tint goes in `ColorShift_Top`.
- Lamps reach 120 studs at most and fade in their own way: the strengths above are a start, the grey block decides.
- A player on low graphics sees fewer shadows, or none: the model must please in the right picture of `1-compare.png` too.
- No light bounces from one wall to the next as in the picture: deep corners may look a little different.

## 8. Put your own light back

```lua
{undo}
```

*The settings come from the Roblox documentation read on 2026-12-29. The two scripts were tried in Studio, in Play, on 2026-12-31, on three other models: the grey block came within 13 of its numbers with nothing changed by hand. The numbers of this light are computed from this picture: the grey block tells you.*
"""

def clear_parts(glb):
    """Parts of glass: {name: Transparency}, from the opacity of their material."""
    b = open(glb, "rb").read(); n = int.from_bytes(b[12:16], "little"); j = json.loads(b[20:20 + n]); D = {}
    for q in j["nodes"]:
        if "mesh" in q:
            a = min([j["materials"][p["material"]].get("pbrMetallicRoughness", {}).get("baseColorFactor", [1] * 4)[3] for p in j["meshes"][q["mesh"]]["primitives"] if "material" in p] or [1])
            if a < .99: D[q.get("name", "?")] = round(1 - a, 3)
    return D

def guide(s, scene, cam, glb):
    """LIGHT.md: everything an agent needs, with nothing to guess."""
    P = read(glb)[0]; k = lamps(scene, cam); L = k["L"]; R = np.array(cam["R"], float); v3 = lambda v: ", ".join(f"{x:.4f}" for x in v); rgb = lambda c: ", ".join(map(str, screen(np.asarray(c) / max(np.max(c), 1e-6)))); show = lambda c: "(" + ", ".join(map(str, screen(c))) + ")"
    box = [np.min([p["at"] - p["size"] / 2 for p in P], 0), np.max([p["at"] + p["size"] / 2 for p in P], 0)]; r, t = up_y(k["right"]), -up_y(k["look"]); w, h = cam["size"]; eye = np.array(cam["eye"], float)
    main = max((p for p in P if p["root"]), key=lambda p: p["tri"]); side = 1 if L and L[0][1] @ k["right"] >= 0 else -1
    q = np.array([[x, -z_, y] for x in (box[0][0], box[1][0]) for y in (box[0][1], box[1][1]) for z_ in (box[0][2], box[1][2])]); near_ = float(((q - eye) @ R[2]).min()) * .97; z = .11 * h * near_ / cam["focal_px"]; block = up_y(eye + near_ * (np.array([(w * (.5 + .4 * side) - cam["center"][0]) / cam["focal_px"], (h * .87 - cam["center"][1]) / cam["focal_px"], 1]) @ R))      # in a corner of the picture, on the side of the main light, in the air just before the model: always on the screen, never in its shadow
    row = lambda q, first: f"- **{'Main light, the sun' if first else 'Lamp ' + q[0]}**: from {where(q[1], k, FROM)}, {np.degrees(np.arcsin(np.clip(q[1][2], -1, 1))):.0f} degrees high, colour RGB ({rgb(q[2])})" + (f", edge of its shadows {'soft' if q[4] > .08 else 'hard'}" if first else f", {q[3] / max(L[0][3], 1e-6):.2f} times the main one")
    lines = [row(q, i == 0) for i, q in enumerate(L)] + [f"- **Light of everywhere** (sky): colour RGB ({rgb(k['sky'])}); a face it alone lights shows {show(k['shade'])} on a mid grey"]
    if not L: L = [["Sky", np.array([0, 0, 1.]), np.ones(3), .01, .3]]; lines = ["- The picture has no lamp with a direction: soft light from everywhere, no visible shadow. The sun is put overhead, very weak."]
    d, c, e = L[0][1:4]; el = np.degrees(np.arcsin(np.clip(d[2], -1, 1))); strong = [q for q in L[1:] if q[3] > .4 * e][:1]; ground = bool(scene.get("floor") or scene.get("backdrop"))
    shadows = [f"- On the ground, the shadow of the model goes **{where(d, k, TO)}**, and is about **{min(1 / max(np.tan(np.radians(el)), .02), 20):.1f} times as long as what casts it is high**. Its edge is {'soft, wider far from the foot' if L[0][4] > .08 else 'sharp'}." + ("" if ground else " The picture itself shows no ground: this is where it falls if you add one."), f"- On the model, the lit faces look at {where(d, k, FROM)}, the dark ones at {where(d * [-1, -1, 1], k, FROM)}. What sticks out (rim, strap, arm) throws its shadow {where(d, k, TO)} and {'mostly down' if el > 45 else 'far along the surface'}."] + [f"- A second, weaker shadow comes from lamp {q[0]}: it goes {where(q[1], k, TO)}." for q in strong] + ["- The shadow falls on another side: the model was turned, run step 2 again. Do not turn the sun by hand."]
    o = s.get("studio") or {}      # what was thought out for this very model, before its first mesh
    if o.get("light"): shadows = [f"- **Light for this model: {dict(lamps='the lamps', exact='the exact light', both='the lamps where it moves, the exact light where it stays still').get(o['light'], o['light'])}.** {o.get('why', '')}"] + [f"- Seen in the picture: {q}" for q in o.get("shadows", [])] + ([f"- Watch: {o['watch']}"] if o.get("watch") else []) + shadows
    near = lambda n: max(L, key=lambda q: max(0, n @ q[1]) * q[3]); fix = lambda n: "Lighting.Brightness up" if near(n) is L[0] else f"lamp {near(n)[0]}: Brightness up"; fl, fr = [(-k["look"] + a * k["right"]) / 2 ** .5 for a in (-1, 1)]
    lua = LUA
    for a, b in dict(clear="for name, t in pairs({" + q_ + "}) do local p = part[name]; if p then p.Transparency = t; p.CastShadow = false end end -- glass: light goes through, no shadow, or what stands inside goes black\n" if (q_ := ", ".join(f"[{json.dumps(n)}] = {v}" for n, v in clear_parts(glb).items())) else "", studs=s.get("studs") or "nil", main=json.dumps(main["name"]), parts="\n".join(f'\t[{json.dumps(p["name"])}] = {{{v3(p["at"])}}},' for p in P), sun=v3(up_y(d)), lamps="\n".join(f'\t{{name = {json.dumps(q[0])}, from = Vector3.new({v3(up_y(q[1]))}), color = Color3.fromRGB({rgb(q[2])}), share = {q[3] / max(e, 1e-6):.3f}, shadows = {"true" if q in strong else "false"}}},' for q in L[1:7]), eye=v3(up_y(eye)), right=v3(up_y(R[0])), up=v3(up_y(-R[1])), fov=f"{np.degrees(2 * np.arctan(h / 2 / cam['focal_px'])):.2f}", block=v3(block), side=v3((t + r) / 2 ** .5), size=f"{z:.4f}", power="0.3" if L[0][0] == "Sky" else f"{powers(k, L)[0]:.2f}", soft=f"{np.clip(L[0][4] / .3, .05, 1):.2f}", ambient=", ".join(map(str, screen(powers(k, L)[1]))), tint=", ".join(str(max(0, v - min(q))) for q in [screen(c / max(c.max(), 1e-6))] for v in q), mirror="0.3" if max(p["metal"] for p in P) > .4 else "0.2", count=len(P), other=", ".join(f"[{json.dumps(p['name'])}] = {json.dumps(other_side(p['name']))}, [{json.dumps(other_side(p['name']))}] = {json.dumps(p['name'])}" for p in P if other_side(p["name"]) != p["name"] and not (p["name"] > other_side(p["name"]) and any(q["name"] == other_side(p["name"]) for q in P)))).items(): lua = lua.replace(f"@{a}@", str(b))
    q = scene.get("glow"); lit_ = [p["name"] for p in P if q and p["name"].startswith(q["of"])]
    halo = "" if not lit_ else f"\n\n**The halo.** `{'`, `'.join(lit_)}` shines in the picture. The halo is NOT in the model, it is laid over the render. In Studio: Material = Neon on that part (or `EmissiveStrength` on its SurfaceAppearance), and on an Attachment in the middle of each light one BillboardGui, `LightInfluence = 0`, `AlwaysOnTop = false`, pushed towards the viewer with `StudsOffset`, holding one round soft picture tinted RGB ({rgb(q['color'])}), about {1 - np.interp(5, *zip(*q['fade'])):.0%} transparent right around the light and gone {next((x for x, v in q['fade'] if v < .02), q['fade'][-1][0]) / cam['focal_px'] * float(np.linalg.norm(eye - np.mean([[p['at'][0], -p['at'][2], p['at'][1]] for p in P if p['name'] in lit_], 0))):.2f} studs further (at the size of the file). Not Bloom: it would bloom your whole map."
    size = box[1] - box[0]; studs = s.get("studs"); facts = "\n".join([f"- `model.glb`: **{len(P)} parts, {sum(p['tri'] for p in P):,} triangles in all**, {max(p['tri'] for p in P):,} for the largest one (Roblox refuses a mesh over {LAW:,}).", f"- Size in the file: {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} (width, height, depth), one unit = one stud. " + (f"The script brings its longest side to {studs} studs." if studs else "Another size: write it in `STUDS`, first line of the script; a character is about 5 studs high."), f"- Each part has its own colour, normal, roughness and metalness pictures, {min(min(p['sides'], default=0) for p in P)} to {max(max(p['sides'], default=0) for p in P)} px." if any(p["sides"] for p in P) else "- Flat colours, no picture.", "- The parts: " + ", ".join(f"`{p['name']}`" for p in P) + ". Each one turns around its own joint, `MODIFY.md` says which."])
    f = os.path.join(os.path.dirname(os.path.abspath(glb)), "light", "masks.json"); J = json.load(open(f)) if os.path.isfile(f) else {}; F = sorted({q[k_] for q in J.values() for k_ in ("file", "colour") if k_ in q}); pale = [n for n, q in J.items() if "colour" in q]
    exact = EXACT.format(files=", ".join(f"`light/{v}`" for v in F), ids=", ".join(f"[{json.dumps(v)}] = 0" for v in F), n=len(J), rows="\n".join(f'\t[{json.dumps(k)}] = {{{json.dumps(q["file"])}, {q["strength"]}, Color3.fromRGB({", ".join(map(str, q["tint"]))}){", " + json.dumps(q["colour"]) if "colour" in q else ""}}},' for k, q in J.items()), shine=SHINE.format(who=", ".join(f"`{n}`" for n in pale), files=", ".join(f"`light/{v}`" for v in sorted({J[n]["colour"] for n in pale}))) if pale else "", back=", the first ColorMap back where it was replaced" if pale else "") if J else ""
    out = CARD.format(facts=facts, exact=exact, n=len(P), main=main["name"], lua=lua, light="\n".join(lines), layer=("The render beside the picture also has `light_layer`, a fine correction read from the picture, for what lamps alone cannot give. These lamps leave worn edges a little softer; the exact light below brings them back." if scene.get("light_layer") else "The render beside the picture uses these lamps and nothing else.") + halo, shadows="\n".join(shadows), top=show(k["top"]), left=show(k["left"]), right=show(k["right_"]), shade=show(k["shade"]), fixl=fix(fl), fixr=fix(fr), undo=UNDO); assert not re.search(r"@[a-z]+@", out); return out

def test():
    box = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]], float); flat = box[[[0, 1, 2], [0, 2, 3]]]; ring = lambda x: np.array([[.5, x, 0], [.5, x + .02, .01], [.5, x + .01, .03]]); lone = np.array([.5, .4, .01]); fan = np.array([[r[k], r[(k + 1) % 3], lone] for r in (ring(0), ring(.9)) for k in range(3)])
    tip = np.array([[np.array([math.cos(t), math.sin(t), 0]) * .004, np.array([math.cos(t + 1.6), math.sin(t + 1.6), 0]) * .004, [0, 0, .4]] for t in np.arange(4) * 1.6]); strip = np.array([[[0, 0, 0], [1, 0, 0], [1, .02, 0]], [[0, 0, 0], [1, .02, 0], [0, .02, 0]]], float)
    assert blades(np.concatenate([flat, fan]), 1) and not any(blades(t, 1) for t in (flat, tip, strip)), "a blade across the cabin is seen, an aerial and a thin strip are not"
    from tempfile import TemporaryDirectory
    def glb(path, parts, side=8, path_in="", extra=b""):
        buf, j = b"", dict(asset=dict(version="2.0", generator="t" + path_in), nodes=[], meshes=[], materials=[dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0), metallicFactor=0))], textures=[dict(source=0)], images=[], accessors=[], bufferViews=[])
        def put(raw): nonlocal buf; buf += b"\0" * (-len(buf) % 4); j["bufferViews"].append(dict(buffer=0, byteOffset=len(buf), byteLength=len(raw))); buf += raw; return len(j["bufferViews"]) - 1
        o = io.BytesIO(); Image.new("RGB", (side, side), (9, 9, 9)).save(o, "PNG"); j["images"].append(dict(bufferView=put(o.getvalue()), mimeType="image/png"))
        for name, n, at, uv in parts:
            V = np.array([[-.5, -.5, -.5], [.5, .5, .5], [.5, -.5, .5]], "<f4"); q = dict(attributes={}, material=0)
            for key, a, kind in (("POSITION", V, "VEC3"), ("TEXCOORD_0", np.array([[0, 0], [uv, 1], [1, 0]], "<f4"), "VEC2"), (None, np.tile(np.array([0, 1, 2], "<u4"), n)[:, None], "SCALAR")):
                j["accessors"].append(dict(bufferView=put(a.tobytes()), componentType=5125 if key is None else 5126, count=len(a), type=kind)); i = len(j["accessors"]) - 1
                if key: q["attributes"][key] = i
                else: q["indices"] = i
            j["meshes"].append(dict(name=name, primitives=[q])); j["nodes"].append(dict(name=name, mesh=len(j["meshes"]) - 1, translation=at))
        buf += extra; h = json.dumps(j).encode(); h += b" " * (-len(h) % 4); open(path, "wb").write(b"glTF" + bytes(8) + len(h).to_bytes(4, "little") + b"JSON" + h + len(buf).to_bytes(4, "little") + b"BIN\0" + buf)
    with TemporaryDirectory() as t:
        f = t + "/m.glb"; good = [("Body", 900, [0, 1, 0], 1), ("Arm", 300, [2, 1, 0], 1), ("Hat", 50, [0, 3, 1], 1)]; glb(f, good); b, n, P = check(f); assert not b and P[1]["tri"] == 300 and np.allclose(P[1]["at"], [2, 1, 0]) and np.allclose(P[1]["size"], 1), (b, P)
        # a check that never refuses checks nothing: one copy broken in each way
        for broken, word in (((lambda: glb(f, [("Body", 20000, [0, 0, 0], 1)])), "Body has 20,000"), ((lambda: glb(f, [("Body", 11000, [0, 0, 0], 1), ("Arm", 9000, [1, 0, 0], 1)])), "20,000 triangles in all"), ((lambda: glb(f, good + [("Hat", 5, [0, 0, 0], 1)])), "same name"), ((lambda: glb(f, [("Body", 9, [0, 0, 0], 3)])), "leaves the 0 to 1"), ((lambda: glb(f, good, side=2100)), "picture of 2100"), ((lambda: glb(f, good, path_in=" C:\\Users\\someone\\a.blend")), "a folder"), ((lambda: glb(f, good, extra=bytes(20_000_000))), "file of 20 MB")): broken(); b = check(f)[0]; assert any(word in x for x in b), (word, b)
        two = [("Body", 11000, [0, 0, 0], 1), ("Arm", 9000, [1, 0, 0], 1)]; glb(f, two); Image.new("RGB", (4, 4)).save(t + "/both.png"); why = ["the links of the chain turn square", "both.png"]; assert not check(f, dict(over_20000=why), t)[0] and check(f, dict(over_20000=[why[0], "no.png"]), t)[0] and check(f, dict(over_20000=["", "both.png"]), t)[0] and check(f, dict(over_20000=True), t)[0]; glb(f, [("Body", 25000, [0, 0, 0], 1), ("Arm", 9, [1, 0, 0], 1)]); assert len(check(f, dict(over_20000=why), t)[0]) == 1
        ok = {q: "none seen" for q in CONTENT}; assert not content(dict(content=ok)) and len(content({})) == len(CONTENT) and not content(dict(content={**ok, "blood": ["red stain on the blade", "yes, a horror game"], "hate": "removed: flag on the arm"}))
        for q, v in (("blood", "a little"), ("blood", ["stain"]), ("blood", ["stain", ""]), ("hate", ["flag", "yes I am sure"]), ("words", "removed:")): assert len(content(dict(content={**ok, q: v}))) == 1, (q, v)
        glb(f, good); cam = dict(R=[[1, 0, 0], [0, 0, -1], [0, 1, 0]], eye=[0, -20, 1.5], focal_px=900, center=[300, 300], size=[600, 600]); m = guide(dict(), dict(sun=dict(azimuth=90, elevation=30, strength=3, angle=.01), sky=[.2, .2, .3], lights=[dict(name="Back", type="SUN", at=[0, 5, 5], energy=2)]), cam, f)
        for w in ("from the right, 30 degrees", "sharp", "behind the subject, 45", "**to the left**", "1.7 times", "3 of 3 parts", "second, weaker shadow comes from lamp Back: it goes towards you.", "0.8660, 0.5000, -0.0000", '["Arm"] = {2.0000, 1.0000, 0.0000}', "2 * math.deg"): assert w in m, w
        m = guide(dict(), dict(sky=[1, 1, 1], glow=dict(of="Hat", color=[1, .4, 0], fade=[[0, 1], [5, .7], [50, 0]])), cam, f); assert "**The halo.** `Hat`" in m and "30% transparent" in m and "The halo" not in guide(dict(), dict(sky=[1, 1, 1]), cam, f)
        w = dict(sun=dict(azimuth=90, elevation=30, strength=3), sky=[.2, .2, .2], lights=[dict(name="Back", type="SUN", at=[0, 5, 5], energy=1)]); k = lamps(w, cam); P, A = powers(k, k["L"])      # the light it asks for gives back the grey it promises
        for n, c in ((np.array([0, 0, 1.]), k["top"]), ((-k["look"] + k["right"]) / 2 ** .5, k["right_"])): assert abs(np.interp(.48 * P * sum(max(0, n @ q[1]) * q[3] for q in k["L"]) / k["L"][0][3] + A.mean(), UNDER, SEEN) - np.mean(screen(c))) < 12, (P, A)
        assert "no lamp with a direction" in guide(dict(studs=9), dict(sky=[1, 1, 1]), cam, f) and abs(lamps(dict(lights=[dict(at=[0, 0, 2], energy=np.pi * 4)]), cam)["L"][0][3] - 1) < 1e-9
    print("roblox.py OK")

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: test(); sys.exit()
    f = os.path.abspath(a[0]); home = os.path.dirname(f); s = json.load(open(f, encoding="utf8")) if f.endswith(".json") else {}; glb = os.path.join(home, s["export"]["file"]) if s else f; bad, note, _ = check(glb, s, home); [print("ROBLOX", x) for x in note]; [print(" -", x) for x in bad]
    if s: q = lambda k: json.load(open(os.path.join(home, s[k]), encoding="utf8")); o = os.path.join(os.path.dirname(glb), "LIGHT.md"); open(o, "w", encoding="utf8", newline="\n").write(guide(s, q("scene"), q("camera"), glb)); print("GUIDE", o)
    sys.exit(2 if bad else 0)
