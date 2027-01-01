# The rig: the model can move like the real thing

Every finished model leaves with a rig: real bones where the real thing turns, folds, slides or bends. **No animation in it**, unless the person asks: at rest the rigged file is the model, to the point. The person must be able to animate it without a surprise: nothing tears, no leg enters the belly, no sword the head, nothing empty is uncovered.

Two moments. **Part 1 is done BEFORE the first mesh**: it decides where the model is cut and what is built inside. Parts 2 to 5 come after gate `final`, 5 to 10 minutes.

## 1. Before the first mesh: how does the real one work?

Written in `"use"` of `state.json`, gate `mesh` wants it. Four questions, in this order:

1. **What is it, exactly?** Not "a cannon": a ship's cannon on a wooden truck. The exact kind decides the mechanism.
2. **How does the real one work?** Start from the hand, the foot or the engine and follow the force to the end: *finger, trigger, switch, motor, spindle, chuck, bit*. Everything the force goes through moves; everything that holds it does not. Not sure: look for a photo, an exploded view or a video of the real one on the Internet, and write its address in `"checked"`. Never from a vague memory.
3. **What is it for, here?** The person's words. A decor on a shelf, a thing that opens, a car to drive: not the same model. Not said: write "not said", make the joints the thing has by nature, and leave closed what would need an inside.
4. **What will show when it moves?** Behind the door, under the hood, in the barrel, under the helmet, at the bottom of the elbow: a finished thing, or it stays closed and it is said. An inside that the picture does not show is a plain base, never put in a picture: [the inside](inside.md).

Then cut the parts by that answer: one closed part per thing that moves, whole even where it is hidden, its end going INTO what carries it. A drill whose chuck is welded to the body cannot be saved by a rig.

## 2. What moves, what does not

Three tests for each part:
- **Does it move in relation to what carries it, in the real thing?** No: it is `"still"`, with the reason. A brake caliper sits on the wheel and never rolls. A muzzle ring follows the barrel, it has no joint.
- **How?** Turns on an axle, folds on a hinge, rolls in a ball, slides on a rail, bends (cloth, flesh, rope), hangs.
- **What does it take along, and what must move first?** The door takes the glass, the handle and the mirror: `"on"`. The wedge comes back before the muzzle rises: `"needs"`.

| Thing | Moves | The trap |
|---|---|---|
| Drill, screwdriver | chuck, jaws and bit spin TOGETHER on one axis; trigger slides 5 to 8 mm; torque ring clicks round; battery slides out; direction button slides across | the bit turning alone in a fixed chuck |
| Cannon | barrel rocks on its trunnions, not at its middle nor at its back; wedge slides under the breech; wheels turn loose on a fixed axle; aimed aside by turning the whole truck; recoil rolls the wheels | wheels that turn without the truck moving, or with their axle |
| Car | front wheels steer on a knuckle, THEN roll on it: two joints, one in the other; caliper steers, never rolls; steering wheel turns about 14 times more; doors at the front edge, glass, mirror and handle with them; glass goes down INSIDE the door, along its own curve; seat slides, its back tips; bonnet, boot, wipers, pedals, needles | one joint for steer and roll: the wheel wobbles |
| Tank, digger, crane | turret turns, gun rocks in it; boom, stick, bucket: a chain of hinges, each cylinder follows both its ends; tracks go round | cylinders that come out of their tube |
| Helicopter, plane, fan | mast, hub and blades together, blades flap a little; tail rotor on its own axis; ailerons, elevator, rudder hinged at their front edge | the blades alone, the hub fixed |
| Gun | trigger, slide or bolt straight back, magazine down along the grip, hammer, selector | slide going back at an angle |
| Sword, axe, hammer | nothing: `"still"`, and its origin in the grip; flail, whip, nunchaku: chain | bones for the pleasure of it |
| Bow | both limbs bend, the string is held at both tips and pulled at its middle | the string that does not follow the tips |
| Door, chest, box | hinge on the EDGE, at the pin that shows; lock and handle; what is inside | turning around the middle of the panel |
| Lantern, bell, sign, chain | swings from the hook, link by link, each link stiff. Cord, strap or chain held at BOTH ends: one joint, its axis is the line from end to end | bending iron |
| Clock, machine | hands on one axis; meshed gears turn opposite ways, speed = number of teeth of the other | gears that go through each other |
| Character | hips, chest, neck, head; shoulder, elbow, wrist; hip, knee, ankle; jaw, eyes when they are parts; hand closed on what it holds | elbow and knee folding backwards |
| Four legs | the front "knee" is a wrist, the rear one that bends backwards is a heel | human legs on a dog |
| Wing | shoulder, elbow, wrist, feathers behind; bat: long fingers that close like an umbrella | one stiff board |
| Tail, hair, cape, scarf, antenna | chain of 3 to 6, stiffer at the root | one bone in the middle |
| Tree, house, rock, statue, food | often nothing. Say so in one line rather than invent a joint | a rig that means nothing |

Not in the table: question 2 again, with a real picture.

**Ranges of a human**, smaller with armour, short limbs or a big head (degrees): head turns 70, nods 45; chest turns 35, leans 25; shoulder rises 170, goes back 45; elbow folds 0 to 140, never backwards; wrist 70; hip forward 110, back 25; knee 0 to 140; ankle 25 up, 45 down. A toy keeps its own: `--limits` says where it hits.

## 3. Where each joint goes

- **Hinge, axle**: at the metal pin, on the edge, never in the middle of the part. Wheel, chuck, fan: `"spin": "auto"` finds the axis on the shape itself, and says `WOBBLES` when the part is not round about it.
- **Shoulder, hip**: the middle of the ball, INSIDE the body. **Elbow, knee**: the middle of the thickness, at the crease. The line shoulder, elbow, wrist bends slightly the right way, or `"toward"` says it.
- **Neck**: base of the skull, not the middle of the head. **Jaw**: under the ear, not at the chin.
- **Chain, tail, cape**: starts where it is held.
- **Stiff or soft**, `"soft"`: metal, wood, bone, armour do not bend: `.15`, or a part of their own. Flesh `.6`, cloth and rubber `1`. One part made of iron AND leather that bends: cut it in two.

## 4. The commands

    python S/rig.py out/model.glb rig.json --draft --state state.json        every part and a guess; each ? is a decision of yours
    python S/rig.py out/model.glb rig.json out --limits --state state.json   how far each joint goes before it hits
    python S/rig.py out/model.glb rig.json out --limits [--state state.json] FIRST: how far each joint really goes, what meets what when all move; 15 to 40 seconds. Set the ranges with it
    python S/rig.py out/model.glb rig.json out --fast                        checks and poses.png, 20 to 40 seconds. Repeat until 0 problem
    python S/rig.py out/model.glb rig.json out --state state.json            board, film, script: 3 to 5 minutes

`rig.json` is explained at the top of `rig.py`. Finished ones to copy: [car](../evals/car/rig.json), [cannon](../evals/cannon/rig.json), [skeleton](../evals/skeleton/rig.json), [knight](../evals/knight/rig.json), [toy magician](../evals/mage/rig.json) (hat that comes off, cape).

**Names.** While building, left and right are those of the picture. In Roblox `Left` is the character's own left hand, the driver's left: `"swap_sides": true` turns every name round in the rigged files, and `rig.json` is written with the names AFTER the swap. `SIDES` says when it is needed.

What it refuses: `HITS` goes through something it did not touch, `TOGETHER` the same with several joints at once, `WOBBLES` axis beside the axle, `COMES OFF` leaves its carrier, `FLOATS` holds to nothing, `EMPTY` opens on nothing, `STRETCHED` and `PINCHED` bad fold, `LEFT BEHIND` a hem, a cuff or a buckle that does not follow the cloth it lies on, `SAME AXIS` a part on the axle forgotten, `REST MOVED`, `TRIANGLES`, `PICTURE LOST` the sky of the lit scene is not beside it, all would come out pink. For each: **is the shape wrong, the place wrong, or the range too wide?** In this order. `"through"`, `"floats"`, `"leaves"` are for what is right in the real thing, never to silence a fault. A shape that is wrong is corrected in `model.py`, then `--final` again: never in the rigged file.

**Then LOOK, each picture**, because a check only finds what it knows:
- `out/rig/poses.png`, every joint at both ends: would the real one do that? Is the elbow the right way? Does the shoulder leave a hole?
- `out/rig/revealed.png`, what each opening shows: finished, right colour, or a black hole?
- `out/rig/film.png`, twelve moments of the film.

`"moves"`: two to five things it really does, several joints together: *aim, fire and roll back*; *turn left with the wheels*; *open the doors*; *strike, guard, step*. They prove more than joints one by one.

## 5. Several joints at once

Each joint alone is fine, and yet: arm up, elbow folded, and the axe is in the skull. An animator will do it on the first day. `rig.py` tries 700 poses anywhere in the ranges and every gesture of `"moves"`, step by step, on the REAL faces: where they cut each other, how long the cut is, how wide. It prints the pairs that meet, how often, and the two movements that cause it. What only rubs (free again when pushed by 1 % of the size) passes. `CROSS AT REST`: two parts are already in each other in the model; put them side by side, or say that it is hidden.

- **A gesture of `"moves"` that touches: refused.** Another way round: the elbow turns out, the torso leans back.
- **A pair over 15 % of the poses: refused.** Too often to be the fault of the animator. In this order: is the elbow or the shoulder at its real place? Is the thing held at the right angle (a sword at rest points away from the body)? Is the range that of a naked man under an armour (`--limits`)? Only then `"through"`, for a glove on its handle, a skirt on a leg, a helmet whose edge rests on the shoulders, **after looking at that pose from three sides**: clean to the eye, or not allowed.
- **Under that, it is life**: a real arm can also put a real axe in a head. Do not strangle the ranges for it. It is written in `RIG.md`, and `Rig.luau` holds it: `Rig.safe(pose, before)` stops the arm just before the contact and lets the rest go on; `Rig.check(model, animation)` reads an animation made by hand and says at which second something goes through something.

Good, measured on five models: 0 to 25 % of the poses with a contact, no pair over 8 %. At 70 % or more, the ranges are those of a wish, not of this body.

`Rig.luau` carries the same faces, only those that can meet, and does the same sum: tried outside Studio on 60 new poses per model, it answers like the check. **A doubt of your eye beats a 0 of the tool**: an axe went through a helmet in a picture while the first version of this check said 0.

## 6. What is given

`4-rig.png` (the joints, their range, the gestures) and `rig.mp4` are **always shown**, after the three boards: the real model, its materials, the lamps of the reference (`out/scene.blend`), 2,760 and 1,920 px wide. Open both at full size: blurred, dark or grey next to `1-compare.png` = not sent. A joint one cannot see from outside, or that opens on a `"simple"` part, is left out of the pictures by itself, its bones too, and told at the bottom of the board. In the zip: `rigged.glb` (bones), `parts.glb` (solid parts, when they must collide; only when nothing bends), `Rig.luau`, `RIG.md`. Say in one line each: what moves, what does not and why, what was reduced and why, what was never tried in Studio.

**Roblox**, [importer](https://create.roblox.com/docs/studio/importer), [rigging](https://create.roblox.com/docs/art/modeling/rigging): 4 bones at most per point; the root bone holds no point; a bone that moves no point is dropped unless *Keep Zero Influence Bones* is on; collisions do not follow bones, they follow parts; a pose set by script is not sent to the other players, each client plays it. `rig.py` and `RIG.md` take care of it. Tried in Play on an imported `rigged.glb` (18 bones, 19 parts, 67 ends): each bone turns by what is asked and carries only its own. Two traps it showed: a part that only shines arrives GREY, `Rig.luau` gives it its colour and Neon back, so paste it even when nothing will be animated; and a joint can obey and still turn the WRONG WAY. Look at every elbow and knee folded to its end, from the side, before giving the rig.

**Not wanted** ("just the model", a decor): `"rig": "not wanted: their words"` in `state.json`. **Nothing moves in the real one**: `"rig": "nothing moves: why"`, and say it.
