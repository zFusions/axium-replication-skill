# Fast: the 1:1 first, then the clock

Resemblance first, time second. This page only removes work that never made a model closer to its picture. The tools exist: write none.

## Why the last models missed the 1:1: close each line BEFORE building

Five models, five times "almost". Never one big fault: always these, and each one was cheap at the start, dear at the end.

| Missed because | So, before the first mesh |
|---|---|
| a limb hidden behind a shield, built only as far as the picture shows it: it floats from behind | `"behind"` written for each limb: where it goes IN ([back](back.md), part 1) |
| small irons built from a small picture: a ring bar half as thick, links too thin | enlarge, then write the thickness in px of every bar, ring, strap, link, tooth |
| flat sides guessed: round where the picture has 12 corners | count the corners on the enlarged picture, write the number beside the part |
| a dark patch painted, or a hollow left flat | each dark or light patch gets ONE word: shape, material or light |
| lamps found by their strength alone, 30 degrees off, then corrected by paint | place first (shadow edges, highlights), strength second |
| texture drawn by hand, "not the same at all" | taken from the picture, `lift.py`; flat colours: read in numbers, face by face |
| faults listed at delivery, though all could be fixed | whole list, ONE edit, then show; keep only the impossible, with its reason |
| a good number believed: grain 100 % with the grain at the wrong place, score 4.0 with chains too thin | the enlarged pair decides, part by part, the smallest first |

What no work gives back, say it once: detail smaller than a pixel of the picture, and the hidden sides.

## Which path?

`--start` proposes it, [route](route.md) decides it: four questions answered on `first_look.png`. In short, one surface enlarged 4 times: **one flat colour or a soft gradient per face**, satin plastic with its pale blurred shine too: path A. **Grain, scratches, rust, cracks**: path B. **Panels that mirror something with an edge** (car, chrome, phone): path C.

**Mixed object** (wood and plastic, painted steel and rubber): the matter that covers the most pixels decides the path, for the whole model. On path B every matter gets its own line in `MATERIALS` with `tex=`, plastic and rubber too: never `COLORS` beside it, their hidden sides would mix.

Commands run from the work folder; `S` is the `scripts` folder of this skill, `B` is `blender -b --factory-startup --python-exit-code 1 -P`.

## All three start the same way

1. `python S/round.py state.json --start picture.png`. Read its answer: size, risky content, surface, path, tools of this computer. Open `first_look.png`, write `"route"`. It says ENLARGE: [do it](enlarge.md) in the background, go on with the original. Inventory written, ask again with `upscale.py picture.png big.png --judge --parts state.json`: bolts, links and rings are traced on the enlarged squares.
2. Look: `python S/trace.py grid picture.png picture.png x0,y0,x1,y1 zone.png 20`, 4 to 6 zones, all in one command. A zone under 130 px comes out enlarged by itself, the original beside it. Fifteen main parts in the inventory, with `"fine"` for what is inside the five largest. The small parts are added by `kit.py state` later.
3. Camera, see the table of SKILL.md, step 1. An error over 1 px here is paid on every part after. An ESTIMATED one is accepted for a character: say it at the delivery.
4. `"depth"` and `"behind"`: how thick, where each limb goes in, what is seen from the back. In doubt on who is in front: `python S/route.py depth picture.png state.json depth.png`. Then `python S/gate.py state.json mesh`.
5. `model.py` in ONE go, all parts, thickness and back included. Things that turn round (barrel, wheel, ball) with `turned`, boards with `prism`, small irons with `wire` `hoop` `stud`, a phone cord or a spring with `coil`. Material names a person would say (`paint`, `leather`): they will ask for another colour by that name.
6. `python S/kit.py preview model.py p.png box box box 6 --lines`, all the zones you doubt on ONE sheet, and the whole `python S/kit.py preview model.py p.png`: seconds each. `OUTLINE Body, left side: 4.7 px inside the picture along 174 px, box [...]` is the list to correct, worst first, until nothing is over 1.5 px. One number per part (`edges.py`) hides a handle that is too thin. **No Blender before that.**
7. First `python S/round.py state.json --build`: read `COST`. Over 20,000? `DETAIL.update(off=.85)`, now, not at the end. Look at `clay/`, then `gate.py state.json color`.

`scene.json` was written by `--start`: even light, plain background. Put the sun and the floor, or the lamps, in it: its format is at the top of `scene.py`.

## A. Flat faces

Sun and lamps (`round.py state.json --light` solves their strength), base colours (`TINT` gives the value to write), `round.py state.json --build --layer`. The layer reads each face, then `exact.py` each pixel (12 seconds, inside the round): sockets, worn edges, cast shadows come alone, do not paint them. `SHINE`: a pale shine over a strong colour, added by the scene. `WRONG COLOUR`, `PALE BUT SHARP`: light cannot explain the picture there, a colour, an outline or a label to correct in `model.py`. `COLOURED LAMPS` on a subject of one strong colour: put the lamps back, `--light --neutral`. Then only small corners: `small.png`, hands, rings, collar, count the flat sides. This is where a toy is refused.

## B. Wood, iron, stone, cloth

1. Three to five lamps in `scene.json`, where the highlights say. Then `python S/lift.py all state.json build unwrap`, half a minute: the shapes that `lamp.py` needs.
2. `python S/lamp.py lift camera.json edges.json`: the exact place of the main lamp, from the shadow edges. Then `round.py state.json --light` for the strengths.
3. `python S/lift.py all state.json`, one command, in the background, 5 minutes. Read `GRAIN` (.75 and more on the main matter) and `PICTURES` (1.5 points per pixel and more on what is seen). Look at `lift/matter.png` alone: a shadow left in it means a lamp at the wrong place. Do not touch the texture by hand, except ONE line the eye goes to.
4. `python S/round.py state.json --build`. No `--layer` on this path: `lift.py` writes its own, `exact.py` finishes it.

## C. Smooth and shiny

1. `panels.py` for the body: ONE skin, then the gaps cut in it.
2. Lamps from the highlights: `highlight.py`, then `round.py state.json --light` for the strengths. The window and the sky that the paint shows: `"sky_image"`, `cards`.
3. Metal or not, how rough: `material_fit.py`, once, then `--light` again.
4. Rich parts one by one: `fit_look.py`.
5. Tint and reflections last, in ONE round: `reflect.py`. No `--layer`: it would freeze reflections.

[Realistic](realistic.md) has each command, `evals/car/sources/` the blocks to copy.

## All three end the same way

`round.py state.json --final`, the exam of `evals/README.md`, `gate.py state.json final`, the three boards looked at, `round.py state.json --deliver folder`.

## The plan of twenty minutes

| Minutes | Do | Late? Cut this |
|---|---|---|
| 0 to 4 | `--start`, 15 main parts, camera, sun or lamps | small parts wait for round 1 |
| 4 to 11 | `model.py` in ONE go, then `kit.py preview` two or three times | small details of the back wait for round 2, never its shape |
| 11 to 18 | three rounds at most: whole list, one edit, one command; **the first `--final` as soon as round 1 is corrected**: its pairs and eight sides find the most faults | everything invisible at normal size |
| 18 to 20 | `--final`, the three boards, what still differs | nothing |

Never reached yet: 58 minutes is the best so far. Say the real time, do not promise twenty. Known costs on a busy computer: `lift.py all` 5 minutes, `--final` 3 min 30, one full round 2 with everything, `--quick` under 1.

## Where the time really goes

Measured on a storm lantern, glass and dark bronze, 2 h 44 on a laptop of 6 cores without a graphics card: **132 minutes waiting for the computer, 32 minutes of work.** About 90 of the 132 were the light of the metal and of the glass, computed eight and ten times; once each takes about 10 minutes. The shapes took 20 minutes.

So the clock is not won by working faster, it is won by **not computing the same thing twice**:

1. **A matter never done before** (glass, dark metal, fur): prove the method on ONE small part, `samples=8`, before the whole model. Three wrong ideas cost three minutes instead of thirty.
2. **Shapes closed before the light.** The auditors looked after the first full light, found wires too thin and a loop cut short, and everything was computed again: 45 minutes. On a long matter, start them on the grey clay, for the shapes only.
3. **No full run for one stain.** Write it down, go on looking, launch once for the whole list.
4. **A part that is good is closed.** Opened again only for a fault seen at normal size. "The glass is good" said three times is two runs too many.
5. **What is hidden under a part** (wires on glass, cap on a tank) is filled before the first boards, not seen on them.

**A graphics card** helps the pictures drawn by Blender, about two thirds of a final round: `REPLICATION_GPU=1` before `round.py`, off by default. Read `RENDERED BY` in the log; a card that Blender refuses falls back on the processor.

## Never again

| Seen | Now |
|---|---|
| cracks and stains drawn by hand, 73 minutes | `lift.py all` takes them from the picture |
| lamps found by strength alone, 30 degrees off | `lamp.py` on the shadow edges FIRST |
| eight small scripts to crop and enlarge | alone: `trace.py grid`; beside the render: `pairs.py picture.png render.png --look sheet.png box box gain=1.6` |
| 36 patch scripts, one per correction | the whole list in ONE edit of `model.py`, one round |
| three rounds for nothing (score 4.05, 4.15, 4.07) | NOTHING GAINED once: stop, show |
| 52,220 triangles brought down at the end, 39 minutes | `COST` at the FIRST build |
| files copied and private paths searched by hand | `round.py state.json --deliver folder` |
| `--final` to check a small thing, or kept for the very end | `--quick` for small things. Three `--final` in all: one early for its list, one when that list is empty, one in hand |

## While the computer works

The head is free. During a round: write the list of the next one from the enlarged pairs of the last. During `lift.py all`: the back, the groups. During `--final`: the audit report. Every command over a minute goes in the background. On Windows a bare `bash` started by a script opens WSL, where `C:/` does not exist: start `blender.exe` or `python` directly.

**One message, several tools.** Files that do not depend on each other are read together; five crops go on one sheet; a script and its test run in the same command.

## When is it finished?

All four:
1. at normal size, side by side, one hesitates;
2. enlarged 4 times, the face, the emblem, the thing the eye goes to is the same, and each `"fine"` line is there;
3. from the back and the sides nothing floats, nothing is plain, no hole;
4. `gate.py state.json final` says PASSED, under 20,000 triangles.

**Nobody can answer** (night, agent alone) and the third `--final` is done: `gate.py final`, `--deliver`, and the message lists what still differs, its place, its cause. A late correction stays beside, named. Never `--shown` with words nobody said.

One missing: go on, whatever the clock says. All there: stop, even if a score could still go down by 0.1. What still differs is written in the message, with its place.

**Then offer ONE next step**, the most useful, never a menu: put it in a game (`LIGHT.md`, with their agreement), another picture of the same family (reuse `model.py`), or animation once the shape is accepted.
