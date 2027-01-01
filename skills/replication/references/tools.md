# Tools: which one, in which order

To look up, not to read from end to end. Commands start from the `scripts` folder. `B` is Blender in background mode: `blender -b file.blend --python-exit-code 1 -P`. The first lines of each script are its manual; with no argument most run their self-test. Exit code 2 means "look", not "crash". **`round.py` runs 7b, 7c, 13b, 14 (and 8, 16, 16b, 17 with `--final`) in one turn, with one sheet to look at.** Call the tools one by one only for a doubt.

## The normal order

| # | Step | Tool | Gives | If it fails |
|---|---|---|---|---|
| 00 | Start the clock | `round.py state.json --start picture.png` | copied picture, `state.json`, verdict on its size | none, always first |
| 00b | Which route, which tools? | `route.py picture.png`, run by `--start` | plain or grain, path, tools found here, `first_look.png` | answer the four questions of [route](route.md) with your eyes |
| 0 | `--start` said ENLARGE | `upscale.py picture.png big.png --parts state.json` | enlarged picture and doubt map, [how to use it](enlarge.md) | the person enlarges it |
| 1 | Look | `trace.py grid picture.png big.png x0,y0,x1,y1 zone.png 20`; not enlarged: the picture twice | inventory in `state.json`, corners in pixels; picture twice and zone under 130 px: original beside its enlarging, alone | crop smaller |
| 2 | Real colours | `tone_check.py picture.png picture.png skin,x0,y0,x1,y1 ...` on flat areas | first palette, median of each box | sample away from edges and glow |
| 3 | Camera | floor: `camera.py points.json camera.json`; object with edges: `fit.py fit.json new camera.json out.json`; character: `camera.py` with `"pairs"` and one level ring | `camera.json` and its proof | more points near and far, `crop`, `level`, `fov_vertical` |
| 4 | Permission to build | `gate.py state.json mesh` | open or the missing list | do the step it names |
| 5 | Who is in front? | `route.py depth picture.png state.json depth.png`; against a render: `depth.py` | order of the large parts, 5 seconds | a hint: ignore it on thin parts |
| 6 | Depth of a symmetric subject | `PAIRS` in model.py, `kit.py axis` | plane, error of each pair | read again the pairs over 2 px |
| 6a | Blocks, then parts | model.py with `kit.py`, `fit.py` for regular shapes | your one source file | hardest part first |
| 6b | Look and measure before Blender | `kit.py preview model.py ids_render.png --ids ids.png`, `edges.py picture.png ids_render.png ids.png edges.json` | front, side and back in seconds, `DEPTH` against the plan, `BAD EDGES`, `SAW TEETH` | correct the numbers, not the picture; thickness now or never: [thickness](thickness.md) |
| 6b2 | Dark areas, exact gaps | `pairs.py reference.png render.png --ruler x0,y0,x1,y1 out.png` | both pictures lifted, with a grid | read the two outlines as numbers, correct the table |
| any time | Look at zones enlarged | `pairs.py reference.png render.png --look sheet.png x0,y0,x1,y1 ... gain=1.6` | reference and render, all zones on one sheet, dark opened up | never write a crop script; reference twice to read it alone |
| 6b3 | Small corners, joints | `kit.py preview model.py out.png box 9 --lines`; `kit.py sides model.py out.png Part` | model edges over the enlarged picture; four large views of a part; add `alone` to see it without what covers it: the head under the helmet | a corner without its line: read it on both sides, `pair()`; a plate that stops in the air: carry it on |
| 6c | Build | `B kit.py -- build model.py out` | glb, blend, plain atlas, joints | `GAP`: push the part in, or `peg=True` |
| 7 | Sun and hidden depth | `masks.py`, `kit.py geo` (or `B shadow.py`), then `shadow.py` | sun, red and blue ground | move or add the part, not the sun |
| 7b | Pixels off, part by part | `B scene.py` with `ids=`, then `edges.py` | the move, scale and turn to write in the script | `left` still large: retrace the part |
| 7c | In pieces? | `B parts.py model.glb parts.json` ; `B scene.py ... pieces=out/pieces groups=state.json`, then `python explode.py out/pieces out/2-parts.png --state state.json` | faults of joints, `FLOATS` when a root is narrower than a quarter of its part; the real pieces, in the light of the render | PROOF 99 % or more, 5 to 22 pieces: [editable](editable.md) |
| 7d | What does the person receive? | `B scene.py ... show=out/show front=[0,-1,0]`, then `python present.py state.json out/show out/render.png out` | the boards, same frame every time | look at each at full size before sending |
| 7e | And behind? | `B turn.py -- model.glb round/n/turn camera=camera.json`, then `python turn.py round/n/turn round/n/turn.png --glb model.glb --state state.json` | `roots.png`, each part with what holds it; eight views, BACK n % of the detail of the front, DEPTH, and `turn_vs.png` for each side the person shows | 65 or more, then look: [back](back.md) |
| 8 | Clay from four sides | written by the first `round.py --build`; again: `B scene.py -- out/model.glb camera.json scene.json x.png clay=clay` | joints and thickness | back to question 4 or 7 of [thinking](thinking.md) |
| 9 | Light | `B light.py`, then `light.py --apply scene.json` | lights written in the scene | read `worst`: colour or depth fault |
| 9b | Studio lamps, shiny parts | `B highlight.py`, `light.py --view`, `material_fit.py` | place of the lamps, colour curve, metal and roughness | [realistic](realistic.md) |
| 9c | One rich part: wheel, lamp, grille | `B fit_look.py lit scene -- part.py image out.json` | sizes and materials read by rendering that small zone | `grid=` to try all combinations when it is stuck |
| 9d | Shiny paint, last of all | `B reflect.py fit`, then `apply` | tint and lean of the normals, no vertex moved; small zone left over: a second pass with `local=1` | never to hide a wrong shape |
| 10 | Permission to paint | `gate.py state.json color` | | |
| 11 | Unwrap and base colour | done by `kit.py build`; a mesh from elsewhere: `uv_check.py` | one atlas without holes | [textures](textures.md) |
| 12 | Light that lamps do not give, skipped when the reference has one flat colour per face | `round.py state.json --layer` (runs `face_paint.py`, then `exact.py` on each pixel) | `out/light.npz`, read by the scene only; the model stays clean; `WRONG COLOUR` where light cannot explain the picture | wrong tone everywhere: back to 9. `WRONG COLOUR`: correct the shape or `COLORS`, light never hides it |
| 12b | Another colour, whatever the path | `RECOLOUR` in `model.py`, `round.py --build` | new colour, same grain, rust and light | the name is not a matter of its own: the message says what to do |
| 10b | Is the fine grain still there? | `lift.py all` prints `GRAIN`; again: `python lift.py grain lift camera.json reference.png render.png` | .6 and .5 at least (P18), .75 to aim at | table of [realistic](realistic.md) |
| 12c | Another shape, flat colours | `B repaint.py` | same shade, new shape | never step 12 again. Textured model: nothing, the picture follows the part |
| 13 | Glow | `glow_fit.py` for a halo, traced ribbons and cards for the rest | its own file | see [glow](attached-effects.md) |
| 13b | Same light? | `light_match.py --shadow --ignore` | blue darker, red lighter, ground shadow, highlights | [camera and light](camera-light.md), parts 5 and 6 |
| 14 | Compare | `two_way.py --parts state.json --previous`, open its `gaps.png`, then `pairs.py` | list and enlarged pairs | fix the list in one go |
| 14c | Colour of each material | `tint.py`, also in `round.py` | the value to write | same gain everywhere: it is the light |
| 14a | Every wrong colour | `patches.py reference render mask out.png` | numbered list and map | light faces too dark: turn them towards the sun |
| 14b | Small rich parts | `trace.py trio` on face, jewels, chains, hands | reference, enlarged, render | retrace that part |
| 15 | Audit | two sub-agents, [audit](audit.md) | reports | |
| 16 | Export and reopen | glTF export, `B rig_check.py` or `verify.py` | tested file | fix the source, export again |
| 15z | Does Roblox take it, and how does the light go in? | `python roblox.py state.json` (each round does it) | no problem, no `BLADE`, whole model under 20,000, `LIGHT.md` written | read `COST` of the build, `DETAIL` in `model.py`; pictures too heavy: `python lift.py slim lift` |
| 15x | Same light in Studio? | `python studio_check.py state.json shot.png exact` or `lamps` | dark, middle, light tones, `same light` | [Studio](studio-light.md), `studio/exact.png`: white is wrong |
| 15y | The exact light, in Roblox | `roblox_light.py`, run by `--final` | `out/light/`: grey pictures, strength and tint of each part, `<material>_colour.png` where a pale shine lies over a strong colour, `preview.png`; the script is in `LIGHT.md` | frozen light: showcase, menu, statue; a character that walks keeps the lamps, and its shine is the one the lamps make |
| 16a | A large smooth panel still too heavy | `B budget.py` | same reflections | raise `total`, or give a part its own number with `at=Body:16500,Glass:3000`: triangles go to what shines and curves |
| 16b | Easy to change | `edit_card.py`, `scene.py save=` | `MODIFY.md`, lit scene | [editable](editable.md) |
| 17 | Final proof | `B scene.py` on the exported file, with `mask=`, 14 again, `gate.py state.json final` | what you may show | |
| 17b | Can it move like the real one? | `python rig.py out/model.glb rig.json out --fast`, then without `--fast` | `poses.png`, `revealed.png`, then `4-rig.png`, `rig.mp4`, `rigged.glb`, `Rig.luau` | wrong shape: `model.py`; wrong place or range: `rig.json`, [the rig](rig.md) |
| 18 | Hand it over | `python round.py state.json --deliver folder` | zip to import, scenes, sources; `private.py` empties the paths of this computer in the `.blend` files and looks inside everything, one left refuses | run `--final` first |

Steps 6 to 9 turn in a loop until the clay and the shadow agree. Steps 12 to 14 turn in a loop until nothing new is visible.

## Shape helpers, by kind of form

| Form | Helper |
|---|---|
| Eye, brow, badge, trim lying on a surface; bow, flag; ball, gem, braid lobe | `kit.py`: `surface` + `pad` `band`; `ribbon`; `bead` |
| Smooth body cut into panels: car, helmet, phone, plane | `panels.py`: `sheet`, `line`, `panel`, `hit`, [realistic](realistic.md) |
| Traced facets, horn, limb, lock of hair, chain, wheel, loft, box, cut, bevel | `kit.py`: `solid` `tube` `lock` `link` `turned` `loft` `box`, `cuts=`, `bevel=` |
| Post, ring, box, roof, wheel, blade | `fit.py`: a few unknowns, corners from the picture; `"rings"` a row of rings on one axis, `"roll"` only when the picture is really tilted |
| Board, strap, plate with an outline | `kit.py`: `prism(outline, by, mat, ends)`; `facing(x, y, "y", value)`: the point seen at that pixel on a plane at a known distance |
| Barrel, column, plank face to read | `unroll.py round` or `plane`: laid flat with a ruler, for reading only |
| Lid, step, box: a face with bends | `unroll.py ... fold`: all its panels on one flat sheet, then `Fold` and `stamp` of `kit.py`: [shapes](shapes.md) |
| The same rivet, rose, corner several times | `unroll.py ... --same`: one clean picture out of all the copies, and the true centre of each |
| Are the rings of a turned part at their place? | `unroll.py ... round ... --against render.png`: each ring of the picture beside ours, shift in pixels, what to move |
| Rod, hook, handle, ring, chain, rivet, spring, phone cord | `kit.py`: `wire` `trace_wire` `hoop` `stud` `coil`, example in `evals/cannon/model.py` |
| Old wood, cast iron, rust, cracks, wear | `lift.py all` (it draws the plain base sheets by itself): the texture of the picture without its light, [realistic](realistic.md) |
| Shadow on the model at the wrong place | `lamp.py`, after `lift.py all state.json build unwrap`: place of a lamp from the edges of the shadows |
| Head, hood, torso, vase standing on its foot; cape, page; collar, belt, cuff; visor, plate lying on a body | `kit.py`: `rev`; `sheet`; `loop`; `laid` |
| Brim, crown, jar, belt seen as an oval, whatever its tilt | `kit.py`: `rim` gives centre, axis, radius; `traced` finds on your own curved shape the points that fall on each pixel |
| Seat, dashboard, steering wheel, door panel, engine | `evals/car/sources/inside.py`, [the inside](inside.md) |
| Emblem, plate, relief, horn, wing, cloth, gem | [shapes](shapes.md) |
| Mouth, teeth, hand, paw, claw | `mouth.py`, `hand.py`, laid in the model with `given()`, [creatures](creatures.md) |
| Cloth, strap, cuff around a body | `wrap.py`, with `given()` |
| Glass one sees through, very dark metal | [glass](glass.md), scripts of `evals/lantern/sources/` |
| Faceted stone, crystal | `facets.py` |
| Faces, jewels, muscles made of facets | `mosaic` of `trace.py` |
| Chains | `link` of `trace.py`, one line per link |
| Letters, numbers, logo, arrows | `trace.py marks`, then `stamp()` of `kit.py`: [shapes](shapes.md), Lettering |
| Flutes, slots, vents, grooves, ribs, pockets, screw holes | `hollow()` on a round body, `carve()` in a flat face, `kit.py` |
| Handle, arm, leg between its two lines | `limb()` of `kit.py` |
| Voxels, studs | [styles](styles.md), `grid_cost.py` |

## Written for one car, to copy and adapt

In `evals/car/sources/`, with its file names and sizes inside: `egap.py` and `relines.py` (traced outlines of panels moved onto the picture, under 0.3 px in two rounds), `floorgain.py` (stained ground, sun and shade apart). They do not run on another subject as they are.

## Checks for one doubt

| Doubt | Tool |
|---|---|
| Is this part deep enough, in the right order? | `depth_probe.py` |
| Did my change damage an accepted zone? | `guard.py` |
| Is a mark of the drawing missing? | `marks.py` |
| Where does this pixel fall on a plate, a tilted one, a barrel? | `kit.py pixel`, before `model.py` exists; `Frame` inside it |
| How many pixels off is this one region? | `edges.py` |
| Is the whole picture too bright? | `tone_check.py` |
| Is the texture blurred? | [textures](textures.md) |
| Do the views of a sheet agree? | `anchor_check.py`, [views](views.md) |
| They gave a clip of it moving: copy it, never invent | `motion.py`, with [the movement](motion.md) |
| Smoke, fire, sparks SEEN in that clip | `fx.py`, with [the effects](effects.md) |
| Does the loop jump? | `motion_check.py` |
| Best frames of a video? | `clip_review.py`, [views](views.md) |

One tool per question. Do not run them all.

## No Blender on this computer

`model.py`, `kit.py preview`, `kit.py sides`, `edges.py`, `pairs.py` only need Python: build and check the shapes, show the preview, and say that the render, the export and the file are missing. Never call it finished, never replace it with a simpler thing in silence.

## Any AI, any shell

Nothing here belongs to one AI or one system. It needs three things: running a command, writing a file, **opening a picture**. Every tool prints its verdict in plain text and names the picture to open after `LOOK AT`; open it, a number alone never closes anything. An AI that cannot open pictures cannot do this work: say so at once.

- Commands are written for a Unix shell. Elsewhere, only the quotes and the line breaks change; Python takes `C:/a/b` on Windows. Several Pythons: `py -0p` lists them, take the one with NumPy, SciPy, Pillow; the one inside Blender has neither SciPy nor Pillow.
- No sub-agents: do the audit yourself, last page of [audit](audit.md). No background jobs: run `round.py` in front, it ends in two to five minutes.
- A context that fills up: `state.json`, `model.py`, `round/` hold everything. Reopen `state.json`, run `gate.py state.json final`, go on from the first line it prints.
