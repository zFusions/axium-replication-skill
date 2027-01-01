"""The largest patches of wrong colour on the subject, in one list and one picture: what a mean score and a top ten hide.
python patches.py reference.png render.png mask.png out.png [--top 40] [--gap 18] ; mask: the subject alone, opaque on transparent (scene.py mask=) or white on black.
Each line: number, pixels, box in reference pixels, mean colour in the reference, in the render. Darker than the reference on several orange or light faces: their slope is wrong, not their colour. Self-test: python patches.py"""
import sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as N

def patches(ref, new, m, gap=18):
    f = lambda z: np.dstack([N.gaussian_filter(z[..., k].astype(float), 1.6) for k in range(3)])
    e = np.abs(f(ref) - f(new)).max(-1) * m; lab, n = N.label(e > gap); out = []
    for i, s in enumerate(N.find_objects(lab), 1):
        q = lab[s] == i; out.append((float(e[s][q].sum()), int(q.sum()), (s[1].start, s[0].start, s[1].stop, s[0].stop), ref[s][q].mean(0).round().astype(int).tolist(), new[s][q].mean(0).round().astype(int).tolist()))
    return sorted(out, reverse=True)
def load_mask(p, size):
    i = Image.open(p).convert("RGBA"); a = i.getchannel("A"); a = a if a.getextrema()[0] < 255 else i.convert("L"); return np.asarray(a.resize(size, Image.BOX)) > 127
if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        r = np.full((60, 80, 3), 90, "u1"); n = r.copy(); n[20:32, 30:50] = 150; n[0:10, 0:10] = 200; m = np.ones((60, 80), bool); m[:15, :15] = False; p = patches(r, n, m)
        assert len(p) == 1 and abs(p[0][2][0] - 30) <= 3 and abs(p[0][2][3] - 32) <= 3, p; assert not patches(r, r, m); print("SELF-TEST OK"); sys.exit()
    opt = lambda k, d: int(a[a.index(k) + 1]) if k in a else d
    R = Image.open(a[0]).convert("RGB"); B = Image.open(a[1]).convert("RGB"); m = load_mask(a[2], R.size)
    if B.width / R.width != B.height / R.height: sys.exit("the render and the reference do not have the same shape")
    if not .001 < m.mean() < .999: sys.exit("the mask covers nothing or everything")
    x, y = np.asarray(R), np.asarray(B.resize(R.size, Image.BOX)); L = patches(x, y, m, opt("--gap", 18)); T = L[:opt("--top", 40)]; o = R.resize((R.width * 2, R.height * 2)); D = ImageDraw.Draw(o)
    print(f"subject {m.mean():.1%} of the picture, mean gap on it {np.abs(x.astype(float) - y).mean(-1)[m].mean():.2f} of 255, {len(L)} patches")
    for k, (_, n, b, c, d) in enumerate(T): print(k, n, b, "reference", c, "render", d); D.rectangle([2 * v for v in b], outline="lime", width=2); D.text((2 * b[0], 2 * b[1] - 12), str(k), fill="yellow")
    o.save(a[3])
