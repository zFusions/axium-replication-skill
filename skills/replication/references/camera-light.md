# Camera, sun and light of a capture

All files use the same pixel rule: positions are measured from the top left edge, the centre of pixel `i` is `i + 0.5`. Mixing both rules shifts one side of the model by one to two pixels.

## 1. Camera

    python scripts/camera.py points.json camera.json

Points with known positions come from the floor tiles (square, equal), a door, a box, or the symmetry of the subject. Choose the unit yourself, for instance one tile. Take 8 or more, some near and some far, and keep 3 as `holdout`.

- Vertical lines stay parallel: `"level": true`.
- A game camera looks down or up but is not tilted sideways: `"no_roll": true`. Add `"verticals"`, the ends of posts or walls: floor points alone do not separate the pitch from a cropped picture.
- A cropped picture is common. The solver also tries `"crop": true` and says `LIKELY CROPPED`: solve again with it. In one test the wrong camera passed at 1 px and leaned 10 degrees too far.
- `WEAK FOCAL`: the lens is not proven. Build with the middle value, then compare how near and far parts fit, and say so.
- Known lens (Roblox: 70 degrees vertical unless the game changes it): `"fov_vertical": 70`, for the whole height of the game window.
- Subject with two like sides: `kit.py axis`, exact depth and turn from pairs of points.
- No floor, object with straight edges: `fit.py fit.json check` (one second, no queue), then `fit.py fit.json new camera.json out.json`.
- No floor, character or creature: `"pairs"`, 8 like points left and right, plus ONE thing that is level and round (belt, helmet rim, boot top, base), see the top of `camera.py`. The tilt comes from that ring, the turn from the slope of the pairs. A first try with the pairs alone looked down at 45 degrees and called itself right: they never fix the tilt. No ring anywhere: `"tilt"`, 0 for a straight portrait, 10 to 15 when the top of the feet and shoulders shows, then judge the side view of `kit.py preview`. The lens is a choice, a long one: change it only when a near hand looks much larger than the far one. All of it is ESTIMATED: say it.

In Blender: `import camera; camera.apply(bpy.context.scene, "camera.json")`. Checked at under 0.05 px on known points.

For anything regular, do not place depth by hand: write the shape with a few unknowns and give the corners to `python scripts/fit.py fit.json camera.json out.json`. A lantern traced so came out right within 0.1 %, hidden sides included. Free shapes, such as a wing or a face, are traced in planes.

To trace, turn a reference pixel and a chosen depth into a 3D point with the inverse of `camera.project`. An extruded side must keep its real perspective: if front and back points are placed on the same pixel, the thickness can never be seen.

## 2. Sun, from the ground shadow

    blender -b model.blend -P scripts/shadow.py -- geo.npz
    python scripts/masks.py masks.json reference.png ids.png .        shadow.png, valid.png, others.png from your outlines
    python scripts/kit.py geo model.py geo.npz                        or shadow.py in Blender
    python scripts/shadow.py geo.npz camera.json shadow.png valid.png shadow.json --floor 0      reads masks, writes shadow_match.png and shadow_cast.png

A post, a leg, an aerial in the picture beats that search: foot, top, end of its shadow give the sun directly. On a wide low subject many suns fit its shadow: 75 degrees was found with 91 % shared, the truth was 49, the post had said 49.4. When the two disagree, keep the thin thing, and look for the depth fault that the red and blue show.

Make the shadow mask by comparing the ground with its own lit colour in the same row: the ground often gets darker towards the camera. Leave out glows, other shadows and the subject. Red in the result is a shadow the model does not throw: look for a missing or misplaced part. A shadow cast on the object itself is a ruler too: the shadow of a tag on a plate gave its distance when nothing else could. A floating model needs `--floor` below its feet, tried at three heights.

## 3. Light, before paint

`scripts/scene.py` builds the scene from the exported model: floor, sun, sky, solved camera, mask, clay views. Game capture or drawing: matte materials, one sun with shadow, an even sky, **Standard** view. Blender opens in AgX, which greys everything: only for a reference that was rendered with it, found by `light.py --view`. Studio lamps, shiny materials: [realistic](realistic.md).

    blender -b lit.blend -P scripts/light.py -- passes.npz
    python scripts/light.py passes.npz reference.png light.json --apply scene.json --white x0,y0,x1,y1

Look at `worst`: one material there means a wrong base colour or depth, not a wrong light. Large areas dark in the render and lit in the reference: a part in front is too far forward. Do not raise the soft light to hide it, all shadows would fade. Colours measured on the picture already contain the light: divide them by the solved light, else the sun takes the tint of the largest part. Ground and body can need different ambient: solve the body on the body.

## 4. The light layer: what a few lamps cannot give

The person, on an accepted knight taken apart: "the shadows, that is only in the lighting. We ask to recreate the model. The lights are recreated after, to show that it is the same model." So two things, never mixed:

| | Holds | Where |
|---|---|---|
| The model | shapes, clean colours, drawn motifs | `out/model.glb`, exploded view, turn, game |
| The light | lamps, sky, then one factor per texel | `scene.json`, `out/light.npz`, `out/scene.blend`: the picture beside the reference |

    python scripts/round.py state.json --layer        after the shapes, the lamps and the base colours are right

It renders, reads the reference, writes the layer, twice. `scene.py` multiplies the clean colours by it, turns it off for the exploded view, and refuses the layer of another export. After that, each `--build` does it again.

**Colour or light?** Remove the neighbour, move the lamp. It vanishes: light. It stays: colour. Dark under a helmet, dark inside a hollow, a white line on an edge, a chest darker near the neck: light. A stripe, a badge, a gradient that is the same on the left and on the right: colour. Two greys of the same metal: compare two faces turned the same way, far from any neighbour; equal, it is one colour.

**Base colours are read on lit, open faces**, never in a shadow, or the shadow comes back through the colour table.

**The same scene before and after.** If the reference shows no hard shadow on the body, set `"shadow": false` for the sun BEFORE the layer and keep it: with both, every shadow counts twice.

A face that sticks out by 2 px reads the background: `edges.py` first. Faces listed TOO DARK need turning towards the sun. On an angel the first pass took the median difference from 16.9 to 7.6 out of 255.

## 5. Is the light the same? Measure it, then look

    python scripts/light_match.py reference.png render.png mask.png light_match.png --shadow shadow.png --ignore others.png

`others.png`: white on other characters, interface and scenery left out. The map shows blue where the render is darker, red where it is lighter. Read in this order, the eye does:

1. **Ground shadow**: depth (dark part over lit part) and width of its edge. A wider sun (`angle`) softens the edge.
2. **Setting**: colour of the ground row by row, tiles, horizon, sky, coloured mist.
3. **Subject**: soft areas within 4 of 255.
4. **Highlights and blacks**: a flat render has duller lights and greyer blacks.

On an approved demon, the body was right (gap 3.7) and the person still said "not the same at all": the ground shadow was up to 23 of 255 too light, its edge twice too soft, and the file opened alone showed a black model.

## 6. Setting, last

First the shadow of the model must be right: `shared` 0.7 or more, red and blue explained. Then finish the ground of the reference view:

1. `"setting_gain": "setting_gain.npy"` in `scene.json`, render: the floor shows its plain colour.
2. `light_match.py ... --shadow shadow.png --cast shadow_cast.png --ignore others.png --gain setting_gain.npy`, render, once more, render. Demon: setting gap 10.9, then 4.4.
3. The floor must reach the horizon at the same row (`size` large enough), else the correction blurs that line. Effects are in the same export, else every glow counts as a dark zone.
4. LOOK at the shadow. Smudges or ghosts: something is missing from `others.png`, or the outline of `shadow.png` is wrong. A first version without the traced outline scored 1.9 and looked dirty: refused.

It changes only the ground and the sky, only for this camera. Tell the person that this ground is traced on the picture. A game engine draws its own.

## 7. Hand over the light

`scene.py ... save=out/scene.blend`: camera, lights, sky, ground, Standard view, opened through the camera in rendered mode. A `.glb` or a work file has no light at all: whoever opens it sees a black model and thinks the copy failed. Lights in Roblox: the same sun direction with `Lighting.ClockTime` and `GeographicLatitude` or the direction set by script, `Ambient` and `OutdoorAmbient` from the sky, then judged in Studio. No exact conversion exists: not tested here.
