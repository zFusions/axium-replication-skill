# Any picture, any object: what changes

The rules and gates stay. Only the way to measure changes. Say in one line which case it is, then follow its row. **Proved** means done from start to finish on an accepted model. The others come from reasoning: check early, on the hardest part.

## First question: how many sides does the person show?

Answer it before anything else, whatever the wording of the request, and write it in `"sides"` of `state.json`. Nobody has to ask for the back: a short "make this in 3D" gets the same work as a long brief.

| They send | Then |
|---|---|
| **All the sides** (turnaround made by an AI or by hand, several photos, a video that turns) | Nothing is guessed: every side is copied as strictly as the front. One camera per view, `"sides": {"back": ["sheet.png", [box]]}`. The depths are MEASURED on the side view. `turn.py` puts each side of the model beside its picture (`turn_vs.png`) and says how wide it is: 0.95 to 1.05 |
| **One view** (nearly everyone) | The front is copied. The sides, the back and the thickness are deduced, by themselves, as rich as the front: [thickness](thickness.md) before building, [back](back.md) while building. Known character, product or common object: its other sides are [looked up](known.md) first. `"deduced"` for each. Said and shown at the delivery. What each limb and held thing does behind is written BEFORE the mesh, in `"behind"` |
| **Two or three sides** | Measured where shown, deduced where not. The side view, even poor, decides every thickness |
| One view, and "the back does not matter" | as asked, plain and closed, never open |

Views drawn by an AI rarely agree: a buckle changes, a horn moves, the back has other colours. Order: the person's words, then the picture they call the good one, then the largest and sharpest. The main view keeps every detail it shows; the other views only decide what the main one hides. Same height for all views first, same feet, same top of the head, then compare. Two views that contradict each other on a big thing (another weapon, another costume): one question, with both crops shown.

A side view in a sheet may look left or right: compare the weapon hand or a mark before writing `right` or `left`, right being what is seen by someone standing at the right of the picture.

## By kind of picture

| Reference | Camera | Judge | Watch out |
|---|---|---|---|
| Game capture with a floor (**proved**) | `camera.py` from tiles | the capture | cropped picture, other characters, interface over the subject |
| Game capture or toy render without a floor | like points and one level ring, `camera.py` with `"pairs"`, [camera](camera-light.md) | the capture | the tilt is estimated: judge the side view early, say it |
| Real photo, realistic render, see [realistic](realistic.md) | same as a capture, from a table, a door, a box | the photo | lens curve at the edges, reflections: do not model them, white balance |
| One drawing or generated image | often no true perspective: straight camera first, [drawn light and ink lines](textures.md) | the drawing | lines that cannot exist in 3D: keep what is seen from the front, say what was resolved |
| Turnaround sheet | one straight camera per view, `"sides"`, [several views](views.md) | the main view, named with the person's words, then each view for its own side | views that disagree, labels and arrows left out |
| Capture and sheet together | `camera.py` on the capture | the capture | the sheet only for hidden sides |
| Several photos | one camera each, same points | the best one | object moved or changed between photos |
| Video | 3 to 6 sharp frames, `clip_review.py`, [video](views.md) | one named frame | motion blur, changing light |
| Small or blurred picture | as above | the picture | do not invent details: simple shapes, tell the person, ask for a larger one only if the subject is under about 150 px |
| Picture already enlarged, melted or mixed details | as above | the picture, minus its faults | [rebuild, do not copy](enlarge.md) |
| Subject cut by the frame | as above | the visible part | deduce the rest from symmetry, say so |

## By kind of subject

| Subject | Start with | Specific trap |
|---|---|---|
| Humanoid, armour | hips, chest, head, then limbs, then plates | feet and hands without depth, plates that block the sun |
| Creature, pet | head and expression, [creatures](creatures.md) | eye one pixel off changes the character |
| Wings, feathers, leaves | the root, then the big outline, then each blade | height of the root, blades without thickness |
| Skeleton, undead, monster of a cartoon | skull and jaw first, one facet per plane; each limb bone its own piece | without blood or flesh it is allowed: `"blood": "none seen"`. The empty places between bones are openings: background visible |
| Shield, round or oval | its middle, its two axes, the rim as a ring, the boards, then the emblem in relief | flat disc: a shield is curved, and thick at the rim; its back has a grip |
| Weapon, tool | the axis, then sections along it | axis not straight, guard not square, the drawing missing on the other side: `other_side()` |
| Building, furniture | main box and its vanishing lines | parallel edges that are not parallel |
| Car, plane, helmet: one large smooth skin | wheels first (tyre size and wheelbase are written in the spec sheet: they are the ruler), then the WHOLE skin, then the gaps cut in it, [realistic](realistic.md) | panels built apart never line up; dents nobody sees until the sun moves: `scene.py ... clay=clay stripes=1` |
| Motorbike, engine, robot: bones and hundreds of parts | from the inside out: wheels, frame, engine, then the panels | left and right are different (chain, exhaust, stand): never mirror the whole; the handlebar is turned on most photos |
| Round object | axis and rings | ellipses drawn by eye |
| Hair, fur tufts | skull, ten large locks, [hair](hair.md) | constant width, front only |
| Cloth, cape | big planes and folds, then edges | paper thin, no underside |
| Rock, tree, ground | big planes, then a few cuts | regular noise in place of the real outline |
| Voxel or studs | cell size measured, then a grid | half a cell of shift |
| Text, logo, sign | trace the exact outline, keep spacing, [lettering](shapes.md) | a similar font is not the same. A brand has an owner: say it. Technical words (MAX 18V, ON, arrows) are not a brand: no warning |

## By material

| Material | Do |
|---|---|
| Flat colour | one colour per face, no paint needed |
| Painted look with gradients | clean base, then `round.py --layer`. A gradient drawn by the artist (same on the left and the right whatever the lamp, or a motif) is colour: it goes in the atlas |
| Repeated pattern, fabric, scales | measure size and direction, draw it in the atlas, count the repeats |
| Unique drawing, tattoo, sign | redraw it as shapes in the atlas, [traced outline](shapes.md). From a photo or a render: `lift.py`, the light divided out |
| Satin plastic, rubber, painted tool | plain colour: path A, its pale shine comes with the pixel light. On an object that is mostly grain or scratches: path B, a line of `MATERIALS` with roughness .3 to .5 and `tex=`, a plain sheet is drawn by itself. Never C: that is for what mirrors an edge |
| Wood, metal, stone, leather seen on a photo or a render | texture taken from the picture, light removed: `lift.py`, [realistic](realistic.md). Low poly: base colour, plus highlights painted where the reference shows them for a fixed view, or real roughness if the light will move. Ask which use only if it changes the work |
| Glass one sees through | the picture without it first, then its own light: [glass](glass.md) |
| Water, gem | back faces, inside colour, rim: [shapes](shapes.md), part 7 |
| Fur, grass | outline tufts and a few painted strokes, not thousands of hairs |
| Glowing | [glow](attached-effects.md) |

## By request

| Request | Keep | Change |
|---|---|---|
| "Exactly the same" | everything here, two auditors | nothing |
| Correct an accepted model | camera, light, atlas, accepted parts | only the part named and its neighbours, then compare all |
| Only the front is shown (nearly always) | the front as measured | back and sides deduced, as rich as the front, without being asked: [back](back.md) |
| "The back is not good" | front, camera, light | only the back, then prove the front did not move (`kit.py preview` before and after, changed spots looked at) |
| A picture of the back comes later | the accepted front | second camera on the new picture, it judges the back alone; where both disagree, the first keeps the front |
| "Only the front matters" (sign, far prop) | the front | plain closed back, the reason in `"back_ok"` |
| "With the inside", "the engine", "really realistic, everything" | the use first, then its share of the triangles | [the inside](inside.md), listed, in pieces of their own; say the time it adds before starting |
| "It must open", "we go in" | same | hinge at the real place, clean edges, thickness of walls; player size for a house or a big vehicle |
| Inside visible in the picture (open door, clear glass) | it is part of the picture: measured, not deduced | the rest of the room deduced as far as the camera or a player can see |
| Fewer triangles | outline, holes, face, rims that catch light | hidden faces first (**never on what turns or opens**: parked it looks fine, rolling it has holes), then flat areas, then small rims into paint |
| "The whole picture" | every subject has its own state file, one camera and one light for all | the setting becomes a model too, back to front |
| A picture whose style fits nothing here | the four questions of [route](route.md) | nothing: they describe any picture |
| Animated later | rest pose, pieces already apart | bones, test pose |
| Another pose or colour, a small change | the 1:1 model first, accepted | then a copy, [editable](editable.md) |
| Many models | one accepted pilot | same scripts, one state file each, two or three at a time |
| Quick draft | inventory, camera, clay | no audit: say it is a draft, not a 1:1 |

A case that is not here: write what is known about the camera, the light and the scale. Whatever is missing decides the first tool.
