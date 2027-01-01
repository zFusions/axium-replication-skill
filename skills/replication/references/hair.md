# Hair, fur tufts, feathers, tentacles: many curved pieces

Complicated hair is not one shape, it is 20 to 80 simple ones in the right order. The eye reads the outline, then the big flow, then the parting of each lock, then the shine.

## Read

1. Enlarge. Number the locks from front to back: a line that continues belongs to the lock in front.
2. For each lock: 4 to 8 points along its MIDDLE from root to tip, its width at 3 to 5 of them, which side turns away (darker). In reference pixels, with `trace.py grid`.
3. Group them: back mass, sides, fringe, loose locks, braid. Ten large locks give the likeness, do them first and compare.

## Build

- The skull first, closed, under the hair. Without it the depth of every lock is a guess.
- One lock = one object = one closed swept shape. Root point ON the skull, sunk 5 to 10 % of its length; the middle points pushed off the skull by the thickness of the locks below. Origin at the root: it can swing later.
- Section: a lens or a diamond of 4 to 8 sides, wide and flat (thickness 25 to 45 % of the width), wide side facing out from the skull. Low poly: 4 sides, 5 to 8 rings. Smooth style: 8 sides, 10 to 16 rings.
- Width follows the measured points, widest around one third, tip closed on one point. A constant width looks like spaghetti.
- Carry the section along the curve from ring to ring (parallel transport), with a turn you control. The usual frame flips at the bend.
- Spacing: neighbours overlap by about a third of their width. A gap that shows the skull and is not in the reference is a missing lock.
- Braid: what the eye sees is two columns of lobes. One `bead` per lobe, turned about 30 degrees one way on the left, 60 to 80 the other way on the right, each covering the next, on a thin core `tube`. Real strands crossing only for a close view. Read the place, size and turn of every lobe, count them.
- The first point of each lock starts INSIDE the skull: a lock that only touches comes off when it turns.
- `lock()` of `kit.py` does the surface, one line per lock, `out=` the centre of the skull. Realistic or smooth style: `sides=12, rings=16`, `soft=180`.

## Colour and shine

Root to tip gradient: a material with several colours in `kit.py`; two shades at the root (front, back) are two materials. Read the place of the change on three locks: it can follow the lock or the height on the head. The shape of the shine tells the section: long thin lines = round, even section with 16 rings or more; blobs = too flat, or a width that swells too fast. The shine band crosses the locks at the same height on the head: it follows the head, not each lock. Painted style: paint the band. Realistic: `Anisotropic` with the tangent along the lock, or real strands (`bpy.data.hair_curves`, Principled Hair, Cycles only) grown between the traced locks; not for a game nor for print, and not proven here.

## Face under the hair

Head = one closed shape, sections every 3 to 10 px, closer at the nose and the mouth. The jaw and the cheek decide the likeness: `edges.py` on the head alone, then the shadow side of the nose. Eyes, brows and lips lie ON it: `face = surface(*head)`, then `pad` and `band`, one object per layer (white, iris with a gradient, pupil, shine, lashes), each 0.02 of a head in front of the last. Bow, ribbon: `ribbon`. Every fold and light edge of a bow is geometry, it catches light.

## Check

Outline first (`edges.py`: the locks with a large `p95`), then the partings, enlarged pairs. Then from the side and behind: a wig glued on the front is the usual fault. Say that the back is deduced.
