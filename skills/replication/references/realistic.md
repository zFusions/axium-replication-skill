# Realistic: metal, paint, glass, photo or studio render

Same order, same gates. What changes: soft edges, several lamps, reflections, materials measured by trial. Values marked * are starting points from experience, the tools below give the real ones.

## Order

1. **Isolate the subject**, solve the camera and the sizes together: `fit.py fit.json new`, 12 corners or more of the object itself, one real length. A lens said "NOT PROVEN" stays at 85 mm: a wrong lens moves less than the eye sees, a wrong width of a part shows.
2. **Shape in clay** with final bevels. Highlights come from bevels: a wrong width moves every light after it.
3. **Lamps.** Highlights in the picture → `highlight.py` → `"lights"` in `scene.json`. `"engine":"CYCLES"`.
4. **Colour curve.** `light.py passes.npz reference.png x --view`, once, with rough materials in place.
5. `light.py --apply`, then `material_fit.py`, then `light.py` again. Two turns.
6. **Reflections** that remain: cards. Then textures (grain, stipple, wear), then lens blur (`"blur"` in `scene.json`), never before the light is solved.

Proven here: on a scene with known answers, lamps found within 3 %, energies within 6 %, four materials out of four recognised, final gap 6 of 255. On an unknown pistol by a fresh AI: edges at 1.2 px, brightness at 5 of 255, very close but not the same: its grooves and ground shadow gave it away. On a car: 1.1 px, brightness within 1 of 255 on the median; the rings of the headlamps, the depth of the rims and the width of one long reflection gave it away. Look at these by name: grooves, lamps, rims, long reflections, ground shadow.

`edges.py` reads badly on chrome and on black against black: judge those parts on the sheet.

## Shape

- Real size in metres, scale applied before bevels: else the width is stretched.
- Clean blocks, cuts by boolean (`solver="EXACT"`), then Bevel (`limit_method="ANGLE"` 30 degrees or `"WEIGHT"` with the attribute `bevel_weight_edge`, 2 or 3 segments, `harden_normals=True`), then Weighted Normal (`keep_sharp=True`). Width read on the highlight of the edge, in pixels, then converted.
- **Order: cut, clean, then bevel.** A boolean after the bevel, or a cut that leaves a wall thinner than two bevel widths, breaks the shading and opens edges. Cutters go 1 mm past the surface, never flush. A small part set in a hole is its own object, not a cut and refilled one. After each cut: closed shape (`parts.py` says OPEN).
- A cut with 3 to 5 px of width is geometry: serrations, ports, screws, panel gaps. Under 2 px: a normal or bump texture.
- `mesh.use_auto_smooth` no longer exists: `mesh.set_sharp_from_angle(angle=radians(30))`.
- **Car: do not write the wheel and the headlamp again.** [The finished car](../evals/car/README.md) has in `sources/` `wheel.py` (tyre with tread, rim, paired spokes, hub, brake, 60 sizes in a table), `headlamp.py`, `front.py` (grille, intake, plate), `surf.py`: copy them, change the sizes, let `fit_look.py` read them from the picture. The person found the wheels still short of detail: bright edges and dark sides of the spokes first.
- **Curved panels (car, helmet, armour, phone)**: `panels.py`. ONE smooth skin for the whole body first, without any door. Judge it alone in clay: outline, then the path of the reflections. Then trace doors, hood, windows, lamps on the picture and cut them out of it with `panel`. Panels built apart never line up. Under the gaps, a dark tub (the same skin, smaller) or light comes through. A cabin or a roof with its own outline: a second skin, cut the same way. Handles, badges, lamps: `hit`. Wheel: `turned`, one spoke copied around.
- Proof of a smooth surface: the LINES of the reflections. Trace two of them on the reference, compare: a kink there is a wrong curvature the outline does not show.

## Lamps

    blender -b --factory-startup --python-exit-code 1 -P scripts/highlight.py -- model.glb camera.json highlights.json lamps.json

Note the middle of each highlight, on several parts for the same lamp, and the four corners of one of them on a flat shiny part. The tool sends the ray, bounces it on the model, and gives place and size. "Direction only": take the distance from the softness of the shadow (sharp: far or small). A strip light shows as a line along a rounded edge.

Lamps add up: `light.py` solves all strengths at once from one render each. A lamp that comes out at zero does not exist: delete it.

A product render on a plain colour: `"paper":[r,g,b]` in `scene.json` shows that colour to the camera only, it lights nothing; `sky_strength` stays near 0. Lamps are found on balls, tyres and rounded edges: the brightest spot gives the normal, the normal gives the direction. Then its size on the edge of a shadow (a ring on a board: soft edge = large lamp), its distance on two shadows far apart.

## Reflections

A shiny part is a mirror: it shows the room, not a colour. A dark band on chrome is a dark thing in the room. Add `"cards"` (panels seen only in reflections): bright for windows and softboxes, dark for the black edges that give metal its contrast. Place each with `highlight.py` too, from the band it explains. Two to five are enough. A wall, a post, a cup left out of the model but seen IN the paint or shading it: build it coarse, apart, and give it as `"setting"` in `scene.json`. It is lit and reflected, never delivered with the model. Never correct a missing reflection by changing the colour of the metal.

## Materials

    blender -b lit.blend --python-exit-code 1 -P scripts/material_fit.py -- passes.npz
    python scripts/material_fit.py passes.npz reference.png materials.json

One material name per real material, not per part. `sure: false`: use this table.

| Look | Metallic | Roughness* | Base colour, linear |
|---|---|---|---|
| polished steel, chrome | 1 | 0.05 to 0.15 | steel .67 .64 .60, chrome .65 .69 .70 |
| satin or brushed steel | 1 | 0.3 to 0.45, `Anisotropic` 0.5 to 0.8, tangent along the grain | same |
| aluminium, gold | 1 | read it | .92 .92 .92, 1 .77 .31 |
| copper, brass | 1 | read it | .93 .62 .52, .91 .78 .42 |
| black polymer | 0 | 0.4 to 0.6, fine bump | .02 to .05 |
| tyre, rubber | 0 | 0.7 to 0.9 | .02 |
| gloss plastic, enamel | 0 | 0.1 to 0.25 | read it |
| satin plastic, painted tool, toy: a plain one takes [path A](route.md), this line serves on path B or when the shine must move | 0 | 0.3 to 0.5, no bump | read it on a lit face, away from the highlight |
| car paint | 0, or 0.5 to 0.9 with flakes | 0.3, `Coat Weight` 1, `Coat Roughness` 0.03 | read it away from reflections |
| glass | 0 | 0 to 0.05, `Transmission Weight` 1, IOR 1.5, real thickness | near white |

Base colours of metals: [physicallybased.info](https://physicallybased.info/), read 2026-12-27.

- Metal or plastic: metal tints its highlight and has almost no colour of its own in the shade; plastic has a white highlight over its colour.
- One highlight does not separate a rough surface from a large lamp: lamp first, from a part whose material is known, then roughness.
- One flat roughness everywhere looks like plastic: add a light variation (0.05) once the mean is right.
- Black on black: compare the highlights, the rest carries no information.

## Old wood, cast iron, rust: the texture is TAKEN from the picture

A texture drawn by calculation never has the grain, the cracks and the wear of the subject: "the texture is horrible, nothing is the same" on a cannon whose shapes were right. A photo pasted as it is brings its light and shadows along. So: pixel = matter x light. We know the light (lamps solved, model rendered in plain colours), we divide by it, what is left is the matter. `lift.py` does it, its header has the commands.

1. **Shapes first, to a pixel.** Every edge off by 2 px paints the neighbour on the part. Check rings, plates and links enlarged BEFORE this step, not after.
2. **Lamps next**, from the shadows the subject throws on itself: `lamp.py`. One lamp 30 degrees off left the shadow of a barrel printed on the plank behind it. Then `light.py` for the strength, five lamps at most.
3. **Base sheets**: write `tex=`, `tile=`, `grain=` in `MATERIALS`, `lift.py all` draws the missing ones plain (`texture.py auto`: iron when metallic, wood with `grain=`, plastic when roughness is .5 or less, else stone). They give the direction of the grain and what is finer than the picture. No crack or stain drawn by hand.
4. **`python lift.py all state.json`** in the background, one command: unwrap, shoot, take, then `match` for the roughness of each material, read on the highlights, then `take` again, and twice `again`: what a highlight or the resampling hid on the pass before.
5. **Hidden sides** are sewn from real pieces of the same material, along the grain: never a smear, never a mirror of the light. Look at them from behind and from above.
6. **`rest`** puts what the lamps still miss in the scene only. The model stays clean: `kit.py build` dresses it with `lift/tex/`.
7. **Look at `lift/matter.png` alone, enlarged.** A shadow edge, a highlight or a tint that follows the light and not the wood is a fault of step 2: fix the lamp, not the texture. Then beside each ring, chain and hook, where thin shadows hide, and then each part of board 3 on its own, where the hidden faces show for the first time.
8. **Compare enlarged, dark areas lifted**: the picture | the render with lamps alone | the render with `rest`. Lamps alone must already look right: `rest` hides mistakes from the camera of the picture and from there only.
9. **Read `GRAIN`**, printed at the end, gate P18: how much of the fine detail is left, and whether it stands at the same places. Aim at .75 and more for the matter that covers the most. Low strength: not enough points of texture (`PICTURES` line, 1.5 to 2 per pixel of the picture on what is seen). Good strength and low place: noise, not the picture; the shape or the camera is off.

**Where the grain goes, in the order found on the cannon** (iron: 39 % of its grain left, then 74; same places: 37 %, then 68):

| Seen enlarged | Cause | Now |
|---|---|---|
| barrel smooth as plastic | under one point of texture per pixel on the largest part, 1.7 on a wheel nobody sees | room by pixels seen, `SHARP`; hidden pictures are halved first |
| everything a little soft, even the wood | pixel filter of Blender, 1.5 px | `"filter": 1` in `scene.py` |
| worn edges wide and grey, not thin and white | bevel of 6 to 9 px where the picture has 2; and the line between top and side of a board erased as if it were dirt | bevel read on the enlarged picture, `bevel=` in units; only iron against wood, or a jump in depth, soils a pixel |
| pale spot at the end of a ring, or inside it | background of the picture, or edge of the ring, taken for the part | `paper`, `holes` leave them out |
| rings of a barrel grey instead of dark | half metal: white sheen on a dark matter | dark rust is `metallic=1`, roughness .75 |
| saw line, pale or orange, along a ring or an edge | the shape is a few pixels off, the texture is cut across its edge | `unroll.py --against` for turned parts, `EDGES` of the round for the others; move the shape, then `lift.py all` |
| flat paint seen through a chain or a ring, beside a rich board | the picture shows more iron than wood there, so nothing was taken | `lift.py` borrows the same board a few pixels away; if it stays flat, the board around is too small: under 150 sure pixels |
| one small part pale, whatever the texture | its place in depth: it goes through its neighbour and takes the wrong light. Look at `lift/done.png` beside `matter.png` | `hooked` of `kit.py` for links; else push it out along the eye |
| highlight without its sparkle from another side | grain in the colour only | part of it goes to roughness and relief |

What it cannot give: more detail than the picture has (300 pixels of plank are 300 pixels of plank), the inside of pure black and of burnt white, and the true matter of a side nobody saw. Say so. A glTF picture per part: one MeshPart, one SurfaceAppearance.

**A material in five lines**, written before `MATERIALS`, one card for each: its name; what it is made of; its colour in numbers, read on the enlarged picture; how it wears AND what shows underneath (black paint over grey iron, brown wood over pale wood); how large it is in real life. The last one is forgotten most: a grain twice too wide makes a toy of a ship cannon. Measure a known thing beside it (a plank is 20 to 30 cm wide, a bolt 2 to 4) and say how many of its rings or pores it covers.

**Wear follows the shape**: bright on the edges that rub, dark in the hollows, dust on what looks up, runs under what holds water, more where hands and wheels pass. The same everywhere reads as noise. Rust is orange and brown, in rings and runs, never red splashes: on Roblox they pass for blood.

**One layer is wrong, not the texture.** Look at colour, roughness, metalness and relief one by one (`lift/tex/`), find the guilty one, correct that one only.

**A repeated picture**: shift it by half its width and height, look at the middle. A cross you can see there will be seen on the model.

`unroll.py` still lays a face flat with a ruler, to place a ring or a bolt.

Starting points that worked on a cannon: worn oak .27 .15 .08 rough .88; sawn end .30 .17 .09; blackened gun metal .18 .21 .23 rough .30; worn iron tyre .62 .53 .47 rough .37; dark fittings .13 .12 .11 rough .36; rusty step metal .036 .026 .022 rough .60.

## Seen where?

Always in Roblox: a light mesh, one material per part, what is under 2 pixels in the normal map. A picture rendered in Cycles is for comparing, the model is the one of the game.

`face_paint.py` is for flat facets, not for these surfaces. Never the photo pasted with its light: `lift.py`. Lens blur, grain, bloom: last, in the picture only, never in the model.

## Lessons of one car, thirty versions, accepted ([the example](../evals/car/README.md))
- Two hours bending sheet metal to place a reflection, spots and saw teeth → each reflection hides a wrong sun, tint or part → sun, ground, parts first; then `reflect.py` once, tint and lean together: gap divided by 3 in 45 seconds. Its later rounds and local passes add almost nothing.
- Score better, headlamp and rims duller: "the wheels are not as detailed" → a pixel score prefers a grey blur to a sharp line one pixel off → watch "detail" in `fit_look.py` and FLAT OR BLURRED in `round.py`: under .85 a shape or a material is missing.
- Seven versions in a row without any gain → polished enlarged details, never compared the score with the round before → SCORE line of `round.py`: nothing gained, change the method or show.
- Thirty versions, four hours: "far too long" → every measurable gap was corrected, even invisible → three rounds, whole list each, then show.
- Rims and headlight read on blurred crops → the enlarged picture made at the start was never opened again → `trace.py trio` on small rich parts: SHAPE and material on the enlarged picture, PLACE and COLOUR on the original. A detail only on the enlarged one is a doubt.
- Everything refused at once while each number was good → judged from the whole picture → zones of 250 px enlarged 5 times, reference above render, every difference named before touching anything.
- Headlight never right after six tries of white bowls → the material was guessed → stretch the whites first, then try variants side by side (`look=`): a lit ring, and a mirror cup showing it.
- Rims with the right spokes at the wrong angle → spokes go by pairs, half a repeat was searched → turn over the WHOLE repeat, mask the score to the part alone.
- Shadow 7 px too long, blamed on the bumper → sun solved on the car, whose depth is a guess → solve it on a post, a leg, a pole; then the car's shadow tells its depth: push the part back along the lines of sight.
- Windows, arches, joints 1 to 5 px off, moved by hand for hours → `egap.py` measures, `relines.py` moves: under 0.3 px in two rounds. Both in `evals/car/sources/`, to adapt.
- Ground right on average, patchy; then a bright rim around the shadow → one flat colour, then sun and shade corrected together → `floorgain.py` (same folder), sun and shade apart.
- Ripples in the windscreen → two reflection files on the same glass, added → one file per material.
- Roblox copy lost the fine reflections, spokes crumpled → one body part of 17,000, small parts crushed → cut where the real object is cut, triangles to what shines and curves (`at=`), build at the right count.
- Light through the rims, "black tooth" at the cowl, floor seen in the arch → hidden backing missing, or added and never looked at → a black plate behind each rim; after adding a hidden piece, enlarge every opening next to it.
- Headlamp glass black → `turned` closes its ends with a disc → build a ring open.
- Pictures of the OLD model taken for the correction, twice → the edit had failed in silence → delete the old output first, stop at the first error, check the file changed.
- Diagonal line across a flat plate → rounded rim shares its normals with the flat face → one more ring inside the rim.

