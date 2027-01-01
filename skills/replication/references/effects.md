# The effects: flash, smoke, dust, sparks

**An effect is copied 1:1, never invented.** The reference shows smoke, fire, an aura, a spell: copy those layers, their colours, sizes and times, nothing more. It shows none: the model has none, and you do not offer to make some up. Asked in words without a picture or a clip: ask for one. `"from"` holds the reference, the tool refuses without it. A glow or a flame that is IN the still picture belongs to the model: [glow](attached-effects.md).

After the [rig](rig.md) and the [movement](motion.md): an effect starts on a mark of the movement (`Fire`, `Hit`, `Step`). Tried on two effects made up to test the tool; no copy from a clip yet, never played in Studio.

## 1. Think before writing

1. **What does the reference show, picture by picture?** One line per layer: first and last picture, shape, size at the start and at the end against the subject, colour, what is in front. That table is `fx.json`.
1. **What burns, breaks or moves, and where does it go?** To understand what you copy, never to add to it. A cannon: the powder burns inside, half of it leaves as white smoke, thrown at 40 studs a second, stopped by the air within one barrel length; the touch hole spits first; the wheels raise dust.
2. **One layer for each thing SEEN in the reference**, `"why"` says where it is seen. Not seen: no layer. Refused before by people: objects hung on a character, rings on the ground, a flame over a whole body, lightning that has nothing to do with the subject.
3. **What the eye must see at each moment.** The shot: one picture of pure light, two or three of fire, then smoke that stays. Every layer peaks early and fades slowly.
4. **The effect never hides what is played**: a third of the screen at most, or it is gone in half a second.

## 2. `fx.json`

```json
{"name": "Fire_FX", "anim": "Fire", "what": "one line for the board", "seen": "how it was checked: a film, a page, known",
 "sheets": {"smoke": {"kind": "smoke", "cells": 4, "px": 1024, "seed": 1, "fill": 0.36}, "jet": {"kind": "tongue", "cells": 2, "px": 512, "seed": 2}},
 "layers": [{"name": "Bank", "mark": "Fire", "during": 0.16, "on": "Barrel", "at": [6.1, 0, 2.9], "to": [1, 0, 0.1], "sheet": "smoke", "count": 9,
   "life": [2, 3.3], "speed": [5, 35], "drag": 4.2, "pull": [-0.2, 0, 0.75], "spread": [9, 6],
   "size": [[0, 1.6], [0.05, 4], [0.2, 5.8], [1, 8]], "clear": [[0, 0], [0.35, 0.15], [0.75, 0.55], [1, 1]],
   "colour": [[0, "#ffb060"], [0.09, "#ffffff"], [1, "#dfe4ec"]], "turn": [0, 360], "spin": [-22, 22], "lit": 0.6, "bright": 1.22, "why": "..."}],
 "lights": [{"mark": "Fire", "on": "Barrel", "at": [7.4, 0, 3.3], "colour": "#ffb060", "range": 24, "bright": [[0, 6], [0.03, 9], [0.32, 0]]}],
 "views": [[-38, 12], [90, 6]]}
```

Places and lengths are those of the file (Z up), at rest; the layer hangs on the joint `on` and follows it. Each word is one property of a Roblox ParticleEmitter:

| Word | In Roblox | Mind |
|---|---|---|
| `count`, `during`, `delay` | `Emit`, spread over `during` seconds after the mark | `delay` under 0: before the mark. 100 a second at most on a phone |
| `at`, `to`, `spread`, `ball` | the Attachment, SpreadAngle; `ball`: born anywhere in a ball of this radius, or in an oval `[4, 2, .3]`: half its length, depth and height | `ball` needs `during` |
| `speed`, `drag`, `pull` | Speed, Drag, Acceleration | `drag` 4: half the speed every quarter of a second |
| `size`, `clear`, `colour` | Size, Transparency, Color, along the life, 0 to 1 | 20 points at most; `clear` 1 = gone |
| `add` | LightEmission | 0 covers (smoke), 1 lights (fire) |
| `lit`, `bright` | LightInfluence, Brightness | smoke in between: it takes the light of the place |
| `along` | VelocityParallel | jets, sparks: the top of the picture goes first |
| `front` | ZOffset | |
| `gather` | with `ball`: born all around, thrown towards the middle | power drawn in, dust sucked up; `life` times `speed` = the radius |
| `fly` | `{"to": [0, -1, 0], "speed": 22, "seconds": 0.32}`: the place itself leaves on the mark | a bolt, a ball, an arrow. Its layers are born on the way and draw the tail; a `delay` equal to `seconds` = where it lands |
| `locked` | LockedToPart | only what is stuck to the object; on a bone, not proved in Studio |

**Pictures** (`kind`): `smoke`, `dust`, `fire` are real volumes computed by `fx.py` and lit from above, from birth to rags; `tongue`, a jet of fire (each cell is another jet); `streak`, a spark; `glow`, a soft light. Nothing is downloaded. `cells` 4 with `px` 1024 for the big one near the eye, 512 for the others. Two different smokes in a big cloud: the same picture twice is seen. `fill`: light inside, .2 coal, .36 powder, .5 steam. `ramp`: five colours by heat, for a fire of another colour.

## 3. Run

```
python fx.py fx.json OUT --fast                 # 5 to 30 s, grey model: draft.png, two sides, twelve moments
python fx.py fx.json OUT --scene scene.blend --conf rig.json --quick     # small film, real model, lit by the flash
python fx.py fx.json OUT --scene scene.blend --conf rig.json
```

Correct everything on the draft: it draws the particles exactly like the film. Look at each moment for:

- **a hole** between fire and smoke: the smoke must already be as wide as the fire when the fire dies, tinted by it for a tenth of a second;
- **a jet from one point where the real source is wide** (a chest, a door, a crack): `ball` as an oval that fills the opening, on each layer;
- **separate balls**: fewer and bigger, or born closer; a column is a spread of speeds, not of angles;
- **a flat cut** where smoke meets the floor: throw it a little upwards, or make it smaller;
- **a jet that starts behind the mouth**: a picture is held by its middle, so `at` is half its size in front;
- **a pop**: the last point of `clear` is 1;
- **a white disc**: `glow` pictures add up. Several at once: `clear` .85 and over, twice as wide;
- **a burst all white, no matter in it**: a `fire` picture is already white in its heart, and ten of them add up. Give it its colour along its life (`[[0, "#ffffff"], [0.18, light], [0.55, full], [1, dark]]`), `bright` 1.1, `clear` never at 0;
- **a power that never grows**: every particle of a layer is born the same size. Two layers one after the other, small then full;
- **smoke in the middle of the fire**: born a little later, `front` under 0;
- **something left in the air** where the hand was: stop the layer before the hand leaves, or go on until the throw with a life under .1 second: it draws the arc of the arm.

It refuses: an unknown word, mark or joint, a picture that pops out, more than 100 a second, 16 emitters, 2 lights.

## 4. Deliver

`OUT/fx/<name>/`: the pictures to upload, `<name>.luau`, the film. Say it plainly: the person uploads the pictures (nothing is sent by you), writes their numbers at the top of the script, then runs it on the model that has its rig. `fx.mark` and `fx.start` go into `Rig.play`. What the film cannot promise: the fog and the light of their place, the order of two clouds that cross, the quality level of a phone. `fly` goes a fixed distance: in a game with targets, set `speed` and `seconds` from the real distance before `Fx.new`.
