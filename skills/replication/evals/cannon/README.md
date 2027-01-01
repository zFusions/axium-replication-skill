# Finished example: a ship cannon, wood and cast iron, 19,512 triangles

Close to the picture, not the ceiling: enlarged, the texture still differs a little. `side_by_side.jpg`: the picture, a first version, then the one in this folder, with the grain and the chains corrected. Picture from Poly Haven (free, CC0). **Open it before any subject made of wood, iron, stone or rust, before anything with wheels, chains, rings or a barrel.**

| File | Take from it |
|---|---|
| `model.py` | 17 parts in one file: copy the block you need, change the sizes |
| `camera.json`, `scene.json`, `lamp_edges.json` | camera of a product picture, four lamps of a studio, the shadow edges that placed one of them |
| `texture.jpg` | the level of texture to reach, enlarged 6 times: picture, accepted version, this one |
| `parts.jpg` | how it comes apart: 17 pieces, each with a use |

| Block of `model.py` | For |
|---|---|
| barrel `B = [...]` | any turned thing: one outline `(along, radius)`, a letter where the material changes, `off=` and `rings=` for the triangles |
| `wheel()` | tyre, wooden disc sunk in it, nails, key through the axle |
| `board()`, `up`, `main` | thick boards with steps and arches, sawn ends in their own material |
| `lean()`, `near()` | two cheeks that are not parallel: build them straight, then lean them, and trace on them through the lean |
| `bow()`, `Cap*` | flat iron bent round a pin |
| `CH`, `Chain*` | a chain link by link: pixel, distance, direction, flat or on edge, side it leans to; each pair passes `hooked`. `hoop` of `kit.py` replaces `oval3` and `wire` |
| `strap()` | hammered iron: long sides that wave by a pixel |

`MATERIALS` names sheets (`tex/...`) that are not here: `python texture.py auto model.py` draws them, `lift.py all` does it by itself.

## What moved it

Gap to the picture, of 255 (score of `round.py`).

| Move | Score | Real cost |
|---|---|---|
| shapes at 1 px, texture drawn by hand | 11.6, refused: "the texture is horrible" | 73 min |
| lamps placed on the edges of the shadows, texture taken from the picture (`lift.py`) | 4.1 | one command once the tool existed |
| two more full rounds on small things | 4.15, 4.07 | nothing seen |
| 52,220 to 19,678 triangles: sides counted in pixels of error | 4.6, same at normal size | 39 min, because it came at the end |
| points of texture given to what is seen, narrow bevels, sharper pixel | 4.1; grain of the iron 43 % to 89 % | one evening, tools written on the way |
| two rings and a collar moved by 2 to 4 px, links really hooked | 4.0 | 10 min of reading, one run |
| end of the beam and its plate tilted as in the picture (2 to 7 px), grain behind the links | 4.0, but the plate and the cracks fall into place | 20 min, one run |

Still wrong: small bolts and nails a third softer than the picture; a grey patch inside the eye of one ring; bar of the chains a little thin; first link of the far chain 2 px too open; pale rim shine of the balls too wide; three straight facets under the front tyre. All of it seen enlarged only.

`rig.json`: how it moves (barrel on its trunnions, wedge, wheels, chains link by link), for `rig.py`. The wedge is welded in this model: `"split"` takes it out.
