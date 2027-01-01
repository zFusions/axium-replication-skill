# The light of the picture, copied in Studio

A model is judged where it lives: in Roblox. Same shapes, same colours under another light: the person says "it is not the same". So the light is part of the copy, thought out for EACH model, set in Studio, measured there. Tried in Play on 2026-12-31 on a drill, a chest and a megaphone.

## 1. The principle

The model carries clean colours and no shadow. The shadows come from the light put around it. A shadow painted in the colour doubles the real one, stays put when the model turns, and cannot be taken off. What the picture shows is therefore cut in three:

| In the picture | Goes to |
|---|---|
| colour of the matter, stains, rust, wear | the texture |
| volumes that throw a shadow: rim, strap, handle, arm, hollow | the SHAPE, and the lamps draw the shadow |
| direction, strength, colour and softness of the light, small hollows, worn edges, pale shine | the light: `scene.json`, then `LIGHT.md` and the folder `light` |

Test for a doubt: take the neighbour away, what vanishes is light.

## 2. Two lights, choose for this model

| | Lamps | Exact light |
|---|---|---|
| What it is | sun, ambient and small lamps placed by the script of `LIGHT.md` | grey pictures in `EmissiveMask`, all the lamps off |
| Turns with the model, moves | yes | no: frozen, the lit side stays the lit side |
| Small shadows, hollows, worn edges | no | all of them |
| Distance to the picture, measured in Studio | 18 to 24 of 255 | **2 to 4 of 255** |
| For | a character that walks, a tool in a hand, a car | showcase, shop, menu, icon, statue, a prop seen from the front |
| Tone curve of Roblox | default | `TonemapperPreset = Retro`, set by its script |

"Exactly the same shadows" is the exact light, and only it. Never promise it for a model that moves: say what the lamps lose. Both are always delivered. A place has one light: the exact one needs a dark place of its own, it would black out the map.

## 3. Think it out before the first mesh

`"studio"` in `state.json`, the `mesh` gate wants it. Look at the picture enlarged, then write:

```json
"studio": {
 "light": "both",
 "why": "chest of a shop: exact light in the menu, lamps when it is opened in the map",
 "shadows": ["rim of the lid: dark band all along the front board", "each strap: thin dark line on its left side", "handle: its own shadow on the left end"],
 "watch": "dark iron: turns blue under the sky, black in the hollows of the lock"}
```

- `light`: `lamps`, `exact` or `both`, from what the person will do with it (`"use"`).
- `shadows`: every shadow seen at normal size, what throws it and where it falls. Each one asks a question: **does the shape that throws it exist in the mesh?** A strap painted on a board throws nothing.
- `watch`: the matter that will go wrong here, from this table.

| Matter | What goes wrong in Roblox | Do |
|---|---|---|
| dark metal | blue under the default sky | `EnvironmentSpecularScale` .3, never 1 |
| bright metal, chrome | grey plastic with no sky | a sky, .3 to 1, look |
| black plastic, black paint | crushed to a flat black patch | read the dark tones alone, never the mean |
| pale shine on a strong colour | comes out in that colour | `<material>_colour.png`, exact light only |
| red, yellow, strong colours | stronger than the picture under the lamps | normal: the default tone curve. Retro is NOT the cure there, it makes the dark parts pale |
| eyes, neon, flame | light nothing around them | a real light beside them, or the halo of [glow](attached-effects.md) |
| glass | dark shadow of a full block | `CastShadow` off on the glass only |

## 4. A model made for its shadows

- **Every shell closed.** Light goes through an open back and draws a bright line inside.
- **What throws a visible shadow has a thickness**, in the mesh: rim, strap, lip, handle, brim, collar. The relief of a `NormalMap` catches light, it throws no shadow.
- **What is too small to be seen at normal size stays in the relief and the grey picture**: scratch, seam, tiny rivet. Triangles go to the edges that throw.
- **Parts really go into one another**: a gap of one pixel lets a line of light through, two faces at the same place flicker.
- **Own piece, own shadow**: a lid, an arm, a handle throw theirs where they are, even moved. With the exact light the old shadow stays: that is why it is for what does not move.
- `CastShadow` on for the large parts, off for glass, halos and tiny loose parts: each part that throws is paid for on a phone.
- The model must please with no shadow at all: phones on low graphics show few or none.

## 5. In the picture: read the light once, well

In this order, [camera and light](camera-light.md): camera, then lamps on a grey model, then the colours. Never a colour before the light. Highlights give the DIRECTION of a lamp, the edge of a shadow gives its SIZE, two shadows far apart its DISTANCE. All of it lives in `scene.json`; `LIGHT.md` is written from it by `--final`, no number is typed by hand.

## 6. In Studio

With the agreement of the person, in an empty place, nothing published. `LIGHT.md` holds the scripts ready to paste, and your answers of part 3; this is what they do and why, to correct with the head and not at random.

1. Import, one script: finds the parts, welds, finds how the model was turned.
2. **Sun**: hour and latitude searched until it stands where the main lamp was. Its tint goes in `ColorShift_Top`: the sun itself has no free colour.
3. **Ambient** at 0, **OutdoorAmbient** = the light that comes from everywhere: how pale the shadows are.
4. **Strength**: computed from the picture. Roblox answers with a curve, a weak light comes out darker than expected: `powers` in `roblox.py` holds it. Never one fixed `Brightness` for all the models.
5. **Other lamps**: `SpotLight` at 3.7 times the size of the model, at most 80 studs. Nearer: a spot in front and black sides. Reach stops at 120.
6. `LightingStyle = Realistic` by hand, `ShadowSoftness` from the edge of the shadows of the picture: it does nothing without Realistic.
7. Fog, bloom and colour effects of the place put aside while comparing, given back by the last script.
8. **Exact light**, after the lamps: grey pictures in `EmissiveMask`, sun, ambient and lamps at 0, `Picture_tone` = Retro.

Delete `Grey_test` before showing: under the exact light it is a black cube.

**Judge in Play**, window open: the editor lights small lamps from the wrong side, a minimised window gives a black picture.

## 7. Measure, never "it looks good"

Three models were shown as good, by eye. The person answered "too dark": 35 where the picture has 52. So, one shot in Play for each light:

    python scripts/studio_check.py state.json shot.png exact
    python scripts/studio_check.py state.json shot.png lamps

It moves the shot onto the picture, reads the model alone, dark, middle and light tones APART, names the parts furthest away and the likely cause, and writes `studio/<kind>.png`: open it, white is wrong. `NOT THE SAME LIGHT`: correct one thing, take the shot again. Gate `final`, P19.

| You read | Cause | Do |
|---|---|---|
| exact, dark tones too dark | default tone curve | `Picture_tone` in Lighting, enabled, alone |
| exact, everything too light | a light is still on | sun, both ambients, lamps at 0 |
| lamps, dark tones too light | lamps draw no small hollow | normal up to 25; more: `OutdoorAmbient` lower |
| lamps, one side black | lamp too near or too narrow | 3.7 times the size |
| grey block far from its numbers | strength | `Brightness`, then `OutdoorAmbient`, then the lamps |
| one part alone is wrong | its colour or its relief, not the light | its texture, never the lamps |
| the shadow falls on the other side | the model was turned after the script | run the script again, never turn the sun |

**No Studio, or no agreement yet**: waive P19 with the reason, write "never tried in Studio" in the message, propose the try as the next step. Never "same light in Roblox" without the measure.
