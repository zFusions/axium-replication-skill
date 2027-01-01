# Two accepted cases, with their numbers

Optional reading: what a good result looks like, in numbers.

## Case 1, a golden knight

A winged golden knight with a spear, copied from one 539 x 559 game capture. The person accepted it as 1:1. It took a first build and three rounds of corrections. This page is what those rounds taught, in the order it should be done, so the next model needs one.

## What "high quality low poly" means here

- **12,034 triangles** for the character, 55 closed parts, 55 bones, plus 2,054 for the animated glow. Under the 20,000 cap. No open edge, no inside-out shell.
- Triangles follow what the eye checks: wings 1,024, torso 1,020, spear 968, helmet 960, shoulder plates 872, forearms 808, down to the neck 28.
- Real geometry for everything that throws a shadow or shows a rim: sunk stars, trims of 2 to 3 reference pixels, cloth folds. Flat colour and crisp edges, no sculpted noise.
- One atlas of 1,024 px. Base colour per face, clean. The shade of the reference is one smooth factor per face in a LAYER of the scene, never in this atlas. Never a projected screenshot.
- One object and one bone per moving part, in the rest pose of the reference.

## Phases

| Phase | Done with | Closed when |
|---|---|---|
| 1. Judge, enlarging, inventory | `upscale.py`, then crops 6 to 8 times larger | every visible part has a box, a material, a relief |
| 2. Camera | floor tiles, `camera.py` | holdout points within 2 px |
| 3. Sun | ground shadow, `shadow.py` | shadow shared, red and blue explained |
| 4. Clay | parts traced in reference pixels, placed in depth | four grey views, attachments seen from behind |
| 5. Light | one pass per light, `light.py` | flat areas agree, the bad ones are named |
| 6. Colour and shade | clean base colours, then `round.py --layer` | large areas agree |
| 7. Glow | traced bolts, eyes, dust, mist | each glow has its own pair |
| 8. Audit | sub-agents, see [audit](audit.md) | every finding fixed or refused with a reason |
| 9. Fix all at once | one edit, one render, `two_way.py`, `pairs.py` | nothing left at normal size, or three rounds done: show |
| 10. Export | reopen, render that file, `rig_check.py` | gate `final` open |

## What really made the difference

Measured with `two_way.py` against the capture, median difference per small square, out of 255:

- before the audit, already "magnificent" for the person: 19.5, and 10 % of the squares under 10
- after the shape, depth and light fixes, with a plain texture: about 17. The number moves little, the look changes a lot: the invented belt is gone, the stars are sunk, the shadows fall in the right place
- after the shade was added face by face, two passes: 6.4, and 80 % of the squares under 10

So both are needed. Paint alone gives good numbers on wrong shapes. Shapes alone stay visibly different in tone.

## What each round corrected, and what would have avoided it

1. First build followed the turnaround sheet, not the capture → one judge, named first.
2. No eyes, no ground shadow, wings floating, flat light → inventory with the four questions, clay from behind, sun from the shadow.
3. Glow different, feet without depth, wrong mood → glow measured one by one, views from the top and side, ground and sky matched.
4. Belt invented, sunk star flat, tones too even → comparison in both directions, relief read from the light, audit by fresh eyes, shade per face in the light layer.

## Good practice

- Do the audit BEFORE the first delivery. It was done at round four and found in 25 minutes what three rounds had missed.
- Work from the capture pixel grid all the way: tracing, camera, checks use the same coordinates, so each finding is directly a correction.
- Keep each accepted version in its own folder and compare against it.
- One command that builds, renders and compares. One heavy job at a time, through `calm.py`, short scripts.
- Tell the person what still differs. On the approved model: part of the ground shadow, a band on the helmet slightly too blue, small notches on the wing, the hidden back which is deduced.

## Do not

- Judge from the whole picture at normal size, or from one number.
- Add a detail because it would look logical.
- Raise a soft light, tint a part or add a hidden disc to repair a wrong depth.
- Paste the screenshot on the mesh.
- Fix differences one by one, with one render each.
- Start renders or solvers in parallel, or a pool on all cores: the computer freezes and everything is lost.
- Say it is finished from the work scene, without reopening the export.


## Case 2, a winged demon with chains (accepted 2026-12-27)

One capture of 833 x 608, no sheet. **9,382 triangles**, 32 objects, 27 bones, effects 567 more. First version refused as "almost": thin chains, poor head and chest star. The second, traced on the enlarged picture, one facet per plane, one line per link, was accepted.

| | refused | accepted |
|---|---|---|
| outlines within 1 px | 85.8 % | 88.9 % |
| small squares under 10 of 255 | 94.4 % | 98.2 % |
| mean gap on the subject | not kept | 4.95 of 255 |

The numbers barely moved, the look changed completely: look at the face parts, not at the means. Then the person still found the light different: ground shadow, see [camera and light](camera-light.md), part 5.
