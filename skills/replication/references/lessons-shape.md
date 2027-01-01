# Lessons on shapes: read when building starts

## Corners and round things
- "The hands, the feet, the rings are not the same" on a soft toy knight whose outline scored 0.58 px → a soft shaded picture read as round shapes, while its outline is made of straight segments with corners; a median hides thirty small corners → enlarge 9 times, count the corners, copy them, then `kit.py preview model.py out.png box zoom --lines`: every corner of the picture has its line.
- Rings and fists still wrong with every radius right → tubes of 24 sides against 12 in the picture → count the sides on the rim of a tube (12: corners at 0.26, 0.71 and 0.97 of the radius) and how it is turned, flat or corner in front. The flat ones: radius divided by cos(180° / sides), smoothing angle over 360° / sides.
- A round coin under a ring → a trick instead of a shape → model it, or leave the difference and say so.
- Shin guard laid on the boot, a double edge where the picture has one → a relief built as a second plate → same volume: move the points of the ring.
- Bevel of 5 px asked, corners sharp as a knife → one short edge narrows the bevel of the whole piece → `clamp=False` in `add`, tiny steps of the outline removed first.
- Edge highlight a grey band three times too wide → one bevel chosen for the whole model → read its width on the enlarged picture; old wood and forged iron are 1 to 2 px, only soft toys are wide.
- Thin rim gone, white through a plate → bevel under a pixel, offset too small → rims of 2 to 3 pixels, split the plate at the fold.
- Feet with no depth, wings floating → looked at from the front only → clay from the side, the top, behind.
- Chest star flat instead of sunk → outline traced without reading the light → relief word, then rim, wall, floor.

## Place and depth
- Right eye slit 3 px off, left one perfect → depth guessed from one side → `pair(left, right)` on every corner that exists twice. Remainder over 1 px: not the same corner. Heights read in the picture are true at THEIR depth only.
- Depths guessed point by point → a symmetric subject shows two views → `PAIRS`: 34 pairs gave the plane to half a pixel.
- A corner 4 pixels off on the left while the right looked fine → its right end was only the place where another part hides the edge → solve from points that are corners in both places, follow the hidden line behind the part.
- Rings and eyes read on the plate they hang from landed beside their place → a thing that stands off a surface is read on its own plane: `facing(x, y, axis, value)` at ITS distance.
- Weapon at the wrong depth, unseen from the front → the outline says nothing → move it until both ground shadows overlap.
- Arms and plates wrongly dark → a part too far forward blocked the sun → its depth first, then the light.
- One side late by one or two pixels → pixel index mixed with pixel edge → always `i + 0.5`.
- No visible thickness → back points on the front pixels → real perspective on extruded sides, back 20 % narrower.
- The far twin copied from the near one: an eye seen from the front instead of its edge, a chain hanging elsewhere → a mirror gives the shape, never the pose: compare the far side alone, enlarged.

## Camera
- 1 px of error but leaning 10 degrees → cropped picture solved as whole → `crop`, vertical edges; Roblox: vertical field of view of 70°, fix the focal, solve the rest.
- 0.6 px, yet the far wheel was 36 px off → a small tilt of the lens hid cheeks that lean outwards → control points on BOTH sides of the subject, near and far. An unknown added to the camera to save half a pixel usually hides a shape not understood: look for a lean, a taper, a skew first.
- Hours in a home-made pixel solver → `fit.py` from corners, stop when nothing shows at 4 times.

## Turned things and chains
- Rings of a barrel read one by one gave absurd sizes → `unroll.py round` lays the barrel flat: each ring becomes a straight line, right within 0.01.
- Ornaments of a chest traced face by face, then again for each copy → drawn in space → flat first (`unroll.py fold`, `--same`), folded after (`Fold`): five ornaments were two designs.
- Saw line, pale then orange, along two rings at the back of the barrel, "fixed" three times in the texture → one ring stood 4 px too far forward, so the picture was cut across its edge → texture that tears along an edge means the SHAPE is off: `unroll.py --against` before any texture work.
- Collar of a pivot too large by 3 px → drawn from its front face only → project the circles of its outline on the enlarged picture, front, widest and back.
- Mouth of the barrel 5 px off, though its outline was right → place and radius guessed together → fit both on the ellipse: left, top, right, bottom give the distance AND the radius.
- Chains too thin, links flat then on edge → copied from memory → bar measured on three links, turn of each link, overlay.
- Bar of a ring built 2.5 px thick where the picture has about 5, hole too large, grey wood seen through it, "the texture is wrong" → small irons never enlarged: the tool judged the whole picture only → `upscale.py --judge --parts` after the inventory, thickness of each bar read on the enlarged square.
- Links that never quite hold each other → sizes in world units → centre and half length in PIXELS, each link turned towards the eye or on its edge.
- Perfect chain on the picture, and 9 links of 12 held nothing: one even sank into the strap and took its light → the picture does not give the distance to the eye → keep the pixels, change only that distance until `hooked` says True for each pair, ring and hook included, and no link enters the wood. Gap between two centre lines: two radii. A far chain half hidden: count its links, one was missing.
- Links corrected one by one, and the first one let go of its hook: seen only by gate P13 → the end of a chain is held at both ends → solve the last two links together, distance, slope and roll, with three conditions: each pair `hooked`, nothing inside the iron, and the width of each link in pixels read on the picture. Without the width, the solver returns a link seen edge on.
- Shine of an iron plate split in two, half of it on the wood below → plate and beam end drawn straight, worn and tilted in the picture: 2 px off at one corner, 7 px at the other → project the four corners of each end on the enlarged picture, never only the long lines; move each corner by what is read.

## Characters traced facet by facet
- A second outline behind the feet, the shoulder guard and the pommel, brown wood in the empty space of a wrist → the hidden side was pushed back along the axis of the part, so the camera saw it above or beside the front → push it back along the way the camera looks (level for a foot, so the sole stays on the ground), 5 to 10 % smaller. Then look from the side: it must still have a real thickness. It came back on the side plate of a helmet, 2 to 3 px along the whole edge, through six rounds: any part whose `EDGES` line says p95 over 2 gets its outline enlarged, picture beside render, before the next round.
- Whole claws and thin plates black from every side → a piece flatter than its own relief has a negative volume and gets turned inside out → `kit.py preview` prints `INSIDE OUT`, with the place: raise the tip or thicken the back.
- Long thin splinters on a smooth face, shade in stripes → a traced facet cut in a fan from one corner → `kit.py` cuts it again in even triangles by itself; never go back to fans.
- A black gap between the wood and the leather around it → two shapes read on the same line at two depths → the lower one goes on under the upper one, always.
- The end of a shaft standing out of its socket looked like a hole → only its top was traced → trace the top AND its foot, and lay the foot on the plane of the socket (rays of the camera cut by that plane).
- A sunk socket showed the edges of its flat floor where the picture fades from dark to light → no floor: one deep point under the brow, all the sides smooth.
- Teeth, folds and edges of cloth soft and pale while every facet was right → the picture has a dark line one pixel wide where two layers meet, and a white one on the edges that face the light → `line()`: a facet 1 to 1.8 px wide, thinner at both ends, with a colour of its own sent to the light by `LIGHT`. It is what the eye reads first at normal size.
- Thin wire floating behind an elbow, creases broken in dashes, black hairs sticking out of an axe seen from the side → the line had a height typed by hand, or 15 px pieces on a curved shape → a line LIES on what is built: `hug()` asks `kit.hit()` for the height, one piece every 4 px.
- One flat socket painted in three tones → a polygon bent by its depths, then cut by `soften` where it bends → one polygon traced = one face: `dup(..., keep=True)`.
- A bright sliver between a collar and the leather it sits on → the round end of the collar bulges, the picture has a straight joint → lay a thin facet of the lower material up to the joint, then the dark line on it.
- Exploded view: a skull cut flat under its helmet → modelled only where it is seen → close the dome, a few triangles.
- Two independent readers, with 4 times enlargements and no word from the builder, found 15 faults each in two minutes after I had written "very close" → call them before the first board, group everything in one pass.
- Shell behind a helmet 3 px wider than the picture on one side → a round shape centred on the face, the head is turned → one half width for each side.
- The hem of a cape stayed in the air when the cape swung, and every check was green → cloth and hem are two closed pieces of one part, only the first got the bones → `rig.py` gives each piece the movement of the surface it lies on; look at `poses.png` from the side where the thing is.

## Traced low poly and video
- "Nothing is the same" on a low poly model whose pixel gap was low → own triangles nudged toward the picture → trace the facets of the original first, corner by corner, one colour gradient per facet; a low gap does not prove the same mesh.
- A dark spot on a ring seen from below → its two bands had the same depth, so one came through the other → the lower band goes back towards the thing it holds; look at the preview without light before touching any colour.
- Traced facets right on one frame, wrong on the others → depth guessed → depth of each corner by parallax over about 25 frames; a piece seen edge-on is traced on another frame.
- Vertices fitted one by one gave ragged locks and lumpy legs → too much freedom per vertex → cap the shift, smooth it on broad parts, never move a part and leave its claws or backing behind.
- Holes in the mane, a tail that breaks in motion → open shells, some inside out → close every part, faces outwards, mirror in the unposed pose, look at 8 angles before the first animation frame.
- "The back leg trembles in a loop" while the soles were still → smoothness measured on the feet only → count back-and-forth reversals on every bone, smooth in world space, solve the joints again.
