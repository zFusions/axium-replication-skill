# Glass, and metal too dark for the lamps

Done from start to finish on one model, a storm lantern: [the example](../evals/lantern/README.md). Its four small scripts are the method. They hold numbers of that lantern: copy them in the work folder, change the names and boxes at their top, do not run them blind on something else.

**Roblox has no real glass**: `Transparency` and light laid on it, nothing bends behind. Say it at the start.

## Glass in front of something

The picture mixes the glass and what stands behind it. Solved together, both come out wrong: grey glass, stains behind. In this order, once each:

1. **A picture without the glass.** Paint what is behind from its neighbours (`lantern_clear.png`), in what follows the glass does not exist.
2. **All the rest first**: matter and light of the other parts, read in that picture, model built without the glass. Finish it. Do not touch it again after step 3: every correction there means the glass once more.
3. **The glass built**: two skins, the inner one about .05 of its radius inside, `"Alpha": .18` in its line of `MATERIALS`. `scene.py` shows only the faces turned to the eye, as Roblox does, and takes its shadow off.
4. **Its own light alone**: picture minus what comes through, as light that the glass gives (`"glow_only": ["Globe"]` in `scene.json`), inner skin in a first pass, front in a second. In decimal numbers, never through an 8 bit picture: the sparkle is cut off. `glass.py`.
5. **Inner skin at a quarter** of that light, or a pale square with a hard edge appears from the side.
6. **The back**: the sparkle of the front, turned by half a turn, without the wires printed in it, `gback.py`.
7. `"light_done": true` in `state.json`, then `round.py`: it does not solve over the work.
8. **Studio**: `rlight.py` after `--final`. The force it computes came out too low, 5.8 where 9 was right: set it in Play against the picture, two shots.

Behind wires and under a cap the glass and the tank get no colour of their own: fill them before the boards, or taken apart they show the print of what covered them.

## Dark metal

Blue, red or green stains near the edges of a dark bronze: the light is divided by almost nothing, and the hue of what the metal mirrors is taken for its own.

- `METAL_HUE=.35` before `lift.py`: the hue of a metal stays near that of its clean places.
- Lamps first: a coloured lamp that is too strong gives the stains, lower it before anything else.
- The factor only goes down; the light that is missing is laid on as coloured light. `shade.py`, with `LIGHT_ROOM=2 LIGHT_RAW=1`. Two pixels beside the background are left out, or the outline gets a pale line.

These settings are for this case only. Without them the tools give exactly what they gave before.
