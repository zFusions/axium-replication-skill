"""The useful pictures of a video on one sheet per shot. Needs the ffmpeg program on the PATH.

    python clip_review.py video folder [--cuts 5 10] [--fps 10]

--cuts: the seconds where the shot changes. --fps: pictures read per second, 1 to 60. folder must not exist.
For each shot, folder/shot-N.jpg shows five pictures spread over the shot, the largest change with the picture
just before it, and the brightest (an effect at its peak). folder/shots.json gives the same times in numbers.
A video of 120 seconds or more must be trimmed first.
"""
import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

WIDTH, HEIGHT, STRIP, LONGEST = 320, 192, 20, 120


def decode(video, fps):
    """Yields every picture of the video as a (HEIGHT, WIDTH, 3) array, black bars included."""
    program = shutil.which("ffmpeg")
    if not program:
        raise ValueError("ffmpeg is missing: install it from https://ffmpeg.org/download.html "
                         "(Windows: winget install ffmpeg, macOS: brew install ffmpeg), then open a new terminal")
    size = f"{WIDTH}:{HEIGHT}"
    # the first scale makes the pixels square, for the videos that are stored narrower than shown
    # local files only: a playlist must not reach the network
    command = [program, "-v", "error", "-nostdin", "-protocol_whitelist", "file,pipe", "-i", str(video.resolve()),
               "-map", "0:v:0", "-an", "-vf",
               f"fps={fps:g},scale=trunc(iw*sar):ih,scale={size}:force_original_aspect_ratio=decrease,"
               f"pad={size}:(ow-iw)/2:(oh-ih)/2:black,setsar=1", "-pix_fmt", "rgb24", "-f", "rawvideo", "pipe:1"]
    # errors go to a file: a full pipe that nobody reads would block ffmpeg
    with tempfile.TemporaryFile() as errors, subprocess.Popen(command, stdout=subprocess.PIPE, stderr=errors) as run:
        try:
            while len(raw := run.stdout.read(WIDTH * HEIGHT * 3)) == WIDTH * HEIGHT * 3:
                yield np.frombuffer(raw, np.uint8).reshape(HEIGHT, WIDTH, 3)
        finally:
            if run.poll() is None and sys.exc_info()[0]:
                run.kill()
        if run.wait():
            errors.seek(0)
            raise ValueError(f"unreadable video: {errors.read(500).decode(errors='replace').strip()}")


def read(video, fps):
    """Every picture, compressed in memory, with its change and its brightness."""
    packed, change, bright, before = [], [], [], None
    for picture in decode(video, fps):
        if len(packed) >= LONGEST * fps:
            raise ValueError(f"the video lasts {LONGEST} seconds or more: trim it to the part that matters")
        change.append(0. if before is None else float(abs(picture.astype(np.int16) - before).mean()))
        bright.append(int((picture > 220).all(-1).sum()))
        packed.append(zlib.compress(picture.tobytes(), 1))
        before = picture.astype(np.int16)
    if not packed:
        raise ValueError("unreadable video: no picture in it")
    return packed, np.array(change), np.array(bright)


def shots(change, bright, cuts, fps):
    """For each shot, its line of shots.json and the numbers of its pictures: (line, {number: word})."""
    times = np.arange(len(change)) / fps
    limits = [0., *cuts, len(change) / fps]
    for number, (start, end) in enumerate(zip(limits, limits[1:]), 1):
        inside = np.flatnonzero((times >= start) & (times < end))
        if len(inside) < 3:
            raise ValueError(f"shot {number} holds {len(inside)} picture(s), 3 needed: check --cuts or raise --fps")
        first, last = int(inside[0]), int(inside[-1])
        moved = first + 1 + int(change[first + 1:last + 1].argmax())
        peak = first + int(bright[first:last + 1].argmax())
        chosen = {int(j): "" for j in [*np.linspace(first, last, 5).round(), moved - 1, moved, peak]}
        chosen[moved] = "change"
        chosen[peak] = f"{chosen[peak]} brightest".strip()
        yield {"start": float(start), "end": float(end), "peak_s": float(times[peak]), "change_s": float(times[moved]),
               "max_change": round(float(change[moved]), 3), "samples": len(inside)}, dict(sorted(chosen.items()))


def sheet(chosen, packed, fps):
    page = Image.new("RGB", (4 * WIDTH, 2 * (HEIGHT + STRIP)), (19, 25, 34))
    draw = ImageDraw.Draw(page)
    for place, (j, word) in enumerate(chosen.items()):
        x, y = place % 4 * WIDTH, place // 4 * (HEIGHT + STRIP)
        page.paste(Image.frombytes("RGB", (WIDTH, HEIGHT), zlib.decompress(packed[j])), (x, y))
        draw.text((x + 6, y + HEIGHT + 4), f"{j / fps:.2f} s  {word}", fill="white")
    return page


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("video", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--cuts", type=float, nargs="+", default=[], metavar="s")
    parser.add_argument("--fps", type=float, default=10)
    args = parser.parse_args()
    if not args.video.is_file():
        parser.error(f"{args.video} is not a file")
    if args.folder.exists():
        parser.error(f"{args.folder} exists, give a new name")
    if not 1 <= args.fps <= 60:
        parser.error("--fps goes from 1 to 60")
    if not all(a < b < LONGEST for a, b in zip([0, *args.cuts], args.cuts)):
        parser.error(f"--cuts must rise, each once, above 0 and under {LONGEST}")
    try:
        packed, change, bright = read(args.video, args.fps)
        found = list(shots(change, bright, args.cuts, args.fps))
    except ValueError as error:
        sys.exit(f"clip_review.py: {error}")
    args.folder.mkdir(parents=True)
    for number, (_, chosen) in enumerate(found, 1):
        sheet(chosen, packed, args.fps).save(args.folder / f"shot-{number}.jpg", quality=92)
    text = json.dumps([line for line, _ in found], indent=1)
    (args.folder / "shots.json").write_text(text, "utf-8")
    print(text)


if __name__ == "__main__":
    main()
