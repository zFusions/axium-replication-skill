"""Nothing of this computer goes out: the path of its folders, the name of its user. Looks INSIDE .blend (zstd), .zip, .npz, .glb and the hidden text of .png too; round.py --deliver refuses the delivery while something is found.
python private.py folder|file ...      says where, returns 1 when something is found. A .blend needs zstandard: pip install zstandard, or the line below
blender -b --factory-startup --python-exit-code 1 -P private.py -- folder|file ...      cleans each .blend first (private paths become empty text of the same length, nothing moves), opens it again, counts meshes and triangles before and after, then the same check
Self-test: python private.py"""
import gzip, io, os, re, sys, zipfile, zlib
HERE = os.path.dirname(os.path.abspath(__file__)); ZSTD, PNG = b"\x28\xb5\x2f\xfd", b"\x89PNG\r\n\x1a\n"
NAME = os.path.basename(os.path.expanduser("~")).lower().encode(); PLAIN = len(NAME) < 4 or NAME in open(os.path.join(HERE, "scene.py"), "rb").read().lower()      # a user called "blender" or "light": the name alone proves nothing, the path still does
PATH = re.compile(rb"(?:[a-z]:[\\/]+users[\\/]+|(?<![\w.])/(?:home|users)/)[^\\/\0\"'<>|\r\n]", re.I)
def unpack(b, name=""):
    """The bytes of a file, then those of everything packed in it."""
    if b[:4] == ZSTD:
        import zstandard; b = zstandard.ZstdDecompressor().stream_reader(b, read_across_frames=True).read()
    elif b[:2] == b"\x1f\x8b": b = gzip.decompress(b)
    yield name, b
    if b[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(b)) as z:
            for n in z.namelist(): yield from unpack(z.read(n), f"{name} > {n}")
    i = b.find(PNG)
    while i >= 0:      # its text may be compressed: zTXt, iTXt, eXIf, iCCP
        j = i + 8
        while j + 8 <= len(b):
            n, k = int.from_bytes(b[j:j + 4], "big"), b[j + 4:j + 8]; v = b[j + 8:j + 8 + n]
            if k in (b"zTXt", b"iTXt", b"iCCP"):
                for s in [m.end() for m in re.finditer(rb"\0", v)][:5]:
                    for s in (s, s + 1):
                        try: yield f"{name}, text of a PNG", zlib.decompress(v[s:]); break
                        except zlib.error: pass
            j += 12 + n
            if k == b"IEND" or not k.isalpha(): break
        i = b.find(PNG, max(j, i + 8))
def spots(b):
    """[start, end, is a path] of each private text in plain bytes. Wide letters (UTF-16) too."""
    low, R = b.lower(), []; find = lambda w: (m.start() for m in re.finditer(re.escape(w), low))
    for w in (b"users", b"home"):
        for i in find(w):
            m = PATH.search(b, max(0, i - 6), i + 80)
            if m and m.start() <= i < m.end(): e = re.compile(rb"[\0\r\n\"]").search(b, m.start()); R.append((m.start(), e.start() if e else len(b), True))
    for w in ("\\users\\", ":/users/") + (() if PLAIN else (NAME.decode("utf8", "replace"),)): R += [(i, i + 2 * len(w), False) for i in find(w.encode("utf-16-le"))]
    if not PLAIN: R += [(i, i + len(NAME), False) for i in find(NAME) if not any(s <= i < e for s, e, _ in R)]
    return sorted(R)
def files(P): return [f for p in P for f in ([os.path.join(r, n) for r, _, F in os.walk(p) for n in F] if os.path.isdir(p) else [p])]
def leaks(P):
    out = []
    for f in files(P):
        try: out += [f"{n}: {b[s:min(e, s + 90)].replace(bytes(1), b'').decode('utf8', 'replace')}" for n, b in unpack(open(f, "rb").read(), os.path.basename(f)) for s, e, _ in spots(b)[:3]]
        except (ImportError, zipfile.BadZipFile, EOFError, OSError) as e: out.append(f"{os.path.basename(f)}: cannot be read, so not proved clean ({e})")
    return out
def blank(f):
    """The .blend with its private texts emptied. Same length, so no offset moves."""
    import zstandard
    b = bytearray(next(unpack(open(f, "rb").read()))[1]); S = spots(bytes(b))
    for s, e, path in S: b[s:e] = (b"\0" if path else b"x") * (e - s)
    if S: open(f, "wb").write(zstandard.ZstdCompressor(level=6).compress(bytes(b)))
    return len(S)
def count(f):
    import bpy
    bpy.ops.wm.open_mainfile(filepath=f, load_ui=False); M = [o.data for o in bpy.data.objects if o.type == "MESH"]; [m.calc_loop_triangles() for m in M]; return len(M), sum(len(m.loop_triangles) for m in M), sum(i.type == "IMAGE" and bool(i.packed_file or i.has_data) for i in bpy.data.images)
def main(P):
    if "bpy" in sys.modules:
        for f in files(P):
            if not f.endswith(".blend"): continue
            f = os.path.abspath(f); a = count(f); n = blank(f); b = count(f); print(f"REOPENED {os.path.basename(f)}, {n} private texts emptied, {b[0]} meshes, {b[1]} triangles, {b[2]} pictures")
            if a != b: sys.exit(f"PRIVATE {os.path.basename(f)} changed: {a} before, {b} after")
    L = leaks(P); print(f"PRIVATE {len(L)} found" + "".join("\n - " + l for l in L) if L else f"PRIVATE nothing found in {len(files(P))} files"); return int(bool(L))
def test():
    from tempfile import TemporaryDirectory
    me = os.path.expanduser("~"); say = lambda *b: b"".join(b)
    def chunk(k, v): return len(v).to_bytes(4, "big") + k + v + b"\0" * 4
    png = PNG + chunk(b"IHDR", b"\0" * 13) + chunk(b"zTXt", b"File\0\0" + zlib.compress(b"C:\\Users\\jo\\a.blend")) + chunk(b"IEND", b""); ok = PNG + chunk(b"zTXt", b"File\0\0" + zlib.compress(b"nothing")) + chunk(b"IEND", b"")
    for t, n in ((b"D:/Users/jo/x", 1), (b"C:\\\\Users\\\\jo\\\\x", 1), (b"see /home/jo/x", 1), (b"https://a.com/users/12 and home/jo", 0), ("E:\\Users\\jo".encode("utf-16-le"), 1), (os.path.join(me, "x").encode(), 1), (b"glTF" + b"\0" * 9 + png, 0)): assert len(spots(t)) == n, (t, spots(t))
    with TemporaryDirectory() as d:
        w = lambda n, b: open(os.path.join(d, n), "wb").write(b) and os.path.join(d, n)
        with zipfile.ZipFile(d + "/a.zip", "w", zipfile.ZIP_DEFLATED) as z: z.writestr("deep/n.txt", "C:/Users/jo/n " * 9)
        assert not leaks([w("ok.png", ok)]) and "text of a PNG" in leaks([w("m.glb", b"glTF" + b"\0" * 9 + png)])[0] and "deep/n.txt" in leaks([d + "/a.zip"])[0]
        try: import zstandard
        except ImportError: print("no zstandard here: .blend only through Blender"); w("b.blend", ZSTD + b"0"); assert "cannot be read" in leaks([d + "/b.blend"])[0]
        else: raw = say(b"BLENDER17", b"\0" * 40, b"C:\\Users\\jo\\work\\r.png\0", b"KEEP"); f = w("b.blend", zstandard.ZstdCompressor().compress(raw)); assert leaks([f]) and blank(f) == 1 and not leaks([f]); b = next(unpack(open(f, "rb").read()))[1]; assert len(b) == len(raw) and b.endswith(b"KEEP") and b.startswith(b"BLENDER17")
    print("private.py OK")
if __name__ == "__main__":
    a = sys.argv[sys.argv.index("--") + 1:] if "bpy" in sys.modules else sys.argv[1:]; sys.exit(main(a) if a else test())
