"""Painted facets: ice, crystal, gem, cut metal.

Read the paint of every facet the picture shows, invent only the ones no view shows.

    lum = clean(light(picture), floor=20)               # lightness 0 to 100, ink removed
    seen = trace(lum, xy, centre)                       # xy: where each texel falls in the picture
    seen = np.maximum(seen, ridge(lum, a, b, along))    # the edge as bright as the picture shows it
    tone = tone_of(seen, ramp)                          # place on a dark to light colour ramp
    tone, white = invent(uv, number, base, edges, size) # a facet hidden in every view
    report = check(reference, render, idmap(polys, (width, height)))

Pictures are (height, width) arrays. In trace and ridge the centre of the first pixel is (0.5, 0.5).
light, tone_of and invent need numpy only; the others import SciPy or Pillow when called, because
the Python of Blender has neither. Without arguments: self-test.
"""
import numpy as np


def light(rgb):
    """CIELAB L* of sRGB colours 0 to 255, last axis r, g, b (alpha ignored)."""
    c = np.asarray(rgb, float)[..., :3] / 255
    c = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    y = c @ [.2126729, .7151522, .0721750]
    return 116 * np.where(y > .008856, np.cbrt(y), 7.787 * y + 16 / 116) - 16


def tone_of(value, ramp):
    """Tone 0 to 1 whose lightness on the ramp (rows of rgb, dark to light) is `value`."""
    steps = light(ramp)
    if not (np.diff(steps) > 0).all():
        raise ValueError("ramp: every row must be lighter than the one before, sort it dark to light")
    return np.interp(value, steps, np.linspace(0, 1, len(steps)))


def idmap(polys, size):
    """Number of the nearest polygon at each pixel, -1 for none. polys: (xy, depth) or None."""
    from PIL import Image, ImageDraw
    width, height = size
    ids = np.full((height, width), -1)
    near = np.full((height, width), np.inf)
    for number, poly in enumerate(polys):
        if poly is None:
            continue
        xy, depth = np.asarray(poly[0], float), np.asarray(poly[1], float)
        mask = Image.new("L", (width, height))
        ImageDraw.Draw(mask).polygon([tuple(p) for p in xy.tolist()], fill=1)
        rows, cols = np.nonzero(np.asarray(mask))
        plane = np.linalg.lstsq(np.c_[xy, np.ones(len(xy))], depth, rcond=None)[0]
        z = np.c_[cols, rows, np.ones(len(cols))] @ plane
        front = z < near[rows, cols]
        rows, cols = rows[front], cols[front]
        near[rows, cols], ids[rows, cols] = z[front], number
    return ids


def _read(picture, xy, order):
    """Values at (x, y) positions; the half pixel is the gap between a pixel's centre and its index."""
    from scipy import ndimage
    x, y = np.moveaxis(np.asarray(xy, float), -1, 0) - .5
    return ndimage.map_coordinates(picture, [y, x], order=order, mode="nearest")


def trace(lum, xy, centre, inset=1.3, step=5., edge=.22, blur=.6):
    """Lightness per texel, grouped in flat planes `step` apart with crisp limits."""
    from scipy import ndimage
    xy = np.asarray(xy, float)
    pull = np.asarray(centre, float) - xy
    far = np.linalg.norm(pull, axis=-1, keepdims=True)
    xy = xy + pull * np.minimum(1, inset / np.maximum(far, 1e-12))  # keeps the outline out
    level = _read(ndimage.gaussian_filter(np.asarray(lum, float), blur, mode="nearest"), xy, 3) / step
    whole = np.floor(level)
    t = np.clip((level - whole - .5 + edge) / max(2 * edge, 1e-9), 0, 1)
    return np.clip((whole + t * t * (3 - 2 * t)) * step, 0, 100)


def clean(lum, floor):
    """Pixels darker than `floor` (ink, background) take the value of the nearest one that is not."""
    from scipy import ndimage
    lum = np.asarray(lum, float)
    dark = lum < floor
    if dark.all():
        raise ValueError(f"the whole picture is darker than floor={floor}, lower it")
    near = ndimage.distance_transform_edt(dark, return_distances=False, return_indices=True)
    return lum[tuple(near)]


def ridge(lum, start, end, along, reach=3):
    """Lightness on the edge between two seen facets, at the shares `along` from start to end."""
    from scipy import ndimage
    start, end = np.asarray(start, float), np.asarray(end, float)
    bright = ndimage.maximum_filter(np.asarray(lum, float), size=reach, mode="nearest")
    return _read(bright, start + np.asarray(along, float)[..., None] * (end - start), 1)


def _shards(uv, size, rng):
    """Number of the long straight-sided cell each texel is in, set across the facet at 20 to 50 degrees."""
    angle = np.radians(rng.uniform(20, 50)) * rng.choice([-1, 1])
    c, s = np.cos(angle), np.sin(angle)
    # Squeezing one axis before the nearest-seed test makes long cells and keeps their limits straight.
    at = uv @ np.array([[c, -s], [s, c]]) / (size * np.array([.62, .2]))
    low = np.floor(at.min(0)) - 1
    count = (np.ceil(at.max(0)) + 1 - low).astype(int)
    grid = np.stack(np.meshgrid(*map(np.arange, count), indexing="ij"), -1).reshape(-1, 2)
    seeds = low + grid + rng.uniform(.1, .9, (len(grid), 2))
    best, cell = np.full(len(at), np.inf), np.zeros(len(at), int)
    for k, seed in enumerate(seeds):
        d = ((at - seed) ** 2).sum(1)
        closer = d < best
        best[closer], cell[closer] = d[closer], k
    return np.unique(cell, return_inverse=True)[1]


def invent(uv, facet, base, edges=(), size=1., corners=()):
    """(tone 0 to 1, white 0 to 0.85) for a facet no view shows; same inputs, same drawing.

    edges: (distance, lit, number, along) each, corners: (distance, lit) each, distances per texel.
    """
    uv = np.asarray(uv, float)
    shape, flat = uv.shape[:-1], uv.reshape(-1, 2)
    facet = int(facet) % 2 ** 32
    rng = np.random.default_rng(facet)
    cell = _shards(flat, size, rng)
    cells = cell.max() + 1
    some = max(1, round(cells * .22))
    shift = rng.uniform(-.02, .02, cells)
    order = rng.permutation(cells)
    shift[order[:some]] += .17
    shift[order[some:2 * some]] -= .14
    tone = base + shift[cell] + .16 * (flat[:, 1] - flat[:, 1].mean()) / size

    thick = np.ones(len(flat))
    stretch = rng.uniform(1, 1.6, cells)[cell]  # the patch stops on shard limits, not on a circle
    for far, lit in corners:
        if lit > .45:
            far = np.broadcast_to(far, shape).ravel() / size
            thick += 1.5 * lit * np.clip(1 - far / .3, 0, 1)
            tone += (.84 - tone) * .8 * lit * np.clip(1 - far * stretch / (.5 * lit), 0, 1)

    white = np.zeros(len(flat))
    most = max((e[1] for e in edges), default=0)
    for far, lit, number, along in edges:
        own = np.random.default_rng([facet, int(number) % 2 ** 32])
        if lit <= .4 or own.random() < .3 and lit < most:  # some lit edges stay bare, never the brightest
            continue
        far, along = (np.broadcast_to(a, shape).ravel() for a in (far, along))
        gaps, half = own.uniform(0, 1, 3), own.uniform(.02, .07, 3)
        drawn = (np.abs(along[:, None] - gaps) > half).all(1)
        line = np.clip(2 - far / (.016 * size * lit * thick), 0, 1)  # full to that width, gone at twice
        white = np.maximum(white, .85 * line * drawn)
    return np.clip(tone, 0, 1).reshape(shape), white.reshape(shape)


def check(reference, render, ids, erode=6, least=150, inner=.6, match=.85):
    """Compare two rgb pictures facet by facet: median lightness, and detail left off the best plane."""
    from scipy import ndimage
    reference, render, ids = map(np.asarray, (reference, render, ids))
    if not reference.shape[:2] == render.shape[:2] == ids.shape:
        raise ValueError("reference, render and ids must have the same width and height")
    pictures = light(reference), light(render)
    rows = []
    for number, box in enumerate(ndimage.find_objects(ids.astype(int) + 1)):
        if box is None:
            continue
        mask = ids[box] == number
        if erode > 0:  # scipy reads 0 as "until nothing is left"
            mask = ndimage.binary_erosion(mask, iterations=erode)
        y, x = np.nonzero(mask)
        if len(x) < max(least, 1):
            continue
        flat = np.c_[x, y, np.ones(len(x))]
        row = []
        for lum in pictures:
            v = lum[box][mask]
            row += [np.median(v), (v - flat @ np.linalg.lstsq(flat, v, rcond=None)[0]).std()]
        rows.append(row)
    if len(rows) < 3:
        raise ValueError(f"{len(rows)} facets left, 3 needed: lower erode or least, or use bigger pictures")
    seen, seen_in, made, made_in = np.array(rows).T
    want, got = seen_in.mean(), made_in.mean()
    ratio = got / want if want > 1e-9 else 1.  # flat reference: no detail can be missing
    alike = np.corrcoef(seen, made)[0, 1] if min(np.ptp(seen), np.ptp(made)) > 1e-9 else 0.
    inspect = []
    if ratio < inner:
        inspect.append(f"facets too flat: {ratio:.2f} of the detail of the reference, {inner} needed")
    if alike < match:
        inspect.append(f"facets not as light or dark as in the reference: match {alike:.2f}, {match} needed")
    return {"facets": len(rows), "inner_reference": round(float(want), 3), "inner_render": round(float(got), 3),
            "facet_match": round(float(alike), 3), "inner_ratio": round(float(ratio), 3), "inspect": inspect}


def _selftest():
    import os
    import subprocess
    import sys
    bare = ("import sys; sys.modules.update(scipy=None, PIL=None); sys.path.insert(0, sys.argv[1]); import facets; "
            "facets.tone_of(50, [[0] * 3, [255] * 3]); facets.invent([[0, 0], [1, 1]], 1, .5)")
    subprocess.run([sys.executable, "-B", "-c", bare, os.path.dirname(os.path.abspath(__file__))], check=True)
    assert np.allclose(light([[0, 0, 0], [255, 255, 255]]), [0, 100], atol=1e-3)
    assert np.isclose(tone_of(light([90, 90, 90]), [[0] * 3, [90] * 3, [255] * 3]), .5)
    square = np.array([[0, 0], [59, 0], [59, 59], [0, 59]])
    ids = idmap([(square, [2] * 4), None, (square / 2, [1] * 4), (square, [2] * 4)], (60, 60))
    assert ids[5, 5] == 2 and ids[50, 50] == 0
    step = np.where(np.arange(40) < 20, 30., 62.) * np.ones((40, 1))
    got = trace(step, [[5, 20], [35, 20]], (20, 20))
    assert np.allclose(got, [30, 60], atol=1)
    assert clean([[5, 50, 60]], 20)[0, 0] == 50
    assert np.allclose(ridge(step, (19.5, 5), (19.5, 30), [0, .5, 1]), 62)
    v, u = np.mgrid[.5:64, .5:64] / 64
    uv = np.stack([u, v], -1)
    tone, white = invent(uv, 3, .5)
    assert not white.any() and np.ptp(tone) > .25 and not np.array_equal(tone, invent(uv, 4, .5)[0])
    lit = [invent(uv, k, .5, [(u, 1., 0, v)], 1., [(np.hypot(u, v), 1.)])[1] for k in range(12)]
    assert all(w.any() and w.max() <= .85 for w in lit)
    assert all(not w[:, 8:].any() for w in lit)
    rng = np.random.default_rng(0)
    ids = np.repeat(np.arange(4), 30) * np.ones((40, 1), int)
    picture = np.repeat((ids * 50 + rng.integers(0, 30, ids.shape))[..., None], 3, 2)
    assert check(picture, picture, ids)["inspect"] == []
    assert len(check(picture, 255 - np.repeat(ids[..., None] * 50, 3, 2), ids)["inspect"]) == 2


if __name__ == "__main__":
    _selftest()
    print("facets.py OK")
