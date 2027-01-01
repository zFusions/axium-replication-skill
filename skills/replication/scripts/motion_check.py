"""Does a loop jump, freeze or fail to close?

    python motion_check.py out.json frame1.png frame2.png ... --crop x0 y0 x1 y1
    python motion_check.py out.json "frames/*.png" --crop x0 y0 x1 y1

Fixed camera, 5 pictures or more, in order. The last one must show the same moment as the first: for a loop
of N frames give N + 1. out.json (never overwritten) holds deltas, the change of each picture from the one
before, closure, the change from the last to the first, and inspect, the list of what looks wrong. Changes
are mean differences, 0 to 255. Exit 2 when there is something to inspect or when the command is wrong.
"""
import argparse
import json
import sys
from glob import glob
from pathlib import Path

import numpy as np
from PIL import Image


def read(file, box):
    """The crop of a picture, laid on black."""
    with Image.open(file) as picture:
        picture = picture.convert("RGBA")
    x0, y0, x1, y1 = box
    if not (0 <= x0 < x1 <= picture.width and 0 <= y0 < y1 <= picture.height):
        raise ValueError(f"{file}: the crop is empty or leaves the {picture.width} x {picture.height} picture")
    crop = picture.crop(box)
    flat = Image.alpha_composite(Image.new("RGBA", crop.size, "black"), crop)
    return np.asarray(flat.convert("RGB"), float)


def inspect(deltas, closure):
    largest, usual, notes = max(deltas), float(np.median(deltas)), []
    if largest < .1:
        notes.append("nothing moves")
    if closure > max(.25, usual):
        notes.append("the loop does not close: the last picture differs from the first")
    if largest > max(1, 6 * usual):
        notes.append(f"a jump before picture {deltas.index(largest) + 2}")
    return notes


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("out", type=Path)
    parser.add_argument("frames", nargs="+", help="pictures, or a pattern such as frames/*.png")
    parser.add_argument("--crop", nargs=4, type=int, required=True, metavar=("x0", "y0", "x1", "y1"))
    args = parser.parse_args()
    # the Windows shell leaves patterns as they are
    files = [f for name in args.frames for f in ([name] if Path(name).is_file() else sorted(glob(name)) or [name])]
    if args.out.exists():
        parser.error(f"{args.out} exists, give a new name")
    if len(files) < 5:
        parser.error(f"5 pictures or more, got {len(files)}")
    deltas = []
    try:
        first = before = read(files[0], args.crop)
        for file in files[1:]:
            now = read(file, args.crop)
            deltas.append(float(abs(now - before).mean()))
            before = now
    except (ValueError, OSError) as error:
        parser.error(str(error))
    closure = float(abs(before - first).mean())
    notes = inspect(deltas, closure)
    with open(args.out, "x", encoding="utf-8") as file:
        json.dump({"deltas": deltas, "closure": closure, "inspect": notes}, file, indent=1)
    print("; ".join(notes) or "the loop moves, closes and does not jump")
    return 2 if notes else 0


if __name__ == "__main__":
    sys.exit(main())
