# Storyboard key frames for "JJ and Mikey SWAPPED BODIES?!" (unofficial Maizen fan work), one frame per shot of shotlist_v2.
# Re-uses rig_scene.py (R-G Simple MC Rig by Ra-gu, MIT; our block textures, rig appends, posing helpers, camera, render) by
# executing its generic parts, then builds the storyboard map (JJ's plank house with an interior shelf, a pond with an island,
# lily pads, a dock and a dock post, a forest to the north, a small village yard for the flashback), props (one half-red/half-green
# totem with 3 pips, hourglass, bow, arrow, bread, chicken, cow ...), a zombie and a villager on the same rig (our own skins,
# sb_skins.py) and the eyes-swap rule (eyes and brows follow the MIND, the body keeps its own mouth).
# Shots live in sb_shots.py (one function per shot number).
# env: SHOT = sbNN (01..69) ; SAMP (16), RX (960), RY (540) ; RIG_BLEND
# usage: blender -b --factory-startup -P sb_scene.py -- OUTDIR
import bpy, sys, os, math, time, random
import numpy as np
from mathutils import Vector, Quaternion, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
_RS = open(os.path.join(HERE, "rig_scene.py")).read()
_SEG_A = _RS.split("# ---------------- the set ----------------")[0]
_SEG_BC = _RS.split("# ---------------- sky + sun ----------------")[1].split("# ---------------- shots ----------------")[0]
exec(compile(_SEG_A, "rig_scene.py[A]", "exec"), globals())      # scene settings, textures, materials, block builder
SHOTN = int(os.environ.get("SHOT", "sb01").replace("sb", ""))
sc.render.use_motion_blur = False
sc.cycles.adaptive_threshold = 0.05
sc.cycles.max_bounces = 3; sc.cycles.diffuse_bounces = 2; sc.cycles.transparent_max_bounces = 12
log("SB shot", SHOTN, "samples", SAMP, RX, RY)

def BW(bx, by): return ((bx + 0.5) * B, (by + 0.5) * B)          # block centre -> metres

# ---------------- extra textures ----------------
def target_tex(x, y, rr):
    d = max(abs(x - 7.5), abs(y - 7.5))
    if d < 2: return hx("d42a1e")
    if d < 4: return hx("f2efe6")
    if d < 6: return hx("d42a1e")
    return hx("f2efe6") if d < 7.5 else hx("c8b48a")
mk("target", target_tex, 50)
MAT["target"] = mat_tex("m_target", TX["target"])

# ---------------- small geometry helpers ----------------
def flat(name, hexcol, emit=0.0, alpha=None, rough=0.8):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    b = m.node_tree.nodes.get("Principled BSDF")
    c = s2l(hexcol) if isinstance(hexcol, str) else hexcol
    b.inputs["Base Color"].default_value = tuple(c) + (1.0,); b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.2
    if emit: b.inputs["Emission Color"].default_value = tuple(c) + (1.0,); b.inputs["Emission Strength"].default_value = emit
    if alpha is not None: b.inputs["Alpha"].default_value = alpha
    return m
def s2l(h):
    def c(v):
        v = int(v, 16) / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    h = h.lstrip("#"); return (c(h[0:2]), c(h[2:4]), c(h[4:6]))
_MC = {}
def M(hexcol, emit=0.0, alpha=None):
    k = (hexcol, emit, alpha)
    if k not in _MC: _MC[k] = flat("f_%s_%g_%s" % (hexcol, emit, alpha), hexcol, emit, alpha)
    return _MC[k]
CUBE = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]
CF = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]
def boxes(name, items, loc=(0, 0, 0), rotz=0.0, parent=None, shadow=True):
    """items: list of ((x0,y0,z0),(x1,y1,z1), material) in local metres -> ONE mesh object"""
    verts, faces, mids, mats = [], [], [], []
    for (a, b_, m) in items:
        if m not in mats: mats.append(m)
        base = len(verts)
        for c in CUBE: verts.append(tuple(a[i] + c[i] * (b_[i] - a[i]) for i in range(3)))
        for f in CF: faces.append(tuple(base + i for i in f)); mids.append(mats.index(m))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    for m in mats: me.materials.append(m)
    for p, mi in zip(me.polygons, mids): p.material_index = mi
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ob.location = loc; ob.rotation_euler.z = rotz
    if parent: ob.parent = parent
    ob.visible_shadow = shadow
    return ob
def cbox(c, s, m):          # centred box item
    return ((c[0] - s[0] / 2, c[1] - s[1] / 2, c[2] - s[2] / 2), (c[0] + s[0] / 2, c[1] + s[1] / 2, c[2] + s[2] / 2), m)
def uvbox(name, size, loc, mat, rotz=0.0):
    """box whose six faces each carry the full texture (crates, target, log seat, shelf)"""
    sx, sy, sz = size
    v, f, uv = [], [], []
    for (a, b_, c, d) in [((0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)), ((1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)),
                          ((1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)), ((0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)),
                          ((0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)), ((0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0))]:
        base = len(v)
        for p in (a, b_, c, d): v.append(((p[0] - 0.5) * sx, (p[1] - 0.5) * sy, p[2] * sz))
        f.append((base, base + 1, base + 2, base + 3)); uv += UVQ
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update()
    ul = me.uv_layers.new(name="UV")
    for i, l in enumerate(me.loops): ul.data[i].uv = uv[i]
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.location = loc; ob.rotation_euler.z = rotz
    return ob
def scatter(name, centre, n, rad, size, cols, seed=1, zr=None, emit=0.0, alpha=None, shadow=False):
    rs = random.Random(seed); items = []
    for i in range(n):
        a = rs.uniform(0, 2 * math.pi); r = rad * math.sqrt(rs.random())
        z = rs.uniform(*(zr or (-rad, rad)))
        s = size * rs.uniform(0.6, 1.3)
        items.append(cbox((centre[0] + math.cos(a) * r, centre[1] + math.sin(a) * r, centre[2] + z), (s, s, s), M(rs.choice(cols), emit, alpha)))
    return boxes(name, items, shadow=shadow)

# ---------------- the storyboard map ----------------
# ground: x -34..24, y -26..40 (blocks); north hills; JJ's house at x 2..8, y 4..10 (door south); pond x -20..-7, y -14..-1
fill("grass", -34, 24, -26, 40, 0, 0); fill("dirt", -34, 24, -26, 40, -1, -1)
for x in range(-34, 25):
    for y in range(35, 41):
        h = int(1.5 + 1.2 * math.sin(x * 0.33) + 1.0 * math.sin(y * 0.7 + x * 0.2) + (y - 35) * 0.5)
        for z in range(1, max(1, h) + 1): blk("dirt" if z < h else "grass", x, y, z)
for x in range(16, 25):                                          # low hills east
    for y in range(-26, 35):
        h = int(0.8 + 1.2 * math.sin(y * 0.3) + (x - 16) * 0.35)
        for z in range(1, max(1, h) + 1): blk("dirt" if z < h else "grass", x, y, z)
for y in range(-26, 4):                                           # path from the door south + toward the dock
    blk("path", 5, y, 0)
for x in range(-6, 5): blk("path", x, -8 if x < 0 else -6, 0)
HX0, HX1, HY0, HY1 = 2, 8, 4, 10
for x in range(HX0, HX1 + 1):
    for y in range(HY0, HY1 + 1):
        blk("oak", x, y, 0)
        if x in (HX0, HX1) or y in (HY0, HY1):
            corner = x in (HX0, HX1) and y in (HY0, HY1)
            for z in range(1, 5): blk("log" if corner else ("cobble" if z == 1 else "oak"), x, y, z)
for (x, y, z) in [(5, HY0, 1), (5, HY0, 2)]: BLK.pop((x, y, z), None)
for (x, y, z) in [(3, HY0, 2), (7, HY0, 2), (HX0, 6, 2), (HX0, 8, 2), (HX1, 8, 2), (4, HY1, 2), (6, HY1, 2)]: blk("glass", x, y, z)
for i, z in enumerate(range(5, 9)):
    for x in range(HX0 - 1 + i, HX1 + 2 - i):
        for y in range(HY0 - 1 + i, HY1 + 2 - i):
            if i == 0 or x in (HX0 - 1 + i, HX1 + 1 - i) or y in (HY0 - 1 + i, HY1 + 1 - i) or z == 8:
                blk("log" if i == 0 and (x in (HX0 - 1, HX1 + 1) and y in (HY0 - 1, HY1 + 1)) else "oak", x, y, z)
blk("chest", 7, 9, 1); blk("craft", 3, 9, 1)
# pond: edge ring 1 block deep (waist-deep), interior 3 blocks deep; island 3x3 in the middle; dock from the east bank
PX0, PX1, PY0, PY1 = -20, -7, -14, -1
for x in range(PX0, PX1 + 1):
    for y in range(PY0, PY1 + 1):
        deep = PX0 + 2 <= x <= PX1 - 2 and PY0 + 2 <= y <= PY1 - 2
        for z in ((0, -1, -2) if deep else (0,)): BLK.pop((x, y, z), None)
        if deep: fill("dirt", x, x, y, y, -3, -3)
        else: blk("dirt", x, y, -1)
IS_X0, IS_X1, IS_Y0, IS_Y1 = -15, -13, -9, -7
fill("dirt", IS_X0, IS_X1, IS_Y0, IS_Y1, -2, -1); fill("grass", IS_X0, IS_X1, IS_Y0, IS_Y1, 0, 0)
fill("dirt", -11, -11, -8, -8, -2, -1); blk("log", -11, -8, 0); blk("log", -11, -8, 1)      # dock post (top at 1 block)
WATER_Z = -2 * PX
ISLAND_C = (-13.18, -7.32); POST_TOP = (BW(-11, -8)[0], BW(-11, -8)[1], 1 * B); DOCK_C = (-7.81, -7.81)
# trees: a few around the pond/house, a forest to the north (path + clearing kept open), none to the west (sunset)
def tree(x, y, h=5, leaves="leaves"):
    for z in range(1, h + 1): blk("log", x, y, z)
    for z in (h - 1, h):
        for dx in range(-2, 3):
            for dy in range(-2, 3):
                if (dx, dy) == (0, 0) or (abs(dx) == 2 and abs(dy) == 2 and rr.random() < 0.6): continue
                BLK.setdefault((x + dx, y + dy, z), leaves)
    for z in (h + 1, h + 2):
        for dx in range(-1, 2):
            for dy in range(-1, 2):
                if z == h + 2 and abs(dx) + abs(dy) == 2: continue
                BLK.setdefault((x + dx, y + dy, z), leaves)
rr = random.Random(11)
for (x, y, h, l) in [(-4, -3, 5, "leaves"), (12, 8, 5, "leaves2"), (13, -4, 6, "leaves"), (11, 18, 6, "leaves2"), (-2, 6, 5, "leaves2"),
                     (0, -16, 5, "leaves"), (10, -14, 6, "leaves2")]:
    tree(x, y, h, l)
PATH = [(-13, 0), (-13, 8), (-14, 14), (-14, 19), (-16, 22), (-19, 28)]
def near_path(x, y):
    for (ax, ay), (bx_, by_) in zip(PATH, PATH[1:]):
        vx, vy = bx_ - ax, by_ - ay; L2 = vx * vx + vy * vy
        t = max(0, min(1, ((x - ax) * vx + (y - ay) * vy) / L2)); px_, py_ = ax + t * vx, ay + t * vy
        if (x - px_) ** 2 + (y - py_) ** 2 < 12: return True
    return (x + 17) ** 2 + (y - 23) ** 2 < 30
for gx in range(-32, -2, 4):
    for gy in range(6, 34, 4):
        x, y = gx + rr.randint(-1, 1), gy + rr.randint(-1, 1)
        if near_path(x, y) or (x > -6 and y < 12): continue
        tree(x, y, rr.choice([5, 6, 6, 7]), rr.choice(["leaves", "leaves2"]))
build_blocks()
DOOR = tex_box("door", (B, 3 * PX, 2 * B), (5 * B + 1.5 * PX, (HY0 + 1.5) * B, 0), MAT["odoor"], MAT["oak"], rotz=math.radians(90))
DOOR.location = (5 * B + 1.5 * PX, (HY0 + 1.5) * B, 0)
# water (pixel water texture, alpha) + dock planks (thin boxes, one block wide x2) + a few flowers
def water_tex(x, y, rr):
    v = rr.random(); base = (0.16, 0.36, 0.86) if v < 0.6 else ((0.20, 0.44, 0.92) if v < 0.85 else (0.12, 0.28, 0.74))
    if (x + 2 * y) % 7 == 0: base = (0.32, 0.56, 0.98)
    return base + (1.0,)
mk("water", water_tex, 40)
wm = mat_tex("m_water", TX["water"], rough=0.06)
wb = wm.node_tree.nodes["Principled BSDF"]; wb.inputs["Alpha"].default_value = 0.66; wb.inputs["Specular IOR Level"].default_value = 0.5
wv = [(PX0 * B, PY0 * B, WATER_Z), ((PX1 + 1) * B, PY0 * B, WATER_Z), ((PX1 + 1) * B, (PY1 + 1) * B, WATER_Z), (PX0 * B, (PY1 + 1) * B, WATER_Z)]
wme = bpy.data.meshes.new("water"); wme.from_pydata(wv, [], [(0, 1, 2, 3)]); wme.update()
wul = wme.uv_layers.new(name="UV")
for i, l in enumerate(wme.loops): wul.data[i].uv = (UVQ[i][0] * (PX1 - PX0 + 1), UVQ[i][1] * (PY1 - PY0 + 1))
wme.materials.append(wm); WATER = bpy.data.objects.new("water", wme); sc.collection.objects.link(WATER); WATER.visible_shadow = False
DOCK = uvbox("dock", (4 * B, 2 * B, 0.14), (-8 * B, -8 * B, -0.14), MAT["oak"])
for i, (x, y) in enumerate([(1, 1), (-2, 2), (8, 2), (9, 0), (-1, -2), (3, -3), (10, -4), (-3, -6), (7, -6), (-3, 4), (-5, -12), (-24, -6), (-22, 2)]):
    sprite("flower%d" % i, MAT["poppy" if i % 2 else "dandelion"], ((x + 0.5) * B, (y + 0.5) * B, 0), 0.6 * B)

# shelf inside the house (east inner wall), lily pads, reeds
SHELF_TOP = 1.25
SHELF = uvbox("shelf", (0.32, 1.5, 0.06), (8 * B - 0.16, 6.55, SHELF_TOP - 0.06), MAT["oak"])
uvbox("shelf_br1", (0.3, 0.06, 0.25), (8 * B - 0.15, 5.95, SHELF_TOP - 0.31), MAT["oak"]); uvbox("shelf_br2", (0.3, 0.06, 0.25), (8 * B - 0.15, 7.15, SHELF_TOP - 0.31), MAT["oak"])
def lily_pads(spots, seed=3):
    rs = random.Random(seed); items = []
    for (x, y) in spots:
        s = rs.uniform(0.45, 0.7)
        items.append(cbox((x, y, WATER_Z + 0.012), (s, s, 0.02), M(rs.choice(["2f8f2a", "3a9a30", "28802a"]))))
        if rs.random() < 0.3: items.append(cbox((x + 0.08, y - 0.05, WATER_Z + 0.06), (0.1, 0.1, 0.08), M("f07ab0")))
    return boxes("lilypads", items)
LILY_SPOTS = [(-15.9, -2.6), (-16.6, -4.0), (-11.2, -2.8), (-10.6, -4.6), (-17.2, -9.8), (-16.2, -11.6), (-9.4, -11.2), (-11.6, -12.2),
              (-14.6, -12.6), (-18.4, -6.2), (-8.6, -3.2), (-12.9, -2.2)]
lily_pads(LILY_SPOTS)
def reeds(x, y, n=7, seed=5, h=0.9):
    rs = random.Random(seed); items = []
    for i in range(n):
        dx, dy = rs.uniform(-0.3, 0.3), rs.uniform(-0.3, 0.3); hh = h * rs.uniform(0.6, 1.2)
        items.append(cbox((x + dx, y + dy, hh / 2), (0.035, 0.035, hh), M(rs.choice(["4a8a2a", "5a9a30", "3a7a22"]))))
        if rs.random() < 0.5: items.append(cbox((x + dx, y + dy, hh + 0.06), (0.06, 0.06, 0.14), M("6b4423")))
    return boxes("reeds_%d" % seed, items)
for i, (x, y) in enumerate([(-5.6, -1.6), (-6.4, -13.9), (-19.8, -0.6), (-8.0, 0.4), (-14.0, -14.2), (-12.0, -5.95), (-14.3, -8.7)]):
    reeds(x, y, seed=20 + i)
# MC-like flat clouds
CLOUD_M = flat("cloud", (1, 1, 1), 0.6)
CLOUDS = []
for i, (cx, cy, w_, d_) in enumerate([(-30, 90, 24, 10), (15, 110, 30, 12), (55, 95, 20, 8), (-60, 120, 28, 12), (35, 70, 14, 6), (-90, 40, 26, 10),
                                      (-120, -20, 30, 12), (-80, -60, 22, 9), (40, -80, 26, 10)]):
    c = boxes("cloud%d" % i, [cbox((0, 0, 0), (w_, d_, 1.6), CLOUD_M)], loc=(cx, cy, 34), shadow=False); CLOUDS.append(c)

# ---------------- sky, sun, characters, posing, camera (rig_scene.py generic parts) ----------------
exec(compile("# sky + sun\n" + _SEG_BC, "rig_scene.py[BC]", "exec"), globals())
import rig_face, rig_skins, sb_skins
interior = bpy.data.objects.new("room", bpy.data.lights.new("room", "AREA")); sc.collection.objects.link(interior)
interior.data.shape = "RECTANGLE"; interior.data.size = 4 * B; interior.data.size_y = 4 * B; interior.data.energy = 220
interior.data.color = (1.0, 0.93, 0.82); interior.location = (5.5 * B, 7.5 * B, 3.8 * B)
cam.data.clip_start = 0.02

CH = {"JJ": JJ, "Mikey": MK}
def need(tag):
    """append the zombie ('ZB') or the villager ('VL') rig on demand"""
    if tag in CH: return CH[tag]
    ch = append_rig(tag, {"ZB": "zombie", "VL": "villager"}[tag])
    ch["arm"].location = (0, 0, 0); ground(ch)
    FACE[tag] = rig_face.build_face(ch["arm"], tag, "jj", ch["col"])
    CH[tag] = ch
    if tag == "VL":       # the big nose: a 2x4 px block sticking 2.2 px out of the face
        slab("nose_VL", 3.0, 5.0, -7.6, -3.6, -2.2, -0.02, M("b98a62"), FACE[tag]["root"], ch["col"])
    hide(ch)
    return ch
def slab(name, x0, x1, z0, z1, y0, y1, mat, parent, col, rot=0.0):
    ob = rig_face.slab(name, x0, x1, z0, z1, y0, y1, mat, parent, col)
    if rot:
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        me = ob.data
        for v in me.vertices: v.co.x -= cx; v.co.z -= cz
        ob.location = (cx, 0, cz); ob.rotation_euler = (0, rot, 0)
    return ob
OFFN = [0]
def hide(ch):
    OFFN[0] += 1; a = ch["arm"]; a.location = (150 + 4 * OFFN[0], 150, 0); a.rotation_euler = (0, 0, 0)

# ---------------- placement ----------------
BODY_PARTS = {"Body", "Face", "L_Arm", "R_Arm", "L_Leg", "R_Leg"}
def settle(ch, floor=0.0):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); zmin = 1e9
    for o in ch["objs"]:
        if o.type == "MESH" and o.name.split(".")[0] in BODY_PARTS and not o.hide_render:
            oe = o.evaluated_get(dg); me = oe.data; n = len(me.vertices)
            co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
            Mw = np.array(oe.matrix_world)
            z = co @ Mw[2, :3] + Mw[2, 3]; zmin = min(zmin, float(z.min()))
    ch["arm"].location.z += floor - zmin
def fac(a, b):
    """facing angle (deg) for a character at a looking toward b (0 = -Y, 90 = +X)"""
    return math.degrees(math.atan2(b[0] - a[0], -(b[1] - a[1])))
def put(ch, x, y, facing=0.0, floor=0.0, pitch=0.0, roll=0.0, z=None):
    a = ch["arm"]; a.location = (x, y, 0.0)
    a.rotation_euler = Euler((math.radians(roll), math.radians(pitch), math.radians(-90 + facing)), "XYZ")
    if z is not None: a.location.z = z
    else: settle(ch, floor)
    bpy.context.view_layer.update()
def bone_w(ch, name, which="head"):
    bpy.context.view_layer.update()
    pb = P(ch, name); return ch["arm"].matrix_world @ (pb.head if which == "head" else pb.tail)
def hand(ch, side="R"): return bone_w(ch, side + "_Arm_Item")
def head_c(ch):       # centre of the head cube in world space
    a = ch["arm"]; hb = P(ch, "head"); bpy.context.view_layer.update()
    return a.matrix_world @ ((hb.head + hb.tail) / 2)
def fwd(ch):
    m = ch["arm"].matrix_world.to_3x3().normalized(); v = m @ Vector((1, 0, 0)); return v.normalized()
def attach(ob, ch, bone):
    bpy.context.view_layer.update(); mw = ob.matrix_world.copy()
    ob.parent = ch["arm"]; ob.parent_type = "BONE"; ob.parent_bone = bone
    bpy.context.view_layer.update(); ob.matrix_world = mw; bpy.context.view_layer.update()

# ---------------- poses (armature space: X forward, Y character's left, Z up; arm/leg Y- = forward) ----------------
def armR(ch, fwd_=0, out=0, elbow=0.0):
    if fwd_: rot(ch, "R_Arm", "Y", -fwd_)
    if out: rot(ch, "R_Arm", "X", -out)
    if elbow: bend(ch, "R_Arm_Bottom", -elbow)
def armL(ch, fwd_=0, out=0, elbow=0.0):
    if fwd_: rot(ch, "L_Arm", "Y", -fwd_)
    if out: rot(ch, "L_Arm", "X", out)
    if elbow: bend(ch, "L_Arm_Bottom", -elbow)
def legs(ch, l=0, r=0, kl=0.0, kr=0.0, outl=0, outr=0):
    if l: rot(ch, "L_Leg", "Y", -l)
    if r: rot(ch, "R_Leg", "Y", -r)
    if outl: rot(ch, "L_Leg", "X", outl)
    if outr: rot(ch, "R_Leg", "X", -outr)
    if kl: bend(ch, "L_Leg_Bottom", kl)
    if kr: bend(ch, "R_Leg_Bottom", kr)
def headrot(ch, turn=0, nod=0, tilt=0):
    if turn: rot(ch, "head", "Z", turn)
    if nod: rot(ch, "head", "Y", nod)
    if tilt: rot(ch, "head", "X", tilt)
def pose(ch, name="stand", **k):
    reset(ch)
    if name == "stand": armR(ch, 4, 4); armL(ch, -3, 4)
    elif name == "arms_fwd": armR(ch, 88, -4, 0.1); armL(ch, 85, -4, 0.1); legs(ch, 16, -12, 0.0, 0.25)
    elif name == "walk": legs(ch, 24, -22, 0.1, 0.35); armR(ch, 22, 4, 0.2); armL(ch, -20, 4, 0.2)
    elif name == "run": legs(ch, 45, -35, 0.25, 1.0); armR(ch, 50, 6, 1.2); armL(ch, -40, 6, 1.0); rot(ch, "Chest", "Y", 8)
    elif name == "bow_draw": armL(ch, 90, 0, 0.0); armR(ch, 88, -8, 1.9); rot(ch, "Chest", "Z", 6)
    elif name == "bow_up": armL(ch, 140, 0, 0.0); armR(ch, 135, -8, 1.9)
    elif name == "bow_low": armL(ch, 30, 6, 0.3); armR(ch, 6, 4, 0.2)
    elif name == "bow_back": armL(ch, -45, 10, 0.5); armR(ch, -40, 10, 0.6)
    elif name == "flex": armR(ch, 0, 85, 1.8); armL(ch, 20, 8, 0.3)
    elif name == "rub_arm": armR(ch, 45, -30, 1.7); armL(ch, 12, 6, 0.2)
    elif name == "hold_up": armR(ch, 165, 6, 0.2); armL(ch, 10, 8, 0.2)
    elif name == "hold_fwd": armR(ch, 80, -6, 0.3); armL(ch, 8, 6, 0.2)
    elif name == "both_fwd": armR(ch, 75, -14, 0.4); armL(ch, 75, -14, 0.4)
    elif name == "thrown": armR(ch, -20, 70, 0.4); armL(ch, -20, 70, 0.4); legs(ch, 30, -10, 0.2, 0.5)
    elif name == "sit": legs(ch, 90, 90, 1.5, 1.5); armR(ch, 10, 8, 0.2); armL(ch, 10, 8, 0.2)
    elif name == "sit_floor": legs(ch, 88, 82, 0.1, 0.25); armR(ch, 25, 15, 0.3); armL(ch, 25, 15, 0.3)
    elif name == "lie": armR(ch, 0, 40, 0.3); armL(ch, 0, 35, 0.2); legs(ch, 0, 0, 0.0, 0.0, 8, 8)
    elif name == "flail": armR(ch, 20, 140, 0.6); armL(ch, 10, 125, 0.7); legs(ch, 28, -18, 0.6, 0.3)
    elif name == "hands_look": armR(ch, 60, -10, 1.1); armL(ch, 60, -10, 1.1)
    elif name == "scream": armR(ch, 40, 40, 1.6); armL(ch, 40, 40, 1.6)
    elif name == "shell_feel": armR(ch, -40, 25, 0.9); armL(ch, -40, 25, 0.9)
    elif name == "float_back": armR(ch, 0, 70, 0.2); armL(ch, 0, 70, 0.2); legs(ch, 10, 10, 0.1, 0.1, 6, 6)
    elif name == "paddle": armR(ch, 0, 80, 0.5); armL(ch, 0, 70, 0.4); legs(ch, 60, 25, 0.6, 0.2)
    elif name == "torpedo": armR(ch, -25, 6, 0.0); armL(ch, -25, 6, 0.0)
    elif name == "laugh": armR(ch, 35, -12, 1.5); armL(ch, 35, -12, 1.5); rot(ch, "Chest", "Y", -10)
    elif name == "creep": legs(ch, 35, -10, 0.9, 0.6); armR(ch, 70, -6, 0.3); armL(ch, 55, -6, 0.4); rot(ch, "Chest", "Y", 18)
    elif name == "hug": armR(ch, 85, -40, 0.9); armL(ch, 85, -40, 0.9)
    elif name == "point": armR(ch, 85, 30, 0.0); armL(ch, 8, 6, 0.2)
    elif name == "hand_face": armR(ch, 70, -25, 2.0); armL(ch, 8, 6, 0.2)
    elif name == "knock_shell": armR(ch, -30, 30, 1.6); armL(ch, 15, 8, 0.4)
    elif name == "tread": armR(ch, 15, 55, 0.6); armL(ch, 15, 55, 0.6); legs(ch, 20, -10, 0.5, 0.4)
    elif name == "reach_back": armR(ch, 70, -10, 0.1); armL(ch, -30, 10, 0.2); legs(ch, 30, -25, 0.2, 0.6)
    elif name == "lead_bread": armL(ch, -45, 15, 0.1); armR(ch, 40, 6, 1.0); legs(ch, 40, -30, 0.3, 0.9); rot(ch, "Chest", "Y", 8)
    elif name == "hold_shard": armR(ch, 95, -25, 0.3); armL(ch, 95, -25, 0.3)
    elif name == "touch": armR(ch, 85, -18, 0.2); armL(ch, 10, 6, 0.2)
    elif name == "rest_neck": armR(ch, 70, -30, 2.0); armL(ch, 10, 8, 0.3)
    elif name == "place": armR(ch, 70, -10, 0.4); armL(ch, 70, -10, 0.4); rot(ch, "Chest", "Y", 10)
    elif name == "trip": armR(ch, 60, 60, 0.3); armL(ch, 30, 80, 0.3); legs(ch, -30, 45, 0.6, 0.1)
    else: log("unknown pose", name)
    for kk, vv in k.items():
        if kk == "turn": headrot(ch, turn=vv)
        elif kk == "nod": headrot(ch, nod=vv)
        elif kk == "tilt": headrot(ch, tilt=vv)
        elif kk == "lean": rot(ch, "Chest", "Y", vv)
        elif kk == "twist": rot(ch, "Chest", "Z", vv)

# ---------------- eyes follow the MIND, the body keeps its mouth ----------------
EYECOL = {"JJ": ([1.0, 1.0, 1.0], [0.10, 0.58, 0.88], True), "VIL": ([1.0, 1.0, 1.0], [0.12, 0.55, 0.12], True),
          "ZOM": ([0.02, 0.02, 0.02], [0.0, 0.0, 0.0], False)}
RIGMOOD = {   # eyes, lids, lid_tilt, pupil_scale, blink
    "neutral": ("B", (0.0, 0.15), 0.0, 1.0, 0.0), "happy": ("B", (0.0, 0.45), 0.0, 1.0, 0.0), "laugh": ("B", (0.0, 0.0), 0.0, 1.0, 1.0),
    "scared": ("C", (0.0, 0.0), 0.35, 0.6, 0.0), "shock": ("C", (0.0, 0.0), 0.2, 0.55, 0.0), "scream": ("C", (0.0, 0.0), 0.3, 0.5, 0.0),
    "angry": ("B", (0.35, 0.0), -0.3, 1.0, 0.0), "sad": ("B", (0.3, 0.0), 0.3, 1.0, 0.0), "soft": ("B", (0.25, 0.0), 0.28, 1.0, 0.0),
    "sleepy": ("A", (0.55, 0.0), 0.0, 1.0, 0.0), "closed": ("B", (0.0, 0.0), 0.0, 1.0, 1.0), "determined": ("A", (0.35, 0.3), -0.15, 0.8, 0.0),
    "envy": ("B", (0.4, 0.1), -0.2, 1.0, 0.0), "strain": ("A", (0.4, 0.3), -0.25, 0.8, 0.0), "blank": ("B", (0.0, 0.0), 0.0, 0.8, 0.0)}
DOTMOOD = {   # Mikey face piece (Mikey body + Mikey mind)
    "neutral": {}, "happy": dict(brow_y=0.6, blink=0.3), "laugh": dict(blink=0.9, brow_y=0.5), "scared": dict(eye_size=2, brow_y=0.8, brow_tilt=18),
    "shock": dict(eye_size=2, brow_y=1.0, brow_tilt=8), "scream": dict(eye_size=2, brow_y=1.0, brow_tilt=12), "angry": dict(brow_tilt=-25, brow_y=-0.5, blink=0.2),
    "sad": dict(brow_tilt=18, brow_y=0.2, blink=0.25), "soft": dict(brow_tilt=12, blink=0.2), "sleepy": dict(blink=0.6, brow_y=-0.2), "closed": dict(blink=1.0),
    "determined": dict(blink=0.5, brow_tilt=-15, brow_y=-0.3), "envy": dict(blink=0.45, brow_tilt=-12), "strain": dict(blink=0.6, brow_tilt=-20, brow_y=-0.4),
    "blank": dict()}
DOTSTATIC = {"neutral": (1, 1), "happy": (1, 0.6), "laugh": (1.2, 0.25), "scared": (1.6, 1.6), "shock": (1.7, 1.7), "scream": (1.7, 1.7), "angry": (1, 0.6),
             "sad": (1, 0.8), "soft": (1, 0.8), "sleepy": (1, 0.35), "closed": (1.2, 0.2), "determined": (1, 0.45), "envy": (1, 0.55), "strain": (1.1, 0.3),
             "blank": (1, 1)}
JJMOUTH = {"neutral": None, "happy": dict(mouth_width=4, mouth_open=0.55, tongue=0.4), "laugh": dict(mouth_width=4, mouth_open=1.0, tongue=0.7),
           "scared": dict(mouth_width=2, mouth_open=0.7, tongue=0.3), "shock": dict(mouth_width=3, mouth_open=1.0, tongue=0.6),
           "scream": dict(mouth_width=4, mouth_open=1.0, tongue=0.8), "angry": dict(mouth_width=3, mouth_open=0.12, tongue=0.0), "sad": None, "soft": None,
           "sleepy": dict(mouth_width=2, mouth_open=0.35, tongue=0.0), "closed": None, "determined": None, "envy": dict(mouth_width=2, mouth_open=0.08, tongue=0.0),
           "strain": dict(mouth_width=3, mouth_open=0.5, tongue=1.0, mouth_x=1.0), "blank": None, "groan": dict(mouth_width=2, mouth_open=0.7, tongue=0.0),
           "yawn": dict(mouth_width=3, mouth_open=1.0, tongue=0.5)}
MKMOUTH = {"neutral": {}, "happy": dict(mouth_open=1.7, mouth_width=5, mouth_x=-0.5), "laugh": dict(mouth_open=2.0, mouth_width=5, mouth_x=-0.5),
           "scared": dict(mouth_width=2, mouth_open=1.2, mouth_notch=0, tongue=0, mouth_x=1), "shock": dict(mouth_open=1.8, mouth_width=4, mouth_notch=0, tongue=0.5),
           "scream": dict(mouth_open=2.0, mouth_width=4, mouth_notch=0, tongue=0.6), "angry": dict(mouth_open=0, mouth_width=4, mouth_notch=0, tongue=0),
           "sad": dict(mouth_open=0.3, mouth_width=3, mouth_notch=0, tongue=0), "soft": dict(mouth_open=0.4, mouth_width=3, mouth_notch=0, tongue=0),
           "sleepy": dict(mouth_open=0.4, mouth_width=3), "closed": dict(), "determined": dict(mouth_open=0, mouth_width=3, mouth_notch=0, tongue=0),
           "envy": dict(mouth_open=0.2, mouth_width=3, mouth_notch=0, tongue=0), "strain": dict(mouth_open=1.0, mouth_width=4, tongue=1),
           "blank": dict(mouth_open=0.1, mouth_width=3, mouth_notch=0, tongue=0), "yawn": dict(mouth_open=2.0, mouth_width=4, mouth_notch=0, tongue=0.8),
           "groan": dict(mouth_open=1.0, mouth_width=3, mouth_notch=0, tongue=0)}
EXTRA = {}       # per-character extra face slabs created for this shot
def _extra(ch, key, mk_):
    tag = ch["tag"]
    if (tag, key) not in EXTRA: EXTRA[(tag, key)] = mk_()
    return EXTRA[(tag, key)]
def mind(ch, who, mood="neutral", mouth=None, look=(0, 0)):
    """eyes + brows of mind `who` (JJ / MK / VIL / ZOM) on body ch, mood; mouth = mood name for the body's own mouth (default = mood)"""
    tag = ch["tag"]; root = FACE[tag]["root"]; col = ch["col"]; mouth = mouth or mood
    ch["mind"] = who
    if tag == "Mikey":
        for k in ("eyeR", "eyeL", "browR", "browL"): FACE["Mikey"][k].hide_render = (who != "MK")
    if who == "MK" and tag == "Mikey":
        fset(ch, **DOTMOOD.get(mood, {}))
    elif who == "MK":       # Mikey's black dot eyes on another body (JJ's): rig eyes off, static slabs in the outermost columns, row 4
        for s in ("R", "L"): P(ch, s + "_Eye").scale = (0, 1, 0)
        w, h = DOTSTATIC.get(mood, (1, 1)); w, h = w * 1.2, h * 1.2
        blk_ = M("070707")
        slab("doteyeR_" + tag + "_x", 1.0, 1.0 + w, -4.6 - h / 2, -4.6 + h / 2, -0.14, -0.03, blk_, root, col)
        slab("doteyeL_" + tag + "_x", 7.0 - w, 7.0, -4.6 - h / 2, -4.6 + h / 2, -0.14, -0.03, blk_, root, col)
    else:
        e, lids, tilt, ps, bl = RIGMOOD.get(mood, RIGMOOD["neutral"])
        eye_colors(ch, *EYECOL[who])
        face(ch, eyes=e, pupil=look, pupil_scale=ps, lids=lids, lid_tilt=tilt, blink=bl)
        if who == "JJ" and tag != "JJ":          # JJ's brown brows on Mikey's body
            by = {"scared": 0.7, "shock": 0.9, "scream": 0.9, "angry": -0.3, "sad": 0.2, "soft": 0.2}.get(mood, 0.0)
            bt = {"scared": 0.35, "shock": 0.2, "scream": 0.3, "angry": -0.35, "sad": 0.35, "soft": 0.3, "envy": -0.25, "strain": -0.3, "determined": -0.25}.get(mood, 0.0)
            bm = M("5a2f22")
            slab("jjbrowR_x", 0.7, 2.9, -3.55 + by, -2.9 + by, -0.13, -0.03, bm, root, col, rot=-bt)
            slab("jjbrowL_x", 5.1, 7.3, -3.55 + by, -2.9 + by, -0.13, -0.03, bm, root, col, rot=bt)
        if who == "VIL":                          # the villager's unibrow (dark brown), on whichever body
            by = {"scared": 0.6, "shock": 0.7, "sad": 0.3, "soft": 0.35, "happy": 0.3, "angry": -0.3}.get(mood, 0.0)
            slab("unibrow_x", 0.6, 7.4, -3.5 + by, -2.85 + by, -0.13, -0.03, M("2e2214"), root, col)
        if who == "ZOM" and tag == "ZB":          # heavy brow ridge on the zombie face
            slab("zbrow_x", 0.5, 7.5, -3.6, -3.0, -0.10, -0.02, M("2f4a26"), root, col)
    # the body's own mouth
    if tag == "Mikey":
        kw = dict(MKMOUTH.get(mouth, {}))
        if who != "MK": kw["mouth_y"] = kw.get("mouth_y", 0) - 1.0      # keep the mouth clear of the rig eyes
        if kw: fset(ch, **kw)
    else:
        kw = JJMOUTH.get(mouth)
        if kw is None: fset(ch, mouth_width=0)
        else: fset(ch, **kw)

# ---------------- props ----------------
TOT = ["...oooo...", "..oooooo..", "..oeooeo..", "..oooooo..", "...dood...", "w...oo...w",
       "ww.oooo.ww", "wwwoooowww", ".ww.oo.ww.", "...oooo...", "...o..o...", "...d..d..."]
PIP_HEX, PIP_EMIT = "ffb000", 1.6      # warm yellow pips (view transform is Standard: stronger emission clips to white)
PIP_S = [1.0]                           # pip size multiplier (set per shot: bigger where the totem is small in frame)
def totem(name="totem", pips=3, crack=0, glow=False, pz=0.032, flicker=False):
    """our own 10x12 voxel totem: left half red (JJ), right half green (Mikey), 3 pips (lit = swaps left), optional crack"""
    TM = {("r", "o"): M("d41c22", 0.4), ("r", "d"): M("8a0c10", 0.15), ("r", "w"): M("ff5a40", 0.6), ("g", "o"): M("3fcf2a", 0.4),
          ("g", "d"): M("1f7a16", 0.15), ("g", "w"): M("8aff60", 0.6), ("e", "e"): M("080808")}
    items = []
    for r_, row in enumerate(TOT):
        for c_, ch_ in enumerate(row):
            if ch_ == ".": continue
            key = ("e", "e") if ch_ == "e" else ("r" if c_ < 5 else "g", ch_)
            x0, z0 = (c_ - 5) * pz, (5.5 - r_) * pz - pz
            items.append(((x0, -0.5 * pz, z0), (x0 + pz, 0.5 * pz, z0 + pz), TM[key]))
    lit = M(PIP_HEX, PIP_EMIT if not flicker else PIP_EMIT * 0.6); dead = M("3a3a3a")
    for i, px_ in enumerate((-1.25, 0.0, 1.25)):
        ps_ = 0.75 * PIP_S[0]
        items.append(cbox((px_ * pz * max(1.0, PIP_S[0] * 0.85), -0.62 * pz, -2.0 * pz), (ps_ * pz, 0.3 * pz, ps_ * pz), lit if i < pips else dead))
    if crack:
        pts = [(0.1, 4.6), (-0.2, 3.8), (0.25, 3.0), (-0.1, 2.2)] + ([(0.3, 1.4), (-0.2, 0.6), (0.2, -0.3), (-0.3, -1.0), (0.5, 4.2), (0.9, 3.9)] if crack > 1 else [])
        for (cx, cz) in pts: items.append(cbox((cx * pz, -0.58 * pz, cz * pz), (0.45 * pz, 0.2 * pz, 1.0 * pz), M("050505")))
    ob = boxes(name, items, shadow=True)
    if glow:
        L_ = bpy.data.objects.new(name + "_glow", bpy.data.lights.new(name + "_glow", "POINT")); sc.collection.objects.link(L_)
        L_.data.energy = 18; L_.data.color = (0.75, 0.35, 1.0); L_.data.shadow_soft_size = 0.1; L_.parent = ob; L_.location = (0, -0.35, 0.05)
        try: L_.visible_glossy = False
        except Exception: pass
    return ob
def place_ob(ob, loc, yaw=0.0, pitch=0.0, roll=0.0):
    ob.location = Vector(loc); ob.rotation_euler = Euler((math.radians(roll), math.radians(pitch), math.radians(yaw)), "XYZ")
def face_cam_yaw(loc):
    """yaw (deg) that turns an object's -Y front toward the camera"""
    d = cam.location - Vector(loc); return math.degrees(math.atan2(d.x, -d.y))
def held_totem(ch, side="R", up=0.2, pips=3, crack=0, glow=True, yaw=None, out=0.0):
    t = totem(pips=pips, crack=crack, glow=glow)
    h = hand(ch, side); f = fwd(ch)
    loc = h + Vector((0, 0, up)) + f * out
    place_ob(t, loc, face_cam_yaw(loc) if yaw is None else yaw)
    attach(t, ch, side + "_Arm_Item")
    return t
def hourglass(loc, level=0.5, running=True, glow=True, yaw=0.0, s=1.0, tipped=0.0):
    oak, oakd = M("a07e4b"), M("7a5f35")
    glass = M("cfe8ff", 0.0, 0.22); sand = M("e8c070", 1.4 if glow else 0.0)
    if glow: sand = flat("sand_glow", s2l("e8c070"), 0.0); sand.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (0.75, 0.35, 1.0, 1); sand.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.25
    it = [cbox((0, 0, 0.0175), (0.26, 0.26, 0.035), oak), cbox((0, 0, 0.3425), (0.26, 0.26, 0.035), oak)]
    for dx in (-0.11, 0.11):
        for dy in (-0.11, 0.11): it.append(cbox((dx, dy, 0.18), (0.025, 0.025, 0.29), oakd))
    it += [cbox((0, 0, 0.1), (0.16, 0.16, 0.13), glass), cbox((0, 0, 0.18), (0.05, 0.05, 0.03), glass), cbox((0, 0, 0.26), (0.16, 0.16, 0.13), glass)]
    lo, hi = (1 - level) * 0.115, level * 0.115
    if lo > 0.004: it.append(cbox((0, 0, 0.036 + lo / 2), (0.145, 0.145, lo), sand))
    if hi > 0.004: it.append(cbox((0, 0, 0.197 + hi / 2), (0.145, 0.145, hi), sand))
    if running: it.append(cbox((0, 0, 0.165 - (0.13 - lo) / 2 + 0.02), (0.014, 0.014, max(0.02, 0.13 - lo)), sand))
    ob = boxes("hourglass", it); ob.location = loc; ob.rotation_euler = (0, math.radians(tipped), math.radians(yaw)); ob.scale = (s, s, s)
    if glow:
        L_ = bpy.data.objects.new("hg_glow", bpy.data.lights.new("hg_glow", "POINT")); sc.collection.objects.link(L_)
        L_.data.energy = 1.2; L_.data.color = (0.75, 0.35, 1.0); L_.data.shadow_soft_size = 0.05; L_.location = Vector(loc) + Vector((0, 0, 0.18))
    return ob
def bow(ch, aim_pitch=0.0, side="L", strung=True, arrow=True):
    pz = 0.03; wood, string = M("7a4a22"), M("e8e2d0")
    it = []
    for i in range(-7, 8):
        x = 0.05 * (1 - (i / 7.0) ** 2) * 3.0
        it.append(cbox((x, 0, i * pz), (pz, pz * 0.9, pz * 1.05), wood))
    if strung: it.append(cbox((-0.02, 0, 0), (0.008, 0.008, 14 * pz), string))
    if arrow:
        it += [cbox((0.12, 0, 0), (0.62, 0.012, 0.012), M("9a7a50")), cbox((0.44, 0, 0), (0.05, 0.03, 0.03), M("8a8a8a")),
               cbox((-0.16, 0, 0), (0.08, 0.004, 0.05), M("f4f4f4"))]
    ob = boxes("bow", it)
    h = hand(ch, side); yaw = math.degrees(math.atan2(fwd(ch).y, fwd(ch).x))
    place_ob(ob, h + Vector((0, 0, 0.04)), yaw, -aim_pitch)
    attach(ob, ch, side + "_Arm_Item")
    return ob
def arrow(loc, yaw=0.0, pitch=0.0):
    ob = boxes("arrow", [cbox((0, 0, 0), (0.62, 0.012, 0.012), M("9a7a50")), cbox((0.33, 0, 0), (0.05, 0.03, 0.03), M("8a8a8a")),
                         cbox((-0.28, 0, 0), (0.08, 0.004, 0.05), M("f4f4f4"))])
    place_ob(ob, loc, yaw, pitch); return ob
def bread(loc, yaw=0.0, ch=None, side="R"):
    ob = boxes("bread", [cbox((0, 0, 0), (0.26, 0.11, 0.09), M("c08a3a")), cbox((-0.06, 0, 0.046), (0.025, 0.1, 0.006), M("8a5a20")),
                         cbox((0.04, 0, 0.046), (0.025, 0.1, 0.006), M("8a5a20"))])
    if ch is not None:
        loc = hand(ch, side) + Vector((0, 0, 0.05)); place_ob(ob, loc, yaw); attach(ob, ch, side + "_Arm_Item")
    else: place_ob(ob, loc, yaw)
    return ob
def lily_flower(loc, s=1.0):
    pk, pk2, ye = M("f07ab0"), M("e05a98"), M("f5d32a")
    it = [cbox((0, 0, 0.01), (0.22, 0.22, 0.02), M("2f8f2a"))]
    for (dx, dy) in ((0.05, 0), (-0.05, 0), (0, 0.05), (0, -0.05)): it.append(cbox((dx, dy, 0.05), (0.06, 0.06, 0.06), pk if dx else pk2))
    it.append(cbox((0, 0, 0.07), (0.04, 0.04, 0.04), ye))
    ob = boxes("lilyflower", it); ob.location = loc; ob.scale = (s, s, s); return ob
def fish(loc, yaw=0.0, pitch=0.0):
    ob = boxes("fish", [cbox((0, 0, 0), (0.24, 0.06, 0.1), M("e0782a")), cbox((0.02, 0, 0.0), (0.1, 0.065, 0.05), M("f0f0f0")),
                        cbox((-0.15, 0, 0), (0.06, 0.03, 0.12), M("c05a1a")), cbox((0.09, -0.033, 0.015), (0.02, 0.005, 0.02), M("101010")),
                        cbox((0.09, 0.033, 0.015), (0.02, 0.005, 0.02), M("101010"))])
    place_ob(ob, loc, yaw, pitch); return ob
def carrot(ch, side="R"):
    ob = boxes("carrot", [cbox((0, 0, 0), (0.05, 0.05, 0.2), M("f08a1a")), cbox((0, 0, 0.12), (0.06, 0.02, 0.06), M("3a9a2a"))])
    place_ob(ob, hand(ch, side) + Vector((0, 0, 0.08)), 0, 0, 30); attach(ob, ch, side + "_Arm_Item"); return ob
def chicken(loc, yaw=0.0, beak_open=False, s=1.3, glow=False):
    W_, Y_, R_ = M("f2f2ec"), M("f0c020"), M("d42a1e")
    it = [cbox((0, 0, 0.27), (0.32, 0.24, 0.24), W_), cbox((0.17, 0, 0.47), (0.13, 0.13, 0.2), W_), cbox((-0.18, 0, 0.36), (0.06, 0.18, 0.12), W_),
          cbox((0.06, 0.06, 0.08), (0.03, 0.03, 0.16), Y_), cbox((0.06, -0.06, 0.08), (0.03, 0.03, 0.16), Y_),
          cbox((0.245, 0.04, 0.51), (0.012, 0.02, 0.02), M("101010")), cbox((0.245, -0.04, 0.51), (0.012, 0.02, 0.02), M("101010")),
          cbox((0.25, 0, 0.385), (0.04, 0.05, 0.05), R_)]
    if beak_open: it += [cbox((0.27, 0, 0.475), (0.07, 0.07, 0.025), Y_), cbox((0.265, 0, 0.425), (0.06, 0.07, 0.022), Y_), cbox((0.25, 0, 0.45), (0.03, 0.05, 0.03), M("5a1010"))]
    else: it.append(cbox((0.265, 0, 0.45), (0.07, 0.07, 0.05), Y_))
    ob = boxes("chicken", it); place_ob(ob, loc, yaw); ob.scale = (s, s, s)
    if glow: purple_glow(Vector(loc) + Vector((0, 0, 0.45)), 0.5, 18, seed=8)
    return ob
def cow(loc, yaw=0.0, s=1.0, glow=False):
    W_, K_, P_, H_ = M("ecece6"), M("1e1e1e"), M("e8a0a0"), M("d8d0b8")
    it = [cbox((0, 0, 0.72), (0.95, 0.55, 0.52), W_), cbox((0.6, 0, 0.88), (0.36, 0.42, 0.36), W_)]
    for (dx, dy) in ((0.33, 0.17), (0.33, -0.17), (-0.33, 0.17), (-0.33, -0.17)): it.append(cbox((dx, dy, 0.24), (0.18, 0.18, 0.48), W_ if dx > 0 else K_))
    it += [cbox((-0.12, 0.279, 0.75), (0.34, 0.012, 0.3), K_), cbox((0.2, -0.279, 0.82), (0.26, 0.012, 0.22), K_), cbox((-0.3, -0.279, 0.66), (0.2, 0.012, 0.2), K_),
           cbox((0.0, 0, 0.982), (0.3, 0.3, 0.012), K_), cbox((0.78, 0, 0.82), (0.02, 0.26, 0.14), P_), cbox((0.6, 0.24, 1.1), (0.06, 0.12, 0.08), H_),
           cbox((0.6, -0.24, 1.1), (0.06, 0.12, 0.08), H_), cbox((0.785, 0.12, 0.96), (0.012, 0.06, 0.06), K_), cbox((0.785, -0.12, 0.96), (0.012, 0.06, 0.06), K_)]
    ob = boxes("cow", it); place_ob(ob, loc, yaw); ob.scale = (s, s, s)
    if glow: purple_glow(Vector(loc) + Vector((0, 0, 0.8)), 0.8, 22, seed=9)
    return ob
def fence(x0, x1, y, h=1.0):
    oak = M("a07e4b"); it = []
    n = int((x1 - x0) / 0.976) + 1
    for i in range(n): it.append(cbox((x0 + i * 0.976, y, h / 2), (0.25, 0.25, h), oak))
    it += [cbox(((x0 + x1) / 2, y, h * 0.75), (x1 - x0, 0.12, 0.12), oak), cbox(((x0 + x1) / 2, y, h * 0.4), (x1 - x0, 0.12, 0.12), oak)]
    return boxes("fence", it)
def shards(centre, n=24, rad=0.8, seed=3, glow_one=None, zr=None):
    rs = random.Random(seed); it = []
    for i in range(n):
        a = rs.uniform(0, 2 * math.pi); r = rad * math.sqrt(rs.random()); z = rs.uniform(*(zr or (-rad * 0.5, rad)))
        s = rs.uniform(0.035, 0.07)
        it.append(cbox((centre[0] + math.cos(a) * r, centre[1] + math.sin(a) * r, centre[2] + z), (s, s * 0.6, s), M(rs.choice(["d41c22", "3fcf2a", "ff5a40", "8aff60"]), 1.5)))
    ob = boxes("shards", it, shadow=False)
    return ob
SHARD = ["..o...o.", ".oo..ooo", "oooooooo", ".ooooooo", "..oooooo", "...oo.o."]   # broken piece of the totem's lower body, 8 x 6 px
def shard_pip(loc, s=1.0, pip=True, crumb=False, yaw=None, tilt=0.0):
    """one broken totem shard: a jagged flat piece, left half red, right half green, a dark crack edge, one warm yellow pip on its -Y face"""
    if crumb:
        it = [cbox((0, 0, 0.012), (0.03, 0.03, 0.024), M("d41c22", 0.6)), cbox((0.025, 0.004, 0.01), (0.022, 0.022, 0.02), M("3fcf2a", 0.6))]
    else:
        pz = 0.032; it = []
        R_, G_, RL, GL = M("d41c22", 0.45), M("3fcf2a", 0.45), M("ff5a40", 0.6), M("8aff60", 0.6)
        for r_, row in enumerate(SHARD):
            for c_, ch_ in enumerate(row):
                if ch_ == ".": continue
                top = r_ == 0 or SHARD[r_ - 1][c_] == "."           # broken top edge in a lighter shade
                m_ = (RL if top else R_) if c_ < 4 else (GL if top else G_)
                x0, z0 = (c_ - 4) * pz, (len(SHARD) - 1 - r_) * pz
                it.append(((x0, -0.5 * pz, z0), (x0 + pz, 0.5 * pz, z0 + pz), m_))
        for (cx, cz) in ((0.15, 4.4), (-0.15, 3.6), (0.2, 2.8)):         # the crack line down the middle
            it.append(cbox((cx * pz, -0.56 * pz, cz * pz), (0.35 * pz, 0.15 * pz, 0.9 * pz), M("050505")))
        if pip: it.append(cbox((0.0, -0.62 * pz, 1.5 * pz), (0.95 * pz, 0.3 * pz, 0.95 * pz), M(PIP_HEX, PIP_EMIT * 1.3)))
    ob = boxes("shard", it); ob.location = loc; ob.scale = (s, s, s)
    if not crumb:
        ob.rotation_euler = Euler((math.radians(tilt), 0, math.radians(face_cam_yaw(loc) if yaw is None else yaw)), "XYZ")
    if pip and not crumb:
        bpy.context.view_layer.update()
        L_ = bpy.data.objects.new("pip_glow", bpy.data.lights.new("pip_glow", "POINT")); sc.collection.objects.link(L_)
        L_.data.energy = 2.5; L_.data.color = (1.0, 0.7, 0.2); L_.data.shadow_soft_size = 0.02
        L_.location = ob.matrix_world @ Vector((0, -0.12 / max(s, 1e-3), 1.5 * 0.032))
        try: L_.visible_glossy = False          # no hot specular dot on the water right under the shard
        except Exception: pass
    return ob
def light(loc, energy=20, color=(1, 1, 1), soft=0.1, name="pt"):
    L_ = bpy.data.objects.new(name, bpy.data.lights.new(name, "POINT")); sc.collection.objects.link(L_)
    L_.data.energy = energy; L_.data.color = color; L_.data.shadow_soft_size = soft; L_.location = loc; return L_
def billboard(mid, size, color, strength, name="flash"):
    fm = bpy.data.materials.new(name)
    try: fm.use_nodes = True
    except Exception: pass
    Nf, Lf = fm.node_tree.nodes, fm.node_tree.links
    for n in list(Nf): Nf.remove(n)
    tc_ = Nf.new("ShaderNodeTexCoord"); gr = Nf.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
    Lf.new(tc_.outputs["Object"], gr.inputs["Vector"])
    pw = Nf.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 2.0; Lf.new(gr.outputs["Fac"], pw.inputs[0])
    em = Nf.new("ShaderNodeEmission"); em.inputs["Color"].default_value = tuple(color) + (1,); em.inputs["Strength"].default_value = strength
    tr = Nf.new("ShaderNodeBsdfTransparent"); mx_ = Nf.new("ShaderNodeMixShader")
    Lf.new(pw.outputs["Value"], mx_.inputs["Fac"]); Lf.new(tr.outputs["BSDF"], mx_.inputs[1]); Lf.new(em.outputs["Emission"], mx_.inputs[2])
    out_ = Nf.new("ShaderNodeOutputMaterial"); Lf.new(mx_.outputs["Shader"], out_.inputs["Surface"])
    v = [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], [(0, 1, 2, 3)]); me.update(); me.materials.append(fm)
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ob.location = mid; ob.scale = (size, size, size)
    ob.rotation_euler = (cam.location - Vector(mid)).to_track_quat("Z", "Y").to_euler()
    ob.visible_shadow = False
    try: ob.visible_diffuse = False; ob.visible_glossy = False
    except Exception: pass
    return ob
def flash(mid, size=0.5, color=(1.0, 0.95, 0.75), strength=6, sparks=40, cols=("b060ff", "fff6c0", "d080ff"), lt=40, ltcol=(0.85, 0.5, 1.0), seed=5, semit=10.0):
    mid = Vector(mid)
    billboard(mid, size, color, strength)
    if sparks: scatter("sparks", mid, sparks, size * 1.6, 0.04, list(cols), seed=seed, zr=(-size, size), emit=semit)
    light(mid + (cam.location - mid).normalized() * 0.4, lt, ltcol, 0.1, "flash_pt")
GLOW_COLS = ["8030ff", "9a40ff", "b060ff"]   # deep purples only: pale fff6c0 and emission 9 clipped to white "snow" under Standard
def purple_glow(c, rad=0.6, n=24, seed=4, energy=25, size=0.035, halo=0.0, emit=2.2, halo_str=1.4, cols=None):
    c = Vector(c)
    scatter("pglow", c, n, rad, size, cols or GLOW_COLS, seed=seed, zr=(-rad, rad), emit=emit)
    light(c + Vector((0, 0, 0.1)), energy, (0.7, 0.35, 1.0), 0.2, "pglow_pt")
    if halo: billboard(c + (c - cam.location).normalized() * 0.3, halo, (0.45, 0.12, 1.0), halo_str, "pglow_halo")   # behind the glow centre: never washes out the totem
def bubbles(c, n=20, rad=0.5, seed=6, zr=(0.0, 1.2)):
    return scatter("bubbles", Vector(c), n, rad, 0.05, ["ffffff", "dff4ff"], seed=seed, zr=zr, emit=0.4, alpha=0.6)
def splash(c, n=60, rad=0.9, h=2.4, seed=7):
    rs = random.Random(seed); it = []
    for i in range(n):
        a = rs.uniform(0, 2 * math.pi); r = rad * (rs.random() ** 0.7) * (1 - 0.5 * rs.random())
        z = rs.uniform(0, h) * (1 - r / rad * 0.6); s = rs.uniform(0.06, 0.16)
        it.append(cbox((c[0] + math.cos(a) * r, c[1] + math.sin(a) * r, c[2] + z), (s, s, s), M(rs.choice(["ffffff", "cfe8ff", "9cc8ff"]), 0.8, 0.85)))
    return boxes("splash", it, shadow=False)
def leaves_pile(c, n=40, rad=1.2, seed=9, air=False):
    return scatter("leafpile", Vector(c), n, rad, 0.07, ["3f8f2a", "4a9a30", "2f7020", "6a8a20"], seed=seed, zr=((0.0, 1.4) if air else (0.0, 0.05)))
def log_seat(c, length=3.2, h=0.42, rotz=0.0):
    return uvbox("logseat", (length, 0.45, h), c, MAT["log"], rotz)
def mushroom(c):
    return boxes("mushroom", [cbox((c[0], c[1], 0.06), (0.05, 0.05, 0.12), M("e8e0d0")), cbox((c[0], c[1], 0.14), (0.16, 0.16, 0.06), M("c8201a"))])
def fern(c, s=0.6, seed=1):
    rs = random.Random(seed); it = []
    for i in range(9):
        a = rs.uniform(0, math.pi); l = s * rs.uniform(0.6, 1.0)
        it.append(cbox((c[0] + math.cos(a) * l * 0.3, c[1] + math.sin(a) * l * 0.3, l * 0.4), (0.04, l * 0.7, 0.04) if i % 2 else (l * 0.7, 0.04, 0.04), M(rs.choice(["3f8f2a", "2f7020", "4a9a30"]))))
    return boxes("fern", it)
def fg_block(loc, kind="leaves", s=0.6):
    return uvbox("fgblock", (s, s, s), loc, MAT[kind])
def underwater(tint=(0.62, 0.86, 0.95), haze=(0.01, 0.05, 0.07), hz=0.45):
    m = bpy.data.materials.new("uw")
    try: m.use_nodes = True
    except Exception: pass
    N_, L_ = m.node_tree.nodes, m.node_tree.links
    for n in list(N_): N_.remove(n)
    tr = N_.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = tuple(tint) + (1,)
    em = N_.new("ShaderNodeEmission"); em.inputs["Color"].default_value = tuple(haze) + (1,); em.inputs["Strength"].default_value = 1.0
    ad = N_.new("ShaderNodeAddShader"); L_.new(tr.outputs["BSDF"], ad.inputs[0]); L_.new(em.outputs["Emission"], ad.inputs[1])
    o = N_.new("ShaderNodeOutputMaterial"); L_.new(ad.outputs["Shader"], o.inputs["Surface"])
    v = [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)]
    me = bpy.data.meshes.new("uw"); me.from_pydata(v, [], [(0, 1, 2, 3)]); me.update(); me.materials.append(m)
    ob = bpy.data.objects.new("uw", me); sc.collection.objects.link(ob); ob.parent = cam; ob.location = (0, 0, -0.05); ob.scale = (0.2, 0.2, 0.2)
    ob.visible_shadow = False
    try: ob.visible_diffuse = False; ob.visible_glossy = False
    except Exception: pass
    ul = bpy.data.objects.new("uwlight", bpy.data.lights.new("uwlight", "AREA")); sc.collection.objects.link(ul)
    ul.data.size = 10; ul.data.energy = 900; ul.data.color = (0.6, 0.85, 1.0) if GRADE[0] != "sunset" else (1.0, 0.75, 0.5)
    ul.location = (cam.location.x, cam.location.y + 2.0, WATER_Z - 0.05)
    return ob

# ---------------- colour per act ----------------
SUN_DISC = []
def set_haze(hor):
    for m in bpy.data.materials:
        if not m.node_tree: continue
        for n in m.node_tree.nodes:
            if n.type == "MIX" and getattr(n, "data_type", "") == "RGBA" and len(n.inputs) > 7: n.inputs[7].default_value = tuple(hor) + (1,)
def sun_dir(az_deg, el_deg):
    """direction FROM the scene TO the sun"""
    a, e = math.radians(az_deg), math.radians(el_deg)
    return Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
def set_sun(to_sun, energy, color, angle=0.6):
    sun.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler(); sun.data.energy = energy; sun.data.color = color
    sun.data.angle = math.radians(angle)
def sun_disc(to_sun, size=20, color=(1.0, 0.5, 0.15), strength=2.0):
    m = flat("sundisc", color, strength)
    pos = to_sun * 260
    ob = boxes("sundisc", [cbox((0, 0, 0), (size, size, 0.2), m)], shadow=False)
    ob.location = pos; ob.rotation_euler = (-to_sun).to_track_quat("Z", "Y").to_euler()
    try: ob.visible_diffuse = False; ob.visible_glossy = False
    except Exception: pass
    SUN_DISC.append(ob); return ob
GRADE = ["day"]
SUNSET_TO = sun_dir(196, 5.0)          # west-south-west, low
def grade(g):
    GRADE[0] = g
    cb = CLOUD_M.node_tree.nodes["Principled BSDF"]
    if g in ("day", "sepia"):
        top, hor = (0.20, 0.42, 1.0), (0.55, 0.74, 1.0)
        set_sun(sun_dir(215, 48), 4.0, (1.0, 0.96, 0.9) if g == "day" else (1.0, 0.9, 0.75))
        bg_lit.inputs["Color"].default_value = (0.62, 0.75, 1.0, 1); bg_lit.inputs["Strength"].default_value = 0.75
        cc, ce = (1, 1, 1), 0.6; sc.view_settings.exposure = 0.0
    elif g in ("cool", "cool_break"):
        top, hor = (0.20, 0.25, 0.36), (0.42, 0.48, 0.58)
        set_sun(sun_dir(215, 40), 0.7, (0.75, 0.84, 1.0), 12)
        bg_lit.inputs["Color"].default_value = (0.55, 0.64, 0.82, 1); bg_lit.inputs["Strength"].default_value = 1.15
        cc, ce = (0.55, 0.6, 0.7), 0.35; sc.view_settings.exposure = 0.15
        for i in range(10):      # low grey cloud deck
            boxes("cloudlow%d" % i, [cbox((0, 0, 0), (40, 18, 2.0), CLOUD_M)], loc=(-120 + 26 * i, 40 + (i % 3) * 20, 26 + (i % 2) * 2), shadow=False)
        if g == "cool_break":
            set_sun(SUNSET_TO, 2.6, (1.0, 0.5, 0.2), 1.0)
    elif g == "sunset":
        top, hor = (0.16, 0.12, 0.34), (1.0, 0.42, 0.13)
        set_sun(SUNSET_TO, 3.4, (1.0, 0.55, 0.25), 1.0)
        bg_lit.inputs["Color"].default_value = (0.8, 0.55, 0.55, 1); bg_lit.inputs["Strength"].default_value = 0.6
        cc, ce = (1.0, 0.55, 0.45), 0.55; sc.view_settings.exposure = 0.1
        sun_disc(SUNSET_TO)
    ramp.color_ramp.elements[0].color = tuple(hor) + (1,); ramp.color_ramp.elements[1].color = tuple(top) + (1,)
    cb.inputs["Base Color"].default_value = tuple(cc) + (1,); cb.inputs["Emission Color"].default_value = tuple(cc) + (1,); cb.inputs["Emission Strength"].default_value = ce
    set_haze(hor)
    log("grade", g)

# ---------------- camera ----------------
def shot_cam(pos, tgt, lens=35, fstop=None, focus=None, roll=0.0):
    look(pos, tgt, lens=lens, fstop=fstop, focus=focus)
    if roll:
        q = cam.rotation_euler.to_quaternion() @ Quaternion((0, 0, 1), math.radians(roll)); cam.rotation_euler = q.to_euler()
    bpy.context.view_layer.update()

from bpy_extras.object_utils import world_to_camera_view as _w2c
def scr(p):
    bpy.context.view_layer.update(); return _w2c(sc, cam, Vector(p))
def orbit(pt, az, el, dist):
    """camera position at distance dist from pt, azimuth az (deg, math: 0=+X, 90=+Y), elevation el (deg)"""
    a, e = math.radians(az), math.radians(el)
    return Vector(pt) + Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e))) * dist
def aim(pos, pt, lens=35, sx=0.5, sy=0.62, fstop=None, focus=None):
    """camera at pos, rotated so world point pt lands at screen fraction (sx, sy) (0,0 = bottom-left)"""
    pt = Vector(pt); tgt = pt.copy(); d = (pt - Vector(pos)).length
    for _ in range(8):
        shot_cam(pos, tgt, lens, fstop, focus or d)
        v = scr(pt); ex, ey = v.x - sx, v.y - sy
        if abs(ex) < 0.002 and abs(ey) < 0.002: break
        m = cam.matrix_world.to_3x3(); w = 2 * v.z * 18 / lens; h = w * RY / RX
        tgt = tgt + (m @ Vector((1, 0, 0))) * ex * w + (m @ Vector((0, 1, 0))) * ey * h
    return tgt
def eye_c(ch): return head_c(ch) + Vector((0, 0, -0.04))
PROJ = []
def proj_log():
    for tag, ch in CH.items():
        if ch["arm"].location.x > 100: continue
        h = head_c(ch); v = scr(h); t = scr(h + Vector((0, 0, 0.3))); f = scr(Vector((h.x, h.y, ch["arm"].location.z)))
        log("PROJ", tag, "head", round(v.x, 3), round(v.y, 3), "headtop_y", round(t.y, 3), "feet_y", round(f.y, 3), "dist", round(v.z, 2))
    for nm, p in PROJ:
        v = scr(p); log("PROJ", nm, round(v.x, 3), round(v.y, 3), "dist", round(v.z, 2))

# ---------------- run the shot ----------------
for ch in (JJ, MK): hide(ch)
exec(compile(open(os.path.join(HERE, "sb_shots.py")).read(), "sb_shots.py", "exec"), globals())
SHOTS[SHOTN]()
bpy.context.view_layer.update()
for tag, ch in CH.items():
    a = ch["arm"]; log("CHAR", tag, "loc", tuple(round(c, 2) for c in a.location), "mind", ch.get("mind"))
log("CAM", tuple(round(c, 2) for c in cam.location), "lens", cam.data.lens)
proj_log()
log("SETUP_SECONDS", round(time.time() - T0, 1))
render("sb_%02d.png" % SHOTN)
log("TOTAL_SECONDS", round(time.time() - T0, 1))
