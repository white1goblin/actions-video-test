# "Knock Knock" Minecraft look (mc1): builders used by vx_knock_world.py: crossed pixel sprites (tall grass, flowers), blocky flat clouds,
# square sun / square moon / pixel stars in the world shader, the Shadow as a tall MC-style mob. exec'd before vx_knock_world.py.

M["leavesO"] = mat_px("leavesO", TX["leaves2"], alpha=True, rough=0.8)

# ---------- crossed sprites ----------
def tex_tallgrass(x, y, rr):
    return (0, 0, 0, 0)
def _sprite_img(name, kind, seed):
    rr = random.Random(seed); a = np.zeros((16, 16, 4), np.float32)
    if kind == "grass":
        for x in range(1, 15):
            if rr.random() < 0.3: continue
            hgt = rr.randint(4, 13); lean = rr.choice((-1, 0, 0, 1))
            for k in range(hgt):
                xx = min(15, max(0, x + (lean if k > hgt * 0.6 else 0))); yy = 15 - k
                a[yy, xx] = pick(rr, [hx("6fb04a"), hx("5d9a3e"), hx("82c45a"), hx("4e8a33")], [4, 3, 2, 1])
    else:
        petal, mid = {"poppy": (hx("d8261c"), hx("2a1a10")), "dandelion": (hx("f5d016"), hx("f0a010")), "cornflower": (hx("4a6ae8"), hx("2a3fb0"))}[kind]
        for k in range(9): a[15 - k, 7] = hx("3f8a2a")
        a[12, 6] = a[11, 5] = hx("4f9a35"); a[10, 8] = a[9, 9] = hx("4f9a35")
        for (dx, dy) in ((0, 0), (-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, -1)):
            a[5 + dy, 7 + dx] = petal
        a[5, 7] = mid
    im = new_img(name, 16, 16); put_img(im, a)
    m = bpy.data.materials.new(name + "_m"); m.use_nodes = True
    N = m.node_tree.nodes; L = m.node_tree.links; b = N["Principled BSDF"]; b.inputs["Roughness"].default_value = 0.9
    t = N.new("ShaderNodeTexImage"); t.image = im; t.interpolation = "Closest"; t.extension = "CLIP"
    uv = N.new("ShaderNodeUVMap"); uv.uv_map = "UV"; L.new(uv.outputs["UV"], t.inputs["Vector"])
    L.new(t.outputs["Color"], b.inputs["Base Color"]); L.new(t.outputs["Alpha"], b.inputs["Alpha"])
    try: b.inputs["Subsurface Weight"].default_value = 0.0
    except Exception: pass
    return m
SPRITE_MATS = {k: _sprite_img("spr_" + k, k, 40 + i) for i, k in enumerate(("grass", "poppy", "dandelion", "cornflower"))}

def build_sprites(no_sprite, H, rr):
    """one mesh per sprite kind: two crossed 1x1 m quads per tuft (MC cross model), sitting on the block top"""
    out = {}
    pts = {k: [] for k in SPRITE_MATS}
    for (x, y), h in H.items():
        if abs(x) > 60 or abs(y) > 60: continue
        d = max(abs(x), abs(y))
        p = 0.32 if d < 24 else 0.16
        if rr.random() > p: continue
        jx, jy = rr.uniform(-0.25, 0.25), rr.uniform(-0.25, 0.25)
        if no_sprite(x + jx, y + jy): continue
        r = rr.random()
        k = "grass" if r < 0.86 else ("poppy" if r < 0.92 else ("dandelion" if r < 0.97 else "cornflower"))
        pts[k].append((x + jx, y + jy, h, rr.uniform(0.75, 1.0) if k == "grass" else 0.7))
    for k, L_ in pts.items():
        V, Fc, UV = [], [], []
        for (x, y, z, s) in L_:
            hw = 0.5 * s * 0.7071
            for (dx, dy) in ((hw, hw), (hw, -hw)):
                i = len(V)
                V += [(x - dx, y - dy, z), (x + dx, y + dy, z), (x + dx, y + dy, z + s), (x - dx, y - dy, z + s)]
                UV += [(0, 0), (1, 0), (1, 1), (0, 1)]; Fc.append((i, i + 1, i + 2, i + 3))
        if not V: continue
        me = bpy.data.meshes.new("spr_" + k); me.from_pydata(V, [], Fc); me.update()
        ul = me.uv_layers.new(name="UV")
        for poly in me.polygons:
            for li in poly.loop_indices: ul.data[li].uv = UV[me.loops[li].vertex_index]
        me.materials.append(SPRITE_MATS[k])
        ob = bpy.data.objects.new("spr_" + k, me); sc.collection.objects.link(ob); out[k] = ob
    return out

# ---------- clouds: flat blocky slabs (12 m cells), high above the world ----------
def build_clouds():
    rr = random.Random(77); cells = set()
    for _ in range(70):
        cx, cy = rr.randint(-18, 18), rr.randint(-18, 18)
        for _ in range(rr.randint(2, 9)):
            cells.add((cx, cy)); d = rr.choice(((1, 0), (-1, 0), (0, 1), (0, -1))); cx += d[0]; cy += d[1]
    out = []
    for (i, j) in cells:
        o = box("cloud", (12, 12, 3), (i * 12, j * 12, 72), M["cloud"]); o.visible_shadow = False; out.append(o)
    return out

# ---------- sky extras: square sun, square moon, pixel stars (vectors set by sun_dir / look in vx_knock_mc_post.py) ----------
def sky_extras(WN, WL, tc, ramp_out, bg_in):
    nrm = WN.new("ShaderNodeVectorMath"); nrm.operation = "NORMALIZE"; WL.new(tc.outputs["Generated"], nrm.inputs[0])
    D = nrm.outputs["Vector"]
    def dot(vec, name):
        n = WN.new("ShaderNodeVectorMath"); n.operation = "DOT_PRODUCT"; n.name = name; WL.new(vec, n.inputs[0]); n.inputs[1].default_value = (0, 0, 1)
        return n
    def mathn(op, a, b=None, name=None):
        n = WN.new("ShaderNodeMath"); n.operation = op
        if name: n.name = name
        if isinstance(a, float) or isinstance(a, int): n.inputs[0].default_value = a
        else: WL.new(a, n.inputs[0])
        if b is not None:
            if isinstance(b, float) or isinstance(b, int): n.inputs[1].default_value = b
            else: WL.new(b, n.inputs[1])
        return n.outputs[0]
    def square(prefix, size):
        a = dot(D, prefix + "S").outputs["Value"]; u = dot(D, prefix + "U").outputs["Value"]; v = dot(D, prefix + "V").outputs["Value"]
        lim = mathn("MULTIPLY", a, size, prefix + "SIZE")
        m1 = mathn("LESS_THAN", mathn("ABSOLUTE", u), lim); m2 = mathn("LESS_THAN", mathn("ABSOLUTE", v), lim)
        m3 = mathn("GREATER_THAN", a, 0.5)
        return mathn("MULTIPLY", mathn("MULTIPLY", m1, m2), m3)
    sun_m = square("SUN", 0.075); moon_m = square("MOON", 0.055)
    # moon craters: a few darker pixels on a 4x4 grid inside the square
    sc4 = WN.new("ShaderNodeVectorMath"); sc4.operation = "SCALE"; WL.new(D, sc4.inputs[0]); sc4.inputs["Scale"].default_value = 140.0
    fl = WN.new("ShaderNodeVectorMath"); fl.operation = "FLOOR"; WL.new(sc4.outputs["Vector"], fl.inputs[0])
    wn = WN.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "3D"; WL.new(fl.outputs["Vector"], wn.inputs["Vector"])
    star = mathn("GREATER_THAN", wn.outputs["Value"], 0.9965)
    up = WN.new("ShaderNodeSeparateXYZ"); WL.new(D, up.inputs["Vector"])
    star = mathn("MULTIPLY", star, mathn("GREATER_THAN", up.outputs["Z"], 0.06))
    star = mathn("MULTIPLY", star, 1.0, "STARK")
    sunk = mathn("MULTIPLY", sun_m, 1.0, "SUNK"); moonk = mathn("MULTIPLY", moon_m, 1.0, "MOONK")
    def addc(base, fac, col, name):
        mx = WN.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "ADD"; mx.clamp_result = False; mx.name = name
        WL.new(fac, mx.inputs["Factor"]); WL.new(base, mx.inputs[6]); mx.inputs[7].default_value = col
        return mx.outputs[2]
    c = addc(ramp_out, sunk, (12.0, 10.5, 6.0, 1), "SUNCOL")
    c = addc(c, moonk, (2.2, 2.3, 2.6, 1), "MOONCOL")
    c = addc(c, star, (2.0, 2.0, 2.2, 1), "STARCOL")
    WL.new(c, bg_in)
    return True

# ---------- the Shadow: tall MC-style mob, black with purple pixels, glowing amber eyes; jaw opens to eat light ----------
SHADOW_PAL = [hx("120d18"), hx("0b0810"), hx("1d1428"), hx("2c1842"), hx("3a1f5a")]
def shadow_paint(part, face, x, y, w, h, rr):
    if part == "head" and face == "front": return pick(rr, SHADOW_PAL[:3], [4, 4, 1])
    if part == "jaw" and face == "front": return hx("0a060e") if y == 0 else pick(rr, SHADOW_PAL[:3], [4, 4, 1])
    return pick(rr, SHADOW_PAL, [6, 4, 3, 1.2, 0.6])
def build_shadow_mob(root):
    at = Atlas("skin_shadow", 64, 64); d = {}
    for side, sx in (("L", 2.5), ("R", -2.5)):
        d["leg" + side] = uvbox("shm_leg" + side, (3, 3, 12), (sx * P, 0, 0.75), at, shadow_paint, "leg", root, "top")
    d["hip"] = empty("shm_hip", (0, 0, 0.75), parent=root)
    d["body"] = uvbox("shm_body", (8, 4, 10), (0, 0, 5 * P), at, shadow_paint, "body", d["hip"])
    for side, sx in (("L", 5.5), ("R", -5.5)):
        d["arm" + side] = uvbox("shm_arm" + side, (3, 3, 20), (sx * P, 0, 9.5 * P), at, shadow_paint, "arm", d["hip"], "top")
    d["neck"] = empty("shm_neck", (0, 0, 10 * P), parent=d["hip"])
    d["head"] = uvbox("shm_head", (8, 8, 5), (0, 0, 3 * P), at, shadow_paint, "head", d["neck"], "bot")
    d["jawp"] = empty("shm_jawp", (0, -4 * P, 3 * P), parent=d["neck"])
    d["jaw"] = uvbox("shm_jaw", (8, 8, 3), (0, 4 * P, 0), at, shadow_paint, "jaw", d["jawp"], "top")
    atlas_done(at)
    d["parts"] = [d["legL"], d["legR"], d["body"], d["armL"], d["armR"], d["head"], d["jaw"]]
    return d
