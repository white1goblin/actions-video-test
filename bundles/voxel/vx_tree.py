# "The Treehouse" - 3:30 voxel short (5040 frames @ 24 fps). Blender 4.3, Cycles.
# blender -b -P vx_tree.py -- OUTDIR   (env FRAMES=1,2,3 or START/END; SAMP, RX, RY, BOUNCES, VSTEP)
# Files: vx_tree.py (core: textures, materials, rigs, render loop, HUD post pass)
#        vx_tree_world.py (sets A/B/C, treehouse, sign, slime, centipede, POV hands, card)
#        vx_tree_shots.py (per-frame direction of all 18 shots: cameras, poses, faces, hearts)
# Everything is evaluated procedurally per frame (apply(f)), no keyframes, so any frame renders standalone.
import bpy, math, random, sys, os, time

P = 1.0 / 16.0
R = math.radians
random.seed(23)
HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/tmp/tree"
SAMP = int(os.environ.get("SAMP", "16"))
RX = int(os.environ.get("RX", "1280")); RY = int(os.environ.get("RY", "720"))
FPS = 24; NFRAMES = 5040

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
    if y % 4 == 3: return (0.30, 0.19, 0.08)
    return (0.66 + v + n, 0.46 + v * 0.8 + n, 0.24 + v * 0.6 + n)

def stone(x, y):
    n = (random.random() - 0.5) * 0.10
    b = 0.50 if ((x // 5 + y // 4) % 3) else 0.42
    return (b + n, b + n, b * 1.02 + n)

def ore(x, y):
    r = random.random()
    if 5 <= x <= 7 and 6 <= y <= 8 and r < 0.8: return (0.10, 0.10, 0.10)
    if 10 <= x <= 12 and 2 <= y <= 3 and r < 0.8: return (0.85, 0.62, 0.45)
    return stone(x, y)

def bark(x, y):
    n = (random.random() - 0.5) * 0.05
    b = 0.36 if x % 3 else 0.26
    return (b + n, b * 0.72 + n, b * 0.42 + n)

def rust(x, y):
    r = random.random(); n = (random.random() - 0.5) * 0.06
    if r < 0.18: return (0.42 + n, 0.40 + n, 0.38 + n)
    if r < 0.55: return (0.62 + n, 0.30 + n, 0.10 + n)
    return (0.45 + n, 0.20 + n, 0.08 + n)

def gravel(x, y):
    r = random.random(); n = (random.random() - 0.5) * 0.08
    b = 0.62 if r < 0.3 else (0.40 if r < 0.6 else 0.52)
    return (b + n, b * 0.97 + n, b * 0.95 + n)

TX = {}
TX["grass"] = make_img("grass", 16, 16, speck((0.34, 0.72, 0.16), (0.44, 0.82, 0.22), 0.25, 0.06))
TX["dirt"] = make_img("dirt", 16, 16, speck((0.55, 0.38, 0.22), (0.42, 0.28, 0.15), 0.3, 0.05))
TX["planks"] = make_img("planks", 16, 16, planks)
TX["stone"] = make_img("stone", 16, 16, stone)
TX["ore"] = make_img("ore", 16, 16, ore)
TX["deep"] = make_img("deep", 16, 16, speck((0.26, 0.26, 0.29), (0.20, 0.20, 0.23), 0.35, 0.05))
TX["bark"] = make_img("bark", 16, 16, bark)
TX["leaves"] = make_img("leaves", 16, 16, speck((0.20, 0.60, 0.12), (0.12, 0.42, 0.07), 0.35, 0.05))
TX["rust"] = make_img("rust", 16, 16, rust)
TX["gravel"] = make_img("gravel", 16, 16, gravel)
TX["sand"] = make_img("sand", 16, 16, speck((0.90, 0.84, 0.60), (0.80, 0.72, 0.48), 0.3, 0.05))
TX["water"] = make_img("water", 16, 16, speck((0.16, 0.45, 0.92), (0.30, 0.62, 1.0), 0.2, 0.05))
TX["slime"] = make_img("slime", 16, 16, speck((0.45, 0.88, 0.35), (0.58, 0.95, 0.45), 0.2, 0.05))
TX["iron"] = make_img("iron", 16, 16, noisy((0.58, 0.59, 0.62), 0.06))
# character textures (same rigs/style as the apple short)
TX["knit"] = make_img("knit", 16, 16, lambda x, y: (0.86, 0.36, 0.52) if (x // 2 + y // 2) % 2 else (0.80, 0.30, 0.46))
TX["pants"] = make_img("pants", 16, 16, noisy((0.16, 0.16, 0.22), 0.03))
TX["skin"] = make_img("skin", 16, 16, noisy((0.93, 0.80, 0.71), 0.02))
TX["hair"] = make_img("hair", 16, 16, lambda x, y: (0.05, 0.04, 0.05) if (x + 2 * y) % 5 else (0.12, 0.10, 0.12))
TX["braidk"] = make_img("braidk", 16, 16, lambda x, y: (0.15, 0.12, 0.13) if (x + y) % 2 else (0.07, 0.06, 0.07))
TX["bskin"] = make_img("bskin", 16, 16, noisy((0.88, 0.68, 0.52), 0.02))
TX["bhair"] = make_img("bhair", 16, 16, lambda x, y: (0.66, 0.28, 0.08) if (x + y) % 3 else (0.50, 0.18, 0.05))
TX["hood"] = make_img("hood", 16, 16, noisy((0.15, 0.45, 0.85), 0.05))
TX["jeans"] = make_img("jeans", 16, 16, noisy((0.20, 0.24, 0.40), 0.05))
TX["cap"] = make_img("cap", 16, 16, noisy((0.90, 0.20, 0.10), 0.05))
TX["wet"] = make_img("wet", 16, 16, noisy((0.10, 0.32, 0.62), 0.05))

def face_img(name, rows, pal):
    for r_ in rows: assert len(r_) == len(rows[0]), (name, r_)
    return make_img(name, len(rows[0]), len(rows), lambda x, y: pal[rows[y][x]])

GP = {"H": (0.035, 0.03, 0.035), "s": (0.93, 0.80, 0.71), "w": (0.97, 0.97, 0.97), "b": (0.42, 0.24, 0.12),
      "o": (0.95, 0.55, 0.55), "m": (0.55, 0.16, 0.18), "k": (0.10, 0.06, 0.06), "t": (0.45, 0.75, 1.0), "r": (0.95, 0.55, 0.55)}
GIRL = {
 "n":     ["HHHHHHHH", "HHHssHHH", "Hsssssss", "HwbssbwH", "swbssbws", "sossssos", "sssmmsss", "ssssssss"],
 "ang":   ["HHHHHHHH", "HHHssHHH", "HkksskkH", "HwbssbwH", "swbssbws", "sossssos", "ssmmmmss", "smssssms"],
 "yell":  ["HHHHHHHH", "HHHssHHH", "HkksskkH", "HwbssbwH", "swbssbws", "sossssos", "ssmkkmss", "ssmmmmss"],
 "sho":   ["HHHHHHHH", "HkkssHkk", "Hsssssss", "HwwsswwH", "swbssbws", "sossssos", "ssmkkmss", "ssmmmmss"],
 "hap":   ["HHHHHHHH", "HHHssHHH", "Hsssssss", "Hsbssbss", "sbsbbsbs", "srossors", "smssssms", "ssmmmmss"],
 "lau":   ["HHHHHHHH", "HHHssHHH", "Hsssssss", "HkksskkH", "ssssssss", "sommmmos", "smkkkkms", "ssmmmmss"],
 "sad":   ["HHHHHHHH", "HHHssHHH", "Hsksskss", "HkksskkH", "swbssbws", "sossssos", "sssmmsss", "ssmssmss"],
 "smile": ["HHHHHHHH", "HHHssHHH", "Hsssssss", "HwbssbwH", "swbssbws", "sossssos", "smssssms", "ssmmmmss"],
 "cry":   ["HHHHHHHH", "HHHssHHH", "Hkssssks", "Hsssssss", "skksskks", "stossots", "stmmmmts", "stssssts"],
}
BP = {"C": (0.66, 0.28, 0.08), "s": (0.88, 0.68, 0.52), "w": (0.97, 0.97, 0.97), "g": (0.20, 0.45, 0.20),
      "f": (0.85, 0.48, 0.34), "m": (0.45, 0.13, 0.12), "k": (0.12, 0.07, 0.05)}
BOY = {
 "n":      ["CCCCCCCC", "CsCCsCCC", "ssssssss", "swgssgws", "sfssssfs", "ssssssss", "sssmmsss", "ssssssss"],
 "lau":    ["CCCCCCCC", "CsCCsCCC", "ssssssss", "skksskks", "sfssssfs", "smmmmmms", "smwwwwms", "ssmmmmss"],
 "sho":    ["CCCCCCCC", "CkkCCkkC", "ssssssss", "swwsswws", "swgssgws", "sfssssfs", "ssmkkmss", "ssmmmmss"],
 "ang":    ["CCCCCCCC", "CsCCsCCC", "skksskks", "swgssgws", "sfssssfs", "ssssssss", "ssmmmmss", "smssssms"],
 "yell":   ["CCCCCCCC", "CsCCsCCC", "skksskks", "swgssgws", "sfssssfs", "ssmmmmss", "smkkkkms", "ssmmmmss"],
 "scared": ["CkkCCkkC", "CsCCsCCC", "ssssssss", "swwsswws", "swgssgws", "sfssssfs", "sskkkkss", "sskmmkss"],
 "sad":    ["CCCCCCCC", "CsCCsCCC", "ssksskss", "skksskks", "swgssgws", "sfssssfs", "sssmmsss", "ssmssmss"],
 "hap":    ["CCCCCCCC", "CsCCsCCC", "ssssssss", "sgssssgs", "gsgffgsg", "ssssssss", "smssssms", "ssmmmmss"],
 "smug":   ["CCCCCCCC", "CsCCsCCC", "ssssskks", "skkssgws", "sfssssfs", "ssssssss", "ssssmmms", "sssmmsss"],
}

HEART_ROWS = [".kk...kk.", "kWRk.kRRk", "kWRRkRRRk", "kRRRRRRDk", ".kRRRRDk.", "..kRRDk..", "...kDk...", "....k...."]
HC = {"k": (0.12, 0.02, 0.03, 1), "R": (0.95, 0.10, 0.12, 1), "W": (1.0, 0.85, 0.85, 1), "D": (0.62, 0.04, 0.06, 1), ".": (0, 0, 0, 0)}
CRACK_ROWS = [".kk...kk.", "kWRk.kRRk", "kWRRkRRRk", "kRRkRRRDk", ".kRRkRDk.", "..kRkDk..", "...kDk...", "....k...."]
def big_crack():
    rows = [list("".join(c * 2 for c in r)) for r in HEART_ROWS for _ in (0, 1)]
    path = [(2, 9), (3, 9), (4, 8), (5, 8), (6, 9), (7, 10), (8, 10), (9, 9), (10, 8), (11, 8), (12, 9), (13, 9)]
    for (r, c) in path:
        for cc in (c - 1, c):
            if rows[r][cc] != ".": rows[r][cc] = "k"
        if c + 1 < 18 and rows[r][c + 1] not in ".k": rows[r][c + 1] = "W"
    return ["".join(r) for r in rows]
CRACK_ROWS = big_crack()
def sprite_img(name, rows, pal):
    return make_img(name, len(rows[0]), len(rows), lambda x, y: pal[rows[y][x]], alpha=True)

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

def mat_flat(name, col, emit=0.0, rough=0.6, metal=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = emit
    if alpha < 1.0: b.inputs["Alpha"].default_value = alpha
    return m

M = {k: mat_box(k, TX[k]) for k in ["grass", "dirt", "planks", "stone", "ore", "deep", "bark", "leaves", "rust", "gravel", "sand",
                                    "iron", "knit", "pants", "skin", "hair", "bskin", "bhair", "hood", "jeans", "cap", "wet"]}
M["braidk"] = mat_box("braidk", TX["braidk"], rough=0.6)
M["water"] = mat_box("water", TX["water"], emit=0.12, rough=0.15)
M["slime"] = mat_box("slime", TX["slime"], emit=0.15, rough=0.2)
M["slime"].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.72
M["slimein"] = mat_flat("slimein", (0.20, 0.62, 0.15), emit=0.1, rough=0.3)
M["black"] = mat_flat("black", (0.03, 0.03, 0.03))
M["void"] = mat_flat("void", (0.0, 0.0, 0.0), rough=1.0)
M["white"] = mat_flat("white", (0.95, 0.95, 0.95))
M["hand"] = mat_flat("hand", (0.97, 0.97, 0.97), emit=0.18, rough=0.8)
M["rail"] = mat_flat("rail", (0.50, 0.50, 0.53), rough=0.4, metal=0.8)
def mat_emit(name, col, strength):
    """pure emitter: no diffuse/specular, so nearby lights cannot wash it out to white"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N = m.node_tree.nodes; L = m.node_tree.links
    for n in list(N): N.remove(n)
    e = N.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*col, 1); e.inputs["Strength"].default_value = strength
    o = N.new("ShaderNodeOutputMaterial"); L.new(e.outputs["Emission"], o.inputs["Surface"])
    return m
M["lamp"] = mat_emit("lamp", (1.0, 0.30, 0.0), 0.7)    # AgX desaturates brights: push the hue to read as gold
M["glow"] = mat_emit("glow", (1.0, 0.34, 0.0), 0.95)
M["head"] = mat_flat("headl", (1.0, 0.88, 0.45), emit=12.0)
M["paper"] = mat_flat("paper", (0.92, 0.86, 0.66), rough=0.9)
M["ink"] = mat_flat("ink", (0.12, 0.06, 0.04), rough=0.9)
M["signink"] = mat_flat("signink", (0.05, 0.03, 0.02), rough=0.8)
M["flag"] = mat_flat("flag", (0.98, 0.80, 0.10), rough=0.8)
M["cardw"] = mat_flat("cardw", (1.0, 1.0, 1.0), emit=1.6, rough=1.0)
M["cardk"] = mat_flat("cardk", (0.02, 0.02, 0.03), rough=1.0)
M["flowerR"] = mat_flat("flowerR", (0.95, 0.12, 0.10)); M["flowerY"] = mat_flat("flowerY", (1.0, 0.85, 0.1))
M["dust"] = mat_flat("dust", (0.55, 0.52, 0.48), rough=1.0)
M["splash"] = mat_flat("splash", (0.75, 0.90, 1.0), emit=0.6)
M["heartspr"] = mat_uv("heartspr", sprite_img("heartspr", HEART_ROWS, HC), emit=2.0, alpha=True)
M["crackspr"] = mat_uv("crackspr", sprite_img("crackspr", CRACK_ROWS, HC), emit=2.0, alpha=True)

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

def text(name, body, size, mat, loc, rot=(R(90), 0, 0), parent=None):
    cu = bpy.data.curves.new(name, "FONT"); cu.body = body; cu.size = size
    cu.align_x = "CENTER"; cu.align_y = "CENTER"; cu.extrude = 0.004
    ob = bpy.data.objects.new(name, cu); sc.collection.objects.link(ob)
    ob.data.materials.append(mat)
    if parent: ob.parent = parent
    ob.location = loc; ob.rotation_euler = rot
    return ob

# ---------------- characters ----------------
def faces_for(name, head, table, pal):
    fs = {}
    for k, rows in table.items():
        fs[k] = face_plane(name + "_face_" + k, 8 * P, (0, 4 * P + 0.003, 4 * P), mat_uv(name + "_f_" + k, face_img(name + k, rows, pal)), head)
        fs[k].hide_render = (k != "n")
    return fs

def human(name, kind):
    root = empty(name, (0, 0, -500))
    if kind == "girl": skin, shirt, pants, armm = M["skin"], M["knit"], M["pants"], M["knit"]
    else: skin, shirt, pants, armm = M["bskin"], M["hood"], M["jeans"], M["hood"]
    pt = {"root": root, "name": name}
    hip = empty(name + "_hip", (0, 0, 12 * P), parent=root); pt["hip"] = hip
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
            box(name + "_braidTie", (1.9 * P, 1.9 * P, 0.8 * P), (sx * P, 2.9 * P, -2.8 * P), M["flowerY"], hip)
    else:
        fs = faces_for(name, head, BOY, BP)
        Hm = M["bhair"]
        box(name + "_hairTop", (8.6 * P, 8.6 * P, 1.6 * P), (0, 0, 8.6 * P), Hm, head)
        box(name + "_hairBack", (8.6 * P, 1 * P, 7 * P), (0, -4.4 * P, 5 * P), Hm, head)
        for sx in (4.4, -4.4):
            box(name + "_hairSide", (1 * P, 7 * P, 4 * P), (sx * P, -0.5 * P, 6.5 * P), Hm, head)
        cap = box(name + "_cap", (9 * P, 9 * P, 2.2 * P), (0, 0, 8.9 * P), M["cap"], head)
        box(name + "_brim", (9 * P, 4 * P, 0.7 * P), (0, 6 * P, -0.8 * P), M["cap"], cap)
        pt["cap"] = cap
        box(name + "_hoodstr", (0.6 * P, 0.4 * P, 4 * P), (1.5 * P, 2.1 * P, 2 * P), M["white"], body)
        box(name + "_hoodstr2", (0.6 * P, 0.4 * P, 4 * P), (-1.5 * P, 2.1 * P, 2 * P), M["white"], body)
    pt["faces"] = fs
    lm = mat_flat(name + "_lid", tuple(v ** 2.2 for v in ((0.93, 0.80, 0.71) if kind == "girl" else (0.88, 0.68, 0.52))), rough=0.8)
    pt["lids"] = [face_plane(name + "_lid%d" % i, 2 * P, (sx * 2 * P, 4 * P + 0.006, 4 * P), lm, head, h=2 * P) for i, sx in enumerate((-1, 1))]
    pt["seed"] = 31 if kind == "girl" else 57
    return pt

# ---------------- world, rigs, shots ----------------
def run(fn): exec(open(os.path.join(HERE, fn)).read(), globals())
run("vx_tree_world.py")
run("vx_tree_shots.py")

# ---------------- render settings ----------------
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMP
sc.cycles.use_denoising = True
try: sc.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception: pass
sc.cycles.max_bounces = int(os.environ.get("BOUNCES", "3"))
sc.cycles.transparent_max_bounces = 8
sc.cycles.volume_step_rate = float(os.environ.get("VSTEP", "4"))
sc.cycles.use_adaptive_sampling = True
sc.render.use_persistent_data = True
sc.render.resolution_x = RX; sc.render.resolution_y = RY; sc.render.resolution_percentage = 100
sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NFRAMES
sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = "AgX - Punchy"
except Exception: sc.view_settings.look = "AgX - Medium High Contrast"

# ---------------- HUD / card post pass (numpy on the saved PNG) ----------------
import numpy as np
def spr_arr(rows, pal):
    return np.array([[pal[c] for c in r] for r in rows[::-1]], dtype=np.float32)  # row 0 = bottom
HEART_F = spr_arr(HEART_ROWS, HC)
EMPTY_PAL = {"k": (0.10, 0.10, 0.12, 1), "R": (0.22, 0.22, 0.25, 0.85), "W": (0.34, 0.34, 0.37, 0.85), "D": (0.17, 0.17, 0.2, 0.85), ".": (0, 0, 0, 0)}
HEART_E = spr_arr(HEART_ROWS, EMPTY_PAL)
WHITE_PAL = {"k": (0.12, 0.02, 0.03, 1), "R": (1, 1, 1, 1), "W": (1, 1, 1, 1), "D": (0.9, 0.9, 0.9, 1), ".": (0, 0, 0, 0)}
HEART_W = spr_arr(HEART_ROWS, WHITE_PAL)

def blit(a, spr, x0, y0top, ps):
    s = np.repeat(np.repeat(spr, ps, axis=0), ps, axis=1)
    h, w = a.shape[:2]; sh, sw = s.shape[:2]
    y0 = y0top - sh + 1
    if x0 < 0 or y0 < 0 or x0 + sw > w or y0 + sh > h: return
    reg = a[y0:y0 + sh, x0:x0 + sw]
    al = s[..., 3:4]
    reg[..., :3] = s[..., :3] * al + reg[..., :3] * (1 - al)
    reg[..., 3] = 1.0

def post(path, f):
    ov = overlay(f)
    if not ov: return
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)
    if ov.get("hearts") is not None:
        st = ov["hearts"]; sc_ = ov.get("hud_scale", 1.0)
        ps = max(2, int(round(3 * w / 1280 * sc_)))
        sw = 9 * ps; gap = ps; n = 10
        total = n * sw + (n - 1) * gap
        if ov.get("hud_center"):   # HUD close-up: dim the scene, big hearts dead centre
            a[..., :3] *= 0.38
            x0 = (w - total) // 2; ytop = h // 2 + 4 * ps
        else:
            x0 = w - int(18 * w / 1280) - total; ytop = h - 1 - int(18 * w / 1280)
        dx = ov.get("shake", 0) * ps
        for i in range(n):
            spr = {"F": HEART_F, "E": HEART_E, "W": HEART_W}[st[i]]
            blit(a, spr, x0 + dx + i * (sw + gap), ytop, ps)
    if ov.get("white", 0) > 0:
        k = ov["white"]; a[..., :3] = a[..., :3] * (1 - k) + k
    if ov.get("black", 0) > 0:
        k = ov["black"]; a[..., :3] = a[..., :3] * (1 - k)
    a[..., 3] = 1.0
    im.pixels.foreach_set(a.ravel()); im.filepath_raw = path; im.file_format = "PNG"; im.save()
    bpy.data.images.remove(im)

def proj_report(f):
    """debug: where the kids' eyes / head tops land on screen (x 0..1 left->right, y 0..1 top->bottom)"""
    c, t = CAMSTATE["c"], CAMSTATE["t"]
    fw = [t[i] - c[i] for i in range(3)]; n = math.sqrt(sum(v * v for v in fw)); fw = [v / n for v in fw]
    rt = [fw[1], -fw[0], 0.0]; n = math.hypot(rt[0], rt[1]) or 1; rt = [v / n for v in rt]
    up = [rt[1] * fw[2] - rt[2] * fw[1], rt[2] * fw[0] - rt[0] * fw[2], rt[0] * fw[1] - rt[1] * fw[0]]
    def pr(p):
        r = [p[i] - c[i] for i in range(3)]; z = sum(r[i] * fw[i] for i in range(3))
        if z <= 0: return None
        x = sum(r[i] * rt[i] for i in range(3)) / z * cd_lens() / 18.0
        y = sum(r[i] * up[i] for i in range(3)) / z * cd_lens() / 18.0 * 16 / 9
        return (round(0.5 + x / 2, 2), round(0.5 - y / 2, 2))
    out = []
    for ch in (boy, girl):
        if ch.get("on"):
            l = ch["loc"]; out.append("%s eyes%s top%s" % (ch["name"], pr((l[0], l[1], ch["htop"] - 0.27)), pr((l[0], l[1], ch["htop"]))))
    if HEADPOS[2] > -100: out.append("monster%s" % (pr(HEADPOS),))
    print("PROJ %d %s" % (f, " | ".join(out)))

# ---------------- render loop ----------------
FR = os.environ.get("FRAMES", "")
frames = [int(v) for v in FR.split(",") if v.strip()] if FR else list(range(int(os.environ.get("START", "1")), int(os.environ.get("END", "1")) + 1))
os.makedirs(OUT, exist_ok=True)
for f in frames:
    t0 = time.time()
    sc.frame_set(f)
    apply(f)
    if os.environ.get("PROJ"): proj_report(f)
    pth = os.path.join(OUT, "%04d.png" % f)
    sc.render.filepath = pth
    bpy.ops.render.render(write_still=True)
    post(pth, f)
    print("FRAME %d SHOT %d RENDER_SECONDS %.1f" % (f, shot_of(f)[0] + 1, time.time() - t0), flush=True)
