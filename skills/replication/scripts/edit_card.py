"""Write the card that lets someone else, or another AI, change the replica without breaking the resemblance: every part, where it is written, what follows when it changes.
python edit_card.py model.glb MODIFY.md --build "one command that rebuilds, renders and compares" --source build.py [more.py ...] [--colors colors.json] [--scene lit.blend] [--free "belt, horns"] [--note "how long it takes" "where the glow colours are" ...]
Reads the GLB itself, no Blender, and lines.json beside it when kit.py built it. A part without a line in the sources is reported: give it a name in the script. Self-test: python edit_card.py"""
import json, os, re, struct, sys
from two_way import sha

def parts(glb):
    b = open(glb, "rb").read(); n = struct.unpack_from("<I", b, 12)[0]; j = json.loads(b[20:20 + n]); A = j.get("accessors", []); names = [k.get("name", "") for k in j.get("nodes", [])]; out = []
    for k in j.get("nodes", []):
        if "mesh" not in k: continue
        P = j["meshes"][k["mesh"]]["primitives"]; lo = [min(A[p["attributes"]["POSITION"]]["min"][i] for p in P) for i in range(3)]; hi = [max(A[p["attributes"]["POSITION"]]["max"][i] for p in P) for i in range(3)]
        out.append(dict(name=k.get("name", "?"), triangles=sum(A[p["indices"]]["count"] // 3 if "indices" in p else A[p["attributes"]["POSITION"]]["count"] // 3 for p in P), size=[float(f"{h - l:.3g}") for l, h in zip(lo, hi)]))
    return sorted(out, key=lambda q: -q["triangles"]), len({i for s in j.get("skins", []) for i in s["joints"]}), names

def where(name, texts):
    n = re.sub(r"\.\d+$", "", name)
    for r in (re.escape(n) + r"[\"']", re.escape(re.sub(r"_[^_]*$", "_", n)) + r"[\"'{]", re.escape(re.sub(r"_[LRGD]$", "", n)) + r"\*[\"']", re.escape(re.sub(r"_?\d+(_[LRGD])?$", "", n)) + r"_?(\{|\*|[\"'])"):      # whole name, else the start of a name built with its side: f"Arm_{side}", "Arm_" + side
        for f, t in texts.items():
            for i, l in enumerate(t.splitlines(), 1):
                if re.search(r"[\"']" + r, l): return f"{f}:{i}"
    return ""

def card(glb, build, texts, colors=None, scene=None, free=None, notes=()):
    known = os.path.join(os.path.dirname(glb), "lines.json"); known = json.load(open(known)) if os.path.exists(known) else {}; find = lambda n, t: known.get(n) or where(n, t); P, bones, _ = parts(glb); lost = [p["name"] for p in P if not find(p["name"], texts)]; L = [f"# Changing this model", "", f"File: `{os.path.basename(glb)}`, {sum(p['triangles'] for p in P)} triangles, {len(P)} parts, {bones} bones. Mark: `{sha(glb)[:16]}`.", "", "**Copy the folder, change the copy.** One change at a time, then rebuild and look:", "", f"    {build}", "",
        "| Change | Where | What must follow |", "|---|---|---|",
        f"| A colour | one line in `{colors or 'the build script'}`: `RECOLOUR.update(name=(r, g, b))`, 0 to 255, a name of its colour table | rebuild: that is all, grain and rust stay |", "| Size or shape of a part | its line in the table below | rebuild. Textured model: the picture follows. Flat colours: then `repaint.py`. NEVER `face_paint.py`: it would read the reference where the new shape stands and paint the background on it |",
        "| Move or turn a part | same | the parts that touch it, its pivot and bone, its ground shadow |", "| Remove a part | same | close the hole behind it, remove its bone |", "| Add a part | copy the closest one | one closed shell, a name, a bone, a base colour near its neighbours |",
        f"| Another light or a game | `{scene or 'the lit scene'}` shows the light of the reference | nothing to do: the model has clean colours, its light is only in the scene and in `light.npz` |", "", "Compare the new render with the accepted one: only the changed part and its shadow may differ." + (f" Asked to stay free to change: {free}." if free else ""), "", *[f"- {n}" for n in notes], "", "| Part | Triangles | Size x, y, z | Written in |", "|---|---|---|---|"]
    return "\n".join(L + [f"| {p['name']} | {p['triangles']} | {' x '.join(f'{v:g}' for v in p['size'])} | {find(p['name'], texts) or 'NOT FOUND'} |" for p in P] + [""]), lost

def test():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as d:
        j = dict(accessors=[dict(count=9, min=[0, 0, 0], max=[1, 2, 3]), dict(count=12)], meshes=[dict(primitives=[dict(attributes=dict(POSITION=0), indices=1)])], nodes=[dict(name="Horn", mesh=0), dict(name="Ghost", mesh=0), dict(name="bone")], skins=[dict(joints=[2])]); b = json.dumps(j).encode(); b += b" " * (-len(b) % 4); open(d + "/m.glb", "wb").write(b"glTF" + struct.pack("<IIII", 2, 20 + len(b), len(b), 0x4E4F534A) + b)
        t, lost = card(d + "/m.glb", "bash all.sh", {"build.py": "x = 1\npart('Horn')"}); assert where("Arm_L", {"b.py": "x\npart(f'Arm_{c}')"}) == "b.py:2" and lost == ["Ghost"] and "| Horn | 4 | 1 x 2 x 3 | build.py:2 |" in t and "8 triangles, 2 parts, 1 bones" in t and sha(d + "/m.glb")[:16] in t, t
    print("edit_card.py OK")

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: test(); sys.exit()
    o = {}; k = None
    for w in a[2:]:
        if w.startswith("--"): k = w[2:]; o[k] = []
        elif k: o[k].append(w)
    if not o.get("build") or not o.get("source"): sys.exit(__doc__)
    one = lambda n: (o.get(n) or [None])[0]; t, lost = card(a[0], o["build"][0], {os.path.basename(f): open(f, encoding="utf8").read() for f in o["source"]}, one("colors"), one("scene"), one("free"), o.get("note", [])); open(a[1], "w", encoding="utf8", newline="\n").write(t); print(a[1], "written,", len(parts(a[0])[0]), "parts" + (f". NOT FOUND in the sources: {', '.join(lost)}" if lost else "")); sys.exit(2 if lost else 0)
