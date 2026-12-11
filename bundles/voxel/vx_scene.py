# Voxel (Minecraft-style) test scene: blind zombies in a stone corridor.
# Blender 4.3, run: blender -b -P vx_scene.py -- OUT.png
import bpy, math, random, sys, os, time
from mathutils import Vector

P = 1.0 / 16.0
random.seed(7)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/tmp/vx.png"
SAMP = int(os.environ.get("SAMP", "64"))
RX = int(os.environ.get("RX", "1280")); RY = int(os.environ.get("RY", "720"))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------- textures ----------
def clamp(v): return max(0.0, min(1.0, v))
def make_img(name, w, h, fn):
    im = bpy.data.images.new(name, w, h)
    px = []
    for y in range(h):
        for x in range(w):
            r, g, b = fn(x, h - 1 - y)   # fn uses top-left origin
            px += [clamp(r), clamp(g), clamp(b), 1.0]
    im.pixels = px
    im.pack()
    return im

def noisy(base, amt):
    def f(x, y):
        n = (random.random() - 0.5) * amt
        return (base[0] + n, base[1] + n, base[2] + n)
    return f

PLV = [random.uniform(-0.05, 0.05) for _ in range(4)]
def planks(x, y):
    v = PLV[y // 4]
    base = (0.31 + v, 0.23 + v * 0.8, 0.15 + v * 0.6)
    n = (random.random() - 0.5) * 0.06
    if y % 4 == 3: return (0.22, 0.15, 0.08)
    if (y // 4) % 2 == 0 and x == 11: return (0.26, 0.18, 0.10)
    if (y // 4) % 2 == 1 and x == 4: return (0.26, 0.18, 0.10)
    return (base[0] + n, base[1] + n * 0.8, base[2] + n * 0.6)

def bricks(dark):
    def f(x, y):
        b = 0.30 if not dark else 0.17
        n = (random.random() - 0.5) * 0.07
        if y in (7, 15): return (b * 0.55,) * 3
        if y < 7 and x == 15: return (b * 0.55,) * 3
        if y > 7 and x == 7: return (b * 0.55,) * 3
        if y in (0, 8): b += 0.04
        return (b + n, b + n, b + n * 1.1)
    return f

def knit(x, y):
    b = 0.28 + (0.04 if x % 2 == 0 else 0.0) + (0.02 if (y + x // 2) % 3 == 0 else 0)
    n = (random.random() - 0.5) * 0.03
    return (b + n, b + n + 0.005, b + n + 0.015)

def door(x, y):
    if x in (0, 15) or y in (0, 15) or y == 7: return (0.16, 0.10, 0.05)
    n = (random.random() - 0.5) * 0.05
    return (0.30 + n, 0.20 + n, 0.11 + n)

T = {}
T["planks"] = make_img("planks", 16, 16, planks)
T["bricks"] = make_img("bricks", 16, 16, bricks(False))
T["deep"] = make_img("deep", 16, 16, bricks(True))
T["knit"] = make_img("knit", 16, 16, knit)
T["pants"] = make_img("pants", 16, 16, noisy((0.05, 0.05, 0.055), 0.03))
T["skin"] = make_img("skin", 16, 16, noisy((0.93, 0.80, 0.71), 0.02))
T["hair"] = make_img("hair", 16, 16, lambda x, y: (0.03, 0.025, 0.03) if (x + 2 * y) % 5 else (0.10, 0.09, 0.10))
T["braidk"] = make_img("braidk", 16, 16, lambda x, y: (0.13, 0.11, 0.12) if (x + y) % 2 else (0.06, 0.05, 0.06))
T["door"] = make_img("door", 16, 16, door)
T["zskin"] = make_img("zskin", 16, 16, noisy((0.32, 0.52, 0.26), 0.08))
T["zshirt"] = make_img("zshirt", 16, 16, noisy((0.0, 0.62, 0.64), 0.07))
T["zpants"] = make_img("zpants", 16, 16, noisy((0.28, 0.23, 0.60), 0.07))
T["lantern"] = make_img("lantern", 16, 16, lambda x, y: (0.15, 0.15, 0.17) if (x in (0, 15) or y in (0, 15)) else (1.0, 0.45 + 0.12 * random.random(), 0.08))

# 8x8 faces, rows top->bottom
def face_img(name, rows, pal):
    def f(x, y): return pal[rows[y][x]]
    return make_img(name, 8, 8, f)

GIRL_FACE = ["HHHHHHHH",
             "HHHssHHH",
             "Hsssssss",
             "HwbssbwH",
             "swbssbws",
             "sossssss",
             "sssddsos",
             "ssssssss"]
GPAL = {"H": (0.035, 0.03, 0.035), "s": (0.93, 0.80, 0.71), "d": (0.25, 0.15, 0.10),
        "w": (0.95, 0.95, 0.95), "b": (0.42, 0.24, 0.12), "m": (0.45, 0.25, 0.22)}
GPAL["o"] = (0.55, 0.38, 0.30)
GPAL["d"] = (0.28, 0.12, 0.12)
ZOMB_FACE = ["gggggggg",
             "gGgggGgg",
             "gggggggg",
             "gkkggkkg",
             "gggnnggg",
             "ggGGGGgg",
             "gggggggg",
             "gGgggggg"]
ZPAL = {"g": (0.33, 0.53, 0.27), "G": (0.24, 0.40, 0.19), "k": (0.02, 0.03, 0.02), "n": (0.20, 0.34, 0.16)}
T["gface"] = face_img("gface", GIRL_FACE, GPAL)
T["zface"] = face_img("zface", ZOMB_FACE, ZPAL)

# ---------- materials ----------
def mat_box(name, img, emit=0.0, rough=0.9):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links
    bsdf = N["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = rough
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping")
    tx = N.new("ShaderNodeTexImage"); tx.image = img; tx.interpolation = "Closest"; tx.projection = "BOX"
    L.new(tc.outputs["Object"], mp.inputs["Vector"]); L.new(mp.outputs["Vector"], tx.inputs["Vector"])
    L.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    if emit:
        L.new(tx.outputs["Color"], bsdf.inputs["Emission Color"]); bsdf.inputs["Emission Strength"].default_value = emit
    return m

def mat_uv(name, img):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N = m.node_tree.nodes; bsdf = N["Principled BSDF"]; bsdf.inputs["Roughness"].default_value = 0.9
    tx = N.new("ShaderNodeTexImage"); tx.image = img; tx.interpolation = "Closest"
    m.node_tree.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    return m

def mat_flat(name, col, emit=0.0, glass=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1)
    if emit:
        b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = emit
    if glass:
        b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["Roughness"].default_value = 0.05
    return m

M = {k: mat_box(k, T[k]) for k in ["planks", "bricks", "deep", "knit", "pants", "skin", "hair", "door", "zskin", "zshirt", "zpants"]}
M["lantern"] = mat_box("lantern", T["lantern"], emit=0.9)
M["braidk"] = mat_box("braidk", T["braidk"], rough=0.6)
M["gface"] = mat_uv("gface", T["gface"]); M["zface"] = mat_uv("zface", T["zface"])
M["phone"] = mat_flat("phone", (0.35, 0.55, 0.95), emit=0.35)
M["phonecase"] = mat_flat("phonecase", (0.02, 0.02, 0.02))
M["glass"] = mat_flat("glass", (0.85, 0.95, 1.0))
_g = M["glass"].node_tree.nodes["Principled BSDF"]
_g.inputs["Metallic"].default_value = 0.6; _g.inputs["Roughness"].default_value = 0.08
_g.inputs["Emission Color"].default_value = (0.7, 0.9, 1.0, 1); _g.inputs["Emission Strength"].default_value = 0.6
M["chain"] = mat_flat("chain", (0.08, 0.08, 0.1))
M["dust"] = mat_flat("dust", (1.0, 0.75, 0.45), emit=0.8)

# ---------- geometry helpers ----------
def box(name, size, loc, mat, parent=None, anchor="c", rot=(0, 0, 0)):
    """size in meters; anchor 'top' => origin at top face center, 'bot' => bottom."""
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

def face_plane(name, w, loc, mat, parent):
    me = bpy.data.meshes.new(name)
    h = w / 2
    me.from_pydata([(-h, 0, -h), (h, 0, -h), (h, 0, h), (-h, 0, h)], [], [(0, 1, 2, 3)])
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

R = math.radians

def humanoid(name, kind, loc, rotz, pose):
    root = empty(name, loc, (0, 0, rotz))
    skin = M["skin"] if kind == "girl" else M["zskin"]
    shirt = M["knit"] if kind == "girl" else M["zshirt"]
    pants = M["pants"] if kind == "girl" else M["zpants"]
    parts = {}
    for side, sx in (("L", 2), ("R", -2)):
        parts["leg" + side] = box(name + "_leg" + side, (4 * P, 4 * P, 12 * P), (sx * P, 0, 12 * P), pants, root, "top",
                                  (R(pose.get("leg" + side, 0)), 0, 0))
    body = box(name + "_body", (8 * P, 4 * P, 12 * P), (0, 0, 18 * P), shirt, root)
    for side, sx in (("L", 6), ("R", -6)):
        a = pose.get("arm" + side, (0, 0, 0))
        armmat = shirt if kind == "girl" else skin
        arm = box(name + "_arm" + side, (4 * P, 4 * P, 12 * P), (sx * P, 0, 24 * P), armmat, root, "top", tuple(R(v) for v in a))
        hand = box(name + "_hand" + side, (4.02 * P, 4.02 * P, 3 * P), (0, 0, -10.5 * P), skin, arm)
        parts["arm" + side] = arm
    hr = pose.get("head", (0, 0, 0))
    head = box(name + "_head", (8 * P, 8 * P, 8 * P), (0, 0, 24 * P), skin, root, "bot", tuple(R(v) for v in hr))
    face_plane(name + "_face", 8 * P, (0, 4 * P + 0.002, 4 * P), M["gface"] if kind == "girl" else M["zface"], head)
    parts["head"] = head
    if kind == "girl":
        H = M["hair"]
        box(name + "_hairTop", (8.6 * P, 8.6 * P, 1 * P), (0, 0, 8.4 * P), H, head)
        box(name + "_hairBack", (8.6 * P, 1 * P, 18 * P), (0, -4.4 * P, -0.5 * P), H, head)
        for sx in (4.4, -4.4):
            box(name + "_hairSide", (1 * P, 8.0 * P, 10 * P), (sx * P, -0.3 * P, 4 * P), H, head)
        # two thick braids hanging over the shoulders, in front
        for sx in (3.6, -3.6):
            box(name + "_braid", (1.5 * P, 1.5 * P, 14 * P), (sx * P, 2.9 * P, 16 * P), H, root)
            for k in range(5):
                box(name + "_braidKnot", (2.1 * P, 2.1 * P, 1.4 * P), (sx * P, 2.9 * P, (21.5 - k * 2.8) * P), M["braidk"], root)
            box(name + "_braidTie", (1.9 * P, 1.9 * P, 0.8 * P), (sx * P, 2.9 * P, 9.2 * P), M["phonecase"], root)
            box(name + "_braidTip", (2.2 * P, 2.2 * P, 1.6 * P), (sx * P, 2.9 * P, 8.0 * P), M["braidk"], root)
        # phone in right hand
        if pose.get("phone"):
            arm = parts["armR"]
            ph = box(name + "_phone", (3.2 * P, 0.6 * P, 5.5 * P), (0, 2.6 * P, -12.5 * P), M["phonecase"], arm, rot=(R(-80), 0, 0))
            box(name + "_screen", (2.8 * P, 0.1 * P, 5.0 * P), (0, 0.32 * P, 0), M["phone"], ph)
    return root, parts

# ---------- set ----------
W, HGT, LEN = 5.0, 4.0, 26.0
box("floor", (W, LEN, 1.0), (0, -LEN / 2 + 4, -0.5), M["planks"])
box("ceil", (W + 2, LEN, 1.0), (0, -LEN / 2 + 4, HGT + 0.5), M["deep"])
for sx in (1, -1):
    box("wall", (1.0, LEN, HGT), (sx * (W / 2 + 0.5), -LEN / 2 + 4, HGT / 2), M["bricks"])
    for y in (-4.5, -10.5, -16.5):
        box("pillar", (1.0, 1.0, HGT), (sx * (W / 2 - 0.5), y, HGT / 2), M["deep"])
    box("beam", (1.0, 1.0, 1.0), (sx * (W / 2 - 0.5), -1.5, HGT - 0.5), M["deep"])
box("endwall", (W, 1.0, HGT), (0, -LEN + 3.5, HGT / 2), M["deep"])
box("beamX", (W, 1.0, 0.5), (0, -10.5, HGT - 0.25), M["deep"])
# doors (2 blocks tall) on the left wall
for y in (-2.5, -7.5, -13.5):
    box("door", (0.2, 1.0, 2.0), (-W / 2 + 0.05, y, 1.0), M["door"])

def lantern(loc, power):
    x, y, z = loc
    box("chain", (0.04, 0.04, HGT - z - 0.2), (x, y, (HGT + z + 0.2) / 2), M["chain"])
    box("lantern", (6 * P, 6 * P, 7 * P), (x, y, z), M["lantern"])
    box("lanternCap", (4 * P, 4 * P, 2 * P), (x, y, z + 4.5 * P), M["chain"])
    ld = bpy.data.lights.new("lamp", "POINT"); ld.energy = power; ld.color = (1.0, 0.68, 0.35); ld.shadow_soft_size = 0.1
    lo = bpy.data.objects.new("lamp", ld); sc.collection.objects.link(lo); lo.location = (x, y, z - 0.3)
lantern((0.2, -2.6, 3.1), 70)
lantern((0.0, -9.5, 3.1), 14)

# dust motes near the near lantern
for i in range(14):
    box("dust", (0.012, 0.012, 0.012),
        (random.uniform(-0.9, 1.3), random.uniform(-4.0, -1.0), random.uniform(1.6, 3.4)), M["dust"])

# glass shards on the floor
for i in range(11):
    s = random.uniform(0.8, 1.8)
    box("shard", (0.11 * s, 0.05 * s, 0.01), (random.uniform(-0.75, 0.05), random.uniform(-1.55, -0.85), 0.006),
        M["glass"], rot=(R(random.uniform(-6, 6)), R(random.uniform(-6, 6)), R(random.uniform(0, 180))))

# ---------- characters ----------
girl, gp = humanoid("girl", "girl", (-0.85, -2.0, 0), R(-30),
                    {"legL": 28, "legR": -22, "armR": (62, 0, 12), "armL": (-18, 0, -8),
                     "head": (8, 0, -20), "phone": True})
ZS = [((-1.45, -7.4), 12, {"armL": (85, 0, 4), "armR": (70, 0, -6), "head": (6, 22, 10), "legL": 4, "legR": -3}),
      ((0.35, -9.1), -8, {"armL": (95, 0, 0), "armR": (88, 0, 0), "head": (-4, -14, -6)}),
      ((1.25, -8.0), -35, {"armL": (8, 0, 3), "armR": (60, 0, -5), "head": (10, -26, 18), "legL": -3, "legR": 5}),
      ((-0.4, -12.2), 15, {"armL": (90, 0, 0), "armR": (90, 0, 0), "head": (0, 10, 0)})]
ZOMBS = []
for i, ((x, y), rz, zp) in enumerate(ZS):
    ZOMBS.append(humanoid("zombie%d" % i, "zomb", (x, y, 0), R(rz), zp) + (zp,))


# key: warm low light from camera-left, and phone glow on the face
key = bpy.data.lights.new("key", "AREA"); key.energy = 7; key.color = (1.0, 0.75, 0.5); key.size = 1.2
ko = bpy.data.objects.new("key", key); sc.collection.objects.link(ko); ko.location = (-0.2, 0.6, 2.2)
kc = ko.constraints.new("TRACK_TO"); kc.target = bpy.data.objects["girl_head"]; kc.track_axis = "TRACK_NEGATIVE_Z"; kc.up_axis = "UP_Y"
pg = bpy.data.lights.new("phoneglow", "POINT"); pg.energy = 9; pg.color = (0.6, 0.8, 1.0); pg.shadow_soft_size = 0.05
po = bpy.data.objects.new("phoneglow", pg); sc.collection.objects.link(po); po.parent = bpy.data.objects["girl_screen"]; po.location = (0, 0.12, 0)

fogm = bpy.data.materials.new("fog"); fogm.use_nodes = True
_n = fogm.node_tree.nodes; _n.remove(_n["Principled BSDF"])
_v = _n.new("ShaderNodeVolumePrincipled"); _v.inputs["Density"].default_value = 0.022
_v.inputs["Color"].default_value = (0.7, 0.75, 0.85, 1)
fogm.node_tree.links.new(_v.outputs[0], _n["Material Output"].inputs["Volume"])
box("fog", (W - 0.02, LEN - 1, HGT - 0.02), (0, -LEN / 2 + 3.5, HGT / 2), fogm)
# ---------- world, camera, render ----------
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True
wd.node_tree.nodes["Background"].inputs["Color"].default_value = (0.004, 0.005, 0.009, 1)
wd.node_tree.nodes["Background"].inputs["Strength"].default_value = 1.0
fill = bpy.data.lights.new("fill", "AREA"); fill.energy = 40; fill.color = (0.45, 0.55, 0.9); fill.size = 3
fo = bpy.data.objects.new("fill", fill); sc.collection.objects.link(fo); fo.location = (0, 3.5, 2.5); fo.rotation_euler = (R(80), 0, 0)

cd = bpy.data.cameras.new("cam"); cd.lens = 26
cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0.55, 2.3, 1.0)
tgt = empty("tgt", (-0.55, -6.0, 1.5))
c = cam.constraints.new("TRACK_TO"); c.target = tgt; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"

sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMP
sc.cycles.use_denoising = True
try: sc.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception: pass
sc.cycles.max_bounces = int(os.environ.get("BOUNCES", "6"))
sc.cycles.volume_step_rate = float(os.environ.get("VSTEP", "1"))
sc.cycles.use_adaptive_sampling = True
sc.render.resolution_x = RX; sc.render.resolution_y = RY; sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = 0.75
sc.render.filepath = OUT; sc.render.image_settings.file_format = "PNG"

FR = os.environ.get("FRAMES", "")
if os.environ.get("ANIM") == "1" or FR:
    exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "vx_anim.py")).read())
    if FR:
        frames = [int(v) for v in FR.split(",")]
    else:
        frames = list(range(int(os.environ["START"]), int(os.environ["END"]) + 1))
    os.makedirs(OUT, exist_ok=True)
    for f in frames:
        sc.frame_set(f)
        sc.render.filepath = os.path.join(OUT, "%04d.png" % f)
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print("FRAME %d RENDER_SECONDS %.1f" % (f, time.time() - t0), flush=True)
else:
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print("RENDER_SECONDS %.1f" % (time.time() - t0))
