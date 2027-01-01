"""Lips traced in two views, checked before teeth or paint exist.

    rail, notes = merge(side, front)            # (depth, z) + (half width, z), same landmarks -> 3D line
    centres, tangents, spacing = teeth(rail, 9) # spread along the real length of the gum
    widths = body_width(rail, depths, lip)      # half width of the head under the mouth
    names = compare(stats(top, bottom), stats(model_top, model_bottom))

z is up; depth, width and height share one scale. A half mouth goes from the centre to the corner.

    python mouth.py lips.json     {"reference": {"top": [...], "bottom": [...]}, "model": {...}}

prints both stats and the names that differ; exit 2 when there are any. Without arguments: self-test.
"""
import json
import sys

import numpy as np


def merge(side, front, steps=4, trust_side=1., limit=.15):
    """(rail, notes): 3D points (depth, width, z), and one text per landmark whose two heights disagree."""
    side, front = np.asarray(side, float), np.asarray(front, float)
    n = len(side)
    if side.shape != front.shape or side.shape != (n, 2) or n < 3:
        raise ValueError("side and front: the same 3 or more landmarks, as pairs")
    trust = np.broadcast_to(np.asarray(trust_side, float), n)
    if not np.isfinite([*side.flat, *front.flat, *trust]).all():
        raise ValueError("every number must be finite")
    if steps < 1 or trust.min() < 0 or trust.max() > 1:
        raise ValueError("steps must be 1 or more, trust_side between 0 and 1")
    width = front[:, 0]
    if abs(width[0]) > 1e-6 or not (np.diff(width) > 0).all():
        raise ValueError("front: widths start at 0, the centre, and grow to the corner")
    marks = np.c_[side[:, 0], width, trust * side[:, 1] + (1 - trust) * front[:, 1]]
    at = np.arange((n - 1) * steps + 1) / steps
    rail = np.stack([np.interp(at, np.arange(n), column) for column in marks.T], 1)
    off = side[:, 1] - front[:, 1]
    notes = [f"landmark {i} (from 0): side view {off[i]:+.3g} higher than front view, trace it again"
             for i in np.flatnonzero(abs(off) > limit * np.ptp(front[:, 1]))]
    return rail, notes


def stats(top, bottom):
    """Shape of a mouth, free of scale except half_width. Lips as (width, z) or (depth, width, z)."""
    top, bottom = (np.asarray(lip, float)[:, -2:] for lip in (top, bottom))
    wide = max(top[:, 0].max(), bottom[:, 0].max())
    high = top[:, 1].max() - bottom[:, 1].min()
    if not (wide > 0 and high > 0):
        raise ValueError("the mouth has no width or no height: check the order (width, z) and top / bottom")
    low = bottom[bottom[:, 1].argmin()]
    return {"half_width": float(wide), "aspect": float(2 * wide / high), "low_at": float(low[0] / wide),
            "corner_rise": float((bottom[-1, 1] - low[1]) / high),
            "folded": any(bool((np.diff(lip[:, 0]) <= 0).any()) for lip in (top, bottom))}


def compare(want, got, size=.08, place=.12):
    """Names of the stats where `got` is too far from `want`."""
    return ([k for k in ("half_width", "aspect") if abs(got[k] / want[k] - 1) > size]
            + [k for k in ("low_at", "corner_rise") if abs(got[k] - want[k]) > place]
            + ["folded"] * bool(got["folded"]))


def teeth(rail, count, start=0., end=1.):
    """(centres, unit tangents, spacing) of `count` teeth between two shares of the 3D length."""
    rail = np.asarray(rail, float)
    if count < 1 or not 0 <= start < end <= 1:
        raise ValueError("teeth: count 1 or more, and 0 <= start < end <= 1")
    hops = np.diff(rail, axis=0)
    size = np.linalg.norm(hops, axis=1)
    if len(rail) < 2 or not (size > 0).all():
        raise ValueError("teeth: the rail needs 2 or more points, never two equal ones in a row")
    far = np.r_[0, size.cumsum()]
    at = far[-1] * (start + (np.arange(count) + .5) / count * (end - start))
    centres = np.stack([np.interp(at, far, column) for column in rail.T], 1)
    hop = np.clip(np.searchsorted(far, at, side="right") - 1, 0, len(hops) - 1)
    return centres, hops[hop] / size[hop, None], float(far[-1] * (end - start) / count)


def body_width(rail, depths, lip):
    """Half width the head needs at each depth so that the mouth sits on it, `lip` proud."""
    rail = np.asarray(rail, float)
    rail = rail[rail[:, 0].argsort(kind="stable")]
    width = np.interp(depths, rail[:, 0], rail[:, 1]) - lip
    if np.any(width < 0):
        print("body_width: the lip is thicker than the mouth is wide at some depths, 0 used there", file=sys.stderr)
    return np.maximum(width, 0)


def _selftest():
    side, front = [(0, 0), (.1, -.2), (.5, .3)], [(0, 0), (.5, -.2), (1, .1)]
    rail, notes = merge(side, front)
    assert rail.shape == (9, 3) and len(notes) == 1 and np.allclose(rail[4], (.1, .5, -.2))
    assert np.allclose(merge(side, front, trust_side=[1, 1, 0])[0][-1], (.5, 1, .1))
    want = stats([(0, .2), (1, .1)], rail)
    assert np.isclose(want["aspect"], 5) and np.isclose(want["low_at"], .5) and np.isclose(want["corner_rise"], 1.25)
    assert compare(want, want) == []
    assert compare(want, {**want, "aspect": 6, "low_at": .7, "folded": True}) == ["aspect", "low_at", "folded"]
    centres, tangents, spacing = teeth([(0, 0, 0), (0, 3, 0), (0, 3, 1)], 4)
    assert np.allclose(centres[:, 1], (.5, 1.5, 2.5, 3)) and np.allclose(tangents[3], (0, 0, 1)) and spacing == 1
    assert np.allclose(body_width(rail, [.1, 9], .2), (.3, .8))
    for bad in (side, front[::-1]), (side[:2], front[:2]), (side, front[:2]):
        try:
            merge(*bad)
        except ValueError:
            continue
        raise AssertionError(f"accepted {bad}")


def main(path):
    with open(path, encoding="utf-8") as file:
        lips = json.load(file)
    result = {name: stats(lips[name]["top"], lips[name]["bottom"]) for name in ("reference", "model")}
    result["inspect"] = compare(result["reference"], result["model"])
    print(json.dumps(result, indent=1))
    return 2 if result["inspect"] else 0


if __name__ == "__main__":
    if len(sys.argv) > 1:
        sys.exit(main(sys.argv[1]))
    _selftest()
    print("mouth.py OK")
