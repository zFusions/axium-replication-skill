"""Cuffs, belts, collars and straps fitted on a real slice of the limb that wears them.

    axis = plane((1, 0, .2), (0, 1, -.1))       # drawn edge in front and side view, 0 = depth not seen
    V, F, UV, loop = band(verts, faces, centre, axis, width, gap, wall)
    V, F = keeper(loop_a, loop_b, .2, .25, width, wall, reach, centre)     # box strap across two bands
    for point, normal in studs(loop, 8, centre, axis): ...                 # sink each 20 to 30 % of its height

Pass the bare limb, without its armour; faces may have any size. numpy only, inside or outside Blender.
Without arguments: self-test.
"""
import numpy as np


def _unit(v, name):
    v = np.asarray(v, float)
    size = np.linalg.norm(v)
    if not 1e-12 < size < np.inf:
        raise ValueError(f"{name}: no direction, its length is zero or not finite")
    return v / size


def _frame(axis, up):
    """a along the axis, u and w across it, with u x w = a."""
    a, up = _unit(axis, "axis"), _unit(up, "up")
    u = up - (up @ a) * a
    if np.linalg.norm(u) < 1e-6:  # an upright limb: take the world axis most square to it
        u = np.eye(3)[np.argmin(abs(a))]
        u = u - (u @ a) * a
    u = _unit(u, "up")
    return a, u, np.cross(a, u)


def plane(edge_a, edge_b):
    """Axis of a band from its drawn edge in two views, each a 3D direction with 0 for the hidden depth."""
    a, b = np.asarray(edge_a, float), np.asarray(edge_b, float)
    n = np.cross(a, b)
    if not np.linalg.norm(n) > 1e-6 * np.linalg.norm(a) * np.linalg.norm(b):
        raise ValueError("the two edges are parallel: give the edge as drawn in two different views")
    return _unit(n, "edges")


def section(verts, faces, centre, axis, up=(0, 0, 1)):
    """2D points (along u, along w) where the plane cuts the edges of the mesh, measured from the centre."""
    a, u, w = _frame(axis, up)
    p = np.asarray(verts, float) - np.asarray(centre, float)
    edges = {(min(e), max(e)) for f in faces for e in zip(f, [*f[1:], f[0]])}
    i, j = np.array(sorted(edges), int).reshape(-1, 2).T
    h = p @ a
    cut = (h[i] >= 0) != (h[j] >= 0)
    i, j = i[cut], j[cut]
    if len(i) < 3:
        raise ValueError("the plane misses the limb: check centre, axis and width")
    at = p[i] + (h[i] / (h[i] - h[j]))[:, None] * (p[j] - p[i])
    return at @ np.c_[u, w]


def ring(points, corners=10, gap=0., turn=0.):
    """Convex outline (corners, 2) around 2D points, with the same clearance on all sides."""
    if corners < 4:
        raise ValueError("corners: 4 or more")
    step = 2 * np.pi / corners
    angle = turn + np.arange(corners) * step
    d = np.c_[np.cos(angle), np.sin(angle)]
    h = (np.asarray(points, float) @ d.T).max(0) + gap
    along = (np.roll(h, -1) - h * np.cos(step)) / np.sin(step)  # from the foot of side i to the next side
    return h[:, None] * d + along[:, None] * np.c_[-d[:, 1], d[:, 0]]


def band(verts, faces, centre, axis, width, gap, wall, up=(0, 0, 1), corners=10, turn=0.):
    """Closed hollow cuff: (V, F, UV, loop). `loop` is the middle of the outer face, for studs and keeper."""
    if not (width > 0 and wall > 0 and gap >= 0):
        raise ValueError("band: width and wall must be above 0, gap 0 or more")
    a, u, w = _frame(axis, up)
    inner, outer = [], []
    for side in -.5, .5:
        middle = np.asarray(centre, float) + a * width * side
        cut = section(verts, faces, middle, axis, up)
        for rings, off in (inner, gap), (outer, gap + wall):
            rings.append(middle + ring(cut, corners, off, turn) @ [u, w])
    loop = (outer[0] + outer[1]) / 2

    rows = np.array([outer[0], outer[1], inner[1], inner[0], outer[0]])
    V = np.concatenate([rows, rows[:, :1]], 1).reshape(-1, 3)  # repeated column: the seam of the UV
    n = corners + 1
    F = [(r * n + i, r * n + i + 1, r * n + n + i + 1, r * n + n + i) for r in range(4) for i in range(corners)]
    across = np.cumsum([0, width, wall, width, wall])
    UV = [(x, y) for y in across.tolist() for x in _lengths(loop).tolist()]
    return [tuple(p) for p in V.tolist()], F, UV, loop


def _lengths(loop):
    """Distance round the closed loop at each point, the whole length last."""
    return np.r_[0, np.cumsum(np.linalg.norm(np.roll(loop, -1, 0) - loop, axis=1))]


def _on_loop(loop, share):
    """Point at a share of the length of a closed loop, and the unit direction of the edge it is on."""
    loop = np.asarray(loop, float)
    far = _lengths(loop)
    at = share % 1 * far[-1]
    # The margin puts a place that falls on a corner on the edge that starts there, whatever the rounding.
    i = min(np.searchsorted(far, at + 1e-9 * far[-1], side="right") - 1, len(loop) - 1)
    edge = loop[(i + 1) % len(loop)] - loop[i]
    return loop[i] + edge * (at - far[i]) / (far[i + 1] - far[i]), _unit(edge, "loop edge")


def _outward(n, point, centre):
    return n if n @ (point - np.asarray(centre, float)) >= 0 else -n


def keeper(loop_a, loop_b, at_a, at_b, width, wall, reach, centre):
    """Closed box strap across two bands: (8 points, 6 quads). Different shares at_a, at_b give a slant."""
    if not (width > 0 and wall > 0):
        raise ValueError("keeper: width and wall must be above 0")
    a, along_a = _on_loop(loop_a, at_a)
    b, along_b = _on_loop(loop_b, at_b)
    way = _unit(b - a, "keeper, the two places are the same")
    along = along_a + along_b * (1 if along_a @ along_b >= 0 else -1)
    out = _outward(_unit(np.cross(way, along), "keeper, strap along the bands"), (a + b) / 2, centre)
    side = np.cross(out, way) * width / 2  # way x side = out
    V = [tuple((end + s * side + t * wall * out).tolist())
         for t in (-.5, 1) for end, s in ((a - way * reach, -1), (b + way * reach, -1),
                                          (b + way * reach, 1), (a - way * reach, 1))]
    return V, [(3, 2, 1, 0), (4, 5, 6, 7)] + [(i, (i + 1) % 4, (i + 1) % 4 + 4, i + 4) for i in range(4)]


def studs(loop, count, centre, axis, start=0.):
    """`count` (point, outward unit normal) at equal distance round the loop. Sink a stud 20 to 30 %."""
    a = _unit(axis, "axis")
    places = []
    for i in range(count):
        point, edge = _on_loop(loop, start + i / count)
        places.append((point, _outward(_unit(np.cross(edge, a), "loop along the axis"), point, centre)))
    return places


def _selftest():
    def volume(V, F):
        """Volume, after checking that the mesh is closed once equal points are merged."""
        names = {}
        key = [names.setdefault(tuple(np.round(p, 7) + 0.), len(names)) for p in V]
        edges = [(key[a], key[b]) for f in F for a, b in zip(f, f[1:] + f[:1])]
        assert len(set(edges)) == len(edges) and {(b, a) for a, b in edges} == set(edges)
        V = np.array(V)
        return sum(V[f[0]] @ np.cross(V[f[i]], V[f[i + 1]]) for f in F for i in (1, 2)) / 6

    assert np.allclose(plane((1, 0, 0), (0, 1, 0)), (0, 0, 1))
    angle = np.arange(16) * np.pi / 8
    circle = np.c_[np.cos(angle), np.sin(angle)]
    verts = np.r_[np.c_[circle, -np.ones(16) * 2], np.c_[circle * .8, np.ones(16) * 2]]
    faces = [(i, (i + 1) % 16, (i + 1) % 16 + 16, i + 16) for i in range(16)]
    assert np.allclose(np.linalg.norm(section(verts, faces, (0, 0, 0), (0, 0, 1)), axis=1), .9)
    square = ring([(1, 1), (-1, 1), (-1, -1), (1, -1)], 4, .5)
    assert np.allclose(abs(square), 1.5)
    for axis in (0, 0, 1), (.2, .1, 1):
        V, F, UV, loop = band(verts, faces, (0, 0, 0), axis, .4, .05, .1)
        assert len(V) == len(UV) == 55 and len(F) == 40 and volume(V, F) > .2
        for p, n in studs(loop, 7, (0, 0, 0), axis, .3):
            assert np.isclose(n @ n, 1) and abs(n @ axis) < 1e-9 and n @ p > 0
        V, F = keeper(loop, loop + (0, 0, .8), .98, .03, .2, .1, .05, (0, 0, 0))
        assert np.isclose(volume(V, F), np.linalg.norm(np.subtract(V[1], V[0])) * .2 * .15)
    try:
        band(verts, faces, (0, 0, 9), (0, 0, 1), .4, .05, .1)
    except ValueError:
        return
    raise AssertionError("accepted a plane that misses the limb")


if __name__ == "__main__":
    _selftest()
    print("wrap.py OK")
