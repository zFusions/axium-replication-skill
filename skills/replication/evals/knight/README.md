# Finished example: a toy knight, flat colours and soft faces

`side_by_side.jpg`: the picture, our model in its light, the same without shadows. Picture from KayKit Adventurers by Kay Lousberg (free, CC0). **Open it before a toy, a chibi, a mascot, any character of plain colours.** 18,956 triangles in 20 parts. The accepted one had 26,316: six numbers went down (steps between two rows of `rev`, sides of the round bodies, rows of `laid`), mean gap between the two renders 0.14 of 255.

| Block of `model.py` | For |
|---|---|
| `K`, `P`, `rev` | a body read row by row on the picture: `rev` turns a row into a ring, square or round (`power`) |
| `twelve()` | arms, boots, rings made of 12 FLAT sides: count the corners on the rim, never round by eye |
| `visor()`, `guard()` | a plate with grooves really sunk, a hollow helmet whose rim stays |
| `laid()` | brow, badge, trim lying on a curved face |
| `cape()` | cloth with folds, back as rich as the front |
| `LIGHT.update(...)` | the three colours of the picture that were only light, given back to the scene |

Camera: straight portrait, so tilt 0; long lens; turn of 14 degrees read on the pairs. Today `camera.py` with `"pairs"` and `"ahead"` gives it.

The light layer and the gain of the ground are not here: `round.py --layer` makes them again.

## What was refused, in order

1. hands, feet, rings, collar "not the same": round where the picture has corners. Score 4.1, and still refused.
2. shadows that stayed on the parts once taken apart: the shade had been painted in the texture.
3. sides and back never looked at closely.

So for a toy: enlarge the hands, the rings and the collar to 9 times BEFORE the first build, and count.

`rig.json`: how it moves (19 joints: elbows and knees inside the limbs, cape in three, visor), for `rig.py`.
