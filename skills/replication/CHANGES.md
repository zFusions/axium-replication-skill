# Changes

## 1.0.5

Found by importing a rigged model in Studio for the first time:

- **Knees and elbows**: a short, wide piece of limb could fold the wrong way. Its direction now comes from the next joint.
- **Shining parts** (eyes, lamps) arrived grey. `Rig.luau` gives them their colour back.
- `rigged.glb` tried in Play, every joint at both ends.

## 1.0.0

First public version. What it holds, and what each part was learned on:

- **Models made from start to finish with it**: toy knight, skeleton warrior, toy magician, ship cannon, city car, treasure chest, power drill, megaphone, storm lantern. Five of them are in `evals/`, with their sources.
- **The back before the front**: what the picture hides is thought out first, and looked up on the Internet when the subject is known ([known](references/known.md)).
- **Texture taken from the picture**, its light divided out (`lift.py`), never drawn by calculation.
- **No light in the model**: it is set again in Studio from `LIGHT.md`, tried in Play on four models.
- **Rig** at the real place of each joint, each one tried at both ends, then together.
- **Glass and dark metal** ([glass](references/glass.md)), tried on one model.
- **Gates**: `gate.py` stops the work while a proof is missing.

The way of working (one short page, guides opened only when needed, tools beside them) started from the idea of a private skill called `replication`. None of its files is in here.

Not tried yet: a phone.
