-- %NAME%: %WHAT%
-- 1. The model must already have its rig (Rig.luau) and the movement %ANIM%. 2. Upload the pictures of this folder (Asset Manager, Import) and write their numbers in SHEETS.
-- 3. Select the model in the Explorer. 4. Paste this whole file in the Command Bar, press Enter. It adds one ModuleScript, %NAME%, inside the model.
-- Then, from a LocalScript:
--   local fx = require(model["%NAME%"]).new(model)
--   require(model.Rig).play(model, require(model["%ANIM%"]), {mark = fx.mark, start = fx.start})
local SHEETS = {      -- the numbers of the uploaded pictures: smoke = "rbxassetid://123"
%SHEETS%
}
local model = game:GetService("Selection"):Get()[1]
assert(model and model:FindFirstChild("Rig"), "Select the model that has its Rig first")
for name, id in pairs(SHEETS) do if id == "" then warn("%NAME%: no number for the picture " .. name .. ", its particles will be plain sparkles") end end
local list = {}
for name, id in pairs(SHEETS) do table.insert(list, string.format("\t[%q] = %q,", name, id)) end
table.sort(list)
local old = model:FindFirstChild("%NAME%")
if old and old:IsA("ModuleScript") then old:Destroy() end
local module = Instance.new("ModuleScript"); module.Name = "%NAME%"
module.Source = [==[
-- %NAME%: %WHAT%
local SHEETS = {
]==] .. table.concat(list, "\n") .. [==[

}
local LAYERS = {      -- lengths in the units of the file, times in seconds; on: the joint it hangs on; size, clear, colour: along the life of a particle
%LAYERS%
}
local LIGHTS = {
%LIGHTS%
}
local Fx = {}
local function range(v, k) return NumberRange.new(v[1] * (k or 1), v[2] * (k or 1)) end
local function numbers(v, k)
	local s = {}
	for _, p in ipairs(v) do table.insert(s, NumberSequenceKeypoint.new(p[1], p[2] * (k or 1))) end
	return NumberSequence.new(s)
end
local function colours(v)
	local s = {}
	for _, p in ipairs(v) do table.insert(s, ColorSequenceKeypoint.new(p[1], Color3.fromHex(p[2]))) end
	return ColorSequence.new(s)
end
local GRID = {[2] = Enum.ParticleFlipbookLayout.Grid2x2, [4] = Enum.ParticleFlipbookLayout.Grid4x4, [8] = Enum.ParticleFlipbookLayout.Grid8x8}
-- Fx.new(model): hangs everything on the model, at rest. Call it before the movement starts. It gives back mark, start and stop
function Fx.new(model)
	local Rig = require(model:WaitForChild("Rig"))
	local scale, made, waiting, flying = model:GetAttribute("RigScale") or 1, {}, {}, {}
	local function point(l)
		local a = Instance.new("Attachment")
		a.Name = "Fx"
		a.CFrame, a.Parent = Rig.point(model, l.on, l.at, l.to or {0, 1, 0})
		table.insert(made, a)
		if not l.fly then return a end
		local p = Instance.new("Part")      -- what leaves the model hangs on an unseen part that flies alone
		p.Name = "Fx"; p.Size = Vector3.new(.1, .1, .1); p.Transparency = 1; p.Anchored = true
		p.CanCollide = false; p.CanTouch = false; p.CanQuery = false; p.CastShadow = false
		p.Parent = workspace
		table.insert(made, p); flying[l] = {from = a, part = p}
		return p
	end
	local alive = true
	local function launch(l)
		local f = flying[l]
		if not f then return end
		local h, a = f.from.Parent, f.from.CFrame
		local start = ((h:IsA("Bone") and h.TransformedWorldCFrame or h.CFrame) * a).Position
		local way, up = Rig.way(model, l.fly.to).Unit * (l.fly.speed * scale), Rig.way(model, l.to or l.fly.to).Unit
		local x = up:Cross(math.abs(up.Y) < .9 and Vector3.new(0, 1, 0) or Vector3.new(1, 0, 0)).Unit
		local clock, link = os.clock(), nil
		f.part.CFrame = CFrame.fromMatrix(start, x, up, x:Cross(up))
		link = game:GetService("RunService").Heartbeat:Connect(function()
			local t = os.clock() - clock
			if alive then f.part.CFrame = CFrame.fromMatrix(start + way * math.min(t, l.fly.seconds), x, up, x:Cross(up)) end
			if t >= l.fly.seconds or not alive then link:Disconnect() end
		end)
	end
	local emitters, lamps = {}, {}
	for i, l in ipairs(LAYERS) do
		local e = Instance.new("ParticleEmitter")
		e.Name = l.name; e.Enabled = false; e.Rate = 0
		if SHEETS[l.sheet] ~= "" then e.Texture = SHEETS[l.sheet] end
		if l.cells > 1 then
			e.FlipbookLayout = GRID[l.cells]
			if l.still then e.FlipbookMode = Enum.ParticleFlipbookMode.Loop; e.FlipbookFramerate = NumberRange.new(0); e.FlipbookStartRandom = true
			else e.FlipbookMode = Enum.ParticleFlipbookMode.OneShot; e.FlipbookBlendFrames = true end
		end
		e.Lifetime = range(l.life); e.Speed = range(l.speed, scale); e.Drag = l.drag
		e.Acceleration = Rig.way(model, l.pull) * scale
		e.SpreadAngle = Vector2.new(l.spread[1], l.spread[2])
		e.Size = numbers(l.size, scale); e.Transparency = numbers(l.clear); e.Color = colours(l.colour)
		e.Rotation = range(l.turn); e.RotSpeed = range(l.spin)
		e.LightEmission = l.add; e.LightInfluence = l.lit; e.Brightness = l.bright; e.ZOffset = l.front * scale; e.LockedToPart = l.locked
		if l.along then e.Orientation = Enum.ParticleOrientation.VelocityParallel end
		e.EmissionDirection = Enum.NormalId.Top
		e.Parent = point(l)
		emitters[i] = e
	end
	for i, l in ipairs(LIGHTS) do
		local p = Instance.new("PointLight")
		p.Color = Color3.fromHex(l.colour); p.Range = math.min(60, l.range * scale); p.Brightness = 0; p.Shadows = false; p.Enabled = false
		p.Parent = point(l)
		lamps[i] = p
	end
	local function later(t, f) if t <= 0 then f() else task.delay(t, function() if alive then f() end end) end end
	local function burst(l, e)      -- all at once, or one after the other during l.during
		if l.during <= 0 then e:Emit(l.count) return end
		local spot, home = e.Parent, e.Parent.CFrame
		local n, from, link = 0, os.clock(), nil
		link = game:GetService("RunService").Heartbeat:Connect(function()
			local want = alive and math.min(l.count, math.floor((os.clock() - from) / l.during * l.count + .5)) or n
			if want > n then
				if l.ball then      -- born anywhere in a ball or an oval; gather: all around, thrown towards the middle
					local r = Vector3.new(math.random() - .5, math.random() - .5, math.random() - .5).Unit
					if l.gather then
						local x = r:Cross(math.abs(r.Y) < .9 and Vector3.new(0, 1, 0) or Vector3.new(1, 0, 0)).Unit
						spot.CFrame = home * CFrame.fromMatrix(r * (l.ball[1] * scale), x, r * -1, x:Cross(r * -1))
					else
						local k = scale * math.random() ^ (1 / 3)
						spot.CFrame = home + spot.Parent:GetAttribute("RigFrame"):Inverse() * Vector3.new(r.X * l.ball[1] * k, r.Y * l.ball[2] * k, r.Z * l.ball[3] * k)
					end
				end
				e:Emit(want - n); n = want
			end
			if n >= l.count or not alive then link:Disconnect() end
		end)
	end
	local function flash(l, p)
		local from, last, link = os.clock(), l.bright[#l.bright][1], nil
		p.Enabled = true
		link = game:GetService("RunService").Heartbeat:Connect(function()
			local t = os.clock() - from
			if t >= last or not alive then p.Enabled = false; link:Disconnect() return end
			for i = 1, #l.bright - 1 do
				local a, b = l.bright[i], l.bright[i + 1]
				if t >= a[1] and t < b[1] then p.Brightness = a[2] + (b[2] - a[2]) * (t - a[1]) / (b[1] - a[1]) end
			end
		end)
	end
	local self = {emitters = emitters, lights = lamps}
	-- what comes before its mark must be started with the movement: Rig.play calls it with the marks of the animation
	function self.start(marks, speed)
		for i, l in ipairs(LAYERS) do
			if l.delay < 0 and marks[l.mark] then waiting[i] = true; later((marks[l.mark] + l.delay) / (speed or 1), function() burst(l, emitters[i]) end) end
		end
	end
	function self.mark(name)
		for l in pairs(flying) do if l.mark == name then launch(l) end end
		for i, l in ipairs(LAYERS) do if l.mark == name and not waiting[i] then later(l.delay, function() burst(l, emitters[i]) end) end end
		for i, l in ipairs(LIGHTS) do if l.mark == name then later(l.delay, function() flash(l, lamps[i]) end) end end
	end
	function self.stop() alive = false; for _, a in ipairs(made) do a:Destroy() end end
	return self
end
return Fx
]==]
module.Parent = model
print("%NAME% is in " .. model.Name)
