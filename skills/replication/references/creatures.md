# Creatures, pets, faces, hands

One page for everything alive. Tools: [kit.py](../scripts/kit.py) for the shapes, plus `mouth.py`, `hand.py`, `wrap.py`, `facets.py`, which return `verts` and `faces`: `add("Paw_R", *given(part, "fur"), parent="Leg_R")`. Hair and fur: [hair](hair.md). Budget: 5,000 triangles for a small pet, under 20,000 for anything.

## 1. What makes THIS one recognisable

Write three things before the first point: "wide flat head, eyes low and far apart, one bent horn". The model may lose anything but these. Then measure on the picture, in heads (one head WITHOUT ears, horns or hat = the unit): height of the body, width of the shoulders, length of each limb, gap between the legs, place of the eye line.

**Three marks shared by every view**: eye line, ground under the feet, and a third one (belt, base of the neck). They agree on every view before any detail.

**The style decides the volumes.** What gives it away when it is wrong:

| Style | Keep | Wrong at once |
|---|---|---|
| Facets | large planes, clean edges, one tone per plane | noise of small triangles, smooth potato |
| Blocky | boxes with small bevels, straight limbs | round cheeks |
| Chibi | large head, short limbs, tiny hands | adult body made smaller |
| Soft toy | round volumes, two or three hard edges | black bands where parts touch |
| Voxel, studs | one grid for the whole body, [styles](styles.md) | head and paws on two grids |
| Drawn outline | line of even width, broken where the drawing breaks it | a line that follows the camera |

## 2. The body, on its bones

Trace the empty spaces too: under the belly, between the legs, between arm and body. They say as much as the outline.

| Body | Points to place first |
|---|---|
| Four legs | spine, rib cage, pelvis, elbow, knee, hock (the hind leg bends twice), air under the belly |
| Two legs | hips, chest, head, then knee and elbow slightly bent, feet that touch the ground |
| Wings | root on the shoulder blade, elbow, wrist, tip; the valleys between feathers or fingers |
| Long or coiled | stations along the middle line, radius at each, no two turns inside each other |
| Floats, swims | centre of mass, then what trails behind it |

Sections where the outline changes: muzzle, cheek, jaw, throat, shoulder, chest, belly, hip, root of the tail. A `loft` or a `tube` through them, more rings where it turns, none where it is straight. Body, neck and head go into each other by 10 %: no seam seen from the side.

Order: hips, chest, head, limbs, face, then what is laid on top. The face is the first thing FINISHED: nothing is repeated before it is right.

## 3. The face

A gap of one pixel here changes the character. Enlarge the head 6 to 9 times, trace on it.

- **Eye**: a socket (a real hollow, [shapes](shapes.md)), the ball or plate, upper lid, lower lid, each a piece of its own. Four points per eye: inner corner, outer corner, top, bottom; the highest point of the upper lid is rarely in the middle. A round eye turned away is an ellipse, width x |cos| of the turn: put the disc on the surface of the head, never facing the camera. Judge the shape with the glow removed.
- **Mouth**: upper lip and lower lip traced in the views that show them, then the muzzle is fitted to the mouth, never the reverse. Two views: `mouth.merge(side, front)` gives the 3D line and says where the drawings disagree. One view: `on(x, y, depth)` with the depth of the muzzle, corners further back. The corner belongs to both lips and counts once.
- **Teeth**: count the tips you see. `mouth.teeth(rail, count)` spreads them along the real length of the gum, so they tighten round the bend by themselves. Root sunk in the gum, tip in the direction of the picture, no two of the same size unless the picture says so. Never in front of the muzzle, never floating.
- **Expression**: tilt of the brow, of the lids, of the corner of the mouth, in degrees, on the picture then on the render. Half closed eyes are a lid, not a smaller eye.
- **Ears, horns**: root buried, thickness, the inside of the ear is a hollow. Points for the length, the curve seen from the front AND from the side.

## 4. Hands, paws, claws

"The hands are not the same" came back on three models out of five. Finger by finger:

- Count the fingers, then for each: width, length of each segment, bend. Two segments are enough at toy size, three on a large hand.
- `hand.hand(knuckle, down, back, palm, fingers, thumb=...)` builds palm, fingers and thumb from those numbers, in closed pieces. The thumb is traced (`path`), not guessed. Turn of the hand seen in front: yaw about atan(width of the visible side / width of the palm).
- Between thumb and palm there is an open V. Look for it: when it closes, the hand becomes a mitten.
- A fist: four steps of brightness are four fingers. Each corner of its outline is a point.
- Paw: 3 or 4 toes, the middle ones ahead, claws leaving from the top of the toe. `hand.rod` for a claw: path, widths, last one near 0.
- What it holds is built first; the fingers close around it.

## 5. What it wears

- Strap, cuff, belt, collar: `wrap.band(V, F, centre, axis, width, gap, wall)` cuts the real limb and keeps the same clearance all round. `wrap.studs(loop, count, centre, axis)` spreads its rivets.
- Armour in layers: body first, whole; then each plate as a closed piece with its thickness, laid at a constant distance (`pad` on `surface(...)`), the edge of one covering the start of the next. A plate that is flat takes ONE depth rule, a folded one is cut at the fold.
- Marks (stripes, spots, scars, tattoos): list them per view, then `python scripts/marks.py plan.json out` finds those the model lost. Drawn in the atlas by 3D place, not by a projection from the front that stretches on the sides.
- Painted crystal, ice: one value per facet, read on the picture; `facets.py` reads the seen ones and makes the hidden ones in the same manner.

## 6. Mane, crest, spines, fringe

Count the tips AND the valleys. For each lock: width at the root, length, bend, how much it covers the next. Valleys open to the skin, roots inside it. Same rule behind, seen from the back: same size, same ridge, same dark root and light tip. Details in [hair](hair.md).

## 7. Look before the paint

1. `kit.py preview`: front, side, back. The side: does the belly have air under it, is the head as deep as `"depth"` says?
2. `kit.py sides model.py out.png Head`, then each hand: joints, floating teeth, lids.
3. Same three things of step 1 of this page, in grey, small (256 px): still this one, or any other animal?
4. Mirror only what is alike on both sides: a pose, a wink, a broken horn are not.
