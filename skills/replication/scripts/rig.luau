-- %TITLE%: the rig, in Studio. Made by rig.py, see RIG.md.
-- 1. Import rigged.glb (Rig Type: Custom, Keep Zero Influence Bones: on) or parts.glb (No Rig, Merge Meshes: off).
-- 2. Select the model in the Explorer. 3. Paste this whole file in the Command Bar, press Enter.
-- It adds joints, limits and a ModuleScript named Rig inside the model. It touches nothing else. Undo takes it back.
local JOINTS = {
%JOINTS%
}
local PARTS = {
%PARTS%
}
local ROOT = "%ROOT%"
local model = game:GetService("Selection"):Get()[1]
assert(model and model:IsA("Model"), "Select the imported model first")
local function v3(t) return Vector3.new(t[1], t[2], t[3]) end

-- what is in the model
local bone, part, bones = {}, {}, 0
for _, d in ipairs(model:GetDescendants()) do
	if d:IsA("Bone") then bone[d.Name] = d; bones = bones + 1
	elseif d:IsA("BasePart") then part[(string.gsub(d.Name, "_Geo$", ""))] = d end
end
local skinned = bones > 0
for name, p in pairs(PARTS) do      -- a part that only shines has no picture: the import drops its colour and leaves it grey
	local me = part[name]
	if me and p.glow and me:IsA("MeshPart") and me.TextureID == "" and not me:FindFirstChildWhichIsA("SurfaceAppearance") then me.Material = Enum.Material.Neon; me.Color = Color3.new(p.glow[1], p.glow[2], p.glow[3]) end
end

-- where each bone rests, whatever holds it
local function rest(b)
	local up = b.Parent
	if up:IsA("Bone") then return rest(up) * b.CFrame end
	return up.CFrame * b.CFrame
end

-- how the file was turned and sized by the import: three points far from each other
local file, world, names = {}, {}, {}
if skinned then
	for _, j in ipairs(JOINTS) do if bone[j.name] then file[j.name] = v3(j.at); world[j.name] = rest(bone[j.name]).Position; table.insert(names, j.name) end end
else
	for name, p in pairs(PARTS) do if part[name] then file[name] = v3(p.middle); world[name] = part[name].Position; table.insert(names, name) end end
	table.sort(names)
end
local a, b, c, far, wide = names[1], nil, nil, 0, 0
for i, n in ipairs(names) do for k = i + 1, #names do local d = (file[n] - file[names[k]]).Magnitude; if d > far then a, b, far = n, names[k], d end end end
if b then for _, n in ipairs(names) do local h = (file[n] - file[a]):Cross(file[b] - file[a]).Magnitude; if h > wide then c, wide = n, h end end end
local turn, scale = CFrame.new(), 1
if b then scale = (world[b] - world[a]).Magnitude / far end
if c and wide > .001 * far * far then
	local function frame(p, q, r) local x = (q - p).Unit; local z = x:Cross(r - p).Unit; return CFrame.fromMatrix(Vector3.new(0, 0, 0), x, z:Cross(x), z) end
	turn = frame(world[a], world[b], world[c]) * frame(file[a], file[b], file[c]):Inverse()
else warn("Rig: too few points to know how the model was turned by the import. Import it without any rotation") end
assert(a, "Rig: no part and no bone of this file in the selected model")
local function place(t) return world[a] + turn * ((v3(t) - file[a]) * scale) end

-- the joints
local made, missing = 0, {}
if not skinned then
	for _, j in ipairs(JOINTS) do
		if j.empty then      -- a joint with no part of its own: a small part nobody sees
			local p = model:FindFirstChild(j.name) or Instance.new("Part")
			p.Name = j.name; p.Size = Vector3.new(.2, .2, .2); p.Transparency = 1; p.CanCollide = false; p.CanQuery = false; p.CanTouch = false; p.Massless = true
			p.CFrame = CFrame.new(place(j.at)) * turn; p.Parent = model; part[j.name] = p; p.Anchored = false
			for _, d in ipairs(p:GetChildren()) do if d.Name == "RigJoint" then d:Destroy() end end
		end
	end
	for _, j in ipairs(JOINTS) do
		if j.root then      -- the whole model moves from here: a small part nobody sees, the only one that is anchored
			local p = model:FindFirstChild(j.on) or Instance.new("Part")
			p.Name = j.on; p.Size = Vector3.new(.2, .2, .2); p.Transparency = 1; p.CanCollide = false; p.CanQuery = false; p.CanTouch = false; p.Massless = true
			p.CFrame = CFrame.new(place(j.at)) * turn; p.Parent = model; part[j.on] = p; p.Anchored = true
		end
	end
	local mine = {}
	for _, p in pairs(part) do mine[p] = true end
	for _, d in ipairs(model:GetDescendants()) do      -- LIGHT.md welds every part to the main one: a joint under a weld cannot move
		if d:IsA("WeldConstraint") and mine[d.Part0] and mine[d.Part1] then d:Destroy() end
	end
	for name, p in pairs(PARTS) do
		local me, on = part[name], part[p.on]
		if me then
			for _, d in ipairs(me:GetChildren()) do if d.Name == "RigJoint" or d.Name == "RigWeld" then d:Destroy() end end
			if name ~= p.on and on and p.still then
				local w = Instance.new("WeldConstraint"); w.Name = "RigWeld"; w.Part0 = on; w.Part1 = me; w.Parent = me
			end
			if on or name == ROOT then me.Anchored = name == ROOT and not part.RigRoot end
		else table.insert(missing, name) end
	end
	model.PrimaryPart = part.RigRoot or part[ROOT]
end
for _, j in ipairs(JOINTS) do
	local joint, local_
	if skinned then
		joint = bone[j.name]
		if joint then local_ = rest(joint) end
	elseif j.part and part[j.part] and (j.root or j.part ~= ROOT) and part[j.on] then
		local p0, p1 = part[j.on], part[j.part]
		local_ = CFrame.new(place(j.at)) * (p1.CFrame - p1.CFrame.Position)
		joint = Instance.new("Motor6D"); joint.Name = "RigJoint"; joint.Part0 = p0; joint.Part1 = p1
		joint.C0 = p0.CFrame:Inverse() * local_; joint.C1 = p1.CFrame:Inverse() * local_; joint.Parent = p1
	end
	if joint then
		local order = {}
		for _, d in ipairs(j.dofs) do
			table.insert(order, d.name)
			joint:SetAttribute(d.name .. "_axis", local_:VectorToObjectSpace(turn * v3(d.axis)) * (d.slide and scale or 1))
			joint:SetAttribute(d.name .. "_range", NumberRange.new(d.min, d.max))
		end
		joint:SetAttribute("Joint", j.name); joint:SetAttribute("Order", table.concat(order, ",")); made = made + 1
	elseif skinned then table.insert(missing, j.name) end
end
if not model:FindFirstChildWhichIsA("Humanoid") then
	local control = model:FindFirstChildWhichIsA("AnimationController") or Instance.new("AnimationController")
	control.Parent = model
	if not control:FindFirstChildWhichIsA("Animator") then Instance.new("Animator").Parent = control end
end

model:SetAttribute("RigTurn", turn); model:SetAttribute("RigScale", scale)
for _, j in ipairs(JOINTS) do      -- the rest frame of each joint, seen from the file: Rig.check reads an animation with it
	local d = skinned and bone[j.name] or (j.part and part[j.part])
	if d then d:SetAttribute("RigFrame", turn:Inverse() * (skinned and rest(d) - rest(d).Position or d.CFrame - d.CFrame.Position)) end
end

-- the module: Rig.pose(model, {Barrel = -6}) in degrees, slides in the units of the file
local old = model:FindFirstChild("Rig")
if old and old:IsA("ModuleScript") then old:Destroy() end
local module = Instance.new("ModuleScript"); module.Name = "Rig"
module.Source = [==[
-- %TITLE%. Rig.pose(model, {%EXAMPLE%}): degrees; slides in the units of the file. What is not named goes back to rest.
-- Every value is held inside the range of the real joint. Transform is not replicated: call it on each client.
-- An animation that plays writes over it: then call it in RunService.PreSimulation.
local Rig = {}
local BONES      -- further down
function Rig.joints(model)
	local list = {}
	for _, d in ipairs(model:GetDescendants()) do
		if d:GetAttribute("Joint") then list[d:GetAttribute("Joint")] = d end
	end
	return list
end
function Rig.pose(model, want, joints)      -- joints: Rig.joints(model), kept by the caller who poses at every frame
	for name, joint in pairs(joints or Rig.joints(model)) do
		local ask, move, first = want[name], CFrame.new(), true
		for way in string.gmatch(joint:GetAttribute("Order"), "[^,]+") do
			local q = 0
			if type(ask) == "table" then q = ask[way] or 0 elseif first and ask then q = ask end
			first = false
			local range, axis = joint:GetAttribute(way .. "_range"), joint:GetAttribute(way .. "_axis")
			if way == "spin" then q = q % 360 else q = math.clamp(q, range.Min, range.Max) end
			if string.sub(way, 1, 6) == "slide_" then move = move * CFrame.new(axis * q)
			elseif q ~= 0 then move = move * CFrame.fromAxisAngle(axis.Unit, math.rad(q)) end
		end
		joint.Transform = move
	end
end
-- what goes into what. BONES in the order of the tree; BODIES = the real faces that can meet, in the space of the file
BONES = {
%BONES%
}
local BODIES = {
%BODIES%
}
local PAIRS = {%PAIRS%}      -- {body, body, how long a cut must be to count, how wide}
local CREASE = {%CREASE%}      -- round each joint, the fold that folds on itself
local PUSH = %PUSH%      -- pushed apart by this much they are free: it only rubs
local UNIT = %UNIT%      -- the points above are whole numbers of this
for _, b in ipairs(BODIES) do
	local p, f = {}, {}
	for v in string.gmatch(b.points, "%S+") do table.insert(p, tonumber(v) * UNIT) end
	for v in string.gmatch(b.faces, "%S+") do table.insert(f, tonumber(v) * 3 + 1) end
	b.p, b.f = p, {}
	for i = 1, #f, 3 do table.insert(b.f, {f[i], f[i + 1], f[i + 2]}) end
end
-- the room each face takes: {corner, corner, corner, least x y z, most x y z}; only the faces inside lo, hi
local function rooms(p, faces, lo, hi)
	local r, l, h = {}, {math.huge, math.huge, math.huge}, {-math.huge, -math.huge, -math.huge}
	for _, f in ipairs(faces) do
		local a, b, c, q, out = f[1], f[2], f[3], {f[1], f[2], f[3]}, false
		for i = 0, 2 do
			local x, y, z = p[a + i], p[b + i], p[c + i]
			local s, m = math.min(x, y, z), math.max(x, y, z)
			q[4 + i], q[7 + i] = s, m
			if lo and (m < lo[i + 1] or s > hi[i + 1]) then out = true break end
		end
		if not out then
			table.insert(r, q)
			for i = 1, 3 do l[i] = math.min(l[i], q[3 + i]); h[i] = math.max(h[i], q[6 + i]) end
		end
	end
	return r, l, h
end
for _, b in ipairs(BODIES) do b.rooms, b.lo, b.hi = rooms(b.p, b.f) end
-- the points where the edges of the face f go through the face g
local function through(p, f, q, g, out)
	local x0, y0, z0 = q[g[1]], q[g[1] + 1], q[g[1] + 2]
	local ux, uy, uz, vx, vy, vz = q[g[2]] - x0, q[g[2] + 1] - y0, q[g[2] + 2] - z0, q[g[3]] - x0, q[g[3] + 1] - y0, q[g[3] + 2] - z0
	local nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
	local a, b, c = f[1], f[2], f[3]
	local d1 = (p[a] - x0) * nx + (p[a + 1] - y0) * ny + (p[a + 2] - z0) * nz
	local d2 = (p[b] - x0) * nx + (p[b + 1] - y0) * ny + (p[b + 2] - z0) * nz
	local d3 = (p[c] - x0) * nx + (p[c + 1] - y0) * ny + (p[c + 2] - z0) * nz
	if (d1 >= 0 and d2 >= 0 and d3 >= 0) or (d1 <= 0 and d2 <= 0 and d3 <= 0) then return end
	local uu, uv, vv = ux * ux + uy * uy + uz * uz, ux * vx + uy * vy + uz * vz, vx * vx + vy * vy + vz * vz
	local det = math.max(uu * vv - uv * uv, 1e-30)
	local function edge(i, k, d, e)
		if d * e >= 0 then return end
		local s = d / (d - e)
		local x, y, z = p[i] + (p[k] - p[i]) * s, p[i + 1] + (p[k + 1] - p[i + 1]) * s, p[i + 2] + (p[k + 2] - p[i + 2]) * s
		local wx, wy, wz = x - x0, y - y0, z - z0
		local wu, wv = wx * ux + wy * uy + wz * uz, wx * vx + wy * vy + wz * vz
		local m, n = (vv * wu - uv * wv) / det, (uu * wv - uv * wu) / det
		if m > -1e-6 and n > -1e-6 and m + n < 1 + 1e-6 then table.insert(out, Vector3.new(x, y, z)) end
	end
	edge(a, b, d1, d2); edge(b, c, d2, d3); edge(c, a, d3, d1)
end
-- how long and how wide the cut is, and the way across it
local function size(p)
	if #p < 3 then return 0, 0, Vector3.new(0, 0, 0) end
	local none, mid = Vector3.new(0, 0, 0), Vector3.new(0, 0, 0)
	for _, v in ipairs(p) do mid = mid + v end
	mid = mid * (1 / #p)
	local a, best = p[1], -1
	for _, v in ipairs(p) do local d = (v - mid).Magnitude; if d > best then a, best = v, d end end
	local u, long = none, 0
	for _, v in ipairs(p) do local d = (v - a).Magnitude; if d > long then u, long = v - a, d end end
	if long < 1e-6 then return 0, 0, none end
	u = u.Unit
	local w, wide = none, 0
	for _, v in ipairs(p) do local r = (v - a) - u * (v - a):Dot(u); local d = r.Magnitude; if d > wide then w, wide = r, d end end
	if wide < 1e-6 then return long, 0, none end
	w = w.Unit
	local s, m = math.huge, -math.huge
	for _, v in ipairs(p) do local d = (v - a):Dot(w); s, m = math.min(s, d), math.max(m, d) end
	return long, m - s, u:Cross(w)
end
-- where two bodies cut each other, seen from the first one; by: with the second pushed that way
local function cross(A, B, at, by)
	local move = at[A.bone]:Inverse() * at[B.bone]
	local x, y, z, a1, a2, a3, b1, b2, b3, c1, c2, c3 = move:GetComponents()
	local q, s, out = {}, B.p, {}
	x, y, z = x + by.X, y + by.Y, z + by.Z
	for i = 1, #s, 3 do
		local u, v, w = s[i], s[i + 1], s[i + 2]
		q[i], q[i + 1], q[i + 2] = x + a1 * u + a2 * v + a3 * w, y + b1 * u + b2 * v + b3 * w, z + c1 * u + c2 * v + c3 * w
	end
	local theirs, lo, hi = rooms(q, B.f, A.lo, A.hi)
	if #theirs == 0 then return out end
	table.sort(theirs, function(f, g) return f[4] < g[4] end)
	for _, f in ipairs(A.rooms) do
		if f[4] <= hi[1] and f[7] >= lo[1] and f[5] <= hi[2] and f[8] >= lo[2] and f[6] <= hi[3] and f[9] >= lo[3] then
			for _, g in ipairs(theirs) do
				if g[4] > f[7] then break end
				if g[7] >= f[4] and g[5] <= f[8] and g[8] >= f[5] and g[6] <= f[9] and g[9] >= f[6] then through(A.p, f, q, g, out); through(q, g, A.p, f, out) end
			end
		end
	end
	for _, w in ipairs({{A.bone, B.bone}, {B.bone, A.bone}}) do
		local b = BONES[w[1]]
		if b.up == w[2] then
			local c, keep = at[A.bone]:Inverse() * (at[w[2]] * Vector3.new(b.at[1], b.at[2], b.at[3])), {}
			for _, v in ipairs(out) do if (v - c).Magnitude > CREASE[w[1]] then table.insert(keep, v) end end
			out = keep
		end
	end
	return out
end
local function solve(want)      -- where each bone goes, in the space of the file; want: angles by name, or a CFrame by name
	local at = {}
	for i, b in ipairs(BONES) do
		local ask, move, first = want[b.name], CFrame.new(), true
		if typeof(ask) == "CFrame" then move = ask
		else
			for _, w in ipairs(b.ways) do
				local q = 0
				if type(ask) == "table" then q = ask[w.name] or 0 elseif first and ask then q = ask end
				first = false
				if w.name == "spin" then q = q % 360 else q = math.clamp(q, w.min, w.max) end
				local axis = Vector3.new(w.axis[1], w.axis[2], w.axis[3])
				if w.slide then move = move * CFrame.new(axis * q) elseif q ~= 0 then move = move * CFrame.fromAxisAngle(axis.Unit, math.rad(q)) end
			end
		end
		local p = Vector3.new(b.at[1], b.at[2], b.at[3])
		local here = CFrame.new(p) * move * CFrame.new(p * -1)
		at[i] = b.up > 0 and at[b.up] * here or here
	end
	return at
end
local function touching(want, one)      -- {["Axe / Skull"] = length of the cut}: empty when nothing goes through anything. one: stop at the first
	local at, found, none = solve(want), {}, Vector3.new(0, 0, 0)
	for _, p in ipairs(PAIRS) do
		local A, B = BODIES[p[1]], BODIES[p[2]]
		local long, wide, way = size(cross(A, B, at, none))
		if long > p[3] and wide > p[4] and size(cross(A, B, at, way * PUSH)) > 2 * PUSH and size(cross(A, B, at, way * -PUSH)) > 2 * PUSH then
			local name = A.name .. " / " .. B.name
			found[name] = math.max(found[name] or 0, long)
			if one then break end
		end
	end
	return found
end
Rig.touching = touching
local function full(want)      -- every joint as a table of its ways
	local r = {}
	for _, b in ipairs(BONES) do
		r[b.name] = {}
		for i, w in ipairs(b.ways) do local a = want[b.name]; r[b.name][w.name] = type(a) == "table" and (a[w.name] or 0) or (i == 1 and type(a) == "number" and a or 0) end
	end
	return r
end
-- the pose nearest to the one asked where nothing goes through anything: the arm stops before the blade enters the head.
-- from: the pose of the instant before (default: at rest). Rig.pose(model, Rig.safe(want, before))
-- A free pose costs one test, a blocked one about a hundred: call it when a pose is chosen, never at every frame
function Rig.safe(want, from)
	if next(touching(want, true)) == nil then return want end
	local a, b = full(from or {}), full(want)
	if next(touching(a, true)) ~= nil then a = full({}) end
	local now = full(a)
	for _, step in ipairs({1, .5, .25, .125, .0625, .03125}) do      -- all together as far as it goes, then each joint alone: a blocked arm does not stop the legs
		for _, bone in ipairs(BONES) do
			local old, new, go = now[bone.name], {}, false
			for way, q in pairs(old) do local d = b[bone.name][way] - q; local m = (b[bone.name][way] - a[bone.name][way]) * step; new[way] = math.abs(m) < math.abs(d) and q + m or b[bone.name][way]; go = go or math.abs(d) > 1e-6 end
			if go then now[bone.name] = new; if next(touching(now, true)) ~= nil then now[bone.name] = old end end
		end
	end
	return now
end
-- an animation of the Animation Editor (a KeyframeSequence): prints every moment where something goes through something
function Rig.check(model, sequence, step)
	local turn, scale, frame, owner = model:GetAttribute("RigTurn"), model:GetAttribute("RigScale"), {}, {}
	for name, joint in pairs(Rig.joints(model)) do
		local held = joint:IsA("Motor6D") and joint.Part1 or joint
		frame[name] = held:GetAttribute("RigFrame"); owner[held.Name] = name
	end
	local keys = {}
	for _, k in ipairs(sequence:GetChildren()) do
		if k:IsA("Keyframe") then
			local set = {}
			for _, p in ipairs(k:GetDescendants()) do if p:IsA("Pose") and owner[p.Name] then set[owner[p.Name]] = p.CFrame end end
			table.insert(keys, {k.Time, set})
		end
	end
	table.sort(keys, function(x, y) return x[1] < y[1] end)
	local bad, last = {}, keys[#keys] and keys[#keys][1] or 0
	for n = 0, math.floor(last / (step or .05) + .5) do
		local t, want = n * (step or .05), {}
		for name, f in pairs(frame) do
			local x, y
			for _, k in ipairs(keys) do if k[2][name] then if k[1] <= t + 1e-6 then x = k else y = y or k end end end
			local c = x and y and x[2][name]:Lerp(y[2][name], (t - x[1]) / (y[1] - x[1])) or (x or y) and (x or y)[2][name]
			if c then local m = f * c * f:Inverse(); want[name] = m - m.Position + m.Position / scale end
		end
		for what, deep in pairs(touching(want)) do bad[what] = bad[what] or {t, t, deep}; bad[what][2] = t; bad[what][3] = math.max(bad[what][3], deep) end
	end
	for what, b in pairs(bad) do warn(string.format("%s: through each other from %.2f s to %.2f s", what, b[1], b[2])) end
	if next(bad) == nil then print("Rig: nothing goes through anything in this animation") end
	return bad
end
-- the animations of motion.py: numbers in a ModuleScript, nothing to send to Roblox
local ready = setmetatable({}, {__mode = "k"})
function Rig.at(anim, time)      -- the pose of an animation at a moment, as Rig.pose wants it
	local t = ready[anim]
	if not t then
		t = {}
		for key, text in pairs(anim.tracks) do
			local name, way = string.match(key, "^(.*)%.([^%.]+)$")
			local k = {name = name, way = way, t = {}, v = {}, i = 1}
			for x, y in string.gmatch(text, "(%S+) (%S+)") do table.insert(k.t, tonumber(x) / 60); table.insert(k.v, tonumber(y)) end
			table.insert(t, k)
		end
		ready[anim] = t
	end
	local want = {}
	for _, k in ipairs(t) do
		local i, n = k.i, #k.t
		if k.t[i] > time then i = 1 end
		while i < n - 1 and k.t[i + 1] <= time do i = i + 1 end
		k.i = i
		local v = k.v[i]
		if n > 1 then v = v + (k.v[i + 1] - v) * math.clamp((time - k.t[i]) / (k.t[i + 1] - k.t[i]), 0, 1) end
		want[k.name] = want[k.name] or {}
		want[k.name][k.way] = v
	end
	return want
end
local playing = setmetatable({}, {__mode = "k"})
function Rig.stop(model)
	local p = playing[model]
	if p then p.link:Disconnect(); playing[model] = nil end
end
-- Rig.play(model, require(model.Fire), {speed = 1, fade = .12, mark = function(name) end, start = function(marks, speed) end, done = function() end}), from a LocalScript
-- One animation at a time: the next one starts from the pose of the one before. mark is called at each moment named in the animation: the sound, the smoke, the damage
function Rig.play(model, anim, how)
	how = how or {}
	local old, joints = playing[model] and playing[model].pose, Rig.joints(model)
	Rig.stop(model)
	local p = {time = 0, name = anim.name}
	local fade, speed = how.fade or .12, how.speed or 1
	local shown = 0
	playing[model] = p
	if how.start then how.start(anim.marks, speed) end      -- effects that begin before their mark
	p.link = game:GetService("RunService").PreSimulation:Connect(function(dt)
		if not model.Parent then Rig.stop(model) return end
		local before = shown == 0 and -1 or p.time
		p.time = shown == 0 and 0 or p.time + dt * speed
		shown = shown + dt
		local over = p.time >= anim.seconds
		local due = {}
		for name, at in pairs(anim.marks) do
			if how.mark and ((at > before and at <= p.time) or (over and anim.loop and at + anim.seconds <= p.time)) then table.insert(due, name) end
		end
		if over then p.time = anim.loop and p.time % anim.seconds or anim.seconds end
		local want = Rig.at(anim, p.time)
		if old and shown < fade then      -- from the pose of the animation before, joint by joint
			local a = shown / fade
			for _, b in ipairs(BONES) do
				for _, w in ipairs(b.ways) do
					local x, y = old[b.name] and old[b.name][w.name] or 0, want[b.name] and want[b.name][w.name] or 0
					if w.name == "spin" then x = y + (x - y + 180) % 360 - 180 end
					want[b.name] = want[b.name] or {}
					want[b.name][w.name] = x + (y - x) * a
				end
			end
		end
		p.pose = want
		Rig.pose(model, want, joints)
		for _, name in ipairs(due) do task.spawn(how.mark, name) end      -- once the body is there: what leaves the hand leaves from the hand of now
		if over and not anim.loop then
			p.link:Disconnect()
			if how.done then task.spawn(how.done) end
		end
	end)
	return p
end
-- where to hang an effect: the CFrame and the parent of an Attachment, at a point of the file, its top turned to `to`. It follows the joint
function Rig.point(model, name, at, to)
	local joint = assert(Rig.joints(model)[name], "Rig: no joint " .. tostring(name))
	local held = joint:IsA("Motor6D") and joint.Part1 or joint
	local frame, scale, b = held:GetAttribute("RigFrame"):Inverse(), model:GetAttribute("RigScale"), nil
	for _, q in ipairs(BONES) do if q.name == name then b = q end end
	local from = joint:IsA("Motor6D") and joint.C1.Position or Vector3.new(0, 0, 0)
	local up = (frame * Vector3.new(to[1], to[2], to[3])).Unit
	local x = up:Cross(math.abs(up.Y) < .9 and Vector3.new(0, 1, 0) or Vector3.new(1, 0, 0)).Unit
	return CFrame.fromMatrix(from + frame * (Vector3.new(at[1] - b.at[1], at[2] - b.at[2], at[3] - b.at[3]) * scale), x, up, x:Cross(up)), held
end
-- a direction of the file, in the world, as the model stands now
function Rig.way(model, v)
	local _, joint = next(Rig.joints(model))
	local held = joint:IsA("Motor6D") and joint.Part1 or joint
	local now, top = held.CFrame, held
	if joint:IsA("Bone") then while top.Parent:IsA("Bone") do top = top.Parent; now = top.CFrame * now end now = top.Parent.CFrame * now
	elseif model.PrimaryPart then now = model.PrimaryPart.CFrame * held:GetAttribute("RigFrame") end      -- the part that never moves by itself
	local turn = (now - now.Position) * held:GetAttribute("RigFrame"):Inverse()
	return turn * Vector3.new(v[1], v[2], v[3])
end
-- the same animation as a KeyframeSequence, to retouch it in the Animation Editor or to send it to Roblox yourself. In Studio, from the Command Bar
function Rig.sequence(model, anim, rate)
	local s = Instance.new("KeyframeSequence")
	s.Name = anim.name; s.Loop = anim.loop
	local joints, n = Rig.joints(model), math.floor(anim.seconds * (rate or 30) + .5)
	local top = not (joints.Root or select(2, next(joints))):IsA("Bone") and model.PrimaryPart      -- parts: the poses go from part to part; bones: from bone to bone
	for i = 0, n do
		local k, pose, first = Instance.new("Keyframe"), {}, nil
		k.Time = anim.seconds * i / n; k.Parent = s
		if top then first = Instance.new("Pose"); first.Name = top.Name; first.Weight = 0; first.Parent = k end
		Rig.pose(model, Rig.at(anim, i == n and anim.loop and 0 or k.Time), joints)
		for _, b in ipairs(BONES) do
			local j, q = joints[b.name], pose[b.up] or first
			if j or not top then
				q = Instance.new("Pose"); q.Name = top and j.Part1.Name or b.name
				q.CFrame = j and j.Transform or CFrame.new(); q.Weight = j and 1 or 0
				q.Parent = pose[b.up] or first or k
			end
			table.insert(pose, q)
		end
		for name, at in pairs(anim.marks) do
			if math.floor(at / anim.seconds * n + .5) == i then local m = Instance.new("KeyframeMarker"); m.Name = name; m.Parent = k end
		end
	end
	Rig.pose(model, {}, joints)
	s.Parent = model
	return s
end
-- every joint from one end to the other, one after the other: look at it in Play, from a LocalScript
function Rig.try(model, seconds)
	seconds = seconds or 1.5
	for name, joint in pairs(Rig.joints(model)) do
		for way in string.gmatch(joint:GetAttribute("Order"), "[^,]+") do
			local range, t = joint:GetAttribute(way .. "_range"), 0
			print(name, way, range)
			while t < seconds do
				t = t + task.wait()
				local x = t / seconds
				local q = x < .5 and range.Max * math.sin(x * 2 * math.pi) or range.Min * -math.sin(x * 2 * math.pi)
				Rig.pose(model, {[name] = {[way] = way == "spin" and x * 360 or q}})
			end
		end
	end
	Rig.pose(model, {})
end
return Rig
]==]
module.Parent = model
print(string.format("Rig: %d joints ready in %s (%s)", made, model.Name, skinned and "bones" or "Motor6D"))
if #missing > 0 then warn("Rig: not found in this model: " .. table.concat(missing, ", ")) end
