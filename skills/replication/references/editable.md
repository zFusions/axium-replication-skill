# A replica anyone can change

A copy that only its author can touch is half a copy. Another AI, with this folder and nothing else, must be able to make the horns longer or the eyes green and still get "the same character". Decide this BEFORE writing the build script.

## In pieces

- **A piece = something the person would move, open, animate or swap.** The person: "you had cut really every detail; cut the parts intelligently, knowing what we will not move". A demon came in 124 objects, its exploded view was confetti; the same demon in 22 pieces was read at once. One yes makes a piece:
  1. it moves in an animation: jaw, eyes, each arm in one or two, hand, leg, foot, wing (one, or two or three when it folds), tail segments, wheel, door, hood, trigger, lid;
  2. one would take it off or change it: helmet, cape, sword, shield, roof, windows, headlight, belt with what hangs from it;
  3. Roblox needs it apart: glass, glow, a part that would reach 20,000 triangles.
  Three no: `add(..., into="Head")`. It keeps its own block in the script, and is delivered inside the object that carries it: rivets, teeth, claws, trims, scales, plates, crown, chain of a horn, bolts of a wheel. The head does not split, except eyes and mouth.
- **How many**: pet 5 to 12, weapon 6 to 14, character 12 to 22, vehicle 15 to 24, hair 5 to 12 groups of locks. More: say why.
- **Decide it right after the inventory**, in `"groups"` of `state.json`, names in English: `{"Torso": ["Torso"], "Head": ["Head"], "Eyes": ["Eye_*"], "Wing left": ["Wing_L*"]}`. The first stays in place. It drives the exploded view.
- **Whole when alone.** Build the hidden end too: closed, and going into its neighbour by about 10 % of its size (rounded end for a joint). A wing cut flat at the back shows a hole when it flaps.
- **Origin at the joint**, not in the middle of the mesh: shoulder for an arm, hinge for a jaw, axle for a wheel, root for a lock. `kit.py` finds the middle of the contact; give `joint=` when the real hinge is elsewhere.
- **Parent** = the piece that carries it (`parent=`). One root. Moving the body moves everything; a wing turned by `rotation_euler` flaps.
- Straps, chains, cloth that lie across two pieces: parent the one that moves the most with them.

    blender ... -P scripts/scene.py -- model.glb camera.json scene.json render.png pieces=out/pieces groups=state.json

    python scripts/explode.py out/pieces out/2-parts.png --state state.json        (round.py --final does both)

**The exploded view proves to the person that everything can be changed.** Left the model, right the SAME one taken apart. The person: "it feels like it is not the same thing at all, ten billion things are missing. Really taken apart with the real things of the model, nothing invented, nothing botched". So:
- each piece is the real one, alone in the scene of the render: same camera, same lamps, same glow, same size, and CLEAN colours: the light layer is off, no shadow of a neighbour stays on it. Never a second studio, never another angle;
- every object is in a piece. The glow goes with the piece it touches; what touches nothing (aura, sparks) stays on the whole model and is named;
- PROOF line: the pieces laid back on each other cover the model. Under 99 %, exit 2, not shown;
- the hidden end of each piece now shows: closed, clean, no stain, and what a piece covered is a finished thing: a whole head under the helmet, a short neck ([the back](back.md));
- read in three seconds: a name touches its piece. Piece totally hidden and shapeless (pelvis under the belt): put it in the group of what covers it.

`parts.py` turns each part by 20 degrees and says which come off, which are welded, hollow or badly hinged. It found eight such faults on a model already accepted from the front.

## The script

- **One command** rebuilds: `round.py state.json --build`.
- **One file builds the model from nothing**, no change by hand in Blender. One command rebuilds, paints, renders, compares.
- **One table of colours**, by material name, glow included. The names are words a person says: `paint`, `leather`, `rust`. A colour never appears twice: green eyes kept a white halo because the glow had its own copy.
- **One block per part**, opened by a comment with its name, the same name as the object and the bone. The left and right versions side by side.
- **Named values at the top of the block** for what people ask to change: length, width, angle, count, thickness. Points traced in pixels stay as they are, with a scale and a move around the pivot applied after them. So "25 % longer" is one number.
- **Attachments follow**: a part is placed from the point of its neighbour, not from its own copied number. The chain hangs from the horn.
- Lines under 160 characters, one idea per line. A script nobody can read is not editable.
- **The command runs from any folder** and the card says how long it takes.
- **Alone in an empty folder, it still builds.** Copy what you deliver somewhere else and run the command once: a file left in an audit or work folder stops the next person.
- Inputs next to it, paths from the script's folder, versions of Python and Blender written once.

## Another colour, in one line

    RECOLOUR.update(side=(40, 78, 120), barrel=(150, 40, 30))        in model.py, 0 to 255, then round.py state.json --build

Any name of `COLORS` or `MATERIALS`, any path. On a textured model the grain, the cracks, the chips and the rust stay, only the matter changes: a black iron cannon came out red on blue wood in 9 seconds. The colours read on the picture are never overwritten: take the line away, the 1:1 is back. Never run `lift.py` to change a colour. Two things share a matter and only one must change: give it its own name BEFORE `lift.py all`.

## The colours and the shade

- The model carries clean colours only. Its light is in the scene and in `light.npz`, tied to one export: after a change it is left out until it is carried over.
- **Textured model (`lift/`)**: a part made longer, wider or moved keeps its picture and its light, nothing to run. A part built again with another number of points gets a plain sheet, and says so.
- **Flat colours**: `face_paint.py` is for the first 1:1 only. After a change of shape use `repaint.py`: it carries the accepted shade face by face, in seconds, without reading the reference. Painted again from the picture, horns made 25 % longer took the pink of the sky behind them.

## Hand over

    python scripts/edit_card.py out/model.glb out/MODIFY.md --build "bash change.sh trial" --source build.py --colors colors.json --scene out/scene.blend

Add with `--note` what the card cannot guess: duration, names of the colours, traps. It lists every part with its triangles, size and line in the script, and what must follow each kind of change. A part NOT FOUND keeps the gate closed: name it.

## Change a replica

1. Copy the folder. Read `MODIFY.md`, then only the block of the part.
2. Say what makes the character recognisable (two or three things) and keep them, unless the request is about them.
3. Colour: `RECOLOUR`. Shape: change the value. Then `round.py state.json --build`; flat colours and a new shape: `repaint.py` with the accepted model and its `light.npz`. No `face_paint.py`.
4. Compare with the accepted render: everything outside the changed part and its shadow must be identical, `two_way.py accepted.png new.png mask.png out-folder`.
5. Attachments, pivot, bone, holes, ground shadow, triangle count.
