"""The black and white pictures the light and comparison tools ask for, drawn from outlines you trace.
python masks.py masks.json reference.png ids.png out-folder
masks.json, polygons in reference pixels, all optional: {"others":[[[x,y],...],...],      what is left out: other characters, cup, interface
 "shadow":[[...]],      the ground shadow of the subject, outline traced where the tone changes
 "ground":[[...]],      the part of the ground that can be judged
 "glow":[[...]]}        coloured light on that ground, not judged
ids.png: map of the subject, from kit.py preview --ids or scene.py ids=.
Writes others.png, shadow.png, valid.png (ground without subject, others, glow) and masks_view.png: LOOK at it. Yellow shadow, red left out, blue ground judged. Self-test: python masks.py"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as N

def poly(L, size):
    m = Image.new("1", size); d = ImageDraw.Draw(m); [d.polygon([(x - .5, y - .5) for x, y in p], fill=1) for p in L]; return np.asarray(m)
def masks(j, size, subject):
    g = lambda k: poly(j.get(k, []), size); near = N.binary_dilation(subject, iterations=2); others = g("others") & ~subject; shadow = g("shadow") & ~near; valid = g("ground") & ~near & ~N.binary_dilation(others, iterations=2) & ~g("glow"); return dict(others=others, shadow=shadow, valid=valid)
def test():
    s = np.zeros((60, 80), bool); s[10:30, 30:50] = True; r = masks(dict(others=[[(45, 20), (70, 20), (70, 40), (45, 40)]], shadow=[[(20, 28), (60, 28), (60, 50), (20, 50)]], ground=[[(0, 30), (80, 30), (80, 60), (0, 60)]]), (80, 60), s); assert not (r["others"] & s).any() and r["others"][35, 60] and r["shadow"][45, 30] and not r["valid"][35, 60] and r["valid"][55, 10] and not r["shadow"][20, 40]; print("masks.py OK")

if __name__ == "__main__":
    a = sys.argv[1:]
    if not a: test(); sys.exit()
    ref = np.asarray(Image.open(a[1]).convert("RGB")); s = np.asarray(Image.open(a[2]).convert("RGBA").resize(ref.shape[1::-1], Image.NEAREST)); s = (s[..., :3].max(-1) > 0) & (s[..., 3] > 127); r = masks(json.load(open(a[0], encoding="utf8")), ref.shape[1::-1], s); os.makedirs(a[3], exist_ok=True); v = ref * .5
    for k, m in r.items(): Image.fromarray(m).save(os.path.join(a[3], k + ".png")); print(k, int(m.sum()), "px")
    for k, c in (("valid", (0, 0, 120)), ("others", (120, 0, 0)), ("shadow", (110, 110, 0))): v[r[k]] += c
    Image.fromarray(np.clip(v, 0, 255).astype("u1")).save(os.path.join(a[3], "masks_view.png"))
