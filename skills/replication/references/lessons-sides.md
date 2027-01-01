# Lessons on the back, the sides, the pieces, the boards

## Joints and sides
- "Big problems on the helmet, at the joints on the sides" → every plate stopped where the picture stops → a part that leaves the picture goes ON until it enters or meets the next one. `kit.py sides model.py out.png Part` before the first render.
- "The arm flies, it is not closed" on a skeleton accepted from the front → shoulder hidden by the shield, never built; the tool measured one point of contact, the eye judged small views → `"behind"` written before the mesh, root width in `parts.py`, `roots.png` looked at every round.
- "Ok" written after eight views of 200 px → a joint is judged at 600 px or more, one part at a time.
- "From the side it is a sheet" → nobody had looked at the side → depth of each volume written before the mesh, [thickness](thickness.md).
- "It took 400 kilos" → the whole body thickened by one number at the end, when only the wings were flat → measure each volume, correct the one that is wrong, before the paint.
- Saw teeth, scratches, grey patches on the sides of a smooth helmet → pixels seen almost edge on stretched over a wide strip → fixed in `face_paint.py` and `soften()`. They come back on a body of your own: its face numbers do not come from `soften()`.
- White line on an arm, the lip of a boot, the rim of a plate → a face of one or two pixels kept as the light made it → `face_paint.py` darkens it to the brightest pixel around it in the picture.
- Scratches that no paint change removes → a twisted strip cut one way only → cut it in both directions, `kit.py preview` says `SAW TEETH`. Look at the shape before touching the colour a second time.
- Cap of a visor inside out, faces without surface in the boots → unseen from the front → `BAD EDGES`, `EMPTY FACES` in the preview, `CHECK` in the final round: read them.

## Back
- "The front is 1:1 but the back is flat, it is guessed" → hidden sides left plain → [back](back.md), without being asked; `turn.png` every round, gate P14.
- "From behind it is ugly, nothing like the front" on a lion → small flat scales and smooth tubes → same vocabulary as the front: size of the locks, ridge, facets, root to tip gradient, real volumes under it.
- Black hole on the far wing of a car → a traced mask cut through the whole car → it only cuts faces turned to the camera.
- Tail lamp seen as a white crescent in front, hidden pins across the chest → compare with the accepted front at once, and enlarge each place that changed.
- Rear arch wrong behind the axle → past the last point really seen, carry on with the regular shape.
- Tail tuft closed by a flat slab, a slit in a leg → closed without looking behind → six sides after any retrace, before the long render.

## Pieces
- "You cut really every detail" → one object per detail → pieces = what is moved, opened, animated or swapped, 5 to 22; the rest `into=` its carrier.
- "It feels like it is not the same thing at all, ten billion things are missing" → the exploded view had its own studio, its own angle, no glow → each real piece in the scene of the render, PROOF line, glow kept with its piece.
- "Shadows are only in the lighting" → shade painted into the texture, and three materials that were light in disguise → `round.py --layer`, `LIGHT` in `kit.py`, gate P15. Look at each piece alone: a dark patch shaped like its neighbour is a fault.
- A helmet solid behind a black wall → a hollow is built: keep the rim, fold only the inside, look at the joint from four sides.
- Dark stains on a cape once taken apart → faces seen for a sliver between the arms → `ONE EVEN TONE` names them; under a quarter seen, one tone.
- "A neck five hundred kilometres long, and above it that is not a real head" → helmet off: a cap and a tube, built only to fill the hole → what comes off hides something finished: whole skull, hair, short neck ([back](back.md)), looked at alone with `kit.py sides ... alone`.
- One bone triangle on the back of the helmet, brought by that very correction → the front had not moved, so nobody looked behind → `POKES THROUGH` in every preview; it also found a corner of the old helmet nobody had seen.

## Rig and inside
- "The seats, the wheel you made are ugly, but that is not the goal: copy 1:1 what one sees outside" → hours and 21 % of the triangles on an inside nobody could copy, then shown → a plain base, named in `"simple"`, never in a picture, finished by the person: [the inside](inside.md).
- "His sword will go through his head" → every joint had been tried alone, never two together → `TOGETHER` in `rig.py`: 700 poses, the pairs that meet, and `Rig.safe` that stops the arm in the game.
- "The quality of the pictures of the rig looks lowered on purpose" → drawn with the fast engine of Blender, tinted glass over it, enlarged → the real materials and lamps of `out/scene.blend`, bones laid on top, never enlarged.
- "It is not only the screw that turns, the other thing turns too" → only the part that shows was given a joint → follow the force from the motor to the tip: everything it goes through moves.
- Black block behind the doors, glass coming out of the door, hollow arches → an outside made to be looked at shut → opened, it needs its own edges, walls and curve: [traps](inside.md).
- Wedge of a cannon welded into its truck, found when rigging → the parts were cut without asking what moves → `"use"` first. `"split"` can still take it apart in the rigged file.
- Left hand called right in the game → names taken from the picture → `"swap_sides"` when rigging.
- Joint placed at the middle of a part: a limb that floats, a chain that starts from its middle → a joint is where the thing is HELD.
- One side of the car crumpled, the one nobody looked at → light version made for the view of the picture → same share for both sides and the back.

## Boards
- "From the front it is beautiful, there are the shadows; from the other sides there are none and it is ugly" → the light was read on one side, the seven others were drawn flat → `turn.py` gives each side the shadows its own shape throws, `present.py` brings the eight to the same brightness.
- Top view low in its frame → centred on the axis of the disc, not on what is seen → the middle of the seen box goes to the middle of the frame, the disc follows.
- Shadow of one picture on the edge of the next, disc of the top view cut → panels drawn one by one, view sized on the subject alone → all the shadows first, disc counted in the frame.
- "Reference, then with the shadows, then without, every side, taken apart, in a real art direction" → three boards, always the same frame: `present.py`, made by `--final`. Never a bare render.
- Bore of a cannon plugged by a grey disc on the board without shadows → no light to keep a hole dark there → its bottom takes the colour it really has: soot, `metal=1`, near 0.
- Back of the helmet burned white on the board of the sides → lamps fixed in the room → the lamps turn with the camera.
- Top view cut at the frame, subject floating over its disc → sized on seven views out of eight → open every board, all the pictures, before sending.
- Three auditors, none saw the poor chest star → free look → line by line, face parts first.
- A thin strip across the cabin, seen only with the door open → the two ends of a cut closed as ONE hole, their middle in the air; or a point lost while crushing → `roblox.py` prints `BLADE` with the place at each round: close each hole on its own
- A knight walking, shown from behind, on the board of the rig → the view where the most moves won, and his cape moves the most → a gesture stays on the side of the reference as soon as it shows there
- Front wheels turned to the end, the brake disc through the wheel arch → the arch was closed after the wheels, tried with the wheels straight → build what surrounds a part that moves around its whole travel, then `rig.py --fast` at once
- "0 problem", and yet the shield is in the helmet on the picture → the check tried balls and points, blind when both parts are thin, and it had been proved against itself → the real faces, `clash.cut`; every check is proved against something else than itself, and a doubt of the eye is followed to the end
- The film of a car all pink, and a plain seat seen through the open door → the scene had been moved without its sky; only one door of the two was tried → `rig.py` looks for the sky beside the scene and refuses without it; every pose of a family, from every place of the eye, must hide the inside
