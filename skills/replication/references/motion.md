# A movement for the finished model

**A movement is copied 1:1, never invented.** They want the model: deliver the model and its rig, stop there, and do not add or announce an animation. They show a clip where it moves: copy that, same poses, same times, same length. They ask in words without a clip: ask for one. Only the person can say "invent it"; then it is called invented, never 1:1. `"from"` holds the clip or their words, the tool refuses without it.

Only on a rig that passed `rig.py` with no problem. The rig is never changed for a movement: a pose out of reach is a rig to correct first, with its reason.

One tool: `python scripts/motion.py anim.json out`, where `out` is the folder of `rig.py`. The head of the script gives every field. You write few keys; it works out what follows from them (wheels, feet, chains, cloth), measures, refuses, then films the real model.

Status: the tool was tried on four movements made up for the test. No copy from a clip has been done with it yet, never seen in Studio, no person has judged it.

## 1. Before the first key

Six answers, in writing. The first three go in the file, it refuses to be empty.

1. **What does it do, and why?** One sentence. "Turns left then right" is not a movement, "it looks for what made the noise" is.
2. **Where does the force start, what does it go through, where does it end?** A blow: feet, hips, chest, arm, wrist, blade. A shot: bore, trunnions, carriage, wheels, ground. That order IS the timing: each one starts 1 to 3 pictures after the one before.
3. **What does the clip show, picture by picture?** `clip_review.py` takes the pictures out. Write a table before any key: time of each contact and extreme, pose of hips, chest, arms, head there, what leaves late. The keys are that table. Then put clip and film side by side at the same times. What the clip hides (the far arm, the back) is deduced, and said.
4. **What touches what, from when to when?** The table of contacts comes before the poses: each foot, hand, wheel, blade. `"feet"`, `"hits"`.
5. **Once, or a loop? How long? Does the model move forward?** In the game the code moves the model, the animation only gives the speed: `"speed"`.
6. **Which moments does the game need?** The sound, the smoke, the damage: `"marks"`.

## 2. The keys, in this order

1. **Contacts and extremes only**, 3 to 6 keys for a joint. What lies between is the curve's work.
2. **Body first**: `Root`, hips, chest. Then legs, then head, then arms, then hands. A gesture made by the arm alone looks like a puppet, and it is refused.
3. **Shift each joint.** The same times on every joint is a robot. Hips at .60, chest at .63, arm at .66, wrist at .67.
4. **Four times**: preparation (long), action (short), what goes too far, return (longest). Preparation about three times the action.
5. **How each key is left or reached** is what gives the weight:

| Word | What it does | For |
|---|---|---|
| nothing | slows down on both sides, never past the key | almost everything |
| `"kick"` | leaves at full speed | a shot, a jump, what is hit |
| `"hit"` | arrives at full speed and stops dead | a blow, a breech that falls back |
| `"line"` | same speed all along | a motor, a wheel at speed |
| `"hold"` | stays, then jumps | a click, a switch |

6. **What hangs is never keyed.** Chains, capes, tails, a cloth on a horn: `"swing"`. It leaves late and stops last. `hz`: a short chain 1.7, a cape 1.1, the tip of a hat 1.9. `calm`: a chain .1, thick cloth .3. A key on top only bends it out of the way of the floor.
7. **What rolls is never keyed**: `"roll"`. The angle comes from the distance and from the radius.
8. **A foot that stands is never keyed to the point**: give the swing of the leg, `"feet"` puts the sole down. Heel, flat, toe when it walks; flat when it fights.

## 3. Numbers to check a reading

The clip decides. These only say when a time read on it is doubtful, or fill what it hides.

| Gesture | Time |
|---|---|
| Walk, a person | 1.0 to 1.1 s for two steps; short legs .9. Each foot down 58 to 62 % of the time |
| Run | .6 to .7 s for two steps, a moment with no foot down |
| Light blow | wind up .2 to .3 s, blow .05 to .1 s, rest .07 s, back .4 s |
| Heavy blow | wind up .45 to .5 s, blow .13 to .17 s, rest .1 to .13 s, back .7 s |
| Spell thrown | gather .5 to .6 s, throw .13 s, the hand pushed back .08 s, back .8 s |
| Breath at rest | one in 3 to 4 s, the chest 1 to 2 degrees, the head late |
| Cannon | the recoil at its top speed on the first picture, stopped in .5 to 1.3 s |

In a walk: the hips turn towards the leg in front, the chest the other way, the head stays on its aim. Lowest just after a foot lands, highest when the legs cross: never key it, the feet decide it. Arms opposite to the legs, the one that carries something late and less far.

## 4. Look, then film

`--fast` first, a few seconds, as many times as needed: the numbers and `draft.png`, the movement in grey from two sides. Settle the poses here. Then `--quick`, then the real film.

| It refuses | What it means | What to do |
|---|---|---|
| `FOOT ... slides` | the leg cannot reach where the foot must stay | turn the hips less, lean less, a slower `"speed"` |
| `THROUGH` | two parts cut each other | move the arm away before, not a smaller gesture. Never a wider rig |
| `UNDER THE FLOOR` | a cape or a toe goes below | raise the hips less late, a key on the cloth |
| `SOFT HIT` | it slows down before it touches | `"hit"` on the last key of every joint that strikes |
| `FROZEN` | everything alive stops together | a breath, a weight that settles, a head that is late |
| `ONLY THE LIMB MOVES` | puppet | hips and chest start it |
| `JUMP` | more than 30 degrees in one picture | more time, or a key between |
| `LOOP` | the end does not meet the beginning | leave the last key out: the first one is the last |

**Zero problem does not say it is beautiful.** Look at `draft.png` and answer: is the gesture clear with the picture reduced to a stamp? Where does the eye go? Does one feel the weight? Then watch the film twice, once at the feet, once at the hands. What an eye doubts wins over what a number accepts.

## 5. What the person receives

- `<name>.mp4` and `sheet.png`: the real model, two sides, the moments named on the line of time.
- `<name>.luau`: the numbers. Pasted in the Command Bar with the rigged model selected, it adds a ModuleScript. Then, from a LocalScript: `require(model.Rig).play(model, require(model.Walk), {mark = function(name) end})`. Nothing is sent to Roblox.
- To retouch it or publish it: `require(model.Rig).sequence(model, require(model.Walk))` builds the KeyframeSequence in Studio. The person sends it, never you.
- `anim.json`: the source, to change one key.

Say it plainly: what was looked at, what was calculated, what was invented, and that it was not played in Studio if it was not.

## 6. Mistakes already made

- A chain of three links that swings for ever, wider each time: every link had the same beat and pushed the next one. Each link quicker and calmer than the one that carries it.
- A chain thrown round by a shot: the push lasts one picture and is enormous. It is capped, and the end of the range is soft.
- Hips lowered because a foot could not reach, when the foot was under the floor: height of the hips and both legs are solved together, never one after the other.
- Recoil that never played in the game: the script skipped `Root`, and Roblox never plays the highest bone. An empty bone sits above, and `Root` is a joint like the others.
- "0 problem" on a rig made by an older tool: nothing had been checked. It now says so.
- An effect left a quarter of a unit beside the hand: the mark was called before the body moved. `Rig.play` poses first, then says "now".
