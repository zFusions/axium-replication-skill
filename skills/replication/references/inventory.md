# Inventory: what is really in the picture

Do this before any mesh. It takes one careful look and saves whole rebuilds.

0. **Whose picture is it?** Name the main subject and its box. Then `"left_out"` in `state.json`: everything else, one short text each (`"cup behind, 20,400,80,470"`). Test for a doubtful thing: would it follow the subject if it walked away? Weapon in hand, halo, chain: yes, part of it. Cup behind, cone beside, second character: no. White mask of the left out things (`others.png`, grown by 3 px): `light_match.py --ignore` and every comparison use it. What the left out things hide of the subject is deduced, `seen: false`.

1. `trace.py grid` on crops of 60 to 130 px, the coordinates are written on them. Small or pixelated picture: on the [enlarged](enlarge.md) one. Go through them from top to bottom. The whole picture at normal size hides sunk parts, thin rims and closed eyes.
2. The 15 main parts by hand, one line each; `kit.py state model.py state.json` adds the others once built. In `state.json`: `part`, `box` in reference pixels, `material`, `relief`, `attached_to`, `seen` (true, or false for a deduced part), `object` when its name in Blender differs from the part. Then `"groups"`: the 5 to 22 pieces that a person would move, open, animate or swap, see [in pieces](editable.md). A mark that never moves alone (engraving, painted line, rivet): `"one_piece"` with the piece that carries it. A piece of its own that never turns (roof, window, grille): `"fixed": "why"`.
   For chains, bars, trims and teeth add the measured width in pixels to the `part` or `material` text: it is the first thing the person sees when it is wrong.
3. `relief` uses one of these words, then says how: **sunk** (rim, wall, floor), **raised**, **flat**, **rounded**, **through** (background visible).
4. Answer the four questions people notice first when they are wrong: `eyes`, `glow`, `ground shadow`, `openings`. A part name, or `none seen`.
5. Read the list the other way: for each part you plan to model, point at its pixels. No pixels and no hidden-side reason: remove it.

## Sunk or raised

- Find the light side from a simple rounded part. A raised part is bright towards the light and dark away from it. A sunk part is the reverse: its wall near the light is dark, the far wall is bright.
- Cut a brightness profile across the part. A dark dip on both sides of the core means walls, so it is sunk. A flat plate shows none.
- Still unsure: build both versions of that part only, render both from the solved camera, keep the one whose pair matches.
- [Depth Anything](../scripts/depth.py), run on this computer, helps to order large parts (belly in front of belt). It is wrong on thin or shiny parts. It is a hint, never a proof.
- A sunk ornament needs four rings: outer rim, inner rim, wall going down, floor. The floor must start under the inner rim, or a dark line appears around it.

## Order in depth

Where two outlines meet in a T, the continuous line belongs to the part in front. Note who covers whom at each crossing: arm and shoulder plate, belly and belt, front and back cloth. A part pushed too far forward hides the sun from its neighbours, which then look wrongly dark: fix the depth, not the colour.

## Left and right

**Those of the PICTURE while building**, in every name: `Hand_R` is the hand at the right of the picture, even if it is the left hand of the character. Roblox counts the other way: `"swap_sides": true` in `rig.json` turns every name round in the rigged files, never by hand. Say it once at the delivery.

Mirror only after measuring both sides. Hands, weapon, cloth and light often differ. In perspective, the two sides of a symmetric model do not land on mirrored pixels: mirror in 3D, never in the picture.
