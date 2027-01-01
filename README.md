<p align="center">
  <img src="docs/banner.jpg" alt="Axium Replication Skill" width="100%">
</p>

<h1 align="center">Axium Replication Skill</h1>

<p align="center"><b>One picture in. The same thing in 3D out, ready for Roblox.</b></p>

<p align="center">
  <a href="#see-it">See it</a> ·
  <a href="#install">Install</a> ·
  <a href="#your-computer">Your computer</a> ·
  <a href="#use-it">Use it</a> ·
  <a href="#how-it-makes-an-ai-think">How it makes an AI think</a> ·
  <a href="#the-rules-that-decide-the-result">The rules</a> ·
  <a href="#what-is-inside">What is inside</a> ·
  <a href="#limits">Limits</a> ·
  <a href="#license">License</a>
</p>

You show a picture: a game capture, a photo, a drawing. This skill makes your AI rebuild it as a real 3D model, with the same shapes, the same colours and the same light. The model comes in separate parts, with bones, under 20,000 triangles.

![Left: the picture. Middle: our model in the same light. Right: the clean file you get.](docs/compare.jpg)

*Left: the picture. Middle: the model, in the same light. Right: the file you get, without any shadow painted on it.*


## What you get

Each model ends with the same files, in this order:

1. **The comparison**: the picture, the model in the same light, then the model without the light.
2. **The exploded view**: every real part, named, with its place on the model.
3. **The eight sides**: the back is built as carefully as the front.
4. **The rig**: a board and a short film where each joint moves.
5. **A zip**: the model, the rigged model, the textures, and three short guides. `LIGHT.md` sets the same light in Studio, `RIG.md` explains the bones, `MODIFY.md` says how to change a colour or a part.

## See it

![A storm lantern: the picture, the model in the same light, the clean file](docs/lantern.jpg)

| | |
|---|---|
| ![A chest taken apart](docs/parts.jpg) | ![A megaphone with its bones](docs/rig.jpg) |
| Taken apart: these are the real parts of the file | Rigged: each joint sits where the real one is |

![A drill from eight sides](docs/sides.jpg)

*Only one of these eight sides was in the picture. The others were worked out.*

Each of these models was rebuilt from one free picture found online.

## Install

**Claude Code**

```
/plugin marketplace add zFusions/axium-replication-skill
/plugin install axium@axium
```

**Get the updates by themselves.** Claude Code leaves this off for every marketplace that is not its own, so you turn it on once: type `/plugin`, open **Marketplaces**, choose `axium`, turn on auto-update.

Installed this way, the command is `/axium:replication`.

**By hand**: copy the folder `skills/replication` into `.claude/skills/` (Claude Code) or `.agents/skills/` (other tools).

Then install what it works with:

| | |
|---|---|
| [Blender](https://www.blender.org/download/) | free. Made and tested with Blender 5.2 |
| Python 3.10 or newer | with `pip install numpy scipy pillow` |
| An AI agent that can run commands **and open pictures** | made and tested with Claude Code. Use the strongest model you have: it has to see small differences |
| Roblox Studio | only to put the model in your game |

Optional: a small network that says what stands in front of what. Download [`model.onnx`](https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx) (99 MB, Apache 2.0), save it as `skills/replication/models/depth_anything_v2_small.onnx`, and run `pip install onnxruntime`. The skill works without it.

## Your computer

Everything is computed on your computer, and that is most of the waiting. On our last model, a glass lantern, 132 minutes out of 164 were the computer working.

| | Works | Comfortable |
|---|---|---|
| Processor | 6 cores | 8 cores or more |
| Memory | 16 GB | 32 GB |
| Graphics card | none needed | a recent dedicated one |
| Free disk | 5 GB | 10 GB |

- **What we measured**: everything was made on a laptop with 6 cores, 28 GB of memory and no dedicated graphics card. The other numbers of this table are our advice, not tests.
- **What a graphics card changes**: in a final round, about two thirds of the time is Blender drawing pictures. That is the part a card can speed up. The rest (reading the light, comparing) stays on the processor.
- **To use it**: set `REPLICATION_GPU=1` before you start your agent. It is off by default, because the grain of the picture changes very slightly. The log says `RENDERED BY` and the name of the card. A card that Blender refuses changes nothing: the processor takes over, and the log says so. We have not measured the gain ourselves, since the chip of our laptop is one of those.
- Heavy jobs run one at a time, with a low priority, so you can go on using your computer.

**How long it takes**, from the picture to the zip:

| Model | Time |
|---|---|
| Toy character, flat colours | 37 minutes, our best |
| Cordless drill, plastic | 1 h 20 |
| Megaphone, a coiled cord | 2 h 30 |
| Chest, old wood and iron | 2 h 42 |
| Lantern, glass and old metal | 2 h 44 |

The last four times include fixes to the tools, made on the way.

## Use it

Give a picture and say what you want:

- *"Remake this model 1:1."*
- *"Copy this character in 3D, only the character."*
- *"Same one, but the cape in blue."*

Know what the subject is? Say it: *"this is a round storm lantern"*. The skill looks for its other sides before it builds the back.

Say what the model is for if you know it ("players open it to get their reward"). The rig follows from that.

## How it makes an AI think

Left alone, an AI looks at a picture for two seconds and starts building. The front looks right, the back is empty, the shadows are painted into the texture and nothing can move. The skill makes it answer questions first, in writing, and checks the answers.

```mermaid
flowchart TB
  subgraph S1["1. Understand"]
    direction LR
    A[Picture] --> B[Look at it<br/>zone by zone] --> C[What is it?<br/>How does the real one work?<br/>Is its back known?] --> D[What is behind?<br/>How thick is it?]
  end
  subgraph S2["2. Build"]
    direction LR
    F[Camera, shapes,<br/>grey clay] --> G[Light, colour,<br/>texture]
  end
  subgraph S3["3. Check"]
    direction LR
    I[Compare,<br/>enlarged] --> J[Fresh eyes<br/>audit it]
  end
  S1 -->|Gate 1| S2
  S2 -->|Gate 2| S3
  S3 -->|still differs| S2
  S3 -->|Gate 3| L[Rig, boards, zip]
```

- **It asks how the real thing works before cutting it.** A drill has a trigger that slides, a chuck that spins and a battery that comes off. That decides the parts and the bones.
- **It thinks about what the picture hides.** For each volume: where does it go in, how is it closed, what would you see from behind?
- **It looks up what is known.** A famous character, a product, a common object: it searches by name for its back and its sides, and says which pages it used. Your picture is never sent anywhere.
- **It separates the light from the matter.** A shadow is not a dark colour. The model keeps clean colours, and the light is rebuilt in the scene.
- **It measures.** Scripts lay the model over the picture and name the parts that differ, pixel by pixel. Then the AI has to look at those parts enlarged, because a good score can hide an ugly part.
- **It cannot skip a step.** Three gates stay shut while a proof is missing.

## The rules that decide the result

1. **Roblox first.** The whole model stays under 20,000 triangles.
2. **One judge**: the picture. Nothing is added that it does not show.
3. **The back is thought out before the first shape.** An ugly back fails the model.
4. **Thickness is decided at the start**, never added at the end.
5. **No light in the model.** All of it goes in the scene.
6. **Real parts.** The exploded view shows the file you get.
7. **Every joint at its real place**, tried alone, then together, with a check that nothing goes through anything else.
8. **Nothing is invented.** No animation and no effect unless you show the one to copy.
9. **It warns you** before building what can get an account banned: blood, brands, real weapons, known characters.
10. **It says what is not right.** What still differs, what was guessed and what was not tested are written at the end.

## What is inside

```
skills/replication/
  SKILL.md       the page the AI reads first: the rules and the seven steps
  references/    the guides, opened only when a step needs them
                 (camera, shapes, creatures, metal, hair, back, rig, Roblox...)
                 and the lessons: each fault seen once, its cause, its cure
  scripts/       the tools: camera, building kit, texture, light, comparison,
                 rig, Roblox checks, boards, zip
  evals/         finished examples to copy the level from
```

The AI does not read all of it. `SKILL.md` asks four questions about your picture, and the answers choose the few guides and tools it needs.

## Limits

- It takes time, see [your computer](#your-computer), and it uses a lot of your AI plan. A model in a few minutes is not what this skill does.
- **Glass** is see-through in Roblox, but nothing bends behind it. Tried on one model.
- One picture shows one side. The others are looked up or deduced, and it tells you which.
- Not tried yet: the Import 3D window of Studio, the bones inside Studio, the model on a phone.
- Enlarged several times, you can still find small differences.
- The last step is yours: import the model into Studio, and look at it there.
- You need the right to copy the picture you use.

## License

**You can use this skill for free, and sell the models you make with it.**

**You cannot** sell it, publish a copy of it, rename it, put your name on it, or build another skill from its files. Want it in your marketplace? Link to this repository, so that everyone gets the updates.

The full text is in [LICENSE](LICENSE). For anything else, open an issue and ask.

## Credits

Made by **zFusions**, for **Axium**.

| File | Author | License |
|---|---|---|
| `assets/Montserrat.ttf` | The Montserrat Project Authors | SIL Open Font License 1.1 |
| Chest, drill, megaphone, lantern and cannon: the pictures | [Poly Haven](https://polyhaven.com/license) | CC0 |
| Knight, skeleton and magician: the pictures | Kay Lousberg, KayKit | CC0 |

The optional network, Depth Anything V2 Small (Apache 2.0), is not in this repository.

Not affiliated with or endorsed by Roblox Corporation.
