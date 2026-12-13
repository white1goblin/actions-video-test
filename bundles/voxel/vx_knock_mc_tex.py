# "Knock Knock" Minecraft look (mc1): our own 16x16 pixel-art textures in an MC-like palette (no Mojang files), block-grid aligned
# mapping, UV-mapped pixel skins for the characters (exact player geometry: 8x8x8 head, 8x12x4 body, 4x12x4 limbs, 0.5 px hat layer),
# flat pixel faces. exec'd by vx_knock.py after the base materials and before vx_knock_world.py (shared globals).
import numpy as np

def hx(s, a=1.0):
    s = s.lstrip("#"); return (int(s[0:2], 16) / 255.0, int(s[2:4], 16) / 255.0, int(s[4:6], 16) / 255.0, a)

def put_img(im, arr):
    """arr: (h, w, 4) float, row 0 = TOP of the picture"""
    h, w = arr.shape[:2]
    if tuple(im.size) != (w, h): im.scale(w, h)
    flat = np.ascontiguousarray(arr[::-1]).ravel().astype(np.float32)
    try: im.pixels.foreach_set(flat)
    except AttributeError: im.pixels = flat.tolist()
    im.pack()

def new_img(name, w, h, alpha=True):
    return bpy.data.images.new(name, w, h, alpha=alpha)

def grid(w, h, fn, seed):
    rr = random.Random(seed); a = np.zeros((h, w, 4), np.float32)
    for y in range(h):
        for x in range(w): a[y, x] = fn(x, y, rr)
    return a

def pick(rr, pal, wts=None):
    return pal[rr.choices(range(len(pal)), wts)[0]] if wts else pal[rr.randrange(len(pal))]

# ---------- block textures (sRGB values, y = 0 is the top row) ----------
G_TOP = [hx("7cbd52"), hx("6aa846"), hx("8fcd5e"), hx("5d9a3e"), hx("74b44c")]
DIRT = [hx("866043"), hx("79553a"), hx("96704f"), hx("6c4b31"), hx("8e6a4a")]
def tex_grass_top(x, y, rr): return pick(rr, G_TOP, [5, 3, 2, 1.5, 4])
def tex_dirt(x, y, rr):
    c = pick(rr, DIRT, [5, 3, 2, 1, 3])
    return hx("6f6f6f") if rr.random() < 0.03 else c
def tex_grass_side_f(cols):
    def f(x, y, rr):
        d = cols[x]
        if y < d: return pick(rr, G_TOP, [5, 3, 2, 1.5, 4])
        return tex_dirt(x, y, rr)
    return f
_r = random.Random(4); GS_COLS = [_r.choice((2, 3, 3, 3, 4, 4, 5)) for _ in range(16)]
def tex_path(x, y, rr): return pick(rr, [hx("947a43"), hx("8a703c"), hx("a08850"), hx("7d6535")], [4, 3, 2, 1])
def tex_stone(x, y, rr): return pick(rr, [hx("7f7f7f"), hx("747474"), hx("8b8b8b"), hx("6a6a6a")], [5, 3, 2, 1])
def mk_cobble(seed=9):
    rr = random.Random(seed)
    seeds = [(rr.uniform(0, 16), rr.uniform(0, 16), rr.choice([hx("8a8a8a"), hx("7a7a7a"), hx("9c9c9c"), hx("6e6e6e")])) for _ in range(11)]
    lab = np.zeros((16, 16), int)
    for y in range(16):
        for x in range(16):
            best = None
            for i, (sx, sy, _) in enumerate(seeds):
                for ox in (-16, 0, 16):
                    for oy in (-16, 0, 16):
                        d = abs(x - sx - ox) + abs(y - sy - oy) * 1.2
                        if best is None or d < best[0]: best = (d, i)
            lab[y, x] = best[1]
    a = np.zeros((16, 16, 4), np.float32)
    for y in range(16):
        for x in range(16):
            i = lab[y, x]; edge = lab[y, (x + 1) % 16] != i or lab[(y + 1) % 16, x] != i
            hl = lab[y, (x - 1) % 16] != i or lab[(y - 1) % 16, x] != i
            c = seeds[i][2]
            if edge: c = hx("4c4c4c")
            elif hl: c = tuple(min(1, v * 1.18) for v in c[:3]) + (1,)
            a[y, x] = c
    return a
def planks_f(base, dark, light, seam):
    def f(x, y, rr):
        b = y // 4; off = (0, 8, 4, 12)[b]
        if y % 4 == 3: return seam
        if (x + off) % 16 == 0: return seam
        return pick(rr, [base, dark, light], [6, 2, 2])
    return f
def bark_f(cols):
    def f(x, y, rr):
        c = cols[(x + (1 if rr.random() < 0.15 else 0)) % len(cols)]
        return c if rr.random() > 0.08 else tuple(v * 0.85 for v in c[:3]) + (1,)
    return f
OAKBARK = [hx("6b5532"), hx("5a4526"), hx("6b5532"), hx("7a6139"), hx("4d3a20"), hx("6b5532"), hx("5a4526"), hx("7a6139")] * 2
def logtop(x, y, rr):
    r = max(abs(x - 7.5), abs(y - 7.5))
    if r > 6.6: return pick(rr, [hx("6b5532"), hx("5a4526")])
    ring = int(r) % 2
    return hx("b8945f") if ring else hx("a07e4b")
def leaves_f(pal, hole=0.24):
    def f(x, y, rr):
        if rr.random() < hole: return (0, 0, 0, 0)
        return pick(rr, pal, [4, 3, 2, 1])
    return f
LEAF1 = [hx("4a9a2c"), hx("3b8424"), hx("5bab36"), hx("2e6b1b")]
LEAF2 = [hx("5aa832"), hx("4a9428"), hx("6cba40"), hx("3a7a20")]
def tex_iron(x, y, rr):
    if x in (0, 15) or y in (0, 15): return hx("252525")
    return pick(rr, [hx("3d3d3d"), hx("333333"), hx("4a4a4a")], [4, 3, 1])
def tex_gold(x, y, rr):
    if x == 0 or y == 0: return hx("fff59a")
    if x == 15 or y == 15: return hx("c99a1e")
    return pick(rr, [hx("f5d84b"), hx("e8c33a"), hx("fbe772")], [4, 3, 2])
def tex_sbrick(x, y, rr):
    if y % 8 == 7 or (x + (8 if (y // 8) % 2 else 0)) % 16 == 15: return hx("595959")
    if y % 8 == 0 or (x + (8 if (y // 8) % 2 else 0)) % 16 == 0: return hx("8f8f8f")
    return pick(rr, [hx("7b7b7b"), hx("757575"), hx("838383")])
def tex_wool(base, dk):
    def f(x, y, rr):
        return dk if (x * 3 + y * 5 + rr.randrange(3)) % 7 == 0 else (base if rr.random() > 0.2 else tuple(v * 1.07 for v in base[:3]) + (1,))
    return f
def tex_dark(x, y, rr): return pick(rr, [hx("141218"), hx("0e0c12"), hx("1c1822")])
def tex_glass(x, y, rr):
    if x in (0, 15) or y in (0, 15): return hx("e2eef0")
    if (x, y) in ((2, 3), (3, 2), (4, 1), (2, 12), (3, 11), (11, 4), (12, 3), (10, 5)): return hx("ffffff", 0.85)
    return (0.8, 0.9, 1.0, 0.0)
def tex_chest(x, y, rr):
    if x in (0, 15) or y in (0, 15): return hx("3b2710")
    if y in (5, 6): return hx("3b2710") if y == 6 else hx("6e4a1c")
    return pick(rr, [hx("a0702e"), hx("8c5f22"), hx("b07c36")], [4, 2, 1])
def door_f(base, dark, light, frame, win):
    def f(x, y, rr):           # 16 x 32: frame, two window panes on top, plank panels below
        if x in (0, 15) or y in (0, 31): return frame
        if 3 <= y <= 11 and (2 <= x <= 6 or 9 <= x <= 13): return win if not (x in (2, 9) or y == 3) else hx("2a3a44")
        if y in (14, 22) or x in (7, 8): return dark
        return pick(rr, [base, light, dark], [6, 2, 1])
    return f
def tex_craft_top(x, y, rr):
    if x in (0, 15) or y in (0, 15): return hx("6b4a22")
    if x in (5, 10) or y in (5, 10): return hx("4a3214")
    return pick(rr, [hx("b8945f"), hx("a07e4b")])
def tex_flame(x, y, rr):
    return pick(rr, [hx("ffd84a"), hx("ffb020"), hx("fff0a0"), hx("ff8c10")], [3, 3, 2, 1])

# overwrite the base images in place (materials keep their nodes)
for k, fn, seed in (("grass", tex_grass_top, 1), ("dirt", tex_dirt, 2), ("path", tex_path, 3), ("stone", tex_stone, 4),
                    ("oak", planks_f(hx("b8945f"), hx("a07e4b"), hx("c6a46a"), hx("7a5f35")), 5),
                    ("spruce", planks_f(hx("735531"), hx("654a2b"), hx("7e5e38"), hx("4a3519")), 6),
                    ("log", bark_f(OAKBARK), 7), ("iron", tex_iron, 10), ("gold", tex_gold, 11), ("sbrick", tex_sbrick, 12),
                    ("dark", tex_dark, 13), ("wool_r", tex_wool(hx("a12722"), hx("7e1c18")), 14)):
    put_img(TX[k], grid(16, 16, fn, seed))
put_img(TX["cobble"], mk_cobble())
TX["leaves"] = new_img("leavesA", 16, 16); put_img(TX["leaves"], grid(16, 16, leaves_f(LEAF1), 15))
TX["leaves2"] = new_img("leavesB", 16, 16); put_img(TX["leaves2"], grid(16, 16, leaves_f(LEAF2, 0.18), 16))
TX["grass_side"] = new_img("grass_side", 16, 16); put_img(TX["grass_side"], grid(16, 16, tex_grass_side_f(GS_COLS), 17))
TX["logtop"] = new_img("logtop", 16, 16); put_img(TX["logtop"], grid(16, 16, logtop, 18))
TX["glass"] = new_img("glasspx", 16, 16); put_img(TX["glass"], grid(16, 16, tex_glass, 19))
TX["chest"] = new_img("chestpx", 16, 16); put_img(TX["chest"], grid(16, 16, tex_chest, 20))
TX["sdoor"] = new_img("sdoor", 16, 32); put_img(TX["sdoor"], grid(16, 32, door_f(hx("735531"), hx("4a3519"), hx("7e5e38"), hx("3e2c14"), hx("8fb2c0")), 21))
TX["odoor"] = new_img("odoor", 16, 32); put_img(TX["odoor"], grid(16, 32, door_f(hx("b8945f"), hx("7a5f35"), hx("c6a46a"), hx("6b4f28"), hx("b8d4e0")), 22))
TX["craft"] = new_img("craft", 16, 16); put_img(TX["craft"], grid(16, 16, tex_craft_top, 23))
TX["flame"] = new_img("flamepx", 4, 4); put_img(TX["flame"], grid(4, 4, tex_flame, 24))

# every textured block material: pixel grid aligned to the block grid (object coords + 0.5), Closest filtering
for m in bpy.data.materials:
    if m.use_nodes and "MAP" in m.node_tree.nodes:
        m.node_tree.nodes["MAP"].inputs["Location"].default_value = (0.5, 0.5, 0.5)
        for n in m.node_tree.nodes:
            if n.type == "TEX_IMAGE": n.interpolation = "Closest"

def _img_node(N, img, vec):
    t = N.new("ShaderNodeTexImage"); t.image = img; t.interpolation = "Closest"; t.projection = "BOX"; t.extension = "REPEAT"
    return t

def mat_px(name, img, alpha=False, rough=0.95, coords="Object", loc=(0.5, 0.5, 0.5), scale=(1, 1, 1), emit=0.0, top=None):
    """pixel material; coords Object/World(=Position); `top`: a second image for up-facing faces (grass, log ends)"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    N = m.node_tree.nodes; L = m.node_tree.links
    b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = rough
    try: b.inputs["Specular IOR Level"].default_value = 0.2
    except Exception: pass
    mp = N.new("ShaderNodeMapping"); mp.name = "MAP"; mp.inputs["Location"].default_value = loc; mp.inputs["Scale"].default_value = scale
    if coords == "World":
        g = N.new("ShaderNodeNewGeometry"); L.new(g.outputs["Position"], mp.inputs["Vector"])
    else:
        tc = N.new("ShaderNodeTexCoord"); L.new(tc.outputs["Object"], mp.inputs["Vector"])
    t = _img_node(N, img, None); L.new(mp.outputs["Vector"], t.inputs["Vector"])
    col = t.outputs["Color"]; al = t.outputs["Alpha"]
    if top is not None:
        t2 = _img_node(N, top, None); L.new(mp.outputs["Vector"], t2.inputs["Vector"])
        g2 = N.new("ShaderNodeNewGeometry"); sep = N.new("ShaderNodeSeparateXYZ"); L.new(g2.outputs["Normal"], sep.inputs["Vector"])
        gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5; L.new(sep.outputs["Z"], gt.inputs[0])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; L.new(gt.outputs[0], mx.inputs["Factor"])
        L.new(t.outputs["Color"], mx.inputs[6]); L.new(t2.outputs["Color"], mx.inputs[7]); col = mx.outputs[2]
    L.new(col, b.inputs["Base Color"])
    if alpha: L.new(al, b.inputs["Alpha"])
    if emit:
        L.new(col, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = emit
    return m

M["grassblk"] = mat_px("grassblk", TX["grass_side"], coords="World", loc=(0.5, 0.5, 0.0), top=TX["grass"])
M["dirtw"] = mat_px("dirtw", TX["dirt"], coords="World", loc=(0.5, 0.5, 0.0))
M["stonew"] = mat_px("stonew", TX["stone"], coords="World", loc=(0.5, 0.5, 0.0))
M["pathw"] = mat_px("pathw", TX["path"], coords="World", loc=(0.5, 0.5, 0.0))
M["leaves"] = mat_px("leavesA", TX["leaves"], alpha=True, coords="World", loc=(0.5, 0.5, 0.0), rough=0.8)
M["leaves2"] = mat_px("leavesB", TX["leaves2"], alpha=True, coords="World", loc=(0.5, 0.5, 0.0), rough=0.8)
M["logv"] = mat_px("logv", TX["log"], top=TX["logtop"])
M["chest"] = mat_px("chestm", TX["chest"])
M["craft"] = mat_px("craftm", TX["craft"], top=TX["craft"])
M["sdoor"] = mat_px("sdoorm", TX["sdoor"], loc=(0.5, 0.5, 0.5), scale=(1, 1, 0.5))
M["odoor"] = mat_px("odoorm", TX["odoor"], loc=(0.5, 0.5, 0.5), scale=(1, 1, 0.5))
M["flamepx"] = mat_px("flamepx", TX["flame"], emit=7.0, scale=(4, 4, 4))
# glass: pixel frame + streaks over a transparent pane, still mixable with emission (EM / MIX names kept for the shots)
_g = bpy.data.materials.new("glasspx"); _g.use_nodes = True
_N = _g.node_tree.nodes; _L = _g.node_tree.links
for _n in list(_N): _N.remove(_n)
_tc = _N.new("ShaderNodeTexCoord"); _mp = _N.new("ShaderNodeMapping"); _mp.inputs["Location"].default_value = (0.5, 0.5, 0.5)
_ti = _N.new("ShaderNodeTexImage"); _ti.image = TX["glass"]; _ti.interpolation = "Closest"; _ti.projection = "BOX"
_L.new(_tc.outputs["Object"], _mp.inputs["Vector"]); _L.new(_mp.outputs["Vector"], _ti.inputs["Vector"])
_tr = _N.new("ShaderNodeBsdfTransparent"); _tr.inputs["Color"].default_value = (0.92, 0.97, 1.0, 1)
_df = _N.new("ShaderNodeBsdfDiffuse"); _L.new(_ti.outputs["Color"], _df.inputs["Color"])
_m1 = _N.new("ShaderNodeMixShader"); _L.new(_ti.outputs["Alpha"], _m1.inputs["Fac"]); _L.new(_tr.outputs["BSDF"], _m1.inputs[1]); _L.new(_df.outputs["BSDF"], _m1.inputs[2])
_em = _N.new("ShaderNodeEmission"); _em.name = "EM"; _em.inputs["Color"].default_value = (0.6, 0.8, 1.0, 1); _em.inputs["Strength"].default_value = 0.05
_mx = _N.new("ShaderNodeMixShader"); _mx.name = "MIX"; _mx.inputs["Fac"].default_value = 0.08
_L.new(_m1.outputs["Shader"], _mx.inputs[1]); _L.new(_em.outputs["Emission"], _mx.inputs[2])
_o = _N.new("ShaderNodeOutputMaterial"); _L.new(_mx.outputs["Shader"], _o.inputs["Surface"])
M["glass"] = _g
# particles: square pixel sprites, gentle glow (no bokeh balls)
M["mote"].node_tree.nodes["EM"].inputs["Strength"].default_value = 1.4
M["firefly"].node_tree.nodes["EM"].inputs["Strength"].default_value = 3.0
M["cloud"] = mat_flat("cloud", (0.97, 0.97, 1.0), emit=0.35, rough=1.0)

# ---------- UV-mapped pixel boxes (skins) ----------
class Atlas:
    """shelf packer + numpy canvas for one character's skin"""
    def __init__(s, name, W=64, H=64):
        s.W, s.H, s.x, s.y, s.row = W, H, 0, 0, 0
        s.a = np.zeros((H, W, 4), np.float32); s.img = new_img(name, W, H); s.name = name
    def rect(s, w, h):
        if s.x + w > s.W: s.x, s.y, s.row = 0, s.y + s.row, 0
        r = (s.x, s.y, w, h); s.x += w; s.row = max(s.row, h)
        assert s.y + h <= s.H, "atlas %s full" % s.name
        return r
    def finish(s):
        put_img(s.img, s.a)
        m = bpy.data.materials.new(s.name + "_m"); m.use_nodes = True
        N = m.node_tree.nodes; L = m.node_tree.links; b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.85
        try: b.inputs["Specular IOR Level"].default_value = 0.15
        except Exception: pass
        t = N.new("ShaderNodeTexImage"); t.image = s.img; t.interpolation = "Closest"
        uv = N.new("ShaderNodeUVMap"); uv.uv_map = "UV"; L.new(uv.outputs["UV"], t.inputs["Vector"])
        L.new(t.outputs["Color"], b.inputs["Base Color"]); L.new(t.outputs["Alpha"], b.inputs["Alpha"])
        s.mat = m; return m

# face frames: (top-left corner sign (x, y, z), right axis, down axis) in box-local unit coords; seen from outside, upright
FACES = {"front": ((1, 1, 1), (-1, 0, 0), (0, 0, -1)), "back": ((-1, -1, 1), (1, 0, 0), (0, 0, -1)),
         "px": ((1, -1, 1), (0, 1, 0), (0, 0, -1)), "nx": ((-1, 1, 1), (0, -1, 0), (0, 0, -1)),
         "top": ((1, -1, 1), (-1, 0, 0), (0, 1, 0)), "bot": ((1, 1, -1), (-1, 0, 0), (0, -1, 0))}
def uvbox(name, px, loc, atlas, painter, part, parent=None, anchor="c", scale_px=None):
    """px = (w, d, h) in skin pixels (x, y, z). scale_px: world size per pixel (default P). painter(part, face, x, y, w, h, rr) -> rgba"""
    sp = scale_px or P
    w, d, h = px; sx, sy, sz = w * sp, d * sp, h * sp
    oz = {"c": 0, "top": -sz / 2, "bot": sz / 2}[anchor]
    verts, polys, uvs = [], [], []
    rr = random.Random(hash(name + part) & 0xffff)
    dims = {"front": (w, h), "back": (w, h), "px": (d, h), "nx": (d, h), "top": (w, d), "bot": (w, d)}
    half = (sx / 2, sy / 2, sz / 2)
    for fn_, (c0, ra, da) in FACES.items():
        fw, fh = dims[fn_]
        rx, ry, rw, rh = atlas.rect(fw, fh)
        for yy in range(fh):
            for xx in range(fw):
                atlas.a[ry + yy, rx + xx] = painter(part, fn_, xx, yy, fw, fh, rr)
        p0 = [c0[i] * half[i] for i in range(3)]
        R_ = [ra[i] * 2 * half[i] for i in range(3)]; D_ = [da[i] * 2 * half[i] for i in range(3)]
        quad = [p0, [p0[i] + R_[i] for i in range(3)], [p0[i] + R_[i] + D_[i] for i in range(3)], [p0[i] + D_[i] for i in range(3)]]
        quv = [(rx, ry), (rx + rw, ry), (rx + rw, ry + rh), (rx, ry + rh)]
        k = len(verts)
        for q, (u, v) in zip(quad, quv):
            verts.append((q[0], q[1], q[2] + oz)); uvs.append((u / atlas.W, 1.0 - v / atlas.H))
        polys.append((k, k + 3, k + 2, k + 1))      # outward winding
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], polys); me.update()
    ul = me.uv_layers.new(name="UV")
    for poly in me.polygons:
        for li in poly.loop_indices:
            ul.data[li].uv = uvs[me.loops[li].vertex_index]
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob)
    ob["atlas"] = atlas.name; ATLAS_OBJS.setdefault(atlas.name, []).append(ob)
    if parent: ob.parent = parent
    ob.location = loc
    return ob
ATLAS_OBJS = {}
def atlas_done(atlas):
    m = atlas.finish()
    for o in ATLAS_OBJS.get(atlas.name, []): o.data.materials.append(m)

# ---------- character skins ----------
def shade(c, k): return tuple(max(0, min(1, v * k)) for v in c[:3]) + (c[3] if len(c) > 3 else 1.0,)
def noisy_px(rr, c, amt=0.06): k = 1 + (rr.random() - 0.5) * 2 * amt; return shade(c, k)
CLEAR = (0, 0, 0, 0)

MILA_PAL = dict(skin=hx("f2c4a0"), skin2=hx("e3ad88"), hair=hx("c4581c"), hair2=hx("9e4012"), hair3=hx("db7a35"), dress=hx("2a4fc4"), dress2=hx("1f3c99"),
                dress3=hx("4166dd"), white=hx("f2f2ee"), yellow=hx("f5c518"), leg=hx("22264a"), leg2=hx("1a1d3a"), boot=hx("6b3e1e"), boot2=hx("4e2c14"))
def mila_paint(part, face, x, y, w, h, rr):
    p = MILA_PAL
    if part == "head":
        if face == "top": return noisy_px(rr, p["hair"])
        if face == "back": return pick(rr, [p["hair"], p["hair2"], p["hair3"]], [5, 2, 1])
        if face in ("px", "nx"): return pick(rr, [p["hair"], p["hair2"]], [4, 1]) if (y < 5 or (face == "px" and x < 6) or (face == "nx" and x > 1)) else p["skin2"]
        if face == "front":
            if y == 0 or (y == 1 and x not in (3, 4)): return pick(rr, [p["hair"], p["hair3"]], [3, 1])
            if x in (0, 7) and y < 5: return p["hair2"]
            return noisy_px(rr, p["skin"], 0.02)
        return p["skin2"]
    if part == "hat":       # 0.5 px outer layer: hair volume, bangs, clip
        if face == "top": return pick(rr, [p["hair"], p["hair3"], p["hair2"]], [5, 2, 1])
        if face == "back": return pick(rr, [p["hair"], p["hair2"], p["hair3"]], [5, 2, 1]) if y < 7 else (p["hair2"] if x % 2 else CLEAR)
        if face in ("px", "nx"):
            fr = x >= 6 if face == "px" else x <= 1        # near the face edge
            if y < 2: return p["hair"]
            if fr: return CLEAR if y > 3 else p["hair2"]
            return pick(rr, [p["hair"], p["hair2"]], [4, 1]) if y < 6 else CLEAR
        if face == "front":
            if y == 0: return pick(rr, [p["hair"], p["hair3"]], [3, 1])
            if y == 1 and x in (1, 2): return p["yellow"] if x == 1 else p["hair"]
            if y == 1 and x not in (4,): return p["hair"]
            return CLEAR
        return CLEAR
    if part == "body":
        if face == "top": return p["white"] if 1 <= x <= 6 else p["dress"]
        if face == "bot": return p["dress2"]
        if face == "front":
            if y == 0: return p["white"]
            if y == 1 and 2 <= x <= 5: return p["white"]
            if x in (3, 4) and y in (4, 7) and x == 4: return p["yellow"]
            if y == 9: return p["dress2"]
            return pick(rr, [p["dress"], p["dress3"], p["dress2"]], [6, 1, 1])
        if y == 0 and face == "back": return p["white"]
        return pick(rr, [p["dress"], p["dress2"]], [5, 1]) if y < 9 else p["dress2"]
    if part == "arm":
        if face == "top": return p["dress"]
        if face == "bot": return p["skin"]
        if y < 8: return pick(rr, [p["dress"], p["dress3"], p["dress2"]], [6, 1, 1])
        if y == 8: return p["white"]
        return noisy_px(rr, p["skin"], 0.02) if y < 11 else p["skin2"]
    if part == "leg":
        if face == "top": return p["dress"]
        if face == "bot": return p["boot2"]
        if y < 3: return pick(rr, [p["dress"], p["dress2"]], [4, 1])
        if y == 3: return p["dress2"]
        if y < 9: return pick(rr, [p["leg"], p["leg2"]], [4, 1])
        if y == 9: return p["boot"]
        return pick(rr, [p["boot"], p["boot2"]], [3, 1])
    return p["skin"]

def groan_pal(sweater=None):
    sw = sweater or hx("5e3a6e")
    return dict(skin=hx("5e9e43"), skin2=hx("4a7f33"), skin3=hx("6fb252"), skin4=hx("3a6628"), hair=hx("2e5220"), hair2=hx("3d6a2b"),
                sw=sw, sw2=shade(sw, 0.8), sw3=shade(sw, 1.18), patch=hx("d97a1e"), stitch=hx("3a2410"), pant=hx("5a4e44"), pant2=hx("463c33"))
def groan_paint_f(p):
    def f(part, face, x, y, w, h, rr):
        skin = lambda: pick(rr, [p["skin"], p["skin2"], p["skin3"], p["skin4"]], [6, 3, 2, 1])
        if part == "head":
            if face == "top": return pick(rr, [p["hair"], p["hair2"], p["skin2"]], [4, 2, 1])
            if face == "front":
                if y == 0 and x in (0, 1, 3, 4, 6): return p["hair"]
                if y == 1 and x in (1, 2, 3) and face == "front": return p["stitch"] if x == 2 or (x + y) % 2 else p["skin4"]
                return skin()
            if face == "back": return p["hair"] if y < 2 or (y == 2 and x % 3 == 0) else skin()
            if face in ("px", "nx"): return p["hair"] if y == 0 or (y == 1 and x % 2) else skin()
            return skin()
        if part == "body":
            if face == "top": return p["sw"]
            if face == "bot": return p["pant"]
            if face == "front" and 4 <= x <= 6 and 5 <= y <= 7: return p["stitch"] if (x in (4, 6) and y in (5, 7)) else p["patch"]
            if y >= 10: return p["pant"] if (x + y) % 3 == 0 else p["sw2"]
            return p["sw2"] if y % 3 == 2 else pick(rr, [p["sw"], p["sw3"]], [5, 1])
        if part == "arm":
            if face == "top": return p["sw"]
            if face == "bot": return skin()
            if y < 5: return p["sw2"] if y % 3 == 2 else p["sw"]
            if y == 5: return p["sw2"] if x % 2 else skin()
            return skin()
        if part == "leg":
            if face == "top": return p["pant"]
            if face == "bot": return skin()
            if y < 9: return pick(rr, [p["pant"], p["pant2"]], [4, 1])
            if y == 9: return p["pant2"] if x % 2 else skin()
            return skin()
        return p["skin"]
    return f

# flat pixel faces: whole-pixel features, flush with the face
def face_parts(name, head, kind):
    fy = 4 * P + 0.0015; t = 0.002
    if kind == "mila":
        ew, eh, ex, ez = 2 * P, 2 * P, 2 * P, 3 * P
        pw, ph, pm = 1 * P, 2 * P, M["miris"]
        bw, bh, bz, bm = 2 * P, 1 * P, 5.5 * P, M["mbrow"]
        mw, mz, mm = 2 * P, 1.5 * P, M["mmouth"]; skin = M["mskin"]
    else:
        ew, eh, ex, ez = 2 * P, 3 * P, 2 * P, 3 * P
        pw, ph, pm = 1 * P, 2 * P, M["gpupil"]
        bw, bh, bz, bm = 2 * P, 1 * P, 6.5 * P, M["gbrow"]
        mw, mz, mm = 4 * P, 1.5 * P, M["gmouth"]; skin = M["gskin"]
    F = {"ew": ew, "eh": eh, "ex": ex, "ez": ez, "pw": pw, "ph": ph, "bz": bz, "mz": mz, "mw": mw, "eyes": [], "pup": [], "gl": [], "gl2": [],
         "lid": [], "brow": [], "browi": [], "kind": kind, "fy": fy}
    for sx in (1, -1):
        F["eyes"].append(box(name + "_ew", (ew, t, eh), (sx * ex, fy, ez + eh / 2), M["eyew"], head))
        F["pup"].append(box(name + "_pu", (pw, t, ph), (sx * ex, fy + 0.0006, ez + eh / 2), pm, head))
        F["gl"].append(box(name + "_gl", (0.5 * P, t, 0.5 * P), (0, 0.0006, 0), M["glint"], F["pup"][-1]))
        F["gl2"].append(box(name + "_gl2", (0.001, 0.001, 0.001), HIDE, M["glint"]))
        F["lid"].append(box(name + "_lid", (ew, t, eh), (sx * ex, fy + 0.0012, ez + eh), skin, head, "top"))
        F["brow"].append(box(name + "_br", (1 * P, t, bh), (sx * (ex + 0.5 * P), fy, bz), bm, head))      # outer pixel
        F["browi"].append(box(name + "_bri", (1 * P, t, bh), (sx * (ex - 0.5 * P), fy, bz), bm, head))    # inner pixel
    F["mouth"] = box(name + "_mo", (mw, t, 1 * P), (0, fy, mz), mm, head)
    F["mc"] = [box(name + "_mc", (1 * P, t, 1 * P), (sx * mw / 2, fy, mz), mm, head) for sx in (1, -1)]
    F["teeth"] = [box(name + "_th", (1 * P, t, 1 * P), (sx * 0.5 * P, fy + 0.0006, mz), M["tooth"], head) for sx in (1, -1)]
    if kind == "mila":
        F["blush"] = [box(name + "_bl", (1 * P, t, 1 * P), (sx * 3.5 * P, fy, 2.5 * P), M["blush"], head) for sx in (1, -1)]
    noshadow(F["eyes"] + F["pup"] + F["gl"] + F["gl2"] + F["teeth"] + F["lid"] + F["brow"] + F["browi"] + [F["mouth"]] + F["mc"])
    return F

_SKIN_N = [0]
def human(name, kind, sweater=None):
    """exact MC player geometry, UV pixel skin. kind: mila | groan (zombies = groan with another sweater colour)"""
    _SKIN_N[0] += 1
    at = Atlas("skin_%s_%d" % (name, _SKIN_N[0]), 64, 64)
    painter = mila_paint if kind == "mila" else groan_paint_f(groan_pal(sweater))
    root = empty(name, (0, 0, -500))
    pt = {"root": root, "name": name, "kind": kind, "scale": 1.0}
    hip = empty(name + "_hip", (0, 0, 12 * P), parent=root); pt["hip"] = hip
    for side, sx in (("L", 2), ("R", -2)):
        pt["leg" + side] = uvbox(name + "_leg" + side, (4, 4, 12), (sx * P, 0, 12 * P), at, painter, "leg", root, "top")
    pt["body"] = uvbox(name + "_body", (8, 4, 12), (0, 0, 6 * P), at, painter, "body", hip)
    for side, sx in (("L", 6), ("R", -6)):
        arm = uvbox(name + "_arm" + side, (4, 4, 12), (sx * P, 0, 12 * P), at, painter, "arm", hip, "top")
        pt["arm" + side] = arm
        pt["hold" + side] = empty(name + "_hold" + side, (0, 1.2 * P, -12.5 * P), parent=arm)
    head = uvbox(name + "_head", (8, 8, 8), (0, 0, 12 * P), at, painter, "head", hip, "bot"); pt["head"] = head
    if kind == "mila":
        uvbox(name + "_hat", (8, 8, 8), (0, 0, 4 * P), at, painter, "hat", head, "c", scale_px=9.0 / 8.0 * P)
    atlas_done(at)
    pt["F"] = face_parts(name, head, kind)
    pt["seed"] = 31 if kind == "groan" else 57
    return pt
