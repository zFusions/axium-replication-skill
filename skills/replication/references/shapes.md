# Difficult shapes

Look for the shape in the table, read that part only. Everything is written in `model.py` with [kit.py](../scripts/kit.py); its header has every block.

| Shape | Part |
|---|---|
| Socket, sunk star, slot, open mouth, arch, barrel | 1 |
| Trim, engraved line, braid, scales, repeated relief | 2 |
| Horn, tentacle, branch, tail, scroll | 3 |
| Wing, membrane, fin, leaf | 4 |
| Cape, cloth, strap around something | 5 |
| Emblem, plate, traced outline with holes, blade | 6 |
| Gem, glass, chain, engraved gold | 7 |
| Front and side drawings that agree | 8 |

## 1. Hollow

**Four things, never a dark patch**: the lip (its width is seen), the wall going down, the floor, then what sits in it. The floor starts under the lip, or a dark line runs around.

- Depth: the shadow on the wall gives it. Nothing to read: a third of the opening's width for a socket, all of it for a slot.
- An open mouth or a helmet has a palate, a back and sides of its own, closed, darker by its real colour, not by paint.
- Eyelid and brow go OVER the hole: pieces of their own, crossing its edge.
- Check with the insert removed, and turned by 30 degrees: a flat black disc shows at once.
- A doubt about the depth of a part behind another: `depth_probe.py`, one ray per marked pixel.

## 2. Relief and repeated detail

- Under 2 pixels: texture. From 2 to 5: a small step with one bevel. Over 5: a real shape with its own side.
- A ridge is one continuous line, not a row of cones. Trace its two edges and its crest, then a `tube` or a `band` with the widths read at each point.
- Braid, rope, scales: measure the step (distance from one to the next) and the phase (where the first one starts), count them, then place them by length along the line. Large scales are pieces, small ones are drawn.
- A pattern that turns a corner keeps its step: spread it over the whole length, not side by side.
- An engraved line: a groove of three faces, or a dark line in the texture when it is under 2 pixels.

## 3. Curves with a changing thickness

`tube(points)` for a round one, `lock(...)` for a flat one, `loft` when the section changes shape.

- Points at the root, at each change of bend, at the tip. Between two rings the middle of the chord stays within half a pixel: angle of a step at most 2 acos(1 - e / R), e the gap allowed, R the radius of the bend.
- The root is wider and goes INTO its carrier; the tip is a small end, not a needle with twelve sides.
- Bent in front and from the side: read the side on the shadow, on another view, or take the plane the creature would need. Never flat by default.
- A branch: the thick one goes through, the thin one starts inside it.
- Scroll, spiral: radius read every quarter turn, no turn touching the next unless the picture shows it.

## 4. Wing, fin, leaf

1. Bones first: leading edge, joint, wrist, ribs. They carry the thickness.
2. Membrane between two ribs: it sags. A curve of a tenth of the span, thicker near the bone, an edge of its own.
3. Feathers: each a closed blade, in rows, the back row first, each covering a third of the next. Valleys traced as well as tips.
4. Height of the root checked from behind: it leaves the shoulder blade, not the neck, not the waist.
5. Origin at the shoulder, whole and closed at its hidden end, so it can flap.

## 5. Cloth

- Three sizes of folds: the big fall (two or three per cape), the creases where it is held, the hem. Low poly keeps the first two.
- It has a thickness and an inside of its own colour. `solid(..., relief=-1)` gives a parallel sheet.
- It starts from what holds it: brooch, shoulder, belt. Nothing hangs from the air.
- Wound around something: `wrap.band`, the turns with the same step, an end that goes under.

## 6. Traced outline

- Trace at 6 to 9 times, a point at each corner and each change of bend, in order, holes apart. `solid(..., holes=)` or `prism`.
- A plate with a fold is two planes that share the edge. A plate that bends is a row of planes, one per tone you see.
- The bevel is the bright line of the edge: its width in pixels is the width to give. One segment under 5 pixels. One tiny side blocks the bevel of the whole piece: remove steps of the outline under half a pixel, or `clamp=False`.
- A blade: middle ridge, edge, thickness seen at the tip; axis straight from the handle to the point, checked with a ruler.
- The far side carries the same drawing: `other_side("Emblem")`.

## Lettering

- **Path B, or letters under 40 px high**: nothing to model, `lift.py` takes them with the texture. Check them enlarged on `lift/matter.png`.
- **Flat colours, drawn on the surface**: one `band` per stroke, `off=.005`, `thick` as small, `into=` the plate that carries it. Curves of 6 to 8 points.
- **Sharp or raised letters, numbers, logo, on a plate, a tilted plate or a barrel**: `trace.py marks picture.png marks.json check.png box ...` reads their outlines and holes at a fraction of a pixel, `stamp(mark, place, "ink")` of `kit.py` lays each one. 30 to 120 triangles each: a long sentence goes in the texture. Fewer: `off=.7`.
- **Irons, hinges, straps, trims that go over a bend (chest, trunk, step, box)**: one drawing, not one per face. `unroll.py ... fold` lays the whole bent face flat with a ruler; the same x and s go to `stamp(dict(out=..., holes=...), Fold(profile, along), "iron", high=.07)`, cut at each fold by itself. The same ornament several times: `--same` lays the copies on each other, trace the mean ONCE. Closed pieces are the rule; glued for ever on a part and short of triangles, `deep=None` leaves out the hidden underside, a third less. Give the finest outline only where the picture looks.
- Never a font that looks close: width of the strokes, slope and spacing are read on the picture.

## 7. Gem, glass, chain, gold

- **Gem**: a table, a crown, a girdle, a point behind. One tone per facet, the bright one opposite the lamp. Seen through: back faces and an inside colour.
- **Glass in Roblox**: `Transparency` on the part and a rim of its own colour, no refraction. Say it before. Something stands behind it: [glass](glass.md).
- **Chain**: centre and half length of each link in PIXELS, one link in front, the next on its edge, alternately. They cross without touching. Bar thickness measured on three links. `hoop` or `link`. Ends hung on something.
- **Engraved gold**: warm highlights, brown hollows, never black. Relief of step 2, then the light of the scene.

## 8. Front and side drawings that agree

Both to the same height, same feet. Every 10 % of the height: width on the front, depth on the side. Each pair is a section: `loft`. The corner of a section is square, round or in between: read it on the shading, the outlines do not say it. Check on a three quarter view, the only one that shows a wrong corner. The two do not agree: [views](views.md).

## When a shape resists

Same fault after two corrections: change the way of building it, not the numbers (traced facets in place of a loft, two pieces in place of one). Still wrong: search the Internet for how people build that very thing in low poly, read, adapt. Never download a model of the subject: it is a copy of someone else, and it hides what you did not see.
