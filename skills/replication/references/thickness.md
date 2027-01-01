# How thick: decided first, never added at the end

A picture from the front does not show the thickness. A body copied without thinking about it looks right in front and is a **sheet of paper from the side**. The person saw it at once on a finished demon: "from the side it is a sheet, it is really thin". Thickening the finished model by one number was refused too: "it took 400 kilos, put it back, enlarging at the end is too hard, the proportions of the side must be thought out". So:

1. **Before the first mesh**, write one number per big volume in `"depth"` of `state.json`, with its reason: depth from front to back over the smaller of width and height in the picture. Gate `mesh` stays shut without it.
2. **From the first preview**, look at the side. `kit.py preview` puts it next to the picture, with the back, in a few seconds, and prints `DEPTH Torso: 0.3, planned 0.5 TOO THIN`. Correct now: it is a number in `model.py`. After the paint it is a rebuild.
3. **Each volume has its own number.** Never one factor for the whole body. Measured afterwards on that demon: armoured chest 0.62, hips 0.50, arms 0.8, all normal. The WINGS were at 0.18, flat in one plane, where an accepted angel had 0.62. Thickening the chest made it fat and left the real fault in place.
4. **At the end**, gate `final` compares the export with the plan (20 % allowed).

## Where the number comes from, best first

| Seen in the picture | What it gives |
|---|---|
| A side view, a second picture, a video | measure it, nothing to guess: `"sides"` in `state.json`, `turn.py` compares the widths |
| Shadow on the ground | `kit.py geo` then `shadow.py`: try three depths, keep the best overlap. It also says when several fit: then the table decides |
| Top of a shoulder, a foot, a box seen from above | the depth itself, through the solved camera |
| Feet on the ground, front foot and back foot | spread of the legs, length of the sole |
| A part passing in front of another, its shadow on it | the gap between the two |
| Known real object | its real sizes, searched, only for length and width |
| Nothing | the table below, and say "deduced" |

## Starting numbers, when nothing is seen

Measured on accepted models, or on the Roblox block body (R6: chest 2 x 2 x 1, arm and leg 1 x 2 x 1). Starting points, not laws: the style of the front decides, a chubby front is chubby from the side.

| Volume | Depth | |
|---|---|---|
| Chest, slim or athletic | 0.5 to 0.65 | block body 0.5, armoured demon 0.62 |
| Chest, toy, child, chubby | 0.8 to 1 | toy knight 0.84 |
| Head | 0.95 to 1.2 | helmets 0.8 to 1 |
| Arm, leg, neck, horn, tail | 0.8 to 1.1 | as deep as wide unless the picture says no |
| Foot, shoe | 1.3 to 1.6 | longer than wide |
| Wing | 0.4 to 0.65 | not by thickening the blade: by OPENING it 20 to 35 degrees backwards, from the root. Blade itself 3 to 6 % of its span |
| Cape, skirt | 0.2 to 0.4 | the cloth is thin, its pleats are deep; the hem goes away from the legs |
| Weapon blade, sign, flag, ear, fin | 0.05 to 0.2 | flat for real: write it, with "flat for real" |
| Animal on four legs, seen from the front | 1.8 to 2.5 | the body goes backwards, the front hides it |
| Vehicle, house, furniture | real length over real width | never deduced from a front alone without looking it up |

A **ring, rim, belt, brim, bracelet** has no thickness of this kind: it is as deep as what it goes round. Leave it out of `"depth"`, its number would only say "TOO THICK" for nothing.

A profile also has a **line**: chest forward, small of the back in, calves behind, head slightly forward. A column of equal depth from neck to ankle is thick AND flat. Give at least three depths per trunk and two per limb.

## The picture must not move

Depth is given while tracing: `solid(..., depth, thick)`, `lock`, `loft`. If a shape already traced has to go further back, slide each point along its own line of sight, then it stays on the same pixel: `V = eye + (V - eye) * k`, k per point. Pieces that hang on it (belt, chain, crest) slide with it. Never scale along one axis: the front would move.

Flat wings on the ground shadow of the picture but no depth from the side: two facts that disagree. The front keeps its pixels, the side gets a gentle opening (15 to 20 degrees), and the person is told, with the picture of the side.

## Refused

- One factor for the whole body, at any stage.
- Correcting the thickness after the paint without asking. Say it, show the side, let the person choose.
- "It is a sheet but the front is perfect."
