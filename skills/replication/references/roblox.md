# Roblox: the rules every model of this skill obeys

Facts read on 2026-12-29 in the Roblox documentation: [meshes](https://create.roblox.com/docs/art/modeling/specifications), [textures](https://create.roblox.com/docs/art/modeling/texture-specifications), [Importer](https://create.roblox.com/docs/studio/importer), [upload by API](https://create.roblox.com/docs/cloud/guides/usage-assets), [community standards](https://en.help.roblox.com/hc/en-us/articles/203313410), [content maturity](https://create.roblox.com/docs/production/promotion/content-maturity). They change: read the page again when a value refuses. `roblox.py` checks the file itself, `gate.py` asks it again, nothing waives it.

## 1. The law of 20,000 triangles

| | Triangles | Whose rule |
|---|---|---|
| The whole model, all parts added | **under 20,000** | this skill, for the phone of the player |
| One part, when the whole really must be over | **under 20,000, never an exception** | Roblox refuses the mesh |

Going over in all is a last resort, in this order:

1. Build it light, with the list below. Most models fit: a cannon with two chains, four wheels and 60 bolts holds in 19,678.
2. Something is lost **at normal size**, picture against picture? Search the Internet for how others make that very shape light (alpha card, normal map, fewer rings).
3. Still lost: cut where the real object comes apart, never in slices, each part under 20,000. Write `"over_20000": ["what is lost", "both.png"]`. Studio puts the parts back in place alone, the script of `LIGHT.md` welds them.
4. Say the sum. Cutting passes the door of Roblox, it does not make the model lighter: a phone draws all of it, and each part is one more thing to draw.

**Where triangles hide**, from what saves the most:

- Circles by habit (44 sides everywhere). `DETAIL.update(off=.8)` in `model.py`: the flat sides stay within 0.8 pixel of the curve, small things get 5 sides, large ones 25 to 30. One number for the whole model, then more for what the eye goes to: `turned(..., off=.4)`.
- Rings of a profile that move nothing: `rings=1.2` drops those within 1.2 pixel. A groove under 2 pixels is a dark line in the texture, not a shape.
- Three segments on each rounded edge: one is enough under 5 pixels, the light stays round by its normals. `DETAIL.update(bevel=5)`.
- Wire, chain, rope: 5 sides, 10 to 12 rings per link.
- **Shares to start from**, measured on accepted models: flat-faced character 9,400 in all (head and crown 1,550, trunk 800, each wing 820, chains 2,500, weapon 620, hand 180, forearm or shin 75 to 130); soft toy knight 19,000 (visor 3,100, helmet and chin guard 4,100, cape 2,400, head 1,300, trunk 1,100, belt 480, glove or boot 260 to 280); cannon 19,700 (barrel 3,400, each chain 1,700, cheek 540, wheel 320, ball 500); car 19,800 (body skin 9,000, each seen wheel 1,600, hidden one 1,000, headlamp 600). What the eye goes to takes a third.
- Read `COST` after each build: the sixteen dearest blocks. A block that costs 10 % of the model and covers 1 % of the picture is wrong.
- Fifty copies of it in the game? Ask for a second version for far away: one mesh under 2,000 triangles, windows and gaps painted on. Only when the person needs it.
- Too heavy at the end: build the part again, simpler. Crushing it (`budget.py`) is for large smooth panels only: it crumples spokes and thin rims.

## 2. What can get an upload removed, or the account punished

Asked **before the first mesh**: `"content"` in `state.json`, one answer per line, gate `mesh`. Look at the whole picture enlarged, clothes and signs included. Nothing seen: write it, do not bother the person.

| Seen on the picture | What Roblox says | Do |
|---|---|---|
| Realistic gore, torn body, death shown in detail | forbidden | not built. Offer it clean, or cartoon |
| Blood | realistic or a lot of it can be removed **whatever the age label of the game**; a little, not realistic: allowed with a label | warn, ask "are you sure?", offer without. Rust is brown and orange, never red splashes: it must not pass for blood |
| Nudity, sexual pose or shape | forbidden | not built |
| Symbol of hate or terror, real tragedy, politician, party | forbidden | not built |
| Drugs, tobacco, vape | forbidden | not built |
| Alcohol, gambling the player plays | adults only, or forbidden | warn, ask |
| Modern firearm that looks real | tolerated as an item inside a game, the text is not clear; never as an avatar item | warn, ask where it will be used |
| Brand, logo, film or game character, face of a real person, model somebody sells | removed on request of the owner, the account can be punished | warn, ask if they own the rights, offer without the logo. **Looks like the work of a studio, no name on it** (advertising board, pack sheet): one sentence, "this looks like somebody's pack, do you have the right to use it?", their answer in `"owned"`, and go on meanwhile. No real name in the parts, the files or the textures. Taking the badge off is not enough: a maker can own the shape too |
| Swear word, web address, phone number, QR code | forbidden on an image | leave it out, say so |

How to ask, in the language of the person, once, everything in one message: *"This picture shows blood on the blade. Roblox can remove a model for it, even in a game for adults, and punish the account. Are you sure you want it? I can do the same blade clean."* The age label belongs to the GAME, it does not protect the upload. How long a ban lasts is not written: do not invent it.

## 3. Pictures of the textures

- **No light and no shadow in them**, not even a light one "to help". A painted shadow stays put when the object turns or the sun moves, and it doubles the real one. The documentation asks for the same. Only exception, never by default, when the person asks for it: a hollow the lamps cannot darken (crack, joint), 20 to 50 % at most.
- Size: 256 px for about 5 x 5 studs, 512 for 10 x 10, 1,024 for 20 x 20. The skill gives 2 points of texture to each pixel of the picture on what is seen: 2,048 on the one or two large parts, 1,024 or less elsewhere, never over. Roblox says up to 4,096 ([specifications](https://create.roblox.com/docs/art/modeling/texture-specifications)), but a phone receives smaller ones.
- One upload takes 20 MB. `lift.py slim` packs without loss, then halves what has the most points per pixel seen, hidden sides first, until all fit in 16.
- One material and ONE unfolding per part, inside the 0 to 1 square. Two materials make two MeshParts. A picture repeated outside the square is baked first.
- Colour, normal (OpenGL), roughness, metalness, and a mask for what glows. Nothing else exists there: no clear coat, no real glass, no slot for hollows. Say it before, not after.
- Two parts exactly alike share one mesh and its pictures, and are drawn together: in Studio, copy the part, do not import it twice.

## 4. The light, and the file for the agent

The whole method, from the first look to the measure in Studio: [the light, copied in Studio](studio-light.md). Here, only what the files hold.

The model has no shadow, so under the default light of a place it looks different, and the person thinks the model is wrong. `--final` writes **`LIGHT.md`**: they give it with `model.glb` to their agent and say "import this and set the light". It holds the import settings, one script (finds the parts, welds them, understands how the model was turned, looks for the sun, places the lamps and the view), a second script for the EXACT light of the picture (grey pictures made by `roblox_light.py`, put in the emissive mask: every small shadow is there, but frozen: showcase, menu, icon, statue), where each shadow must fall, the colours to read on a grey block, what to do when it looks wrong, and how to undo. Send it with the boards.

- `LightingStyle` = Realistic is set **by hand**: the documentation says a script may not. `ShadowSoftness` only acts there. `Technology` is dead.
- One sun, no colour of its own: the tint goes in `ColorShift_Top`. `OutdoorAmbient` is never darker than `Ambient`: `Ambient` at 0 first.
- A pale shine over a strong colour (yellow plastic): the lamps make one, which moves, only where the part is smooth; the emissive mask cannot, Roblox multiplies it by the colour; the frozen display takes `light/<material>_colour.png`, never the model that moves.
- Lamps reach 120 studs at most; one or two with shadows on a phone.
- Metal needs a sky and `EnvironmentSpecularScale` about 0.3. At 1, dark iron turns blue under the default sky.
- The answer of Roblox to light is a curve: a weak light comes out darker than it should. `powers` in `roblox.py` holds the curve, read on a grey block. Never one fixed `Brightness` for every picture.
- The exact light needs `TonemapperPreset = Retro` (its script sets it): the default curve crushes the dark tones, 52 became 35 on the chest, and the person said "too dark". With Retro the answer follows the formula. Not for the lamps: they draw no small hollow, Retro makes the dark parts pale.
- A small lamp stands at 3.7 times the size of the model: nearer, it makes a spot on the front and leaves the sides black.
- The view of the editor lights small lamps from the wrong side: judge in Play.
- `LIGHT.md` welds the parts, `Rig.luau` takes these welds away: either order works. Both know that the rigged files turn left and right round.
- Low graphics draw few shadows or none: the model must please without any.
- **Tried in Studio on 2026-12-31**, in Play, on a drill, a chest and a megaphone: both lights and the solid rig. Not tried: the Import 3D window itself, `rigged.glb` with its bones, a phone. For a new model, say what you tried, with the agreement of the person.

## 5. Other destinations

| Destination | Triangles | Also |
|---|---|---|
| [Rigid](https://create.roblox.com/docs/avatar/rigid-accessories/specifications) or [layered](https://create.roblox.com/docs/avatar/layered-accessories/specifications) avatar accessory | one mesh, 4,000 | attachment, size, cages; no violent, political or religious item |
| [Avatar body](https://create.roblox.com/docs/avatar/character-bodies/specifications) | head 4,000, torso 1,750, each arm and leg 1,248 | named groups, rig, cages, validation |

**An object held in the hand** (tool, weapon, torch). Decided before the rig, said in `"use"`:

- Size: `"studs"` in `state.json`, longest side in the game; `LIGHT.md` applies it. A character is about 5 studs high: a drill left at its 9 is a car in its hand. Start at 1.5 to 2 for a hand tool, 4 to 5 for a long weapon, and say the size taken.
- Grip: the middle of the fist on the handle, read with `kit.py pixel`, where the thing points, where its top is. These three go in the message.
- In the game it is a [Tool](https://create.roblox.com/docs/players/tools): one part named exactly `Handle`, a direct child, the others welded to it, nothing anchored; `Tool.Grip` (a CFrame) sets place and direction in the hand, by trial. This skill does not make it: say so.

## 6. Before saying it is ready

1. Reopen the file. `python scripts/roblox.py state.json`: zero problem, read the last line aloud (parts, triangles, MB).
2. `python scripts/verify.py game.blend qa --game --strict --textured --max-tris 20000 --glb game.glb` when a report on normals, scale, axes and overlapping faces is needed.
3. Never publish, upload or import without permission. With it: a separate empty place, `LIGHT.md` from top to bottom, one capture beside `1-compare.png`, on a phone size too.
4. No Studio: say "never tried in Studio" in the message, not only in a file.
