# Finished example: a skeleton warrior, traced facet by facet

Picture from KayKit Skeletons by Kay Lousberg (free, CC0). `side_by_side.jpg`: the picture, our model in its light, the same without shadows. **Open it before a character with a helmet, armour, lit eyes, worn leather, or any low poly picture where the facets can be counted.** Every facet read on the picture, one polygon each.

| Block of `model.py` | For |
|---|---|
| `Frame`, `dup` | a traced group of facets, its depth, and the hidden side pushed back along the way the camera looks; `keep=True`: one polygon stays one face |
| `hug`, `decal`, `line` | what lies ON a shape: a crease, a lit edge, the dark between two teeth, a dent. The height is asked from what is already built |
| `round_`, `floor` | depth of a curved face from its outline, sole flat on the ground |
| `half`, `skin` | back of the helmet, horns, collars |
| `ring_`, `spine` | the whole skull under the helmet, a short neck of vertebrae, shoulders under the scarf: what comes off hides something finished |
| `COLORS` with `LIGHT.update(x="bone")` | a facet much darker or lighter than its neighbours: the difference goes to the light, the model keeps one clean colour |
| `scene.json`, `"glow"` | halo of the eyes: colour, tint, fade by distance |

Camera: no floor, no known object. Three lenses tried on 12 mirrored pairs of the head, the best one kept, and said to the person.

## What the first versions got wrong, in order

1. Outlines right, "very close" said by the builder, and still 30 faults: thin lines missing, teeth without their dark joint, sockets in stripes. Two readers who had not built it found them in two minutes.
2. Second outlines behind feet and shoulder: hidden side pushed along the part instead of along the view.
3. Pink horns, a white plate on the side of the helmet, a hidden boot lit by the title of the picture: errors of the light layer, corrected in the tools.

4. The arm behind the shield started in the air, the neck was a long tube under a flat cap: what the picture hides had only been plugged. Then the new skull came out of the back of the helmet.

So: trace every facet AND every line of one pixel before the first build, then let two others look.

`rig.json`: how it moves (16 joints: bone elbow, axe and shield that follow the hands, jaw, rag of the horn), for `rig.py`.
