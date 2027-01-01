# Glow attached to the model

For halos, lit eyes, sparks around a weapon, dust. A spell or an attack filmed in a clip belongs to the skill `replication`. Do this last, with shape, light and colour already right.

1. Zoom in and list each glow in the inventory: box, shape, colour at the core, in the middle and at the edge, what it hangs on, what it lights. Effects from another character in the picture are not yours: leave them out and say so.
2. A glow has three sizes: small and near white, medium and coloured, large and deep. One disc looks like a sticker. Push the large one behind the model.
3. Glow adds light. Use additive cards or an emission mask, never a grey transparent plate. Sample over a dark and a bright background to tell added light from a solid colour.
4. Lightning is one jagged ribbon of 6 to 9 traced points, wide at the root, thin at the tip, a white core inside a coloured edge. Copy each bolt: its place, angles and number of branches. Random bolts are seen at once.
5. A glow clipped to white or to one full channel hides its strength. Read it on the smoothed edge pixels and on what it lights: too strong makes the outline look larger, too weak smaller.
6. Particles: count them, copy sizes and positions in the picture, then spread them in depth.
7. **Eyes.** Enlarge 8 times. Measure the height, the tilt, the gap between them, the white core and the coloured edge. Put them inside the socket. An eye one pixel too high changes the expression.
8. **Halo around a lit part.** `glow_fit.py reference.png ids.png Fx_Eyes --write scene.json`: colour and strength at each distance, read on the darkest surfaces. It is a layer of the scene: neither a lamp nor a piece. In Roblox: a round soft picture facing the camera (BillboardGui, LightInfluence 0) or Bloom.
9. Glows that touch the body change its colours. Render with and without them, give both to `face_paint.py`, so their light is not counted twice.
10. Keep effects in their own file and objects with a common prefix such as `Fx_`. If they move, the last frame leads back to the first without a jump. The still picture must match at one named frame.
11. In Roblox a texture stops Neon from glowing, and glTF blending may become plain transparency. Say that the effects must be rebuilt with emitters, beams or an emission mask, and that they are untested until seen there.

Compare each glow in its own pair, at the same size, before closing P8.
