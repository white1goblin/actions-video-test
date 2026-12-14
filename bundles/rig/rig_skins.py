# 64x64 Minecraft-layout skins painted in code (no downloaded skin files): JJ (Zenichi) and Mikey, unofficial fan work
# under the Maizen fan content guidelines. Faces carry no eyes/mouth: the R-G rig (Rig by Ra-gu) draws those as face parts.
# make_skin(name) -> numpy float32 array (64, 64, 4), row 0 = TOP of the image, sRGB values 0..1.
# Runs both inside Blender and in plain python (for previews).
import numpy as np, random

def hx(s, a=1.0):
    s = s.lstrip("#"); return (int(s[0:2], 16) / 255.0, int(s[2:4], 16) / 255.0, int(s[4:6], 16) / 255.0, a)
def shade(c, k): return tuple(max(0.0, min(1.0, v * k)) for v in c[:3]) + (c[3],)
CLEAR = (0, 0, 0, 0)

# standard 64x64 layout: part -> (u, v of the top-left of its unfolded box, w, h, d) ; faces: top, bot, right, front, left, back
PARTS = {
    "head": (0, 0, 8, 8, 8), "hat": (32, 0, 8, 8, 8),
    "body": (16, 16, 8, 12, 4), "jacket": (16, 32, 8, 12, 4),
    "armR": (40, 16, 4, 12, 4), "sleeveR": (40, 32, 4, 12, 4),
    "armL": (32, 48, 4, 12, 4), "sleeveL": (48, 48, 4, 12, 4),
    "legR": (0, 16, 4, 12, 4), "pantR": (0, 32, 4, 12, 4),
    "legL": (16, 48, 4, 12, 4), "pantL": (0, 48, 4, 12, 4),
}
def face_rects(u, v, w, h, d):
    return {"top": (u + d, v, w, d), "bot": (u + d + w, v, w, d), "right": (u, v + d, d, h), "front": (u + d, v + d, w, h),
            "left": (u + d + w, v + d, d, h), "back": (u + 2 * d + w, v + d, w, h)}

def paint(painter, seed):
    a = np.zeros((64, 64, 4), np.float32)
    for part, (u, v, w, h, d) in PARTS.items():
        for face, (x0, y0, fw, fh) in face_rects(u, v, w, h, d).items():
            rr = random.Random(hash((seed, part, face)) & 0xffffff)
            for y in range(fh):
                for x in range(fw):
                    c = painter(part, face, x, y, fw, fh, rr)
                    if c is not None: a[y0 + y, x0 + x] = c
    return a

def pick(rr, pal, wts=None): return pal[rr.choices(range(len(pal)), wts)[0]] if wts else pal[rr.randrange(len(pal))]

# ---------------- JJ ----------------
JJ = dict(skin=hx("f2b48c"), skin2=hx("e6a27a"), neck=hx("e8b07a"), hair=hx("6b3a2a"), hair2=hx("5a2f22"), hair3=hx("7a4632"),
          red=hx("c8141c"), red2=hx("b8121a"), red3=hx("d41c22"), white=hx("f4f4f4"), white2=hx("dcdcdc"), white3=hx("c8c8c8"),
          black=hx("141414"), pant=hx("1e1e1e"), pant2=hx("262626"), pant3=hx("191919"), mag=hx("ee10c8"), mag2=hx("c20aa2"), sole=hx("f0f0f0"))
def jj_paint(part, face, x, y, w, h, rr):
    p = JJ
    red = lambda: pick(rr, [p["red"], p["red2"], p["red3"]], [8, 2, 1])
    hair = lambda: pick(rr, [p["hair"], p["hair2"], p["hair3"]], [6, 2, 1])
    if part == "head":
        if face == "top": return hair()
        if face == "bot": return p["skin2"]
        if face == "front":
            if y < 3: return hair()
            if y == 3: return hair() if x < 5 else p["skin"]          # side-swept fringe
            return p["skin"] if y < 7 else p["skin2"]
        if face == "back": return hair()
        # sides: hair on top, skin ear zone low near the face
        near = (face == "right" and x >= 5) or (face == "left" and x <= 2)
        return hair() if (y < 4 or not near) else p["skin2"]
    if part == "hat":       # hood (outer layer): frames the face, hair shows on top front
        if face in ("top", "back", "right", "left"): return red()
        if face == "bot": return CLEAR
        if face == "front":
            if x in (0, 7): return red() if y < 7 else CLEAR
            if y == 0: return red() if x in (1, 6) else CLEAR
            return CLEAR
    if part == "body":
        if face == "top": return p["white"] if 2 <= x <= 5 else p["red"]
        if face == "bot": return p["red2"]
        if face == "front":
            if x in (0, 7):
                if y < 5: return p["white"] if y < 3 else p["white2"]      # hood drawstrings
                if y == 5: return p["black"]
                return red()
            if x in (1, 6): return red() if y < 11 else p["red2"]
            if y == 0 and x in (3, 4): return p["white2"]                  # (official neck pixel read as a yellow blot: shirt instead)
            return pick(rr, [p["white"], p["white2"]], [7, 1]) if y < 11 else p["white3"]
        if face == "back":
            if y < 4 and 1 <= x <= 6: return p["red2"] if y == 3 else red()      # hanging hood fold
            return red()
        return red()
    if part in ("armR", "armL"):
        if face == "top": return p["red"]
        if face == "bot": return p["skin2"]
        if y < 10: return red()
        if y == 10: return p["black"]
        return p["skin"]
    if part in ("legR", "legL"):
        if face == "top": return p["pant"]
        if face == "bot": return p["sole"]
        if y < 10: return pick(rr, [p["pant"], p["pant2"], p["pant3"]], [5, 2, 2])
        if y == 10:
            if face == "front" and x in (1, 2): return p["white"]
            return p["mag"]
        return p["mag2"] if face == "back" else p["mag"]
    return None      # overlay layers stay empty

# ---------------- Mikey ----------------
MK = dict(g=hx("52b83a"), g2=hx("4aae35"), g3=hx("5abf42"), g4=hx("3c962a"), gd=hx("2f7f22"), gb=hx("1ec81e"), blk=hx("0c0c0c"), tongue=hx("e8141c"),
          pl=hx("8c7a1e"), pl2=hx("7a6a18"), pl3=hx("a08e2a"), pl4=hx("6a5a12"), sh=hx("4e6e22"), sh2=hx("3e5a1a"), sh3=hx("5e8028"))
# head front of the official skin with the features painted out (radial shading, darker toward the edges); used on all head faces
MK_HEAD = [l.split() for l in """
2f831c 358b20 3e9826 45a22c 45a22c 3e9826 358b20 2f831c
358b20 3e9826 45a22c 4dac32 4dac32 45a22c 3e9826 358b20
3e9826 4dac32 4dac32 57b63b 57b63b 4dac32 4dac32 3e9826
45a22c 4dac32 57b63b 57b63b 57b63b 57b63b 4dac32 45a22c
45a22c 53b237 53b237 53b237 53b237 53b237 53b237 45a22c
3e9826 53b237 53b237 53b237 53b237 53b237 53b237 3e9826
358b20 53b237 53b237 53b237 53b237 53b237 53b237 358b20
2f831c 358b20 53b237 53b237 53b237 53b237 358b20 2f831c""".strip().splitlines()]
MK_BODY = [l.split() for l in """
3b951d 358b20 757213 7b7814 7b7814 757213 358b20 3b951d
2f831c 777413 726e12 726e12 726e12 777413 777413 2f831c
5d5a0d 726e12 848015 848015 8f8a1b 848015 726e12 5d5a0d
726e12 65620f 726e12 6b6711 6b6711 726e12 65620f 726e12
5d5a0d 726e12 7b7814 777413 777413 7b7814 726e12 5d5a0d
726e12 65620f 726e12 726e12 726e12 726e12 65620f 726e12
5d5a0d 726e12 7b7814 837408 8f8a1b 7b7814 726e12 5d5a0d
726e12 65620f 726e12 726e12 726e12 726e12 65620f 726e12
5d5a0d 726e12 7b7814 827c10 8f8a1b 7b7814 726e12 5d5a0d
726e12 65620f 726e12 726e12 726e12 726e12 65620f 726e12
358b20 726e12 7b7814 837408 8f8a1b 7b7814 726e12 358b20
2d7f19 2f831c 5d5a0d 65620f 726e12 5d5a0d 2f831c 2d7f19""".strip().splitlines()]
def mikey_paint(part, face, x, y, w, h, rr):
    p = MK
    g = lambda: pick(rr, [p["g"], p["g2"], p["g3"], p["g4"]], [8, 3, 2, 0.5])
    if part == "head":       # official radial shading, NO features: eyes, brows and mouth are the rig_face.py face piece
        return hx(MK_HEAD[y][x])
    if part == "body":
        if face == "front": return hx(MK_BODY[y][x])      # official plastron with the green collar under the chin (no seam)
        if face == "back":                                                       # shell
            if x in (0, 7) or y in (0, 11): return p["sh2"]
            if (x in (3, 4) and y % 4 == 0) or (y in (2, 6, 10) and x in (1, 6)): return p["sh2"]
            return pick(rr, [p["sh"], p["sh3"]], [4, 1])
        if face in ("right", "left"): return p["sh2"] if x in ((3,) if face == "right" else (0,)) else g()
        return g()
    if part in ("armR", "armL"):
        if face == "bot": return p["g4"]
        return g() if y < 10 else pick(rr, [p["g4"], p["gd"]], [2, 1])
    if part in ("legR", "legL"):
        if face == "bot": return p["gd"]
        return g() if y < 10 else pick(rr, [p["g4"], p["gd"]], [2, 1])
    return None

SKINS = {"jj": (jj_paint, 11), "mikey": (mikey_paint, 22)}
def make_skin(name):
    f, s = SKINS[name]
    return paint(f, s)

if __name__ == "__main__":      # preview: python3 rig_skins.py OUTDIR
    import sys
    from PIL import Image
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    for n in SKINS:
        a = (make_skin(n) * 255).astype(np.uint8)
        im = Image.fromarray(a, "RGBA"); im.save("%s/skin_%s.png" % (out, n))
        bg = Image.new("RGBA", (64, 64), (255, 0, 255, 255)); bg.alpha_composite(im)
        bg.resize((512, 512), Image.NEAREST).convert("RGB").save("%s/skin_%s_big.png" % (out, n))
