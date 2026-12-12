# "Ghost Run" - 3:30 POV parkour voxel short (5040 frames @ 24 fps). Blender 4.3, Cycles.
# blender -b -P vx_ghost.py -- OUTDIR   (env FRAMES=1,2,3 or START/END; SAMP, RX, RY, BOUNCES, VSTEP, PROJ=1)
# Files: vx_ghost.py (core: textures, materials, rigs PIP/NOVA/GHOST, render loop, HUD post pass)
#        vx_ghost_world.py (Sky Course: gate + record board, rainbow, ice + ladders, crumble bridge, final gap, sky/sun timer)
#        vx_ghost_shots.py (per-frame direction: cameras, poses, faces, hearts, vanishing blocks)
# Same pattern as vx_tree.py: everything evaluated procedurally per frame (apply(f)), any frame renders standalone.
import bpy, math, random, sys, os, time

P = 1.0 / 16.0
R = math.radians
random.seed(41)
HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/tmp/ghost"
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

def bricks(base, mortar, cracked=False):
    def f(x, y):
        n = (random.random() - 0.5) * 0.06
        if y % 4 == 3 or (x + (4 if (y // 4) % 2 else 0)) % 8 == 7: return mortar
        if cracked and ((x * 3 + y * 5) % 17 == 0 or (abs(x - y) == 2 and 4 < x < 12)): return (mortar[0] * 0.7, mortar[1] * 0.7, mortar[2] * 0.7)
        return (base[0] + n, base[1] + n, base[2] + n)
    return f

def wool(c):
    d = (c[0] * 0.8, c[1] * 0.8, c[2] * 0.8)
    def f(x, y):
        n = (random.random() - 0.5) * 0.05
        b = d if ((x + 2 * y) % 7 == 0 or random.random() < 0.15) else c
        return (b[0] + n, b[1] + n, b[2] + n)
    return f

TX = {}
TX["grass"] = make_img("grass", 16, 16, speck((0.34, 0.72, 0.16), (0.44, 0.82, 0.22), 0.25, 0.06))
TX["dirt"] = make_img("dirt", 16, 16, speck((0.55, 0.38, 0.22), (0.42, 0.28, 0.15), 0.3, 0.05))
TX["stone"] = make_img("stone", 16, 16, speck((0.50, 0.50, 0.52), (0.40, 0.40, 0.42), 0.35, 0.06))
TX["quartz"] = make_img("quartz", 16, 16, bricks((0.92, 0.90, 0.86), (0.70, 0.67, 0.62)))
TX["sbrick"] = make_img("sbrick", 16, 16, bricks((0.52, 0.52, 0.55), (0.32, 0.32, 0.34)))
TX["crack"] = make_img("crack", 16, 16, bricks((0.62, 0.52, 0.42), (0.30, 0.24, 0.18), cracked=True))
TX["planks"] = make_img("planks", 16, 16, lambda x, y: (0.30, 0.19, 0.08) if y % 4 == 3 else (0.66 + (random.random() - .5) * .06, 0.46, 0.24))
TX["leaves"] = make_img("leaves", 16, 16, speck((0.20, 0.60, 0.12), (0.12, 0.42, 0.07), 0.35, 0.05))
TX["ice"] = make_img("ice", 16, 16, speck((0.55, 0.74, 1.0), (0.75, 0.88, 1.0), 0.22, 0.04))
TX["slime"] = make_img("slime", 16, 16, speck((0.45, 0.88, 0.35), (0.58, 0.95, 0.45), 0.2, 0.05))
TX["iron"] = make_img("iron", 16, 16, noisy((0.70, 0.72, 0.76), 0.06))
TX["gold"] = make_img("gold", 16, 16, speck((1.0, 0.80, 0.22), (1.0, 0.92, 0.45), 0.25, 0.05))
TX["dark"] = make_img("dark", 16, 16, noisy((0.05, 0.05, 0.07), 0.02))
TX["obsid"] = make_img("obsid", 16, 16, speck((0.08, 0.05, 0.14), (0.20, 0.12, 0.32), 0.2, 0.03))
WOOLC = {"red": (0.85, 0.12, 0.10), "orange": (0.98, 0.50, 0.06), "yellow": (0.98, 0.85, 0.12), "lime": (0.45, 0.85, 0.12),
         "cyan": (0.10, 0.70, 0.78), "blue": (0.18, 0.28, 0.85), "purple": (0.52, 0.18, 0.75), "magenta": (0.85, 0.25, 0.70)}
for k, c in WOOLC.items(): TX["w_" + k] = make_img("w_" + k, 16, 16, wool(c))
# PIP: orange jacket, green trousers, blond spikes. NOVA: purple hoodie, charcoal trousers, black hair + teal streak.
TX["pjack"] = make_img("pjack", 16, 16, noisy((0.96, 0.42, 0.06), 0.05))
TX["ppant"] = make_img("ppant", 16, 16, noisy((0.10, 0.36, 0.16), 0.04))
TX["pskin"] = make_img("pskin", 16, 16, noisy((0.96, 0.78, 0.62), 0.02))
TX["phair"] = make_img("phair", 16, 16, lambda x, y: (0.98, 0.80, 0.22) if (x + y) % 3 else (0.85, 0.62, 0.12))
TX["nhood"] = make_img("nhood", 16, 16, noisy((0.50, 0.22, 0.80), 0.05))
TX["npant"] = make_img("npant", 16, 16, noisy((0.20, 0.20, 0.24), 0.03))
TX["nskin"] = make_img("nskin", 16, 16, noisy((0.62, 0.42, 0.30), 0.02))
TX["nhair"] = make_img("nhair", 16, 16, lambda x, y: (0.05, 0.04, 0.07) if (x + 2 * y) % 5 else (0.12, 0.10, 0.16))

def face_img(name, rows, pal):
    for r_ in rows: assert len(r_) == len(rows[0]) == 8 and len(rows) == 8, (name, r_)
    return make_img(name, len(rows[0]), len(rows), lambda x, y: pal[rows[y][x]])

PP = {"H": (0.98, 0.80, 0.22), "s": (0.96, 0.78, 0.62), "w": (0.97, 0.97, 0.97), "e": (0.15, 0.45, 0.95), "k": (0.10, 0.06, 0.05),
      "m": (0.50, 0.13, 0.12), "f": (0.88, 0.52, 0.40), "t": (0.98, 0.98, 0.98)}
PIPF = {
 "n":      ["HHHHHHHH", "HHsHHsHH", "ssssssss", "swessews", "sfssssfs", "ssssssss", "sssmmsss", "ssssssss"],
 "smug":   ["HHHHHHHH", "HHsHHsHH", "sssssskk", "skkssews", "sfssssfs", "ssssssss", "sssssmms", "ssssmmss"],
 "grin":   ["HHHHHHHH", "HHsHHsHH", "ssssssss", "swessews", "sfssssfs", "smmmmmms", "smttttms", "ssmmmmss"],
 "yell":   ["HHHHHHHH", "HHsHHsHH", "skksskks", "swessews", "sfssssfs", "ssmmmmss", "smkkkkms", "ssmmmmss"],
 "sho":    ["HHHHHHHH", "HkkHHkkH", "ssssssss", "swwsswws", "swessews", "sfssssfs", "ssskksss", "sssmmsss"],
 "scared": ["HkkHHkkH", "HHsHHsHH", "ssssssss", "swwsswws", "swessews", "sfssssfs", "sskkkkss", "sskmmkss"],
 "lau":    ["HHHHHHHH", "HHsHHsHH", "ssssssss", "skksskks", "sfssssfs", "smmmmmms", "smkkkkms", "ssmmmmss"],
 "sad":    ["HHHHHHHH", "HHsHHsHH", "skssssks", "swessews", "sfssssfs", "ssssssss", "sssmmsss", "ssmssmss"],
 "hap":    ["HHHHHHHH", "HHsHHsHH", "ssssssss", "skksskks", "sfssssfs", "ssssssss", "smssssms", "ssmmmmss"],
 "ang":    ["HHHHHHHH", "HHsHHsHH", "skksskks", "swessews", "sfssssfs", "ssssssss", "ssmmmmss", "smssssms"],
}
NP = {"H": (0.05, 0.04, 0.07), "T": (0.10, 0.78, 0.72), "s": (0.62, 0.42, 0.30), "w": (0.97, 0.97, 0.97), "e": (0.22, 0.12, 0.05),
      "k": (0.07, 0.04, 0.03), "m": (0.36, 0.10, 0.12), "o": (0.76, 0.42, 0.36), "t": (0.98, 0.98, 0.98)}
NOVAF = {
 "n":      ["HHHHHHHH", "HTTHsHHH", "Hsssssss", "HwessewH", "HssssssH", "sossssos", "sssmmmss", "ssssssss"],
 "flat":   ["HHHHHHHH", "HTTHsHHH", "Hsssssss", "HkksskkH", "HwessewH", "sossssos", "ssmmmmss", "ssssssss"],
 "smile":  ["HHHHHHHH", "HTTHsHHH", "Hsssssss", "HwessewH", "HssssssH", "sossssos", "smssssms", "ssmmmmss"],
 "lau":    ["HHHHHHHH", "HTTHsHHH", "Hsssssss", "HkksskkH", "HssssssH", "sommmmos", "smkkkkms", "ssmmmmss"],
 "sho":    ["HHHHHHHH", "HTTHsHHH", "HkksskkH", "HwwsswwH", "HwessewH", "sossssos", "ssskksss", "sssmmsss"],
 "scared": ["HHHHHHHH", "HTTHsHHH", "HkksskkH", "HwwsswwH", "HwessewH", "sossssos", "sskkkkss", "sskmmkss"],
 "yell":   ["HHHHHHHH", "HTTHsHHH", "HkksskkH", "HwessewH", "HssssssH", "ssmmmmss", "smkkkkms", "ssmmmmss"],
 "sad":    ["HHHHHHHH", "HTTHsHHH", "HskssksH", "HwessewH", "HssssssH", "sossssos", "sssmmsss", "ssmssmss"],
 "hap":    ["HHHHHHHH", "HTTHsHHH", "Hsssssss", "HkksskkH", "HssssssH", "sossssos", "smssssms", "ssmmmmss"],
 "ang":    ["HHHHHHHH", "HTTHsHHH", "HkksskkH", "HwessewH", "HssssssH", "sossssos", "ssmmmmss", "smssssms"],
}
GHP = {"b": (0.03, 0.33, 1.0), "e": (1.0, 1.0, 1.0), "d": (0.01, 0.12, 0.6)}
GHOSTF = {"n": ["bbbbbbbb", "bbbbbbbb", "bbbbbbbb", "beebbeeb", "beebbeeb", "bbbbbbbb", "bbbddbbb", "bbbbbbbb"]}
# mini ghost kids: dark navy face so the white eyes read against the blue glow
GHKP = {"b": (0.0, 0.03, 0.22), "e": (1.0, 1.0, 1.0), "d": (0.0, 0.0, 0.05)}
GHOSTKF = {"n": ["bbbbbbbb", "bbbbbbbb", "beebbeeb", "beebbeeb", "beebbeeb", "bbbbbbbb", "bbddddbb", "bbbbbbbb"]}

HEART_ROWS = [".kk...kk.", "kWRk.kRRk", "kWRRkRRRk", "kRRRRRRDk", ".kRRRRDk.", "..kRRDk..", "...kDk...", "....k...."]
HC = {"k": (0.12, 0.02, 0.03, 1), "R": (0.95, 0.10, 0.12, 1), "W": (1.0, 0.85, 0.85, 1), "D": (0.62, 0.04, 0.06, 1), ".": (0, 0, 0, 0)}

# ---------------- materials ----------------
def mat_box(name, img, emit=0.0, rough=0.9, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    bsdf = N["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = rough; bsdf.inputs["Metallic"].default_value = metal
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

def mat_emit(name, col, strength):
    """pure emitter: no diffuse/specular, so lights cannot wash it out"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N = m.node_tree.nodes; L = m.node_tree.links
    for n in list(N): N.remove(n)
    e = N.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*col, 1); e.inputs["Strength"].default_value = strength
    o = N.new("ShaderNodeOutputMaterial"); L.new(e.outputs["Emission"], o.inputs["Surface"])
    m["EMIT"] = e.name
    return m

def mat_glass(name, col, strength, opacity, img=None, tint=(1, 1, 1)):
    """see-through glow: mix(tinted transparent, emission). opacity 0 = invisible. Used for the ghost, beams, portal.
    AgX turns bright emitters white, so keep strength low and the colour saturated."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N = m.node_tree.nodes; L = m.node_tree.links
    for n in list(N): N.remove(n)
    tr = N.new("ShaderNodeBsdfTransparent"); e = N.new("ShaderNodeEmission"); mx = N.new("ShaderNodeMixShader"); mx.name = "MIX"
    e.inputs["Color"].default_value = (*col, 1); e.inputs["Strength"].default_value = strength; e.name = "EM"
    if img is not None:
        tx = N.new("ShaderNodeTexImage"); tx.image = img; tx.interpolation = "Closest"; L.new(tx.outputs["Color"], e.inputs["Color"])
    mx.inputs["Fac"].default_value = opacity; tr.inputs["Color"].default_value = (*tint, 1)
    L.new(tr.outputs["BSDF"], mx.inputs[1]); L.new(e.outputs["Emission"], mx.inputs[2])
    o = N.new("ShaderNodeOutputMaterial"); L.new(mx.outputs["Shader"], o.inputs["Surface"])
    return m

M = {k: mat_box(k, TX[k]) for k in ["grass", "dirt", "stone", "quartz", "sbrick", "crack", "planks", "leaves", "iron", "dark", "obsid",
                                    "pjack", "ppant", "pskin", "phair", "nhood", "npant", "nskin", "nhair"]}
for k in WOOLC: M["w_" + k] = mat_box("w_" + k, TX["w_" + k], emit=0.05)
M["ice"] = mat_box("ice", TX["ice"], emit=0.06, rough=0.08)
M["gold"] = mat_box("goldb", TX["gold"], emit=0.15, rough=0.35, metal=0.6)
M["slime"] = mat_box("slime", TX["slime"], emit=0.15, rough=0.2)
M["slime"].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.72
M["slimein"] = mat_flat("slimein", (0.20, 0.62, 0.15), emit=0.1, rough=0.3)
M["black"] = mat_flat("black", (0.03, 0.03, 0.03))
M["white"] = mat_flat("white", (0.95, 0.95, 0.95))
M["hand"] = mat_flat("hand", (0.93, 0.72, 0.56), emit=0.10, rough=0.8)          # YOU: skin fist
M["sleeve"] = mat_flat("sleeve", (0.10, 0.36, 0.78), emit=0.06, rough=0.8)     # YOU: blue hoodie sleeve
M["cuff"] = mat_flat("cuff", (0.95, 0.95, 0.95), emit=0.10, rough=0.8)
M["fence"] = mat_box("fence", TX["planks"])
M["ystripe"] = mat_flat("ystripe", (1.0, 0.86, 0.15), rough=0.7)
M["teal"] = mat_flat("teal", (0.10, 0.78, 0.72), rough=0.6)
M["cloud"] = mat_flat("cloud", (1.0, 1.0, 1.0), emit=0.25, rough=1.0)
M["ghost"] = mat_glass("ghost", (0.02, 0.32, 1.0), 1.35, 0.6, tint=(0.45, 0.72, 1.0))
M["ghostk"] = mat_glass("ghostk", (0.01, 0.30, 1.0), 0.95, 0.75, tint=(0.35, 0.6, 1.0))       # mini ghost kids at the end
M["portal"] = mat_glass("portal", (0.03, 0.30, 1.0), 1.2, 0.35, tint=(0.5, 0.75, 1.0))
M["beam"] = mat_glass("beam", (0.02, 0.75, 1.0), 1.6, 0.4, tint=(0.7, 0.95, 1.0))
M["beamG"] = mat_glass("beamG", (1.0, 0.45, 0.02), 2.0, 0.5, tint=(1.0, 0.85, 0.6))
M["beamB"] = mat_glass("beamB", (0.02, 0.30, 1.0), 2.4, 0.6, tint=(0.5, 0.7, 1.0))
M["bglass"] = mat_emit("bglass", (0.05, 0.80, 1.0), 2.0)
M["lamp"] = mat_emit("lamp", (1.0, 0.36, 0.02), 2.0)
M["boardtxt"] = mat_emit("boardtxt", (1.0, 0.62, 0.05), 3.2)
M["boardhot"] = mat_emit("boardhot", (1.0, 0.18, 0.08), 3.6)
M["boardfin"] = mat_emit("boardfin", (0.35, 0.85, 1.0), 3.6)
M["signink"] = mat_flat("signink", (0.05, 0.03, 0.02), rough=0.8)
M["sun"] = mat_emit("sunm", (1.0, 0.40, 0.04), 3.2)
M["sunhalo"] = mat_glass("sunhalo", (1.0, 0.30, 0.05), 1.2, 0.18)
M["timer"] = mat_emit("timer", (1.0, 0.05, 0.02), 2.2)
M["flash"] = mat_emit("flash", (1.0, 0.55, 0.12), 2.6)
M["spark"] = mat_emit("spark", (0.10, 0.55, 1.0), 2.5)
M["dustv"] = mat_emit("dustv", (1.0, 0.70, 0.35), 3.0)
M["cardw"] = mat_flat("cardw", (1.0, 1.0, 1.0), emit=1.6, rough=1.0)
M["cardk"] = mat_flat("cardk", (0.02, 0.02, 0.03), rough=1.0)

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

def setmat(ob, mat):
    try: ob.data.materials[0] = mat
    except Exception: pass

# ---------------- characters ----------------
def faces_for(name, head, table, pal, mat_fn=None):
    fs = {}
    for k, rows in table.items():
        img = face_img(name + k, rows, pal)
        mt = mat_fn(name + "_f_" + k, img) if mat_fn else mat_uv(name + "_f_" + k, img)
        fs[k] = face_plane(name + "_face_" + k, 8 * P, (0, 4 * P + 0.003, 4 * P), mt, head)
        fs[k].hide_render = (k != "n")
    return fs

def ghost_face_mat(nm, img): return mat_glass(nm, (1, 1, 1), 1.4, 0.85, img=img, tint=(0.45, 0.72, 1.0))

def human(name, kind, ghost=False, gmat=None, kidface=False):
    """kind: pip | nova | you. ghost=True builds the same silhouette in see-through glowing blue."""
    root = empty(name, (0, 0, -500))
    G = gmat or M["ghost"]
    if kind == "pip": skin, shirt, pants, shoe = M["pskin"], M["pjack"], M["ppant"], M["white"]
    elif kind == "nova": skin, shirt, pants, shoe = M["nskin"], M["nhood"], M["npant"], M["black"]
    else: skin = shirt = pants = shoe = G
    if ghost: skin = shirt = pants = shoe = G
    pt = {"root": root, "name": name, "kind": kind, "ghost": ghost or kind == "you", "scale": 1.0}
    hip = empty(name + "_hip", (0, 0, 12 * P), parent=root); pt["hip"] = hip
    for side, sx in (("L", 2), ("R", -2)):
        pt["leg" + side] = box(name + "_leg" + side, (4 * P, 4 * P, 12 * P), (sx * P, 0, 12 * P), pants, root, "top")
        box(name + "_shoe" + side, (4.1 * P, 4.4 * P, 2 * P), (0, 0.2 * P, -11 * P), shoe, pt["leg" + side])
    body = box(name + "_body", (8 * P, 4 * P, 12 * P), (0, 0, 6 * P), shirt, hip); pt["body"] = body
    for side, sx in (("L", 6), ("R", -6)):
        arm = box(name + "_arm" + side, (4 * P, 4 * P, 12 * P), (sx * P, 0, 12 * P), shirt, hip, "top")
        box(name + "_hand" + side, (4.02 * P, 4.02 * P, 3 * P), (0, 0, -10.5 * P), skin, arm)
        pt["arm" + side] = arm
        if kind == "you" and side == "L":   # thumb for the ghost's thumbs-up (anatomical right hand = armL)
            pt["thumb"] = box(name + "_thumb", (1.6 * P, 3.2 * P, 1.6 * P), (0, 3.4 * P, -10.0 * P), G, arm); pt["thumb"].hide_render = True
    head = box(name + "_head", (8 * P, 8 * P, 8 * P), (0, 0, 12 * P), skin, hip, "bot"); pt["head"] = head
    hm = G if ghost else None
    if kind == "pip":
        Hm = hm or M["phair"]
        box(name + "_hairTop", (8.6 * P, 8.6 * P, 1.4 * P), (0, 0, 8.5 * P), Hm, head)
        box(name + "_hairBack", (8.6 * P, 1 * P, 6 * P), (0, -4.4 * P, 5.5 * P), Hm, head)
        for sx in (4.4, -4.4): box(name + "_hairSide", (1 * P, 7 * P, 4 * P), (sx * P, -0.5 * P, 6.5 * P), Hm, head)
        for k, (sx, sy, rz) in enumerate(((-2.6, 1.5, 15), (0.2, 2.5, -5), (2.8, 1.2, -20), (-1.0, -1.8, 10), (2.0, -2.0, -12))):
            box(name + "_spike%d" % k, (2.6 * P, 2.6 * P, 3.0 * P), (sx * P, sy * P, 10.2 * P), Hm, head, rot=(R(12 if sy > 0 else -12), R(rz * 0.6), R(rz)))
        box(name + "_stripe", (8.2 * P, 4.2 * P, 1.6 * P), (0, 0, 2.2 * P), hm or M["ystripe"], body)
        for sx in (6, -6): box(name + "_cuff", (4.2 * P, 4.2 * P, 1.2 * P), (0, 0, -8.4 * P), hm or M["ystripe"], pt["arm" + ("L" if sx > 0 else "R")])
        box(name + "_zip", (0.6 * P, 0.3 * P, 10 * P), (0, 2.05 * P, 0), hm or M["white"], body)
    elif kind == "nova":
        Hm = hm or M["nhair"]
        box(name + "_hairTop", (8.6 * P, 8.6 * P, 1.2 * P), (0, 0, 8.4 * P), Hm, head)
        box(name + "_hairBack", (8.6 * P, 1 * P, 9 * P), (0, -4.4 * P, 3.0 * P), Hm, head)
        for sx in (4.4, -4.4): box(name + "_hairSide", (1 * P, 8.0 * P, 7 * P), (sx * P, -0.3 * P, 4.5 * P), Hm, head)
        box(name + "_streak", (2.4 * P, 6 * P, 0.6 * P), (-2.0 * P, 0.8 * P, 9.15 * P), hm or M["teal"], head)
        pony = box(name + "_pony", (3 * P, 3 * P, 9 * P), (0, -6.2 * P, 4.5 * P), Hm, head, rot=(R(-22), 0, 0))
        box(name + "_ponytie", (3.6 * P, 3.6 * P, 1.2 * P), (0, 0, 4.2 * P), hm or M["teal"], pony)
        box(name + "_hoodrim", (8.6 * P, 2.4 * P, 3.0 * P), (0, -2.6 * P, 5.0 * P), shirt, body)
        for sx in (1.5, -1.5): box(name + "_str", (0.6 * P, 0.4 * P, 4 * P), (sx * P, 2.1 * P, 2 * P), hm or M["white"], body)
        box(name + "_pocket", (6 * P, 0.3 * P, 3 * P), (0, 2.05 * P, -3.0 * P), hm or M["teal"], body)
    if pt["ghost"]:
        fs = faces_for(name, head, GHOSTKF if kidface else GHOSTF, GHKP if kidface else GHP,
                       (lambda nm, img: mat_glass(nm, (1, 1, 1), 2.2, 1.0, img=img)) if kidface else ghost_face_mat)
        for o in [root] + list(root.children_recursive):
            try: o.visible_shadow = False
            except Exception: pass
    else:
        fs = faces_for(name, head, PIPF if kind == "pip" else NOVAF, PP if kind == "pip" else NP)
    pt["faces"] = fs
    skc = (0.96, 0.78, 0.62) if kind == "pip" else (0.62, 0.42, 0.30)
    lm = mat_flat(name + "_lid", tuple(v ** 2.2 for v in skc), rough=0.8)
    pt["lids"] = [] if pt["ghost"] else [face_plane(name + "_lid%d" % i, 2 * P, (sx * 2 * P, 4 * P + 0.006, 4 * P), lm, head, h=2 * P) for i, sx in enumerate((-1, 1))]
    pt["seed"] = 31 if kind == "nova" else 57
    return pt

# ---------------- world, rigs, shots ----------------
def run(fn): exec(open(os.path.join(HERE, fn)).read(), globals())
run("vx_ghost_world.py")
run("vx_ghost_lines.py")
run("vx_ghost_vo_len.py")
run("vx_ghost_shots.py")

# ---------------- render settings ----------------
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMP
sc.cycles.use_denoising = True
try: sc.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception: pass
sc.cycles.max_bounces = int(os.environ.get("BOUNCES", "3"))
sc.cycles.transparent_max_bounces = 12
sc.cycles.volume_step_rate = float(os.environ.get("VSTEP", "4"))
sc.cycles.use_adaptive_sampling = True
sc.render.use_persistent_data = True
sc.render.resolution_x = RX; sc.render.resolution_y = RY; sc.render.resolution_percentage = 100
sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NFRAMES
sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = "AgX - Punchy"
except Exception: sc.view_settings.look = "AgX - Medium High Contrast"

# ---------------- HUD post pass (numpy on the saved PNG): team hearts, top right ----------------
import numpy as np
def spr_arr(rows, pal):
    return np.array([[pal[c] for c in r] for r in rows[::-1]], dtype=np.float32)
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
        st = ov["hearts"]; n = len(st)
        ps = max(3, int(round(5 * w / 1280)))
        sw = 9 * ps; gap = 2 * ps
        total = n * sw + (n - 1) * gap
        x0 = w - int(24 * w / 1280) - total; ytop = h - 1 - int(22 * w / 1280)
        # soft dark plate so hearts read on bright sunset sky
        pad = 2 * ps
        ya, yb = max(0, ytop - 8 * ps - pad), min(h, ytop + pad + 1); xa, xb = max(0, x0 - pad), min(w, x0 + total + pad)
        a[ya:yb, xa:xb, :3] *= 0.55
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

def proj_pt(p):
    c, t = CAMSTATE["c"], CAMSTATE["t"]
    fw = [t[i] - c[i] for i in range(3)]; n = math.sqrt(sum(v * v for v in fw)); fw = [v / n for v in fw]
    rt = [fw[1], -fw[0], 0.0]; n = math.hypot(rt[0], rt[1]) or 1; rt = [v / n for v in rt]
    up = [rt[1] * fw[2] - rt[2] * fw[1], rt[2] * fw[0] - rt[0] * fw[2], rt[0] * fw[1] - rt[1] * fw[0]]
    r = [p[i] - c[i] for i in range(3)]; z = sum(r[i] * fw[i] for i in range(3))
    if z <= 0: return None
    x = sum(r[i] * rt[i] for i in range(3)) / z * cd_lens() / 18.0
    y = sum(r[i] * up[i] for i in range(3)) / z * cd_lens() / 18.0 * 16 / 9
    return (round(0.5 + x / 2, 2), round(0.5 - y / 2, 2))

def proj_report(f):
    """debug: where eyes / head tops land on screen (x 0..1 left->right, y 0..1 top->bottom)"""
    out = []
    for ch in CHARS:
        if ch.get("on"):
            l = ch["loc"]; s = ch.get("scale", 1.0)
            out.append("%s eyes%s top%s feet%s" % (ch["name"], proj_pt((l[0], l[1], ch["htop"] - 0.27 * s)), proj_pt((l[0], l[1], ch["htop"])), proj_pt(l)))
    for nm, p in PROJ_EXTRA.items(): out.append("%s%s" % (nm, proj_pt(p)))
    print("PROJ %d %s" % (f, " | ".join(out)), flush=True)

# ---------------- render loop ----------------
FR = os.environ.get("FRAMES", "")
frames = [int(v) for v in FR.split(",") if v.strip()] if FR else list(range(int(os.environ.get("START", "1")), int(os.environ.get("END", "1")) + 1))
os.makedirs(OUT, exist_ok=True)
for f in frames:
    t0 = time.time()
    sc.frame_set(f)
    apply(f)
    if os.environ.get("PROJ"): proj_report(f)
    if os.environ.get("NORENDER"): continue
    pth = os.path.join(OUT, "%04d.png" % f)
    sc.render.filepath = pth
    bpy.ops.render.render(write_still=True)
    post(pth, f)
    print("FRAME %d SHOT %d RENDER_SECONDS %.1f" % (f, shot_of(f)[0] + 1, time.time() - t0), flush=True)
