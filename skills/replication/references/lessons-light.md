# Lessons on light, colour, texture: read at the first lamp

## The last pixel
- "What I see the most is the shadows and the texture, the eyes" on a skeleton at 5 of 255 → the light was read face by face then smoothed: a socket, a worn edge, a cast shadow are smaller than a face → `exact.py` compares the render with the picture pixel by pixel and corrects the light layer, eight passes, 12 seconds: 5.9 to 0.6 of 255, points more than 25 off 5.8 % to 0.4 %. Runs inside `--layer`.
- A correction that pleases the number and stains the sides → a face seen edge on gives one pixel to many points of texture → it is trusted less the more it turns away, and an outline pixel, half background, is never read.
- Light used to hide a wrong colour → the hue it may add is bounded: beyond, the tool says `WRONG COLOUR` and leaves the fault visible.
- An eye one pixel too large, invisible at normal size → radius measured every 22 degrees on both pictures, the points of `model.py` moved by the difference: one edit, right at once.

- The white shine of yellow plastic came out yellow, `WRONG COLOUR` over 21,650 pixels at every round, and neither shape nor colour was wrong → a shine is ADDED light, the layer only multiplied → each pixel is split in colour x light + a neutral shine; a pale patch with a sharp rim is refused, it is a label.

## Lamps and shadows
- Key lamp solved blue on a yellow drill → yellow has no blue, nothing measured it → `COLOURED LAMPS`, then `--light --neutral`. Wood makes warm lamps orange the same way; one lamp is really coloured (blue rim)? `--neutral Key,Fill` names the others.
- Everything flat → soft light raised to hide depth errors → depths first.
- Shadows of small rings missing, everything soft → lamps twice too large, found on highlights alone → highlights give the DIRECTION, the edge of a shadow gives the SIZE, two shadows far apart give the DISTANCE.
- Sun at 75 degrees, truth 49 → found from the shadow of a wide low car, where many suns fit → a post, a leg, an aerial decides.
- "Side by side it is not the same at all", while the body was within 4 of 255 → ground shadow 23 too light, its edge too soft → `light_match.py`, setting included.
- Ground corrected to a gap of 1.9, with smudges → two shadow outlines mixed → trace the outline, tones apart inside and outside.
- Hard shadow stains on the body, none in the capture → the game may shade the body softly: sun shadow on the ground only, then the light layer.
- The delivered model opened almost black → no light in the file, AgX view → deliver the lit scene, `scene.py save=`.
- "Too dark", on three models shown as good by eye → the tone curve of Roblox crushed the dark tones, 35 for 52, and nobody had measured the shot → `studio_check.py`, dark, middle and light apart, before showing: [Studio](studio-light.md).
- `LIGHT.md` gave lit panels a quarter of their strength → a formula nobody had tested → a grey block rendered under the same lamps, 4 of 255 apart.

- Horns grey where the picture burns to white, bones too dark near a flame → the light layer obeyed a rule of paint, never lighter than white, and white pixels were not read → light can be more than one: the layer goes up to 3 and white pixels ask for at least that much.
- Every lamp solved to exactly 1.0 → the colour curve was stored in 32 bits, the tiny steps of the solver vanished in it → 64 bits, and a test that moves a lamp. All gains at 1.0 is a failure, never a result.
- Title of the picture painted on a boot, the glove of the next character on the axe → `others.png` was filled at the end → fill it on the first day, as soon as a letter or another character touches the subject.
- A lit eye drawn as a hard yellow disc, orange washed over the whole face → halo set by eye, then subtracted like a lamp → `glow_fit.py` reads its strength at each distance on the darkest surfaces, `scene.py` lays it with a soft edge, the layer takes it off before measuring. No lamp in the eyes.

## Colour
- Model too dark in a game → shade burned into its texture plus the shadows of the engine → clean colours in the model, always.
- Dark patches on the chest → light layer read in a scene without sun shadow, shown in one with it → same `scene.json` before and after.
- Blacks turned navy, cape magenta, body too red → a glow or the ground taken for the colour of the body → solve the body apart, near neutral, away from the glow.
- Yellow-green spots, green gold → one channel over 1, free hue → brightness is measured, hue slides a little.
- Pale edges turned yellow → each channel cut at its own limit → cut the brightness, keep the hue.
- Orange claws stayed brown → faces turned from the sun, no colour is lighter than white → the TOO DARK list: turn the face or its normals.
- Longer horns with pink tips → read again from the reference, which shows sky there → after a change, `repaint.py`.
- Saw teeth, bright rims on fingers, a violet line along a belt → mixed edge pixels → colour comes from the inside of a face, never from its last pixel.
- Checkerboard light and dark tiles swapped through three versions → one global score → measure background and subject apart.

## Atlas and export
- Black lines from far, old atlas back → gaps in the atlas, picture packed under the same name → bleed the colours, new name, reopen.
- Glow planes opaque after export → opacity of exactly 1 → 0.985 at most.
- Finished MP4 two levels darker than the renders → rounding in the yuv420p conversion → compare the encoded file and compensate.
- Black screenshots in Studio → the window was minimised → restore it behind the others.

## Texture taken from the picture
- "The texture is horrible, nothing is the same", on a cannon whose shapes were right → wood and iron drawn by calculation → TAKEN from the picture, its light divided out: `lift.py`. The gap at normal size was already low: only the enlarged pair showed it.
- "The only problem is the texture", on the same cannon once accepted → the largest part had 0.67 points of texture per pixel: the limit of weight had halved what is seen the most, and no measure looked at fine detail → `GRAIN` and gate P18, `SHARP`; compare at 5 times, picture beside render, before saying "same".
- Every crack listed by hand, 73 minutes, refused → drawing what the picture already holds → plain sheets by themselves, then `lift.py all`.
- Shadow of the barrel printed on the plank → lamp 30 degrees off, found by strength alone → place each lamp from the shadow edges first (`lamp.py`), strength after. Two lamps, two sets of edges.
- Orange ovals beside every ring → a thin shadow is darker AND more orange than its wood, a stain is darker and neutral: `lift.py` levels the first and keeps the second. Read `lift/matter.png` beside each small part.
- Pale torn band on a strap the barrel used to hide → two or three pixels of the front part taken for the one behind → `lift.py` ignores that border; enlarge every piece of board 3.
- One white link in a dark chain on board 3, "fixed" for nothing → alone, it lost the neighbours that kept a lamp off it → before touching a texture, read its colour on that very piece: like its neighbours, it is light.
- Veins lost in the shade → a floor added before the division as large as the pixels → floor of .0008 in linear light.
- Hidden side: the end of a part read as a hole, pale stains in the middle of a board → twin faces given two materials, a worn corner copied as plain wood → same material for both twins; look at the sides at 3 times.
- Black drips drawn on wood, invisible → at a grazing lamp every surface shines grey → rough .85 and more for old wood; soot, tar, deep holes: `metal=1` with a colour near 0, the only black that stays black.
- Orange peel on the iron → relief made from the colour at the strength of the wood → a fifth of it on metal.
- Iron tuned by its colour ten times → the lamps were wrong → balls and rounded edges give each lamp first, one solve of lamps and materials together, then hands off.
- A straight cut across the highlight of a tyre → flat pictures laid on a round part → `around=(centre, axis)` for anything turned.
- Texture full of slivers → bits of several frames met at every edge → one frame per part, extend its own colour to the edge.

- A hidden foot lit like a lamp → the white title of the picture, or the rim of the boot spread under it, read as light → `"others"` in `state.json`: `round.py` gives it to every tool, nothing is read there.
- White horns pink, a burnt corner grey → a pixel at 255 has lost its hue → near white, the hue of the layer is free.
- Bright rim of a helmet melted into its front → two faces less than 20 degrees apart painted as one → a hard edge between two faces of more than a quad stays hard.
- A white plate on the side of a helmet, a green nose guard, a black heel on board 2 → a highlight belongs to the view it was read in → `turn.py` keeps the layer whole for the front, grey and between .6 and 1.1 for the other views.
- Crease twice too dark → colour picked in the darkest pixel, then darkened again by the light around → measure crease and skin beside it: the ratio of the two goes to `COLORS`, never the pixel.
- Lit rims grey on their last two pixels, on every outline → the light tool left out the corners that belong to the outline → corrected in `face_paint.py`; if a rim stays grey, look at the bare render first, a lamp cannot do it alone.
- Halo right on a pale cheek, wrong in a dark socket → a halo adds its colour AND multiplies what is under it → `"tint"` beside `"color"` in `glow`.

- The long highlight of a smooth cylinder stopped half way → long quads beside a chamfer share its normals, the shine bends → one more ring 0.03 inside each end of the profile of `turned()`. Seen only in the render.
- Black joints of the boards turned into a grey veil on the end seen edge-on, and no colour took it off → the sky (.32) and a rim lamp shine on the wood there, a layer that multiplies cannot remove a shine → wood rough .85, sky under .1 when the picture has true blacks, look at `plain.png` before the texture.
- The outline of every strap still drawn on the boards once they were taken off → each iron throws a soft dark band on the wood around it, a shadow left in the matter; and the hidden wood was cut there → `lift.py` measures the band on each side of the edges and gives it to the light, and cuts from the middle of the boards. Open `2-parts.png` large all the same.
- A curl on the end of the chest, seen only from the left → the shadow of the handle, printed in the picture, taken for wood → `"printed": {"Box": [[x0,y0,x1,y1]]}` in `state.json`: the board is sewn there, the shadow goes to the light.
- Flat grey-green lines where forged iron shines → at `metal` 1 a base colour cannot go over white → forged iron about .55, its shine then fits.

- Grey, flat glass and stains behind it → the picture mixes the glass and what it hides → the rest first on a picture without the glass, then the light of the glass alone: [glass](glass.md).
- Blue, red, green stains at the edge of a dark bronze → divided by almost no light, and the hue of the reflections taken for the metal → lower the coloured lamp, `METAL_HUE`, missing light laid on apart: [glass](glass.md).

## Shiny bodies
Eighteen lessons of their own at the end of [realistic](realistic.md): read them before the first reflection.
- Red glossy paint came out hammered, its white strip broken into grains, `GRAIN` strength 3.1 → the scratches had become deep relief and the slow part of the shine was taken for matter → `"finish": {"paint": {"fine": 10, "relief": 0.03}}` in `state.json`, then `lift.py`. A `GRAIN` strength far over 1 is as wrong as one far under.
- A lamp lowered to darken the inside of a horn turned its rim pale blue → a lamp touches every part, and only the total was read → read `LOST SINCE THE ROUND BEFORE` after every change of lamp.
