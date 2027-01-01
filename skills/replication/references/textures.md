# Textures: blurred, bleeding, wrong colour

Where the texture comes from: flat faces, `COLORS` and `MATERIALS` of `kit.py`; wood, iron, stone, cloth, `lift.py` ([realistic](realistic.md)); light, never in it. This page is for when it looks wrong.

## Find the first place where it goes wrong

Same crop, same camera, at real size: reference, atlas alone, render, reopened file, Studio. The first one that differs is guilty, the ones after it only repeat it.

| Seen | Usual cause | Do |
|---|---|---|
| Blurred everywhere | fewer pixels in the reference than on the render | nothing to gain by enlarging: redraw the edges as shapes, keep the grain by material |
| Blurred on one part | its island is small | give it more room, take it from what is far or hidden; pictures at 2,048 only for the one or two parts that fill the view |
| Sharp in Blender, blurred in Studio | picture reduced at the import, low graphics, streaming not finished | wait, raise the quality, compare again at the same distance before touching the file |
| Dark or light thread along a seam | empty pixels between islands | 4 pixels of colour around each island for each halving of the size: 8 at 1,024 |
| Line that moves when turning | pattern projected from the front | lay it by the shape: `grain=`, `around=`, or the unfolding of the part |
| Stretched on the sides | same | same, and look at 90 degrees |
| Black triangle | face without surface in the atlas | `uv_check.py`, then build the face again |
| Colours all shifted the same way | light or colour curve, not the paint | `tone_check.py`, then `light.py`; never repaint for that |
| One colour off | the table | `TINT` in the round gives the value to write |
| Whites burned | too much light | lower the lamp before touching the white |

## A single drawing with drawn light

An illustration paints its light by hand. Three questions per tone: is it on the left and the right alike (colour, keep it), does it follow the lamp (light, leave it to the scene), is it an ink line?

- **Ink line** around the shapes: the outline of the drawing is a style, not a shadow. Even width: a dark band on the border of the part, or an inverted shell a little larger, faces turned inwards. Roblox `Highlight` gives a line around the whole object, not between its parts. Width measured on five places, as a share of the head.
- **Brush strokes**: five to ten large ones drawn on the part, following its shape. Not a filter.
- **Colour of the hollows** drawn warmer or bluer than the base: a colour of its own, `LIGHT.update(...)`.

## Before the upload

`roblox.py` checks size, weight, one material and one unfolding per part. The normal map is OpenGL. The colour map is sRGB, the others are not. Look at each map alone once: an empty or inverted one goes unnoticed on the render.
