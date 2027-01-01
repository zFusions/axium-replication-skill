# Audit with sub-agents

The builder no longer sees their own mistakes. For every 1:1 request, BEFORE the first delivery. Start `shapes` right after round 1, `glow` once the light is solved; both in the background, their findings join the next round.

## Two auditors, short brief

| Auditor | Model | Looks at |
|---|---|---|
| `shapes` and `relief`, one agent, two files | Opus 5.6, medium, or the best model you have that reads pictures | every part of the inventory, front AND behind (`roots.png`, `turn.png`: does each limb go in, is each shell closed, would the back pass for a front?): added, missing, moved, simplified, flat or sunk, plane directions, joints |
| `glow` | Sonnet 5.6 | light, highlights, blacks, ground shadow, colours per material, eyes, halo, particles, from the maps of `light_match.py` |

About 110,000 tokens and 2 minutes each with the brief below. The first version (three Opus agents, no limit) took 25 minutes and 300,000 tokens each. A third agent only when the person already refused a version, or when the two disagree on a central part.

**Test behind this choice** (2026-12-27, first version of a demon, known faults, same brief, one try each, 4 findings of each checked on enlarged pairs, so a hint and not a law):

| Model | Time | Checked | What happened |
|---|---|---|---|
| Opus 5.6 | 109 s | 4 of 4 true | hollow spike, missing collar, block instead of a fin, plain cheek, measured red light |
| Sonnet 5.6 | 63 s | 3 of 4 true | chains too thin, well seen, one slope wrong |
| Haiku 5.5 | 89 s | 0 of 4 true | invented widths, "torn" holes that were clean, skipped sheets |

None of the three named the poor chest star, which the person saw at once: a free look misses the centre. So the brief makes them answer line by line, starting with the three face parts.

A picture costs about width x height / 784 tokens: crop before sending.

## Prepare

From the solved camera: the render with and without glow, the mask, `light_match.png`, the list of `patches.py`, `gaps.png` of `two_way.py`. Cut one sheet per zone, reference | enlarged | render, 8 to 12 sheets of 1,500 px at most: the auditors look, they do not cut. Then `audit/BRIEF.md`:

```
Reference, the ONLY judge: <path>, <W x H>. Coordinates = its pixels, x then y down.
Render, same camera: <path>. Sheets: <paths>. Maps: <paths>. Inventory: state.json.
Goal: side by side, nobody can say which is the original.
Face parts, first and most severe: <head, emblem, ...>.
Already said by the person: <their words>. Accepted, do not touch: <parts>.
Left out on purpose: <other characters, interface>.
Rebuilt on purpose, the picture is faulty there: <parts>.
Rules: read only, write only your report in audit/, no Blender, no upload, no other agent, scripts under 20 seconds.
```

## Prompt

"You are `<name>`, auditor of a 3D copy. Read audit/BRIEF.md, open every sheet. Go through the inventory line by line and write one word per part, `same` or a finding. Then the 15 most visible findings, most visible first: part | box | what the reference shows | what the render shows | correction with a number | priority 1 to 3. A finding without a place and a value does not count, and nothing you did not see enlarged. For each finding, in five words, why the builder missed it. End with what you could not verify. Under 700 words." For `shapes`: "Write audit/shapes.md and audit/relief.md." For `glow`: "Write audit/glow.md."

Priority 1: seen at once. 2: seen side by side. 3: seen only enlarged.

## After

1. Check each finding on its pair before touching anything: auditors are wrong too. Refuse in one line with the reason.
2. Depths first, light again, then colours, then glow. Two findings with the same cause: fix the cause.
3. One edit, one render, compare with `--previous`.
4. Every true finding of priority 1 or 2 becomes one line in the lessons of its step: seen → cause → what to do. A finding nobody can explain is a missing check: say which.
5. `state.json`: `"audit": {"shapes":"audit/shapes.md", "relief":"audit/relief.md", "glow":"audit/glow.md"}`. Gate `final` asks for them.

No sub-agent available: do both audits yourself, scores hidden, and say it was not independent.
