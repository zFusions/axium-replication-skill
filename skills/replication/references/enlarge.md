# Enlarge the reference, with a critical eye

A game capture often shows a head in 90 px and a chain bar in 3 px. Traced at that size, a demon came out with thin chains, a plain face and a flat chest star, while every number was good. Enlarged, all of it was visible at once. But enlarging is a GUESS: it also bends, melts and mixes.

## Decide

`round.py --start` has already said it for the whole picture. Once the inventory is written, `python scripts/upscale.py reference.png out_big.png --judge --parts state.json` says it for the parts: under 1,000 px, a seen part under 40 px, a soft picture. **Ask again after the inventory, always**: a cannon of 1,119 px passed as "large enough" while its bolts were 14 px and its chain bars 5. Built from the small picture, the bar of a ring came out half as thick and the links too thin. Only the squares around the small parts are enlarged then. Then look: staircase edges, blocks, a face you cannot describe facet by facet. A sharp picture of 3,000 px needs nothing.

**The smallest factor that is enough.** 2 when the smallest part then shows 100 px, 4 for a tiny one. The tool chooses, `--factor` decides otherwise. On one capture, the doubtful surface was 2.9 % at 4 and 1.1 % at 2. More is not better: beyond what the picture holds, everything is invented.

## Do it

1. `python scripts/calm.py --max 900 -- <python with onnxruntime> scripts/upscale.py reference.png out_big.png --parts state.json`. It finds a Real-ESRGAN x4 model already on the computer (the free Windows app "Upscal" brings one), on the processor, 165 seconds for 833 x 608. No picture leaves the computer.
2. No model: the picture the person enlarged, or their agreement to a download, with name, source and size. Never a website.
3. `ok` must be true: reduced again it falls back on the original. Put the report in `trace_on` of `state.json`.
4. Enlarged by someone else: `upscale.py --doubt reference.png big.png doubt.png`.
5. Read corners with `python scripts/trace.py grid reference.png out_big.png x0,y0,x1,y1 zone.png`, in pixels of the reference.

## WARNING: textures and patterns can be broken

Enlarging changes textures: scales become scratches, bricks bend, two materials run into each other, a grid gets dashed, letters change. Open `doubt.png`: red is fine drawing the original does not support. Then for each part, look at the original beside it, without smoothing (left of `trace.py trio`):

- a hint in the original, even two pixels: real, trace the clean shape
- nothing there: invented, leave it out
- a waving edge, a melted corner: draw the straight one of the style
- a repeated pattern: size, direction and number of repeats are read on the ORIGINAL, then drawn clean
- colours, light, paint and every comparison: always the original

## The picture you received was already enlarged, and has faults

`already_enlarged` over 1 catches only a soft enlarging. A sharp one made by an AI passes: no tool here detects it, your eyes do. Signs:

- two parts that melt into each other, a line that starts on one part and ends on another
- the same detail different at each repeat: links that fuse, teeth of random size, scales that become hair
- a part that cannot be built: a strap that goes nowhere, a hole with no depth, a third eye corner
- waxy flat areas beside over-sharp edges, bright halos along edges

Then:

1. Ask for the original file, once, and go on without waiting.
2. Never copy the fault. Mark the part in the inventory: `"source_fault": "two links fused"`, `"rebuilt_from": "..."`. The gate asks for both.
3. Rebuild from, in this order: the same part elsewhere in the picture where it is clean, the other side, another picture of the same object, the way such a thing is made. Keep the outline, size, place and colours that are sure.
4. Tell the person which parts were rebuilt. If two readings are possible and the part is at the centre of the picture, show both.

Doubt between "fault" and "strange but wanted": wanted if it is clean, sharp on both sides and repeated. Then copy it.

## Small repeated parts: chains, teeth, spikes, abs

Measure the bar on three links. Read how each link is turned: usually both about half way, one with its right bar near, the next with its left bar near. The near bar is bright and wide, the far one dark and thin. One line per link, drawn with `trace.py` over the picture: three rounds take a minute, three renders take ten.
