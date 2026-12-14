# Original 64x64 skins for the storyboard (painted in code, no Mojang or downloaded skin files):
#  - "zombie": mossy green skin, ragged teal-grey shirt with holes, torn dark-violet trousers, bare green shins,
#    and a scrap of the villager's GREEN ROBE (gold trim) tied round the right wrist (flashback hint).
#  - "villager": our own villager: tan skin, brown hair, long GREEN ROBE with a gold centre trim and a brown belt,
#    brown shoes. The big nose is a separate block on the face (sb_scene.py), eyes/brows come from the rig/face piece.
# Same painter signature as rig_skins.py: painter(part, face, x, y, w, h, rr) -> sRGB rgba or None.
import numpy as np
from rig_skins import hx, pick, paint, SKINS

ZB = dict(s1=hx("5d8f4a"), s2=hx("4f7d3f"), s3=hx("6a9c55"), s4=hx("3f6a33"), hair=hx("2f4a26"), hair2=hx("263d1f"),
          sh1=hx("3d6e6a"), sh2=hx("345f5b"), sh3=hx("2a4c49"), p1=hx("3a3360"), p2=hx("2e2950"), p3=hx("443c70"),
          robe=hx("3f9a3a"), robe2=hx("2f7a2c"), gold=hx("e0b040"), foot=hx("2c4a24"), scar=hx("33552b"))
def zombie_paint(part, face, x, y, w, h, rr):
    p = ZB
    skin = lambda: pick(rr, [p["s1"], p["s2"], p["s3"], p["s4"]], [6, 3, 2, 1])
    if part == "head":
        if face == "top": return pick(rr, [p["hair"], p["hair2"], p["s4"]], [5, 3, 1])
        if face == "bot": return p["s4"]
        if face == "front":
            if y == 0 or (y == 1 and x in (0, 1, 3, 6, 7)): return pick(rr, [p["hair"], p["hair2"]])
            if (x, y) in ((6, 2), (6, 3)): return p["scar"]
            return skin() if y < 7 else p["s4"]
        if face == "back": return pick(rr, [p["hair"], p["hair2"], p["s4"]], [3, 2, 1]) if y < 5 else skin()
        return pick(rr, [p["hair"], p["hair2"]]) if y < 2 else skin()
    if part == "body":
        if face == "top": return p["sh2"]
        if face == "bot": return p["sh3"]
        holes = {(2, 4), (5, 7), (6, 2), (1, 9)} if face == "front" else {(3, 3), (6, 8), (1, 5)}
        if (x, y) in holes: return skin()
        if y >= 10 and (x + y) % 3 == 0: return skin()                 # torn hem
        return pick(rr, [p["sh1"], p["sh2"], p["sh3"]], [6, 3, 1])
    if part in ("armR", "armL"):
        if face == "top": return p["sh2"]
        if face == "bot": return p["s4"]
        if y < 3: return pick(rr, [p["sh1"], p["sh2"]])
        if y == 3 and (x % 2 == 0): return p["sh3"]                     # ragged sleeve
        if part == "armR" and y in (8, 9): return p["gold"] if y == 9 and x % 2 else (p["robe"] if y == 8 else p["robe2"])   # robe scrap
        return skin()
    if part in ("legR", "legL"):
        if face == "top": return p["p1"]
        if face == "bot": return p["foot"]
        if y < 8: return pick(rr, [p["p1"], p["p2"], p["p3"]], [5, 3, 1])
        if y == 8: return p["p2"] if (x + (face == "front")) % 2 else skin()
        return skin() if y < 11 else p["foot"]
    return None

VL = dict(sk=hx("c99a72"), sk2=hx("b8885f"), sk3=hx("d6a982"), hair=hx("5a3a22"), hair2=hx("4a2e1a"), hair3=hx("6b4529"),
          robe=hx("3a8f3e"), robe2=hx("2f7a33"), robe3=hx("44a048"), dark=hx("245e28"), gold=hx("e0b040"), gold2=hx("c49530"),
          belt=hx("6b4423"), shoe=hx("4a3020"))
def villager_paint(part, face, x, y, w, h, rr):
    p = VL
    robe = lambda: pick(rr, [p["robe"], p["robe2"], p["robe3"]], [6, 3, 1])
    hair = lambda: pick(rr, [p["hair"], p["hair2"], p["hair3"]], [5, 2, 1])
    if part == "head":
        if face == "top": return hair()
        if face == "bot": return p["sk2"]
        if face == "front":
            if y < 2: return hair()
            if y == 2 and x in (0, 7): return hair()
            return p["sk"] if y < 7 else p["sk2"]
        if face == "back": return hair() if y < 6 else p["sk2"]
        return hair() if y < 3 or (face == "right" and x < 3) or (face == "left" and x > 4) else p["sk"]
    if part == "body":
        if face == "top": return p["robe2"]
        if face == "bot": return p["dark"]
        if face == "front":
            if y == 0 and 2 <= x <= 5: return p["sk2"]                  # neck opening
            if y == 8: return p["belt"] if x not in (3, 4) else p["gold"]
            if x in (3, 4): return p["gold"] if x == 3 else p["gold2"]  # centre trim
            return robe()
        if face == "back" and y == 8: return p["belt"]
        return robe() if y != 8 else p["belt"]
    if part in ("armR", "armL"):
        if face == "top": return p["robe2"]
        if face == "bot": return p["sk2"]
        if y < 9: return robe()
        if y == 9: return p["gold"]
        return p["sk"]
    if part in ("legR", "legL"):
        if face == "top": return p["robe2"]
        if face == "bot": return p["shoe"]
        if y < 9: return pick(rr, [p["robe"], p["robe2"], p["dark"]], [4, 3, 1])
        if y == 9: return p["gold"]
        if y == 10: return p["dark"]
        return p["shoe"]
    return None

SKINS["zombie"] = (zombie_paint, 33)
SKINS["villager"] = (villager_paint, 44)

if __name__ == "__main__":      # preview: python3 sb_skins.py OUTDIR
    import sys
    from PIL import Image
    from rig_skins import make_skin
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    for n in ("zombie", "villager"):
        a = (make_skin(n) * 255).astype(np.uint8)
        im = Image.fromarray(a, "RGBA"); im.save("%s/skin_%s.png" % (out, n))
        bg = Image.new("RGBA", (64, 64), (255, 0, 255, 255)); bg.alpha_composite(im)
        bg.resize((512, 512), Image.NEAREST).convert("RGB").save("%s/skin_%s_big.png" % (out, n))
