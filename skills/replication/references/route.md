# The route: decided before the first mesh

A model that starts on the wrong route is not corrected at the end: a grainy barrel painted flat, a shiny car lit like a toy, a round fist where the picture has twelve corners. `round.py --start` prints `SURFACE`, `PATH`, `TOOLS` and writes `first_look.png`, the six richest zones enlarged. **Open it, then write four answers in `"route"` of `state.json`.** The gate `mesh` stays shut without them. The numbers propose, your eyes decide.

## Four questions, any picture, any style

The style has no name? It does not matter. These four answers describe every picture that exists, and each answer names its tool.

**1. Shape: what makes the outline?**

| Seen enlarged | Build with |
|---|---|
| straight segments, corners, one tone per plane | one facet per plane: `mosaic`, `solid`. Count the corners, write the number |
| soft curves, no facet | `turned`, `loft`, `soften()`; one large skin: `panels.py` |
| boards, plates, straps with an outline | `prism`, thickness from their edge |
| cells or studs, all the same size | measure one cell first, [styles](styles.md) |
| tufts, locks, feathers | ten large locks first, [hair](hair.md) |
| two kinds together | one line per region; the kind of the face decides for the face |

**2. Colour: what is inside one surface?**

| Seen enlarged | Path |
|---|---|
| one colour, or a gradient that follows the light, **satin or matt plastic with its pale blurred shine too** | **A**: clean colour, the light layer does the rest, that shine included (`SHINE` in the round) |
| grain, veins, rust, scratches, weave, fur | **B**: the texture is taken from the picture, `lift.py` |
| lamps, window, sky, floor mirrored on it, with an edge you could draw: gloss paint, chrome, glass | **C**: materials and reflections solved together |
| shade drawn by the artist: same on the left and right, hard cel edge, motif, ink line | it is COLOUR: it goes in the atlas, [textures](textures.md); then path A |
| plain and grainy together | the matter with the most pixels decides for the whole model; on B a plain matter has its plain sheet |

**3. Light: what do the shadows do?**

| Seen | First tool |
|---|---|
| one hard shadow on the ground or under a rim | sun: `masks.py`, `shadow.py`, [camera and light](camera-light.md) |
| soft shades, several bright edges | lamps placed from highlights and shadow edges, then `round.py --light` |
| something shines by itself, colour spread on its neighbours | that is a glow, never a lamp: `glow_fit.py` |
| no shade at all, icon, drawing | no lamp, even sky; relief is read from the lines |

Whatever the answer, the last pixel is given by `exact.py`, alone, at each full round: shadows, worn edges, sockets. It corrects LIGHT, never a wrong shape or a wrong colour: `WRONG COLOUR` in the round names those, `PALE BUT SHARP` a label or a letter that is missing.

**4. Hard: which three things will be looked at first, or are the hardest?** Name them (the eyes, the emblem, the joint behind the shield). They are built first, checked enlarged at every round, and shown first in your own review.

## Small zone, too few pixels

Never read a corner on squares of colour. `trace.py grid picture.png picture.png x0,y0,x1,y1 zone.png` on a zone under 130 px shows **the original on the left and the same zone enlarged 4 times on the right**, by the model of this computer, about 15 seconds, same coordinates. Corners are read on the right; a detail counts only if the left shows a hint of it. No model on the computer: the original alone, and it says so. Whole small picture: [enlarge](enlarge.md).

## Depth, when only one side is shown

`python scripts/route.py depth picture.png state.json depth.png`, once the inventory is written: Depth Anything lists the large parts from the nearest to the farthest, 5 seconds. Use the ORDER (the shield is in front of the axe, the scarf behind the jaw), never the values. It does not replace thickness, which comes from [thickness](thickness.md), nor the hidden side, which comes from [back](back.md).

## Then the order of work

Same for all: camera, hidden side thought out, shapes to under a pixel WITHOUT Blender, first round, colours, light, last pixel, sides, boards. [Fast](fast.md) has the commands of your path. A tool that is not on your path stays closed.
