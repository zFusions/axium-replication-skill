"""Did a change damage a zone that was already accepted? Colour and edge differences in named boxes.

    python guard.py plan.json out.json [--strict]

plan.json; its paths are relative to the plan:

    {"reference": "ref.png", "current": "new.png", "baseline": "before.png",
     "current_shift": [0, 0], "baseline_shift": [0, 0],
     "regions": [{"name": "face", "box": [x0, y0, x1, y1],
                  "limits": {"current.rgb_error": 12, "delta.edge_error": 0.5}}]}

- baseline (the picture before the change) is optional; with it, delta = current - baseline.
- <image>_shift [dx, dy] moves every box for that image. A region may hold its own box for one image under
  the key reference, current or baseline: it replaces box and shift.
- limits: current. or delta. followed by rgb_error or edge_error. A measure above its limit is flagged.

out.json is never overwritten. Exit 2 with --strict when something is flagged. There is no global mark on
purpose: an average over the picture hides the one zone that was broken.
"""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

IMAGES = ("reference", "current", "baseline")
LIMITS = {f"{side}.{measure}" for side in ("current", "delta") for measure in ("rgb_error", "edge_error")}


def whole(value, count):
    return isinstance(value, list) and len(value) == count and all(type(v) is int for v in value)


def cut(picture, region, image, plan):
    """The pixels of a region in one image, as floats (h, w, 3)."""
    where = f"region {region['name']!r}, {image}"
    box, shift = region.get(image), [0, 0]
    if box is None:
        box, shift = region.get("box"), plan.get(f"{image}_shift", [0, 0])
    if not whole(box, 4) or not whole(shift, 2):
        raise ValueError(f"{where}: a box is 4 whole numbers, a shift 2")
    x0, y0, x1, y1 = (v + shift[i % 2] for i, v in enumerate(box))
    if not (0 <= x0 and 0 <= y0 and x1 <= picture.shape[1] and y1 <= picture.shape[0]):
        raise ValueError(f"{where}: the box {[x0, y0, x1, y1]} leaves the picture")
    if x1 - x0 < 3 or y1 - y0 < 3:
        raise ValueError(f"{where}: the box must be 3 pixels or more each way")
    pixels = picture[y0:y1, x0:x1]
    if (pixels[..., 3] < 255).any():
        raise ValueError(f"{where}: a pixel of the box is transparent, lay the picture on a background first")
    return pixels[..., :3].astype(float)


def edges(rgb):
    return np.hypot(*np.gradient(rgb @ [.2126, .7152, .0722]))


def measure(a, b):
    edge_a, edge_b = edges(a), edges(b)
    return {"rgb_error": round(float(abs(a - b).mean()), 3),
            "edge_error": round(float(abs(edge_a - edge_b).mean()), 3),
            "contrast_shift": round(float(edge_b.mean() - edge_a.mean()), 3)}


def review(path):
    """The report of a plan, as a dict."""
    raw = path.read_bytes()
    plan = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(plan, dict) or not plan.get("regions"):
        raise ValueError("the plan has no region")
    hashes, pictures = {"plan": hashlib.sha256(raw).hexdigest()}, {}
    for image in IMAGES:
        if plan.get(image) is None and image == "baseline":
            continue
        if not isinstance(plan.get(image), str):
            raise ValueError(f"the plan does not name its {image} picture")
        file = path.parent / plan[image]
        hashes[image] = hashlib.sha256(file.read_bytes()).hexdigest()
        with Image.open(file) as picture:
            pictures[image] = np.asarray(ImageOps.exif_transpose(picture).convert("RGBA"))
    regions, flags = {}, []
    for region in plan["regions"]:
        name = region.get("name")
        if not isinstance(name, str) or not name.strip() or name in regions:
            raise ValueError(f"region name {name!r}: empty or given twice")
        parts = {image: cut(picture, region, image, plan) for image, picture in pictures.items()}
        if len({part.shape for part in parts.values()}) > 1:
            raise ValueError(f"region {name!r}: its boxes do not have the same size")
        result = regions[name] = {image: measure(parts["reference"], parts[image])
                                  for image in parts if image != "reference"}
        if "baseline" in result:
            result["delta"] = {key: round(result["current"][key] - result["baseline"][key], 3)
                               for key in ("rgb_error", "edge_error")}
        for limit, most in region.get("limits", {}).items():
            if limit not in LIMITS:
                raise ValueError(f"region {name!r}: unknown limit {limit!r}, use {', '.join(sorted(LIMITS))}")
            if type(most) not in (int, float) or not math.isfinite(most) or most < 0:
                raise ValueError(f"region {name!r}: {limit} must be a number, 0 or more")
            side, key = limit.split(".")
            if side not in result:
                raise ValueError(f"region {name!r}: {limit} needs a baseline picture")
            if result[side][key] > most:
                flags.append([name, limit])
    return {"regions": regions, "review_flags": flags, "sha256": hashes}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("plan", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--strict", action="store_true", help="exit 2 when a limit is passed")
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"{args.out} exists, give a new name")
    try:
        report = review(args.plan)
    except (ValueError, TypeError, AttributeError, OSError) as error:
        sys.exit(f"guard.py: {error}")
    with open(args.out, "x", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=1)
    flags = report["review_flags"]
    print(f"{len(report['regions'])} region(s):",
          "above the limit: " + ", ".join(f"{name} {limit}" for name, limit in flags) if flags
          else "no limit passed, now look at them")
    return 2 if args.strict and flags else 0


if __name__ == "__main__":
    sys.exit(main())
