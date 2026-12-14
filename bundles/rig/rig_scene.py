# Rig test scene: two R-G Simple MC Rig instances (Rig by Ra-gu, MIT) with our own code-painted skins of JJ (Zenichi) and Mikey
# (unofficial Maizen fan work), a small block set built from our own pixel textures (bundles/voxel/vx_knock_mc_tex.py),
# bright daylight, posed only through the rig's bones / face controls.
# Faces: Mikey's eyes/brows/mouth and JJ's open mouth are the rig_face.py face piece (slabs on the head bone, driven by face_* props).
# env: SHOT = a | b | c | d | walk_<from>_<to> | ma | mb | mc | md | je | f ; SAMP, RX, RY ; RIG_BLEND = path to R-G_Rig_v1.0.blend
# usage: blender -b --factory-startup -P rig_scene.py -- OUTDIR
import bpy, sys, os, math, time, random
import numpy as np
from mathutils import Vector, Quaternion, Matrix, Euler

OUT = sys.argv[sys.argv.index("--") + 1]
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SHOT = os.environ.get("SHOT", "a")
SAMP = int(os.environ.get("SAMP", "64"))
RX, RY = int(os.environ.get("RX", "1280")), int(os.environ.get("RY", "720"))
RIG_BLEND = os.environ["RIG_BLEND"]
T0 = time.time()
try: bpy.context.preferences.filepaths.use_scripts_auto_execute = True      # drivers are simple expressions; belt and braces
except Exception: pass
def log(*a): print("RIGLOG", *a, flush=True)

# ---------------- clean scene ----------------
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = SAMP
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.02
sc.cycles.use_denoising = True
try: sc.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception: pass
sc.cycles.max_bounces = 4; sc.cycles.diffuse_bounces = 3; sc.cycles.glossy_bounces = 1; sc.cycles.transparent_max_bounces = 8
sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = RX, RY, 100
try: sc.render.image_settings.media_type = "IMAGE"
except Exception: pass
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"
sc.view_settings.exposure = 0.0
sc.render.fps = 24
sc.frame_start, sc.frame_end = 1, 24

# ---------------- block textures: our own pixel art (exec the texture functions of vx_knock_mc_tex.py) ----------------
src = open(os.path.join(ROOT, "voxel", "vx_knock_mc_tex.py")).read()
src = src.split("# overwrite the base images in place")[0]
G = {"bpy": bpy, "random": random, "np": np, "math": math}
exec(compile(src, "vx_knock_mc_tex.py", "exec"), G)
grid, put_img, new_img, hx = G["grid"], G["put_img"], G["new_img"], G["hx"]
TX = {}
def mk(name, fn, seed, w=16, h=16):
    im = new_img("tx_" + name, w, h); put_img(im, grid(w, h, fn, seed)); TX[name] = im
mk("grass", G["tex_grass_top"], 1); mk("dirt", G["tex_dirt"], 2); mk("path", G["tex_path"], 3)
mk("oak", G["planks_f"](hx("b8945f"), hx("a07e4b"), hx("c6a46a"), hx("7a5f35")), 5)
mk("log", G["bark_f"](G["OAKBARK"]), 7); mk("logtop", G["logtop"], 18)
mk("leaves", G["leaves_f"](G["LEAF1"], 0.12), 15); mk("leaves2", G["leaves_f"](G["LEAF2"], 0.10), 16)
mk("grass_side", G["tex_grass_side_f"](G["GS_COLS"]), 17); mk("glass", G["tex_glass"], 19); mk("chest", G["tex_chest"], 20)
mk("craft", G["tex_craft_top"], 23)
mk("odoor", G["door_f"](hx("b8945f"), hx("7a5f35"), hx("c6a46a"), hx("6b4f28"), hx("b8d4e0")), 22, 16, 32)
TX["cobble"] = new_img("tx_cobble", 16, 16); put_img(TX["cobble"], G["mk_cobble"]())
# tiny flower sprites (our own): poppy + dandelion
def flower_f(petal, centre):
    def f(x, y, rr):
        if 6 <= x <= 9 and 3 <= y <= 6: return centre if (x in (7, 8) and y in (4, 5)) else petal
        if x in (7, 8) and 7 <= y <= 15: return hx("3f8f2a") if x == 7 else hx("2f7020")
        if (x, y) in ((5, 10), (6, 10), (9, 12), (10, 12)): return hx("4a9a2c")
        return (0, 0, 0, 0)
    return f
mk("poppy", flower_f(hx("d42a1e"), hx("3a2a10")), 30); mk("dandelion", flower_f(hx("f5d32a"), hx("e8a010")), 31)

SKY_TOP, SKY_HOR = (0.20, 0.42, 1.0), (0.55, 0.74, 1.0)      # linear
def mat_tex(name, img, alpha=False, rough=0.92, fog=True):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N.get("Principled BSDF") or N.new("ShaderNodeBsdfPrincipled")
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.15
    t = N.new("ShaderNodeTexImage"); t.image = img; t.interpolation = "Closest"; t.extension = "REPEAT"
    uv = N.new("ShaderNodeUVMap"); uv.uv_map = "UV"; L.new(uv.outputs["UV"], t.inputs["Vector"])
    col = t.outputs["Color"]
    if fog:      # a little distance haze toward the horizon colour
        cd = N.new("ShaderNodeCameraData")
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 14.0; mr.inputs["From Max"].default_value = 70.0
        mr.inputs["To Min"].default_value = 0.0; mr.inputs["To Max"].default_value = 0.35
        L.new(cd.outputs["View Distance"], mr.inputs["Value"])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[7].default_value = SKY_HOR + (1,)
        L.new(mr.outputs["Result"], mx.inputs["Factor"]); L.new(col, mx.inputs[6]); col = mx.outputs[2]
    L.new(col, b.inputs["Base Color"])
    if alpha: L.new(t.outputs["Alpha"], b.inputs["Alpha"])
    return m
MAT = {k: mat_tex("m_" + k, TX[k], alpha=k in ("leaves", "leaves2", "glass", "poppy", "dandelion")) for k in TX}

# block kinds: (top, side, bottom, opaque)
KIND = {"grass": ("grass", "grass_side", "dirt", True), "dirt": ("dirt", "dirt", "dirt", True), "oak": ("oak", "oak", "oak", True),
        "cobble": ("cobble", "cobble", "cobble", True), "log": ("logtop", "log", "logtop", True), "leaves": ("leaves", "leaves", "leaves", False),
        "leaves2": ("leaves2", "leaves2", "leaves2", False), "glass": ("glass", "glass", "glass", False), "path": ("path", "grass_side", "dirt", True),
        "chest": ("chest", "chest", "chest", True), "craft": ("craft", "oak", "oak", True)}
PX = 0.061        # one skin pixel of the rig in metres (head = 8 px = 0.488 m)
B = 16 * PX       # one block (the rig is exactly 2 blocks tall)
BLK = {}
def blk(k, x, y, z): BLK[(x, y, z)] = k
def fill(k, x0, x1, y0, y1, z0, z1):
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1): blk(k, x, y, z)
# faces: (normal, 4 corners in unit cube (counter-clockwise seen from outside), uv for those corners)
FACES = [((0, 0, 1), [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], "top"), ((0, 0, -1), [(0, 1, 0), (1, 1, 0), (1, 0, 0), (0, 0, 0)], "bot"),
         ((0, -1, 0), [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)], "side"), ((0, 1, 0), [(1, 1, 0), (0, 1, 0), (0, 1, 1), (1, 1, 1)], "side"),
         ((1, 0, 0), [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], "side"), ((-1, 0, 0), [(0, 1, 0), (0, 0, 0), (0, 0, 1), (0, 1, 1)], "side")]
UVQ = [(0, 0), (1, 0), (1, 1), (0, 1)]
def build_blocks():
    verts, faces, uvs, mids = [], [], [], []
    mats = []
    def mid(texk):
        if texk not in mats: mats.append(texk)
        return mats.index(texk)
    for (x, y, z), k in BLK.items():
        top, side, bot, opq = KIND[k]
        for n, cs, which in FACES:
            nb = BLK.get((x + n[0], y + n[1], z + n[2]))
            if nb is not None and (KIND[nb][3] or nb == k): continue
            base = len(verts)
            for c in cs: verts.append(((x + c[0]) * B, (y + c[1]) * B, (z + c[2] - 1) * B))     # block z=0 has its top at 0
            faces.append((base, base + 1, base + 2, base + 3)); uvs += UVQ
            mids.append(mid({"top": top, "bot": bot, "side": side}[which]))
    me = bpy.data.meshes.new("blocks"); me.from_pydata(verts, [], faces); me.update()
    ul = me.uv_layers.new(name="UV")
    for i, l in enumerate(me.loops): ul.data[i].uv = uvs[i]
    for p, m in zip(me.polygons, mids): p.material_index = m
    for t in mats: me.materials.append(MAT[t])
    ob = bpy.data.objects.new("blocks", me); sc.collection.objects.link(ob)
    log("blocks", len(BLK), "faces", len(faces))
    return ob
def tex_box(name, size, loc, mat_faces, mat_edge, rotz=0.0):
    """box size (sx, sy, sz) metres; front/back faces (+-y) get the full texture"""
    sx, sy, sz = size
    v = [(-sx / 2, -sy / 2, 0), (sx / 2, -sy / 2, 0), (sx / 2, sy / 2, 0), (-sx / 2, sy / 2, 0),
         (-sx / 2, -sy / 2, sz), (sx / 2, -sy / 2, sz), (sx / 2, sy / 2, sz), (-sx / 2, sy / 2, sz)]
    f = [(0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update()
    ul = me.uv_layers.new(name="UV")
    for p in me.polygons:
        for j, li in enumerate(p.loop_indices):
            u = UVQ[j] if p.index < 2 else (UVQ[j][0] * 0.2, UVQ[j][1])
            if p.index == 1: u = (1 - UVQ[j][0], UVQ[j][1]) if False else UVQ[j]
            ul.data[li].uv = u
        p.material_index = 0 if p.index < 2 else 1
    me.materials.append(mat_faces); me.materials.append(mat_edge)
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.location = loc; ob.rotation_euler.z = rotz
    return ob
def sprite(name, mat, loc, s=B):
    v = [(-s / 2, 0, 0), (s / 2, 0, 0), (s / 2, 0, s), (-s / 2, 0, s), (0, -s / 2, 0), (0, s / 2, 0), (0, s / 2, s), (0, -s / 2, s)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], [(0, 1, 2, 3), (4, 5, 6, 7)]); me.update()
    ul = me.uv_layers.new(name="UV")
    for p in me.polygons:
        for j, li in enumerate(p.loop_indices): ul.data[li].uv = UVQ[j]
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.location = loc
    return ob

# ---------------- the set ----------------
rr = random.Random(7)
fill("grass", -16, 18, -12, 26, 0, 0)
fill("dirt", -16, 18, -12, 26, -1, -1)
# rolling background hills
for x in range(-16, 19):
    for y in range(17, 27):
        h = int(1.5 + 1.4 * math.sin(x * 0.35) + 1.2 * math.sin(y * 0.6 + x * 0.15) + (y - 17) * 0.25)
        for z in range(1, max(1, h) + 1): blk("dirt" if z < h else "grass", x, y, z)
# path from the door toward the camera side
for y in range(-12, 4):
    blk("path", 5, y, 0)
    if y % 3: blk("path", 4 + (y % 2) * 2, y, 0)
# plank house: x 2..8, y 4..10, walls z 1..4 (z index = block whose top is at z*B), cobble base, log corners
HX0, HX1, HY0, HY1 = 2, 8, 4, 10
for x in range(HX0, HX1 + 1):
    for y in range(HY0, HY1 + 1):
        blk("oak", x, y, 0)                                   # floor
        edge = x in (HX0, HX1) or y in (HY0, HY1)
        if edge:
            corner = x in (HX0, HX1) and y in (HY0, HY1)
            for z in range(1, 5):
                blk("log" if corner else ("cobble" if z == 1 else "oak"), x, y, z)
for (x, y, z) in [(5, HY0, 1), (5, HY0, 2)]: BLK.pop((x, y, z), None)                        # doorway
for (x, y, z) in [(3, HY0, 2), (7, HY0, 2), (HX0, 6, 2), (HX0, 8, 2), (HX1, 6, 2), (HX1, 8, 2), (4, HY1, 2), (6, HY1, 2), (4, HY1, 3), (6, HY1, 3)]:
    blk("glass", x, y, z)
for i, z in enumerate(range(5, 9)):                                                         # stepped plank roof
    for x in range(HX0 - 1 + i, HX1 + 2 - i):
        for y in range(HY0 - 1 + i, HY1 + 2 - i):
            if i == 0 or x in (HX0 - 1 + i, HX1 + 1 - i) or y in (HY0 - 1 + i, HY1 + 1 - i) or z == 8:
                blk("log" if i == 0 and (x in (HX0 - 1, HX1 + 1) and y in (HY0 - 1, HY1 + 1)) else "oak", x, y, z)
blk("chest", 7, 9, 1); blk("craft", 3, 9, 1)
# pond (shot f): one block deep, x -10..-5, y -4..0; water surface 2 px below the grass top, dirt bed
PX0, PX1, PY0, PY1 = -10, -5, -4, 0
for x in range(PX0, PX1 + 1):
    for y in range(PY0, PY1 + 1): BLK.pop((x, y, 0), None)
# oak trees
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
tree(-4, 7, 5); tree(-8, 13, 6, "leaves2"); tree(12, 8, 5, "leaves2"); tree(14, 15, 6); tree(-12, 3, 5); tree(1, 16, 6, "leaves2")
build_blocks()
# door: an open oak door in the doorway (hinged on the left jamb)
DOOR = tex_box("door", (B, 3 * PX, 2 * B), (5 * B + 1.5 * PX, HY0 * B + 0.5 * B, 0), MAT["odoor"], MAT["oak"], rotz=math.radians(90))
DOOR.location = (5 * B + 1.5 * PX, (HY0 + 1.5) * B, 0)
def water_tex(x, y, rr):
    v = rr.random(); base = (0.16, 0.36, 0.86) if v < 0.6 else ((0.20, 0.44, 0.92) if v < 0.85 else (0.12, 0.28, 0.74))
    if (x + 2 * y) % 7 == 0: base = (0.32, 0.56, 0.98)
    return base + (1.0,)
mk("water", water_tex, 40)
wm = mat_tex("m_water", TX["water"], rough=0.06)
wb = wm.node_tree.nodes["Principled BSDF"]; wb.inputs["Alpha"].default_value = 0.72; wb.inputs["Specular IOR Level"].default_value = 0.5
wv = [(PX0 * B, PY0 * B, -2 * PX), ((PX1 + 1) * B, PY0 * B, -2 * PX), ((PX1 + 1) * B, (PY1 + 1) * B, -2 * PX), (PX0 * B, (PY1 + 1) * B, -2 * PX)]
wme = bpy.data.meshes.new("water"); wme.from_pydata(wv, [], [(0, 1, 2, 3)]); wme.update()
wul = wme.uv_layers.new(name="UV")
for i, l in enumerate(wme.loops): wul.data[i].uv = (UVQ[i][0] * (PX1 - PX0 + 1), UVQ[i][1] * (PY1 - PY0 + 1))
wme.materials.append(wm); WATER = bpy.data.objects.new("water", wme); sc.collection.objects.link(WATER)
for i, (x, y) in enumerate([(1, 1), (-2, 2), (8, 2), (9, 0), (-1, -2), (3, -3), (10, -4), (-3, -6), (7, -6), (-3, 4)]):
    sprite("flower%d" % i, MAT["poppy" if i % 2 else "dandelion"], ((x + 0.5) * B, (y + 0.5) * B, 0), 0.6 * B)
# MC-like flat clouds
cm = bpy.data.materials.new("cloud")
try: cm.use_nodes = True
except Exception: pass
cb = cm.node_tree.nodes["Principled BSDF"]; cb.inputs["Base Color"].default_value = (1, 1, 1, 1)
cb.inputs["Emission Color"].default_value = (1, 1, 1, 1); cb.inputs["Emission Strength"].default_value = 0.6
for i, (cx, cy, w, d) in enumerate([(-30, 90, 24, 10), (15, 110, 30, 12), (55, 95, 20, 8), (-60, 120, 28, 12), (35, 70, 14, 6)]):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, 34))
    c = bpy.context.active_object; c.scale = (w, d, 1.6); c.data.materials.append(cm); c.name = "cloud%d" % i
    c.visible_shadow = False

# ---------------- sky + sun ----------------
w = bpy.data.worlds.new("sky"); sc.world = w
try: w.use_nodes = True
except Exception: pass
N, L = w.node_tree.nodes, w.node_tree.links
for n in list(N): N.remove(n)
tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs["Vector"])
ramp = N.new("ShaderNodeValToRGB"); L.new(sep.outputs["Z"], ramp.inputs["Fac"])
ramp.color_ramp.elements[0].position = 0.0; ramp.color_ramp.elements[0].color = SKY_HOR + (1,)
ramp.color_ramp.elements[1].position = 0.45; ramp.color_ramp.elements[1].color = SKY_TOP + (1,)
bg_cam = N.new("ShaderNodeBackground"); L.new(ramp.outputs["Color"], bg_cam.inputs["Color"]); bg_cam.inputs["Strength"].default_value = 1.0
bg_lit = N.new("ShaderNodeBackground"); bg_lit.inputs["Color"].default_value = (0.62, 0.75, 1.0, 1); bg_lit.inputs["Strength"].default_value = 0.75
lp = N.new("ShaderNodeLightPath"); mix = N.new("ShaderNodeMixShader")
L.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"]); L.new(bg_lit.outputs["Background"], mix.inputs[1]); L.new(bg_cam.outputs["Background"], mix.inputs[2])
wo = N.new("ShaderNodeOutputWorld"); L.new(mix.outputs["Shader"], wo.inputs["Surface"])
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun)
sun.data.energy = 4.0; sun.data.angle = math.radians(0.6); sun.data.color = (1.0, 0.97, 0.92)
sun.rotation_euler = Euler((math.radians(42), 0, math.radians(-35)), "XYZ")     # light from front-left, high

# ---------------- characters: two appended rig instances ----------------
sys.path.insert(0, HERE)
import rig_skins
RIGNAME = "R-G MC Rig v1.0"
def append_rig(tag, skin_name):
    before_imgs = set(bpy.data.images); before_objs = set(bpy.data.objects)
    with bpy.data.libraries.load(RIG_BLEND, link=False) as (src_, dst):
        dst.collections = [RIGNAME]
    col = dst.collections[0]; col.name = "rig_" + tag
    sc.collection.children.link(col)
    new_objs = [o for o in bpy.data.objects if o not in before_objs]
    arm = [o for o in new_objs if o.type == "ARMATURE"][0]; arm.name = "rig_" + tag
    sett = [o for o in new_objs if o.name.startswith("_設定")][0]
    imgs = [im for im in bpy.data.images if im not in before_imgs and im.name.startswith("blenderSteve")]
    px = rig_skins.make_skin(skin_name)
    # fresh 8-bit sRGB image (the packed rig image loads as a float buffer, which would read our sRGB values as linear
    # and wash the colours out), then remap every user of the rig's skin (materials + skin-thickening node group) to it
    sk = bpy.data.images.new("skin_" + tag, 64, 64, alpha=True, float_buffer=False)
    sk.colorspace_settings.name = "sRGB"
    sk.pixels.foreach_set(np.ascontiguousarray(px[::-1]).ravel().astype(np.float32))
    sk.update(); sk.pack()
    for im in imgs:
        log("rig skin image", im.name, "is_float", im.is_float, "cs", im.colorspace_settings.name, "-> remap to", sk.name)
        im.user_remap(sk)
    for o in new_objs:
        for s in o.material_slots:
            if s.material and s.material.node_tree:
                for n in s.material.node_tree.nodes:
                    if n.type == "TEX_IMAGE": n.interpolation = "Closest"
    # the rig's "SSS" option washes the 64x64 colours out (pink hoodie, pastel green): off for a crisp, saturated MC look
    sett["SSS"] = 0.0
    for o in new_objs:
        for s_ in o.material_slots:
            if s_.material and s_.material.node_tree:
                for n in s_.material.node_tree.nodes:
                    if n.type == "BSDF_PRINCIPLED" and not n.inputs["Subsurface Weight"].is_linked:
                        n.inputs["Subsurface Weight"].default_value = 0.0
    if arm.animation_data: arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0); pb.scale = (1, 1, 1); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0)
    log("appended", tag, arm.name, "objs", len(new_objs), "skin", sk.name, "users", sk.users, "settings", sett.name)
    return {"arm": arm, "set": sett, "objs": new_objs, "col": col, "tag": tag}
JJ = append_rig("JJ", "jj")
MK = append_rig("Mikey", "mikey")

def set_prop(pb, key, val):
    try: pb[key] = val
    except Exception as e: log("prop fail", pb.name, key, e)
def eye_colors(ch, white, pupil, reflect=True):
    pbs = ch["arm"].pose.bones
    set_prop(pbs["R_eye_edit"], "カラー", white); set_prop(pbs["L_eye_edit.001"], "カラー", white)
    set_prop(pbs["R_eye_edit.001"], "カラー", pupil); set_prop(pbs["L_eye_edit"], "カラー", pupil)
    set_prop(pbs["R_eye_edit.001"], "反射光", reflect); set_prop(pbs["L_eye_edit"], "反射光", reflect)
def mouth_color(ch, c): set_prop(ch["arm"].pose.bones["Mouse_edit"], "カラー", c)
# official looks: JJ light-blue eyes with white outer pixel; Mikey black dot eyes, painted open mouth
eye_colors(JJ, [1.0, 1.0, 1.0], [0.10, 0.58, 0.88], True)
eye_colors(MK, [0.0, 0.0, 0.0], [0.0, 0.0, 0.0], False)
mouth_color(JJ, [0.16, 0.025, 0.02]); mouth_color(MK, [0.02, 0.02, 0.02])

# ---------------- posing helpers (armature space: X forward, Y character's left, Z up) ----------------
AX = {"X": Vector((1, 0, 0)), "Y": Vector((0, 1, 0)), "Z": Vector((0, 0, 1))}
def P(ch, name): return ch["arm"].pose.bones[name]
def rot(ch, name, axis, deg):
    pb = P(ch, name)
    R = pb.bone.matrix_local.to_quaternion()
    q = R.inverted() @ Quaternion(AX[axis], math.radians(deg)) @ R
    if pb.rotation_mode == "QUATERNION": pb.rotation_quaternion = q @ pb.rotation_quaternion
    else: pb.rotation_euler = (q @ pb.rotation_euler.to_quaternion()).to_euler(pb.rotation_mode)
def bend(ch, name, rad):       # elbows (-2..0) and knees (0..1.75): the rig's own hinge axis
    pb = P(ch, name); e = pb.rotation_euler.copy(); e.x = rad; pb.rotation_euler = e
def loc_arm(ch, name, v):
    """translate a bone by v given in armature space (only for bones whose parents are not rotated)"""
    pb = P(ch, name)
    if pb.bone.use_local_location: pb.location = pb.bone.matrix_local.to_3x3().inverted() @ Vector(v)
    else: pb.location = Vector(v)
def reset(ch):
    for pb in ch["arm"].pose.bones:
        pb.location = (0, 0, 0); pb.scale = (1, 1, 1); pb.rotation_quaternion = (1, 0, 0, 0); pb.rotation_euler = (0, 0, 0)
    P(ch, "Lip").scale = (0, 1, 0)                     # the rig's mouth is replaced by the rig_face.py mouth piece
    if ch["tag"] == "Mikey":
        for s in ("R", "L"): P(ch, s + "_Eye").scale = (0, 1, 0)      # rig eyes off: Mikey's eyes are face-piece slabs
    for k, v in rig_face.DEFAULTS["mikey" if ch["tag"] == "Mikey" else "jj"].items(): ch["arm"][k] = float(v)
def face(ch, eyes="B", pupil=(0, 0), pupil_scale=1.0, lids=(0, 0), lid_tilt=0.0, mouth=None, blink=0.0):
    """eyes: 'A' default 1 px tall, 'B' 2 px, 'C' 3 px (rig presets); pupil=(right/left shift, up/down) px;
       lids=(upper down 0..1, lower up 0..1); lid_tilt rad (+-0.5); mouth=(width px, height px, down px) or None = rig default/none"""
    tall = {"A": 1, "B": 2, "C": 3}[eyes]
    P(ch, "Eye").location = (-(tall - 1) * 0.5, 0, 0)
    for s in ("R", "L"):
        P(ch, s + "_Eye").scale = (tall, 1, 1)
        if tall > 1:
            P(ch, s + "_Pupils.001").location = (-0.075 if tall == 2 else -0.1, 0, 0)
            P(ch, s + "_Pupils.001").scale = (1.0 / tall, 1, 1)
        P(ch, s + "_Upper_Eyelid").location = (lids[0], 0, 0)
        P(ch, s + "_Lower_Eyelid").location = (lids[1], 0, 0)
        e = Euler((0, lid_tilt if s == "R" else -lid_tilt, 0)); P(ch, s + "_Upper_Eyelid").rotation_euler = e
    P(ch, "Pupils_Position").location = (pupil[1], 0, pupil[0])
    P(ch, "Pupils_Position").scale = (pupil_scale, 1, pupil_scale)
    P(ch, "Eye_Open").location = (blink * 2.0, 0, 0)
    P(ch, "Lip").scale = (0, 1, 0)
    if ch["tag"] == "JJ":       # mouth=(width px, height px, down px) -> JJ's face-piece mouth
        if mouth is None: ch["arm"]["face_mouth_width"] = 0.0
        else:
            wpx, hpx, dn = mouth
            ch["arm"]["face_mouth_width"] = float(wpx); ch["arm"]["face_mouth_open"] = max(0.0, min(1.0, (hpx - 0.45) / 1.55))
            ch["arm"]["face_mouth_y"] = -float(dn)
def place(ch, x, y, facing_deg):
    """facing_deg: direction the character looks, 0 = -Y (toward a camera at -Y), 90 = +X, -90 = -X, 180 = +Y"""
    a = ch["arm"]; a.location = (x, y, a.location.z); a.rotation_euler = (0, 0, math.radians(-90 + facing_deg))
def ground(ch):
    """drop the rig so its feet stand on z = 0 (rest pose)"""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); zmin = 1e9
    for o in ch["objs"]:
        if o.type == "MESH" and ("Leg" in o.name) and not o.hide_render:
            oe = o.evaluated_get(dg)
            for v in oe.data.vertices: zmin = min(zmin, (oe.matrix_world @ v.co).z)
    ch["arm"].location.z -= zmin
    log("ground", ch["tag"], "zmin", round(zmin, 4), "arm scale", tuple(round(v, 4) for v in ch["arm"].matrix_world.to_scale()), "delta", tuple(ch["arm"].delta_scale))
for ch in (JJ, MK): ch["arm"].location = (0, 0, 0)
ground(JJ); ground(MK)
import rig_face
FACE = {"JJ": rig_face.build_face(JJ["arm"], "JJ", "jj", JJ["col"]), "Mikey": rig_face.build_face(MK["arm"], "Mikey", "mikey", MK["col"])}
def fset(ch, **kw): rig_face.set_face(ch["arm"], **kw)
OFF = (100, 100)
def hide(ch): place(ch, OFF[0] + (0 if ch is JJ else 3), OFF[1], 0)

# Mikey's 1 px dot eyes sit in the outermost face column, which the rig's eye bones cannot reach (location limit),
# so they are painted in his skin and the rig eyes are switched off (Eye_None preset values)
def mikey_eyes(ch):
    for s in ("R", "L"):
        P(ch, s + "_Eye").scale = (0, 1, 0)
    P(ch, "Lip").scale = (0, 1, 0)

# ---------------- camera ----------------
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.sensor_width = 36
def look(pos, target, lens=40, fstop=None, focus=None):
    cam.location = Vector(pos); cam.data.lens = lens
    cam.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
    if fstop:
        cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = fstop
        cam.data.dof.focus_distance = focus or (Vector(target) - Vector(pos)).length
    else: cam.data.dof.use_dof = False
def render(name):
    sc.render.filepath = os.path.join(OUT, name)
    t = time.time(); bpy.ops.render.render(write_still=True)
    log("RENDER_SECONDS", name, round(time.time() - t, 1))

# ---------------- shots ----------------
HEAD = 1.72
def door_front(): return (5.5 * B, HY0 * B)
if SHOT == "a":           # JJ waving, happy, medium shot outdoors
    hide(MK); reset(JJ)
    place(JJ, 0.6, 0.2, 12)
    rot(JJ, "R_Arm", "X", -162); rot(JJ, "R_Arm", "Y", -12); bend(JJ, "R_Arm_Bottom", -0.3)
    rot(JJ, "L_Arm", "X", 7); rot(JJ, "L_Arm", "Y", -6)
    rot(JJ, "Chest", "X", 4); rot(JJ, "head", "X", 7); rot(JJ, "head", "Z", -6); rot(JJ, "head", "Y", -4)
    rot(JJ, "R_Leg", "Y", -6); rot(JJ, "L_Leg", "Y", 5); rot(JJ, "L_Leg", "X", 3)
    face(JJ, eyes="B", lids=(0.0, 0.45), mouth=(4, 2, 0.0))
    look((-0.1, -2.75, 1.5), (0.55, 0.2, 1.5), lens=32, fstop=4.0, focus=2.9)
    render("a_jj_wave.png")
elif SHOT == "b":         # Mikey close-up, typical expression (big derpy grin, head tilt, looking at us)
    hide(JJ); reset(MK)
    place(MK, -1.2, 0.8, -8)
    mikey_eyes(MK); face(MK, eyes="A", mouth=None); mikey_eyes(MK)
    rot(MK, "head", "X", 10); rot(MK, "head", "Y", -6); rot(MK, "head", "Z", 5)
    rot(MK, "R_Arm", "Y", -20); rot(MK, "R_Arm", "X", -8); bend(MK, "R_Arm_Bottom", -0.4)
    rot(MK, "L_Arm", "X", 6)
    look((-1.45, -2.55, 1.62), (-1.2, 0.8, 1.58), lens=85, fstop=2.8)
    render("b_mikey_cu.png")
elif SHOT == "c":         # two-shot by the plank house door, facing each other
    reset(JJ); reset(MK)
    dx, dy = door_front()
    place(JJ, dx - 1.05, dy - 1.25, 62); place(MK, dx + 1.05, dy - 1.25, -62)
    rot(JJ, "R_Arm", "Y", -35); bend(JJ, "R_Arm_Bottom", -0.9); rot(JJ, "R_Arm", "X", -6)
    rot(JJ, "head", "Y", 4); rot(JJ, "head", "Z", 4); rot(JJ, "Chest", "Z", 4)
    face(JJ, eyes="B", lids=(0.0, 0.2), mouth=(2, 1, 0.0))
    mikey_eyes(MK); face(MK, eyes="A", mouth=None); mikey_eyes(MK)
    rot(MK, "head", "X", -8); rot(MK, "head", "Y", -5)
    rot(MK, "L_Arm", "Y", -25); rot(MK, "R_Arm", "Y", -25); bend(MK, "L_Arm_Bottom", -1.3); bend(MK, "R_Arm_Bottom", -1.3)
    rot(MK, "L_Arm", "X", -12); rot(MK, "R_Arm", "X", 12)
    look((dx + 0.15, dy - 5.6, 1.45), (dx, dy - 0.9, 1.3), lens=45, fstop=5.6)
    render("c_two_shot_door.png")
elif SHOT == "d":         # JJ scared, indoors
    hide(MK); reset(JJ)
    jx, jy = 5.4 * B, 8.3 * B
    place(JJ, jx, jy, 8)
    rot(JJ, "R_Arm", "Y", -75); rot(JJ, "R_Arm", "X", -42); bend(JJ, "R_Arm_Bottom", -1.35)
    rot(JJ, "L_Arm", "Y", -70); rot(JJ, "L_Arm", "X", 42); bend(JJ, "L_Arm_Bottom", -1.4)
    rot(JJ, "Chest", "Y", -10); rot(JJ, "head", "Y", -8); rot(JJ, "head", "X", 5)
    rot(JJ, "R_Leg", "Y", 10); rot(JJ, "L_Leg", "Y", -14); bend(JJ, "L_Leg_Bottom", 0.35)
    face(JJ, eyes="C", pupil_scale=0.6, lids=(0.0, 0.0), lid_tilt=0.35, mouth=(2, 3, 0.2))
    lamp = bpy.data.objects.new("room", bpy.data.lights.new("room", "AREA")); sc.collection.objects.link(lamp)
    lamp.data.shape = "RECTANGLE"; lamp.data.size = 3.5 * B; lamp.data.size_y = 3.5 * B; lamp.data.energy = 260; lamp.data.color = (1.0, 0.93, 0.82)
    lamp.location = (5.5 * B, 7.5 * B, 3.85 * B)
    look((6.0 * B, 5.25 * B, 1.55), (jx, jy, 1.32), lens=24, fstop=5.6, focus=(Vector((jx, jy, 1.4)) - Vector((6.0 * B, 5.25 * B, 1.55))).length)
    render("d_jj_scared_indoor.png")
elif SHOT in ("ma", "mb", "mc", "md", "je", "f"):
    def face_debug(ch):
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
        for k, o in FACE[ch["tag"]].items():
            oe = o.evaluated_get(dg)
            log("FACE", ch["tag"], k, "world", tuple(round(c, 3) for c in oe.matrix_world.translation),
                "loc", tuple(round(c, 2) for c in oe.location), "scale", tuple(round(c, 2) for c in oe.scale), "rot", tuple(round(c, 2) for c in oe.rotation_euler))
        a = ch["arm"]; hb = P(ch, "head")
        log("PROPS", ch["tag"], {k: round(a[k], 2) for k in a.keys() if k.startswith("face_")})
        log("HEAD", ch["tag"], "head bone world head", tuple(round(c, 3) for c in a.matrix_world @ hb.head), "tail", tuple(round(c, 3) for c in a.matrix_world @ hb.tail))
        if "R_Eye" in a.pose.bones: log("RIG R_Eye world", tuple(round(c, 3) for c in a.matrix_world @ P(ch, "R_Eye").head))
    def mk_cu(name, facekw, head=(10, -6, 5), lens=85):
        hide(JJ); reset(MK)
        place(MK, -1.2, 0.8, -8)
        rot(MK, "head", "X", head[0]); rot(MK, "head", "Y", head[1]); rot(MK, "head", "Z", head[2])
        rot(MK, "R_Arm", "Y", -20); rot(MK, "R_Arm", "X", -8); bend(MK, "R_Arm_Bottom", -0.4); rot(MK, "L_Arm", "X", 6)
        fset(MK, **facekw)
        look((-1.45, -2.55, 1.70), (-1.2, 0.8, 1.64), lens=lens, fstop=2.8)
    if SHOT == "ma":      # Mikey happy grin, close-up
        mk_cu("ma", dict(mouth_open=1.7, mouth_width=5, mouth_x=-0.5, mouth_smile=0, mouth_notch=1, tongue=1, brow_y=0.6, blink=0.3), head=(12, -8, 6))
        face_debug(MK); render("ma_mikey_happy.png")
    elif SHOT == "mb":    # Mikey scared: wide eyes, brows up, small open mouth
        mk_cu("mb", dict(eye_size=2, brow_y=0.8, brow_tilt=18, mouth_width=2, mouth_open=1.2, mouth_notch=0, tongue=0, mouth_x=1), head=(-4, 4, -3))
        rot(MK, "R_Arm", "Y", -40); bend(MK, "R_Arm_Bottom", -1.2)
        face_debug(MK); render("mb_mikey_scared.png")
    elif SHOT == "mc":    # Mikey angry: brows tilted down, mouth flat
        mk_cu("mc", dict(brow_tilt=-25, brow_y=-0.5, blink=0.2, mouth_open=0, mouth_width=4, mouth_notch=0, tongue=0, mouth_x=0), head=(4, 3, -4))
        face_debug(MK); render("mc_mikey_angry.png")
    elif SHOT == "md":    # Mikey blink sequence, 6 frames
        mk_cu("md", dict(), head=(6, -4, 3))
        face_debug(MK)
        for i, b in enumerate([0.0, 0.45, 1.0, 1.0, 0.5, 0.0]):
            fset(MK, blink=b); sc.frame_set(1); bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            log("BLINK", i + 1, b, "eyeR scale z", round(FACE["Mikey"]["eyeR"].evaluated_get(dg).scale.z, 3))
            render("md_mikey_blink_%d.png" % (i + 1))
    elif SHOT == "je":    # JJ open-mouth shock close-up (mouth fix check)
        hide(MK); reset(JJ)
        place(JJ, -1.2, 0.8, -6)
        rot(JJ, "head", "X", -5); rot(JJ, "head", "Y", 5); rot(JJ, "head", "Z", -4)
        rot(JJ, "R_Arm", "Y", -60); rot(JJ, "R_Arm", "X", -30); bend(JJ, "R_Arm_Bottom", -1.4)
        face(JJ, eyes="C", pupil_scale=0.6, lids=(0.0, 0.0), lid_tilt=0.35)
        fset(JJ, mouth_width=3, mouth_open=1.0, tongue=1.0)
        look((-1.45, -2.55, 1.70), (-1.2, 0.8, 1.64), lens=85, fstop=2.8)
        face_debug(JJ); render("je_jj_shock.png")
    elif SHOT == "f":     # two-shot by the pond, both holding a half-red/half-green totem, glow + flash
        reset(JJ); reset(MK)
        cx, cy = -6.8, -4.75
        place(JJ, cx - 0.85, cy, 35); place(MK, cx + 0.85, cy, -35)
        # inner arms raised forward holding the totems toward each other
        rot(JJ, "L_Arm", "Y", -62); rot(JJ, "L_Arm", "X", 10); bend(JJ, "L_Arm_Bottom", -0.55)
        rot(MK, "R_Arm", "Y", -62); rot(MK, "R_Arm", "X", -10); bend(MK, "R_Arm_Bottom", -0.55)
        rot(JJ, "R_Arm", "Y", 8); rot(JJ, "R_Arm", "X", -6); rot(MK, "L_Arm", "Y", 8); rot(MK, "L_Arm", "X", 6)
        rot(JJ, "head", "X", 6); rot(JJ, "head", "Z", 6); rot(MK, "head", "X", 6); rot(MK, "head", "Z", -6)
        rot(JJ, "Chest", "Z", -4); rot(MK, "Chest", "Z", 4)
        face(JJ, eyes="C", pupil_scale=0.6, lids=(0.0, 0.0), lid_tilt=0.3)
        fset(JJ, mouth_width=2, mouth_open=0.8, tongue=0.7)
        fset(MK, eye_size=2, brow_y=0.8, brow_tilt=16, mouth_width=2, mouth_open=1.1, mouth_notch=0, tongue=0, mouth_x=1)
        bpy.context.view_layer.update()
        # totem: our own 10x12 px voxel sprite, left half red (JJ), right half green (Mikey)
        TOT = ["...oooo...", "..oooooo..", "..oeooeo..", "..oooooo..", "...dood...", "w...oo...w",
               "ww.oooo.ww", "wwwoooowww", ".ww.oo.ww.", "...oooo...", "...o..o...", "...d..d..."]
        from rig_face import flat_mat, s2l
        TM = {("r", "o"): flat_mat("tr_o", s2l("d41c22"), 0.5, 0.5), ("r", "d"): flat_mat("tr_d", s2l("8a0c10"), 0.5, 0.2),
              ("r", "w"): flat_mat("tr_w", s2l("ff5a40"), 0.5, 0.8), ("g", "o"): flat_mat("tg_o", s2l("3fcf2a"), 0.5, 0.5),
              ("g", "d"): flat_mat("tg_d", s2l("1f7a16"), 0.5, 0.2), ("g", "w"): flat_mat("tg_w", s2l("8aff60"), 0.5, 0.8),
              ("e", "e"): flat_mat("t_eye", s2l("080808"), 0.6)}
        def totem(name, centre, yaw):
            pz = 0.036; verts, faces, mids, mats = [], [], [], []
            for r_, row in enumerate(TOT):
                for c_, ch_ in enumerate(row):
                    if ch_ == ".": continue
                    key = ("e", "e") if ch_ == "e" else ("r" if c_ < 5 else "g", ch_)
                    if key not in mats: mats.append(key)
                    x0, z0 = (c_ - 5) * pz, (5.5 - r_) * pz
                    b0 = len(verts)
                    for (dx, dy, dz) in [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]:
                        verts.append((x0 + dx * pz, (dy - 0.5) * pz, z0 - pz + dz * pz))
                    for f_ in [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]:
                        faces.append(tuple(b0 + i for i in f_)); mids.append(mats.index(key))
            me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
            for k in mats: me.materials.append(TM[k])
            for p_, m_ in zip(me.polygons, mids): p_.material_index = m_
            ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
            ob.location = centre; ob.rotation_euler = (0, 0, math.radians(yaw))
            return ob
        hJ = JJ["arm"].matrix_world @ P(JJ, "L_Arm_Item").head; hM = MK["arm"].matrix_world @ P(MK, "R_Arm_Item").head
        log("hands", tuple(round(c, 3) for c in hJ), tuple(round(c, 3) for c in hM))
        up = Vector((0, 0, 0.21))
        tJ = totem("totemJJ", hJ + up, -14); tM = totem("totemMK", hM + up, 14)
        mid = (tJ.location + tM.location) / 2 + Vector((0, 0.32, 0.06))      # glow just behind the totems so they read in front of it
        # flash: radial-alpha emissive billboard + pixel sparkles + coloured point lights
        fm = bpy.data.materials.new("flash")
        try: fm.use_nodes = True
        except Exception: pass
        Nf, Lf = fm.node_tree.nodes, fm.node_tree.links
        for n in list(Nf): Nf.remove(n)
        tc_ = Nf.new("ShaderNodeTexCoord"); gr = Nf.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
        Lf.new(tc_.outputs["Object"], gr.inputs["Vector"])
        pw = Nf.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = 2.2; Lf.new(gr.outputs["Fac"], pw.inputs[0])
        em = Nf.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.95, 0.7, 1); em.inputs["Strength"].default_value = 5.0
        tr = Nf.new("ShaderNodeBsdfTransparent"); mx_ = Nf.new("ShaderNodeMixShader")
        Lf.new(pw.outputs["Value"], mx_.inputs["Fac"]); Lf.new(tr.outputs["BSDF"], mx_.inputs[1]); Lf.new(em.outputs["Emission"], mx_.inputs[2])
        out_ = Nf.new("ShaderNodeOutputMaterial"); Lf.new(mx_.outputs["Shader"], out_.inputs["Surface"])
        bpy.ops.mesh.primitive_plane_add(size=2, location=mid)
        fl = bpy.context.active_object; fl.name = "flash"; fl.scale = (0.30, 0.30, 0.30); fl.rotation_euler = (math.radians(90), 0, 0)
        fl.data.materials.append(fm); fl.visible_shadow = False
        try: fl.visible_diffuse = False; fl.visible_glossy = False
        except Exception: pass
        rs = random.Random(5)
        spm = [flat_mat("sp_r", s2l("ff3a30"), 0.5, 10.0), flat_mat("sp_g", s2l("50ff40"), 0.5, 10.0), flat_mat("sp_w", s2l("fff6c0"), 0.5, 14.0)]
        for i in range(34):
            a_ = rs.uniform(0, 2 * math.pi); r_ = rs.uniform(0.12, 0.62); e_ = rs.uniform(-0.6, 0.6)
            pos = mid + Vector((math.cos(a_) * r_, rs.uniform(-0.25, 0.1), math.sin(a_) * r_ * 0.8 + e_ * 0.15))
            bpy.ops.mesh.primitive_cube_add(size=rs.choice([0.025, 0.035, 0.045]), location=pos)
            c_ = bpy.context.active_object; c_.name = "spark%d" % i; c_.data.materials.append(spm[i % 3]); c_.visible_shadow = False
            c_.rotation_euler = (0, rs.uniform(0, 1.5), 0)
        for nm, pos, colr, en in (("glow_w", mid, (1.0, 0.92, 0.7), 25), ("glow_r", tJ.location + Vector((-0.15, -0.35, 0.1)), (1.0, 0.2, 0.15), 10),
                                  ("glow_g", tM.location + Vector((0.15, -0.35, 0.1)), (0.25, 1.0, 0.2), 10)):      # 0.4 m off the totems: tint, no blow-out
            L_ = bpy.data.objects.new(nm, bpy.data.lights.new(nm, "POINT")); sc.collection.objects.link(L_)
            L_.data.energy = en; L_.data.color = colr; L_.data.shadow_soft_size = 0.05; L_.location = pos
        face_debug(JJ); face_debug(MK)
        look((cx, cy - 4.9, 1.95), (cx, cy + 0.2, 1.2), lens=35, fstop=5.6, focus=4.9)
        render("f_two_shot_totem_pond.png")
elif SHOT.startswith("walk"):      # Mikey walk cycle, 24 frames, side tracking camera
    _, f0, f1 = SHOT.split("_"); f0, f1 = int(f0), int(f1)
    hide(JJ)
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.4
    y0 = -1.5; x0 = -3.2; v = 1.464     # m per 24 frames (= 24 px of the rig)
    place(MK, x0, y0, 90)
    arm = MK["arm"]
    def key_pose(f):
        reset(MK); mikey_eyes(MK); face(MK, eyes="A", mouth=None); mikey_eyes(MK)
        ph = 2 * math.pi * (f - 1) / 24.0
        s, c = math.sin(ph), math.cos(ph)
        A = 30.0
        rot(MK, "L_Leg", "Y", -A * s); rot(MK, "R_Leg", "Y", A * s)
        bend(MK, "L_Leg_Bottom", 0.75 * max(0.0, c) ** 1.5); bend(MK, "R_Leg_Bottom", 0.75 * max(0.0, -c) ** 1.5)
        rot(MK, "R_Arm", "Y", -24 * s); rot(MK, "L_Arm", "Y", 24 * s)
        rot(MK, "R_Arm", "X", -4); rot(MK, "L_Arm", "X", 4)
        bend(MK, "R_Arm_Bottom", -0.25 - 0.2 * max(0, s)); bend(MK, "L_Arm_Bottom", -0.25 - 0.2 * max(0, -s))
        rot(MK, "Chest", "Z", 5 * s); rot(MK, "Chest", "Y", 3)
        rot(MK, "head", "Z", -4 * s); rot(MK, "head", "X", 3 * math.sin(ph + 0.6)); rot(MK, "head", "Y", -2 + 2 * math.cos(2 * ph))
        bob = 0.9 * (math.cos(2 * ph) + 1) / 2 - 0.9
        loc_arm(MK, "Root_Second", (0, 0, bob))
        loc_arm(MK, "Root_Main", (24.0 * (f - 1) / 24.0, 0, 0))
        blink = {14: 0.5, 15: 1.0, 16: 0.5}.get(f, 0.0)
        P(MK, "Eye_Open").location = (blink * 2.0, 0, 0)
        for pb in arm.pose.bones:
            pb.keyframe_insert("location", frame=f); pb.keyframe_insert("scale", frame=f)
            pb.keyframe_insert("rotation_quaternion" if pb.rotation_mode == "QUATERNION" else "rotation_euler", frame=f)
    for f in range(0, 26): key_pose(f)        # frames 0 and 25 for motion blur
    for bn in ("Root_Main", "Root_Second"):
        b_ = P(MK, bn).bone; log("bone", bn, "use_local_location", b_.use_local_location, "rest", [tuple(round(x, 3) for x in r) for r in b_.matrix_local.to_3x3()])
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        hx_ = x0 + v * (f - 1) / 24.0
        bpy.context.view_layer.update()
        log("frame", f, "pelvis world", tuple(round(c, 3) for c in (arm.matrix_world @ P(MK, "Pelvis").head)), "expected x", round(hx_, 3))
        look((hx_ + 3.0, y0 - 3.7, 1.35), (hx_ + 0.3, y0, 1.0), lens=38, fstop=8.0)
        render("walk_%04d.png" % f)
log("TOTAL_SECONDS", round(time.time() - T0, 1))
