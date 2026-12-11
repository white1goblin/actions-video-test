# "The Last Golden Apple" - 90 s wordless voxel short. Blender 4.3.
# blender -b -P vx_apple.py -- OUTDIR    (env FRAMES=1,2,3 or START/END; SAMP, RX, RY, BOUNCES, VSTEP)
import bpy, math, random, sys, os, time

P = 1.0 / 16.0
R = math.radians
random.seed(11)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/tmp/apple"
SAMP = int(os.environ.get("SAMP", "16"))
RX = int(os.environ.get("RX", "1280")); RY = int(os.environ.get("RY", "720"))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------- textures ----------------
def clamp(v): return max(0.0, min(1.0, v))
def make_img(name, w, h, fn, alpha=False):
    im = bpy.data.images.new(name, w, h, alpha=alpha)
    px = []
    for y in range(h):
        for x in range(w):
            c = fn(x, h - 1 - y)
            if len(c) == 3: c = (*c, 1.0)
            px += [clamp(c[0]), clamp(c[1]), clamp(c[2]), clamp(c[3])]
    im.pixels = px; im.pack()
    return im

def noisy(base, amt):
    def f(x, y):
        n = (random.random() - 0.5) * amt
        return (base[0] + n, base[1] + n, base[2] + n)
    return f

def speck(base, alt, p, amt=0.05):
    def f(x, y):
        c = alt if random.random() < p else base
        n = (random.random() - 0.5) * amt
        return (c[0] + n, c[1] + n, c[2] + n)
    return f

PLV = [random.uniform(-0.05, 0.05) for _ in range(4)]
def planks(x, y):
    v = PLV[y // 4]; n = (random.random() - 0.5) * 0.06
    if y % 4 == 3: return (0.22, 0.15, 0.08)
    return (0.42 + v + n, 0.30 + v * 0.8 + n, 0.17 + v * 0.6 + n)

def cobble(x, y):
    n = (random.random() - 0.5) * 0.12
    b = 0.36 if ((x // 4 + y // 3) % 3) else 0.26
    if (x % 4 == 0 and y % 3 == 0): b = 0.18
    return (b + n, b + n, b + n)

def bark(x, y):
    n = (random.random() - 0.5) * 0.05
    b = 0.24 if x % 3 else 0.17
    return (b + n, b * 0.75 + n, b * 0.45 + n)

def tnt(x, y):
    if 6 <= y <= 9: return (0.92, 0.92, 0.9) if not (3 <= x <= 12 and y in (7, 8)) else (0.1, 0.1, 0.1)
    n = (random.random() - 0.5) * 0.06
    return (0.78 + n, 0.12, 0.10) if x % 4 else (0.55, 0.08, 0.06)

def wool_stripe(x, y): return (0.85, 0.12, 0.12) if (x // 4) % 2 else (0.95, 0.93, 0.9)

T = {}
T["grass"] = make_img("grass", 16, 16, speck((0.30, 0.52, 0.18), (0.38, 0.62, 0.22), 0.25, 0.06))
T["dirt"] = make_img("dirt", 16, 16, speck((0.42, 0.29, 0.18), (0.32, 0.21, 0.12), 0.3, 0.05))
T["planks"] = make_img("planks", 16, 16, planks)
T["cobble"] = make_img("cobble", 16, 16, cobble)
T["bark"] = make_img("bark", 16, 16, bark)
T["leaves"] = make_img("leaves", 16, 16, speck((0.16, 0.38, 0.10), (0.08, 0.22, 0.05), 0.35, 0.05))
T["lava"] = make_img("lava", 16, 16, speck((0.85, 0.16, 0.0), (1.0, 0.45, 0.02), 0.3, 0.06))
T["tnt"] = make_img("tnt", 16, 16, tnt)
T["stripe"] = make_img("stripe", 16, 16, wool_stripe)
T["knit"] = make_img("knit", 16, 16, lambda x, y: (0.30 + (0.04 if x % 2 == 0 else 0),) * 3)
T["pants"] = make_img("pants", 16, 16, noisy((0.06, 0.06, 0.065), 0.03))
T["skin"] = make_img("skin", 16, 16, noisy((0.93, 0.80, 0.71), 0.02))
T["hair"] = make_img("hair", 16, 16, lambda x, y: (0.03, 0.025, 0.03) if (x + 2 * y) % 5 else (0.10, 0.09, 0.10))
T["braidk"] = make_img("braidk", 16, 16, lambda x, y: (0.13, 0.11, 0.12) if (x + y) % 2 else (0.06, 0.05, 0.06))
T["bskin"] = make_img("bskin", 16, 16, noisy((0.88, 0.68, 0.52), 0.02))
T["bhair"] = make_img("bhair", 16, 16, lambda x, y: (0.60, 0.24, 0.07) if (x + y) % 3 else (0.45, 0.16, 0.04))
T["hood"] = make_img("hood", 16, 16, noisy((0.30, 0.38, 0.14), 0.05))
T["jeans"] = make_img("jeans", 16, 16, noisy((0.14, 0.22, 0.45), 0.05))
T["cap"] = make_img("cap", 16, 16, noisy((0.75, 0.10, 0.08), 0.05))
T["creep"] = make_img("creep", 16, 16, speck((0.30, 0.68, 0.25), (0.55, 0.82, 0.48), 0.3, 0.12))
T["hay"] = make_img("hay", 16, 16, lambda x, y: (0.80, 0.62, 0.15) if (x + y // 2) % 3 else (0.55, 0.40, 0.08))
T["paint"] = make_img("paint", 16, 16, speck((0.35, 0.70, 0.25), (0.82, 0.50, 0.10), 0.18, 0.08))
T["pumpkin"] = make_img("pumpkin", 16, 16, lambda x, y: (0.90, 0.48, 0.06) if x % 4 else (0.70, 0.34, 0.04))
T["pig"] = make_img("pig", 16, 16, noisy((0.95, 0.62, 0.62), 0.04))
T["sand"] = make_img("sand", 16, 16, speck((0.86, 0.80, 0.58), (0.75, 0.68, 0.46), 0.3, 0.05))
T["iron"] = make_img("iron", 16, 16, noisy((0.55, 0.56, 0.58), 0.06))
T["ghast"] = make_img("ghast", 16, 16, noisy((0.93, 0.93, 0.92), 0.04))
T["window"] = make_img("window", 16, 16, lambda x, y: (0.15, 0.10, 0.05) if x in (0, 7, 8, 15) or y in (0, 7, 8, 15) else (1.0, 0.78, 0.35))

def face_img(name, rows, pal):
    return make_img(name, len(rows[0]), len(rows), lambda x, y: pal[rows[y][x]])

GP = {"H": (0.035, 0.03, 0.035), "s": (0.93, 0.80, 0.71), "w": (0.97, 0.97, 0.97), "b": (0.42, 0.24, 0.12),
      "o": (0.55, 0.38, 0.30), "m": (0.45, 0.16, 0.16), "k": (0.10, 0.06, 0.06), "t": (0.45, 0.75, 1.0), "r": (0.95, 0.55, 0.55)}
GIRL = {
 "n":   ["HHHHHHHH", "HHHssHHH", "Hsssssss", "HwbssbwH", "swbssbws", "sossssss", "sssmmsos", "ssssssss"],
 "ang": ["HHHHHHHH", "HHHssHHH", "HkksskkH", "HwbssbwH", "swbssbws", "sossssos", "ssmmmmss", "smssssms"],
 "cry": ["HHHHHHHH", "HHHssHHH", "Hkssssks", "Hsssssss", "skksskks", "stossots", "stmmmmts", "stssssts"],
 "sho": ["HHHHHHHH", "HkkssHkk", "Hsssssss", "HwwsswwH", "swbssbws", "sossssos", "ssmkkmss", "ssmmmmss"],
 "hap": ["HHHHHHHH", "HHHssHHH", "Hsssssss", "Hsbssbss", "sbsbbsbs", "srossors", "smssssms", "ssmmmmss"],
}
BP = {"C": (0.60, 0.24, 0.07), "s": (0.88, 0.68, 0.52), "w": (0.97, 0.97, 0.97), "g": (0.20, 0.45, 0.20),
      "f": (0.70, 0.42, 0.28), "m": (0.40, 0.14, 0.12), "k": (0.12, 0.07, 0.05)}
BOY = {
 "n":   ["CCCCCCCC", "CsCCsCCC", "ssssssss", "swgssgws", "sfssssfs", "ssssssss", "sssmmsss", "ssssssss"],
 "lau": ["CCCCCCCC", "CsCCsCCC", "ssssssss", "skksskks", "sfssssfs", "smmmmmms", "smwwwwms", "ssmmmmss"],
 "sho": ["CCCCCCCC", "CkkCCkkC", "ssssssss", "swwsswws", "swgssgws", "sfssssfs", "ssmkkmss", "ssmmmmss"],
 "ang": ["CCCCCCCC", "CsCCsCCC", "skksskks", "swgssgws", "sfssssfs", "ssssssss", "ssmmmmss", "smssssms"],
 "hap": ["CCCCCCCC", "CsCCsCCC", "ssssssss", "sgssssgs", "gsgffgsg", "ssssssss", "smssssms", "ssmmmmss"],
}
CP = {"g": (0.30, 0.68, 0.25), "k": (0.02, 0.04, 0.02)}
CREEPER = ["gggggggg", "gggggggg", "gkkggkkg", "gkkggkkg", "gggkkggg", "ggkkkkgg", "ggkkkkgg", "ggkggkgg"]
FP = {"g": (0.40, 0.72, 0.28), "k": (0.05, 0.05, 0.03), "d": (0.25, 0.55, 0.15), "o": (0.90, 0.48, 0.06)}
FAKE = ["gggogggg", "ggggggog", "gkkggkkg", "gkkdgkkg", "gdgkkggg", "ggkkkkgd", "gdkkkkgg", "ggkdgkgg"]
HP = {"w": (0.95, 0.95, 0.94), "k": (0.35, 0.35, 0.38), "r": (0.70, 0.15, 0.15)}
GHAST = ["wwwwwwww", "wwwwwwww", "wkkwwkkw", "wwwwwwww", "wrwwwwrw", "wrwkkwrw", "wwwkkwww", "wwwwwwww"]
PP = {"p": (0.95, 0.62, 0.62), "k": (0.05, 0.05, 0.05), "w": (0.97, 0.97, 0.97), "n": (0.85, 0.45, 0.50), "d": (0.55, 0.25, 0.30)}
PIG = ["pppppppp", "pppppppp", "pwkppkwp", "pppppppp", "ppnnnnpp", "ppndndpp", "ppnnnnpp", "pppppppp"]

# emote icons: 12x12 bubble, dark border, white fill, 8x8 glyph in center
GLYPH = {
 "exc": ["...rr...", "...rr...", "...rr...", "...rr...", "...rr...", "........", "...rr...", "...rr..."],
 "que": ["..bbbb..", ".bb..bb.", ".....bb.", "....bb..", "...bb...", "...bb...", "........", "...bb..."],
 "heart": ["........", ".rr..rr.", "rrrrrrrr", "rrrrrrrr", ".rrrrrr.", "..rrrr..", "...rr...", "........"],
 "broken": ["........", ".rr..rr.", "rrrwrrrr", "rrrrwrrr", ".rrwrrr.", "..rrwr..", "...rr...", "........"],
 "anger": [".rr..rr.", "rr....rr", "r......r", "........", "........", "r......r", "rr....rr", ".rr..rr."],
 "laugh": ["..yyyy..", ".yyyyyy.", "yykyykyy", "yyyyyyyy", "ykyyyyky", "yykkkkyy", ".yyyyyy.", "..yyyy.."],
 "dizzy": ["..y..y..", ".yyy.yyy", "..y..y..", "........", "...kk...", "..k..k..", "..k.kk..", "...k...."],
 "note": ["....kkk.", "....k.kk", "....k...", "....k...", "..kkk...", ".kkkk...", ".kkk....", "........"],
}
GC = {"r": (0.92, 0.12, 0.10, 1), "b": (0.15, 0.35, 0.95, 1), "y": (1.0, 0.82, 0.10, 1), "k": (0.05, 0.05, 0.05, 1), "w": (0.97, 0.97, 0.97, 1)}
def emote_img(name):
    g = GLYPH[name]
    def f(x, y):
        corner = (x in (0, 11) and y in (0, 1, 10, 11)) or (y in (0, 11) and x in (0, 1, 10, 11))
        if corner: return (0, 0, 0, 0)
        if x in (0, 11) or y in (0, 11) or (x in (1, 10) and y in (1, 10)): return (0.08, 0.08, 0.08, 1)
        if 2 <= x <= 9 and 2 <= y <= 9:
            c = g[y - 2][x - 2]
            if c != ".": return GC[c]
        return (0.97, 0.97, 0.97, 1)
    return make_img("emo_" + name, 12, 12, f, alpha=True)

# ---------------- materials ----------------
def mat_box(name, img, emit=0.0, rough=0.9):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    bsdf = N["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = rough
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.name = "MAP"
    tx = N.new("ShaderNodeTexImage"); tx.image = img; tx.interpolation = "Closest"; tx.projection = "BOX"
    L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], tx.inputs["Vector"])
    L.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    L.new(tx.outputs["Color"], bsdf.inputs["Emission Color"]); bsdf.inputs["Emission Strength"].default_value = emit
    return m

def mat_uv(name, img, emit=0.0, alpha=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N = m.node_tree.nodes; L = m.node_tree.links; bsdf = N["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = 0.9
    tx = N.new("ShaderNodeTexImage"); tx.image = img; tx.interpolation = "Closest"
    L.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    if emit:
        L.new(tx.outputs["Color"], bsdf.inputs["Emission Color"]); bsdf.inputs["Emission Strength"].default_value = emit
    if alpha:
        L.new(tx.outputs["Alpha"], bsdf.inputs["Alpha"])
    return m

def mat_flat(name, col, emit=0.0, rough=0.6, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = emit
    return m

M = {k: mat_box(k, T[k]) for k in ["grass", "dirt", "planks", "cobble", "bark", "leaves", "tnt", "stripe", "knit", "pants",
                                   "skin", "hair", "bskin", "bhair", "hood", "jeans", "cap", "creep", "hay", "paint",
                                   "pumpkin", "pig", "iron", "ghast", "sand"]}
M["braidk"] = mat_box("braidk", T["braidk"], rough=0.6)
M["lava"] = mat_box("lava", T["lava"], emit=0.55)
M["window"] = mat_box("window", T["window"], emit=0.0)
M["gold"] = mat_flat("gold", (1.0, 0.66, 0.08), emit=0.18, rough=0.3, metal=0.7)
M["goldin"] = mat_flat("goldin", (1.0, 0.85, 0.45), emit=0.15)
M["stem"] = mat_flat("stem", (0.30, 0.18, 0.06))
M["leaf"] = mat_flat("leafg", (0.15, 0.6, 0.12))
M["black"] = mat_flat("black", (0.03, 0.03, 0.03))
M["white"] = mat_flat("white", (0.95, 0.95, 0.95))
M["string"] = mat_flat("string", (0.9, 0.9, 0.9), emit=0.3)
M["rod"] = mat_flat("rod", (0.35, 0.22, 0.08))
M["spark"] = mat_flat("spark", (1.0, 0.85, 0.3), emit=6.0)
M["fire"] = mat_flat("fire", (1.0, 0.5, 0.1), emit=8.0)
M["smoke"] = mat_flat("smoke", (0.25, 0.25, 0.27), rough=1.0)
M["tear"] = mat_flat("tear", (0.45, 0.75, 1.0), emit=1.5)
M["torch"] = mat_flat("torchhead", (1.0, 0.75, 0.3), emit=0.0)
M["potion"] = mat_flat("potion", (1.0, 0.45, 0.10), emit=2.0)
M["blast"] = mat_flat("blast", (1.0, 0.45, 0.08), emit=3.5)
M["blastc"] = mat_flat("blastc", (1.0, 0.85, 0.4), emit=6.0)
M["scorch"] = mat_flat("scorch", (0.02, 0.02, 0.02), rough=1.0)
M["rail"] = mat_flat("rail", (0.45, 0.45, 0.48), rough=0.4, metal=0.8)
M["flowerR"] = mat_flat("flowerR", (0.9, 0.1, 0.1)); M["flowerY"] = mat_flat("flowerY", (1.0, 0.85, 0.1))
EMO = {k: mat_uv("emo_" + k, emote_img(k), emit=1.2, alpha=True) for k in GLYPH}

# ---------------- geometry helpers ----------------
def box(name, size, loc, mat, parent=None, anchor="c", rot=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    sx, sy, sz = size; oz = {"c": 0, "top": -sz / 2, "bot": sz / 2}[anchor]
    v = [(x * sx / 2, y * sy / 2, z * sz / 2 + oz) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me.from_pydata(v, [], f); me.update()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ob.data.materials.append(mat)
    if parent: ob.parent = parent
    ob.location = loc; ob.rotation_euler = rot
    return ob

def face_plane(name, w, loc, mat, parent, h=None):
    me = bpy.data.meshes.new(name)
    a = w / 2; b = (h or w) / 2
    me.from_pydata([(-a, 0, -b), (a, 0, -b), (a, 0, b), (-a, 0, b)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate([(1, 0), (0, 0), (0, 1), (1, 1)]): uv.data[i].uv = c
    me.update()
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ob.data.materials.append(mat); ob.parent = parent; ob.location = loc
    return ob

def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e)
    if parent: e.parent = parent
    e.location = loc; e.rotation_euler = rot
    return e

def light(name, kind, loc, energy, col, size=0.1):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = col
    if kind != "SUN": ld.shadow_soft_size = size
    lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo); lo.location = loc
    return lo

# ---------------- characters ----------------
def faces_for(name, head, table, pal):
    fs = {}
    for k, rows in table.items():
        fs[k] = face_plane(name + "_face_" + k, 8 * P, (0, 4 * P + 0.003, 4 * P), mat_uv(name + "_f_" + k, face_img(name + k, rows, pal)), head)
        fs[k].hide_render = (k != "n")
    return fs

def human(name, kind, loc, rotz):
    root = empty(name, loc, (0, 0, rotz))
    if kind == "girl": skin, shirt, pants, armm = M["skin"], M["knit"], M["pants"], M["knit"]
    else: skin, shirt, pants, armm = M["bskin"], M["hood"], M["jeans"], M["hood"]
    pt = {"root": root}
    hip = empty(name + "_hip", (0, 0, 12 * P), parent=root); pt["hip"] = hip   # bending point for lean/sit
    for side, sx in (("L", 2), ("R", -2)):
        pt["leg" + side] = box(name + "_leg" + side, (4 * P, 4 * P, 12 * P), (sx * P, 0, 12 * P), pants, root, "top")
        box(name + "_shoe" + side, (4.1 * P, 4.4 * P, 2 * P), (0, 0.2 * P, -11 * P), M["white"] if kind == "boy" else M["black"], pt["leg" + side])
    body = box(name + "_body", (8 * P, 4 * P, 12 * P), (0, 0, 6 * P), shirt, hip); pt["body"] = body
    for side, sx in (("L", 6), ("R", -6)):
        arm = box(name + "_arm" + side, (4 * P, 4 * P, 12 * P), (sx * P, 0, 12 * P), armm, hip, "top")
        box(name + "_hand" + side, (4.02 * P, 4.02 * P, 3 * P), (0, 0, -10.5 * P), skin, arm)
        pt["arm" + side] = arm
    head = box(name + "_head", (8 * P, 8 * P, 8 * P), (0, 0, 12 * P), skin, hip, "bot"); pt["head"] = head
    if kind == "girl":
        fs = faces_for(name, head, GIRL, GP)
        Hm = M["hair"]
        box(name + "_hairTop", (8.6 * P, 8.6 * P, 1 * P), (0, 0, 8.4 * P), Hm, head)
        box(name + "_hairBack", (8.6 * P, 1 * P, 16 * P), (0, -4.4 * P, 0.5 * P), Hm, head)
        for sx in (4.4, -4.4):
            box(name + "_hairSide", (1 * P, 8.0 * P, 10 * P), (sx * P, -0.3 * P, 4 * P), Hm, head)
        for sx in (3.6, -3.6):
            box(name + "_braid", (1.5 * P, 1.5 * P, 13 * P), (sx * P, 2.9 * P, 4.5 * P), Hm, hip)
            for k in range(5):
                box(name + "_braidKnot", (2.1 * P, 2.1 * P, 1.4 * P), (sx * P, 2.9 * P, (9.5 - k * 2.8) * P), M["braidk"], hip)
            box(name + "_braidTie", (1.9 * P, 1.9 * P, 0.8 * P), (sx * P, 2.9 * P, -2.8 * P), M["black"], hip)
            box(name + "_braidTip", (2.2 * P, 2.2 * P, 1.6 * P), (sx * P, 2.9 * P, -4.0 * P), M["braidk"], hip)
    else:
        fs = faces_for(name, head, BOY, BP)
        Hm = M["bhair"]
        box(name + "_hairTop", (8.6 * P, 8.6 * P, 1.6 * P), (0, 0, 8.6 * P), Hm, head)
        box(name + "_hairBack", (8.6 * P, 1 * P, 7 * P), (0, -4.4 * P, 5 * P), Hm, head)
        for sx in (4.4, -4.4):
            box(name + "_hairSide", (1 * P, 7 * P, 4 * P), (sx * P, -0.5 * P, 6.5 * P), Hm, head)
        box(name + "_tuft", (2 * P, 2 * P, 1.5 * P), (1.5 * P, 1 * P, 9.8 * P), Hm, head)
        cap = box(name + "_cap", (9 * P, 9 * P, 2.2 * P), (0, 0, 8.9 * P), M["cap"], head)
        box(name + "_brim", (9 * P, 4 * P, 0.7 * P), (0, 6 * P, -0.8 * P), M["cap"], cap)
        pt["cap"] = cap
        box(name + "_hoodstr", (0.6 * P, 0.4 * P, 4 * P), (1.5 * P, 2.1 * P, 2 * P), M["white"], body)
        box(name + "_hoodstr2", (0.6 * P, 0.4 * P, 4 * P), (-1.5 * P, 2.1 * P, 2 * P), M["white"], body)
    pt["faces"] = fs
    return pt

def creeper(name, loc, rotz, fake=False):
    root = empty(name, loc, (0, 0, rotz)); pt = {"root": root}
    skin = M["paint"] if fake else M["creep"]
    for i, (sx, sy) in enumerate(((2, 2), (-2, 2), (2, -2), (-2, -2))):
        pt["leg%d" % i] = box(name + "_leg%d" % i, (4 * P, 4 * P, 6 * P), (sx * P, sy * P, 6 * P), M["hay"] if fake else skin, root, "top")
    body = box(name + "_body", (8 * P, 4 * P, 12 * P), (0, 0, 12 * P), M["hay"] if fake else skin, root, "bot"); pt["body"] = body
    head = box(name + "_head", (8 * P, 8 * P, 8 * P), (0, 0, 24 * P), M["pumpkin"] if fake else skin, root, "bot"); pt["head"] = head
    face_plane(name + "_face", 8 * P, (0, 4 * P + 0.003, 4 * P), mat_uv(name + "_fm", face_img(name, FAKE if fake else CREEPER, FP if fake else CP)), head)
    if fake: box(name + "_stem", (1.5 * P, 1.5 * P, 2 * P), (0, 0, 9 * P), M["stem"], head)
    return pt

def pig(name, loc, rotz):
    root = empty(name, loc, (0, 0, rotz)); pt = {"root": root}
    body = box(name + "_body", (10 * P, 16 * P, 8 * P), (0, 0, 10 * P), M["pig"], root)
    for i, (sx, sy) in enumerate(((3, 5), (-3, 5), (3, -5), (-3, -5))):
        pt["leg%d" % i] = box(name + "_leg%d" % i, (4 * P, 4 * P, 6 * P), (sx * P, sy * P, 6 * P), M["pig"], root, "top")
    head = box(name + "_head", (8 * P, 8 * P, 8 * P), (0, 10 * P, 11 * P), M["pig"], root); pt["head"] = head
    face_plane(name + "_face", 8 * P, (0, 4 * P + 0.003, 0), mat_uv(name + "_fm", face_img(name, PIG, PP)), head)
    box(name + "_snout", (4 * P, 1 * P, 3 * P), (0, 4.5 * P, -1.5 * P), M["pig"], head)
    return pt

# ---------------- world ----------------
# ground with holes: lava pit, prank-4 hole, ravine
HOLES = [(2, 5, -1.5, 1.5), (-19.4, -18.6, 1.6, 2.4), (26, 34, -26.5, -20.5)]
GX0, GX1, GY0, GY1 = -40, 40, -95, 40
xs = sorted(set([GX0, GX1] + [h[0] for h in HOLES] + [h[1] for h in HOLES]))
for i in range(len(xs) - 1):
    xa, xb = xs[i], xs[i + 1]
    hs = sorted([h for h in HOLES if h[0] <= xa and h[1] >= xb], key=lambda h: h[2])
    ya = GY0
    for h in hs:
        if h[2] > ya: box("ground", (xb - xa, h[2] - ya, 1.0), ((xa + xb) / 2, (ya + h[2]) / 2, -0.5), M["grass"])
        ya = h[3]
    box("ground", (xb - xa, GY1 - ya, 1.0), ((xa + xb) / 2, (ya + GY1) / 2, -0.5), M["grass"])
box("pitN", (3, 0.02, 1.0), (3.5, 1.49, -0.5), M["dirt"]); box("pitS", (3, 0.02, 1.0), (3.5, -1.49, -0.5), M["dirt"])
box("pitW", (0.02, 3, 1.0), (2.01, 0, -0.5), M["dirt"]); box("pitE", (0.02, 3, 1.0), (4.99, 0, -0.5), M["dirt"])
# prank-4 hole (0.8 x 0.8, 1.7 deep) and its fake grass cover
for (sx, sy, w, d) in ((-19.0, 2.39, 0.8, 0.02), (-19.0, 1.61, 0.8, 0.02), (-19.39, 2.0, 0.02, 0.8), (-18.61, 2.0, 0.02, 0.8)):
    box("holew", (w, d, 1.8), (sx, sy, -0.9), M["dirt"])
box("holeb", (0.8, 0.8, 0.1), (-19.0, 2.0, -1.8), M["dirt"])
hcover = box("hcover", (0.8, 0.8, 0.05), (-19.0, 2.0, -0.02), M["grass"])
# ravine with lava far below
for (sx, sy, w, d) in ((30, -20.51, 8, 0.02), (30, -26.49, 8, 0.02), (26.01, -23.5, 0.02, 6), (33.99, -23.5, 0.02, 6)):
    box("ravw", (w, d, 5.0), (sx, sy, -2.5), M["cobble"])
box("ravlava", (8, 6, 0.5), (30, -23.5, -4.6), M["lava"])
ravL = light("ravL", "POINT", (30, -23.5, -3.0), 900, (1.0, 0.45, 0.1), 2.0)
lava = box("lava", (3, 3, 1.0), (3.5, 0, -1.05), M["lava"])
lavaL = light("lavaL", "POINT", (3.5, 0, 0.2), 120, (1.0, 0.45, 0.1), 1.2)

# market stall
box("counter", (3.0, 1.0, 1.0), (0, 1.6, 0.5), M["planks"])
for sx in (-1.4, 1.4):
    box("post", (0.15, 0.15, 2.6), (sx, 1.2, 1.3), M["bark"]); box("post", (0.15, 0.15, 2.6), (sx, 2.0, 1.3), M["bark"])
box("awning", (3.4, 1.6, 0.12), (0, 1.3, 2.62), M["stripe"], rot=(R(-12), 0, 0))
box("crate", (0.8, 0.8, 0.8), (-2.2, 2.1, 0.4), M["planks"]); box("crate", (0.6, 0.6, 0.6), (-2.1, 2.2, 1.1), M["planks"])
box("hayb", (1, 1, 1), (2.3, 2.6, 0.5), M["hay"])

# golden apple + halves
apple = empty("apple", (0, 1.55, 1.18))
box("appleB", (0.30, 0.30, 0.28), (0, 0, 0), M["gold"], apple)
box("appleS", (0.04, 0.04, 0.10), (0, 0, 0.18), M["stem"], apple)
box("appleL", (0.10, 0.03, 0.06), (0.06, 0, 0.20), M["leaf"], apple)
appleL = light("appleGlow", "POINT", (0, 0, 0.3), 6, (1.0, 0.8, 0.3), 0.1); appleL.parent = apple
halves = []
for i, sx in enumerate((-1, 1)):
    h = empty("half%d" % i, (0, 0, -10))
    box("halfB", (0.15, 0.30, 0.28), (0, 0, 0), M["gold"], h)
    box("halfIn", (0.005, 0.26, 0.24), (-sx * 0.076, 0, 0), M["goldin"], h)
    halves.append(h)

# houses
def house(cx, cy, rz=0):
    o = empty("house", (cx, cy, 0), (0, 0, rz))
    box("hwall", (5, 5, 3.5), (0, 0, 1.75), M["planks"], o)
    for sx in (-2.5, 2.5):
        for sy in (-2.5, 2.5): box("hlog", (0.5, 0.5, 3.6), (sx, sy, 1.8), M["bark"], o)
    for k in range(3):
        box("hroof", (6 - k * 2, 6, 0.6), (0, 0, 3.8 + k * 0.6), M["cobble"], o)
    box("hdoor", (1.0, 0.1, 2.0), (0, -2.52, 1.0), M["planks"], o)
    for sx in (-1.6, 1.6): box("hwin", (0.9, 0.1, 0.9), (sx, -2.52, 2.0), M["window"], o)
house(-9, 6, R(10)); house(-14, -6, R(-80)); house(10, 14, R(190)); house(-4, 16, R(175))
def tree(x, y, hgt=4):
    for z in range(hgt): box("trunk", (0.8, 0.8, 1), (x, y, z + 0.5), M["bark"])
    box("canopy", (3.2, 3.2, 2), (x, y, hgt + 0.5), M["leaves"]); box("canopy", (1.8, 1.8, 1), (x, y, hgt + 2), M["leaves"])
for (x, y, h) in [(7.5, 8.8, 4), (-6, -10, 5), (16, 2, 4), (-18, 8, 5), (2, 22, 4), (14, -12, 5), (-12, 20, 4), (20, 20, 5),
                  (-24, -4, 4), (6, -20, 4), (-8, -30, 5), (18, -40, 4), (4, -50, 5), (22, -58, 4), (0, -70, 5), (24, -75, 4), (-6, -60, 4)]:
    tree(x, y, h)
for i in range(30):
    x, y = random.uniform(-15, 15), random.uniform(-12, 18)
    if -2 < x < 6 and -3 < y < 3: continue
    box("flower", (0.12, 0.12, 0.12), (x, y, 0.25), M["flowerR"] if i % 2 else M["flowerY"])
    box("fstem", (0.03, 0.03, 0.2), (x, y, 0.1), M["leaf"])
# distant hills for the dawn shot
for i in range(14):
    box("hill", (random.uniform(6, 14), 6, random.uniform(2, 6)), (random.uniform(-30, 40), random.uniform(-92, -85), 1), M["grass"])

# torches (light on at dusk)
TORCH_LIGHTS = []
for (x, y) in [(-1.8, 0.8), (1.7, 2.6), (0.5, 8.0), (6.2, 6.0), (-3.2, -3.0), (-8, 3.2), (9.8, -2.0), (-3.5, 4.0), (-9.8, -15.8), (-13.8, -15.8), (-17.3, 3.4), (-20.6, 0.4), (-15.8, 3.2), (-13.2, -11.0)]:
    box("tpost", (0.12, 0.12, 1.5), (x, y, 0.75), M["bark"]); box("thead", (0.16, 0.16, 0.2), (x, y, 1.6), M["torch"])
    TORCH_LIGHTS.append(light("torchL", "POINT", (x, y, 1.9), 0, (1.0, 0.6, 0.25), 0.15))

# cobble pillar + fishing rod prop (prank 2)
for z in range(3): box("pillar", (1, 1, 1), (-6, -6, z + 0.5), M["cobble"])

# rail line along x=12 from y=6 to y=-66
for k in range(0, 145):
    y = 6 - k * 0.5
    box("tie", (1.0, 0.18, 0.06), (12, y, 0.03), M["planks"])
for sx in (11.75, 12.25): box("rail", (0.06, 72, 0.06), (sx, 6 - 36, 0.09), M["rail"])
cart = empty("cart", (12, 4, 0.12))
box("cfloor", (1.0, 1.4, 0.08), (0, 0, 0.12), M["iron"], cart)
for sx in (-0.48, 0.48): box("cside", (0.05, 1.4, 0.55), (sx, 0, 0.42), M["iron"], cart)
for sy in (-0.68, 0.68): box("cend", (1.0, 0.05, 0.55), (0, sy, 0.42), M["iron"], cart)
for sx in (-0.5, 0.5):
    for sy in (-0.45, 0.45): box("wheel", (0.05, 0.22, 0.22), (sx, sy, 0.05), M["black"], cart)
tntO = box("tnt", (0.55, 0.55, 0.55), (0, -0.35, 0.45), M["tnt"], cart)
tntM = M["tnt"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]

# hurdle hay bale for the race
box("hurdle", (0.8, 0.8, 0.8), (-7.0, 0.6, 0.4), M["hay"])
# prank-3 sand trap at (-12,-14): plate, scaffold, 16 sand blocks
box("plate", (0.7, 0.7, 0.05), (-12, -14, 0.025), M["cobble"])
for sx in (-0.75, 0.75):
    for sy in (-0.75, 0.75): box("scaf", (0.12, 0.12, 3.0), (-12 + sx, -14 + sy, 1.5), M["bark"])
platf = box("platf", (1.7, 1.7, 0.12), (-12, -14, 3.0), M["planks"])
SAND = []
for lay in range(2):
    for ox in (-0.75, 0, 0.75):
        for oy in (-0.75, 0, 0.75):
            if ox == 0 and oy == 0: continue
            b = box("sand", (0.75, 0.75, 0.75), (-12 + ox, -14 + oy, 3.45 + lay * 0.75), M["sand"])
            SAND.append((b, ox, oy, lay))
box("hideb", (1.0, 1.0, 1.0), (-15.0, -15.4, 0.5), M["hay"])
# second rail line at x=30 (ravine chase), gap over the ravine
for k in range(0, 112):
    y = 40 - k * 1.0
    if -26.6 < y < -20.4: continue
    box("tie2", (1.0, 0.18, 0.06), (30, y, 0.03), M["planks"])
for (ya, yb) in ((40, -20.5), (-26.5, -72)):
    for sx in (29.75, 30.25): box("rail2", (0.06, ya - yb, 0.06), (sx, (ya + yb) / 2, 0.09), M["rail"])
for (x, y) in [(28.4, 10), (31.6, -5), (28.4, -19.5), (31.6, -27.5), (28.4, -40)]:
    box("tpost", (0.12, 0.12, 1.5), (x, y, 0.75), M["bark"]); box("thead", (0.16, 0.16, 0.2), (x, y, 1.6), M["torch"])
    TORCH_LIGHTS.append(light("torchL", "POINT", (x, y, 1.9), 0, (1.0, 0.6, 0.25), 0.15))
SPARK = [box("spark", (0.05, 0.05, 0.05), (0, 0, -30), M["spark"]) for _ in range(14)]

# characters
girl = human("girl", "girl", (-7, 0.6, 0), R(-90))
boy = human("boy", "boy", (5.5, 5, 0), R(90))
fakec = creeper("fake", (6.0, 7.8, 0), R(90), fake=True)
realc = creeper("creeper", (-5, 6, 0), R(-120))
army = [creeper("army%d" % i, (-6 + i * 1.6 + random.uniform(-0.4, 0.4), 16 + random.uniform(-2, 2), 0), R(-150)) for i in range(8)]
piggy = pig("pig", (14, -64.5, 0), R(90))
for c in army: c["root"].location.z = -10  # hidden below ground until needed (also hide_render keyed)

ghast = empty("ghast", (-6, -4.5, 7))
box("gbody", (1.4, 1.4, 1.4), (0, 0, 0), M["ghast"], ghast)
face_plane("gface", 1.4, (0, 0.703, 0), mat_uv("gfm", face_img("ghastface", GHAST, HP)), ghast)
for i in range(9):
    box("gtent", (0.12, 0.12, random.uniform(0.6, 1.1)), ((i % 3 - 1) * 0.45, (i // 3 - 1) * 0.45, -0.7), M["ghast"], ghast, "top")
rod = box("rod", (0.05, 0.05, 2.2), (0, 0, 0), M["rod"], boy["armR"], "bot")
rod.location = (0, 0, -11 * P); rod.rotation_euler = (R(0), 0, 0); rod.hide_render = True
stringO = box("string", (0.015, 0.015, 1.0), (-6, -4.5, 8), M["string"], anchor="top")
bottle = empty("bottle", (0, 0, -12 * P), parent=boy["armL"])
box("bot1", (0.12, 0.12, 0.16), (0, 0, -0.06), M["potion"], bottle); box("bot2", (0.05, 0.05, 0.08), (0, 0, 0.06), M["white"], bottle)

# lava cap prop, tears, splash, sparks, smoke, debris, explosion
lcap = empty("lcap", (3.3, 0.2, -0.47), (R(8), R(-6), R(30)))
box("lc1", (9 * P, 9 * P, 2.2 * P), (0, 0, 0), M["cap"], lcap); box("lc2", (9 * P, 4 * P, 0.7 * P), (0, 6 * P, -0.8 * P), M["cap"], lcap)
splash = [box("splash", (0.09, 0.09, 0.09), (3, 0, -0.5), M["fire"]) for _ in range(16)]
smoke = [box("smoke", (0.25, 0.25, 0.25), (3, 0, -0.5), M["smoke"]) for _ in range(10)]
tears = [box("tear", (0.035, 0.02, 0.05), (0, 0, 0), M["tear"], girl["head"]) for _ in range(6)]
aura = [box("aura", (0.06, 0.06, 0.06), (0, 0, 0), M["potion"], boy["hip"]) for _ in range(8)]
debris = [box("debris", (0.3, 0.3, 0.3), (0, 0, 0), M["dirt"] if i % 2 else M["grass"]) for i in range(18)]
blast = empty("blast", (0, 0, -20))
for i in range(9):
    s_ = random.uniform(0.35, 0.6)
    box("blastp", (s_, s_, s_), (random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), random.uniform(-0.25, 0.3)),
        M["blastc"] if i < 2 else M["blast"], blast, rot=(R(random.uniform(0, 90)), R(random.uniform(0, 90)), 0))
cartL = light("cartL", "POINT", (0, 0, 2.6), 0, (1.0, 0.85, 0.7), 1.0); cartL.parent = cart
blastL = light("blastL", "POINT", (0, 0, -20), 0, (1.0, 0.85, 0.6), 1.0)
scorch = box("scorch", (2.6, 2.6, 0.01), (-1.6, 3.4, 0.005), M["scorch"])

# sun / moon, sky
sun = light("sun", "SUN", (0, 0, 20), 3.5, (1.0, 0.95, 0.85)); sun.data.angle = R(3)
sun.rotation_euler = (R(40), R(15), R(30))
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True
BG = wd.node_tree.nodes["Background"]
BG.inputs["Color"].default_value = (0.42, 0.62, 1.0, 1); BG.inputs["Strength"].default_value = 1.0

# camera
cd = bpy.data.cameras.new("cam"); cd.lens = 28; cd.clip_end = 300
cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = empty("tgt", (0, 1, 1))
c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"

sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMP
sc.cycles.use_denoising = True
try: sc.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception: pass
sc.cycles.max_bounces = int(os.environ.get("BOUNCES", "3"))
sc.cycles.volume_step_rate = float(os.environ.get("VSTEP", "4"))
sc.cycles.use_adaptive_sampling = True
sc.render.resolution_x = RX; sc.render.resolution_y = RY; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = 0.3

exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vx_apple_anim.py")).read())

FR = os.environ.get("FRAMES", "")
frames = [int(v) for v in FR.split(",")] if FR else list(range(int(os.environ.get("START", "1")), int(os.environ.get("END", "1")) + 1))
os.makedirs(OUT, exist_ok=True)
for f in frames:
    sc.frame_set(f)
    sc.render.filepath = os.path.join(OUT, "%04d.png" % f)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print("FRAME %d RENDER_SECONDS %.1f" % (f, time.time() - t0), flush=True)
