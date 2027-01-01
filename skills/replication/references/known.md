# Known subject: look at its other sides before guessing them

One picture of the front, and the back is deduced. When the subject exists elsewhere, guessing is a mistake: someone who knows it sees the wrong back at once. **Before writing `"behind"`, ask: has anyone else photographed or drawn this very thing?**

| The subject | Search |
|---|---|
| famous character, toy, mascot, game creature | its name + `back view`, `turnaround`, `model sheet`, `figure back` |
| product, tool, car, weapon of a brand | brand and exact model + `rear`, `back`, `top view`; the maker's page and the spec sheet first: they give the sizes too |
| common object without a name (storm lantern, oil drum, treasure chest) | the kind of thing + `back`, `side`, `disassembled`, `how it works`: three photos of the same type |
| picture made by an AI, original character, drawing of one artist | the name if there is one, one search. Nothing: deduce, [back](back.md) |

**How.** No web access: write it, deduce. Otherwise 2 or 3 searches by NAME, five minutes, at the very start, while the picture is enlarged.

1. Name it from the picture, never from a doubt: two details must agree (colour of the shoes, number of spines, shape of the handle). Not sure between two: say both, take what they share.
2. Search with words only. **The picture of the person is never sent anywhere** without their yes, no reverse image search.
3. Keep one good picture per missing side. Same version: same era, same outfit, same model year. A fan drawing, another skin, a cheap copy is another subject.
4. Look, then write what each one decides in `"known"` of `state.json`:

       "known": {"name": "round storm lantern, tubular type",
                 "seen": [["back", "https://...", "two more guard wires cross behind the glass, no cap there"],
                          ["side", "https://...", "tubes are round, as deep as wide"]]}

   Nobody knows it, or nothing found: one sentence, with what was searched. Gate `mesh` asks for one or the other as soon as a side is `"deduced"`.

**What they may decide**: what exists behind and where, thickness, how it opens, the colour of a hidden part. **What they never decide**: anything the person's picture shows. It stays the only judge, wrong details included. The two disagree: the picture wins on what it shows, and the hidden side is bent to agree with it.

`"sides"` stays `"deduced"`, unless the found picture shows this very version, seen straight: then give it, and `turn.py` compares the widths.

**Rights.** Look at pictures, never download a 3D model of the subject. Pictures found are not put in the delivery. A character or a brand that belongs to someone can get the game removed: the warning of [Roblox](roblox.md) comes first, before the search.

At the delivery, one line: which sides come from the picture, which from pages that were seen (with their address), which are deduced.
