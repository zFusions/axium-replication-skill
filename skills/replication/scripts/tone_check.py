"""Colours of flat areas in two pictures of the same size and frame.

    python tone_check.py reference.png render.png name,x0,y0,x1,y1 [more, 12 at most] [--shift dx dy]

One line of JSON per box: the median colour of each picture and render - reference. The same picture given
twice reads its palette. --shift moves the boxes in the render only. Exit 2 when a box cannot be read.
"""
import argparse
import json

import numpy as np
from PIL import Image


def patch(text):
    name, *box = text.split(",")
    if not name.strip() or len(box) != 4:
        raise argparse.ArgumentTypeError(f"{text!r} is not name,x0,y0,x1,y1")
    try:
        return name, [int(v) for v in box]
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text!r}: the box must be 4 whole numbers") from None


def colour(pixels, box):
    """Median of each channel in a box, always the value of a real pixel."""
    x0, y0, x1, y1 = box
    if not (0 <= x0 < x1 <= pixels.shape[1] and 0 <= y0 < y1 <= pixels.shape[0]):
        raise ValueError(f"box {box} is empty or leaves the {pixels.shape[1]} x {pixels.shape[0]} picture")
    values = pixels[y0:y1, x0:x1].reshape(-1, 4)
    if (values[:, 3] < 255).any():
        raise ValueError(f"box {box} holds transparent pixels")
    return np.sort(values[:, :3], axis=0)[len(values) // 2].tolist()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("reference")
    parser.add_argument("render")
    parser.add_argument("patches", nargs="+", type=patch, metavar="name,x0,y0,x1,y1")
    parser.add_argument("--shift", nargs=2, type=int, default=(0, 0), metavar=("dx", "dy"))
    args = parser.parse_args()
    if len(args.patches) > 12:
        parser.error("12 boxes at most")
    lines = []
    try:
        reference, render = (np.asarray(Image.open(file).convert("RGBA")) for file in (args.reference, args.render))
        for name, box in args.patches:
            a = colour(reference, box)
            b = colour(render, [v + args.shift[i % 2] for i, v in enumerate(box)])
            lines.append({"patch": name, "reference": a, "render": b, "delta": [q - p for p, q in zip(a, b)]})
    except (ValueError, OSError) as error:
        parser.error(str(error))
    for line in lines:
        print(json.dumps(line, ensure_ascii=False))


if __name__ == "__main__":
    main()
