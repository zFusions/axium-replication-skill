# Finished example: a storm lantern, glass, old bronze and wires

Picture from Poly Haven (free, CC0). `side_by_side.jpg`: the picture, our model in its light, the same without shadows. **Open it before glass one sees through, dark metal, a round frame of tubes and wires.** 15 parts, 19,918 triangles, lines at 0.16 px. 2 h 44, tools written on the way: [where it went](../../references/fast.md).

**Tried on this one model only.** The method is in [glass](../../references/glass.md).

| File | For |
|---|---|
| `model.py`, `turned` and `ring` | tank, chimney and cap from one profile read on the outline; `ring`: turned and open in the middle |
| `model.py`, `"Alpha"` in `MATERIALS` | glass in two skins; `GLASS=0` builds the lantern without it, for everything that is measured first |
| `camera.json` | camera solved on circles: each rim gives an ellipse, each ellipse gives height and tilt |
| `sources/shade.py` | metal: the factor only goes down, the light that is missing is laid on as colour |
| `sources/glass.py` | the glass alone: picture minus what comes through, inner skin then front |
| `sources/gback.py` | the sparkle of the front carried to the back |
| `sources/rlight.py` | the same for the light pictures of Roblox, after `round.py --final` |
| `rig.json` | bail, ring, wheel of the wick, filler cap |

The four scripts run in the work folder, with `SKILL_SCRIPTS` set to the scripts folder of the skill. They read the names of this work: `lantern_clear.png` (the picture with the glass painted away), `outc/` (model without the glass), `out/` (the whole model). Read them, take the idea, change boxes and names.

## What went wrong, in order

1. Metal and glass solved together: grey glass, blue and red stains on the bronze. Done again five times before they were taken apart.
2. The auditors came after the light: guard wires too thin, a loop cut short. Shapes corrected, so everything was computed again, 45 minutes.
3. The outline got a pale line: two pixels beside the background are left out of the correction.
4. From the side, a pale square on the inner skin: a quarter of the light there.
5. In Studio the glass was too dark: its force is set in Play against the picture, 9 instead of 5.8.

Still different when enlarged: sparkle a little weaker at the top left, print of the wires on the glass and of the cap on the tank once taken apart.
