"""The place in space of points seen in several straight (orthographic) views, and the view that disagrees.

    python anchor_check.py anchors.json out.json

    {"max_condition": 25,
     "views": {"front": {"origin": [100, 100], "right": [1, 0, 0], "down": [0, 0, -1], "px_per_unit": 10},
               "side": {...}, "top": {...}},
     "points": {"tip": {"fit": {"front": [120, 60, 1], "side": [115, 80, 1]}, "holdout": {"top": [120, 130, 1]}}}}

- A view: pixel of the world origin, world direction of picture right and of picture down, pixels per unit.
- A point seen: [u, v, tolerance in pixels]. The fit views decide its place, the holdout views only check it.

out.json is never overwritten. For each point: rank, condition, world, residuals, held_out, and review, the
list of what to look at (a view over its tolerance, or a place that cannot be known). Exit 2 when a review is
not empty. Touches no mesh.
"""
import json
import sys
from pathlib import Path

import numpy as np


def numbers(value, count, what):
    """A vector of count finite numbers, or an error that names it."""
    if (not isinstance(value, list) or len(value) != count
            or any(type(v) not in (int, float) for v in value) or not np.isfinite(value).all()):
        raise ValueError(f"{what} must be {count} finite numbers")
    return np.array(value, float)


def read_view(name, view):
    """The view as (2 x 3 matrix, origin): pixel = matrix . place + origin."""
    axes = np.array([numbers(view.get(key), 3, f"view {name!r}: {key}") for key in ("right", "down")])
    if abs(axes @ axes.T - np.eye(2)).max() > 1e-4:
        raise ValueError(f"view {name!r}: right and down must be of length 1 and square to each other")
    scale, = numbers([view.get("px_per_unit")], 1, f"view {name!r}: px_per_unit")
    if scale <= 0:
        raise ValueError(f"view {name!r}: px_per_unit must be above 0")
    return scale * axes, numbers(view.get("origin"), 2, f"view {name!r}: origin")


def solve(name, point, views, most):
    """The entry of one point in the report."""
    fit, holdout = point.get("fit") or {}, point.get("holdout") or {}
    if not fit:
        raise ValueError(f"point {name!r}: no fit view")
    if set(fit) & set(holdout):
        raise ValueError(f"point {name!r}: {sorted(set(fit) & set(holdout))} both in fit and in holdout")
    seen = {}
    for view, mark in [*fit.items(), *holdout.items()]:
        if view not in views:
            raise ValueError(f"point {name!r}: the view {view!r} is not declared")
        seen[view] = numbers(mark, 3, f"point {name!r}, view {view!r}")
        if seen[view][2] <= 0:
            raise ValueError(f"point {name!r}, view {view!r}: the tolerance must be above 0")
    matrix = np.vstack([views[v][0] / seen[v][2] for v in fit])
    target = np.concatenate([(seen[v][:2] - views[v][1]) / seen[v][2] for v in fit])
    world, _, rank, singular = np.linalg.lstsq(matrix, target)
    entry = {"rank": int(rank), "held_out": list(holdout), "review": []}
    if rank < 3:
        entry["review"].append("depth unknown: add a fit view from another side")
        return entry
    entry["condition"] = float(singular[0] / singular[-1])
    if entry["condition"] > most:
        entry["review"].append("place not reliable: fit views too close in angle, or tolerances too uneven")
        return entry
    entry["world"], entry["residuals"] = world.tolist(), {}
    for view, (u, v, tolerance) in seen.items():
        gap = views[view][0] @ world + views[view][1] - (u, v)
        error = float(np.hypot(*gap))
        entry["residuals"][view] = {"predicted_minus_observed": gap.tolist(), "error_px": error,
                                    "tolerance_px": float(tolerance)}
        if error > tolerance + 1e-8:
            entry["review"].append(view)
    return entry


def check(data):
    most, = numbers([data.get("max_condition", 25)], 1, "max_condition")
    if most < 1:
        raise ValueError("max_condition must be 1 or more")
    if not data.get("points"):
        raise ValueError("no point to check")
    views = {name: read_view(name, view) for name, view in (data.get("views") or {}).items()}
    return {name: solve(name, point, views, most) for name, point in data["points"].items()}


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    source, out = map(Path, sys.argv[1:])
    try:
        report = check(json.loads(source.read_text("utf-8-sig")))
        with open(out, "x", encoding="utf-8") as file:
            json.dump(report, file, ensure_ascii=False, indent=1)
    except (ValueError, TypeError, AttributeError, OSError) as error:
        sys.exit(f"anchor_check.py: {error}")
    bad = [name for name, entry in report.items() if entry["review"]]
    print(f"{len(report)} point(s), to review: {', '.join(bad) or 'none'}")
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
