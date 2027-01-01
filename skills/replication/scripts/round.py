"""One whole round in one command: render the exported file, measure everything, one short list, ONE sheet to look at. Replaces ten commands and ten pictures.
python round.py state.json --start picture.png      first command of all: starts the clock, copies the picture, says whether it must be enlarged, writes an empty state.json
python round.py state.json --deliver folder      after gate final: a ZIP to import (model, LIGHT.md, light pictures, MODIFY.md, boards), the scenes and the sources, in a new folder; private.py empties the paths of this computer in the .blend files, opens them again, looks inside every file, and one left refuses the delivery; refuses without the rig (rig.py), or "rig": "not wanted: their words" / "nothing moves: why"
python round.py state.json [--build] [--quick] [--light [--neutral [Key,Fill]]] [--layer] [--final] [--blender path] [--size 1500]
state.json (see gate.py) also holds: "scene":"scene.json", "source":"out/model.blend", "others":"others.png" (white: left out, optional), "shadow":"shadow.png" (ground shadow of the reference, optional), "skip":"Fx_" (prefix of the effects, optional), "subject" (title of the boards), "front" (see present.py), "sources":["model.py"]; and export.file.
--build: rebuilds first, in the same turn, with kit.py from the first of "sources", or with "build":["program","argument",...] when the project has its own.
Writes round/<n>/: render.png, mask.png, ids.png, sheet.png, turn.png (every side: the back is part of the model), summary.txt, and every report. sheet.png: the twelve worst zones, reference | render. Read summary.txt, look at sheet.png, fix the whole list, run again.
--quick: edges, colours and sheet only: the short loop. --light: also solves every light and writes scene.json, then renders again; needed after a change of lamp or of large shapes, not at each round. --neutral: only the strength of the lamps, for a subject of one strong colour (light.py), or of the named lamps alone; the scene of before is kept as scene_before_light.json.
--layer: once the model and the lamps are right, the rest of the light of the picture goes to out/light.npz, read by the scene only. The model keeps clean colours. Done again by itself after each --build once the layer exists, then exact.py gives every pixel its light: from there smooth.png, the render before that last pass, tells the truth about shapes and colours, and EDGES, TINT and the first SCORE are read on it. A model changed on purpose: --build --quick, then repaint.py, or the layer reads the picture where the new shape stands. Not for a photo nor shiny metal.
small.png: every "fine" thing of the inventory and the eight smallest parts, reference | render: the faults that a mean never shows and that the person sees first. Look at it at EVERY round.
--final adds the clay views, the lit scene, the check of the reopened file, the card, the pairs and the three boards for the person (out/1-compare.png, 3-sides.png, 2-parts.png, LIGHT.md); and writes all the paths in state.json. Then write the verdicts and run gate.py.
Three rounds, then it REFUSES to go on until the person has seen the work: --final, show, then --shown "their words" with the next round: they are kept in "said", you cut them into points, and the round repeats what has no proof yet. A car once took thirty rounds and four hours for gaps nobody saw at normal size.
Rounds are drawn with 32 samples, 2.5 times faster than 96 for a gap of 0.8 of 255; --final uses the number of scene.json.
Goes through calm.py by itself. Self-test: python round.py"""
import glob, hashlib, json, os, re, shutil, subprocess, sys, time
import numpy as np
from PIL import Image, ImageDraw
from gate import check, small_things
import roblox
LIMIT, GOAL = 3, 20      # rounds before showing, minutes aimed at
HERE = os.path.dirname(os.path.abspath(__file__))

def sheet(ref, ren, boxes, out, width=1500, cols=3):
    """boxes [(name, [x0, y0, x1, y1])]: pairs on one picture."""
    w = (width - 10 * (cols + 1)) // cols; h = w // 2; rows = -(-len(boxes) // cols); o = Image.new("RGB", (width, rows * (h + 26) + 6), "white"); D = ImageDraw.Draw(o)
    for i, (n, q) in enumerate(boxes):
        s = max(q[2] - q[0], q[3] - q[1], 24) * 1.15; cx, cy = (q[0] + q[2]) / 2, (q[1] + q[3]) / 2; c = [round(v) for v in (cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2)]; x, y = 10 + i % cols * (w + 10), 20 + i // cols * (h + 26); D.text((x, y - 13), f"{n[:34]} {c}", fill="black")
        for k, im in enumerate((ref, ren)): o.paste(im.crop(c).resize((w // 2 - 2, h), Image.LANCZOS), (x + k * (w // 2 + 2), y))
    o.save(out)

def focus(A, B, q, side=250):
    """The window of 250 px of a wide zone where the two pictures differ most: a pair must be seen at 4 times."""
    from scipy.ndimage import uniform_filter
    x0, y0, x1, y1 = q; w, h = min(side, x1 - x0), min(side, y1 - y0)
    if (w, h) == (x1 - x0, y1 - y0): return q
    m = uniform_filter(np.abs(A - B).max(-1)[y0:y1, x0:x1], (h, w), mode="constant")[h // 2:y1 - y0 - (h - 1) // 2, w // 2:x1 - x0 - (w - 1) // 2]; j, i = np.unravel_index(m.argmax(), m.shape); return [int(x0 + i), int(y0 + j), int(x0 + i + w), int(y0 + j + h)]
def worst(A, B, inv, off, ignore=None):
    """Zones by what the eye sees: soft difference inside, and pixels off."""
    from scipy import ndimage as N
    d = N.gaussian_filter(np.abs(A - B).max(-1), 1.5)
    if ignore is not None: d[ignore] = 0
    R = []
    for i in inv:
        x0, y0, x1, y1 = [int(max(v, 0)) for v in i["box"]]; c = d[y0:y1, x0:x1]
        if c.size: R.append((round(float(c.mean() + .5 * np.percentile(c, 95)) * (c.size / d.size) ** .25, 1), i["part"], [x0, y0, x1, y1]))
    keep, late = [], []      # large zones weigh more, the same place is shown once
    for r in sorted(R, reverse=True):
        q = r[2]; same = any(max(0, min(q[2], k[2]) - max(q[0], k[0])) * max(0, min(q[3], k[3]) - max(q[1], k[1])) > .6 * max((q[2] - q[0]) * (q[3] - q[1]), (k[2] - k[0]) * (k[3] - k[1])) for _, _, k in keep); (late if same else keep).append(r)
    return keep + late

def fine(A, B, q):
    """Fine contrast of the render over that of the picture in a box. Colours can match while a part goes flat or blurred: only this sees it."""
    from scipy.ndimage import gaussian_filter as g
    f = lambda I: (lambda L: (L - g(L, 2.5))[int(q[1]):int(q[3]), int(q[0]):int(q[2])].std())(np.asarray(I, float).mean(-1)); a = f(A)
    return round(float(f(B) / a), 2) if a > 3 else None      # nothing fine to compare in the picture

def score(A, B, inv, ignore=None):
    """Mean gap over the boxes of the subject, light blur: one number to compare a round with the one before."""
    from scipy.ndimage import gaussian_filter as g
    m = np.zeros(A.shape[:2], bool)
    for i in inv: x0, y0, x1, y1 = [int(max(v, 0)) for v in i["box"]]; m[y0:y1, x0:x1] = True
    if ignore is not None: m &= ~ignore
    return round(float(np.abs(g(A, (1, 1, 0)) - g(B, (1, 1, 0))).mean(-1)[m].mean()), 2) if m.any() else None

def clean(ref, mask, out, ignore=None):
    """The picture with everything outside the subject replaced by its nearest colour: a part one pixel too wide does not turn black. Pure white is lowered, face_paint.py does not read it."""
    from scipy import ndimage as N
    a = np.asarray(Image.open(ref).convert("RGB")); m = np.asarray(Image.open(mask).convert("RGBA").resize((a.shape[1], a.shape[0]), Image.BOX))[..., 3] > 250
    if ignore: m &= ~N.binary_dilation(np.asarray(Image.open(ignore).convert("L").resize((a.shape[1], a.shape[0]))) > 127)
    e = N.binary_erosion(m, iterations=2); e |= m & ~N.binary_dilation(e, np.ones((3, 3)), iterations=3); r, c = N.distance_transform_edt(~e, return_distances=False, return_indices=True); Image.fromarray(np.minimum(a[r, c], 252)).save(out)      # thin parts keep their own pixels

def unread(others, glow, out):
    """What the lamps must not be measured on: the things left out and the halo of a lit part."""
    if not os.path.exists(glow): return others
    g = Image.open(glow).convert("L"); m = np.asarray(g) > 127
    if others: m = m | (np.asarray(Image.open(others).convert("L").resize(g.size)) > 127)
    Image.fromarray(m).convert("L").save(out); return out

def carry(old, new, key):
    """Verdicts written on the very same pixels, or the very same export, stay."""
    if not old or not os.path.isfile(old) or os.path.abspath(old) == os.path.abspath(new): return 0
    a, b = [json.load(open(p, encoding="utf8")) for p in (old, new)]; h = "render_sha" if "render_sha" in b else "file_sha"
    if a.get(h) != b.get(h): return 0
    same = lambda q: json.dumps({k: v for k, v in q.items() if k != "verdict"}, sort_keys=True); V = {same(q): q["verdict"] for q in a[key]}; n = 0
    for q in b[key]:
        if V.get(same(q)): q["verdict"] = V[same(q)]; n += 1
    if a.get("rest"): b["rest"] = a["rest"]
    json.dump(b, open(new, "w", encoding="utf8"), indent=1, ensure_ascii=False); return n
CLAY = [f"clay/{v}.png" for v in ("reference", "right", "back", "top")]
def start(path, picture):
    """Folder ready and clock running. Never over an existing state.json: the clock would lie."""
    if os.path.exists(path): sys.exit(f"{path} exists already, the clock is running")
    home = os.path.dirname(os.path.abspath(path)); os.makedirs(home, exist_ok=True); ref = os.path.basename(picture)
    if not os.path.exists(os.path.join(home, ref)): shutil.copy(picture, os.path.join(home, ref))
    json.dump(dict(started=time.time(), judge=dict(image=ref, why=""), camera="camera.json", scene="scene.json", sources=["model.py"], sides=dict(right="", back="", left=""), depth={}, asked={}, route=dict(path="", shape="", colour="", light="", hard=[]), known="", behind={}, use=dict(works="", **{"for": "not said"}, moves=[], opens=None), studio=dict(light="", why="", shadows=[], watch=""), content={k: "" for k in roblox.CONTENT}, left_out=[], inventory=[], export=dict(file="out/model.glb"), source="out/model.blend"), open(path, "w", encoding="utf8"), indent=1)
    if not os.path.exists(os.path.join(home, "scene.json")): json.dump(scene_of(picture), open(os.path.join(home, "scene.json"), "w"), indent=1)
    print("BEFORE THE FIRST MESH, look on the whole picture for: " + " | ".join(f"{k}: {v}" for k, v in roblox.CONTENT.items()) + ". Something seen: warn the person and ask. Nothing: write \"none seen\" in content")
    print(f"clock started, {GOAL} minutes aimed at, {LIMIT} rounds before showing"); sys.stdout.flush(); subprocess.run([sys.executable, os.path.join(HERE, "route.py"), os.path.join(home, ref), home]); return subprocess.run([sys.executable, os.path.join(HERE, "upscale.py"), os.path.join(home, ref), "--judge"]).returncode

def stale(glb, sources):
    """True when the model was built before its sources or before the last pictures of lift.py: --final once showed yesterday's texture."""
    if not os.path.isfile(glb): return True
    return any(os.path.getmtime(f) > os.path.getmtime(glb) + 1 for f in [*sources, *glob.glob("lift/tex/*.png")] if os.path.isfile(f))

def scene_of(picture):
    """A first scene.json that renders at once: even light, the colour behind the subject; when it is not plain (gradient, vignette, blurred room), --layer reads the rest of it in the picture (setting_gain). Lamps, sun and floor are added to it, see the top of scene.py."""
    import numpy as np
    a = np.asarray(Image.open(picture).convert("RGB"), float); m = max(2, min(a.shape[:2]) // 40); e = np.concatenate([q.reshape(-1, 3) for q in (a[:m], a[-m:], a[:, :m], a[:, -m:])]); v = np.median(e, 0) / 255; plain = np.abs(e - v * 255).max(1); lin = np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4)
    return dict(sun=None, sky=[1, 1, 1], sky_strength=.6, floor=None, paper=[round(float(x), 3) for x in lin], **({} if np.quantile(plain, .8) < 12 else {"setting_gain": "setting_gain.npy"}), view=dict(transform="Standard", look="None", exposure=0, gamma=1), lights=[])

def worse(before, W):
    """Zones that lost since the round before. A lamp lowered for the mouth of a megaphone turned its rim blue, 11.8 to 15.5, and only the total was read."""
    if not os.path.isfile(before): return ""
    l = next((l for l in open(before, encoding="utf8") if l.startswith("WORST ZONES ")), "")[12:]; old = {m[1]: float(m[2]) for q in l.split(", ") if (m := re.match(r"(.+) ([\d.]+)\s*$", q))}; R = [f"{p} {old[p]} -> {v}" for v, p, _ in W if p in old and float(v) > old[p] * 1.12 + .3]
    return "LOST SINCE THE ROUND BEFORE: " + ", ".join(R) if R else ""

def todo(s, home):
    """What the person asked and that no picture proves yet."""
    return [f'ASKED, NOT CUT INTO POINTS: "{q["words"]}"' for q in s.get("said", []) if not q.get("points")] + [f"ASKED, NOT PROVED: {p[0]}" for q in s.get("said", []) for p in q.get("points", []) if len(p) < 2 or not p[1] or not os.path.isfile(os.path.join(home, p[1]))]
def clock(s, done):
    """done: numbers of the finished rounds. Returns the line to print and whether another round is refused."""
    n = sum(k > s.get("shown", {}).get("round", 0) for k in done); m = f"{(time.time() - s['started']) / 60:.0f} min of {GOAL}, " if s.get("started") else ""
    return f"CLOCK {m}{n} rounds of {LIMIT} since the person last looked", n >= LIMIT

def blender(given=None): return given or shutil.which("blender") or next(iter(sorted(glob.glob("C:/Program Files/Blender Foundation/*/blender.exe") + glob.glob("/Applications/Blender.app/Contents/MacOS/Blender"), reverse=True)), None) or sys.exit("Blender not found: --blender path")
def wipe(to, exe=None):
    """private.py inside Blender: empties the private paths of the .blend files, opens them again, looks in every file. Returns the lines to print and what is still wrong."""
    r = subprocess.run([sys.executable, os.path.join(HERE, "calm.py"), "--max", "600", "--", blender(exe), "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.join(HERE, "private.py"), "--", to], capture_output=True, text=True, errors="replace"); L = [l for l in r.stdout.splitlines() if l.startswith(("REOPENED", "PRIVATE", " - "))]; return "\n".join(L), "" if r.returncode == 0 and L and L[-1].startswith("PRIVATE nothing") else "\n".join(L or (r.stdout + r.stderr).splitlines()[-6:])
def deliver(path, to, wipe=wipe):
    """Copies, never moves; refuses a folder that already holds something, and takes its own copies back when one of them holds a path of this computer."""
    home = os.path.dirname(os.path.abspath(path)); s = json.load(open(path, encoding="utf8")); to = os.path.abspath(to)
    if os.path.isdir(to) and os.listdir(to): return f"{to} is not empty: give a new folder"
    out = os.path.join(home, os.path.dirname(s["export"]["file"])); names = ("1-compare.png", "3-sides.png", "2-parts.png", "LIGHT.md", "MODIFY.md", "render.png", "model.blend", "scene.blend", os.path.basename(s["export"]["file"])); lost = [n for n in names if not os.path.isfile(os.path.join(out, n))]
    if lost: return "run --final first, missing: " + ", ".join(lost)
    rig = ("4-rig.png", "rig.mp4", "rigged.glb", "Rig.luau", "RIG.md"); no = str(s.get("rig", "")); no = no if no.startswith(("not wanted:", "nothing moves:")) and len(no) > 25 else ""
    if not no:
        f = os.path.join(out, "rig", "rig.json"); lost = [n for n in rig if not os.path.isfile(os.path.join(out, n))]
        if lost or not os.path.isfile(f): return "the rig is missing: " + ", ".join(lost or ["rig/rig.json"]) + '. references/rig.md, or "rig": "not wanted: their words" in state.json'
        r = json.load(open(f, encoding="utf8")); rig += ("parts.glb",) if r.get("rigid") else ()      # nothing bends: solid parts too
        if r.get("rigid") and not os.path.isfile(os.path.join(out, "parts.glb")): return "the rig is missing: parts.glb, rig.py again"
        h = hashlib.sha256(open(os.path.join(home, s["export"]["file"]), "rb").read()).hexdigest()
        if r["sha"] != h: return "the rig was made on another export: rig.py again"
        if r["problems"]: return "the rig has problems: " + " ; ".join(r["problems"][:4])
    src = os.path.join(to, "sources"); os.makedirs(src); [shutil.copy(os.path.join(out, n), to) for n in names + (() if no else rig)]
    for n in dict.fromkeys([os.path.basename(path), s["camera"], s["scene"], s["judge"]["image"], *s.get("sources", []), "setting_gain.npy", "rig.json"]): os.path.isfile(os.path.join(home, n)) and shutil.copy(os.path.join(home, n), src)
    for d in ("tex", "lift/tex"): os.path.isdir(os.path.join(home, d)) and shutil.copytree(os.path.join(home, d), os.path.join(src, d))
    for f in ("lift/mesh.npz", "lift/light.npz", "lift/exact.npz", "lift/matter.png", "lift/sheen.json", "lift/seen.json"): os.path.isfile(os.path.join(home, f)) and shutil.copy(os.path.join(home, f), os.path.join(src, "lift"))
    os.path.isdir(os.path.join(out, "light")) and shutil.copytree(os.path.join(out, "light"), os.path.join(to, "light"))
    import zipfile; f = os.path.join(to, re.sub(r"\W+", "_", s.get("subject", "model")).strip("_") + ".zip"); glb = os.path.basename(s["export"]["file"])
    with zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED) as z:      # what the person puts in their game, nothing else
        for n in (glb, "LIGHT.md", "MODIFY.md", "1-compare.png", "3-sides.png", "2-parts.png", *(() if no else rig)): z.write(os.path.join(to, n), n)
        for n in sorted(os.listdir(os.path.join(to, "light"))) if os.path.isdir(os.path.join(to, "light")) else (): z.write(os.path.join(to, "light", n), "light/" + n)
    note, bad = wipe(to)
    if bad: shutil.rmtree(to); return f"NOT DELIVERED, a file holds a path or the name of the user of this computer:\n{bad}\nWrite the paths relative in the file it comes from, --final again if out/ holds it, then --deliver"
    return f"DELIVERED {to}, no private path\n{note}\nSEND in this order, each one looked at first: 1-compare.png, 2-parts.png, 3-sides.png{'' if no else ', 4-rig.png, rig.mp4'}. Then {os.path.basename(f)}, last and alone"

def main(a):
    if "--deliver" in a and (left := check(a[0], "final")): sys.exit("NOT DELIVERED, gate final is closed:\n" + "\n".join(left[:12]))
    if "--deliver" in a: r = deliver(a[0], a[a.index("--deliver") + 1], lambda to: wipe(to, a[a.index("--blender") + 1] if "--blender" in a else None)); print(r); sys.exit(not r.startswith("DELIVERED"))
    if "--start" in a: sys.exit(start(a[0], a[a.index("--start") + 1]))
    if not os.environ.pop("ROUND_ASKED", None):      # refused before waiting for a turn, not after; and behind calm.py too, which used to skip it
        s = json.load(open(a[0], encoding="utf8")); done = [int(os.path.basename(os.path.dirname(f))) for f in glob.glob(os.path.join(os.path.dirname(os.path.abspath(a[0])), "round", "*", "summary.txt"))]
        if "--shown" in a: s["shown"] = dict(round=max(done, default=0), words=a[a.index("--shown") + 1]); s.setdefault("said", []).append(dict(words=s["shown"]["words"], points=[])); json.dump(s, open(a[0], "w", encoding="utf8"), indent=1, ensure_ascii=False)
        line, stop = clock(s, done); print(line, flush=True); last = sum(k > s.get("shown", {}).get("round", 0) and "\nFINAL" in open(os.path.join(os.path.dirname(os.path.abspath(a[0])), "round", str(k), "summary.txt"), encoding="utf8").read() for k in done)
        if "--final" in a and last >= 3: sys.exit('STOP. Three --final already: they are made to show the work, not to go on with it. Show, wait, then --shown "their words". Nobody can answer now? gate final, --deliver, and the message lists what still differs with its place and its cause. A correction made since then stays beside, named and not built. Never write words nobody said')
        if "--final" in a and not str(s.get("subject") or "").strip(): sys.exit('STOP. "subject" is empty in state.json: it is the title of the boards and the name of the ZIP. Write what it is, in two or three words, in the language of the person')
        print("\n".join(todo(s, os.path.dirname(os.path.abspath(a[0])))), flush=True)
        if stop and "--final" not in a and not ("--layer" in a and "--build" not in a): sys.exit('STOP. Run --final, show the picture beside the render, name what still differs, wait for the answer. Then: --shown "their words"')
    if not os.environ.get("CALM_TURN"):
        if "--build" in a:      # what is asked now is what gets built, even when the person goes on writing while it waits
            home = os.path.dirname(os.path.abspath(a[0])); t = os.path.join(home, ".turn", str(os.getpid())); os.makedirs(t); [shutil.copy(p, t) for p in glob.glob(os.path.join(home, "*.py"))]; os.environ["ROUND_TURN"] = t
        os.environ["ROUND_ASKED"] = "1"
        code = (subprocess.run([sys.executable, os.path.join(HERE, "calm.py"), "--max", "1500", "--", sys.executable, os.path.abspath(__file__), *a]).returncode); shutil.rmtree(os.environ.get("ROUND_TURN", "?"), ignore_errors=True); sys.exit(code)
    t0 = time.time(); opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d; path = os.path.abspath(a[0]); os.chdir(os.path.dirname(path)); s = json.load(open(path, encoding="utf8")); final = "--final" in a; exe = blender(opt("--blender"))
    n = 1 + max([int(os.path.basename(d)) for d in glob.glob("round/*") if os.path.basename(d).isdigit() and os.listdir(d)], default=0); d = f"round/{n}"; os.makedirs(d, exist_ok=True);      # an empty one: its build failed
    os.makedirs("out", exist_ok=True); out = []; ref, glb, skip = s["judge"]["image"], s["export"]["file"], s.get("skip"); say = lambda t: (print(t, flush=True), out.append(t))
    def tail(r, k=6, only=()): L = [l for l in (r.stdout + r.stderr).splitlines() if l.strip() and (not only or any(w in l for w in only))]; return "\n".join(L[-k:])
    spent = {}
    def B(script, *x, file=None):
        t = time.time(); r = subprocess.run([exe, "-b", *([file] if file else ["--factory-startup"]), "--python-exit-code", "1", "-P", os.path.join(HERE, script), "--", *x], capture_output=True, text=True, errors="replace"); spent[script[:-3]] = spent.get(script[:-3], 0) + time.time() - t
        if r.returncode not in (0, 2) or "Traceback" in r.stdout + r.stderr: print(tail(r, 12)); sys.exit(f"{script} failed")
        return r
    P = lambda script, *x: subprocess.Popen([sys.executable, os.path.join(HERE, script), *x], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
    own = s.get("build"); own = [own] if isinstance(own, str) else own; make = own or [exe, "-b", "--factory-startup", "--python-exit-code", "1", "-P", os.path.join(HERE, "kit.py"), "--", "build", os.path.join(os.environ.get("ROUND_TURN", "."), s.get("sources", ["model.py"])[0]), os.path.dirname(glb) or "."]
    if "--build" in a or stale(glb, s.get("sources", [])):
        if "--build" not in a: print("REBUILT: the model was older than its sources or its texture")
        if not own and os.path.isfile(m_ := make[-2]): q = subprocess.run([sys.executable, os.path.join(HERE, "texture.py"), "auto", m_], capture_output=True, text=True, errors="replace"); q.returncode and print(tail(q, 4))      # a material whose sheet is not drawn yet stopped the first build
        r = subprocess.run(make, capture_output=True, text=True, errors="replace"); print(tail(r, 14, ("BUILT", "COST", "GAP", "OPEN", "rror", "INSIDE", "LIFT", "ATLAS", "RECOLOUR")), flush=True)
        if r.returncode: print(tail(r, 12)); sys.exit("the build failed")
    quick = "--quick" in a and not final; grey = not quick and not final and not s.get("clay"); low = [] if final else ["samples=32"]; heavy, note, _ = roblox.check(glb, s, "."); say("ROBLOX " + "\n - ".join([note[-1], *heavy]))
    if "--light" in a:
        B("scene.py", glb, s["camera"], s["scene"], f"{d}/before.png", f"save={d}/lit.blend", "samples=32"); B("light.py", f"{d}/passes.npz", file=f"{d}/lit.blend"); out_ = unread(s.get("others"), f"{d}/before_glow.png", f"{d}/unread.png"); shutil.copy(s["scene"], "scene_before_light.json"); r = subprocess.run([sys.executable, os.path.join(HERE, "light.py"), f"{d}/passes.npz", s["judge"]["image"], f"{d}/light.json", *(["--neutral", *([opt("--neutral")] if a[-1] != "--neutral" and not opt("--neutral").startswith("--") else [])] if "--neutral" in a else []), *(["--ignore", out_] if out_ else []), "--apply", s["scene"]], capture_output=True, text=True, errors="replace"); s["light"] = f"{d}/light.json"; z = json.load(open(path, encoding="utf8")); z["light"] = s["light"]; json.dump(z, open(path, "w", encoding="utf8"), indent=1, ensure_ascii=False); say("LIGHT SOLVED " + (json.dumps(json.load(open(s["light"]))["gains"]) if r.returncode == 0 else tail(r)) + "".join("\n" + l for l in r.stdout.splitlines() if l.startswith("COLOURED")))
    z = json.load(open(s["scene"], encoding="utf8"))
    if not str(z.get("light_layer")).startswith("lift/") and ("--layer" in a or z.get("light_layer") and "--build" in a and not quick):      # that of lift.py is made by lift.py
        f = os.path.join(os.path.dirname(glb), "light.npz"); q = dict(np.load(f)) if os.path.exists(f) else None; q and np.savez_compressed(f, **{**{k: v for k, v in q.items() if k != "shine"}, "layer": q["start"]}); z["light_layer"] = os.path.relpath(f, os.path.dirname(os.path.abspath(s["scene"]))).replace("\\", "/"); json.dump(z, open(s["scene"], "w", encoding="utf8"), indent=1)
        if 1:
            B("scene.py", glb, s["camera"], s["scene"], f"{d}/bare.png", f"mask={d}/bare_mask.png", "samples=32", *([f"hide={skip}"] if skip else [])); skip and B("scene.py", glb, s["camera"], s["scene"], f"{d}/lit.png", "samples=32"); clean(ref, f"{d}/bare_mask.png", f"{d}/ref_light.png", s.get("others"))
            r = B("face_paint.py", s["camera"], f"{d}/ref_light.png", f"{d}/bare.png", f"{d}/lit.png" if skip else f"{d}/bare.png", s.get("atlas", "atlas"), f, f"glb={glb}", *([f"ignore={s['others']}"] if s.get("others") else []), *([skip] if skip else []), file=s["source"])
        say("LIGHT LAYER " + tail(r, 4, ("PAINTED", "TOO DARK")))
        if z.get("setting_gain") and not z.get("floor") and not s.get("shadow"):      # nothing but a background: its soft tones, read in the picture. With a floor, light_match.py --gain after shadow.py
            f_ = os.path.join(os.path.dirname(os.path.abspath(s["scene"])), z["setting_gain"]); os.path.isfile(f_) and os.remove(f_); B("scene.py", glb, s["camera"], s["scene"], f"{d}/flat.png", f"mask={d}/flat_mask.png", "samples=16"); P("light_match.py", ref, f"{d}/flat.png", f"{d}/flat_mask.png", f"{d}/flat_match.png", "--gain", f_, *(["--ignore", s["others"]] if s.get("others") else [])).communicate(); say("BACKGROUND " + ("read in the picture" if os.path.isfile(f_) else "not read: light_match.py --gain by hand"))
    smooth = None; f = z.get("light_layer") and os.path.join(os.path.dirname(os.path.abspath(s["scene"])), z["light_layer"])
    if f and not quick and os.path.exists(f) and not s.get("light_done"):      # then every pixel, exact.py. smooth.png: the render before it, where a wrong shape still shows
        home_ = os.path.dirname(f); lifted = os.path.basename(home_) == "lift"; to = os.path.join(home_, "exact.npz") if lifted else f; name = lambda p: os.path.relpath(p, os.path.dirname(os.path.abspath(s["scene"]))).replace("\\", "/")
        def use(p): z["light_layer"] = name(p); json.dump(z, open(s["scene"], "w", encoding="utf8"), indent=1)
        lifted and use(os.path.join(home_, "light.npz")); was = os.path.join(home_, "light.npz") if lifted else f; W_ = Image.open(ref).size[0]; k = 1 if z.get("engine") == "CYCLES" or W_ > 1400 else 2
        for i in range(2 if z.get("engine") == "CYCLES" else 1):
            q = f"{d}/smooth.png" if i == 0 else f"{d}/again.png"; B("scene.py", glb, s["camera"], s["scene"], q, f"times={k}", "samples=32"); t = time.time(); r = subprocess.run([sys.executable, os.path.join(HERE, "exact.py"), glb, s["camera"], ref, q, was, f"out={to}", f"halo={q[:-4]}_glow.npz", *([f"ignore={s['others']}"] if s.get("others") else [])], capture_output=True, text=True, errors="replace"); spent["exact"] = spent.get("exact", 0) + time.time() - t
            if r.returncode: print(tail(r, 8)); sys.exit("exact.py failed")
            i == 0 and say("PIXEL LIGHT " + tail(r, 12)); was = to; use(to)
        smooth = f"{d}/smooth.png"; k > 1 and Image.open(smooth).convert("RGB").resize(Image.open(ref).size, Image.BOX).save(smooth)
    B("scene.py", glb, s["camera"], s["scene"], f"{d}/render.png", f"mask={d}/mask.png", f"ids={d}/ids.png", *low, *(["save=out/scene.blend", "clay=clay", "show=out/show", *([f"front={json.dumps(s['front'])}"] if s.get("front") else []), "pieces=out/pieces", f"groups={path}"] if final else ["clay=clay"] if grey else [])); turn = ""
    if grey: z = json.load(open(path, encoding="utf8")); s["clay"] = z["clay"] = CLAY; json.dump(z, open(path, "w", encoding="utf8"), indent=1, ensure_ascii=False); say("CLAY four grey views in clay/, LOOK at them before any colour: joints, thickness, back")
    r = None if quick else B("parts.py", glb, f"{d}/parts.json", f"state={path}", *([f"skip={skip}"] if skip else [])); parts = [l for l in (r.stdout if r else "").splitlines() if l.startswith(("PARTS", " - "))]
    if not quick: B("turn.py", glb, f"{d}/turn", f"camera={s['camera']}", *([f"skip={skip}"] if skip else [])); turn = P("turn.py", f"{d}/turn", f"{d}/turn.png", "--glb", glb, "--state", path).communicate()[0]
    if final: shutil.rmtree("out/light", ignore_errors=True)      # a part taken away since would be delivered with the others
    if final: grey_ = P("roblox_light.py", glb, s["camera"], s["scene"], ref, "out/light", f"skip={skip or 'Fx_'}", *([f"ignore={s['others']}"] if s.get("others") else [])); parts += P("explode.py", "out/pieces", "out/2-parts.png", "--state", path).communicate()[0].splitlines()[-1:]; parts += P("present.py", path, "out/show", f"{d}/render.png", "out").communicate()[0].splitlines()[-1:]; parts += grey_.communicate()[0].splitlines()[-1:]; parts += P("roblox.py", path).communicate()[0].splitlines()[-1:]
    if final: B("rig_check.py", glb, s["source"], f"{d}/check.json", *([skip] if skip else []))
    before = f"round/{n - 1}/render.png"; ign = s.get("others"); J = dict(edges=P("edges.py", ref, smooth or f"{d}/render.png", f"{d}/ids.png", f"{d}/edges.json"), light=P("light_match.py", ref, f"{d}/render.png", f"{d}/mask.png", f"{d}/light_match.png", *(["--ignore", ign] if ign else []), *(["--shadow", s["shadow"]] if s.get("shadow") else [])), two=None if quick else P("two_way.py", ref, f"{d}/render.png", f"{d}/mask.png", f"{d}/two_way", "--parts", path, *(["--previous", before] if os.path.exists(before) else [])))
    J = {k: p for k, p in J.items() if p}
    if own is None or s.get("sources"): J["tint"] = P("tint.py", s.get("sources", ["model.py"])[0], ref, smooth or f"{d}/render.png", f"{d}/ids.png", *(["--ignore", ign] if ign else []))
    T = {k: p.communicate()[0] for k, p in J.items()}; A, C = [Image.open(p).convert("RGB") for p in (ref, f"{d}/render.png")]; inv = [i for i in s["inventory"] if len(i.get("box") or []) == 4 and i.get("seen")]; W = worst(np.asarray(A, float), np.asarray(C.resize(A.size), float), inv, {}, np.asarray(Image.open(ign).convert("L").resize(A.size)) > 127 if ign else None); sheet(A, C, [(f"{v} {p}", q) for v, p, q in W[:12]], f"{d}/sheet.png", int(opt("--size", 1500))); Z = [(p, [max(0, min(v, m)) for v, m in zip(q, (*A.size, *A.size))]) for p, q in small_things(s["inventory"])]; Z and sheet(A, C, Z, f"{d}/small.png", 1900, 4)
    say(f"ROUND {n}, {time.time() - t0:.0f} s (" + ", ".join(f"{k} {v:.0f}" for k, v in sorted(spent.items(), key=lambda q: -q[1])) + ")"); q_ = T["edges"].splitlines(); say("EDGES " + "\n".join([l for l in q_ if not l.startswith("OUTLINE")][:9] + [l for l in q_ if l.startswith("OUTLINE")][:6])); say("LIGHT " + "\n".join(T["light"].splitlines()[:7])); say("\n".join(T.get("tint", "").splitlines()[:12])); quick or say("TWO WAY " + "\n".join(T["two"].splitlines()[:6])); say("\n".join(parts[-1:] + parts[:12] if final else parts[:12])); turn and say("\n".join(l for l in turn.splitlines() if l.startswith(("BACK", "SIDE", "LOOK")) or "TOO" in l or "SHEET" in l or "no such" in l)); final and say("CHECK " + ("\n".join(json.load(open(f"{d}/check.json"))["problems"]) or "file reopened, nothing wrong")); say("WORST ZONES " + ", ".join(f"{p} {v}" for v, p, _ in W[:12])); fl = sorted((v, i["part"]) for i in inv if min(i["box"][2] - i["box"][0], i["box"][3] - i["box"][1]) >= 14 and (v := fine(A, C.resize(A.size), i["box"])) is not None and v < .85)
    (up_ := worse(f"round/{n - 1}/summary.txt", W)) and say(up_)
    say("FLAT OR BLURRED, fine contrast against the picture (1 = same): " + (", ".join(f"{p} {v}" for v, p in fl[:8]) or "none")); sc = score(np.asarray(A, float), np.asarray(C.resize(A.size), float), inv, np.asarray(Image.open(ign).convert("L").resize(A.size)) > 127 if ign else None); seen_, sc = sc, score(np.asarray(A, float), np.asarray(Image.open(smooth).convert("RGB"), float), inv, np.asarray(Image.open(ign).convert("L").resize(A.size)) > 127 if ign else None) if smooth else sc
    L = [float(l.split()[1].rstrip(",")) for k in range(n - 1, 0, -1) if os.path.isfile(f"round/{k}/summary.txt") for l in open(f"round/{k}/summary.txt", encoding="utf8") if l.startswith("SCORE ") and l.split()[1] != "None"][:1]
    e_ = [l for k in range(n - 1, 0, -1) if os.path.isfile(f"round/{k}/summary.txt") for l in open(f"round/{k}/summary.txt", encoding="utf8") if l.startswith("SCORE ")][:1]; e_ = re.search(r"([\d.]+) with the pixel light", e_[0]) if e_ else None; won = bool(smooth and e_ and seen_ is not None and seen_ < float(e_[1]) * .97); far_ = np.abs(np.asarray(A, float) - np.asarray(C.resize(A.size), float)).max(-1) > 40; far_[np.asarray(Image.open(ign).convert("L").resize(A.size)) > 127 if ign else np.zeros(far_.shape, bool)] = 0; say(f"ON THE RENDER ITSELF {int(far_.sum())} pixels more than 40 off")
    say(f"SCORE {sc}" + (f" for shapes and colours, {seen_} with the pixel light, what the eye sees" if smooth else "") + (f", was {L[0]}" + (": NOTHING GAINED, change the method for the worst zone or show the work, do not polish" if sc is not None and sc > L[0] * .97 and not won else "") if L else "")); say(f"LOOK AT {d}/sheet.png AND {d}/small.png"); final and say("FINAL")
    open(f"{d}/summary.txt", "w", encoding="utf8").write("\n".join(out))
    if final:
        z = {p: focus(np.asarray(A, float), np.asarray(C.resize(A.size), float), [q[0], q[1], min(q[2], A.width), min(q[3], A.height)]) for _, p, q in W[:16]}; json.dump(z, open(f"{d}/zones.json", "w")); print(P("pairs.py", ref, f"{d}/render.png", f"{d}/zones.json", f"{d}/pairs").communicate()[0][-300:]); shutil.copy(f"{d}/turn.png", "out/turn.png"); shutil.copy(f"{d}/render.png", "out/render.png")
        q = P("edit_card.py", glb, "out/MODIFY.md", "--build", " ".join(f'"{v}"' if " " in v else v for v in (own or ["python", "<skill folder>/scripts/round.py", "state.json", "--build", "--quick"])), "--source", *s.get("sources", []), "--scene", "out/scene.blend"); print(q.communicate()[0][-300:])
        for k, f, z in (("two_way", "two_way/report.json", "differences"), ("pairs", "pairs/pairs.json", "zones"), ("light_match", "light_match.json", "zones"), ("turn", "turn.json", "views")): n and carry(s.get(k), f"{d}/{f}", z)
        s["details"] = {p: s.get("details", {}).get(p, "") for p, _ in Z}; s.update(clay=CLAY, two_way=f"{d}/two_way/report.json", pairs=f"{d}/pairs/pairs.json", light_match=f"{d}/light_match.json", parts=f"{d}/parts.json", turn=f"{d}/turn.json", edit=dict(card="out/MODIFY.md", scene="out/scene.blend")); s["export"].update(render=f"{d}/render.png", check=f"{d}/check.json"); json.dump(s, open(path, "w", encoding="utf8"), indent=1, ensure_ascii=False); print("state.json updated: write the verdicts in the reports, then gate.py state.json final")

def test():
    from tempfile import TemporaryDirectory
    a = np.full((80, 120, 3), 90.); b = a.copy(); b[20:40, 60:90] = 160; inv = [dict(part="arm", box=[0, 0, 50, 70]), dict(part="eye", box=[58, 18, 92, 42])]; W = worst(a, b, inv, {}); assert W[0][1] == "eye" and W[1][0] < 1, W; m = np.zeros((80, 120), bool); m[10:50, 50:100] = True; assert worst(a, b, inv, {}, m)[0][0] < 9
    with TemporaryDirectory() as d: open(d + "/s.txt", "w").write("WORST ZONES rim 11.8, grip L 2.2, horn 4.0\n"); w_ = worse(d + "/s.txt", [("15.5", "rim", 0), ("2.3", "grip L", 0), ("3.0", "horn", 0)]); assert "rim 11.8 -> 15.5" in w_ and "grip" not in w_ and "horn" not in w_ and not worse(d + "/none", []), w_
    with TemporaryDirectory() as d: sheet(*[Image.fromarray(v.astype("u1")) for v in (a, b)], [(p, q) for _, p, q in W], d + "/s.png"); assert Image.open(d + "/s.png").width == 1500
    with TemporaryDirectory() as d:
        for f, h, v in (("a", 1, "seen"), ("b", 1, ""), ("c", 2, "")): json.dump(dict(render_sha=h, zones=[dict(zone="x", verdict=v)]), open(f"{d}/{f}.json", "w"))
        assert carry(d + "/a.json", d + "/b.json", "zones") == 1 and json.load(open(d + "/b.json"))["zones"][0]["verdict"] == "seen" and carry(d + "/a.json", d + "/c.json", "zones") == 0
    t = np.zeros((60, 60, 3)); t[:, ::4] = 200; from scipy.ndimage import gaussian_filter as g; q = [5, 5, 55, 55]; assert fine(t, t, q) == 1 and fine(t, g(t, (0, 2, 0)), q) < .5 and .9 < fine(t, np.roll(t, 1, 1), q) < 1.1 and fine(t * 0, t, q) is None and score(t, t, [dict(box=q)]) == 0
    with TemporaryDirectory() as d:
        m, q = d + "/m.glb", d + "/model.py"; assert stale(m, [q]); open(m, "w").close(); open(q, "w").close(); os.utime(m, (100, 100)); os.utime(q, (50, 50)); assert not stale(m, [q]); os.utime(q, (200, 200)); assert stale(m, [q])
    with TemporaryDirectory() as d:      # what stands behind never enters the light
        v = np.zeros((60, 60, 3), "u1"); v[10:50, 10:40] = 255, 90, 90; v[10:50, 50:53] = 9, 200, 9; k = np.zeros((60, 60, 4), "u1"); k[10:50, 10:41, 3] = 255; k[10:50, 50:53, 3] = 255; Image.fromarray(v).save(d + "/r.png"); Image.fromarray(k).save(d + "/m.png"); clean(d + "/r.png", d + "/m.png", d + "/o.png"); o = np.asarray(Image.open(d + "/o.png")); assert o[30, 40].tolist() == [252, 90, 90] and o[30, 51].tolist() == [9, 200, 9] and o.max(-1).min() > 100, o[30]
    a = np.zeros((600, 900, 3)); b = a.copy(); b[400:420, 700:730] = 99; q = focus(a, b, [10, 10, 890, 590]); assert q[2] - q[0] == q[3] - q[1] == 250 and q[0] <= 700 and q[2] >= 730 and q[1] <= 400 and q[3] >= 420 and focus(a, b, [5, 5, 90, 90]) == [5, 5, 90, 90], q
    assert len(todo(dict(said=[dict(words="a", points=[]), dict(words="b", points=[["hands", "no.png"], ["feet", ""]])]), ".")) == 3 and not todo({}, ".")
    now = dict(started=time.time() - 600); assert clock(now, [1, 2]) == ("CLOCK 10 min of 20, 2 rounds of 3 since the person last looked", False) and clock(now, [1, 2, 3])[1] and not clock(dict(now, shown=dict(round=3)), [1, 2, 3, 4])[1]
    with TemporaryDirectory() as d:
        Image.new("RGB", (900, 900), "white").save(d + "/ref.png"); go = lambda *x: subprocess.run([sys.executable, os.path.abspath(__file__), *x], capture_output=True, text=True); st = d + "/w/state.json"; go(st, "--start", d + "/ref.png"); z = json.load(open(d + "/w/scene.json")); assert z["paper"] == [1, 1, 1] and z["lights"] == []; assert "started" in json.load(open(st)) and os.path.isfile(d + "/w/ref.png"); assert go(st, "--start", d + "/ref.png").returncode == 1
        for k in "123": os.makedirs(f"{d}/w/round/{k}"); open(f"{d}/w/round/{k}/summary.txt", "w").close()
        q = go(st, "--build"); assert q.returncode == 1 and "STOP" in q.stderr and "waiting" not in q.stdout, q
    with TemporaryDirectory() as d:
        none = lambda to: ("", ""); os.makedirs(d + "/w/out"); json.dump(dict(export=dict(file="out/model.glb"), camera="camera.json", scene="scene.json", judge=dict(image="ref.png"), sources=["model.py"]), open(d + "/w/state.json", "w")); assert deliver(d + "/w/state.json", d + "/t").startswith("run --final"); [open(d + "/w/out/" + f, "w").close() for f in ("1-compare.png", "3-sides.png", "2-parts.png", "LIGHT.md", "MODIFY.md", "render.png", "model.blend", "scene.blend", "model.glb")]; open(d + "/w/model.py", "w").close()
        q = json.load(open(d + "/w/state.json")); assert deliver(d + "/w/state.json", d + "/t").startswith("the rig is missing"); os.makedirs(d + "/w/out/rig"); [open(d + "/w/out/" + f, "w").close() for f in ("4-rig.png", "rig.mp4", "rigged.glb", "Rig.luau", "RIG.md")]
        for r_, t_ in ((dict(sha="x", problems=[]), "the rig was made"), (dict(sha=hashlib.sha256(open(d + "/w/out/model.glb", "rb").read()).hexdigest(), problems=["HITS"]), "the rig has")): json.dump(r_, open(d + "/w/out/rig/rig.json", "w")); assert deliver(d + "/w/state.json", d + "/t").startswith(t_)
        json.dump(dict(q, rig="nothing moves: a rock on the ground"), open(d + "/w/state.json", "w")); assert deliver(d + "/w/state.json", d + "/n", none).startswith("DELIVERED") and not os.path.exists(d + "/n/rigged.glb"); json.dump(q, open(d + "/w/state.json", "w")); json.dump(dict(r_, problems=[], rigid=True), open(d + "/w/out/rig/rig.json", "w")); assert "parts.glb" in deliver(d + "/w/state.json", d + "/t"); json.dump(dict(r_, problems=[]), open(d + "/w/out/rig/rig.json", "w"))
        open(d + "/w/out/LIGHT.md", "w").write("see C:/Users/someone/x"); import private; assert deliver(d + "/w/state.json", d + "/t", lambda to: ("", "\n".join(private.leaks([to])))).startswith("NOT DELIVERED") and not os.path.exists(d + "/t"); open(d + "/w/out/LIGHT.md", "w").close()
        assert deliver(d + "/w/state.json", d + "/t", none).startswith("DELIVERED") and os.path.isfile(d + "/t/rigged.glb") and os.path.isfile(d + "/t/sources/model.py") and os.path.isfile(d + "/t/model.zip") and "not empty" in deliver(d + "/w/state.json", d + "/t")
    print("round.py OK")

if __name__ == "__main__":
    if len(sys.argv) == 1: test()
    else: main(sys.argv[1:])
