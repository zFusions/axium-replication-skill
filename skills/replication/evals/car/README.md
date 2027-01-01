# Finished example: a car, shiny panels and glass

Picture made in Blender for this test, a car of no brand. `side_by_side.jpg` is the level to reach: at normal size one hesitates. **19,765 triangles in all.** Open it before a shiny or realistic subject, then `progress.jpg` (six stages of the wheel, the headlamp and the wing).

| File | What it is |
|---|---|
| `reference.jpg` | the picture given |
| `model.glb` | the model, checked by `roblox.py`. 95 objects is too many: join what never moves apart, 5 to 22 is the rule |
| `sources/` | `wheel.py`, `headlamp.py`, `front.py`, `surf.py` to reuse: copy, change the sizes, never write them again |

## From 288,234 triangles to 19,765

The accepted version was fourteen times too heavy. Mean gap to the picture 3.1 of 255 before, 3.5 after, whole picture.

| What | How | Triangles |
|---|---|---|
| body, doors, bonnet, roof, glass | crushed by `budget.py` with `at=`: a wide smooth panel keeps its reflections | 10,599 |
| wheels, headlamps, lamps, mirrors | crushed, they broke (hexagonal tyre, crumpled lamp): built again with fewer sides, `sides_for` on the seen side, 14 on the hidden side | 9,166 |
| tread of the tyre | was geometry, 15,600 per tyre; now a picture, `wheel.tread()`, 528 | |
| corners of the windows, grid of the intake | first crushed too far: seen at once. Paid by the far side of the car | |

Still lighter than the accepted one, seen at 2 times: corners of the windows cut in three, bars of the lower intake, a thin light patch on the ground behind the front wheel.

Known reserves: wheels short of detail, reflection of the cone, headlamps.

## What moved it, out of thirty versions

Mean gap to the picture, of 255: first try 11.6, version 16 (refused) 9.8, version 30 (accepted) 5.1.

| Move | Gap | Real cost |
|---|---|---|
| sizes of the wheel, lamp, grille read by `fit_look.py`; ground and wall measured | 9.8 to 8.0 | 2 to 3 minutes of computing per part |
| sun solved on the post, not on the car; rear rim turned over its whole repeat | 8.0 to 7.6 | minutes |
| tint and reflections solved together by `reflect.py`, after everything else | 7.5 to 5.9 | 45 seconds, the first round does nearly all of it |
| one fit per glass instead of two added | windscreen 8.8 to 5.8 | minutes |

Everything else, more than half of the versions, changed nothing one could see. Ten hours went into it; the useful computing adds up to 15 or 20 minutes.

## What it hid

The colour gap went down while the detail went away: fine contrast of the eye of the headlamp 1.07 in version 16, 0.64 in version 30; front rim 0.95, then 0.84. The fit preferred a grey blur to a sharp line one pixel off. `fit_look.py` and `round.py` now measure the detail too. Look at `progress.jpg`, third row.

## To drive it: the inside and the rig

`rig.json` (31 joints that move) and `sources/inside.py` (cabin, engine bay, boot: 4,218 triangles) belong to a second version of this car, 19,741 triangles with its inside; its outside had to be made lighter than `model.glb`, a little more faceted on the wings. `inside.jpg` shows it. The names of the outside are the same.

What the inside says: a small British hatchback, so one big clock in the MIDDLE of a dash in body colour, thin three-spoke wheel, low seats in two tones with lengthwise pleats and light piping, bent gear lever, window handles, a boot lid that drops down like a tray. Taken from photos of that family; the picture shows none of it, and it is said.

The first inside was ugly, and it is not the goal. So: a [plain base](../../references/inside.md), 10 to 15 % of the triangles, set aside first, every part of it in `"simple"`, no picture of it sent; doors and glass cut as things that open, wheel arches closed at once. Tried with the steering at its end, the brake disc went through the arch: it was moved in by 10 cm.
