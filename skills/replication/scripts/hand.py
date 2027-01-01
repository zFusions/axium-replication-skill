"""Hands, paws and claws: separate closed rods, box section, hard mitred bends.

    parts = hand(knuckle, down, back, (length, wrist width, wrist depth, knuckle depth),
                 [{"width": .2, "depth": .2, "segments": [(.3, 10), (.25, 45)]}, ...],
                 thumb={"path": [...], "back": (0, -1, 0), "width": .2, "depth": .2})
    other = mirror(parts)
    parts = demo()                              # a small example hand
    claw = rod(points, across, widths=[.2, .1, .01], depths=[.2, .1, .01])

Every path runs along the middle of the BACK surface; the depth grows towards the palm side.
Fingers go from the thumb side to the other. Angles in degrees, positive curls towards the palm.
A part is {"verts", "faces", "tags"}: quads facing out, one (role, segment) tag per face.
No unit, any direction in space. Without arguments: self-test.
"""
import numpy as np


def _unit(v, name):
    v = np.asarray(v, float)
    size = np.linalg.norm(v)
    if not 1e-12 < size < np.inf:
        raise ValueError(f"{name}: no direction (zero length, or parallel to what it should cross)")
    return v / size


def _volume(verts, faces):
    v = np.asarray(verts, float)
    v = v - v.mean(0)
    return sum(v[f[0]] @ np.cross(v[f[i]], v[f[i + 1]]) for f in faces for i in range(1, len(f) - 1)) / 6


def rod(path, across, widths, depths, tip=0):
    """Closed rod along `path`, one width and depth per point. `tip` slides the palm edge of the end forward."""
    path, widths, depths = (np.asarray(a, float) for a in (path, widths, depths))
    n = len(path)
    if n < 2 or path.shape != (n, 3) or widths.shape != (n,) or depths.shape != (n,):
        raise ValueError("rod: give 2 or more 3D points, and one width and one depth per point")
    if not (min(widths.min(), depths.min()) > 0 and np.isfinite([*path.flat, *widths, *depths]).all()):
        raise ValueError("rod: widths and depths must be above 0 and every number finite")
    across = _unit(across, "across")
    way = [_unit(b - a, f"path points {i} and {i + 1} are equal") for i, (a, b) in enumerate(zip(path, path[1:]))]

    ring, down = [], []
    for i, (p, a, b) in enumerate(zip(path, way[:1] + way, way + way[-1:])):
        if a @ b < -.5 - 1e-9:
            raise ValueError(f"rod: bend over 120 degrees at point {i}, add a point to share it")
        mitre = _unit(a + b, "bend")
        palm = _unit(np.cross(mitre, across), "across")
        side, deep = across * widths[i] / 2, palm * depths[i] / (mitre @ a)
        ring.append([p - side, p + side, p + side + deep, p - side + deep])
        down.append(palm)
    ring = np.array(ring)
    ring[-1, 2:] += way[-1] * depths[-1] * np.tan(np.radians(tip))

    for i, w in enumerate(way):
        if not ((ring[i + 1] - ring[i]) @ w > 0).all():
            raise ValueError(f"rod: segment {i} folds on itself, too short for its depth and bend")
        if min(down[i] @ np.cross(w, across), down[i + 1] @ np.cross(w, across)) <= 0:
            raise ValueError(f"rod: segment {i} twists, `across` runs too close to the path")

    faces, tags = [], []
    for s in range(n - 1):
        for k, role in enumerate(("back", "side", "palm", "side")):
            a, b = 4 * s + k, 4 * s + (k + 1) % 4
            faces.append((a, b, b + 4, a + 4))
            tags.append((role, s))
    faces += [(3, 2, 1, 0), tuple(range(4 * n - 4, 4 * n))]
    tags += [("root", 0), ("cap", n - 2)]
    verts = [tuple(p) for p in ring.reshape(-1, 3).tolist()]
    if not _volume(verts, faces) > 0:
        raise ValueError("rod: the part is inside out, check across, widths and depths")
    return {"verts": verts, "faces": faces, "tags": tags}


def _digit(spec, start, y, o, across):
    """A finger or guessed thumb: segments of (length, absolute angle) in the plane of y and o."""
    path = [np.asarray(start, float)]
    for length, angle in spec["segments"]:
        a = np.radians(angle)
        path.append(path[-1] + length * (y * np.cos(a) - o * np.sin(a)))
    return rod(path, across, *_sizes(spec, len(path)))


def _sizes(spec, count):
    share = np.linspace(1, spec.get("taper", 1), count)
    return spec["width"] * share, spec["depth"] * share


def _turn(o, x, degrees):
    a = np.radians(degrees)
    return o * np.cos(a) + x * np.sin(a)


def hand(knuckle, down, back, palm, fingers, thumb=None, gap=.0, yaw=0, lean=0, heel=None):
    """Dict of parts: Palm, Heel, Finger0, Finger1..., Thumb. See the docstring of the file."""
    knuckle = np.asarray(knuckle, float)
    y = _unit(down, "down")
    o = _unit(np.asarray(back, float) - (y @ np.asarray(back, float)) * y, "back")
    o = _turn(o, np.cross(y, o), yaw)
    x = np.cross(y, o)  # away from the thumb

    length, wrist, wrist_depth, depth = palm
    full = sum(f["width"] for f in fingers) + gap * (len(fingers) - 1)
    a = np.radians(lean)
    root = knuckle - length * (y * np.cos(a) - o * np.sin(a))
    parts = {"Palm": rod([root, knuckle], x, [wrist, full], [wrist_depth, depth])}

    if heel is not None:
        heel_depth, share = heel
        # Sunk and a little narrower, so that no face lies in the same plane as the palm.
        wide = np.array([wrist, full]) * share * .98
        path = np.array([root, knuckle]) + (full - wide[1]) / 2 * x - .03 * depth * o
        parts["Heel"] = rod(path, x, wide, [heel_depth, depth])

    left = -full / 2
    for i, f in enumerate(fingers):
        start = knuckle + x * (left + f["width"] / 2) + y * f.get("drop", 0)
        left += f["width"] + gap
        s = np.radians(f.get("spread", 0))
        parts[f"Finger{i}"] = _digit(f, start, y * np.cos(s) + x * np.sin(s), o, x * np.cos(s) - y * np.sin(s))

    if thumb and "path" in thumb:
        path = np.asarray(thumb["path"], float)
        across = np.cross(path[-1] - path[0], thumb["back"])
        parts["Thumb"] = rod(path, across, *_sizes(thumb, len(path)), tip=thumb.get("tip", 0))
    elif thumb:
        nail = _turn(o, x, yaw + thumb["turn"])  # o is turned by yaw already: the reference hands count it twice
        parts["Thumb"] = _digit(thumb, knuckle + np.array(thumb["root"]) @ [x, y, o], y, nail, np.cross(y, nail))
    return parts


def mirror(parts, axis=0):
    """The other hand: one coordinate negated, faces turned over so they still face out."""
    sign = [-1. if i == axis else 1. for i in range(3)]
    return {name: {"verts": [tuple(c * s for c, s in zip(v, sign)) for v in part["verts"]],
                   "faces": [tuple(f[::-1]) for f in part["faces"]],
                   "tags": list(part["tags"])} for name, part in parts.items()}


def triangles(parts):
    """Triangles in a dict of parts."""
    return sum(len(f) - 2 for part in parts.values() for f in part["faces"])


def demo():
    """Parts of a small example hand, fingers down, back towards -y: a palm, a heel, three fingers, a traced thumb."""
    finger = {"width": .2, "depth": .2, "segments": [(.3, 10), (.25, 45), (.2, 70)], "taper": .8}
    thumb = {"path": [(-.2, 0, .4), (-.5, 0, .2), (-.6, -.05, 0)], "back": (0, -1, 0),
             "width": .2, "depth": .2, "taper": .8, "tip": 20}
    return hand((0, 0, 0), (0, 0, -1), (0, -1, 0), (.6, .5, .3, .25), [finger] * 3, thumb, gap=.02, heel=(.45, .5))


def _selftest():
    import sys
    sys.dont_write_bytecode = True
    import wrap

    def sound(part):
        edges = [e for f in part["faces"] for e in zip(f, f[1:] + f[:1])]
        return len(set(edges)) == len(edges) and {(b, a) for a, b in edges} == set(edges) \
            and _volume(part["verts"], part["faces"]) > 0

    box = rod([(0, 0, 0), (0, 0, -2)], (1, 0, 0), [1, 1], [.5, .5])
    assert np.isclose(_volume(box["verts"], box["faces"]), 1)
    finger = {"width": .2, "depth": .2, "segments": [(.3, 10), (.25, 45), (.2, 70)], "taper": .8}
    path = [(-.2, 0, .4), (-.5, 0, .2), (-.6, -.05, 0)]
    traced = {"path": path, "back": (0, -1, 0), "width": .2, "depth": .2, "tip": 20}
    guessed = {"root": (-.3, -.4, 0), "turn": -60, "width": .2, "depth": .2, "segments": [(.3, -40), (.2, -20)]}
    for thumb in traced, guessed:
        parts = hand((0, 0, 0), (0, 0, -1), (0, -1, 0), (.6, .5, .3, .25), [finger, {**finger, "spread": 8}, finger],
                     thumb, gap=.02, yaw=15, lean=5, heel=(.45, .5))
        assert list(parts) == ["Palm", "Heel", "Finger0", "Finger1", "Finger2", "Thumb"]
        assert triangles(parts) == 12 * 2 + 28 * 3 + 20
        assert all(map(sound, [*parts.values(), *mirror(parts).values()]))
    palm = demo()["Palm"]
    assert triangles({"p": palm}) == 12 and all(map(sound, demo().values()))
    V, F, _, loop = wrap.band(palm["verts"], palm["faces"], np.mean(palm["verts"], 0), (0, 0, 1), .1, .02, .03)
    names = {}
    key = [names.setdefault(tuple(np.round(p, 7) + 0.), len(names)) for p in V]  # closed once merged
    assert sound({"verts": list(names), "faces": [tuple(key[i] for i in f) for f in F]}) and len(loop) == 10
    verts = np.array(hand((0, 0, 0), (0, 0, -1), (0, -1, 0), (.6, .5, .3, .25), [finger], traced)["Thumb"]["verts"])
    assert np.allclose(verts.reshape(-1, 4, 3)[:, :2].mean(1), path)
    for bad in (([(0, 0, 0)], [1], [1]), ([(0, 0, 0)] * 2, [1, 1], [1, 1]), ([(0, 0, 0), (0, 0, 1)], [1, 0], [1, 1]),
                ([(0, 0, 0), (0, 0, 1), (0, .2, 0)], [.1] * 3, [.1] * 3),
                ([(0, 0, 0), (0, 0, 1), (0, .1, 1), (0, .1, 0)], [1] * 4, [1] * 4)):
        try:
            rod(bad[0], (1, 0, 0), *bad[1:])
        except ValueError:
            continue
        raise AssertionError(f"accepted {bad}")


if __name__ == "__main__":
    _selftest()
    print("hand.py OK")
