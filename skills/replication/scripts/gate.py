"""The nineteen proofs. python gate.py state.json mesh|color|final      Self-test: python gate.py
mesh: P1 P2 P3, before the first mesh. color: adds P4 P5, before any paint. final: all, before saying the work is done.
Exit 0: open. Exit 2: closed, with what is missing. Paths in state.json are relative to it.
{"judge": {"image":"ref.png", "why":"the picture the person will put next to the render"},
 "trace_on": "ref_x4.json",      the report upscale.py wrote, or {"image":"ref_x4.png", "why":"enlarged by the person"}; needed when upscale.py --judge says ENLARGE
 "camera": "camera.json",
 "asked": {"eyes":"eye slits", "glow":"halo light", "ground shadow":"none seen", "openings":"gap under the arm"},
 "inventory": [{"part":"belt buckle","box":[230,270,280,300],"material":"copper in a gold rim","relief":"sunk, dark wall, flat floor","attached_to":"belt, front","seen":true,
   "fine":[["thin light line on the rim",[230,270,280,274]],["prong bent to the left",[250,280,262,292]]]}],      small things INSIDE the part, each with its own box, read on the enlarged picture: the five largest seen parts have two or more each. A list of parts alone never holds the line, the fold, the chamfer, and what is not listed is not looked at
 "details": {"belt buckle: thin light line on the rim": "same width, a little darker"},      round.py --final writes the names (every "fine", the eight smallest parts), you write what you see on small.png. "ok" is refused
 "said": [{"words":"the hands are not the same", "points":[["hands: flat facets, not round","round/8/pairs/hands.png"]]}],      written by round.py --shown: every remark of the person cut into points, each closed by a picture
 "clay": ["clay/front.png","clay/left.png","clay/back.png","clay/top.png"],
 "sun": "shadow.json", "light": "light.json",
 "two_way":"review/report.json", "pairs":"pairs/pairs.json", "glow":"pairs of the glow checked, sizes and colours measured",
 "light_match":"light_match.json",      the report of light_match.py on the same render: open when ok, or when every zone has a verdict
 "edit": {"card":"out/MODIFY.md", "scene":"out/scene.blend"},      written by edit_card.py for THIS export, and the lit scene saved by scene.py
 "audit": {"shapes":"audit/shapes/findings.md","relief":"audit/relief/findings.md","glow":"audit/glow/findings.md"},
 "export": {"file":"out/model.glb","render":"out/from_export.png","check":"rig.json or the report.json of verify.py", "warnings":{"Review separate contact groups":"the tags float in the reference too"}},
 RULE ONE, nothing waives it: the whole model under 20,000 triangles, counted here in the file itself, see roblox.py for "over_20000"
 "content": {"blood":"none seen", ...}      what Roblox forbids or removes, every question of CONTENT in roblox.py, before the mesh
 "left_out": ["second character", "cup behind"],      what is in the picture and is not the subject. [] needs "alone": "why nothing else is there"
 "parts": "out/parts.json",      written by parts.py with state=, on THIS export; a problem that the reference explains gets its reason in "parts_ok": {"Halo: touches nothing": "floats in the picture", "Strap_*: open": "nailed flat, its underside is never seen"}
 "turn": "round/3/turn.json",      written by turn.py on THIS export: one verdict per side, after looking at the sheet. "back_ok": why the real object is plain behind, when it is
 "sides": {"right": "deduced", "back": ["sheet.png", [820,40,1180,900]], "left": "deduced"},      each side: "deduced", or the picture (and its box) that shows it: then turn.py compares. right: seen by someone standing at the right of the picture
 "depth": {"Torso": [0.5, "why"], "Wing left": [0.6, "why"]},      depth of the big volumes, decided BEFORE the mesh, see thick.py
 "route": {"path":"A", "shape":"flat facets with corners", "colour":"one gradient per face", "light":"two soft lamps, glow of the eyes", "hard":["skull","axe head","joint of the arms"]},      four questions of references/route.md, answered on first_look.png BEFORE the first mesh
 "known": {"name": "round storm lantern", "seen": [["back", "https://...", "two more wires cross behind the glass: Guard_B goes round"]]},      asked as soon as one side is deduced; or a sentence when nobody knows it. references/known.md
 "behind": {"Arm left":"comes out of the short sleeve, the sleeve goes 8 px into the chest", "Head":"helmet closed down to the nape"},      one line per big volume, limb and held thing: where it goes in, what is seen from the back. references/back.md, part 1
 "use": {"works":"small car: front wheels steer then roll, doors hinged at the front pillar, windows slide down in the door", "for":"to drive in the game", "moves":["Door_L","Door_R","Wheel_FL"], "opens":{"Door_*":"cabin: two seats and a bench in green leather, round dial, thin wheel", "Hood":"closed for good: not asked"}},      how the real thing works and what it will be used for, BEFORE the parts are cut: references/rig.md, inside.md
 "studio": {"light":"lamps, exact or both", "why":"what it is for", "shadows":["rim of the lid: dark band on the front board"], "watch":"dark iron: blue under the sky"},      how its light is copied in Studio, decided BEFORE the mesh, references/studio-light.md
 "studio_try": {"exact":"studio/exact.json", "lamps":"studio/lamps.json"},      written by studio_check.py from a shot in Play
 "waived": {"P5":"no ground and no cast shadow in the picture"}}
A part the picture itself draws wrong (melted, mixed, broken by an enlarging) carries "source_fault":"what is wrong" and "rebuilt_from":"the clean twin, the other side, how it is made".
P2, P5, P8, P11, P17, P18, P19 may be waived with a reason. The reason is printed and must be told to the person. The others cannot. No glow in the picture: no glow audit needed."""
import ast, fnmatch, io, json, os, re, sys
import numpy as np
import thick
from PIL import Image
from two_way import sha
from upscale import judge as small
import roblox
RELIEF = ("sunk", "flat", "raised", "through", "rounded")

def explained(b, ok):
    """A reason in "parts_ok" for this line of parts.py: "Halo: touches", or for a family "Strap_*: open"."""
    n, _, t = b.partition(":"); return any(str(v).strip() and (b.startswith(k) or fnmatch.fnmatchcase(n.strip(), k.partition(":")[0].strip()) and k.partition(":")[2].strip() and k.partition(":")[2].strip() in t) for k, v in ok.items())
def excused(p, ok):
    """A problem of rig_check without the parts that "parts_ok" explains: {"Strap: open": "a plate nailed flat, its underside is never seen"}. None when all are."""
    if not str(p).startswith("open or badly wound edges: ["): return p
    h, l = p.split(": ", 1); l = [n for n in ast.literal_eval(l) if not explained(f"{n}: open edges", ok)]; return f"{h}: {l}" if l else None

def textures(glb):
    """Pictures packed in a .glb."""
    b = open(glb, "rb").read()
    if b[:4] != b"glTF": return []
    n = int.from_bytes(b[12:16], "little"); j = json.loads(b[20:20 + n]); V = [j["bufferViews"][i["bufferView"]] for i in j.get("images", []) if "bufferView" in i]
    return [np.asarray(Image.open(io.BytesIO(b[o:o + v["byteLength"]])).convert("RGB"), float) for v in V for o in [28 + n + v.get("byteOffset", 0)]]
def small_things(inv, n=8):
    """[(name, box)]: every "fine" thing, then the n smallest parts seen. What a mean never shows."""
    ok = [i for i in inv if i.get("seen") and len(i.get("box") or []) == 4]; low = sorted(ok, key=lambda i: (i["box"][2] - i["box"][0]) * (i["box"][3] - i["box"][1]))[:n]; return [(f'{i["part"]}: {f[0]}', f[1]) for i in ok for f in i.get("fine", []) if len(f) == 2 and len(f[1]) == 4] + [(i["part"], i["box"]) for i in low]
def nameless(inv): return [str(i.get("part")) for i in inv if not i.get("object") and not i.get("one_piece")]
def check(path, stage):
    base = os.path.dirname(os.path.abspath(path)); s = json.load(open(path, encoding="utf8")); at = lambda p: os.path.join(base, p); bad, waived = [], s.get("waived", {}); need = {"mesh": 3, "color": 5, "final": 19}[stage]
    def file(p, tag, what):
        if isinstance(p, str) and os.path.isfile(at(p)): return True
        bad.append(f"{tag} {what}: file missing ({p})"); return False
    def read(p): return json.load(open(at(p), encoding="utf8"))
    def p1():
        j = s.get("judge", {}); file(j.get("image"), "P1", "judge image")
        if not j.get("why"): bad.append("P1 say why this picture is the judge and what the others are for")
        if isinstance(j.get("image"), str) and os.path.isfile(at(j["image"])):
            t = s.get("trace_on"); w = small(np.asarray(Image.open(at(j["image"])).convert("RGB")), [i for i in s.get("inventory", []) if len(i.get("box") or []) == 4])
            if w and isinstance(t, dict): file(t.get("image"), "P1", "enlarged picture"); t.get("why") or bad.append("P1 trace_on: say who enlarged it")
            elif w and not (isinstance(t, str) and os.path.isfile(at(t)) and read(t).get("ok")): bad.append("P1 too small to trace (" + " ; ".join(w) + "): run upscale.py, put its report in trace_on")
    def p2():
        if file(s.get("camera"), "P2", "camera"):
            h = read(s["camera"]).get("holdout_max_px")
            if read(s["camera"]).get("suspect"): bad.append("P2 camera: " + read(s["camera"])["suspect"])
            if h is None: bad.append("P2 camera: it was solved without a point kept aside, so nothing proves it. Run camera.py again with 8 pairs or points or more, it keeps one in three out and writes holdout_max_px")
            elif h > 2: bad.append(f"P2 camera: the points kept aside fall {h} px away, 2 at most")
    def p3():
        inv = s.get("inventory", []); names = {i.get("part") for i in inv}
        if len(inv) < 5: bad.append(f"P3 inventory: {len(inv)} parts, list every visible part first")
        for i in inv:
            miss = [k for k in ("part", "box", "material", "relief", "attached_to", "seen") if i.get(k) in (None, "", [])]
            if miss: bad.append(f'P3 {i.get("part")}: missing {miss}')
            elif i.get("source_fault") and not i.get("rebuilt_from"): bad.append(f'P3 {i["part"]}: the picture is wrong here ({i["source_fault"]}), write rebuilt_from')
            elif not any(w in i["relief"].lower() for w in RELIEF): bad.append(f'P3 {i["part"]}: relief must say one of {RELIEF}')
        big = sorted((i for i in inv if i.get("seen") and len(i.get("box") or []) == 4), key=lambda i: -(i["box"][2] - i["box"][0]) * (i["box"][3] - i["box"][1]))[:5]; bad.extend(f'P3 {i["part"]}: "fine": two small things or more seen inside it on the enlarged picture, each with its box' for i in big if sum(isinstance(f, list) and len(f) == 2 and len(f[1]) == 4 for f in i.get("fine", [])) < 2)
        bad.extend("P3 " + b for b in roblox.content(s))
        if not isinstance(s.get("left_out"), list): bad.append('P3 left_out: name what is in the picture and is not the subject, [] when nothing')
        elif not s["left_out"] and not s.get("alone"): bad.append('P3 left_out is empty: would every part follow the subject if it walked away? Take out what would not, or write "alone": why')
        if s.get("front") is not None and not (isinstance(s["front"], list) and len(s["front"]) == 3 and all(isinstance(v, (int, float)) for v in s["front"])): bad.append('P3 front: where the subject faces, three numbers of the model, [0.3, -1, 0]')
        u = s.get("use"); u = u if isinstance(u, dict) else {}
        for k, t in (("works", "what the REAL thing is and how it works: what turns, folds, slides or opens, on what, and what never moves"), ("for", 'what it will do in the game, the words of the person ("to drive"), or "not said"'), ("moves", "list of the parts that will move, each one cut and whole now")):
            if not u.get(k): bad.append(f"P3 use.{k}: {t}. references/rig.md, part 1")
        if not isinstance(u.get("opens"), dict): bad.append('P3 use.opens: {"Door_*": "two seats, dashboard, wheel, in the style of this very model"}: what one finds behind each thing that opens or comes off, or {} when nothing opens. references/inside.md')
        else: bad.extend(f'P3 use.opens "{k}": say what one finds there, or why it stays closed' for k, v in u["opens"].items() if len(str(v)) < 12)
        d = s.get("depth"); v = s.get("studio"); v = v if isinstance(v, dict) else {}
        if v.get("light") not in ("lamps", "exact", "both"): bad.append('P3 studio.light: "lamps" (it moves), "exact" (it stays still) or "both". references/studio-light.md')
        if any(len(str(v.get(k) or "")) < 12 for k in ("why", "watch")): bad.append("P3 studio: why this light for this model, and watch, the matter that goes wrong in Roblox")
        if not isinstance(v.get("shadows"), list) or not v["shadows"] or any(len(str(q)) < 12 for q in v["shadows"]): bad.append('P3 studio.shadows: each shadow seen, what throws it, where it falls; ["none seen: flat light"] when there is none')
        q = s.get("route") or {}; miss = [k for k in ("path", "shape", "colour", "light", "hard") if not q.get(k)]; miss and bad.append(f"P3 route: {miss} not answered, references/route.md"); z = s.get("behind") or {}; short = [k for k, v in z.items() if len(str(v)) < 15]; short and bad.append(f'P3 behind {short}: say where it goes in and what is seen from the back')
        if any(v == "deduced" for v in (s.get("sides") or {}).values()): bad.extend(f'P3 behind "{k}": nobody has thought about its hidden side, references/back.md' for k in (d if isinstance(d, dict) else {}) if k not in z); len(z) < 3 and bad.append("P3 behind: every limb and held thing too, not only the body")
        if "deduced" in (s.get("sides") or {}).values():
            n = s.get("known"); ok = len(n.strip()) > 14 if isinstance(n, str) else isinstance(n, dict) and len(str(n.get("name") or "")) > 2 and isinstance(n.get("seen"), list) and n["seen"] and all(isinstance(q, list) and len(q) == 3 and all(str(v).strip() for v in q) for q in n["seen"])
            if not ok: bad.append('P3 known: a famous character, a product, a common object? Look for its other sides on the Internet first: {"name": "...", "seen": [["back", "address of the page", "what it shows and what was built from it"]]}, or one sentence, "unknown: ..." or "nothing found: what was searched". references/known.md')
        if not isinstance(d, dict) or not d: bad.append("P3 depth: decide now how thick each big volume is from front to back, it cannot be added at the end. references/thickness.md")
        else: bad.extend(f'P3 depth {k}: write [number, "why"]' for k, v in d.items() if not (isinstance(v, list) and len(v) == 2 and isinstance(v[0], (int, float)) and v[0] > 0 and str(v[1]).strip()))
        for q in ("right", "back", "left"):
            a = s.get("sides", {}).get(q)
            if not a: bad.append(f'P3 sides "{q}": the picture that shows this side, or "deduced"')
            elif a != "deduced": file(a if isinstance(a, str) else a[0], "P3", f"picture of the {q} side")
        for q in ("eyes", "glow", "ground shadow", "openings"):
            a = s.get("asked", {}).get(q)
            if not a: bad.append(f'P3 asked "{q}": answer with a part name or "none seen"')
            elif a != "none seen" and a not in names: bad.append(f'P3 asked "{q}": "{a}" is not in the inventory, write the exact name of a part')
    def p4():
        c = s.get("clay", []); [file(f, "P4", "clay view") for f in c]
        if len(c) < 4: bad.append("P4 clay: reference camera, a side, the back and the top, in plain grey")
    def p5():
        if file(s.get("sun"), "P5", "sun from the ground shadow") and read(s["sun"]).get("shared", 0) < .5: bad.append("P5 under 50 % of the ground shadow is shared: a part is missing, added or misplaced")
        file(s.get("light"), "P5", "light solve")
    def report(tag, key, rows, name):
        if not file(s.get(key), tag, key): return
        r = read(s[key]); e = s.get("export", {}).get("render")
        if not isinstance(e, str) or not os.path.isfile(at(e)) or r["render_sha"] != sha(at(e)): bad.append(f"{tag} {key} was not made from the render of the reopened export")
        j = s.get("judge", {}).get("image")
        if isinstance(j, str) and os.path.isfile(at(j)) and r["reference_sha"] != sha(at(j)): bad.append(f"{tag} {key} was not made against the judge image")
        few = sorted(r[rows], key=lambda d: -d.get("pixels", d.get("off_255", 0)))[:20] if rows == "differences" else r[rows]
        if len(few) < len(r[rows]) and not str(r.get("rest", "")).strip(): bad.append(f'{tag} {key}: {len(r[rows])} differences, write the 20 largest one by one, and "rest": what the others are, after looking at gaps.png')
        for d in few:
            if not d["verdict"].strip() or d["verdict"].startswith("TOO WIDE"): bad.append(f"{tag} {name(d)}: no verdict")
        if rows == "zones" and len(r[rows]) < 8: bad.append(f"{tag} {len(r[rows])} zones, 8 at least, covering the whole subject")
    def p8():
        if not s.get("glow"): bad.append("P8 glow: say what was measured, or waive it with a reason")
    def p9():
        e = s.get("export", {}); f = e.get("file"); f and os.path.isfile(at(f)) and open(at(f), "rb").read(4) == b"glTF" and bad.extend("P9 " + b for b in roblox.check(at(f), s, base)[0]); [file(e.get(k), "P9", k) for k in ("file", "render", "check")]
        if all(isinstance(e.get(k), str) and os.path.isfile(at(e[k])) for k in ("file", "render")) and os.path.getmtime(at(e["render"])) < os.path.getmtime(at(e["file"])): bad.append("P9 the render is older than the export: reopen it and render again")
        if isinstance(e.get("check"), str) and os.path.isfile(at(e["check"])) and isinstance(e.get("file"), str) and os.path.isfile(at(e["file"])):
            c = read(e["check"])
            if sha(at(e["file"])) not in (c.get("file_sha"), c.get("glb_sha256"), c.get("fbx_sha256")): bad.append("P9 the check was made on another file")
            for w in c.get("warnings", []):
                if not e.get("warnings", {}).get(w): bad.append(f'P9 warning "{w}": write in export.warnings why it is right, or fix it')
            left = [q for q in (excused(p, s.get("parts_ok", {})) for p in c.get("problems") or []) if q]
            if left: bad.append(f'P9 {left}')
    def p10():
        a = s.get("audit", {})
        for n in ("shapes", "relief") + (() if s.get("asked", {}).get("glow") == "none seen" else ("glow",)):
            if file(a.get(n), "P10", n + " audit") and os.path.getsize(at(a[n])) < 200: bad.append(f"P10 {n} audit: empty report")
    def p11():
        if not file(s.get("light_match"), "P11", "light compared with light_match.py"): return
        r = read(s["light_match"]); e = s.get("export", {}).get("render")
        if not isinstance(e, str) or not os.path.isfile(at(e)) or r["render_sha"] != sha(at(e)): bad.append("P11 light_match was not made from the render of the reopened export")
        if not r["ok"] and not (r["zones"] and all(z["verdict"].strip() for z in r["zones"])): bad.append("P11 the light differs: " + " ; ".join(r["why"]))
    def p12():
        e = s.get("edit", {}); file(e.get("scene"), "P12", "lit scene, scene.py save="); m = s.get("export", {}).get("file")
        if file(e.get("card"), "P12", "card to change the model") and isinstance(m, str) and os.path.isfile(at(m)):
            t = open(at(e["card"]), encoding="utf8").read()
            if sha(at(m))[:16] not in t: bad.append("P12 the card was written for another export")
            if "NOT FOUND" in t: bad.append("P12 the card has parts without a line in the build script")
    def p13():
        if not file(s.get("parts"), "P13", "model taken apart with parts.py"): return
        r = read(s["parts"]); m = s.get("export", {}).get("file"); ok = s.get("parts_ok", {})
        if isinstance(m, str) and os.path.isfile(at(m)) and r["file_sha"] != sha(at(m)): bad.append("P13 parts.py was run on another export")
        if (s.get("use") or {}).get("opens") and s.get("simple") is None: bad.append('P13 something opens: name in "simple" the parts of the inside that the picture does not show, they stay out of every board; [] when it shows them, or when the inside is only the bare walls')
        for b in r["problems"]:
            if not explained(b, ok): bad.append("P13 " + b)
    def p15():
        m = s.get("export", {}).get("file"); f = isinstance(m, str) and os.path.join(os.path.dirname(at(m)), "plain.png")
        if os.path.isfile(at("lift/take.npz")): return      # colours taken from the picture and divided by its light: lift/matter.png shows it, the atlas is no longer in the file
        if f and os.path.isfile(f) and (T := textures(at(m))):
            q = np.asarray(Image.open(f).convert("RGB"), float)
            if not any(t.shape == q.shape and np.abs(t - q).mean() <= 1 for t in T): bad.append("P15 the light is painted into the colours of the model: clean colours in the export, the light in the scene, round.py --layer")
    def p14():
        if not file(s.get("turn"), "P14", "model seen from every side with turn.py"): return
        r = read(s["turn"]); m = s.get("export", {}).get("file")
        if isinstance(m, str) and os.path.isfile(at(m)) and r["file_sha"] != sha(at(m)): bad.append("P14 turn.py was run on another export")
        if r["back_percent"] < 65 and not str(s.get("back_ok", "")).strip(): bad.append(f'P14 the back has {r["back_percent"]} % of the detail of the front: finish it, references/back.md')
        bad.extend(f'P14 {v["view"]}: no verdict' for v in r["views"] if not v["verdict"].strip())
        bad.extend("P14 " + l for l in thick.compare(r.get("depth", {}), s.get("depth"))[0] if "TOO" in l or "SHEET" in l or "no such" in l)
        for q, a in s.get("sides", {}).items():
            w = r.get("sides", {}).get(q)
            if a != "deduced" and w is None: bad.append(f"P14 {q}: a picture shows this side and it was not compared")
            elif w is not None and abs(w - 1) > .08: bad.append(f"P14 {q}: {w} as wide as the picture of this side")
    def p16():
        for n in small_things(s.get("inventory", [])):
            v = str(s.get("details", {}).get(n[0], "")).strip()
            if len(v) < 6: bad.append(f'P16 details "{n[0]}": look at it on small.png, write what you see')
        for q in s.get("said", []):
            if not q.get("points"): bad.append(f'P16 said "{q.get("words", "")[:60]}": cut it into points, one per thing asked, none left out')
            bad.extend(f'P16 "{p[0]}": no picture that shows it done' for p in q.get("points", []) if len(p) < 2 or not isinstance(p[1], str) or not os.path.isfile(at(p[1])))
    def p17():
        src = "".join(open(at(q), encoding="utf8", errors="ignore").read() for q in s.get("sources", []) if os.path.isfile(at(q)))
        if re.search(r"\btex\s*=\s*[\"']", src) and not os.path.isfile(at("lift/take.npz")): bad.append("P17 texture drawn by calculation: take it from the picture, lift.py")
    def p18():
        if not os.path.isfile(at("lift/take.npz")): return
        if not os.path.isfile(at("lift/grain.json")): bad.append("P18 fine detail not measured: lift.py all state.json grain"); return
        for m, v in read("lift/grain.json")["materials"].items():
            if v["share"] >= .05 and (v["strength"][0] < .6 or v["place"][0] < .5): bad.append(f'P18 {m}: {v["strength"][0]:.0%} of the fine grain of the picture is left, {v["place"][0]:.0%} at the same places (60 and 50 asked). Points of texture per pixel in lift/slim.log, then lift.py take')
    def p19():
        k = (s.get("studio") or {}).get("light"); T = s.get("studio_try") or {}; m = at((s.get("export") or {}).get("file") or "")
        for n in ("exact", "lamps") if k == "both" else (k,):
            if not file(T.get(n), "P19", f"shot of Studio measured by studio_check.py, {n} (no Studio or no agreement: waive it and say so)"): continue
            q = read(T[n])
            if os.path.isfile(m) and q["file_sha"] != sha(m): bad.append(f"P19 {n}: the shot shows another export")
            if not q["ok"] and len(str(q.get("why_kept", ""))) < 12: bad.append(f"P19 {n}: " + " ; ".join(q["why"] + q["look_at"]) + ". Correct and take the shot again, or say in why_kept what Roblox cannot do")
    steps = [p1, p2, p3, p4, p5, lambda: report("P6", "two_way", "differences", lambda d: f'{d["kind"]} {d["box"]}'), lambda: report("P7", "pairs", "zones", lambda d: d["zone"]), p8, p9, p10, p11, p12, p13, p14, p15, p16, p17, p18, p19]
    for i, f in enumerate(steps[:need], 1):
        if f"P{i}" in waived and i in (2, 5, 8, 11, 17, 18, 19) and waived[f"P{i}"].strip(): print(f'P{i} WAIVED, tell the person: {waived[f"P{i}"]}')
        else: f()
    for i in waived:
        if i not in ("P2", "P5", "P8", "P11", "P17", "P18", "P19"): bad.append(f"{i} cannot be waived")
    return bad

def test():
    ok = {"Strap_*: open": "nailed flat"}; o = "open or badly wound edges: "; assert explained("Strap_1: 12 open edges, hollow", ok) and not explained("Strap_1: touches nothing", ok) and not explained("Lid: 3 open edges", ok) and not explained("Strap_1: 12 open edges", {"Strap_*: open": ""})
    assert excused(o + "['Strap_1', 'Strap_2']", ok) is None and excused(o + "['Lid', 'Strap_2']", ok) == o + "['Lid']" and excused("no UV: ['Strap_1']", ok) == "no UV: ['Strap_1']"
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as d:
        w = lambda n, o: json.dump(o, open(f"{d}/{n}", "w")); part = dict(box=[0, 0, 5, 5], material="gold", relief="Sunk, dark wall", attached_to="body", seen=True, fine=[["line", [0, 0, 5, 1]], ["fold", [0, 3, 5, 5]]]); s = dict(known="unknown: made for this test", studio=dict(light="lamps", why="it walks in a map", shadows=["hat: dark band on the face"], watch="black boots: crushed"), studio_try=dict(lamps="v.json"), use=dict(works="a toy, arms and head turn", **{"for": "not said"}, moves=["p1"], opens={}), alone="cut out", content={q: "none seen" for q in roblox.CONTENT}, judge=dict(image="r.png", why="game capture"), camera="c.json", inventory=[dict(part, part=f"p{i}") for i in range(5)], asked={"eyes": "p0", "glow": "none seen", "ground shadow": "p1", "openings": "none seen"}, clay=["r.png"] * 4, sun="s.json", light="s.json", glow="ok", two_way="t.json", pairs="p.json", light_match="l.json", left_out=[], sides=dict(right="deduced", back="deduced", left="deduced"), depth=dict(p0=[.5, "chest"]), parts="q.json", turn="u.json", edit=dict(card="c.md", scene="f.md"), audit=dict(shapes="f.md", relief="f.md"), export=dict(file="m.glb", render="e.png", check="k.json"), said=[dict(words="hands", points=[["hands flat", "r.png"]])], route=dict(path="A", shape="facets", colour="flat", light="soft", hard=["eyes"]), behind={f"p{i}": "goes into the chest, closed" for i in range(3)}); s["details"] = {n: "same line, same place" for n, _ in small_things(s["inventory"])}
        open(d + "/f.md", "w").write("x" * 300)
        for f in ("m.glb", "e.png"): open(f"{d}/{f}", "wb").write(f.encode())
        Image.new("RGB", (60, 40)).save(d + "/r.png"); w("x.json", dict(ok=True)); w("y.json", dict(ok=False)); s["trace_on"] = "x.json"
        R = dict(render_sha=sha(d + "/e.png"), reference_sha=sha(d + "/r.png")); w("c.json", dict(holdout_max_px=1)); w("s.json", dict(shared=.7)); w("t.json", dict(R, differences=[dict(kind="k", box=[], verdict="fixed")])); w("p.json", dict(R, zones=[dict(zone="z", verdict="none seen")] * 8)); w("k.json", dict(file_sha=sha(d + "/m.glb"), problems=[]))
        w("u.json", dict(file_sha=sha(d + "/m.glb"), back_percent=80, depth=dict(p0=[.52, .5]), views=[dict(view="back", verdict="cape in pleats, star")]))
        w("q.json", dict(file_sha=sha(d + "/m.glb"), problems=["Halo: touches nothing, floating"])); s["parts_ok"] = {"Halo: touches": "floats in the picture"}
        w("l.json", dict(R, ok=True, zones=[], why=[])); open(d + "/c.md", "w").write("Mark: " + sha(d + "/m.glb")[:16])
        w("v.json", dict(ok=True, file_sha=sha(d + "/m.glb"))); go = lambda **k: (w("state.json", {**s, **k}), check(d + "/state.json", "final"))[1]; assert not go(), go()
        for k in (dict(judge={}), dict(trace_on=None), dict(trace_on="y.json"), dict(trace_on=dict(image="r.png")), dict(camera=None), dict(inventory=s["inventory"][:2]), dict(asked={}), dict(asked={**s["asked"], "eyes": "lamp"}), dict(clay=[]), dict(sun=None), dict(glow=""), dict(light_match=None), dict(parts=None), dict(turn=None), dict(parts_ok={}), dict(sides={}), dict(known=""), dict(known=dict(name="Robot", seen=[])), dict(sides=dict(s["sides"], back="r.png")), dict(route={}), dict(use=None), dict(use=dict(s["use"], opens={"p1": "seats"})), dict(use=dict(s["use"], opens=None)), dict(use=dict(s["use"], moves=[])), dict(front="left"), dict(behind={}), dict(studio={}), dict(studio=dict(s["studio"], shadows=[])), dict(studio=dict(s["studio"], light="nice")), dict(studio=dict(s["studio"], light="both")), dict(studio_try={}), dict(behind=dict(s["behind"], p1="ok")), dict(behind={f"p{i}": "goes into the chest" for i in (1, 2, 3)}), dict(depth={}), dict(depth=dict(p0=.5)), dict(depth=dict(p0=[.9, "fat"])), dict(left_out=None), dict(alone=""), dict(edit={}), dict(edit=dict(card="f.md", scene="f.md")), dict(inventory=[dict(p, source_fault="melted") for p in s["inventory"]]), dict(audit={}), dict(audit=dict(shapes="f.md", relief="no.md")), dict(asked={**s["asked"], "glow": "p2"}), dict(export={}), dict(waived={"P7": "no time"}), dict(inventory=[dict(p, relief="star") for p in s["inventory"]]), dict(inventory=[dict(p, fine=[]) for p in s["inventory"]]), dict(details={}), dict(content={}), dict(content=dict(s["content"], blood="a little")), dict(details={**s["details"], "p0: line": "ok"}), dict(said=[dict(words="hands", points=[])]), dict(said=[dict(words="x", points=[["hands", ""]])])): assert go(**k), k
        for q, shut in ((dict(ok=False, why=["dark tones 52, 35"], look_at=[]), True), (dict(ok=False, why=["dark"], look_at=[], why_kept="glass cannot do it in Roblox"), False), (dict(ok=True, file_sha="old"), True)): w("v.json", dict(dict(file_sha=sha(d + "/m.glb")), **q)); assert any("P19" in x for x in go()) == shut, q
        assert not go(studio_try={}, waived={"P19": "no Studio here"}); w("v.json", dict(ok=True, file_sha=sha(d + "/m.glb")))
        w("l.json", dict(R, ok=False, why=["dark"], zones=[dict(verdict="")])); assert go(); w("l.json", dict(R, ok=False, why=["dark"], zones=[dict(verdict="other character")])); assert not go()
        assert not go(sun=None, waived={"P5": "no ground"}); w("t.json", dict(R, render_sha="old", differences=[])); assert go(); w("t.json", dict(R, differences=[])); w("k.json", dict(glb_sha256=sha(d + "/m.glb"), warnings=["W"])); assert go() and not go(export=dict(s["export"], warnings={"W": "seen"})); w("k.json", dict(glb_sha256="old")); assert go(); w("c.json", dict(holdout_max_px=1, suspect="LIKELY CROPPED")); w("k.json", dict(file_sha=sha(d + "/m.glb"))); assert go(); w("c.json", dict(holdout_max_px=1)); assert not go(); w("t.json", dict(R, differences=[dict(kind="k", box=[], verdict="")])); assert go()
        w("state.json", {k: s[k] for k in ("judge", "content", "trace_on", "camera", "inventory", "asked", "left_out", "alone", "sides", "known", "depth", "route", "behind", "use", "studio")}); assert not check(d + "/state.json", "mesh") and check(d + "/state.json", "color")
        w("state.json", s); w("u.json", dict(file_sha=sha(d + "/m.glb"), back_percent=50, depth=dict(p0=[.52, .5]), views=[])); w("t.json", dict(R, differences=[])); assert any("P14" in b for b in go()) and not go(back_ok="flat sign on a wall"); w("u.json", dict(file_sha=sha(d + "/m.glb"), back_percent=80, views=[dict(view="back", verdict="")])); assert go()
        b = io.BytesIO(); Image.new("RGB", (8, 8), (90, 90, 90)).save(b, "PNG"); b = b.getvalue(); j = json.dumps(dict(images=[dict(bufferView=0)], bufferViews=[dict(byteLength=len(b))])).encode(); j += b" " * (-len(j) % 4); open(d + "/t.glb", "wb").write(b"glTF" + bytes(8) + len(j).to_bytes(4, "little") + b"JSON" + j + len(b).to_bytes(4, "little") + b"BIN\0" + b); assert textures(d + "/t.glb")[0].mean() == 90
        for c, bad in ((90, False), (120, True)): Image.new("RGB", (8, 8), (c,) * 3).save(d + "/plain.png"); assert any("P15" in x for x in go(export=dict(s["export"], file="t.glb"))) == bad
        os.makedirs(d + "/lift", exist_ok=True); open(d + "/lift/take.npz", "w").close(); assert not any("P15" in x for x in go(export=dict(s["export"], file="t.glb"))); os.remove(d + "/lift/take.npz")      # textured model with an atlas on the side
        os.remove(d + "/plain.png"); w("u.json", dict(file_sha=sha(d + "/m.glb"), back_percent=80, views=[dict(view="back", verdict="plain board, as the front")], depth=dict(p0=[.52, .5]))); assert not go()
        open(d + "/model.py", "w").write('oak=dict(tex="tex/oak")'); assert any("P17" in x for x in go(sources=["model.py"])) and not go(sources=["model.py"], waived={"P17": "cloth never seen"}); os.makedirs(d + "/lift", exist_ok=True); open(d + "/lift/take.npz", "w").close(); assert any("P18" in x for x in go(sources=["model.py"]))
        for a, b, shut in ((.74, .68, False), (.39, .37, True), (.95, .2, True)): w("lift/grain.json", dict(materials=dict(iron=dict(share=.4, strength=[a, 1, 1], place=[b, 1, 1]), pin=dict(share=.01, strength=[.1] * 3, place=[.1] * 3)))); assert any("P18" in x for x in go(sources=["model.py"])) == shut
    assert nameless([dict(part="wing"), dict(part="fin", object="Fin_L"), dict(part="logo", one_piece="painted")]) == ["wing"]; print("gate.py OK")

if __name__ == "__main__":
    if len(sys.argv) == 1: test(); sys.exit()
    if len(sys.argv) != 3 or sys.argv[2] not in ("mesh", "color", "final"): sys.exit("python gate.py state.json mesh|color|final")
    b = check(sys.argv[1], sys.argv[2])
    if sys.argv[2] == "mesh" and (z := nameless(json.load(open(sys.argv[1], encoding="utf8")).get("inventory", []))): print(f'NO OBJECT NAMED for {", ".join(z)}: "object": "Name" for what will be built apart, or "one_piece": "why" when it never moves alone (painted, moulded in one). Otherwise the first round refuses them, unless an object gets that very name')
    print("\n".join(b) or f"{sys.argv[2]}: PASSED"); sys.exit(2 if b else 0)
