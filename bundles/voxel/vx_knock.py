# "Knock Knock" (taq-taq) - 3:30 voxel short (5040 frames @ 24 fps). Blender 4.3, Cycles.
# blender -b -P vx_knock.py -- OUTDIR   (env FRAMES=1,2,3 or START/END; SAMP, RX, RY, BOUNCES, VSTEP, PROJ=1, NORENDER=1, MBLUR=0/1/auto)
# Speed profiles (PROFILE env, default "auto" = film default; "preview" = animatic: 4 samples, no fog volume, no motion blur; BENCH="old,fog,fast" renders every frame once per profile in the same process -> NNNN_<profile>.png):
#   old  = r1-r3 settings: Principled Volume fog (attribute-dependent -> ray-marched), motion blur on every shot, samples 16, every torch light on
#   fog  = old, but the fog is Volume Scatter + Volume Absorption (homogeneous -> no ray marching, same look)
#   fast = fog + motion blur only on shots in MB_SHOTS (fast action), samples 12, torch lights > 16 m from the camera off (flames stay emissive),
#          OIDN quality BALANCED
#   fast2 = fast + emissive materials not sampled as lights (emission_sampling NONE: tiny emitters such as eye glints, motes, gold trim,
#           flames, all already backed by a real light), max bounces 3, transparent bounces 8
#   lite  = fast2 + fake fog: the volume box is removed and fog is composited from the mist pass (1 - exp(-density * distance)), no light shafts
#   auto  = production pick: fast2, real volume fog only on shots in FOG_VOL_SHOTS (light shafts / glow / silhouettes in fog), blurred mist fog elsewhere
# Files: vx_knock.py (core: textures, materials, MILA/GROAN rigs with 3D faces, SHADOW, render loop, motion-blur bake, DOF, post grade)
#        vx_knock_world.py (Mila's house + interior + unfinished lantern, forest, cave, torches, crystal, fog, sky, camera)
#        vx_knock_shots.py (66-shot timeline, per-frame direction, colour per act)
# Same pattern as vx_ghost.py: everything is evaluated procedurally per frame (apply(f)); any frame renders standalone.
import bpy, math, random, sys, os, time

P = 1.0 / 16.0
R = math.radians
random.seed(17)
HERE = os.path.dirname(os.path.abspath(__file__))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/tmp/knock"
SAMP = int(os.environ.get("SAMP", "16"))
RX = int(os.environ.get("RX", "1280")); RY = int(os.environ.get("RY", "720"))
PROFILE = os.environ.get("PROFILE", "auto")
MBLUR_ENV = os.environ.get("MBLUR", "")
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

def bricks(base, mortar):
    def f(x, y):
        n = (random.random() - 0.5) * 0.06
        if y % 4 == 3 or (x + (4 if (y // 4) % 2 else 0)) % 8 == 7: return mortar
        return (base[0] + n, base[1] + n, base[2] + n)
    return f

def cobble(x, y):
    k = ((x // 4) * 7 + (y // 4) * 13 + (x // 3)) % 5
    if x % 4 == 0 or y % 4 == 0: return (0.26, 0.26, 0.27)
    v = 0.42 + 0.05 * k + (random.random() - 0.5) * 0.05
    return (v, v, v * 1.02)

def planks(base):
    def f(x, y):
        if y % 4 == 3: return (base[0] * 0.45, base[1] * 0.45, base[2] * 0.45)
        if (x + (y // 4) * 5) % 16 == 0: return (base[0] * 0.6, base[1] * 0.6, base[2] * 0.6)
        n = (random.random() - 0.5) * 0.05
        return (base[0] + n, base[1] + n, base[2] + n)
    return f

def bark(x, y):
    n = (random.random() - 0.5) * 0.05
    return (0.24 + n, 0.16 + n, 0.09 + n) if x % 4 in (0, 1) and random.random() < 0.6 else (0.36 + n, 0.25 + n, 0.14 + n)

TX = {}
TX["grass"] = make_img("grass", 16, 16, speck((0.30, 0.58, 0.16), (0.40, 0.68, 0.20), 0.25, 0.06))
TX["dirt"] = make_img("dirt", 16, 16, speck((0.50, 0.35, 0.21), (0.38, 0.26, 0.14), 0.3, 0.05))
TX["path"] = make_img("path", 16, 16, speck((0.55, 0.45, 0.28), (0.45, 0.36, 0.22), 0.3, 0.05))
TX["stone"] = make_img("stone", 16, 16, speck((0.46, 0.46, 0.48), (0.36, 0.36, 0.38), 0.35, 0.06))
TX["cobble"] = make_img("cobble", 16, 16, cobble)
TX["sbrick"] = make_img("sbrick", 16, 16, bricks((0.50, 0.50, 0.53), (0.30, 0.30, 0.32)))
TX["oak"] = make_img("oak", 16, 16, planks((0.70, 0.50, 0.28)))
TX["spruce"] = make_img("spruce", 16, 16, planks((0.36, 0.22, 0.12)))
TX["log"] = make_img("log", 16, 16, bark)
TX["leaves"] = make_img("leaves", 16, 16, speck((0.16, 0.45, 0.10), (0.09, 0.30, 0.06), 0.4, 0.05))
TX["leaves2"] = make_img("leaves2", 16, 16, speck((0.22, 0.52, 0.12), (0.12, 0.36, 0.08), 0.4, 0.05))
TX["iron"] = make_img("iron", 16, 16, noisy((0.18, 0.18, 0.20), 0.05))
TX["gold"] = make_img("gold", 16, 16, speck((1.0, 0.78, 0.22), (1.0, 0.90, 0.45), 0.25, 0.05))
TX["dark"] = make_img("dark", 16, 16, noisy((0.05, 0.05, 0.07), 0.02))
TX["wool_r"] = make_img("wool_r", 16, 16, speck((0.70, 0.12, 0.10), (0.58, 0.08, 0.07), 0.2, 0.04))
# MILA: copper bob + side braid, royal-blue tunic dress, white collar, yellow clip/buttons, navy leggings, brown boots
TX["mskin"] = make_img("mskin", 16, 16, noisy((0.95, 0.76, 0.60), 0.02))
TX["mhair"] = make_img("mhair", 16, 16, lambda x, y: (0.78, 0.30, 0.08) if (x + 2 * y) % 5 else (0.62, 0.22, 0.05))
TX["mdress"] = make_img("mdress", 16, 16, noisy((0.12, 0.26, 0.78), 0.05))
TX["mleg"] = make_img("mleg", 16, 16, noisy((0.07, 0.08, 0.18), 0.03))
TX["mboot"] = make_img("mboot", 16, 16, noisy((0.36, 0.20, 0.10), 0.04))
# GROAN: mottled green skin, faded plum sweater with an orange patch, grey-brown ragged trousers
TX["gskin"] = make_img("gskin", 16, 16, speck((0.36, 0.62, 0.30), (0.28, 0.50, 0.22), 0.3, 0.05))
TX["gswt"] = make_img("gswt", 16, 16, lambda x, y: (0.30, 0.20, 0.36) if y % 3 else (0.24, 0.15, 0.29))
TX["gpant"] = make_img("gpant", 16, 16, noisy((0.30, 0.26, 0.22), 0.05))
TX["ghair"] = make_img("ghair", 16, 16, noisy((0.08, 0.20, 0.07), 0.03))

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

def mat_flat(name, col, emit=0.0, rough=0.6, metal=0.0, alpha=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Emission Color"].default_value = (*col, 1); b.inputs["Emission Strength"].default_value = emit
    if alpha < 1.0: b.inputs["Alpha"].default_value = alpha
    return m

def mat_emit(name, col, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N = m.node_tree.nodes; L = m.node_tree.links
    for n in list(N): N.remove(n)
    e = N.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*col, 1); e.inputs["Strength"].default_value = strength; e.name = "EM"
    o = N.new("ShaderNodeOutputMaterial"); L.new(e.outputs["Emission"], o.inputs["Surface"])
    return m

def mat_glass(name, col, strength, opacity, tint=(1, 1, 1)):
    """see-through glow: mix(tinted transparent, emission)"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N = m.node_tree.nodes; L = m.node_tree.links
    for n in list(N): N.remove(n)
    tr = N.new("ShaderNodeBsdfTransparent"); e = N.new("ShaderNodeEmission"); mx = N.new("ShaderNodeMixShader"); mx.name = "MIX"
    e.inputs["Color"].default_value = (*col, 1); e.inputs["Strength"].default_value = strength; e.name = "EM"
    mx.inputs["Fac"].default_value = opacity; tr.inputs["Color"].default_value = (*tint, 1)
    L.new(tr.outputs["BSDF"], mx.inputs[1]); L.new(e.outputs["Emission"], mx.inputs[2])
    o = N.new("ShaderNodeOutputMaterial"); L.new(mx.outputs["Shader"], o.inputs["Surface"])
    return m

def mat_smoke(name, col, opacity, emitcol=(0, 0, 0), emit=0.0):
    """shadow-creature cubes: near-black diffuse mixed with transparency (+ optional faint emission)"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N = m.node_tree.nodes; L = m.node_tree.links
    for n in list(N): N.remove(n)
    d = N.new("ShaderNodeBsdfDiffuse"); d.inputs["Color"].default_value = (*col, 1)
    e = N.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*emitcol, 1); e.inputs["Strength"].default_value = emit
    ad = N.new("ShaderNodeAddShader"); L.new(d.outputs["BSDF"], ad.inputs[0]); L.new(e.outputs["Emission"], ad.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent"); mx = N.new("ShaderNodeMixShader"); mx.name = "MIX"; mx.inputs["Fac"].default_value = opacity
    L.new(tr.outputs["BSDF"], mx.inputs[1]); L.new(ad.outputs["Shader"], mx.inputs[2])
    o = N.new("ShaderNodeOutputMaterial"); L.new(mx.outputs["Shader"], o.inputs["Surface"])
    return m

M = {k: mat_box(k, TX[k]) for k in ["grass", "dirt", "path", "stone", "cobble", "sbrick", "oak", "spruce", "log", "leaves", "leaves2", "dark",
                                    "wool_r", "mskin", "mhair", "mdress", "mleg", "mboot", "gskin", "gswt", "gpant", "ghair"]}
M["iron"] = mat_box("iron", TX["iron"], rough=0.45, metal=0.7)
M["gold"] = mat_box("goldb", TX["gold"], emit=0.08, rough=0.35, metal=0.7)
M["black"] = mat_flat("black", (0.02, 0.02, 0.02))
M["white"] = mat_flat("white", (0.92, 0.92, 0.90))
M["eyew"] = mat_flat("eyew", (0.95, 0.95, 0.93), emit=0.05, rough=0.4)
M["glint"] = mat_emit("glint", (1, 1, 1), 2.5)
M["miris"] = mat_flat("miris", (0.30, 0.14, 0.04), rough=0.3)
M["gpupil"] = mat_flat("gpupil", (0.03, 0.06, 0.03), rough=0.3)
M["mbrow"] = mat_flat("mbrow", (0.45, 0.14, 0.03))
M["gbrow"] = mat_flat("gbrow", (0.06, 0.16, 0.05))
M["mmouth"] = mat_flat("mmouth", (0.45, 0.10, 0.12))
M["gmouth"] = mat_flat("gmouth", (0.10, 0.08, 0.06))
M["tooth"] = mat_flat("tooth", (0.92, 0.90, 0.78))
M["blush"] = mat_flat("blush", (0.98, 0.52, 0.48))
M["collar"] = mat_flat("collar", (0.95, 0.95, 0.92))
M["yellow"] = mat_flat("yellow", (1.0, 0.80, 0.10), rough=0.5)
M["patch"] = mat_flat("patch", (0.85, 0.42, 0.08))
M["stitch"] = mat_flat("stitch", (0.15, 0.10, 0.06))
M["glass"] = mat_glass("glass", (0.6, 0.8, 1.0), 0.05, 0.08, tint=(0.85, 0.93, 1.0))
M["amberglass"] = mat_glass("amberglass", (1.0, 0.6, 0.2), 0.15, 0.15, tint=(1.0, 0.85, 0.6))
M["flame"] = mat_emit("flame", (1.0, 0.55, 0.10), 9.0)
M["flamecore"] = mat_emit("flamecore", (1.0, 0.85, 0.45), 14.0)
M["ember"] = mat_emit("ember", (1.0, 0.45, 0.08), 6.0)
M["crystal"] = mat_emit("crystal", (0.25, 0.85, 1.0), 1.6)        # r1-r3: 3.5 / 6.0 bloomed into a white blob
M["crystalc"] = mat_emit("crystalc", (0.45, 0.95, 1.0), 2.4)
M["sockglow"] = mat_emit("sockglow", (0.3, 0.8, 1.0), 0.6)
M["steel"] = mat_flat("steel", (0.72, 0.74, 0.78), rough=0.5, metal=0.45)
M["firefly"] = mat_emit("firefly", (0.85, 1.0, 0.45), 8.0)
M["mote"] = mat_emit("mote", (1.0, 0.85, 0.6), 3.0)
M["sheye"] = mat_emit("sheye", (1.0, 0.42, 0.04), 4.5)
M["smoke"] = mat_smoke("smoke", (0.004, 0.003, 0.006), 0.92)
M["smoke2"] = mat_smoke("smoke2", (0.01, 0.005, 0.015), 0.6, (0.10, 0.0, 0.16), 0.12)
M["star"] = mat_flat("star", (1.0, 0.75, 0.02), emit=0.9, rough=0.5)      # yellow (strong emission clipped to white in r1)
M["petal"] = mat_flat("petal", (0.92, 0.12, 0.10), emit=0.05)
M["stem"] = mat_flat("stem", (0.15, 0.50, 0.12))
M["blast"] = mat_emit("blast", (1.0, 1.0, 1.0), 30.0)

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
    if parent is None and tuple(rot) == (0, 0, 0) and loc[2] > -100 and name not in ("ground", "fog", "path", "floor", "rug"):
        AABB.append((name, tuple(loc[i] - size[i] / 2 for i in range(2)) + (loc[2] - sz / 2 + oz,), tuple(loc[i] + size[i] / 2 for i in range(2)) + (loc[2] + sz / 2 + oz,), ob))
    return ob
AABB = []

def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e)
    if parent: e.parent = parent
    e.location = loc; e.rotation_euler = rot
    return e

def light(name, kind, loc, energy, col, size=0.1):
    ld = bpy.data.lights.new(name, kind); ld.energy = energy; ld.color = col
    if kind != "SUN": ld.shadow_soft_size = size
    lo = bpy.data.objects.new(name, ld); sc.collection.objects.link(lo); lo.location = loc
    try: lo.visible_camera = False      # never a white disc in frame
    except Exception: pass
    return lo

def setmat(ob, mat):
    try: ob.data.materials[0] = mat
    except Exception: pass

def noshadow(objs):
    for o in objs:
        try: o.visible_shadow = False
        except Exception: pass

# ---------------- characters: blocky body + 3D face features (eyes, pupils, glints, lids, brows, mouth) ----------------
def face_parts(name, head, kind):
    fy = 4 * P + 0.004      # face front (head local, +y = front)
    if kind == "mila":
        ew, eh, ex, ez = 2.0 * P, 2.2 * P, 2.0 * P, 3.5 * P      # eye white width/height, centre x, bottom z
        pw, ph, pm = 1.1 * P, 1.6 * P, M["miris"]
        bw, bh, bz, bm = 2.4 * P, 0.55 * P, 6.35 * P, M["mbrow"]
        mw, mz, mm = 2.0 * P, 1.9 * P, M["mmouth"]; skin = M["mskin"]
    else:
        ew, eh, ex, ez = 2.7 * P, 3.0 * P, 2.0 * P, 3.0 * P      # GROAN: big eyes = reads kind
        pw, ph, pm = 1.5 * P, 2.1 * P, M["gpupil"]
        bw, bh, bz, bm = 3.0 * P, 0.85 * P, 6.75 * P, M["gbrow"]
        mw, mz, mm = 2.8 * P, 1.45 * P, M["gmouth"]; skin = M["gskin"]
    F = {"ew": ew, "eh": eh, "ex": ex, "ez": ez, "pw": pw, "ph": ph, "bz": bz, "mz": mz, "mw": mw, "eyes": [], "pup": [], "gl": [], "gl2": [],
         "lid": [], "brow": [], "kind": kind}
    for sx in (1, -1):
        F["eyes"].append(box(name + "_ew", (ew, 0.01, eh), (sx * ex, fy, ez + eh / 2), M["eyew"], head))
        F["pup"].append(box(name + "_pu", (pw, 0.012, ph), (sx * ex, fy + 0.003, ez + eh / 2), pm, head))
        F["gl"].append(box(name + "_gl", (0.45 * P, 0.012, 0.45 * P), (0, 0.002, 0), M["glint"], F["pup"][-1]))
        F["gl2"].append(box(name + "_gl2", (0.28 * P, 0.012, 0.28 * P), (0, 0.002, 0), M["glint"], F["pup"][-1]))
        F["lid"].append(box(name + "_lid", (ew + 0.2 * P, 0.016, eh + 0.1 * P), (sx * ex, fy + 0.006, ez + eh + 0.05 * P), skin, head, "top"))
        F["brow"].append(box(name + "_br", (bw, 0.03, bh), (sx * ex, fy + 0.01, bz), bm, head))
    F["mouth"] = box(name + "_mo", (mw, 0.012, 0.5 * P), (0, fy, mz), mm, head)
    F["mc"] = [box(name + "_mc", (0.6 * P, 0.012, 0.6 * P), (sx * mw / 2, fy, mz), mm, head) for sx in (1, -1)]
    F["teeth"] = [box(name + "_th", (0.6 * P, 0.014, 0.6 * P), (sx * 0.55 * P, fy + 0.001, mz), M["tooth"], head) for sx in (1, -1)]
    if kind == "mila":
        F["blush"] = [box(name + "_bl", (1.2 * P, 0.011, 0.6 * P), (sx * 2.9 * P, fy, 2.8 * P), M["blush"], head) for sx in (1, -1)]
    noshadow(F["eyes"] + F["pup"] + F["gl"] + F["gl2"] + F["teeth"])
    return F

def human(name, kind):
    """kind: mila | groan"""
    root = empty(name, (0, 0, -500))
    if kind == "mila": skin, shirt, pants, shoe, sleeve = M["mskin"], M["mdress"], M["mleg"], M["mboot"], M["mdress"]
    else: skin, shirt, pants, shoe, sleeve = M["gskin"], M["gswt"], M["gpant"], M["gskin"], M["gswt"]
    pt = {"root": root, "name": name, "kind": kind, "scale": 1.0}
    hip = empty(name + "_hip", (0, 0, 12 * P), parent=root); pt["hip"] = hip
    for side, sx in (("L", 2), ("R", -2)):
        pt["leg" + side] = box(name + "_leg" + side, (4 * P, 4 * P, 12 * P), (sx * P, 0, 12 * P), pants, root, "top")
        if kind == "mila": box(name + "_boot" + side, (4.2 * P, 4.5 * P, 3.4 * P), (0, 0.2 * P, -10.4 * P), shoe, pt["leg" + side])
        else:
            box(name + "_foot" + side, (4.05 * P, 4.3 * P, 2.6 * P), (0, 0.15 * P, -10.8 * P), skin, pt["leg" + side])
            for k in range(2): box(name + "_rag", (1.6 * P, 4.15 * P, 1.2 * P), ((k * 2 - 1) * 1.0 * P, 0, -9.0 * P - k * 0.5 * P), pants, pt["leg" + side])
    body = box(name + "_body", (8 * P, 4 * P, 12 * P), (0, 0, 6 * P), shirt, hip); pt["body"] = body
    for side, sx in (("L", 6), ("R", -6)):
        arm = box(name + "_arm" + side, (4 * P, 4 * P, 12 * P), (sx * P, 0, 12 * P), sleeve, hip, "top")
        box(name + "_hand" + side, (4.02 * P, 4.02 * P, 3.5 * P if kind == "mila" else 5 * P), (0, 0, (-10.25 if kind == "mila" else -9.5) * P), skin, arm)
        pt["arm" + side] = arm
        pt["hold" + side] = empty(name + "_hold" + side, (0, 1.2 * P, -12.5 * P), parent=arm)
    head = box(name + "_head", (8 * P, 8 * P, 8 * P), (0, 0, 12 * P), skin, hip, "bot"); pt["head"] = head
    if kind == "mila":
        Hm = M["mhair"]
        box(name + "_hairTop", (8.6 * P, 8.6 * P, 1.5 * P), (0, -0.1 * P, 8.5 * P), Hm, head)
        box(name + "_hairBack", (8.6 * P, 1.2 * P, 7.0 * P), (0, -4.4 * P, 4.6 * P), Hm, head)
        for sx in (4.4, -4.4): box(name + "_hairSide", (1.0 * P, 8.4 * P, 5.6 * P), (sx * P, -0.2 * P, 5.0 * P), Hm, head)
        box(name + "_bangL", (4.4 * P, 0.8 * P, 1.6 * P), (1.9 * P, 4.3 * P, 7.4 * P), Hm, head, rot=(0, R(-8), 0))
        box(name + "_bangR", (3.0 * P, 0.8 * P, 1.2 * P), (-2.6 * P, 4.3 * P, 7.6 * P), Hm, head, rot=(0, R(10), 0))
        box(name + "_clip", (1.6 * P, 1.0 * P, 0.8 * P), (2.4 * P, 4.6 * P, 7.0 * P), M["yellow"], head)
        br = empty(name + "_braid", (-4.7 * P, 1.0 * P, 2.4 * P), parent=head); pt["braid"] = br
        for k in range(3): box(name + "_bk", (2.0 * P, 2.0 * P, 2.0 * P), (0, 0, -k * 1.9 * P), Hm, br, rot=(0, 0, R(45 * (k % 2))))
        box(name + "_btie", (2.3 * P, 2.3 * P, 0.7 * P), (0, 0, -4.9 * P), M["yellow"], br)
        box(name + "_btip", (1.4 * P, 1.4 * P, 1.6 * P), (0, 0, -6.0 * P), Hm, br)
        box(name + "_collar", (8.3 * P, 4.3 * P, 1.4 * P), (0, 0, 5.4 * P), M["collar"], body)
        for z in (2.2, -0.6): box(name + "_btn", (0.9 * P, 0.4 * P, 0.9 * P), (0, 2.1 * P, z * P), M["yellow"], body)
        sk = box(name + "_skirt", (9.2 * P, 5.2 * P, 3.6 * P), (0, 0, -5.0 * P), shirt, body); pt["skirt"] = sk
        for sx in (6, -6): box(name + "_cuff", (4.2 * P, 4.2 * P, 1.0 * P), (0, 0, -8.0 * P), M["collar"], pt["arm" + ("L" if sx > 0 else "R")])
    else:
        Hm = M["ghair"]
        for k, (sx, sy, rz) in enumerate(((-1.5, 0.5, 15), (0.8, 1.5, -10), (2.0, -1.0, 25))):
            box(name + "_tuft%d" % k, (2.0 * P, 2.0 * P, 1.6 * P + k * 0.3 * P), (sx * P, sy * P, 8.6 * P), Hm, head, rot=(0, R(rz * 0.5), R(rz)))
        box(name + "_stitchpatch", (2.6 * P, 0.4 * P, 2.0 * P), (-2.6 * P, 4.1 * P, 7.0 * P), M["gpant"], head)
        for k in range(2): box(name + "_st", (2.8 * P, 0.5 * P, 0.35 * P), (-2.6 * P, 4.2 * P, 7.0 * P), M["stitch"], head, rot=(0, R(35 if k else -35), 0))
        box(name + "_patch", (3.0 * P, 0.4 * P, 3.0 * P), (1.8 * P, 2.05 * P, 1.5 * P), M["patch"], body)
        for k in range(4): box(name + "_hem", (2.0 * P, 4.2 * P, 1.0 * P), ((-3 + 2 * k) * P, 0, (-6.3 - 0.5 * (k % 2)) * P), shirt, body)
        for sx in (6, -6):
            a = pt["arm" + ("L" if sx > 0 else "R")]
            box(name + "_slvrag", (4.15 * P, 4.15 * P, 1.0 * P), (0, 0, -7.0 * P), shirt, a)
    pt["F"] = face_parts(name, head, kind)
    pt["seed"] = 31 if kind == "groan" else 57
    return pt

# ---------------- world, rigs, shots ----------------
def run(fn): exec(open(os.path.join(HERE, fn)).read(), globals())
_n0 = len(bpy.data.objects)
run("vx_knock_mc_tex.py")
run("vx_knock_mc_world.py")
run("vx_knock_world.py")
run("vx_knock_shots.py")
run("vx_knock_mc_post.py")

# ---------------- render settings ----------------
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = SAMP
sc.cycles.use_denoising = True
try: sc.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception: pass
sc.cycles.max_bounces = int(os.environ.get("BOUNCES", "4"))
sc.cycles.transparent_max_bounces = 16
sc.cycles.volume_step_rate = float(os.environ.get("VSTEP", "4"))
sc.cycles.volume_max_steps = 256
sc.cycles.use_adaptive_sampling = True
sc.cycles.blur_glossy = 1.0
sc.cycles.sample_clamp_indirect = 8.0
sc.render.use_persistent_data = False
sc.render.resolution_x = RX; sc.render.resolution_y = RY; sc.render.resolution_percentage = 100
sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = NFRAMES
sc.render.use_motion_blur = True
try: sc.render.motion_blur_shutter = 0.5
except Exception: pass
sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = "AgX - Punchy"
except Exception: sc.view_settings.look = "AgX - Medium High Contrast"

# ---------------- fake fog for the "lite" profile: mist pass -> 1 - exp(-density * distance) -> mix toward a flat fog colour ----------------
MIST = {"on": False}
def mist_setup():
    vl = bpy.context.view_layer; vl.use_pass_mist = True
    ms = sc.world.mist_settings; ms.start = 0.0; ms.depth = 80.0; ms.falloff = "LINEAR"
    sc.use_nodes = True; nt = sc.node_tree; N = nt.nodes; L = nt.links
    for n in list(N): N.remove(n)
    rl = N.new("CompositorNodeRLayers"); comp = N.new("CompositorNodeComposite")
    m1 = N.new("CompositorNodeMath"); m1.operation = "MULTIPLY"; m1.name = "MDENS"
    m2 = N.new("CompositorNodeMath"); m2.operation = "EXPONENT"
    m3 = N.new("CompositorNodeMath"); m3.operation = "SUBTRACT"; m3.inputs[0].default_value = 1.0; m3.use_clamp = True
    mix = N.new("CompositorNodeMixRGB"); mix.blend_type = "MIX"; mix.name = "MMIX"
    L.new(rl.outputs["Mist"], m1.inputs[0]); L.new(m1.outputs[0], m2.inputs[0]); L.new(m2.outputs[0], m3.inputs[1])
    bl = N.new("CompositorNodeBlur"); bl.filter_type = "GAUSS"; bl.size_x = 3; bl.size_y = 3     # the raw mist pass is grainy through glass/DOF
    L.new(m3.outputs[0], bl.inputs[0]); L.new(bl.outputs[0], mix.inputs[0])
    L.new(rl.outputs["Image"], mix.inputs[1]); L.new(mix.outputs[0], comp.inputs["Image"])
    return nt
MIST_NT = None
def mist_apply(f):
    global MIST_NT
    on = MIST["on"] and not (PROF == "auto" and (shot_of(src_frame(f))[0] + 1) in FOG_VOL_SHOTS)
    if not on:
        FOG.hide_render = FOG.hide_render
        sc.use_nodes = False; return
    if MIST_NT is None: MIST_NT = mist_setup()
    sc.use_nodes = True
    col = FOGS.inputs["Color"].default_value; d = FOGS.inputs["Density"].default_value
    hz = SKY.color_ramp.elements[1].color; st = BG.inputs["Strength"].default_value
    lum = (0.2126 * hz[0] + 0.7152 * hz[1] + 0.0722 * hz[2]) * st * 0.7 + 0.02 * sun.data.energy * math.sin(max(0.05, math.radians(90) - sun.rotation_euler[0]))
    MIST_NT.nodes["MDENS"].inputs[1].default_value = -d * 80.0 * MIST.get("k", 1.0)
    MIST_NT.nodes["MMIX"].inputs[2].default_value = (col[0] * lum, col[1] * lum, col[2] * lum, 1)
    FOG.hide_render = True

# ---------------- motion blur: key every moving object at f-0.25, f+0.25, f (procedural poses -> fcurves Cycles can sample) ----------------
def set_profile(name):
    """old / fog / fast / fast2 / lite (see header)"""
    global PROF
    PROF = name
    sc.cycles.samples = 16 if name in ("old", "fog") else (min(SAMP, 4) if name == "preview" else min(SAMP, 12))
    fog_nodes(homog=(name != "old"))
    lean = name in ("fast2", "lite", "auto", "preview")
    for m in bpy.data.materials:
        try: m.cycles.emission_sampling = "NONE" if lean else "AUTO"
        except Exception: pass
    sc.cycles.max_bounces = (2 if name == "preview" else 3) if lean else int(os.environ.get("BOUNCES", "4"))
    sc.cycles.transparent_max_bounces = 8 if lean else 16
    MIST["on"] = name in ("lite", "auto", "preview")
    try: sc.cycles.denoising_quality = "HIGH" if name in ("old", "fog") else "BALANCED"
    except Exception: pass

def mblur_on(f):
    if MBLUR_ENV in ("0", "1"): return MBLUR_ENV == "1"
    if PROF == "preview": return False
    if PROF in ("old", "fog"): return True
    return (shot_of(f)[0] + 1) in MB_SHOTS or whip_amt(f) != 0.0

def cull_torches():
    if PROF in ("old", "fog"): return
    c = CAMSTATE.get("c", (0, 0, 0))
    for td in TORCHES:
        p = tuple(td["e"].location)
        if p[2] > -100 and math.dist(c, p) > 16.0: td["L"].data.energy = 0

def bake_motion(f):
    for o in DYN:
        try: o.animation_data_clear()
        except Exception: pass
    mb = mblur_on(f); sc.render.use_motion_blur = mb
    if not mb: apply(f); cull_torches(); mist_apply(f); return
    for sub in (f - 0.25, f + 0.25, f):
        apply(sub)
        for o in DYN:
            o.keyframe_insert("location", frame=sub); o.keyframe_insert("rotation_euler", frame=sub); o.keyframe_insert("scale", frame=sub)
    cull_torches(); mist_apply(f)

# ---------------- post pass (numpy on the saved PNG): grade, vignette, peephole lens, flash ----------------
import numpy as np
TITLE = None
def post(path, f):
    g = GRADE.get("g")
    if not g: return
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)
    rgb = a[..., :3]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx - w / 2) / (w / 2); ny = (yy - h / 2) / (h / 2)
    if g.get("peep"):
        # barrel warp + circular brass ring + black outside: the door peephole
        cx, cy = 0.5 + g.get("peep_dx", 0.0), 0.5
        X = (xx - cx * w) / (h / 2); Y = (yy - cy * h) / (h / 2)
        r = np.sqrt(X * X + Y * Y); k = 0.38
        s = 1.0 / (1.0 + k * r * r) * 0.92
        sx = np.clip((cx * w + X * s * h / 2).astype(np.int32), 0, w - 1); sy = np.clip((cy * h + Y * s * h / 2).astype(np.int32), 0, h - 1)
        rgb = rgb[sy, sx]
        ring = np.clip((r - 0.86) / 0.04, 0, 1); edge = np.clip(1 - np.abs(r - 0.90) / 0.03, 0, 1)
        rgb = rgb * (1 - 0.35 * np.clip((r - 0.6) / 0.3, 0, 1))[..., None]
        rgb = rgb * (1 - ring)[..., None] + (edge[..., None] * np.array([0.30, 0.20, 0.06]) * 0.6)
    lift = np.array(g.get("lift", (0, 0, 0)), np.float32); gain = np.array(g.get("gain", (1, 1, 1)), np.float32)
    lum = (rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722)[..., None]
    sat = g.get("sat", 1.0)
    rgb = lum + (rgb - lum) * sat
    # split tone: shadows toward `lift`, highlights scaled by `gain`
    rgb = rgb * gain + lift * (1 - np.clip(lum * 2.0, 0, 1))
    v = g.get("vig", 0.25)
    if v: rgb = rgb * (1 - v * np.clip((nx * nx * 0.8 + ny * ny) - 0.25, 0, 1.5))[..., None]
    if g.get("glow"):
        gx, gy, gr, gs = g["glow"]          # screen-space white bloom around a hot source (x, y 0..1 from top-left)
        d2 = ((xx - gx * w) ** 2 + (yy - gy * h) ** 2) / (gr * h) ** 2
        rgb = rgb + gs * np.exp(-d2)[..., None] * np.array(g.get("glowcol", (1.0, 1.0, 1.0)), np.float32)
    if g.get("contrast"):
        c = g["contrast"]; piv = g.get("pivot", 0.4); rgb = np.clip(rgb, 0, None); rgb = piv * (rgb / piv) ** c
    if g.get("white", 0) > 0: k = g["white"]; rgb = rgb * (1 - k) + k
    if g.get("vhs"):
        v = g["vhs"]; fr_ = g.get("vhs_f", f); rr_ = np.random.default_rng(int(fr_))
        sh_ = max(1, int(6 * v * w / 1280))
        rgb = np.stack([np.roll(rgb[..., 0], sh_, 1), rgb[..., 1], np.roll(rgb[..., 2], -sh_, 1)], -1)     # chroma split
        band = (yy / h + fr_ * 0.037) % 1.0
        for b0 in (0.18, 0.71):                                                                          # rolling tracking bars
            m_ = np.clip(1 - np.abs(band - b0) / 0.025, 0, 1)[..., None]
            rgb = np.roll(rgb, int(18 * v * w / 1280), 1) * m_ + rgb * (1 - m_) + 0.25 * v * m_
        rgb = rgb * (1 - 0.18 * v * (yy.astype(np.int32) % 4 < 2))[..., None]                            # scanlines
        rgb = rgb + v * 0.08 * rr_.standard_normal((h, w))[..., None]
        lum2 = (rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722)[..., None]
        rgb = lum2 + (rgb - lum2) * (1 - 0.35 * v)
    if g.get("tint"):
        tc, tk = g["tint"]; rgb = rgb * (1 - tk) + rgb * np.array(tc, np.float32) * tk
    if g.get("fade", 0) > 0: rgb = rgb * (1 - g["fade"])
    if g.get("title", 0) > 0:
        global TITLE
        if TITLE is None:
            ti = bpy.data.images.load(os.path.join(HERE, "knock_title.png")); tw, th = ti.size
            ta = np.empty(tw * th * 4, np.float32); ti.pixels.foreach_get(ta); TITLE = ta.reshape(th, tw, 4)
        ty = (np.arange(h) * TITLE.shape[0] // h); tx = (np.arange(w) * TITLE.shape[1] // w)
        T_ = TITLE[ty][:, tx]; al = T_[..., 3:4] * g["title"]
        rgb = rgb * (1 - al) + T_[..., :3] * al

    a[..., :3] = np.clip(rgb, 0, 1); a[..., 3] = 1.0
    im.pixels.foreach_set(a.ravel()); im.filepath_raw = path; im.file_format = "PNG"; im.save()
    bpy.data.images.remove(im)

# ---------------- framing debug (offline with mockbpy): where eyes / head tops land on screen ----------------
def proj_pt(p):
    c, t = CAMSTATE["c"], CAMSTATE["t"]
    fw = [t[i] - c[i] for i in range(3)]; n = math.sqrt(sum(v * v for v in fw)); fw = [v / n for v in fw]
    rt = [fw[1], -fw[0], 0.0]; n = math.hypot(rt[0], rt[1]) or 1; rt = [v / n for v in rt]
    up = [rt[1] * fw[2] - rt[2] * fw[1], rt[2] * fw[0] - rt[0] * fw[2], rt[0] * fw[1] - rt[1] * fw[0]]
    roll = R(CAMSTATE.get("roll", 0.0))
    r = [p[i] - c[i] for i in range(3)]; z = sum(r[i] * fw[i] for i in range(3))
    if z <= 0: return None
    x = sum(r[i] * rt[i] for i in range(3)) / z * cd_lens() / 18.0
    y = sum(r[i] * up[i] for i in range(3)) / z * cd_lens() / 18.0 * 16 / 9
    x, y = x * math.cos(roll) + y * math.sin(roll) * 9 / 16, -x * math.sin(roll) * 16 / 9 + y * math.cos(roll)
    return (round(0.5 + x / 2, 2), round(0.5 - y / 2, 2))

def seg_hits(a, b):
    """names of static boxes the segment a->b passes through (offline occlusion check; ignores per-shot hide flags)"""
    hits = []
    for nm, lo, hi, ob in AABB:
        t0, t1 = 0.02, 0.97
        for i in range(3):
            d = b[i] - a[i]
            if abs(d) < 1e-9:
                if a[i] < lo[i] or a[i] > hi[i]: t0 = 2; break
                continue
            u0, u1 = (lo[i] - a[i]) / d, (hi[i] - a[i]) / d
            if u0 > u1: u0, u1 = u1, u0
            t0, t1 = max(t0, u0), min(t1, u1)
            if t0 > t1: break
        if t0 <= t1: hits.append(nm)
    return sorted(set(hits))

def proj_report(f):
    out = []
    for ch in CHARS:
        if ch.get("on"):
            e1 = fk(ch, (0, 4 * P, 4.6 * P)); e0 = fk(ch, (0, 0, 4.6 * P)); nv = [e1[i] - e0[i] for i in range(3)]; cv = [CAMSTATE["c"][i] - e1[i] for i in range(3)]
            fa = math.degrees(math.acos(max(-1, min(1, sum(nv[i] * cv[i] for i in range(3)) / (math.sqrt(sum(v * v for v in nv)) * math.sqrt(sum(v * v for v in cv)) + 1e-9)))))
            out.append("%s eyes%s top%s fa=%d" % (ch["name"], proj_pt(e1), proj_pt(fk(ch, (0, 0, 8.6 * P))), fa))
    for nm, p in PROJ_EXTRA.items(): out.append("%s%s" % (nm, proj_pt(p)))
    print("PROJ %d %s focus=%.2f" % (f, " | ".join(out), CAMSTATE.get("focus", 0)), flush=True)
    occ = []
    for ch in CHARS:
        if ch.get("on"): occ.append("%s-eyes:%s" % (ch["name"], ",".join(seg_hits(CAMSTATE["c"], fk(ch, (0, 4.5 * P, 4.6 * P)))) or "clear"))
    for nm, p in PROJ_EXTRA.items(): occ.append("%s:%s" % (nm, ",".join(seg_hits(CAMSTATE["c"], p)) or "clear"))
    print("OCC  %d %s" % (f, " | ".join(occ)), flush=True)

# ---------------- render loop ----------------
FR = os.environ.get("FRAMES", "")
frames = [int(v) for v in FR.split(",") if v.strip()] if FR else list(range(int(os.environ.get("START", "1")), int(os.environ.get("END", "1")) + 1))
os.makedirs(OUT, exist_ok=True)
DYN = [o for o in bpy.data.objects if o.get("dyn")] if not os.environ.get("NORENDER") else []
print("DYN objects", len(DYN), "total", len(bpy.data.objects), flush=True)
BENCH = [p for p in os.environ.get("BENCH", "").split(",") if p]
for fi, f in enumerate(frames):
    if os.environ.get("NORENDER"):
        sc.frame_set(f); apply(f)
        if os.environ.get("PROJ"): proj_report(f)
        continue
    profs = BENCH or [PROFILE]
    if BENCH and fi % 2: profs = profs[::-1]      # alternate the order so no profile always gets the cold first render
    for pr in profs:
      try:
        t0 = time.time()
        set_profile(pr)
        sc.frame_set(f)
        bake_motion(f)
        sc.frame_set(f)
        t1 = time.time()
        pth = os.path.join(OUT, ("%04d_%s.png" % (f, pr)) if BENCH else ("%04d.png" % f))
        sc.render.filepath = pth
        bpy.ops.render.render(write_still=True)
        t2 = time.time()
        post(pth, f); mc_bloom(pth)
        t3 = time.time()
        print("FRAME %d SHOT %d PROFILE %s MB %d RENDER_SECONDS %.1f (setup %.1f render %.1f post %.1f)" % (
            f, shot_of(f)[0] + 1, pr, int(sc.render.use_motion_blur), t3 - t0, t1 - t0, t2 - t1, t3 - t2), flush=True)
      except Exception as ex:
        import traceback; traceback.print_exc(); print("Error: profile %s frame %d failed: %s" % (pr, f, ex), flush=True)
        if not BENCH: raise
