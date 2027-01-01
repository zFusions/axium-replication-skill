# Several pictures, a turnaround, a video

## Who decides what

Give each picture a role in `state.json`, before measuring:

| Role | Decides | Never decides |
|---|---|---|
| Judge | the look, the pose, the proportions, the colours | what it hides |
| Other side | the side the judge hides, depths | what the judge shows |
| Detail | the shape of one part | its size: find it with two points on the judge, check a third |
| Colour sheet | the colour under a plain light | glow, shade |
| Kept apart | the last check, never used to build | |

An enlarged crop of a picture is the same picture, not a second witness. An older version of the design, another skin, a fan drawing: another subject, left out. A mark reversed left and right: a mirrored view, turn it back first.

## Do they agree?

1. Same height for all: feet on one line, top of the head on another. Then a third mark (belt, eyes). Under 2 % apart: one scale is enough. More: the drawings disagree, the judge wins, say it.
2. Measure widths on the front, depths on the side, never a length that comes towards you.
3. Twelve points or fewer seen in several straight views: `python scripts/anchor_check.py anchors.json out.json` finds their place in space and the one that contradicts the others. Format:

       {"views": {"side":  {"px_per_unit": 20, "origin": [64,240], "right": [0,1,0], "down": [0,0,-1]},
                  "front": {"px_per_unit": 40, "origin": [300,480], "right": [1,0,0], "down": [0,0,-1]},
                  "top":   {"px_per_unit": 40, "origin": [300,90], "right": [1,0,0], "down": [0,1,0]}},
        "points": {"horn tip": {"fit": {"side": [84,180,1], "front": [380,360,1]}, "holdout": {"top": [380,130,1]}}}}

   Only true points: a joint, a horn tip. The edge of a round cheek is not the same point from the front and from the side.
4. A limb or a tail moved between two views: compare it in its own axes, one pose wins.
5. Photos: one `camera.py` each, on the same points. An object that moved between two photos: two cameras, one object.

## Thickness

A side view, even poor, decides every depth ([thickness](thickness.md)). For each volume write width, height, depth. Correct the depth without touching the outline of the front: move the points along the line of sight (`on(x, y, depth)`), never along an axis. What hides something in front must still hide it after.

## One camera per view

`"sides"` in `state.json`, then each round `turn_vs.png` puts every side beside its picture. One model for all: a mesh changed for one view is a fault in another.

## A video

    python scripts/clip_review.py clip.mp4 out --cuts 5 10

The numbers are the seconds where the shot changes. Take 3 to 6 SHARP frames, far apart in angle, no motion blur, each with its own camera. One named frame is the judge. A shape seen moving over 25 frames gives its depth by itself: near parts move more than far ones. The compression of a video eats edges and dark tones: trace on the largest frame. An effect that lights the body: choose the frame without it.

A loop to give back: `python scripts/motion_check.py motion.json frames/*.png --crop x0 y0 x1 y1` shows jumps and freezes.
