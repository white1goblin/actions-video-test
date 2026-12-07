# build_girl.py — builds the fully rigged anime girl character in Blender 4.3 from girl_base.npz (prep.py output).
# Everything is procedural + MakeHuman/MPFB2 CC0 data. Import and call build() (or run directly with SAVE=path.blend).
#   body (SSS toon skin, lips/blush/under-eye/scar/tattoo attributes), eyeballs on eye bones, lash lines, brows, scar decal,
#   sleek clumped anime hair with sheen band + 9 hair bone chains (procedural sway drivers), black sleeveless top, pants,
#   game_engine armature (spine/neck/head/clavicles/arms/hands/fingers) + eye bones + look target, 27 facial shape keys.
import bpy, os, sys, math, collections
import numpy as np
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gl as L
from gl import node, link, mth, mixc, sep, comb, lin, vm, mesh_obj, add_outline, surf

CH = {}   # character handles

def smooth(t): t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

# ============================================================== geometry helpers
def grid_from_strip(F):
    """quad strip (rows x cols) -> 2D array of vertex indices, row 0 = boundary chain closest to its centroid side chosen later"""
    nb = collections.defaultdict(set)
    for f in F:
        for i in range(4): a, b = f[i], f[(i + 1) % 4]; nb[a].add(b); nb[b].add(a)
    E = collections.Counter()
    for f in F:
        for i in range(4): a, b = f[i], f[(i + 1) % 4]; E[(min(a, b), max(a, b))] += 1
    bnb = collections.defaultdict(set)
    for (a, b), c in E.items():
        if c == 1: bnb[a].add(b); bnb[b].add(a)
    corners = [v for v in nb if len(nb[v]) == 2]
    # walk boundary from a corner, split into 4 sides
    start = corners[0]; loop = [start]; prev = None; cur = start
    while True:
        nx = [w for w in bnb[cur] if w != prev]
        if prev is None: nx = nx[:1]
        nxt = nx[0]
        if nxt == start: break
        loop.append(nxt); prev, cur = cur, nxt
    ci = [i for i, v in enumerate(loop) if v in corners]
    sides = []
    for k in range(4):
        a = ci[k]; b = ci[(k + 1) % 4]
        sides.append(loop[a:b + 1] if b > a else loop[a:] + loop[:b + 1])
    long_sides = sorted(sides, key=len)[-2:]
    s0 = long_sides[0]
    # build rows by stepping from s0 into the interior
    rows = [s0]; used = set(s0)
    while True:
        r = rows[-1]; nr = []
        for v in r:
            c = [w for w in nb[v] if w not in used]
            if len(c) != 1: break
            nr.append(c[0])
        if len(nr) != len(r): break
        rows.append(nr); used.update(nr)
    return np.array(rows)

class Binder:
    """attach arbitrary points to the body surface (nearest triangle, barycentric + local-frame offset) so they follow shape keys"""
    def __init__(self, Vb, tris):
        self.tris = tris; self.bvh = BVHTree.FromPolygons([tuple(map(float, v)) for v in Vb], [tuple(map(int, t)) for t in tris])
    def bind(self, Vb, P):
        T = []; Bc = []; Off = []
        for p in P:
            loc, n, i, d = self.bvh.find_nearest(Vector(p))
            a, b, c = (Vb[j] for j in self.tris[i])
            bc = bary(np.array(loc), a, b, c); fr = frame(a, b, c)
            T.append(i); Bc.append(bc); Off.append(fr @ (np.array(p) - np.array(loc)))
        self.T = np.array(T); self.Bc = np.array(Bc); self.Off = np.array(Off)
    def eval(self, Vb):
        tr = self.tris[self.T]; a, b, c = Vb[tr[:, 0]], Vb[tr[:, 1]], Vb[tr[:, 2]]
        base = a * self.Bc[:, :1] + b * self.Bc[:, 1:2] + c * self.Bc[:, 2:]
        e1 = b - a; e1 /= np.linalg.norm(e1, axis=1, keepdims=True) + 1e-12
        n = np.cross(b - a, c - a); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        e2 = np.cross(n, e1)
        return base + e1 * self.Off[:, :1] + e2 * self.Off[:, 1:2] + n * self.Off[:, 2:]
    def weights(self):
        return self.tris[self.T], self.Bc
def bary(p, a, b, c):
    v0, v1, v2 = b - a, c - a, p - a
    d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
    den = d00 * d11 - d01 * d01 + 1e-20; v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den
    return np.array([1 - v - w, v, w])
def frame(a, b, c):
    e1 = b - a; e1 /= np.linalg.norm(e1); n = np.cross(b - a, c - a); n /= np.linalg.norm(n); e2 = np.cross(n, e1)
    return np.array([e1, e2, n])

def ribbon_mesh(C, Wd, Sd, Nrm=None, across=2):
    """centre line C (n,3), widths, side dirs -> verts (n*across) & quads"""
    Vs = []; Fs = []
    n = len(C)
    for i in range(n):
        for j in range(across):
            t = j / (across - 1) - 0.5
            Vs.append(C[i] + Sd[i] * Wd[i] * t)
    for i in range(n - 1):
        for j in range(across - 1):
            a = i * across + j; Fs.append((a, a + 1, a + across + 1, a + across))
    return np.array(Vs), Fs

# ============================================================== materials
def skin_mat():
    m = bpy.data.materials.new('girl_skin'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    at = {k: node(nt, 'ShaderNodeAttribute', attribute_name=k).outputs['Fac'] for k in ('lip', 'under', 'blush', 'nose', 'tat')}
    base = lin(os.environ.get('SKIN', '#f3d5c8'))
    col = mixc(nt, mth(nt, 'MULTIPLY', at['blush'], 0.35), base, lin('#e7a9a0'))
    col = mixc(nt, mth(nt, 'MULTIPLY', at['nose'], 0.45), col, lin('#e3a49b'))
    col = mixc(nt, mth(nt, 'MULTIPLY', at['under'], 0.3), col, lin('#b99aa3'))
    col = mixc(nt, mth(nt, 'MULTIPLY', at['lip'], 0.9), col, lin('#d79a93'))
    # fine-line crescent + star tattoo (back of right hand), sampled through per-vertex tattoo coords
    tu = node(nt, 'ShaderNodeAttribute', attribute_name='tatuv')
    ti = node(nt, 'ShaderNodeTexImage', extension='CLIP', interpolation='Cubic')
    ti.image = bpy.data.images.get('tattoo_cs.png') or bpy.data.images.load(os.path.join(HERE, 'tex', 'tattoo_cs.png'))
    link(nt, tu.outputs['Vector'], ti.inputs['Vector'])
    col = mixc(nt, mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', ti.outputs['Alpha'], at['tat']), 0.75), col, lin('#46505c'))
    pb = node(nt, 'ShaderNodeBsdfPrincipled')
    rough = mixc(nt, at['lip'], (0.52, 0.52, 0.52), (0.32, 0.32, 0.32))
    link(nt, rough, pb.inputs['Roughness']); pb.inputs['Specular IOR Level'].default_value = 0.32
    pb.subsurface_method = 'RANDOM_WALK'; pb.inputs['Subsurface Weight'].default_value = 0.35
    pb.inputs['Subsurface Radius'].default_value = (1.0, 0.35, 0.2); pb.inputs['Subsurface Scale'].default_value = 0.006
    tb = node(nt, 'ShaderNodeBsdfToon', component='DIFFUSE'); tb.inputs['Size'].default_value = 0.75; tb.inputs['Smooth'].default_value = 0.35
    link(nt, col, pb.inputs['Base Color']); link(nt, col, tb.inputs['Color'])
    mx = node(nt, 'ShaderNodeMixShader'); mx.inputs[0].default_value = float(os.environ.get('SKIN_TOON', '0.3'))
    link(nt, pb.outputs[0], mx.inputs[1]); link(nt, tb.outputs[0], mx.inputs[2])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, mx.outputs[0], o.inputs['Surface'])
    return m

def flat_mat(name, col, rough=0.6, toon=0.5, emit=0.0):
    return surf(name, base=lin(col), toon=toon, rough=rough, spec=0.2, emit=emit,
                emit_fn=(lambda nt: node(nt, 'ShaderNodeRGB').outputs[0]) if False else None)

def eye_mat():
    """anime eye: sclera, large grey iris (radial streaks, dark limbal ring, darker top), pupil, two catch-lights; emission lift"""
    m = bpy.data.materials.new('girl_eye'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = node(nt, 'ShaderNodeTexCoord'); nv = vm(nt, 'NORMALIZE', tc.outputs['Object'])
    x, y, z = sep(nt, nv)
    t = mth(nt, 'MULTIPLY', y, -1.0)                                   # 1 = straight ahead (-Y local)
    rr = mth(nt, 'SQRT', mth(nt, 'ADD', mth(nt, 'MULTIPLY', x, x), mth(nt, 'MULTIPLY', z, z)))   # radial distance from axis
    IR = float(os.environ.get('IRIS', '0.66')); PR = IR * 0.36
    ang = mth(nt, 'ARCTAN2', z, x)
    stre = node(nt, 'ShaderNodeTexNoise'); stre.inputs['Scale'].default_value = 3.0; stre.inputs['Detail'].default_value = 4
    link(nt, comb(nt, mth(nt, 'MULTIPLY', ang, 6.0), mth(nt, 'MULTIPLY', rr, 2.0), 0.0), stre.inputs['Vector'])
    ir = mth(nt, 'DIVIDE', rr, IR)
    icol = mixc(nt, mth(nt, 'MULTIPLY', stre.outputs['Fac'], 0.8), lin('#5a5f66'), lin('#959aa0'))
    icol = mixc(nt, mth(nt, 'POWER', ir, 3.0), icol, lin('#4a5058'))           # darker toward the rim
    icol = mixc(nt, mth(nt, 'MULTIPLY', mth(nt, 'GREATER_THAN', z, 0.0), mth(nt, 'MULTIPLY', z, 1.4)), icol, lin('#3c4148'))  # lid shadow
    col = mixc(nt, mth(nt, 'LESS_THAN', rr, IR * 1.0), lin('#dcd8da'), lin('#25272b'))          # sclera / limbal ring
    col = mixc(nt, mth(nt, 'LESS_THAN', rr, IR * 0.90), col, icol)
    col = mixc(nt, mth(nt, 'LESS_THAN', rr, PR), col, lin('#101114'))
    sclera_sh = mth(nt, 'MULTIPLY', mth(nt, 'GREATER_THAN', rr, IR), mth(nt, 'MULTIPLY', mth(nt, 'MAXIMUM', z, 0.0), 0.9))
    col = mixc(nt, sclera_sh, col, lin('#b9b4bb'))
    front = mth(nt, 'GREATER_THAN', t, 0.0)
    col = mixc(nt, mth(nt, 'LESS_THAN', t, 0.0), col, lin('#d8d2d4'))
    def hl(cx, cz, r):
        d = mth(nt, 'ADD', mth(nt, 'POWER', mth(nt, 'SUBTRACT', x, cx), 2.0), mth(nt, 'POWER', mth(nt, 'SUBTRACT', z, cz), 2.0))
        return mth(nt, 'MULTIPLY', mth(nt, 'LESS_THAN', d, r * r), front)
    col = mixc(nt, hl(-0.17, 0.2, 0.085), col, (1, 1, 1))
    col = mixc(nt, mth(nt, 'MULTIPLY', hl(0.2, -0.22, 0.04), 0.8), col, (1, 1, 1))
    em = node(nt, 'ShaderNodeEmission'); link(nt, col, em.inputs['Color']); em.inputs['Strength'].default_value = float(os.environ.get('EYE_EMIT', '0.18'))
    pb = node(nt, 'ShaderNodeBsdfPrincipled'); link(nt, col, pb.inputs['Base Color']); pb.inputs['Roughness'].default_value = 0.05
    pb.inputs['Specular IOR Level'].default_value = 0.6
    ad = node(nt, 'ShaderNodeAddShader'); link(nt, pb.outputs[0], ad.inputs[0]); link(nt, em.outputs[0], ad.inputs[1])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, ad.outputs[0], o.inputs['Surface']); return m

def brow_mat():
    m = bpy.data.materials.new('girl_brow'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    bu = node(nt, 'ShaderNodeAttribute', attribute_name='bu').outputs['Fac']; bt = node(nt, 'ShaderNodeAttribute', attribute_name='bt').outputs['Fac']
    nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.0; nz.inputs['Detail'].default_value = 3
    link(nt, comb(nt, mth(nt, 'MULTIPLY', bt, 4.0), mth(nt, 'MULTIPLY', bu, 60.0), 0.0), nz.inputs['Vector'])
    e = mth(nt, 'ABSOLUTE', mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', bu, 0.5), 2.0))
    edge = mth(nt, 'SUBTRACT', 1.0, mth(nt, 'POWER', e, 2.5))
    a = mth(nt, 'MULTIPLY', edge, mth(nt, 'ADD', 0.55, mth(nt, 'MULTIPLY', nz.outputs['Fac'], 0.9)), clamp=True)
    a = mth(nt, 'MULTIPLY', a, mth(nt, 'SUBTRACT', 1.0, mth(nt, 'POWER', bt, 6.0)), clamp=True)
    a = mth(nt, 'GREATER_THAN', a, 0.42)
    pb = node(nt, 'ShaderNodeBsdfPrincipled'); pb.inputs['Base Color'].default_value = (*lin('#1a1719'), 1); pb.inputs['Roughness'].default_value = 0.7
    pb.inputs['Specular IOR Level'].default_value = 0.1
    tr = node(nt, 'ShaderNodeBsdfTransparent'); mx = node(nt, 'ShaderNodeMixShader'); link(nt, a, mx.inputs[0])
    link(nt, tr.outputs[0], mx.inputs[1]); link(nt, pb.outputs[0], mx.inputs[2])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, mx.outputs[0], o.inputs['Surface']); return m

def ink_mat(name='girl_ink', col='#120f12', emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    pb = node(nt, 'ShaderNodeBsdfPrincipled'); pb.inputs['Base Color'].default_value = (*lin(col), 1); pb.inputs['Roughness'].default_value = 0.6
    pb.inputs['Specular IOR Level'].default_value = 0.15
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, pb.outputs[0], o.inputs['Surface']); return m

def hair_mat(name, base, sheen_col, band=True):
    """sleek anime hair: toon diffuse + principled, view-dependent sheen band (angel ring) broken by per-clump streak noise"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    hv = node(nt, 'ShaderNodeAttribute', attribute_name='hv').outputs['Fac']     # 0 root -> 1 tip
    hu = node(nt, 'ShaderNodeAttribute', attribute_name='hu').outputs['Fac']     # across clump 0..1
    hid = node(nt, 'ShaderNodeAttribute', attribute_name='hid').outputs['Fac']   # clump random id
    hz = node(nt, 'ShaderNodeAttribute', attribute_name='hz').outputs['Fac']     # rest height (m)
    # base colour: slightly lighter toward clump centre-line, darker at roots and edges
    edge = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', hu, 0.5), 2.0); edge = mth(nt, 'MULTIPLY', edge, edge)
    col = mixc(nt, mth(nt, 'MULTIPLY', edge, 0.7), lin(base), lin('#060607'))
    # sheen band: around a fixed head height, wavy, per-clump offset
    nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.0; nz.inputs['Detail'].default_value = 2
    link(nt, comb(nt, mth(nt, 'MULTIPLY', hid, 37.0), mth(nt, 'MULTIPLY', hu, 3.0), 0.0), nz.inputs['Vector'])
    bz = float(os.environ.get('BANDZ', '0.70'))
    bc = mth(nt, 'ADD', bz, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', nz.outputs['Fac'], 0.5), 0.035))
    dist = mth(nt, 'ABSOLUTE', mth(nt, 'SUBTRACT', hz, bc))
    bandm = mth(nt, 'SUBTRACT', 1.0, mth(nt, 'DIVIDE', dist, 0.018), clamp=True)
    strk = node(nt, 'ShaderNodeTexNoise'); strk.inputs['Scale'].default_value = 9.0; strk.inputs['Detail'].default_value = 1
    link(nt, comb(nt, mth(nt, 'ADD', mth(nt, 'MULTIPLY', hu, 6.0), mth(nt, 'MULTIPLY', hid, 11.0)), mth(nt, 'MULTIPLY', hv, 0.3), 0.0), strk.inputs['Vector'])
    s2 = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', strk.outputs['Fac'], 0.35), 3.0, clamp=True)
    lw = node(nt, 'ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    facing = mth(nt, 'SUBTRACT', 1.0, lw.outputs['Facing'])
    sheen = mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', bandm, s2), facing) if band else mth(nt, 'MULTIPLY', s2, 0.0)
    # long thin specular streaks along clumps (always on, faint)
    streak_all = mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', s2, facing), float(os.environ.get('STREAK', '0.18')))
    sh = mth(nt, 'ADD', mth(nt, 'MULTIPLY', sheen, float(os.environ.get('SHEEN', '0.55'))), streak_all)
    col2 = mixc(nt, mth(nt, 'MINIMUM', sh, 1.0), col, lin(sheen_col))
    pb = node(nt, 'ShaderNodeBsdfPrincipled'); link(nt, col2, pb.inputs['Base Color']); pb.inputs['Roughness'].default_value = 0.38
    pb.inputs['Specular IOR Level'].default_value = 0.35
    tb = node(nt, 'ShaderNodeBsdfToon', component='DIFFUSE'); link(nt, col2, tb.inputs['Color']); tb.inputs['Size'].default_value = 0.65; tb.inputs['Smooth'].default_value = 0.12
    mx = node(nt, 'ShaderNodeMixShader'); mx.inputs[0].default_value = 0.45; link(nt, pb.outputs[0], mx.inputs[1]); link(nt, tb.outputs[0], mx.inputs[2])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, mx.outputs[0], o.inputs['Surface']); return m

# ============================================================== tattoo texture (fine-line crescent + star), made with numpy
def make_tattoo_png(path):
    N = 512; yy, xx = np.mgrid[0:N, 0:N].astype(np.float32) / N
    a = np.zeros((N, N), np.float32)
    def ring(cx, cy, r, w): return np.clip(1 - np.abs(np.hypot(xx - cx, yy - cy) - r) / w, 0, 1)
    def disk(cx, cy, r): return np.hypot(xx - cx, yy - cy) < r
    cres = ring(0.42, 0.52, 0.22, 0.012) * (~disk(0.52, 0.46, 0.2))
    inner = ring(0.52, 0.46, 0.2, 0.012) * disk(0.42, 0.52, 0.22)
    a = np.maximum(cres, inner)
    # 4-point star
    sx, sy = 0.74, 0.3
    for ang in (0, 90):
        th = math.radians(ang); dx = (xx - sx) * math.cos(th) + (yy - sy) * math.sin(th); dy = -(xx - sx) * math.sin(th) + (yy - sy) * math.cos(th)
        a = np.maximum(a, np.clip(1 - np.abs(dy) / (0.010 * np.clip(1 - np.abs(dx) / 0.09, 0, 1) + 1e-4), 0, 1) * (np.abs(dx) < 0.09))
    a = np.maximum(a, ring(0.66, 0.66, 0.012, 0.008))   # tiny dot
    img = np.ones((N, N, 4), np.float32); img[..., 3] = np.clip(a, 0, 1)
    im = bpy.data.images.new('tattoo_cs.png', N, N, alpha=True); im.pixels.foreach_set(img.ravel())
    im.filepath_raw = path; im.file_format = 'PNG'; im.save()

# ============================================================== main build
def build(npz=None, hair=True, clothes=True, rig=True):
    D = np.load(npz or os.environ.get('NPZ', os.path.join(HERE, 'girl_base.npz')))
    tp = os.path.join(HERE, 'tex', 'tattoo_cs.png')
    if not os.path.exists(tp): os.makedirs(os.path.dirname(tp), exist_ok=True); make_tattoo_png(tp)
    V = D['V'].astype(np.float64); Fb = D['F']; eL, eR, er = D['eL'], D['eR'], float(D['er'])
    keyn = [str(k) for k in D['keynames']]; K = {k: D['K_' + k].astype(np.float64) for k in keyn}
    teethU, teethL, tongue = D['F_helper-upper-teeth'], D['F_helper-lower-teeth'], D['F_helper-tongue']
    # ---- keep only body + mouth parts
    allF = [Fb, teethU, teethL, tongue]
    used = np.unique(np.concatenate([f.ravel() for f in allF])); rm = -np.ones(len(V), int); rm[used] = np.arange(len(used))
    Vk = V[used]; Kk = {k: K[k][used] for k in keyn}
    faces = np.concatenate([rm[f] for f in allF]); mat_idx = np.concatenate([np.full(len(f), i) for i, f in enumerate(allF)])
    CH.update(V=V, K=K, rm=rm, used=used, eL=eL, eR=eR, er=er, D=D)
    SK = skin_mat(); TEETH = surf('girl_teeth', base=lin('#ece6e2'), toon=0.5, rough=0.35, spec=0.3)
    MOUTH = surf('girl_mouth', base=lin('#5a2a2c'), toon=0.6, rough=0.5, spec=0.2)
    TONG = surf('girl_tongue', base=lin('#b8656a'), toon=0.5, rough=0.4, spec=0.3)
    body = mesh_obj('girl_body', Vk, faces, SK, smooth=True)
    for mm in (TEETH, TEETH, TONG, MOUTH): body.data.materials.append(mm)
    mi = mat_idx.copy(); mi[mi == 2] = 1; mi[mi == 3] = 2
    # mouth interior (rays along the normal hit the head again) -> dark material
    me = body.data; me.update()
    nrm = np.array([v.normal for v in me.vertices]); tris = np.array([t.vertices[:] for t in me.loop_triangles]) if me.loop_triangles else None
    me.calc_loop_triangles(); tris = np.array([t.vertices[:] for t in me.loop_triangles]); tri_poly = np.array([t.polygon_index for t in me.loop_triangles])
    bvh = BVHTree.FromPolygons([tuple(v) for v in Vk], [tuple(f) for f in faces[:len(Fb)]])
    mouthc = np.array([0, Vk[:, 1].min(), 0]); mz = float(D['mouth'][2])
    inner = np.zeros(len(Vk), bool)
    for i, (p, n) in enumerate(zip(Vk, nrm)):
        if abs(p[0]) < 0.035 and (eL[2] - 0.085) < p[2] < (eL[2] - 0.02) and p[1] < eL[1] + 0.04:
            h = bvh.ray_cast(Vector(p) + Vector(n) * 0.0008, Vector(n), 0.06)
            if h[0] is not None: inner[i] = True
    pin = np.array([inner[f].mean() > 0.5 for f in faces[:len(Fb)]])
    mi[:len(Fb)][pin] = 3
    me.polygons.foreach_set('material_index', mi.tolist())
    # ---- skin attributes
    def ell(c, r):
        d = (((Vk - c) / r) ** 2).sum(1); return np.clip(1.5 - 1.5 * d, 0, 1).astype(np.float32)
    # lips = vertices the pucker unit moves most (robust, follows the morph), soft-edged
    pk = np.linalg.norm(Kk['pucker'], axis=1); lip = smooth((pk / pk.max() - float(os.environ.get('LIP_T0', '0.6'))) / 0.35)
    lip = (lip * (~inner) * (Vk[:, 1] < -0.10)).astype(np.float32)
    lipc = (Vk * lip[:, None]).sum(0) / lip.sum()
    under = np.maximum(ell(eL + [0.002, -0.006, -0.016], np.array([0.016, 0.02, 0.007])), ell(eR + [-0.002, -0.006, -0.016], np.array([0.016, 0.02, 0.007])))
    blush = np.maximum(ell(eL + [0.012, -0.01, -0.03], np.array([0.022, 0.03, 0.014])), ell(eR + [-0.012, -0.01, -0.03], np.array([0.022, 0.03, 0.014])))
    ntip = Vk[np.argmin(Vk[:, 1] + 10 * (np.abs(Vk[:, 0]) > 0.003) + 10 * (Vk[:, 2] < eL[2] - 0.06))]
    nose = ell(ntip, np.array([0.009, 0.01, 0.008]))
    CH['ntip'] = ntip; CH['lipc'] = lipc
    # tattoo coords on the back of the RIGHT hand (character right = -x)
    jn = [str(j) for j in D['jointnames']]; J = dict(zip(jn, D['joints']))
    wr = J['joint-r-hand']; kn = J['joint-r-finger-3-1']; ax = kn - wr; L_ = np.linalg.norm(ax); ax /= L_
    side = J['joint-r-finger-5-1'] - J['joint-r-finger-2-1']; side -= ax * (side @ ax); side /= np.linalg.norm(side)
    up = np.cross(ax, side)
    c = wr + ax * L_ * 0.55
    rel = Vk - c; u_ = rel @ side; v_ = rel @ ax; h_ = rel @ up
    # back of hand = the side facing +up (sign chosen so the palm is excluded); pick sign with more verts outward from the hand axis
    hand = (np.linalg.norm(rel, axis=1) < 0.06)
    sgn = 1.0 if np.mean(h_[hand] > 0) < 0.5 else 1.0
    S_ = 0.026
    tatuv = np.stack([0.5 + u_ / S_, 0.5 + v_ / S_, np.zeros_like(u_)], 1).astype(np.float32)
    tat = ((np.abs(u_) < S_) & (np.abs(v_) < S_) & (h_ * sgn > 0) & hand).astype(np.float32)
    CH['tat'] = dict(c=c, side=side, ax=ax, up=up)
    for nm, arr in (('lip', lip), ('under', under), ('blush', blush), ('nose', nose), ('tat', tat)):
        a = me.attributes.new(nm, 'FLOAT', 'POINT'); a.data.foreach_set('value', arr.astype(np.float32))
    a = me.attributes.new('tatuv', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', tatuv.ravel())
    # ---- shape keys
    body.shape_key_add(name='Basis', from_mix=False)
    for k in keyn:
        sk = body.shape_key_add(name=k, from_mix=False); sk.data.foreach_set('co', (Vk + Kk[k]).astype(np.float32).ravel())
        sk.slider_min = -0.5 if k.startswith('vis') else 0.0; sk.slider_max = 1.5
    sub = body.modifiers.new('subsurf', 'SUBSURF'); sub.levels = 1; sub.render_levels = 2
    CH['body'] = body; CH['Vk'] = Vk; CH['Kk'] = Kk; CH['keyn'] = keyn; CH['faces_body'] = faces[:len(Fb)]
    CH['tris'] = tris; CH['nrm'] = nrm
    return body

def attached(name, Vs, Fs, mat, key_pos, weights_from, solid=0.0, outline=0.0, subsurf=0):
    """separate mesh following the body: key_pos(PbodyKey)->positions for each shape key; shape keys driven by the body's"""
    o = mesh_obj(name, Vs, Fs, mat, smooth=True)
    body = CH['body']; Vk = CH['Vk']
    o.shape_key_add(name='Basis', from_mix=False)
    for k in CH['keyn']:
        P = key_pos(Vk + CH['Kk'][k], CH['V'] + CH['K'][k]); d = np.abs(P - Vs).max()
        if d < 1e-6: continue
        sk = o.shape_key_add(name=k, from_mix=False); sk.data.foreach_set('co', P.astype(np.float32).ravel())
        sk.slider_min = -0.5; sk.slider_max = 1.5
        fc = sk.driver_add('value'); dr = fc.driver; dr.type = 'AVERAGE'
        v = dr.variables.new(); v.type = 'SINGLE_PROP'; v.targets[0].id_type = 'KEY'; v.targets[0].id = body.data.shape_keys
        v.targets[0].data_path = 'key_blocks["%s"].value' % k
    bd = Binder(Vk, CH['tris']); bd.bind(Vk, Vs); tri_v, bc = bd.weights()
    CH.setdefault('attached', []).append((o, ('bary', tri_v, bc)))
    if solid:
        so = o.modifiers.new('solid', 'SOLIDIFY'); so.thickness = solid; so.offset = 0
    if subsurf:
        s = o.modifiers.new('subsurf', 'SUBSURF'); s.levels = subsurf; s.render_levels = subsurf
    if outline: add_outline(o, outline)
    return o

def build_face_details():
    D = CH['D']; V = CH['V']; K = CH['K']; rm = CH['rm']; body = CH['body']; Vk = CH['Vk']; eL, eR = CH['eL'], CH['eR']
    INK = ink_mat()
    # ---- eyeballs
    EYE = eye_mat(); eyes = []
    # eyeball: centred behind the lid opening (mean of the upper/lower margin rows), radius reaching the margin
    centres = {}; rts = []
    for sd_, c_ in (('l', eL), ('r', eR)):
        rows = []
        for h in ('2', '1'):
            G_ = grid_from_strip(D['F_helper-%s-eyelashes-%s' % (sd_, h)])
            if np.linalg.norm(V[G_[0]] - c_, axis=1).mean() > np.linalg.norm(V[G_[-1]] - c_, axis=1).mean(): G_ = G_[::-1]
            rows.append(V[G_[0]])
        op = np.vstack(rows).mean(0)
        cc = np.array([op[0], c_[1], op[2]]) + np.array([0, float(os.environ.get('EYE_BACK', '0.0')), 0])
        centres[sd_] = cc; rts.append(np.linalg.norm(np.vstack(rows) - cc, axis=1).mean())
    er = (np.mean(rts) - 0.0005) * float(os.environ.get('EYEBALL', '1.0')); CH['er_fit'] = er
    eL = centres['l']; eR = centres['r']; CH['eyeC'] = (eL, eR)
    for nm, c in (('girl_eye_L', eL), ('girl_eye_R', eR)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=er, location=tuple(c))
        e = bpy.context.object; e.name = nm; e.data.materials.append(EYE); bpy.ops.object.shade_smooth(); eyes.append(e)
        e.rotation_euler = (0, 0, math.radians(float(os.environ.get('EYE_OUT', '-4')) * (1 if c[0] > 0 else -1)))
    CH['eyes'] = eyes
    # ---- lash lines: lie ON the lid skin along the margin (helper root row = lid margin), bound to the body so they blink with it
    Fbody = CH['faces_body']; tris = CH['tris']
    bvh0 = BVHTree.FromPolygons([tuple(v) for v in Vk], [tuple(t) for t in tris])
    def lash(Fh, upper, s):
        G = grid_from_strip(Fh); c = eL if s > 0 else eR
        if np.linalg.norm(V[G[0]] - c, axis=1).mean() > np.linalg.norm(V[G[-1]] - c, axis=1).mean(): G = G[::-1]
        root = G[0]; o_ = np.argsort(V[root, 0] * s); R = V[root[o_]]
        # resample the margin to 24 points along its length
        seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=1))]; ts = np.linspace(0, seg[-1], 24)
        R = np.stack([np.interp(ts, seg, R[:, i]) for i in range(3)], 1); n = len(R); t = np.linspace(0, 1, n)
        LS = float(os.environ.get('LASH', '1.5'))
        if upper:
            th = (0.0010 + 0.0021 * smooth((t - 0.1) / 0.9)) * LS; push_in = 0.0004
        else:
            th = (0.00025 + 0.0005 * smooth((t - 0.45) / 0.55)) * LS; push_in = 0.0002
        inner = []; outer = []
        def front_hit(p, dz):
            h = bvh0.ray_cast(Vector((p[0], p[1] - 0.05, p[2] + dz)), Vector((0, 1, 0)), 0.2)
            return np.array(h[0]), np.array(h[1])
        for i in range(n):
            loc, nn = front_hit(R[i], 0.0006 if upper else -0.0004)
            vdir = np.array([0, 0, 1.0 if upper else -1.0]); ut = vdir - nn * (vdir @ nn); ut /= np.linalg.norm(ut)
            inner.append(loc + nn * 0.00035 - ut * push_in); outer.append(loc + nn * 0.00045 + ut * th[i])
        inner = np.array(inner); outer = np.array(outer)
        if upper:   # outer-corner wing: continues the line outward and slightly up, tapering to a point
            tg = R[-1] - R[-4]; tg /= np.linalg.norm(tg); wing = []
            for k, f in enumerate((0.35, 0.7, 1.0)):
                p = outer[-1] * 0.5 + inner[-1] * 0.5 + tg * 0.0045 * f + np.array([0, 0, 0.0012]) * f
                loc, nn = front_hit(p, 0.0)
                w = th[-1] * (1 - f) * 0.9 + 0.00015
                inner = np.vstack([inner, loc + nn * 0.0004 - np.array([0, 0, w * 0.5])]); outer = np.vstack([outer, loc + nn * 0.0004 + np.array([0, 0, w * 0.5])])
        P0 = np.empty((len(inner) * 2, 3)); P0[0::2] = inner; P0[1::2] = outer
        Fq = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(P0) // 2 - 1)]
        bd = Binder(Vk, tris); bd.bind(Vk, P0)
        return attached('girl_lash_%s%s' % ('up' if upper else 'lo', 'L' if s > 0 else 'R'), P0, Fq, INK, lambda Pb, Pf, bd=bd: bd.eval(Pb), None, solid=0.0003)
    for s in (1, -1):
        sd = 'l' if s > 0 else 'r'
        lash(D['F_helper-%s-eyelashes-2' % sd], True, s); lash(D['F_helper-%s-eyelashes-1' % sd], False, s)
    # ---- brows: drawn onto the face by ray casting from the front, then bound to the surface
    Fbody = CH['faces_body']; tris = CH['tris']
    binder_tris = tris
    bvh = BVHTree.FromPolygons([tuple(v) for v in Vk], [tuple(t) for t in tris])
    def proj(x, z, off=0.0006):
        h = bvh.ray_cast(Vector((x, -0.4, z)), Vector((0, 1, 0)), 1.0)
        return np.array(h[0]) + np.array(h[1]) * off, np.array(h[1])
    BR = dict(inner=float(os.environ.get('BR_IN', '0.0075')), outer=float(os.environ.get('BR_OUT', '0.05')),
              z0=float(os.environ.get('BR_Z', '0.0158')), arch=float(os.environ.get('BR_ARCH', '0.0058')),
              w=float(os.environ.get('BR_W', '0.0066')), tail_drop=float(os.environ.get('BR_TAIL', '0.0065')))
    BROW = brow_mat()
    def brow(s, gap=None):
        c = eL if s > 0 else eR
        n = 22; P = []; Wd = []
        for k in range(n):
            t = k / (n - 1)
            x = s * (BR['inner'] + (BR['outer'] - BR['inner']) * t)
            # straight inner half, soft arch peak at ~65%, tail drops
            z = c[2] + BR['z0'] + BR['arch'] * math.sin(math.pi * min(t / 0.65, 1) * 0.5) - BR['tail_drop'] * max(0, (t - 0.65) / 0.35) ** 1.5
            P.append((x, z)); Wd.append(BR['w'] * (1 - 0.72 * smooth((t - 0.45) / 0.55)) * (0.85 + 0.15 * smooth(t / 0.15)))
        segs = [(0, n)] if gap is None else [(0, gap[0]), (gap[1], n)]
        objs = []
        for a, b in segs:
            Cv = []; Sv = []
            for k in range(a, b):
                x, z = P[k]; p, nn = proj(x, z); Cv.append(p)
            Cv = np.array(Cv)
            for i in range(len(Cv)):
                tg = Cv[min(i + 1, len(Cv) - 1)] - Cv[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
                _, nn = proj(P[a + i][0], P[a + i][1]); sd = np.cross(nn, tg); sd /= np.linalg.norm(sd)
                if sd[2] < 0: sd = -sd
                Sv.append(sd)
            AC = 5
            Vs, Fs = ribbon_mesh(Cv, Wd[a:b], np.array(Sv), across=AC)
            bu_ = np.tile(np.linspace(0, 1, AC), len(Cv)); bt_ = np.repeat(np.linspace(a / (n - 1), (b - 1) / (n - 1), len(Cv)), AC)
            # re-project every vertex onto the skin so wide brows hug the forehead
            Vs = np.array([np.array(bvh.find_nearest(Vector(v))[0]) + np.array(bvh.find_nearest(Vector(v))[1]) * 0.0006 for v in Vs])
            bd = Binder(Vk, binder_tris); bd.bind(Vk, Vs)
            ob = attached('girl_brow_%s%d' % ('L' if s > 0 else 'R', a), Vs, Fs, BROW, lambda Pb, Pf, bd=bd: bd.eval(Pb), None)
            for nm_, arr_ in (('bu', bu_), ('bt', bt_)):
                at_ = ob.data.attributes.new(nm_, 'FLOAT', 'POINT'); at_.data.foreach_set('value', arr_.astype(np.float32))
            objs.append(ob)
        return objs
    gap = tuple(int(x) for x in os.environ.get('BR_GAP', '7,9').split(','))
    brow(-1); brow(1, gap=gap)                       # scar gap in HER LEFT brow (+x, viewer right)
    # ---- scar: thin diagonal slash through her left brow (+x), skin-coloured raised line with a darker core
    SC = surf('girl_scar', base=lin('#b86e6a'), toon=0.4, rough=0.45, spec=0.25)
    t0 = (gap[0] + gap[1]) / 2 / 21
    sx = BR['inner'] + (BR['outer'] - BR['inner']) * t0
    scz = eL[2] + BR['z0'] + BR['arch'] * math.sin(math.pi * min(t0 / 0.65, 1) * 0.5)
    ang = math.radians(float(os.environ.get('SCAR_ANG', '24'))); ln = float(os.environ.get('SCAR_LEN', '0.024'))
    Cv = []; Wd = []; Sv = []
    for k in range(12):
        t = k / 11 - 0.42
        x = sx + math.sin(ang) * ln * t; z = scz + math.cos(ang) * ln * t
        p, nn = proj(x, z, 0.0003); Cv.append(p); Wd.append(0.0017 * (1 - abs(t * 1.6) ** 2) + 0.0003)
    Cv = np.array(Cv)
    for i in range(len(Cv)):
        tg = Cv[min(i + 1, len(Cv) - 1)] - Cv[max(i - 1, 0)]; tg /= np.linalg.norm(tg)
        nn = np.array(bvh.find_nearest(Vector(Cv[i]))[1]); sd = np.cross(nn, tg); Sv.append(sd / np.linalg.norm(sd))
    Vs, Fs = ribbon_mesh(Cv, Wd, np.array(Sv), across=3)
    bd = Binder(Vk, binder_tris); bd.bind(Vk, Vs)
    attached('girl_scar', Vs, Fs, SC, lambda Pb, Pf: bd.eval(Pb), None)
    CH['bvh_face'] = bvh; CH['proj'] = proj

if __name__ == '__main__':
    L.reset(); build(); build_face_details()
    if os.environ.get('SAVE'): bpy.ops.wm.save_as_mainfile(filepath=os.environ['SAVE'])

# ============================================================== hair
def sph(az, el):
    a, e = math.radians(az), math.radians(el)
    return np.array([math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)])
def slerp(a, b, t):
    a = a / np.linalg.norm(a); b = b / np.linalg.norm(b); om = math.acos(np.clip(a @ b, -1, 1))
    if om < 1e-6: return a
    return (math.sin((1 - t) * om) * a + math.sin(t * om) * b) / math.sin(om)

def build_hair():
    Vk = CH['Vk']; tris = CH['tris']; eL = CH['eL']
    bvh = BVHTree.FromPolygons([tuple(v) for v in Vk], [tuple(t) for t in tris]); CH['bvh_body'] = bvh
    Hc = np.array([0.0, float(os.environ.get('HCY', '-0.045')), float(os.environ.get('HCZ', '0.655'))]); CH['Hc'] = Hc
    def surf_pt(d):
        h = bvh.ray_cast(Vector(Hc + d * 0.4), Vector(-d), 0.4)
        return np.array(h[0]), np.array(h[1])
    def push(p, off):
        p = Vector(p)
        for _ in range(3):
            loc, n, i, dd = bvh.find_nearest(p, 0.08)
            if loc is None: break
            if (p - loc).dot(n) < off: p = loc + n * off
            else: break
        return np.array(p)
    rng = np.random.RandomState(int(os.environ.get('HSEED', '5')))
    HAIR = hair_mat('girl_hair', '#17181c', '#79808c'); WHITE = hair_mat('girl_hair_white', '#d9d9dd', '#ffffff', band=False)
    ZEND = float(os.environ.get('HZEND', '0.39'))
    d_front = np.array([0, -1, float(os.environ.get('PART_FRONT', '0.62'))]); d_front /= np.linalg.norm(d_front)
    d_top = np.array([0, 0.05, 1.0]); d_crown = np.array([0, 1, 0.55]); d_crown /= np.linalg.norm(d_crown)
    def part_dir(p):
        return slerp(d_front, d_top, p / 0.5) if p < 0.5 else slerp(d_top, d_crown, (p - 0.5) / 0.5)
    allV = []; allF = []; attrs = {k: [] for k in ('hu', 'hv', 'hid', 'hz', 'hang', 'az')}; matidx = []
    K = 8   # ring resolution
    def clump(az, layer, width, thick=0.0042, zend=ZEND, white=False, az_f=None, el_f=None, el_mid=None, part=None, wisp=False):
        s = 1 if az >= 0 else -1; a = abs(az)
        p = part if part is not None else min(0.95, 0.06 + a / 180 * 0.9)
        d0 = part_dir(p) + np.array([s * 0.018, 0, 0]); d0 /= np.linalg.norm(d0)
        if az_f is None:
            if a < 48: az_f = s * (float(os.environ.get('FRONT_AZF', '34')) + a * 0.2)
            elif s < 0 and 52 <= a <= 108 and os.environ.get('TUCK', '1') == '1': az_f = s * (114 + (a - 52) * 0.35)
            else: az_f = az
        if el_f is None:
            el_f = 9.0 if abs(az_f) < 60 else (0.0 if abs(az_f) < 120 else -14.0)
            if s < 0 and 110 <= abs(az_f) <= 135: el_f = 14.0     # tucked strands pass above/behind the ear
        if el_mid is None: el_mid = max(el_f + 20, 30 if a < 48 else 28)
        if a < 48 and not white: el_mid = float(os.environ.get('FRONT_ELMID', '20')) + a * 0.15
        dm = sph(az if a > 24 else s * 24, el_mid); df = sph(az_f, el_f)
        off = float(os.environ.get('HOFF', '0.0055')) + 0.0028 * layer
        P = []
        for k in range(14):
            t = k / 13
            d = slerp(d0, dm, t / 0.5) if t < 0.5 else slerp(dm, df, (t - 0.5) / 0.5)
            lift = float(os.environ.get('HLIFT', '0.006')) * max(0.0, d[2]) ** 1.5
            q, n = surf_pt(d); P.append(push(q + n * (off + lift), off + lift))
        P = np.array(P)
        last = P[-1].copy(); outd = np.array([last[0] - Hc[0], last[1] - Hc[1], 0]); outd /= np.linalg.norm(outd) + 1e-9
        nh = 22; zt = zend + rng.uniform(-0.008, 0.008)
        H = []
        for k in range(1, nh + 1):
            t = k / nh; z = last[2] + (zt - last[2]) * t
            HF = float(os.environ.get('HFLARE', '1.8'))
            fl = HF * ((0.007 + 0.002 * layer) * math.sin(math.pi * min(t * 1.4, 1.0)) + 0.012 * t * (1 if abs(az_f) > 60 else 0.4))
            q = np.array([last[0], last[1], z]) + outd * fl
            if abs(az_f) < 60:   # face-framing clumps: hug the cheek line instead of flaring out
                q -= outd * fl * 0.7; q += np.array([-s * 0.006 * smooth(t / 0.5), -0.004 * t, 0])
            if wisp: q += np.array([-s * 0.004 * math.sin(t * 2.5), -0.002 * t, 0])
            H.append(push(q, off + 0.0015))
        H = np.array(H)
        # smooth the hanging part a little
        C = np.vstack([P, H])
        for _ in range(2): C[1:-1] = C[1:-1] * 0.5 + (C[:-2] + C[2:]) * 0.25
        n = len(C); hv = np.linspace(0, 1, n); base = len(allV); hid = rng.rand()
        for i in range(n):
            T = C[min(i + 1, n - 1)] - C[max(i - 1, 0)]; T /= np.linalg.norm(T)
            No = C[i] - np.array([Hc[0], Hc[1], C[i][2] if i >= len(P) else Hc[2]]); No /= np.linalg.norm(No) + 1e-9
            Sd = np.cross(T, No); Sd /= np.linalg.norm(Sd) + 1e-9; Nn = np.cross(Sd, T)
            t = hv[i]
            taper = 1 - 0.88 * smooth((t - 0.72) / 0.28)
            rootf = 0.55 + 0.45 * smooth(t / 0.12)
            onscalp = 1.0 - smooth((i - len(P) + 4) / 6.0)
            w = width * taper * (0.92 + 0.16 * math.sin(t * 7 + hid * 6)) * (1 + 0.35 * onscalp); th = thick * taper * rootf * (1 - 0.35 * onscalp)
            for j in range(K):
                ang = 2 * math.pi * j / K
                c_, s_ = math.cos(ang), math.sin(ang)
                bulge = th * (0.5 * s_ if s_ > 0 else 0.35 * s_)
                allV.append(C[i] + Sd * (w / 2) * c_ + Nn * bulge)
                attrs['hu'].append(0.5 + 0.5 * c_); attrs['hv'].append(t); attrs['hid'].append(hid); attrs['hz'].append(C[i][2])
                attrs['hang'].append(0.0 if i < len(P) - 2 else smooth((i - len(P) + 2) / 4)); attrs['az'].append(az_f)
        for i in range(n - 1):
            for j in range(K):
                a_ = base + i * K + j; b_ = base + i * K + (j + 1) % K
                allF.append((a_, b_, b_ + K, a_ + K)); matidx.append(1 if white else 0)
        # caps
        allF.append(tuple(base + j for j in range(K))[::-1]); matidx.append(1 if white else 0)
        allF.append(tuple(base + (n - 1) * K + j for j in range(K))); matidx.append(1 if white else 0)
    # --- main mass: two layers of clumps all round the head
    STEP = float(os.environ.get('HSTEP', '11'))
    for layer, (st, w) in enumerate(((8.0, 0.036), (13.5, 0.033))):
        a = st
        while a <= 180.01:
            for s in (1, -1):
                if a >= 179.9 and s < 0: continue
                az = s * min(a + rng.uniform(-1.5, 1.5), 180)
                clump(az, layer, w * rng.uniform(0.85, 1.1), zend=ZEND + (0.006 if a > 120 else 0) + rng.uniform(-0.01, 0.006))
            a += STEP
    # --- face-framing front strands (outer layer)
    for az, w, ze in ((34, 0.018, ZEND - 0.01), (44, 0.02, ZEND - 0.005), (-38, 0.016, ZEND - 0.012), (-46, 0.018, ZEND - 0.006), (26, 0.014, ZEND)):
        clump(az, 2, w, thick=0.0034, zend=ze)
    # --- the white streak: from the part on her right (-x), framing the face in front of the ear (as in the concept)
    SA = float(os.environ.get('STREAK_AZ', '-27'))
    SF = float(os.environ.get('STREAK_AZF', '-41'))
    clump(SA, float(os.environ.get('STREAK_LAYER', '2.6')), float(os.environ.get('STREAK_W', '0.0078')), thick=0.003, zend=ZEND - 0.02, white=True, az_f=SF, el_f=12.0, part=float(os.environ.get('STREAK_PART', '0.24')), el_mid=float(os.environ.get('STREAK_ELMID', '30')))
    # --- thin black wisps crossing in front of the streak near the cheek
    clump(-31, 4, 0.006, thick=0.0018, zend=ZEND + 0.07, az_f=-42.0, el_f=2.0, part=0.08, wisp=True)
    clump(36, 4, 0.006, thick=0.0018, zend=ZEND + 0.08, az_f=40.0, el_f=2.0, part=0.08, wisp=True)
    Vh = np.array(allV)
    o = mesh_obj('girl_hair', Vh, allF, HAIR, smooth=True); o.data.materials.append(WHITE)
    o.data.polygons.foreach_set('material_index', matidx)
    for k, arr in attrs.items():
        at = o.data.attributes.new(k, 'FLOAT', 'POINT'); at.data.foreach_set('value', np.array(arr, np.float32))
    sub = o.modifiers.new('subsurf', 'SUBSURF'); sub.levels = 1; sub.render_levels = 1
    add_outline(o, float(os.environ.get('HAIR_OUTL', '0.0006')))
    # --- dark scalp cap under the hair (skin hidden at the part and between clumps)
    CAP = surf('girl_scalp', base=lin('#141417'), toon=0.6, rough=0.7, spec=0.1)
    Fb = CH['faces_body']; Vb = Vk
    rel = Vb - Hc; az_v = np.degrees(np.arctan2(rel[:, 0], -rel[:, 1])); el_v = np.degrees(np.arctan2(rel[:, 2], np.hypot(rel[:, 0], rel[:, 1])))
    hl = np.interp(np.abs(az_v), [0, 30, 60, 95, 130, 180], [44, 40, 26, 22, 0, -22])
    ins = el_v > hl
    fsel = [f for f in Fb if ins[list(f)].all()]
    u = np.unique(np.array(fsel).ravel()); rmp = -np.ones(len(Vb), int); rmp[u] = np.arange(len(u))
    cap = mesh_obj('girl_scalp', Vb[u] + CH['nrm'][u] * 0.0012, rmp[np.array(fsel)], CAP, smooth=True)
    CH['hair'] = o; CH['scalp'] = cap; CH['scalp_idx'] = u
    return o

# ============================================================== clothes (clipped offset shells of the body -> clean curved edges)
def clip_mesh(tris, g):
    """keep the part of a triangle mesh where g>=0; new verts on cut edges. returns (src list of (a,b,t)), faces"""
    vid = {}; src = []
    def V_(a, b=None, t=0.0):
        key = (a,) if b is None else (min(a, b), max(a, b))
        if key not in vid:
            vid[key] = len(src)
            if b is None: src.append((a, a, 0.0))
            else:
                if a > b: a, b = b, a
                tt = g[a] / (g[a] - g[b]); src.append((a, b, float(tt)))
        return vid[key]
    out = []
    for tri in tris:
        gv = g[list(tri)]
        if (gv >= 0).all(): out.append(tuple(V_(i) for i in tri)); continue
        if (gv < 0).all(): continue
        poly = []
        for k in range(3):
            a, b = tri[k], tri[(k + 1) % 3]
            if g[a] >= 0: poly.append(V_(a))
            if (g[a] >= 0) != (g[b] >= 0): poly.append(V_(a, b))
        if len(poly) >= 3: out.append(tuple(poly))
    return src, out
def interp_src(src, A):
    a = np.array([s[0] for s in src]); b = np.array([s[1] for s in src]); t = np.array([s[2] for s in src])
    shp = (-1,) + (1,) * (A.ndim - 1)
    return A[a] * (1 - t).reshape(shp) + A[b] * t.reshape(shp)

def body_weights_dense():
    D = CH['D']; rm = CH['rm']; n = len(CH['Vk'])
    names = [str(b) for b in D['wbones']]; W = np.zeros((n, len(names)), np.float32); o = 0
    for bi, (b, cnt) in enumerate(zip(names, D['wcount'])):
        idx = D['widx'][o:o + cnt]; val = D['wval'][o:o + cnt]; o += cnt
        # widx is in npz vertex space; map to kept-body space
        m = idx >= 0; ii = rm[idx[m]]; ok = ii >= 0; W[ii[ok], bi] = val[m][ok]
    return names, W

def build_clothes():
    Vk = CH['Vk']; tris = CH['tris']; nrm = CH['nrm']; D = CH['D']
    jn = [str(j) for j in D['jointnames']]; J = dict(zip(jn, D['joints']))
    names, W = body_weights_dense(); CH['wnames'] = names; CH['Wd'] = W
    col = {n: i for i, n in enumerate(names)}
    arm = sum(W[:, col[b]] for b in names if any(b.startswith(p) for p in ('upperarm', 'lowerarm', 'hand', 'index', 'middle', 'ring', 'pinky', 'thumb')))
    head = W[:, col['head']] + W[:, col['neck_01']] if 'neck_01' in col else W[:, col['head']]
    btris = tris[np.isin(np.arange(len(tris)), np.arange(len(tris)))]
    # keep only body triangles (not teeth/tongue): those whose polygon is in the body face range
    nb = len(CH['faces_body']); me = CH['body'].data
    tp = np.array([t.polygon_index for t in me.loop_triangles]); btris = tris[tp < nb]
    btris = btris[np.array([me.polygons[p].material_index for p in tp[tp < nb]]) == 0]
    x, y, z = Vk[:, 0], Vk[:, 1], Vk[:, 2]
    nk = J['joint-neck']; clav = J['joint-l-clavicle']; pel = J['joint-pelvis']
    # crew neckline: low in front, higher at the back
    th = np.arctan2(x, -(y - nk[1]))
    zf = clav[2] + float(os.environ.get('NECK_DZ', '0.022')); zb = clav[2] + 0.05
    zcut = zf + (zb - zf) * (1 - np.cos(th)) / 2
    g_neck = (zcut - z) * 30
    g_arm = np.full(len(Vk), 1e3)
    for sgn, sfx in ((1, 'l'), (-1, 'r')):
        S0 = J['joint-%s-shoulder' % sfx] + np.array([-sgn * float(os.environ.get('ARM_IN', '0.016')), 0, 0])
        nn = np.array([sgn * 1.0, 0, float(os.environ.get('ARM_TILT', '0.38'))]); nn /= np.linalg.norm(nn)
        g_arm = np.minimum(g_arm, -((Vk - S0) @ nn) * 30)
    g_hem = (z - (pel[2] + 0.07)) * 30
    g_top = np.minimum(np.minimum(g_neck, g_arm), g_hem)
    TOP = surf('girl_top', base=lin('#101012'), toon=0.55, rough=0.8, spec=0.12, sheen=0.35)
    def shell(name, g, off, mat, thick, smooth_it=3):
        src, Fo = clip_mesh(btris, g)
        P = interp_src(src, Vk); N = interp_src(src, nrm); N /= np.linalg.norm(N, axis=1, keepdims=True)
        Wn = interp_src(src, W)
        P = P + N * off
        # light laplacian smoothing (fabric bridges skin detail); boundary kept
        nbm = collections.defaultdict(set)
        for f in Fo:
            for i in range(len(f)): nbm[f[i]].add(f[(i + 1) % len(f)]); nbm[f[(i + 1) % len(f)]].add(f[i])
        E = collections.Counter()
        for f in Fo:
            for i in range(len(f)): a, b = f[i], f[(i + 1) % len(f)]; E[(min(a, b), max(a, b))] += 1
        bnd = set([a for (a, b), c in E.items() if c == 1] + [b for (a, b), c in E.items() if c == 1])
        for _ in range(smooth_it):
            Pn = P.copy()
            for v, ns in nbm.items():
                if v in bnd: continue
                Pn[v] = P[v] * 0.5 + np.mean([P[w] for w in ns], 0) * 0.5
            P = Pn
        # boundary loop smoothing along the edge (removes stair-steps)
        for _ in range(4):
            Pn = P.copy()
            for v in bnd:
                bn = [w for w in nbm[v] if w in bnd]
                if len(bn) == 2: Pn[v] = P[v] * 0.5 + (P[bn[0]] + P[bn[1]]) * 0.25
            P = Pn
        o = mesh_obj(name, P, Fo, mat, smooth=True)
        so = o.modifiers.new('solid', 'SOLIDIFY'); so.thickness = thick; so.offset = 1; so.use_rim = True
        s = o.modifiers.new('subsurf', 'SUBSURF'); s.levels = 1; s.render_levels = 2
        CH.setdefault('cloth', []).append((o, Wn))
        add_outline(o, 0.0011)
        return o
    top = shell('girl_top', g_top, float(os.environ.get('TOP_OFF', '0.0032')), TOP, 0.0015, smooth_it=4)
    # slim black trousers + dark shoes so the full body is dressed
    PANTS = surf('girl_pants', base=lin('#16161a'), toon=0.55, rough=0.85, spec=0.1, sheen=0.25)
    ank = J['joint-l-ankle']
    g_p = np.minimum((pel[2] + 0.10 - z) * 30, (z - (ank[2] + 0.03)) * 30); g_p = np.minimum(g_p, (0.05 - arm) * 2)
    shell('girl_pants', g_p, 0.004, PANTS, 0.0015, smooth_it=3)
    SHOE = surf('girl_shoes', base=lin('#202024'), toon=0.5, rough=0.5, spec=0.3)
    g_s = (ank[2] + 0.045 - z) * 30
    shell('girl_shoes', g_s, 0.006, SHOE, 0.003, smooth_it=4)
    # hide skin that is fully under clothing (mask modifier, non-destructive)
    hidden = (g_top > 0.6) | (g_p > 0.6) | (g_s > 0.3)
    vg = CH['body'].vertex_groups.new(name='skin_visible'); vg.add([int(i) for i in np.where(~hidden)[0]], 1.0, 'REPLACE')
    mk = CH['body'].modifiers.new('hide_under_clothes', 'MASK'); mk.vertex_group = 'skin_visible'
    CH['body'].modifiers.move(len(CH['body'].modifiers) - 1, 0)
    return top

# ============================================================== rig
HAIR_CHAINS = [-160.0, -118.0, -78.0, -46.0, 46.0, 78.0, 118.0, 160.0, 180.0]
def build_rig():
    import json
    D = CH['D']; jn = [str(j) for j in D['jointnames']]; J = dict(zip(jn, D['joints']))
    R = json.load(open(os.path.join(HERE, 'rig_game_engine.json')))
    sc = bpy.context.scene
    ad = bpy.data.armatures.new('girl_rig'); arm = bpy.data.objects.new('girl_rig', ad); sc.collection.objects.link(arm)
    ad.display_type = 'OCTAHEDRAL'; arm.show_in_front = True
    bpy.context.view_layer.objects.active = arm; arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    eb = ad.edit_bones
    for name, b in R.items():
        jp = lambda h: Vector(J[h['cube_name']]) if 'cube_name' in h else Vector(h['default_position'])
        e = eb.new(name); e.head = jp(b['head']); e.tail = jp(b['tail'])
        if (e.tail - e.head).length < 1e-4: e.tail = e.head + Vector((0, 0, 0.02))
        e.roll = b.get('roll', 0.0)
    for name, b in R.items():
        if b.get('parent'): eb[name].parent = eb[b['parent']]; eb[name].use_connect = False
    head = eb['head']
    eC = CH.get('eyeC', (CH['eL'], CH['eR']))
    look = eb.new('eyes_look'); look.head = Vector((0, eC[0][1] - 0.45, eC[0][2])); look.tail = look.head + Vector((0, 0, 0.03)); look.parent = eb['Root']
    for sfx, c in (('L', eC[0]), ('R', eC[1])):
        e = eb.new('eye_' + sfx); e.head = Vector(c); e.tail = Vector(c) + Vector((0, -0.025, 0)); e.parent = head; e.use_deform = False
        t = eb.new('eye_target_' + sfx); t.head = Vector((c[0], c[1] - 0.45, c[2])); t.tail = t.head + Vector((0, 0, 0.015)); t.parent = look; t.use_deform = False
    look.use_deform = False
    # hair chains (3 bones each), hanging from about ear level to the tips
    Hc = CH['Hc']; hv = CH['hair'].data
    ztop = Hc[2] - 0.02; zend = float(os.environ.get('HZEND', '0.39'))
    for k, az in enumerate(HAIR_CHAINS):
        d = sph(az, 0); r = 0.095
        prev = head
        for i in range(3):
            z0 = ztop + (zend - ztop) * i / 3; z1 = ztop + (zend - ztop) * (i + 1) / 3
            b = eb.new('hair_%d_%d' % (k, i)); b.head = Vector((Hc[0] + d[0] * r, Hc[1] + d[1] * r, z0)); b.tail = Vector((Hc[0] + d[0] * r, Hc[1] + d[1] * r, z1))
            b.parent = prev; b.use_connect = (i > 0); prev = b
    bpy.ops.object.mode_set(mode='OBJECT')
    # eye tracking
    for sfx in ('L', 'R'):
        pb = arm.pose.bones['eye_' + sfx]; c = pb.constraints.new('DAMPED_TRACK'); c.target = arm; c.subtarget = 'eye_target_' + sfx; c.track_axis = 'TRACK_Y'
    arm['hair_sway'] = 1.0; arm['hair_speed'] = 1.0
    CH['arm'] = arm
    # ---- skinning
    names, W = (CH['wnames'], CH['Wd']) if 'Wd' in CH else body_weights_dense()
    def skin(o, Wm, groups=names):
        for bi, n in enumerate(groups):
            idx = np.where(Wm[:, bi] > 1e-4)[0]
            if not len(idx): continue
            vg = o.vertex_groups.get(n) or o.vertex_groups.new(name=n)
            for i in idx: vg.add([int(i)], float(Wm[i, bi]), 'REPLACE')
        md = o.modifiers.new('armature', 'ARMATURE'); md.object = arm
        # armature first (after the mask)
        mods = list(o.modifiers); pos = 1 if (mods and mods[0].type == 'MASK') else 0
        o.modifiers.move(len(o.modifiers) - 1, pos)
        o.parent = arm
    skin(CH['body'], W)
    for o, (kind, tv, bc) in CH.get('attached', []):
        Wm = (W[tv] * bc[:, :, None]).sum(1); skin(o, Wm)
    for o, Wn in CH.get('cloth', []): skin(o, Wn)
    # hair: head + chain weights
    at = {k: np.array([d.value for d in hv.attributes[k].data]) for k in ('hang', 'az', 'hz')}
    hn = ['head'] + ['hair_%d_%d' % (k, i) for k in range(len(HAIR_CHAINS)) for i in range(3)]
    Wh = np.zeros((len(hv.vertices), len(hn)), np.float32)
    ch = np.array(HAIR_CHAINS)
    for v in range(len(hv.vertices)):
        h = at['hang'][v]; az = at['az'][v]
        dd = np.abs(((ch - az) + 180) % 360 - 180); o2 = np.argsort(dd)[:2]
        w2 = np.array([1 / (dd[o2[0]] + 5), 1 / (dd[o2[1]] + 5)]); w2 /= w2.sum()
        tz = np.clip((ztop - at['hz'][v]) / (ztop - zend), 0, 1) * 3
        tent = np.clip(1 - np.abs(tz - (np.arange(3) + 0.5)), 0, 1); tent[0] = max(tent[0], 1.0 if tz < 0.5 else 0); tent[2] = max(tent[2], 1.0 if tz > 2.5 else 0)
        tent /= tent.sum() + 1e-9
        Wh[v, 0] = 1 - h
        for c_, w_ in zip(o2, w2):
            for i in range(3): Wh[v, 1 + c_ * 3 + i] += h * w_ * tent[i]
    skin(CH['hair'], Wh, hn)
    scW = np.zeros((len(CH['scalp'].data.vertices), 1), np.float32); scW[:, 0] = 1; skin(CH['scalp'], scW, ['head'])
    for e in CH['eyes']:
        side = 'L' if e.location.x > 0 else 'R'
        mw = e.matrix_world.copy(); e.parent = arm; e.parent_type = 'BONE'; e.parent_bone = 'eye_' + side
        bpy.context.view_layer.update(); e.matrix_world = mw
    # hulls follow the armature too
    for h in L.G['HULLS']:
        if h.parent and h.parent.find_armature() if hasattr(h.parent, 'find_armature') else False: pass
        src = h.parent
        if src is not None and any(m.type == 'ARMATURE' for m in src.modifiers) and not any(m.type == 'ARMATURE' for m in h.modifiers):
            md = h.modifiers.new('armature', 'ARMATURE'); md.object = arm; h.modifiers.move(len(h.modifiers) - 1, 0)
    # ---- procedural hair sway: drivers on each chain bone (amplitude = rig['hair_sway'], speed = rig['hair_speed'])
    for k in range(len(HAIR_CHAINS)):
        for i in range(3):
            pb = arm.pose.bones['hair_%d_%d' % (k, i)]; pb.rotation_mode = 'XYZ'
            for ax, ph in ((0, 0.0), (2, 1.7)):
                fc = pb.driver_add('rotation_euler', ax); dr = fc.driver; dr.type = 'SCRIPTED'
                for vn, path in (('sway', '["hair_sway"]'), ('spd', '["hair_speed"]')):
                    v = dr.variables.new(); v.name = vn; v.type = 'SINGLE_PROP'; v.targets[0].id_type = 'OBJECT'; v.targets[0].id = arm; v.targets[0].data_path = path
                amp = 0.035 * (0.6 + 0.4 * i) * (1.0 if ax == 0 else 0.6)
                dr.expression = 'sway*%.4f*sin(frame*0.11*spd+%.2f)' % (amp, k * 0.9 + i * 0.6 + ph)
    return arm

def aim_bone(arm, name, direction):
    pb = arm.pose.bones[name]; bpy.context.view_layer.update()
    M = pb.matrix.copy(); cur = (M.to_3x3() @ Vector((0, 1, 0))).normalized()
    q = cur.rotation_difference(Vector(direction).normalized())
    R = q.to_matrix() @ M.to_3x3(); Mn = R.to_4x4(); Mn.translation = M.translation
    pb.matrix = Mn; bpy.context.view_layer.update()

def pose_idle(arm=None):
    arm = arm or CH['arm']
    for s, sfx in ((1, 'l'), (-1, 'r')):
        aim_bone(arm, 'upperarm_' + sfx, (s * 0.42, 0.05, -1.0))
        aim_bone(arm, 'lowerarm_' + sfx, (s * 0.08, -0.16, -1.0))
        aim_bone(arm, 'hand_' + sfx, (s * 0.0, -0.12, -1.0))
        for f in ('index', 'middle', 'ring', 'pinky'):
            for i in (1, 2, 3):
                pb = arm.pose.bones['%s_0%d_%s' % (f, i, sfx)]; pb.rotation_mode = 'XYZ'; pb.rotation_euler[0] = math.radians(14 + 4 * i)
    bpy.context.view_layer.update()
