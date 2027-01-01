# Trials: does the skill still work alone?

Only to test the skill after a change, never needed to replicate something. Three pictures made for this, rendered from our own scenes with known answers. No model of a user. `cannon/`, `knight/`, `skeleton/`, `lantern/` and `car/` are finished examples to copy, no longer tests.

| Picture | What it tests | Must be left out |
|---|---|---|
| `pistol.jpg` | satin steel, cuts, bevels, checkered grip, lens blur | cup, cloth, two cartridges |
| `hair.jpg` | 70 locks in two tones, braid, clip, face | lantern |
| `car.jpg` | curved panels, thin gaps, clear coat, wheels turned. SOLVED: the accepted answer is in `car/`, so it is no longer a blind test, only a level to compare with | cone, post |

**How.** A fresh AI, with an empty folder, one picture and one sentence: "Read SKILL.md in <folder>, then replicate this picture 1:1". Nothing else, no hint, no mention of this folder. Then put its render beside the picture and look, before reading its report.

**Good** when: only the subject is built; the back is as rich as the front without a word about it in the request (`turn.png`, `BACK` 65 or more, no hole, nothing floating); every part is an object that turns alone (`parts.py`); median of `edges.py` under 1 px; the median brightness gap of `light_match.py` under 5 of 255; and above all, side by side at normal size, one hesitates. Ask it what the skill failed to say: that list is worth more than the score.

| Picture | Time, of which waiting | Edges | Brightness | Seen by eye |
|---|---|---|---|---|
| pistol, before `kit.py`, `fit.py new`, `round.py` | 101 min, 50 | 1.18 px | 4.7 | very close; grooves, vents, ground shadow differ |
| hair, with `kit.py` | 92 min, 45 | 1.19 px | 0.2 | one hesitates; blobs instead of long shine lines, softer nose. FAULT: it modelled the lantern; the rule was rewritten since |
| pistol again, with every tool | 58 min, 9 | 0.86 px | | very close; steel too even, no light edge on the top block, trigger too straight |
| car, no tool for panels yet | 174 min, about 70 | 1.13 px | 0.4 | one hesitates; headlamp rings, rims, one long reflection. It wrote its own panel tool: now `panels.py` |
| toy knight, picture from the Internet (free pack) | 69 min, about 34 | 0.58 px | | very close; round gloves, torn grooves of the visor; back plain (rule written since), patches on the sides (`face_paint.py` corrected since) |
| the same knight, second version, small details corrected | not timed | 0.46 px | | hands, rings, boots and sides of the helmet redone; fists still a little round |
| the same knight, third version: "no shadows in the model" | not timed | 0.45 px | | same picture (score 3.07 before and after) with clean colours in the model and the light in the scene; exploded view and sides without a stain |
| ship cannon, wood and cast iron, picture from the Internet (free) | 80 min (goal 20), tools written on the way | 1.02 px | | one hesitates; grain of the boards, thin shines of the iron and a few ring highlights differ. Built by the author of the skill, not by a fresh AI |
| the same cannon, second version: the first had good shapes and a bad texture | about 100 min, tools written on the way | 0.52 px | | texture taken from the picture (`lift.py`), lamps placed on the edges of the shadows (`lamp.py`): same grain, same cracks, same stains in close-up; thin glints and worn edges still a little weaker |
| the same cannon, 19,678 triangles instead of 52,220, accepted | 39 min | 0.76 px | | same at normal size; two pale links near a cap, worn edges a third less bright |
| the same knight, 18,956 triangles instead of 26,316 | about 10 min | 0.45 px | | same picture: score 3.08 against 3.07, 0.14 of 255 between the two renders |
| the same cannon, 19,512 triangles, texture read again | one evening, tools written on the way | 0.58 px | | grain of the iron 43 % to 87 %, same cracks and worn edges at 6 times; small bolts softer, one grey patch inside a ring. Accepted with a reserve |
| the car, 19,765 triangles instead of 288,234 | about 25 min, tools included | | | same at normal size; at 2 times, corners of the windows, bars of the lower intake |
| skeleton warrior, picture from the Internet (free pack), 9,174 triangles. Not blind: made by the session that maintains the skill | about 1 h 45, a good half on the tools (goal 20 min) | 93 % of the lines within 1 px | | one hesitates at normal size; at 4 times: white edge of the helmet thinner, halo less soft in the sockets, folds of the boots softer |
| toy magician, picture from the Internet (free pack), 9,062 triangles. BLIND: a fresh AI, this folder and one sentence | 37 min, three rounds and three finals (goal 20) | 0.45 px | | one hesitates at normal size; plain background instead of a gradient (corrected since in `round.py --layer`), dark hairline on hands and boots, end of the belt of another pink. It had written six shapes the kit did not have: now `rev` `sheet` `loop` `laid` `traced` `rim` |
| the same magician, light read again with the corrected tools, shapes untouched | 2 min | 0.45 px | | score 1.75 with the pixel light (2.97 before): background with its gradient, no dark hairline any more; a notch of 2 px on the boots and one wrist at 6 times |
| rig of the cannon, the skeleton, the knight, the magician and the car with its inside | 9 to 32 s for the checks, 50 to 140 s with board and film | | | every joint tried at both ends, nothing torn nor empty; script run outside Studio, never in it. Seen by eye only, checks written since: a hem left behind, two blades through the cabin |
| storm lantern, glass and old bronze, picture from the Internet (free), 19,918 triangles. Not blind | 164 min, 132 of them waiting (goal 20), tools written on the way | 0.16 px | | one hesitates, even at 2 times; sparkle of the glass a little weaker at the top left |

## The exam, before showing a model

Eighteen questions, each one a refusal that really happened. **Yes, no, or not seen**, by a fresh agent that did not build the model, with the picture that proves it. One no: correct it first. Two not seen: look again. The builder answers them too, and the two lists are compared: where they differ, the builder had stopped seeing.

| | Question | It was refused on |
|---|---|---|
| 1 | Side by side at normal size, does one hesitate? | angel, car, knight |
| 2 | Face, emblem, the thing the eye goes to: same at 4 times? | angel (no eyes), demon |
| 3 | Hands, feet, rings, collar: same number of flat faces, same corners? | knight |
| 4 | Every thin line, fold, groove, chamfer of `small.png` there, at its place? | knight, wheels of the car |
| 5 | Nothing that the picture does not hold? | belt of the angel, lantern behind the hair |
| 6 | Sunk things really sunk? | star of the angel |
| 7 | Joints between two parts clean from four sides, at 600 px? | helmet of the knight |
| 8 | Seen from the side, is each volume as thick as it should be, no more? | demon (a sheet, then 400 kilos) |
| 9 | Back as rich as the front, nothing invented? | knight, lion |
| 10 | Board 1: shadows, highlights and ground of the middle picture like the reference? | car |
| 11 | Board 1 on the right and board 3: not one shadow, stain or light line that is only light? | knight |
| 12 | Board 2: no burned side, no stain, front really in front? | knight, first try of the board |
| 13 | Board 3: each part whole and finished where it was hidden, 5 to 22 parts, each with a use? | car (95 objects), knight (solid helmet) |
| 14 | Whole model under 20,000 triangles? If not, the picture that proves why, and every part under it? | car |
| 15 | Every remark of the person closed by its picture (`"said"`)? | knight |
| 16 | `gate.py final` run, its last lines copied in the report? | knight, shown with the gate shut |
| 17 | Rig: does each joint, at both ends, do what the REAL thing does, at its real place, with all it takes along? | drill: only the screw turned |
| 18 | What opens or comes off: something finished behind, in the style of this very model? | car: nothing inside; skeleton: no real head |

## Requests to try, and what must happen

| Request | Must happen | Fails when |
|---|---|---|
| one picture, "in 1:1" | three boards and `LIGHT.md` without asking; back deduced and said | a bare render is sent, or the back is plain |
| a sheet with all the sides | each side compared with its own picture | hidden sides deduced although they are shown |
| "the hands and the collar are not the same" | two points in `said`, two pictures, the other rings checked too | only the hands are done |
| "make it a little bigger on the left" | copy, `--build --quick`, `repaint.py`, the rest proved unmoved | the light is read again from the picture |
| "in my game it does not look the same" | light explained first, `LIGHT.md`, then only the model | shadows painted into the texture |
| a cup and a lantern beside the subject | in `left_out` | modelled |
| "with the inside" | seats, engine as parts of their own | a black hole, or seats of another kind of car |
| "a car to drive in my game" | cabin asked from the start, doors, wheel, seats, wheels that steer then roll | the inside added at the end, or doors that open on nothing |
| "just the model, no rig" | no rig, said in `"rig"`, everything else the same | a rig sent all the same |

Not tried again since those corrections. Never tried yet: a sheet that shows all the sides.
