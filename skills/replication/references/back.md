# The sides the picture does not show

**Starts by itself.** As soon as one side of the subject is not in the picture (nearly always), this page applies. Nobody has to ask. The person puts the model in a game and turns around it: a perfect front with a flat, black or empty back is refused. Their words: "if behind has nothing to do with the front and it looks bad, that is serious".

**First: does this thing exist elsewhere?** A known character, a product, a common object: [look at its other sides](known.md) before deducing anything.

The front is copied, the back is **deduced**: same object, same maker, seen from the other side. Say in the delivery that it is deduced, and show it.

**A side that is shown is never deduced.** Turnaround, several photos, sheet of every side: each side is copied as strictly as the front and compared with its own picture ([scenarios](scenarios.md), first table).

## 1. Before the first mesh: walk around it in your head

This is a real piece of thinking, done in writing, not a finishing touch. A skeleton was a perfect copy from the front; behind, its shield arm started in the air, two hands away from the chest. The picture hid the shoulder behind the shield, so nobody had built one, and nobody had asked.

For every big volume, every limb, every held or worn thing, answer in `"behind"` of `state.json` (the `mesh` gate wants them):

1. **What does the picture hide of it?** Follow it with a finger until it disappears behind something. That place is a list of parts to build: shoulder, elbow, hip, neck, strap, grip, hinge.
2. **Where does it go IN, and how deep?** A limb enters the body by a quarter of its own width at least, or comes out of a sleeve, a collar, a boot. A held thing is closed in a hand. A worn thing goes all the way round. Two things that only touch look glued from the front and float from behind.
3. **What does someone standing behind see?** Name the parts from top to bottom, with their colour: nape, back plate, crossed straps, belt, back of the knees, heels.
4. **How is it closed?** Every shell that is open in front (helmet, hood, sleeve, skirt, barrel, wheel arch) has an end, a lining and a thickness.
5. **What would the maker of the front have added there?** One or two things of the same family as the front, no more: a second strap, the rivets that go on, the hem of the cape.

Then look at it with the same severity as the front. **Test: the person sees ONLY the back, would they believe it is the good side of another picture?**

### The hidden things people forget

| In front | So, behind |
|---|---|
| arm behind a shield, a cape, a cannon | whole arm: shoulder IN the chest, elbow, forearm, hand on the grip, straps on the shield |
| head in a helmet or a hood | the shell goes down to the nape, meets the collar, no slot on the side; under it a whole head, see below |
| hand holding a handle | fingers on the far side too, the handle goes on through the fist |
| cloak, scarf, collar | it goes round the neck and lies on the back; its end hangs or is tucked in |
| legs under a skirt or a tunic | hips and top of the thighs inside; from below, no hole |
| horn, spike, ear, tail | a root wider than the shaft, sunk in |
| object against a wall or on a table | the face against it exists, plain, with its feet or its screws |
| subject cut by the frame | the missing half built from the other one, said |
| wheel, axle, lid, door | the other end of the axle, the hinge, the thickness of the edge |
| flat picture, icon, card | a volume all the same, unless the person wants a card |

### What comes off hides something finished

The person takes the helmet off, in the exploded view first, then in the game. Under a skeleton's helmet they found a flat cap and a tube going down for ever: "a neck five hundred kilometres long, and above it that is not a real head". So, for each piece that comes off, build what it covers, in the style of what shows:

- **Helmet, hat, hood, mask** → a whole head: round skull from the brow to the nape, continuous with the face, about as deep as it is wide. A human or an animal with hair gets hair, short, in the colour of the brows or of the locks that show; nothing shows: the usual one for the character, and say it. A skeleton gets a bare skull with a crack.
- **Neck** → short: from the base of the skull to the chest, a third of the head at most. Half goes with the head, half stays in the chest, and they meet.
- **Cape, coat, armour** → the back or the chest under it, plain, closed. **Boot, glove** → the end of the leg or of the wrist, closed. **Lid, hood of a car** → what a glance inside meets, dark and closed.

It stays inside what covers it, nothing changes in the picture: `kit.py preview` says `POKES THROUGH`, with the place, when it comes out anywhere round the model. Look at it alone: `kit.py sides model.py out.png Head,Jaw alone`.

## 2. The four laws

1. **Same richness.** Behind, as many planes, seams, trims and colours as in front. `turn.py` prints BACK n %: under 65, not finished.
2. **Nothing new.** Only the materials, colours, motifs and way of cutting facets that the front already shows. A star on the chest may be repeated between the shoulders. A new symbol, a new colour, an extra weapon: no.
3. **The front does not move.** Everything added stays inside the outline seen by the camera. Compare the renders before and after: under 1 % of the pixels, and look where.
4. **It is an object, not a sheet.** Thickness decided before building, volume by volume: [thickness](thickness.md). No hole, nothing going through something else, nothing floating.

## 3. What is behind, by kind of thing

| Thing | Its back |
|---|---|
| Axe, sword, shield edge, key, wing, fin, coin | the SAME drawing on the other side: cross, stripe, rim, rivets. A shield: straps or a plain braced plate |
| Arm, leg, horn, tail, claw, tooth, neck | the relief goes round: the front mirrored, softened. Never a flat cut |
| Head | closed: back of the helmet or hair, the crown goes all the way round, the horns have a root |
| Torso with armour | a back plate cut like the chest plate, same trim. Straps and belt go round |
| Cape, coat, skirt, flag | the outside: 5 to 9 pleats, light and dark, hem, collar held by the shoulders. It hangs in FRONT of nothing: the body does not go through it |
| Creature | spine line, same scales or tufts, root of the tail, back of the ears, lighter belly stays below |
| Hair | locks from the crown down to the nape, same width, same tips |
| Car, truck, boat, plane | rear window, tailgate with its seam and handle, bumper at the height of the front one, lamps with the same ring as the headlamps, plate in a frame, vent, exhaust. Wheel arches complete on both sides |
| Gun, tool, instrument | the other side has the same screws, engravings, grip; the controls that exist on one side only stay on that side |
| House, shop, tower | a real rear wall: windows of the same model, a door or a pipe, roof finished on every slope |
| Furniture, machine, chest | plain panel IF the real object is plain there: frame, screws, hinges. Write why in `"back_ok"` |
| Chain, rope, belt, necklace | closes behind, or goes into something |

Not in the list: ask "how would the person who made the front have made the back?". A second picture of the same object, even poor, wins over any deduction. A known real object (car, weapon, building): look for its real back on the Internet, only as a guide for the layout.

## 4. Traps already paid for

- Back of a plate = copy of the outline, flat, one dark colour → a dark cut-out from behind → `solid(..., back=, relief=)`: the front relief mirrored, same colour for each face.
- **A dark colour in the shade is not a material.** The hidden side of a red cape is red, not the brown measured under the arm.
- A mirrored hollow comes out in front → limit the depth of the back to behind the front face.
- Black stain in the middle of the cape → the torso went through it → limit the depth of the body in front of the cape.
- Soles leaning → back points carried along the lines of sight → same height as the toe.
- Holes on the far side of the car → a mask drawn in the picture also cut the points hidden behind → every mask traced in the picture applies only to faces that look at the camera.
- Mask cut at the edge of the picture's outline → beyond the outline the traced line is not the object's line → carry on with the regular shape (circle of the arch).
- Small bars crossing the front after the back was built → the hidden pins of loose parts had taken another way; the count said 0.8 % and passed → the pin now takes the way the camera sees least (PIN SHOWS: bring the part nearer), and every changed spot of the front is LOOKED at, enlarged.
- Visor, guard, collar, strap that stops in the air on the side → built as far as the picture shows it, then cut → carry it on until it goes into the next part or meets itself behind, then look with `kit.py sides model.py out.png Part`.
- **Arm floating behind a shield** → the check measured the smallest distance to the body, one corner was enough, and the eye judged views of 200 px → `parts.py` now measures how WIDE the contact is (`its root is n % of its width: FLOATS from behind`), and `round/<n>/roots.png` shows every joint large, from the side the picture hides.
- Sleeve or arm cut square against the tunic, slot open on the side of a helmet → both seen for the first time on `roots.png` → a short sleeve that goes in, a shell that overlaps the next one.
- Plate, lamp or badge floating behind → take the point AND the outside direction on the surface, push it in by a few millimetres.

## 5. When, and how

- **Building** (minutes 4 to 11): write the back of each part with its front. Later costs three times more.
- **Every round**: `round.py` writes `round/<n>/roots.png`: each part with what holds it, large. For each: does it go IN, or does it only touch? Then `round/<n>/turn.png`, eight views, neutral studio. LOOK at BACK, back left, back right, left, right, top. One correction list, one edit.
- **At the end**: one verdict per view in `round/<n>/turn.json`, what is seen and not "ok". Gate `final` (P14) stays shut without them. `out/turn.png` is for you, neutral light; the person gets `out/3-sides.png`, the same sides in the light of the picture. Picture taken from an angle: write `"front"` in `state.json`, or "Front" is not the front.

Look for: a flat dark area, a hole, a part going through another, something floating, a side thinner than a hand, a drawing present in front and absent behind, a colour that does not exist in front.

What opens or comes off, and what one finds behind: [the inside](inside.md).
