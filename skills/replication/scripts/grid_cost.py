"""How many triangles a voxel model will cost, before building it.

    python grid_cost.py labels.npy [--studs 0] [--each 0] [--other 0] [--cap 20000]

labels.npy is a 3D array of whole numbers: 0 for air, a number per colour. Prints JSON: cells, naive (12 per
cell), exposed (2 per visible cell side), greedy (2 per merged rectangle), extras (studs * each + other),
estimate (greedy + extras), headroom (cap - estimate). Exit 2 when the headroom is under 0.

It is a plan only: bevels, splits and separate parts add to it.
"""
import argparse
import json
import sys

import numpy as np


def rectangles(side):
    """Rectangles of one label covering a 2D array: widen to the right first, then go down."""
    rows, count = side.tolist(), 0
    width = side.shape[1]
    for y, x in np.argwhere(side).tolist():
        label = rows[y][x]
        if not label:  # taken by an earlier rectangle
            continue
        count += 1
        right = x + 1
        while right < width and rows[y][right] == label:
            right += 1
        wanted, taken = [label] * (right - x), [0] * (right - x)
        while y < len(rows) and rows[y][x:right] == wanted:
            rows[y][x:right] = taken
            y += 1
    return count


def estimate(a, studs=0, each=0, other=0, cap=20000):
    """The counts of the command line, as a dict."""
    a = np.asarray(a)
    if a.ndim != 3 or not a.size:
        raise ValueError("the labels must be a 3D array that is not empty")
    if a.dtype.kind not in "biu":
        raise ValueError("the labels must be whole numbers")
    if a.dtype.kind == "i" and (a < 0).any():
        raise ValueError("a label is negative: use 0 for air and 1 or more for a colour")
    if not a.any():
        raise ValueError("every cell is air")
    if min(studs, each, other) < 0 or cap < 1:
        raise ValueError("studs, each and other must be 0 or more, cap 1 or more")
    if studs and not each:
        raise ValueError("give each, the triangles of one stud")
    exposed = greedy = 0
    for axis in range(3):
        for solid in (np.moveaxis(a, axis, 0), np.moveaxis(a, axis, 0)[::-1]):
            covered = np.zeros(solid.shape, bool)
            covered[:-1] = solid[1:] != 0
            visible = np.where(covered, 0, solid)
            exposed += int(np.count_nonzero(visible))
            greedy += sum(map(rectangles, visible))
    cells, extras = int(np.count_nonzero(a)), studs * each + other
    return {"cells": cells, "naive": 12 * cells, "exposed": 2 * exposed, "greedy": 2 * greedy, "extras": extras,
            "estimate": 2 * greedy + extras, "headroom": cap - 2 * greedy - extras}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("labels")
    parser.add_argument("--studs", type=int, default=0, help="number of studs")
    parser.add_argument("--each", type=int, default=0, help="triangles of one stud")
    parser.add_argument("--other", type=int, default=0, help="triangles of everything else")
    parser.add_argument("--cap", type=int, default=20000, help="most triangles allowed")
    args = parser.parse_args()
    try:
        labels = np.load(args.labels, allow_pickle=False)
        if not isinstance(labels, np.ndarray):
            raise ValueError("give a .npy file, not an archive of several arrays")
        cost = estimate(labels, args.studs, args.each, args.other, args.cap)
    except (ValueError, OSError, EOFError) as error:
        sys.exit(f"grid_cost.py: {error}")
    print(json.dumps(cost))
    return 2 if cost["headroom"] < 0 else 0


if __name__ == "__main__":
    sys.exit(main())
