-- %NAME%: %WHAT%
-- 1. The model must already have its rig (Rig.luau). 2. Select it in the Explorer. 3. Paste this whole file in the Command Bar, press Enter.
-- It adds one ModuleScript, %NAME%, inside the model. Then, from a LocalScript: require(model.Rig).play(model, require(model["%NAME%"]))
-- To publish it as a real animation: require(model.Rig).sequence(model, require(model["%NAME%"])), then right click on what appears, Save to Roblox.
local model = game:GetService("Selection"):Get()[1]
assert(model and model:FindFirstChild("Rig"), "Select the model that has its Rig first")
local old = model:FindFirstChild("%NAME%")
if old and old:IsA("ModuleScript") then old:Destroy() end
local module = Instance.new("ModuleScript"); module.Name = "%NAME%"
module.Source = [==[
-- %NAME%: %WHAT%
return {
	name = "%NAME%", seconds = %SECONDS%, loop = %LOOP%,
	speed = %SPEED%,      -- how fast the model must go forward, in units of its file per second, for its feet to stay where they land
	marks = {%MARKS%},
	tracks = {      -- picture (60 a second), value, picture, value...: straight between them
%TRACKS%
	},
}
]==]
module.Parent = model
print("%NAME% is in " .. model.Name)
