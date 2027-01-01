# Styles: toy, voxels, studs, mixed

Take one typical zone of the picture, enlarged, and write what makes its style, in numbers: size of a facet or a cell, width of a bevel, number of tones per face, distance between two repeats. A style is read on the picture, never deduced from the number of triangles. That zone stays beside the work until the end.

## Smooth toy render (soft low poly)

Very common in Roblox packs: round bodies without visible facets, a few hard edges, one atlas, soft studio light. Done from start to finish on a toy knight, under 19,000 triangles: `evals/knight/`.

1. Rounded bodies: `loft` or `turned`, rows closer where the outline bends. **Count the sides on the rim of a tube before writing the number**: toy characters often have 12 on the limbs and rings, 24 to 36 only on the head and the belly. Above 30 degrees a side, `soften(..., 34)`. Then `add("Torso", *soften(loft(...)))`. Plates, buckles, crests keep their hard edges by themselves above 32 degrees.
2. Soft shade, hard outline: a fist, a boot, a dome are cut in 5 to 10 straight segments with corners, flat ends included. Count them at 9 times, copy each corner (`pair()` when it exists on both sides), check with `kit.py preview ... --lines`. Rounding by eye was refused: "the hands, the feet, the rings are not the same".
3. Do not cut the round body in zones by hand to help the paint: `face_paint.py` treats it as one.
4. `round.py --layer` does the light: background replaced by the nearest colour of the subject, whites lowered, two passes.
5. One model, clean colours. A hollow in the shade or an edge that catches the lamp: `LIGHT.update(inside="steel", edge="brow")` in `model.py`, the model gets the second colour, the first goes to the light layer. And build the hollow: with a full helmet under a dark colour, the fault shows as soon as the parts come apart.
6. Look at the sides and the back at the end: this is where saw teeth and patches appear, never in front.

## Voxels

- **Size of a cell first**: measure several runs of steps along each axis, one step included, then try half and double against the smallest detail. In perspective the size changes with the distance: lay a grid through the camera, do not measure flat.
- One origin and one size for the whole body, left and right alike. Half a cell of shift is the usual fault: decide whether the middle is a cell or an edge.
- Front and side drawn: a cell exists when both allow it. A detail lost that way means the views disagree.
- Never one cube per cell. Faces between two cells go, flat neighbours of one colour become one rectangle: a solid 10 x 10 x 10 block is 12,000 triangles in cubes, 12 in one box. Pieces that move stay apart.
- `python scripts/grid_cost.py labels.npy --studs 80 --each 28 --other 1200 --cap 20000` counts before building (3D array, 0 for air, a number per colour).

## Studs

- Printed drawing, raised square, round cap or real block? Look at the outline at a grazing angle and at the shadow.
- Note the distance from centre to centre on both axes, where the first one starts, its size, its height, the empty band near the edges. On a curved surface they follow the surface, never the camera.
- Real geometry where they cut the outline or are seen close; inside a face, a normal map (about 12 triangles for a square one, 4n - 4 for a round one with n sides).
- Count: what is left under 20,000 divided by the price of one. All of them must be real and it does not fit? Same spacing, cheaper stud, before removing any.

## Several styles in one model

One line per region in the inventory: faceted body, sharp plates, flat eyes. One origin, one light, one budget. A correction in one region does not touch the others.
