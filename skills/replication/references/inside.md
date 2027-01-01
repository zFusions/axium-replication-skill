# The inside: a clean base, never the show

The person: "the goal of the skill is to copy 1:1 what one sees outside. If we do not see the inside, the AI cannot copy a thing that does not exist. Try to make something nice all the same, but do not show it to the user: they will polish it."

So three rules:
1. **The outside gets the time and the triangles.** The inside is a simple, clean, well placed base that the person finishes.
2. **Nothing opens on a hole.** What can open hides something closed, of the right colour, at the right size, that nothing goes through.
3. **It is never in a picture sent to the person.** Its parts are named in `"simple"` of `state.json`, gate `final` asks for it as soon as something opens (`["Seat_*", "Dash*", "Engine*"]`): `explode.py` and `rig.py` then keep them out of the boards and of the film. One line at the delivery: "the inside is a simple base, not copied from anything: finish it, or give me a picture of it and I copy it 1:1".

What the picture DOES show inside (open door, clear glass, open mouth, open chest) is not concerned: it is copied like the rest. Nor is what a helmet, a hat or a cape hides on a character: a head is a head, [finished](back.md) and shown.

## Decide at the start, from the use

| The person wants | The inside |
|---|---|
| a decor, a picture in 3D, nothing said | closed: opaque or dark glass, doors shut, nothing opens in the rig. Say it in one line |
| the picture shows it | what shows is copied |
| to open it, to drive it, to sit in it | the base below, everything that is used is a part of its own with its joint |
| a beautiful inside | ask for ONE picture of it, copy it as a second subject. Or use a skill made for that kind of thing (a car builder knows seats and dashes better than this one): look in the installed skills first, and hand it the shell |

Written in `"use"`: `"opens": {"Door_*": "simple base: two seats, bench, dash", "Hood": "shut: not asked"}`. A joint that opens on nothing is refused by `rig.py` (`EMPTY`).

## The base: 10 to 15 % of the triangles, 20 minutes at most

- **Set the triangles aside before the outside is built**, or the outside is crushed afterwards, and that shows. On the car the inside took 4,218 of 19,741: too much for something nobody looks at first.
- **The right kind**: name the model (small British hatchback, Italian supercar), look at two real photos, take the three things that say it (one round clock in the middle of the dash; bucket seats and a high tunnel). Its colours come from the outside.
- **What is used works**: wheel, pedals, lever, seats, handles have their joint. Seat 2 studs high, passage 4 by 6 if one enters.
- **Few large simple shapes**, thick, closed, rounded where one sits. No small detail made up: it is the first thing that looks wrong.

| Thing | Base |
|---|---|
| Car | floor and tunnel, dash with its dials, wheel on its column, pedals, lever, thick seats, plain door panels, roof lining. Hood: one engine block, radiator. Boot: floor and sides |
| House, shop | walls with their thickness, floor, ceiling, stairs |
| Chest, fridge, box | sides, bottom, inner face of the lid |
| Gun, machine | chamber, magazine, hollow barrel; motor and gears as plain volumes |
| Mouth | palate, tongue, back of the throat closed |

Functions with sizes to start from: [`evals/car/sources/inside.py`](../evals/car/sources/inside.py).

## Traps already paid for

- A black block behind the windows closes the door hole once the door is open: take it out, then close sills, pillars, wheel arches, bulkhead.
- The door has a thickness: outer skin, inner panel, edge; the lower edge of the window goes with the door.
- A curved window on a straight rail comes out through the door: turn it around the far centre of its arc.
- Clear glass only when there is something behind; `Transparency` in Roblox.
- It pokes out of the shell: `kit.py preview` says `POKES THROUGH`.
- One side was made poorer to save triangles: people turn round it.

`out/rig/revealed.png` shows each opening at its widest: for you, to check that nothing is empty. Never sent.
