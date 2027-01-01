"""Markings of a model: stripes, spots, scars, tattoos.

    python marks.py plan.json out     compare the marks of the picture with those of the render
    python marks.py                   self-test

plan.json is a list; its paths are relative to the plan. name, reference, render and colour are needed:

    [{"name": "left side", "reference": "ref.png", "render": "render.png",
      "colour": {"hue": [33, 50], "sat": [0.45, 1], "val": [0.45, 1]},
      "box": [x0, y0, x1, y1], "render_box": [x0, y0, x1, y1],
      "anchors": {"x": [[ref, render], ...], "y": [...]}, "paper": "white", "near": 4, "least": 12}]

Writes out/<name>.png (reference | render, lost marks framed in green), prints the counts as JSON.
Exit 2 when a mark is lost, else 0.

From Python: pick, missed and fit compare pictures; owner and stroke draw a mark on a texture by its
place in space, so that it crosses UV seams without a break.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageColor, ImageDraw
from scipy import ndimage


def pick(rgb, rule):
    """Pixels whose colour obeys every key of rule: hue [from, to] in degrees, sat and val [low, high]."""
    rgb = np.asarray(rgb, float)
    r, g, b = np.moveaxis(rgb, -1, 0)
    top = rgb.max(-1)
    chroma = top - rgb.min(-1)
    keep = np.ones(top.shape, bool)
    if "hue" in rule:
        c = np.where(chroma > 0, chroma, 1)
        hue = 60 * np.where(top == r, (g - b) / c % 6, np.where(top == g, (b - r) / c + 2, (r - g) / c + 4))
        low, high = rule["hue"]
        inside = (hue >= low) & (hue <= high) if low <= high else (hue >= low) | (hue <= high)
        keep &= inside & (chroma > 0)
    if "sat" in rule:
        sat = chroma / np.where(top > 0, top, 1)
        keep &= (sat >= rule["sat"][0]) & (sat <= rule["sat"][1])
    if "val" in rule:
        keep &= (top / 255 >= rule["val"][0]) & (top / 255 <= rule["val"][1])
    return keep


def missed(ref, new, near, least=12, share=.5):
    """Marks of ref that new does not have within near pixels: (lost, total, recall)."""
    ref, new = np.asarray(ref, bool), np.asarray(new, bool)
    if ref.shape != new.shape:
        raise ValueError(f"the two masks must have the same size, got {ref.shape} and {new.shape}")
    if not ref.any():
        return [], 0, None
    # without any True in new the distance transform has nothing to measure to
    found = ref & (ndimage.distance_transform_edt(~new) <= near) if new.any() else np.zeros_like(ref)
    labels, count = ndimage.label(ref, np.ones((3, 3)))
    pixels = np.bincount(labels.ravel(), minlength=count + 1)
    hits = np.bincount(labels[found], minlength=count + 1)
    lost, total = [], 0
    for i, (ys, xs) in enumerate(ndimage.find_objects(labels), 1):
        if pixels[i] < least:
            continue
        total += 1
        if hits[i] / pixels[i] < share:
            lost.append({"pixels": int(pixels[i]), "found": round(float(hits[i] / pixels[i]), 2),
                         "box": [int(v) for v in (xs.start, ys.start, xs.stop, ys.stop)]})
    lost.sort(key=lambda m: -m["pixels"])
    return lost, total, round(float(found.sum() / ref.sum()), 3)


def fit(image, box, size, anchors=None):
    """image cropped to box and brought to size (width, height), one source pixel for each: uint8 (h, w, 3)."""
    crop = np.asarray(image.convert("RGB").crop(box))
    at = []
    for axis, have, want in (("x", crop.shape[1], size[0]), ("y", crop.shape[0], size[1])):
        pairs = sorted((anchors or {}).get(axis, []), key=lambda p: p[1])
        place = np.arange(want) + .5
        if len(pairs) < 2:
            source = place * have / want
        else:
            source, target = np.array(pairs, float).T
            if (np.diff(target) <= 0).any():
                raise ValueError(f"two {axis} anchors share the same place in the render: remove one")
            source = np.interp(place, target, source)
        at.append(np.clip(np.floor(source).astype(int), 0, have - 1))
    return crop[at[1][:, None], at[0]]


def owner(normals, to_camera, visible=None):
    """Which view paints each texel: (index, weights). Blend base colours with the weights; a stroke is
    drawn by its owner only, or two views that disagree by a pixel would draw it twice."""
    dot = np.moveaxis(np.asarray(normals, float) @ np.asarray(to_camera, float).T, -1, 0)
    t = np.clip((dot - .3) / .7, 0, 1)
    weights = t * t * (3 - 2 * t)
    if visible is not None:
        weights = weights * np.asarray(visible)
    return np.where(weights.max(0) > 0, weights.argmax(0), -1), weights


def stroke(points, line, width, texel, taper=False):
    """Mask 0 to 1 of a 3D line painted on the texels whose 3D places are points.

    Multiply it by the mask of its part: the line has a thickness in space and goes through a thin fin.
    """
    points, line = np.asarray(points, float), np.asarray(line, float)
    if not (width > 0 and texel > 0):
        raise ValueError("width and texel must be above 0")
    lengths = np.linalg.norm(np.diff(line, axis=0), axis=1)
    whole = lengths.sum()
    if not whole > 0:
        raise ValueError("the line has no length: give two different points or more")
    mask, before = np.zeros(points.shape[:-1]), 0.
    for start, end, length in zip(line, line[1:], lengths):
        if length == 0:
            continue
        along = np.clip((points - start) @ (end - start) / length ** 2, 0, 1)
        distance = np.linalg.norm(points - start - along[..., None] * (end - start), axis=-1)
        half = width / 2
        if taper:
            half = half * np.sin(np.pi * np.clip((before + along * length) / whole, .04, .96)) ** .6
        mask = np.maximum(mask, np.clip((half - distance) / texel + .5, 0, 1))
        before += length
    return mask


def _box(value, image, what):
    """A checked pixel box inside image, the whole image when value is None."""
    if value is None:
        return [0, 0, *image.size]
    if not (isinstance(value, list) and len(value) == 4 and all(type(v) is int for v in value)
            and 0 <= value[0] < value[2] <= image.width and 0 <= value[1] < value[3] <= image.height):
        raise ValueError(f"{what} must be [x0, y0, x1, y1] inside the {image.width} x {image.height} picture")
    return value


def compare(job, here, out):
    """One entry of the plan: writes its picture, returns its counts."""
    name = job["name"]
    with Image.open(here / job["reference"]) as picture:
        reference = picture.convert("RGB")
    with Image.open(here / job["render"]) as picture:
        render = picture.convert("RGBA")
    box = _box(job.get("box"), reference, f"{name}: box")
    render = render.crop(_box(job.get("render_box"), render, f"{name}: render_box"))
    paper = Image.new("RGBA", render.size, ImageColor.getrgb(job.get("paper", "white")))
    new = np.asarray(Image.alpha_composite(paper, render).convert("RGB"))
    ref = fit(reference, box, render.size, job.get("anchors"))
    lost, total, recall = missed(pick(ref, job["colour"]), pick(new, job["colour"]),
                                 job.get("near", 4), job.get("least", 12))
    sheet = Image.fromarray(np.hstack([ref, new]))
    draw = ImageDraw.Draw(sheet)
    for mark in lost:
        x0, y0, x1, y1 = mark["box"]
        draw.rectangle([x0 - 2, y0 - 2, x1 + 1, y1 + 1], outline=(0, 255, 0))
    sheet.save(out / f"{name}.png")
    return {"name": name, "marks": total, "missed": len(lost), "recall": recall, "worst": lost[:12]}


def main(plan, out):
    plan, out = Path(plan), Path(out)
    jobs = json.loads(plan.read_text("utf-8-sig"))
    if not isinstance(jobs, list) or not jobs:
        raise ValueError("the plan must be a list with one entry or more")
    names = set()
    for job in jobs:
        gone = {"name", "reference", "render", "colour"} - set(job)
        if gone:
            raise ValueError(f"an entry of the plan lacks {', '.join(sorted(gone))}")
        name = job["name"]
        # the name becomes a file: it must not lead out of the folder
        if not isinstance(name, str) or not name.strip(" .") or set(name) & set('/\\:*?"<>|') or name in names:
            raise ValueError(f"name {name!r}: give each entry its own name, usable as a file name")
        names.add(name)
    out.mkdir(parents=True, exist_ok=True)
    results = [compare(job, plan.parent, out) for job in jobs]
    print(json.dumps(results, ensure_ascii=False, indent=1))
    return 2 if any(r["missed"] for r in results) else 0


def self_test():
    rgb = np.array([[255, 0, 10], [0, 255, 0], [90, 90, 90]])
    assert pick(rgb, {"hue": [350, 10]}).tolist() == [True, False, False]
    assert pick(rgb, {}).all()
    ref, new = np.zeros((2, 40, 40), bool)
    ref[2:6, 2:6] = ref[20:25, 20:25] = new[3:7, 3:7] = True
    lost, total, recall = missed(ref, new, 2)
    assert total == 2 and recall == round(16 / 41, 3) and [m["box"] for m in lost] == [[20, 20, 25, 25]]
    assert missed(new & False, new, 2) == ([], 0, None)
    ramp = Image.fromarray(np.repeat(np.arange(8, dtype=np.uint8)[None, :, None] * 10, 3, 2))
    assert fit(ramp, (0, 0, 8, 1), (4, 1))[0, :, 0].tolist() == [10, 30, 50, 70]
    assert fit(ramp, (0, 0, 8, 1), (4, 1), {"x": [[0, 0], [4, 4]]})[0, :, 0].tolist() == [0, 10, 20, 30]
    index, _ = owner([[0, 0, 1], [1, 0, 0], [0, 0, -1]], [[0, 0, 1], [1, 0, 0]])
    assert index.tolist() == [0, 1, -1]
    mask = stroke([[5, 0, 0], [5, 1, 0], [5, 3, 0]], [[0, 0, 0], [10, 0, 0]], 2, .5)
    assert mask.tolist() == [1, .5, 0]
    print("marks.py OK")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        self_test()
    elif len(sys.argv) != 3:
        sys.exit(__doc__)
    else:
        try:
            sys.exit(main(*sys.argv[1:]))
        except (ValueError, TypeError, KeyError, OSError) as error:
            sys.exit(f"marks.py: {error}")
