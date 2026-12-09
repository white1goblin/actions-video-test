# (seq3 library copy of the seq2 scene: gold_fx_mat gained base_sh_fn + a named CP node; otherwise identical)
# Gold Touch, Sequence 2 (0:25-1:00 of the film; local t = 0..35 s): "richest person".
# Modern living room. POV standing at a sideboard: vase (gold rises bottom->top), old mantel clock (finger drags across
# the top, gold follows the trail), cheap plaster owl figurine (gold flows down from the touched head).
# Cut (t=20.4): seated at the dining table under the window, table full of gold; left hand opens a velvet pouch, right
# hand drops two gold coins in; head lifts to the window, ordinary car on the street, right hand points.
# Same look as Seq 1 / pov2: Cycles + OIDN, Toon+Principled surf(), camera-only inverted-hull outlines, AgX MHC,
# the same rigged slim sleeveless hand with the faint right-hand tattoo (fz_lib), 24 mm, natural head drift.
import bpy, math, os
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
from fz_lib import *
import fz_lib as L
from pov_motion import ss, Track, Noise, fbm

SB = 0.84                     # sideboard top
WYF = 1.10                    # front wall (sideboard wall)
RWX = 2.10                    # right wall (window wall)
DT = 0.76                     # dining table top
WIN = (-1.55, -0.05, 0.95, 2.35)   # window in the right wall: y0, y1, z0, z1
T_CUT = 20.4
# objects on the sideboard (world)
VASE_P = Vector((-0.40, 0.80, SB)); CLOCK_P = Vector((0.04, 0.84, SB)); OWL_P = Vector((0.44, 0.80, SB))
# event times
T_VASE = 2.75; T_VRISE0 = 3.15; T_VRISE1 = 4.95
T_C0 = 7.0; T_C1 = 8.0; T_CF1 = 9.4
T_OWL = 10.9; T_OF1 = 12.6
T_BAG0 = 20.6; T_BAG1 = 21.4
COINS = [dict(p=Vector((1.395, -0.935, 0.0)), tg=22.0, tl=22.85, tr=23.1), dict(p=Vector((1.50, -1.015, 0.0)), tg=24.25, tl=25.05, tr=25.3)]
BAG_P = Vector((1.47, -0.69, DT))
CAR_P = Vector((10.4, -0.95, -0.45))
CR2 = 0.0135; CT2 = 0.0022    # gold coin radius / thickness
STACK = 3                     # the two picked coins lie on small stacks of 3 (fingertips stay above the table)

def tr(keys): return Track(keys)
def vtr(keys):
    tx = Track([(t, v[0]) for t, v in keys]); ty = Track([(t, v[1]) for t, v in keys]); tz = Track([(t, v[2]) for t, v in keys])
    return lambda t: Vector((tx(t), ty(t), tz(t)))
def lerpv(a, b, u): return Vector(a).lerp(Vector(b), u)
def lerp_d(a, b, u): return {k: (a[k] * (1 - u) + b[k] * u) if not isinstance(a[k], tuple) else tuple(x * (1 - u) + y * u for x, y in zip(a[k], b[k])) for k in a}
def val(nt, name, v=0.0):
    n = node(nt, 'ShaderNodeValue', name=name, label=name); n.outputs[0].default_value = v; return n.outputs[0]

# ---------------------------------------------------------------- clock geometry (local, origin at the base centre)
CK_W = 0.10; CK_D = 0.042; CK_Z0 = 0.025; CK_Z1 = 0.155; CK_AH = 0.040; CK_TY = 0.022
def clock_top(x):
    """arched top surface point + normal at local x (y=0)"""
    u = max(-0.999, min(0.999, x / CK_W)); z = CK_Z1 + CK_AH * math.sqrt(1 - u * u)
    n = Vector((x / CK_W ** 2, 0, (z - CK_Z1) / CK_AH ** 2)).normalized()
    return Vector((x, CK_TY, z)), n
OWL_TOP = 0.188   # owl head top (local z)
OWL_CONTACT_L = Vector((0.0, -0.0275, 0.184)); OWL_N = Vector((0.0, -0.45, 0.89)).normalized()   # crown, just above the eyes

# ---------------------------------------------------------------- camera
# before the cut: standing at the sideboard (body faces +y); after: seated at the table (body faces +x)
EYE_A = vtr([(0.0, (0.30, 0.05, 1.60)), (1.0, (0.20, 0.15, 1.59)), (2.2, (-0.26, 0.42, 1.54)), (2.9, (-0.28, 0.48, 1.49)),
             (4.6, (-0.27, 0.47, 1.50)), (5.4, (-0.12, 0.47, 1.52)), (6.5, (0.04, 0.51, 1.49)), (8.6, (0.06, 0.51, 1.49)),
             (9.6, (0.26, 0.50, 1.50)), (10.5, (0.42, 0.51, 1.49)), (12.6, (0.43, 0.51, 1.49)), (13.5, (0.28, 0.36, 1.54)),
             (14.6, (0.06, 0.20, 1.58)), (18.0, (0.03, 0.26, 1.57)), (20.4, (0.02, 0.36, 1.54))])
TGT_A = vtr([(0.0, (2.0, -0.45, 1.35)), (0.4, (1.97, -0.36, 1.33)), (1.0, (1.45, 0.45, 1.18)), (1.7, (0.40, 0.88, 1.02)), (2.65, (-0.38, 0.80, SB + 0.12)), (3.0, (-0.39, 0.80, SB + 0.10)),
             (3.6, (-0.40, 0.80, SB + 0.12)), (4.9, (-0.40, 0.80, SB + 0.19)), (5.3, (-0.30, 0.81, SB + 0.16)), (6.4, (0.03, 0.84, SB + 0.15)),
             (8.6, (0.04, 0.84, SB + 0.14)), (9.5, (0.25, 0.82, SB + 0.13)), (10.4, (0.44, 0.80, SB + 0.12)), (12.6, (0.44, 0.80, SB + 0.10)),
             (13.5, (0.10, 0.84, SB + 0.12)), (14.6, (-0.22, 0.81, SB + 0.13)), (15.8, (0.28, 0.81, SB + 0.11)), (16.9, (0.04, 0.84, SB + 0.13)),
             (18.0, (0.02, 0.84, SB + 0.14)), (20.4, (0.02, 0.84, SB + 0.12))])
EYE_B = vtr([(T_CUT, (0.93, -0.78, 1.17)), (22.0, (0.94, -0.80, 1.16)), (25.6, (0.95, -0.80, 1.16)), (26.6, (0.94, -0.80, 1.19)),
             (28.0, (0.93, -0.82, 1.24)), (35.0, (0.97, -0.84, 1.25))])
TGT_B = vtr([(T_CUT, (1.50, -0.74, DT + 0.03)), (21.6, (1.50, -0.78, DT + 0.02)), (23.0, (1.49, -0.80, DT + 0.03)), (24.4, (1.50, -0.84, DT + 0.02)),
             (25.6, (1.52, -0.80, DT + 0.03)), (26.3, (1.70, -0.82, DT + 0.08)), (28.0, (8.0, -1.0, 0.55)), (31.0, (8.2, -0.98, 0.5)), (35.0, (8.25, -0.97, 0.5))])
NZ = [Noise(700 + 13 * i) for i in range(8)]

def body_yaw(t): return 0.0 if t < T_CUT else -90.0
def EYE(t): return EYE_A(t) if t < T_CUT else EYE_B(t)

CAM_SIG = 0.20      # v2: look target smoothed (softer, eased glances; never across the cut)
def smooth_vec(fn, t, sig, a=-1e9, b=1e9, n=8):
    acc = Vector((0, 0, 0)); W = 0.0
    for i in range(-n, n + 1):
        tau = 2.4 * sig * i / n; w = math.exp(-0.5 * (tau / sig) ** 2); acc += Vector(fn(min(max(t + tau, a), b))) * w; W += w
    return acc / W

def camera(t):
    eye = EYE(t)
    tgt = TGT_A(t).lerp(smooth_vec(TGT_A, t, CAM_SIG, 0.0, T_CUT - 1e-4), ss(0.0, 0.6, t)) if t < T_CUT else smooth_vec(TGT_B, t, CAM_SIG, T_CUT, 35.0)   # exact at t=0 (Seq 1 seam)
    d = (tgt - eye).normalized(); q = d.to_track_quat('-Z', 'Y')
    tt = t if t < T_CUT else t + 37.0          # different drift after the cut
    yaw = 0.55 * fbm(NZ[0], tt, 0.22) + 0.22 * fbm(NZ[3], tt, 0.7)
    pit = 0.45 * fbm(NZ[1], tt, 0.2) + 0.18 * fbm(NZ[4], tt, 0.8)
    rol = 0.5 * fbm(NZ[2], tt, 0.15) - 0.6
    # small delighted bob on the laugh (14.6-18) and when the gold completes
    pit += 0.9 * math.sin(2 * math.pi * 2.6 * (t - 14.9)) * ss(14.8, 15.1, t) * (1 - ss(16.2, 16.9, t))
    pit += 0.7 * math.exp(-((t - T_VRISE1 - 0.1) / 0.18) ** 2) + 0.6 * math.exp(-((t - T_CF1 - 0.1) / 0.18) ** 2) + 0.6 * math.exp(-((t - T_OF1 - 0.1) / 0.18) ** 2)
    R = q.to_matrix() @ Matrix.Rotation(math.radians(yaw), 3, 'Y') @ Matrix.Rotation(math.radians(pit), 3, 'X') @ Matrix.Rotation(math.radians(rol), 3, 'Z')
    return Matrix.Translation(eye) @ R.to_4x4()

# ---------------------------------------------------------------- materials
def gold_bsdf(nt, P, rough0=0.30):
    """polished gold, slightly uneven; darker recess tint keeps it rich (no white blow-out)"""
    nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; nz.inputs['Detail'].default_value = 6; link(nt, P, nz.inputs['Vector'])
    col = mixc(nt, mth(nt, 'MULTIPLY', nz.outputs['Fac'], 0.9), (0.70, 0.40, 0.085), (0.95, 0.60, 0.17))
    pb = node(nt, 'ShaderNodeBsdfPrincipled'); pb.inputs['Metallic'].default_value = 1.0
    link(nt, col, pb.inputs['Base Color'])
    link(nt, mth(nt, 'ADD', rough0, mth(nt, 'MULTIPLY', nz.outputs['Fac'], 0.08)), pb.inputs['Roughness'])
    wear = node(nt, 'ShaderNodeTexNoise'); wear.inputs['Scale'].default_value = 600; wear.inputs['Detail'].default_value = 4; link(nt, P, wear.inputs['Vector'])
    bp = node(nt, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.08; bp.inputs['Distance'].default_value = 0.0004
    link(nt, wear.outputs['Fac'], bp.inputs['Height']); link(nt, bp.outputs['Normal'], pb.inputs['Normal'])
    return pb

def base_shader(nt, col, rough=0.6, spec=0.3, toon=0.5, sheen=0.0, metal=0.0):
    pb = node(nt, 'ShaderNodeBsdfPrincipled'); pb.inputs['Roughness'].default_value = rough; pb.inputs['Specular IOR Level'].default_value = spec
    pb.inputs['Metallic'].default_value = metal
    if sheen: pb.inputs['Sheen Weight'].default_value = sheen; pb.inputs['Sheen Roughness'].default_value = 0.6
    tb = node(nt, 'ShaderNodeBsdfToon', component='DIFFUSE'); tb.inputs['Size'].default_value = 0.55; tb.inputs['Smooth'].default_value = 0.06
    for n_ in (pb, tb):
        if isinstance(col, tuple): n_.inputs[0].default_value = (*col, 1)
        else: link(nt, col, n_.inputs[0])
    L.real_detail(nt, pb, tb, rough, col)          # v2: roughness / micro-bump / albedo variation
    mx = node(nt, 'ShaderNodeMixShader'); mx.inputs[0].default_value = toon * L.TOON_K
    link(nt, pb.outputs[0], mx.inputs[1]); link(nt, tb.outputs[0], mx.inputs[2]); return mx.outputs[0]

def gold_plain(name='gold', rough0=0.30):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    P = node(nt, 'ShaderNodeTexCoord').outputs['Object']; pb = gold_bsdf(nt, P, rough0)
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, pb.outputs[0], o.inputs['Surface']); return m

def gold_fx_mat(name, base_col_fn, mode, CL, size, rough=0.6, spec=0.3, toon=0.5, sheen=0.0, metal=0.0, base_rough_fn=None, base_sh_fn=None):
    """object surface -> gold. veins spread from the contact point CL (object space), then the fill:
    mode 'radial' (front grows from CL), 'rise' (liquid level rises bottom->top), 'trail' (from the segment A..B the finger drew)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    P = node(nt, 'ShaderNodeTexCoord').outputs['Object']
    RV = val(nt, 'RV', -1.0); RF = val(nt, 'RF', -1.0); VE = val(nt, 'VE', 0.0); LV = val(nt, 'LV', -1.0)
    CP = comb(nt, CL.x, CL.y, CL.z); CP.node.name = 'CP'
    k = size / 0.10   # feature scale relative to a 10 cm object
    nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 26 / k; nz.inputs['Detail'].default_value = 4; link(nt, P, nz.inputs['Vector'])
    if mode == 'trail':
        A = node(nt, 'ShaderNodeCombineXYZ', name='A'); B = node(nt, 'ShaderNodeCombineXYZ', name='B')
        for nn in (A, B):
            for i, v in enumerate(CL): nn.inputs[i].default_value = v
        x, y, z = sep(nt, P); ax, ay, az = sep(nt, A.outputs[0]); bx, by, bz = sep(nt, B.outputs[0])
        abx = mth(nt, 'SUBTRACT', bx, ax); aby = mth(nt, 'SUBTRACT', by, ay)
        apx = mth(nt, 'SUBTRACT', x, ax); apy = mth(nt, 'SUBTRACT', y, ay)
        den = mth(nt, 'ADD', mth(nt, 'ADD', mth(nt, 'MULTIPLY', abx, abx), mth(nt, 'MULTIPLY', aby, aby)), 1e-6)
        h = mth(nt, 'DIVIDE', mth(nt, 'ADD', mth(nt, 'MULTIPLY', apx, abx), mth(nt, 'MULTIPLY', apy, aby)), den, clamp=True)
        dx = mth(nt, 'SUBTRACT', apx, mth(nt, 'MULTIPLY', h, abx)); dy = mth(nt, 'SUBTRACT', apy, mth(nt, 'MULTIPLY', h, aby))
        dz = mth(nt, 'MAXIMUM', mth(nt, 'SUBTRACT', az, z), 0.0)     # below the arched top counts as farther away
        dist = vm(nt, 'LENGTH', comb(nt, dx, dy, mth(nt, 'MULTIPLY', dz, 1.6)), out=1)
    else:
        dist = vm(nt, 'DISTANCE', P, CP, out=1)
    dn = mth(nt, 'ADD', dist, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', nz.outputs['Fac'], 0.5), 0.022 * k))
    dP = vm(nt, 'ADD', P, vscale(nt, vm(nt, 'SUBTRACT', nz.outputs['Color'], (0.5, 0.5, 0.5)), 0.010 * k))
    vo = node(nt, 'ShaderNodeTexVoronoi', voronoi_dimensions='3D', feature='DISTANCE_TO_EDGE'); vo.inputs['Scale'].default_value = 55 / k; link(nt, dP, vo.inputs['Vector'])
    vo2 = node(nt, 'ShaderNodeTexVoronoi', voronoi_dimensions='3D', feature='DISTANCE_TO_EDGE'); vo2.inputs['Scale'].default_value = 150 / k; link(nt, dP, vo2.inputs['Vector'])
    w = mth(nt, 'ADD', 0.06, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', RV, dn, clamp=True), 4.0 / k))
    line = mth(nt, 'SUBTRACT', 1.0, mth(nt, 'DIVIDE', vo.outputs['Distance'], w), clamp=True)
    line2 = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', 1.0, mth(nt, 'DIVIDE', vo2.outputs['Distance'], 0.05), clamp=True), 0.75)
    front = mth(nt, 'SUBTRACT', 1.0, mth(nt, 'DIVIDE', mth(nt, 'SUBTRACT', dn, RV), 0.004 * k), clamp=True)
    vein = mth(nt, 'MULTIPLY', mth(nt, 'MAXIMUM', line, line2), front)
    if mode == 'rise':
        x, y, z = sep(nt, P)
        zz = mth(nt, 'ADD', z, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', nz.outputs['Fac'], 0.5), 0.03))
        fill = mth(nt, 'SUBTRACT', 1.0, mth(nt, 'DIVIDE', mth(nt, 'SUBTRACT', zz, LV), 0.006 * k), clamp=True)
        fill = mth(nt, 'MAXIMUM', fill, mth(nt, 'SUBTRACT', 1.0, mth(nt, 'DIVIDE', mth(nt, 'SUBTRACT', dn, RF), 0.006 * k), clamp=True))
    else:
        fill = mth(nt, 'SUBTRACT', 1.0, mth(nt, 'DIVIDE', mth(nt, 'SUBTRACT', dn, RF), 0.006 * k), clamp=True)
    g = mth(nt, 'MAXIMUM', fill, mth(nt, 'MULTIPLY', vein, 0.95))
    if base_sh_fn is not None: bs = base_sh_fn(nt)     # seq3: custom base (fake glass, phone screen)
    else:
        col = base_col_fn(nt) if callable(base_col_fn) else base_col_fn
        bs = base_shader(nt, col, rough, spec, toon, sheen, metal)
    gb = gold_bsdf(nt, P)
    mx = node(nt, 'ShaderNodeMixShader'); link(nt, g, mx.inputs[0]); link(nt, bs, mx.inputs[1]); link(nt, gb.outputs[0], mx.inputs[2])
    em = node(nt, 'ShaderNodeEmission')
    link(nt, vscale(nt, (2.0, 0.9, 0.12), mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', vein, VE), mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MULTIPLY', fill, 0.8)))), em.inputs['Color'])
    ad = node(nt, 'ShaderNodeAddShader'); link(nt, mx.outputs[0], ad.inputs[0]); link(nt, em.outputs[0], ad.inputs[1])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, ad.outputs[0], o.inputs['Surface'])
    return m

def wood_fn(c1, c2, scale=6.0, vec_scale=(1, 1, 1), bd='X'):
    def f(nt):
        tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = vec_scale
        link(nt, tc.outputs['Object'], mp.inputs['Vector'])
        w = node(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction=bd); w.inputs['Scale'].default_value = scale
        w.inputs['Distortion'].default_value = 6.0; w.inputs['Detail'].default_value = 3; link(nt, mp.outputs['Vector'], w.inputs['Vector'])
        r = node(nt, 'ShaderNodeValToRGB'); r.color_ramp.interpolation = 'EASE'      # v2: soft natural grain (was CONSTANT cel bands)
        r.color_ramp.elements[0].position = 0.25; r.color_ramp.elements[0].color = (*c1, 1); r.color_ramp.elements[1].position = 0.8; r.color_ramp.elements[1].color = (*c2, 1)
        link(nt, w.outputs['Fac'], r.inputs['Fac'])
        ms = node(nt, 'ShaderNodeMapping'); ms.inputs['Scale'].default_value = (4, 4, 4); link(nt, tc.outputs['Object'], ms.inputs['Vector'])
        mp2 = node(nt, 'ShaderNodeMapping'); mp2.inputs['Scale'].default_value = tuple(v * 40 for v in vec_scale); link(nt, tc.outputs['Object'], mp2.inputs['Vector'])
        st = node(nt, 'ShaderNodeTexNoise'); st.inputs['Scale'].default_value = 6.0; st.inputs['Detail'].default_value = 6; link(nt, mp2.outputs['Vector'], st.inputs['Vector'])
        bl = node(nt, 'ShaderNodeTexNoise'); bl.inputs['Scale'].default_value = 1.5; bl.inputs['Detail'].default_value = 3; link(nt, ms.outputs['Vector'], bl.inputs['Vector'])
        c = mixc(nt, mth(nt, 'MULTIPLY', st.outputs['Fac'], 0.30), r.outputs['Color'], tuple(x * 0.78 for x in c2))   # fine streaks
        return mixc(nt, mth(nt, 'MULTIPLY', bl.outputs['Fac'], 0.25), c, tuple(min(1.0, x * 1.12) for x in c1))       # broad colour variation
    return f

def planks_fn(c1, c2):
    def f(nt):
        tc = node(nt, 'ShaderNodeTexCoord'); x, y, z = sep(nt, tc.outputs['Object'])
        row = mth(nt, 'FLOOR', mth(nt, 'DIVIDE', y, 0.18)); off = mth(nt, 'MULTIPLY', mth(nt, 'FRACT', mth(nt, 'MULTIPLY', row, 0.37)), 1.7)
        cell = mth(nt, 'FLOOR', mth(nt, 'DIVIDE', mth(nt, 'ADD', x, off), 1.1))
        wn = node(nt, 'ShaderNodeTexWhiteNoise', noise_dimensions='2D'); link(nt, comb(nt, row, cell, 0.0), wn.inputs['Vector'])
        w = node(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='X'); w.inputs['Scale'].default_value = 2.0
        w.inputs['Distortion'].default_value = 5.0; w.inputs['Detail'].default_value = 3
        mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (0.25, 4.0, 1.0); link(nt, tc.outputs['Object'], mp.inputs['Vector'])
        link(nt, mp.outputs['Vector'], w.inputs['Vector'])
        a = mixc(nt, mth(nt, 'MULTIPLY', w.outputs['Fac'], 0.35), c1, c2)
        b = mixc(nt, mth(nt, 'MULTIPLY', wn.outputs['Value'], 0.45), a, (c2[0] * 0.85, c2[1] * 0.85, c2[2] * 0.85))
        gap = mth(nt, 'LESS_THAN', mth(nt, 'FRACT', mth(nt, 'DIVIDE', y, 0.18)), 0.015)
        return mixc(nt, gap, b, (0.18, 0.12, 0.08))
    return f

def img_mat(name, png, toon=0.5, rough=0.8, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    t = tex_node(nt, png, 'REPEAT')
    if emit:
        em = node(nt, 'ShaderNodeEmission'); em.inputs['Strength'].default_value = emit; link(nt, t.outputs['Color'], em.inputs['Color'])
        o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, em.outputs[0], o.inputs['Surface']); return m
    sh = base_shader(nt, t.outputs['Color'], rough, 0.2, toon)
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, sh, o.inputs['Surface']); return m

def uv_box(name, x0, x1, y0, y1, z0, z1, mat, outline=0.0, bevel=0.0):
    o = box(name, x0, x1, y0, y1, z0, z1, mat, outline, bevel); return o

# ---------------------------------------------------------------- room
def build_room():
    m = {}
    m['wall'] = surf('wall', base_fn=noise_tint(lin('#e9e4da'), lin('#dfd8cb'), 2.0), toon=0.6, rough=0.9, spec=0.1)
    m['accent'] = surf('accent', base_fn=noise_tint(lin('#8fa39a'), lin('#86998f'), 2.0), toon=0.6, rough=0.9, spec=0.1)
    m['ceil'] = surf('ceil', base=lin('#f1eee8'), toon=0.6, rough=0.95, spec=0.05)
    m['floor'] = surf('floor', base_fn=planks_fn(lin('#c09a72'), lin('#ad8660')), toon=0.45, rough=0.42, spec=0.4)
    m['walnut'] = surf('walnut', base_fn=wood_fn(lin('#6e4a30'), lin('#5e3e28'), 3.0, (0.15, 1, 1), 'Y'), toon=0.5, rough=0.4, spec=0.45)
    m['oak'] = surf('oak', base_fn=wood_fn(lin('#caa57c'), lin('#b8936b'), 3.0, (0.12, 1, 1), 'Y'), toon=0.5, rough=0.45, spec=0.4)
    m['black'] = surf('blackmetal', base=lin('#26262a'), toon=0.4, rough=0.35, spec=0.6, metal=0.5)
    m['white'] = surf('whitepaint', base=lin('#f2f0ea'), toon=0.55, rough=0.5, spec=0.3)
    m['fabric'] = surf('sofa', base_fn=noise_tint(lin('#8d9196'), lin('#7f8388'), 30), toon=0.5, rough=0.95, spec=0.05, sheen=0.8)
    m['cushion'] = surf('cushion', base=lin('#c7895f'), toon=0.5, rough=0.95, spec=0.05, sheen=0.8)
    m['curtain'] = surf('curtain', base=lin('#f3efe6'), toon=0.5, rough=0.95, sheen=0.7)
    m['leaf'] = surf('leaf', base_fn=noise_tint(lin('#3d7a3a'), lin('#2c5e2c'), 30), toon=0.5, rough=0.55, spec=0.3)
    m['pot'] = surf('potw', base=lin('#e6e1d7'), toon=0.5, rough=0.6, spec=0.3)
    m['soil'] = surf('soil', base=lin('#3a281c'), toon=0.5, rough=1.0)
    m['lampsh'] = surf('lampsh', base=lin('#efe6d2'), toon=0.4, rough=0.9, emit=0.0)
    books = [surf('book%d' % i, base=lin(c), toon=0.55, rough=0.6) for i, c in enumerate(('#3d7a78', '#a8505a', '#3e5a8a', '#c9a24a', '#5f8a4f', '#6a4a8a'))]
    m['books'] = books
    # shell
    box('floor', -2.6, RWX, -3.2, WYF, -0.05, 0.0, m['floor'])
    box('ceil', -2.6, RWX, -3.2, WYF, 2.7, 2.75, m['ceil'])
    box('wallF', -2.6, RWX, WYF, WYF + 0.05, 0, 2.7, m['accent'])
    box('wallL', -2.65, -2.6, -3.2, WYF, 0, 2.7, m['wall']); box('wallB', -2.6, RWX, -3.25, -3.2, 0, 2.7, m['wall'])
    y0, y1, z0, z1 = WIN
    for nm, a in (('rwA', (-3.2, y0, 0, 2.7)), ('rwB', (y1, WYF, 0, 2.7)), ('rwC', (y0, y1, 0, z0)), ('rwD', (y0, y1, z1, 2.7))):
        box(nm, RWX, RWX + 0.18, a[0], a[1], a[2], a[3], m['wall'])
    box('skirtF', -2.6, RWX, WYF - 0.012, WYF, 0, 0.08, m['white'])
    fw = 0.04   # slim black modern window frame + one mullion
    for nm, a in (('wf1', (y0, y0 + fw, z0, z1)), ('wf2', (y1 - fw, y1, z0, z1)), ('wf3', (y0, y1, z0, z0 + fw)), ('wf4', (y0, y1, z1 - fw, z1)),
                  ('wf5', ((y0 + y1) / 2 - 0.02, (y0 + y1) / 2 + 0.02, z0, z1))):
        box(nm, RWX + 0.06, RWX + 0.11, a[0], a[1], a[2], a[3], m['black'], outline=0.003)
    box('sill', RWX - 0.06, RWX + 0.08, y0 - 0.05, y1 + 0.05, z0 - 0.03, z0, m['white'], outline=0.003)
    def curtain_fn(a0, a1, side):
        def f(u, v):
            y = a0 + u * (a1 - a0); z = 0.40 + v * 2.25
            x = RWX - 0.10 + 0.03 * math.sin(u * 2 * math.pi * 6 + 0.4 * side) + 0.01 * math.sin(u * 2 * math.pi * 15)
            return (x, y, z)
        return f
    for side, (a0, a1) in ((-1, (y0 - 0.42, y0 - 0.02)), (1, (y1 + 0.02, y1 + 0.42))):
        c = grid_obj('curtain%d' % side, 60, 6, curtain_fn(a0, a1, side), m['curtain']); c.modifiers.new('sol', 'SOLIDIFY').thickness = 0.005
    box('rod', RWX - 0.13, RWX - 0.11, y0 - 0.5, y1 + 0.5, 2.62, 2.64, m['black'])
    # sideboard (walnut, black legs) on the front wall
    box('sb', -1.0, 1.0, 0.62, WYF - 0.02, 0.22, SB, m['walnut'], outline=0.004, bevel=0.004)
    for k in range(3): box('sbgap%d' % k, -1.0 + 0.5 * (k + 1) - 0.002, -1.0 + 0.5 * (k + 1) + 0.002, 0.619, 0.622, 0.24, SB - 0.02, m['black'])
    for lx in (-0.95, 0.95):
        for ly in (0.66, WYF - 0.06): box('sbleg', lx - 0.012, lx + 0.012, ly - 0.012, ly + 0.012, 0, 0.22, m['black'])
    # wall art above the sideboard + books + plant at the ends
    box('artframe', -0.42, 0.42, WYF - 0.03, WYF, 1.30, 2.10, m['black'], outline=0.003)
    art = quad('art', (0.0, WYF - 0.032, 1.70), (1, 0, 0), (0, 0, 1), 0.78, 0.74, img_mat('artm', 'art.png', 0.5, 0.85))
    for k in range(4):
        b = box('sbbook%d' % k, -0.012, 0.012, -0.09, 0.09, 0, 0.21 + 0.02 * (k % 2), books[k], outline=0.002); b.location = (-0.88 + 0.026 * k, 0.86, SB)
    pot = lathe('bigpot', [(0, 0), (0.17, 0), (0.20, 0.42), (0.185, 0.42), (0.0, 0.40)], m['pot'], 32); pot.location = (-1.35, 0.75, 0); add_outline(pot, 0.003)
    rng = np.random.RandomState(3)
    for k in range(14):
        a = rng.uniform(0, 2 * math.pi); el = rng.uniform(0.3, 1.0); L_ = rng.uniform(0.22, 0.34)
        lf = lathe('bleaf%d' % k, [(0, -0.5), (0.3, -0.3), (0.38, 0.0), (0.3, 0.3), (0, 0.5)], m['leaf'], 12)
        lf.scale = (0.5 * L_, 0.06 * L_, L_); lf.location = (-1.35 + math.cos(a) * 0.08, 0.75 + math.sin(a) * 0.08, 0.45 + 0.6 * L_ * el + 0.2)
        lf.rotation_euler = (math.cos(a) * (1.2 - el), -math.sin(a) * (1.2 - el), a)
    # rug, sofa (behind, seen in the opening pan), floor lamp, coffee table
    rug = quad('rug', (-0.3, -1.0, 0.003), (1, 0, 0), (0, 1, 0), 2.6, 1.9, img_mat('rugm', 'rug.png', 0.5, 0.95))
    box('sofabase', -2.55, -1.75, -2.4, 0.2, 0.12, 0.45, m['fabric'], outline=0.004, bevel=0.03)
    box('sofaback', -2.55, -2.30, -2.4, 0.2, 0.45, 0.85, m['fabric'], outline=0.004, bevel=0.04)
    for k, yy in enumerate((-2.1, -1.2, -0.3)):
        c = box('seat%d' % k, -2.28, -1.78, yy - 0.42, yy + 0.42, 0.45, 0.58, m['fabric'], bevel=0.04)
    for k, yy in enumerate((-1.7, -0.6)):
        cu = box('cush%d' % k, -2.30, -2.15, yy - 0.2, yy + 0.2, 0.55, 0.92, m['cushion'], bevel=0.05)
        s_ = cu.modifiers.new('s', 'SUBSURF'); s_.levels = 2; s_.render_levels = 2
    box('ctable', -1.25, -0.65, -1.5, -0.5, 0.36, 0.40, m['oak'], outline=0.003, bevel=0.004)
    for lx in (-1.2, -0.7):
        for ly in (-1.45, -0.55): box('ctleg', lx - 0.015, lx + 0.015, ly - 0.015, ly + 0.015, 0, 0.36, m['black'])
    fl = cyl_between('flpole', (-2.3, 0.85, 0), (-2.3, 0.85, 1.55), 0.012, m['black'])
    sh = lathe('flshade', [(0.10, 0.0), (0.17, -0.25), (0.165, -0.25), (0.095, 0.0)], m['lampsh'], 32); sh.location = (-2.3, 0.85, 1.75); add_outline(sh, 0.002)
    # shelf on the left wall
    box('shelf', -2.6, -2.35, -1.2, 0.0, 1.45, 1.48, m['white'], outline=0.003)
    yy = -1.15
    for k in range(12):
        w = 0.025 + 0.012 * ((k * 7) % 3); h = 0.18 + 0.04 * ((k * 5) % 3)
        box('shb%d' % k, -2.58, -2.40, yy, yy + w, 1.48, 1.48 + h, books[k % 6], outline=0.002); yy += w + 0.004
    # pendant lamp
    cyl_between('pcord', (0.0, -0.4, 2.7), (0.0, -0.4, 2.15), 0.004, m['black'])
    ps = lathe('pshade', [(0.02, 0.0), (0.16, -0.18), (0.155, -0.18), (0.015, 0.0)], m['black'], 32); ps.location = (0.0, -0.4, 2.15); add_outline(ps, 0.002)
    # dining table under the window + chair opposite
    m['oakt'] = surf('oaktable', base_fn=wood_fn(lin('#b99672'), lin('#b08c68'), 14.0, (0.04, 1, 1), 'Y'), toon=0.5, rough=0.45, spec=0.35)
    box('dtable', 1.22, 2.06, -1.50, -0.10, DT - 0.035, DT, m['oakt'], outline=0.004, bevel=0.004)
    for lx in (1.27, 2.01):
        for ly in (-1.45, -0.15): box('dleg', lx - 0.02, lx + 0.02, ly - 0.02, ly + 0.02, 0, DT - 0.035, m['oak'], outline=0.002)
    return m

def build_props():
    """v2: a few lived-in props (window sill plant + books, candle on the sideboard, photo frame, wall sockets)"""
    y0, y1, z0, z1 = WIN
    terra = surf('terracotta', base_fn=noise_tint(lin('#b8694a'), lin('#a35a3e'), 9.0), rough=0.85, spec=0.2)
    leaf = bpy.data.materials['leaf']; soil = bpy.data.materials['soil']
    pot = lathe('sillpot', [(0, 0), (0.040, 0), (0.050, 0.085), (0.054, 0.090), (0.054, 0.098), (0.046, 0.098), (0.0, 0.085)], terra, 32); pot.location = (RWX + 0.005, -0.42, z0)
    sl = lathe('sillsoil', [(0, 0), (0.046, 0), (0.0, 0.002)], soil, 24); sl.location = (RWX + 0.005, -0.42, z0 + 0.086)
    rng = np.random.RandomState(17)
    for k in range(9):
        a = rng.uniform(0, 2 * math.pi); el = rng.uniform(0.35, 0.95); L_ = rng.uniform(0.07, 0.12)
        lf = lathe('sleaf%d' % k, [(0, -0.5), (0.3, -0.3), (0.38, 0.0), (0.3, 0.3), (0, 0.5)], leaf, 10)
        lf.scale = (0.45 * L_, 0.05 * L_, L_); lf.location = (RWX + 0.005 + math.cos(a) * 0.015, -0.42 + math.sin(a) * 0.015, z0 + 0.09 + 0.5 * L_ * el)
        lf.rotation_euler = (math.cos(a) * (1.1 - el), -math.sin(a) * (1.1 - el), a)
    bk = [bpy.data.materials['book%d' % i] for i in (0, 2)]
    for k, (h, rz) in enumerate(((0.024, 0.08), (0.018, -0.05))):
        b = box('sillbook%d' % k, -0.06, 0.06, -0.085, 0.085, 0, h, bk[k], bevel=0.002)
        b.location = (RWX + 0.01, -1.30, z0 + (0.0 if k == 0 else 0.024)); b.rotation_euler = (0, 0, rz)
    # candle jar on the sideboard (right end, clear of the owl hand path)
    glassj = surf('candlejar', base=lin('#d9d4cc'), rough=0.25, spec=0.6)
    wax = surf('wax', base=lin('#efe6d6'), rough=0.6, spec=0.2)
    j = lathe('candle', [(0, 0), (0.036, 0), (0.038, 0.004), (0.038, 0.085), (0.034, 0.085), (0.034, 0.012), (0, 0.012)], glassj, 40); j.location = (0.80, 0.92, SB)
    w = lathe('candlewax', [(0, 0), (0.034, 0), (0.034, 0.062), (0, 0.060)], wax, 32); w.location = (0.80, 0.92, SB + 0.012)
    cyl_between('wick', (0.80, 0.92, SB + 0.072), (0.80, 0.92, SB + 0.082), 0.0012, bpy.data.materials['blackmetal'], 6)
    # photo frame on the right wall, beside the window; wall sockets
    box('photofr', RWX - 0.018, RWX, 0.18, 0.44, 1.38, 1.70, bpy.data.materials['blackmetal'], bevel=0.003)
    ph_ = quad('photo', (RWX - 0.019, 0.31, 1.54), (0, -1, 0), (0, 0, 1), 0.21, 0.27, img_mat('photom', 'art.png', 0.0, 0.5))
    white = bpy.data.materials['whitepaint']
    box('socketF', 0.70, 0.78, WYF - 0.006, WYF, 0.26, 0.34, white, bevel=0.003)
    box('socketR', RWX - 0.006, RWX, -1.75, -1.67, 0.28, 0.36, white, bevel=0.003)

def build_outside():
    """street seen through the window: sidewalk, road, parked ordinary car, trees, buildings opposite, sky (sun-lit, real 3D)"""
    asph = surf('asphalt', base_fn=noise_tint(lin('#55575c'), lin('#4a4c51'), 3.0), toon=0.5, rough=0.85, spec=0.2)
    side = surf('sidewalk', base_fn=noise_tint(lin('#b8b2a8'), lin('#a9a399'), 4.0), toon=0.5, rough=0.9, spec=0.1)
    curb = surf('curb', base=lin('#cfcac0'), toon=0.5, rough=0.9)
    grass = surf('grass', base_fn=noise_tint(lin('#6f9a45'), lin('#5d8a3a'), 8.0), toon=0.5, rough=0.95)
    box('yard', RWX + 0.18, 4.0, -8, 8, -0.40, -0.35, grass)
    box('walk', 4.0, 5.0, -30, 30, -0.40, -0.33, side); box('curbA', 4.95, 5.05, -30, 30, -0.45, -0.33, curb)
    box('road', 5.0, 12.0, -30, 30, -0.50, -0.45, asph)
    lines = surf('roadline', base=lin('#e8e4d8'), toon=0.5, rough=0.8)
    for k in range(-6, 7): box('rl%d' % k, 8.45, 8.55, k * 4.0, k * 4.0 + 2.0, -0.45, -0.448, lines)
    box('walk2', 12.0, 15.0, -30, 30, -0.45, -0.38, side)
    fac = img_mat('facade', 'facade.png', 0.5, 0.85)
    rr = np.random.RandomState(9); y = -14.0
    while y < 14.0:
        w = rr.uniform(5, 9); h = rr.uniform(4.5, 7.5)
        o = box('bld', 15.0, 23.0, y, y + w, -0.45, h, fac); y += w + rr.uniform(0.2, 1.0)
        me = o.data; ul = me.uv_layers.new()
        for poly in me.polygons:
            for li in poly.loop_indices:
                v = me.vertices[me.loops[li].vertex_index].co; ul.data[li].uv = ((v.y - 14.0) / 5.0, (v.z + 0.45) / 5.0)
    trunk = surf('trunk', base=lin('#5a4535'), toon=0.5, rough=0.9); fol = surf('foliage', base_fn=noise_tint(lin('#4f7d36'), lin('#3e6a2c'), 3.0), toon=0.5, rough=0.8)
    for k, (xx, yy) in enumerate(((4.5, -6.5), (4.5, 3.5), (13.2, -5.0), (13.2, 4.5))):
        cyl_between('tr%d' % k, (xx, yy, -0.4), (xx, yy, 2.2), 0.12, trunk)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.5, location=(xx, yy, 3.0)); c = bpy.context.active_object
        c.scale = (1.0, 1.0, 0.85); c.data.materials.append(fol)
        d = c.modifiers.new('d', 'DISPLACE'); tx = bpy.data.textures.new('ft%d' % k, 'CLOUDS'); tx.noise_scale = 0.6; d.texture = tx; d.strength = 0.5
    # sky: camera-only gradient behind the buildings
    sm = bpy.data.materials.new('sky'); sm.use_nodes = True; nt = sm.node_tree; nt.nodes.clear()
    tc = node(nt, 'ShaderNodeTexCoord'); x_, y_, z_ = sep(nt, tc.outputs['Object'])
    col = mixc(nt, mth(nt, 'DIVIDE', z_, 30.0, clamp=True), (0.95, 0.92, 0.86), (0.55, 0.70, 0.95))
    em = node(nt, 'ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.3; link(nt, col, em.inputs['Color'])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, em.outputs[0], o.inputs['Surface'])
    sky = mesh_obj('skyplane', [(40, -80, -5), (40, 80, -5), (40, 80, 40), (40, -80, 40)], [(0, 1, 2, 3)], sm); camera_only(sky)
    build_car(CAR_P)

def build_car(P0):
    """ordinary silver hatchback, parked along the curb (length along y)"""
    paint = surf('carpaint', base=lin('#a9afb6'), toon=0.35, rough=0.28, spec=0.7, metal=0.45, coat=0.6)
    glass = surf('carglass', base=lin('#5d6e80'), toon=0.25, rough=0.06, spec=0.9)
    tyre = surf('tyre', base=lin('#1c1c1e'), toon=0.5, rough=0.8); hub = surf('hub', base=lin('#8d9299'), toon=0.4, rough=0.3, metal=0.7)
    lamp = surf('headl', base=lin('#f0efe8'), toon=0.4, rough=0.1, spec=0.9); tail = surf('taill', base=lin('#a3221f'), toon=0.4, rough=0.2)
    L2, W2 = 2.0, 0.87; x, y, z = P0
    b = box('carbody', x - W2, x + W2, y - L2, y + L2, z + 0.28, z + 0.95, paint, outline=0.012, bevel=0.10)
    # cabin: tapered prism
    zt = z + 1.47; zc = z + 0.95
    V = [(x - W2 + 0.04, y - 1.05, zc), (x + W2 - 0.04, y - 1.05, zc), (x + W2 - 0.04, y + 1.75, zc), (x - W2 + 0.04, y + 1.75, zc),
         (x - W2 + 0.16, y - 0.35, zt), (x + W2 - 0.16, y - 0.35, zt), (x + W2 - 0.16, y + 1.55, zt), (x - W2 + 0.16, y + 1.55, zt)]
    F = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    cab = mesh_obj('carcabin', V, F, glass); bv = cab.modifiers.new('b', 'BEVEL'); bv.width = 0.05; bv.segments = 2; add_outline(cab, 0.01)
    roof = mesh_obj('carroof', [(v[0] + (0.02 if v[0] < x else -0.02), v[1], zt + 0.005) for v in V[4:]], [(0, 3, 2, 1)], paint)
    for k, (yy, s_) in enumerate(((-1.3, 1), (1.35, 1))):
        for sx in (-1, 1):
            w = cyl_between('wheel', (x + sx * (W2 - 0.12), y + yy, z + 0.31), (x + sx * (W2 + 0.02), y + yy, z + 0.31), 0.31, tyre, 24, outline=0.008)
            cyl_between('hubc', (x + sx * (W2 + 0.015), y + yy, z + 0.31), (x + sx * (W2 + 0.03), y + yy, z + 0.31), 0.17, hub, 20)
    for sx in (-1, 1):
        box('hl', x + sx * W2 * 0.62 - 0.14, x + sx * W2 * 0.62 + 0.14, y - L2 - 0.01, y - L2 + 0.02, z + 0.72, z + 0.82, lamp)
        box('tl', x + sx * W2 * 0.7 - 0.10, x + sx * W2 * 0.7 + 0.10, y + L2 - 0.02, y + L2 + 0.01, z + 0.75, z + 0.90, tail)

# ---------------------------------------------------------------- the three objects
def build_vase():
    prof = [(0.0, 0.0), (0.055, 0.0), (0.060, 0.006), (0.085, 0.045), (0.096, 0.095), (0.092, 0.14), (0.070, 0.20), (0.045, 0.245),
            (0.040, 0.275), (0.050, 0.300), (0.046, 0.302), (0.035, 0.28), (0.033, 0.25), (0.0, 0.24)]
    CL = Vector(VASE_CONTACT_L)
    mat = gold_fx_mat('vase', noise_tint(lin('#7d9aa6'), lin('#6c8994'), 8.0), 'rise', CL, 0.30, rough=0.25, spec=0.6, toon=0.45)
    v = lathe('vase', prof, mat, 64); v.location = VASE_P; add_outline(v, 0.0015); return v
def vase_r(z):
    prof = [(0.0, 0.055), (0.006, 0.060), (0.045, 0.085), (0.095, 0.096), (0.14, 0.092), (0.20, 0.070), (0.245, 0.045)]
    zs = [p[0] for p in prof]; rs = [p[1] for p in prof]; return float(np.interp(z, zs, rs))
VA = math.radians(-50)    # contact azimuth (toward the viewer, right of centre)
VZ = 0.085
VASE_N = Vector((math.cos(VA), math.sin(VA), 0.06)).normalized()
VASE_CONTACT_L = (Vector((math.cos(VA), math.sin(VA), 0)) * vase_r(VZ) + Vector((0, 0, VZ)))

def build_clock():
    wood = wood_fn(lin('#6a3f24'), lin('#5a331c'), 5.0, (0.2, 1, 1))
    CL = clock_top(-0.07)[0]
    mat = gold_fx_mat('clockwood', wood, 'trail', CL, 0.14, rough=0.35, spec=0.5, toon=0.45)
    root = bpy.data.objects.new('clock', None); G['sc'].collection.objects.link(root); root.location = CLOCK_P
    parts = []
    parts.append(box('ck_base', -0.12, 0.12, -0.055, 0.055, 0.008, CK_Z0, mat, outline=0.0012, bevel=0.003))
    parts.append(box('ck_body', -CK_W, CK_W, -CK_D, CK_D, CK_Z0, CK_Z1 + 0.002, mat, outline=0.0012, bevel=0.003))
    # arched top: half ellipse prism along y
    V = []; F = []; n = 24
    for i in range(n + 1):
        a = math.pi * i / n; xx = -CK_W * math.cos(a); zz = CK_Z1 + CK_AH * math.sin(a)
        V += [(xx, -CK_D, zz), (xx, CK_D, zz)]
    for i in range(n): F.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    V += [(0, -CK_D, CK_Z1), (0, CK_D, CK_Z1)]; cF = 2 * (n + 1); cB = cF + 1
    for i in range(n): F.append((cF, 2 * i + 2, 2 * i)); F.append((cB, 2 * i + 1, 2 * i + 3))
    top = mesh_obj('ck_top', V, F, mat, True); add_outline(top, 0.0012); parts.append(top)
    for sx in (-1, 1):
        for sy in (-1, 1):
            f = lathe('ck_foot', [(0, 0), (0.009, 0.0), (0.011, 0.004), (0.009, 0.008), (0, 0.008)], mat, 16); f.location = (sx * 0.10, sy * 0.04, 0); parts.append(f)
    # dial (same gold fx: the whole clock turns), brass bezel ring + hands
    dmat = gold_fx_mat('clockdial', lambda nt: tex_node(nt, 'dial.png').outputs['Color'], 'trail', CL, 0.14, rough=0.5, spec=0.3, toon=0.5)
    dz = 0.092
    dial = mesh_obj('ck_dial', [(math.cos(2 * math.pi * k / 48) * 0.052, -CK_D - 0.0015, dz + math.sin(2 * math.pi * k / 48) * 0.052) for k in range(48)] + [(0, -CK_D - 0.0015, dz)],
                    [(48, k, (k + 1) % 48) for k in range(48)], dmat,
                    uv={**{k: (0.5 + 0.5 * math.cos(2 * math.pi * k / 48) * 0.052 / 0.054, 0.5 + 0.5 * math.sin(2 * math.pi * k / 48) * 0.052 / 0.054) for k in range(48)}, 48: (0.5, 0.5)})
    parts.append(dial)
    bez = lathe('ck_bezel', [(0.052, 0.0), (0.058, 0.0), (0.060, 0.004), (0.056, 0.007), (0.052, 0.005)], mat, 48)
    bez.rotation_euler = (math.pi / 2, 0, 0); bez.location = (0, -CK_D, dz); parts.append(bez)
    hm = gold_fx_mat('clockhands', (0.03, 0.025, 0.02), 'trail', CL, 0.14, rough=0.4, spec=0.4, toon=0.4)
    for k, (ln, ang, wd) in enumerate(((0.032, 50, 0.0035), (0.044, 160, 0.0025))):
        h = box('ck_hand%d' % k, -wd / 2, wd / 2, -0.0012, 0.0012, 0, ln, hm); h.location = (0, -CK_D - 0.004, dz); h.rotation_euler = (0, math.radians(ang), 0); parts.append(h)
    for p in parts: p.parent = root
    return root, [p for p in parts]

def build_owl():
    plaster = noise_tint(lin('#cfc9bf'), lin('#bdb6aa'), 30.0)
    CL = OWL_CONTACT_L.copy()
    mat = gold_fx_mat('owl', plaster, 'radial', CL, 0.20, rough=0.85, spec=0.15, toon=0.55)
    root = bpy.data.objects.new('owl', None); G['sc'].collection.objects.link(root); root.location = OWL_P
    parts = []
    parts.append(lathe('owl_plinth', [(0, 0), (0.062, 0), (0.064, 0.004), (0.064, 0.018), (0.060, 0.022), (0, 0.022)], mat, 40))
    body = lathe('owl_body', [(0.0, 0.022), (0.045, 0.022), (0.056, 0.05), (0.058, 0.085), (0.052, 0.115), (0.046, 0.13), (0.049, 0.15),
                             (0.045, 0.172), (0.032, 0.184), (0.0, OWL_TOP)], mat, 48)
    body.scale = (1.0, 0.86, 1.0); parts.append(body)
    for sx in (-1, 1):   # eyes (ringed discs), ear tufts, wings
        e = lathe('owl_eye', [(0, 0.0), (0.016, 0.0), (0.018, 0.004), (0.010, 0.007), (0.0, 0.006)], mat, 24)
        e.rotation_euler = (math.radians(100), 0, 0); e.location = (sx * 0.020, -0.037, 0.150); parts.append(e)
        tuft = lathe('owl_tuft', [(0, 0), (0.010, 0), (0.0, 0.022)], mat, 12)
        tuft.location = (sx * 0.024, 0.0, 0.176); tuft.rotation_euler = (0, sx * 0.5, 0); parts.append(tuft)
        wg = lathe('owl_wing', [(0, -0.5), (0.3, -0.3), (0.38, 0.0), (0.3, 0.3), (0, 0.5)], mat, 16)
        wg.scale = (0.016, 0.03, 0.085); wg.location = (sx * 0.050, 0.004, 0.085); wg.rotation_euler = (0.1, -sx * 0.12, 0); parts.append(wg)
    bk = lathe('owl_beak', [(0, 0), (0.006, 0), (0.0, 0.014)], mat, 12); bk.rotation_euler = (math.radians(160), 0, 0); bk.location = (0, -0.040, 0.142); parts.append(bk)
    for p in parts: p.parent = root; add_outline(p, 0.0010)
    return root, parts

# ---------------------------------------------------------------- the table scene (after the cut)
def build_table_gold(gm):
    items = []
    rr = np.random.RandomState(21)
    def coin(name, p, tilt=0.0, rz=0.0):
        prof = [(0.0, -CT2 / 2), (CR2 - 0.0005, -CT2 / 2), (CR2, -CT2 / 2 + 0.0004), (CR2, CT2 / 2 - 0.0004), (CR2 - 0.0005, CT2 / 2), (0.0, CT2 / 2)]
        c = lathe(name, prof, gm, 40); c.location = p; c.rotation_euler = (tilt, 0, rz); add_outline(c, 0.0004); items.append(c); return c
    # a loose pile of coins (stacks + scatter) to the right and behind the pouch
    for kk, c in enumerate(COINS):
        for k in range(STACK): coin('under%d_%d' % (kk, k), (c['p'].x, c['p'].y, DT + CT2 / 2 + k * CT2), 0, rr.uniform(0, 3))
    for k in range(5): coin('stackA%d' % k, (1.60, -1.02, DT + CT2 / 2 + k * CT2), 0, rr.uniform(0, 3))
    for k in range(3): coin('stackB%d' % k, (1.64, -0.98, DT + CT2 / 2 + k * CT2), 0, rr.uniform(0, 3))
    for k in range(9):
        p = (rr.uniform(1.55, 1.85), rr.uniform(-1.20, -0.86), DT + CT2 / 2 + 0.0002); coin('sc%d' % k, p, 0, rr.uniform(0, 3))
    # gold mug, apple, spoon, little box, pen, bracelet
    mug = lathe('gmug', [(0.0, 0.0), (0.036, 0.0), (0.040, 0.005), (0.042, 0.095), (0.038, 0.095), (0.035, 0.01), (0.0, 0.01)], gm, 40)
    mug.location = (1.90, -1.28, DT); add_outline(mug, 0.0015); items.append(mug)
    ap = lathe('gapple', [(0, 0.004), (0.02, 0.0), (0.038, 0.018), (0.040, 0.040), (0.030, 0.064), (0.012, 0.068), (0, 0.062)], gm, 32)
    ap.location = (1.78, -0.53, DT); add_outline(ap, 0.0012); items.append(ap)
    st = cyl_between('gstem', (1.78, -0.53, DT + 0.06), (1.782, -0.528, DT + 0.078), 0.0025, gm); items.append(st)
    bx = box('gbox', -0.04, 0.04, -0.03, 0.03, 0, 0.035, gm, outline=0.001, bevel=0.003); bx.location = (1.95, -0.30, DT); bx.rotation_euler = (0, 0, 0.4); items.append(bx)
    pen = cyl_between('gpen', (1.66, -0.40, DT + 0.005), (1.76, -0.28, DT + 0.005), 0.005, gm); items.append(pen)
    sp = lathe('gspoon', [(0, 0), (0.016, 0.0), (0.02, 0.02), (0.012, 0.035), (0, 0.038)], gm, 20); sp.scale = (1, 1, 0.25)
    sp.location = (1.56, -1.28, DT + 0.003); items.append(sp)
    br = bpy.ops.mesh.primitive_torus_add(major_radius=0.032, minor_radius=0.004, location=(1.70, -1.14, DT + 0.004)); b = bpy.context.active_object
    b.data.materials.append(gm); items.append(b)
    return items

def build_bag():
    """velvet drawstring pouch: shape key 'open' widens the mouth"""
    vel = surf('velvet', base=lin('#6e1f2c'), toon=0.45, rough=0.9, spec=0.1, sheen=1.0)
    inside = surf('velvet_in', base=lin('#2a0c12'), toon=0.5, rough=1.0, spec=0.05)
    closed = [(0.0, 0.0), (0.036, 0.002), (0.054, 0.025), (0.058, 0.060), (0.052, 0.095), (0.036, 0.118), (0.030, 0.125), (0.032, 0.150), (0.034, 0.158)]
    opened = [(0.0, 0.0), (0.036, 0.002), (0.054, 0.025), (0.059, 0.060), (0.058, 0.095), (0.055, 0.118), (0.054, 0.126), (0.057, 0.142), (0.060, 0.148)]
    n = 48
    def ring(prof, inset=0.0):
        V = []
        for j, (r, z) in enumerate(prof):
            for k in range(n):
                a = 2 * math.pi * k / n; fz = min(1.0, max(0.0, (z - 0.02) / 0.10))
                wob = 1 + (0.035 + 0.05 * fz) * math.sin(a * 9 + 0.7 * j) + 0.02 * math.sin(a * 4 + 1.3)
                rr_ = max(r - inset, 0.0); V.append((rr_ * wob * math.cos(a), rr_ * wob * math.sin(a), z if inset == 0 else max(z, 0.004)))
        return V
    m_ = len(closed)
    Vo = ring(closed); Vi = ring(closed, 0.004)
    F = []
    for j in range(m_ - 1):
        for k in range(n):
            F.append((j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k))
            o = m_ * n; F.append((o + j * n + k, o + (j + 1) * n + k, o + (j + 1) * n + (k + 1) % n, o + j * n + (k + 1) % n))
    o = m_ * n
    for k in range(n): F.append(((m_ - 1) * n + (k + 1) % n, o + (m_ - 1) * n + (k + 1) % n, o + (m_ - 1) * n + k, (m_ - 1) * n + k))
    bag = mesh_obj('bag', Vo + Vi, F, vel, True); bag.data.materials.append(inside)
    for p in bag.data.polygons: p.material_index = 1 if p.vertices[0] >= o else 0
    sk = bag.shape_key_add(name='basis'); sk2 = bag.shape_key_add(name='open')
    Vo2 = ring(opened); Vi2 = ring(opened, 0.004)
    for i, v in enumerate(Vo2 + Vi2): sk2.data[i].co = v
    bag.location = BAG_P; add_outline(bag, 0.0015)
    cmat = surf('cord', base=lin('#c8a35a'), toon=0.5, rough=0.6)
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=0.003, major_segments=48, minor_segments=8, location=(0, 0, 0)); cord = bpy.context.active_object
    cord.data.materials.append(cmat); cord.parent = bag; cord.location = (0, 0, 0.124); cord.scale = (0.032, 0.032, 1.0); G['CORD'] = cord
    return bag

# ---------------------------------------------------------------- hands
REST_R = dict(ci=0.17, cm=0.25, cr=0.33, cp=0.42, sp=0.07, th=0.22, tha=0.38, soft=0.65, fl=-4.0)   # v2: relaxed cascade, fingers together
REST_L = dict(ci=0.20, cm=0.28, cr=0.36, cp=0.45, sp=0.06, th=0.24, tha=0.36, soft=0.65, fl=-6.0)   # left a touch more curled (asymmetry)
POINT = dict(ci=0.03, cm=0.40, cr=0.48, cp=0.55, sp=0.06, th=0.42, tha=0.3, soft=0.7, fl=-14.0)       # soft, relaxed point (no claw)
REACH = dict(ci=0.08, cm=0.20, cr=0.26, cp=0.32, sp=0.22, th=0.25, tha=0.45, soft=0.6, fl=0.0)
POINT_T = dict(ci=0.03, cm=0.62, cr=0.68, cp=0.72, sp=0.04, th=0.5, tha=0.3, soft=0.9, fl=-30.0)    # tucked fingers while dragging over the clock
SHOW = dict(ci=0.02, cm=0.55, cr=0.62, cp=0.68, sp=0.08, th=0.35, tha=0.25, soft=0.8, fl=0.0)        # excited point at the car

def shoulder_cam(cam_m, side, t):
    eye = EYE(t); yaw = math.radians(body_yaw(t))
    off = Vector((0.18 if side == 'R' else -0.18, -0.02, -0.26)); off = Matrix.Rotation(yaw, 3, 'Z') @ off
    c = cam_m.inverted() @ (eye + off)
    return (c.x if side == 'R' else -c.x, c.y, c.z)

def tip_of(arm, bone): return arm.matrix_world @ arm.pose.bones[bone].tail

def pinch_ix(pc):
    """index joint angles (deg) for a relaxed pad-to-pad pinch: bend mostly at the knuckle, little at the tip joint"""
    return (18 + 34 * pc, 22 + 34 * pc, 8 + 12 * pc)

def vase_touch_pt(): return VASE_P + VASE_CONTACT_L + VASE_N * 0.0052
def clock_pt(x):
    p, n = clock_top(x); return CLOCK_P + p + n * 0.0075, CLOCK_P + p
def owl_pt(): return OWL_P + OWL_CONTACT_L + OWL_N * 0.0050

def off_screen_R(t):
    """where the right hand starts/ends when it is out of frame (low, in front of the hip)"""
    eye = EYE(t); yaw = math.radians(body_yaw(t)); return eye + Matrix.Rotation(yaw, 3, 'Z') @ Vector((0.22, 0.22, -0.78))

def right_hand(t):
    """-> (visible, d, u, params, tip_target, grip(center, target_dist, ref_up) or None)"""
    yaw = body_yaw(t)
    if t < T_CUT:
        dV = (-0.40, 0.80, -0.38); uV = (0.25, -0.05, 1.0)
        dC = (-0.25, 0.85, -0.55); uC = (0.05, 0.50, 1.0)
        dO = (-0.20, 0.90, -0.60); uO = (0.05, 0.55, 1.0)
        if t < 1.45: return False, dV, uV, REACH, off_screen_R(t), None
        if t < T_VASE + 0.75:
            u = ss(1.45, T_VASE, t); tgt = vase_touch_pt()
            tip = lerpv(off_screen_R(t), tgt + Vector((0.03, -0.06, 0.03)), ss(1.45, T_VASE - 0.45, t))
            tip = tip.lerp(tgt, ss(T_VASE - 0.55, T_VASE, t))
            tip = tip - VASE_N * 0.0012 * math.exp(-((t - T_VASE - 0.05) / 0.06) ** 2)
            return True, dV, uV, lerp_d(REACH, POINT, ss(1.6, 2.4, t)), tip, None
        lowV = vase_touch_pt() + Vector((0.11, -0.10, 0.03))
        a0, _ = clock_pt(-0.07); a1, _ = clock_pt(0.07)
        if t < 6.0:   # lift off, then relax low at the right while the gold rises
            u = ss(T_VASE + 0.75, T_VASE + 1.6, t); p = lerp_d(POINT, REST_R, ss(T_VASE + 0.9, T_VASE + 1.7, t))
            return True, dV, uV, p, lerpv(vase_touch_pt(), lowV, u), None
        if t < T_C1 + 0.5:
            if t < T_C0:
                tip = lerpv(lowV, a0 + Vector((0, 0.0, 0.06)), ss(6.0, T_C0 - 0.4, t)).lerp(a0, ss(T_C0 - 0.45, T_C0, t))
                return True, lerpv(dV, dC, ss(6.0, 6.8, t)), lerpv(uV, uC, ss(6.0, 6.8, t)), lerp_d(REST_R, POINT_T, ss(6.0, 6.6, t)), tip, None
            if t < T_C1:
                u = ss(T_C0, T_C1, t) * 0.85 + 0.15 * (t - T_C0) / (T_C1 - T_C0); x = -0.07 + 0.14 * u
                return True, dC, uC, POINT_T, clock_pt(x)[0], None
            return True, dC, uC, POINT_T, a1 + Vector((0.0, -0.01, 0.03)) * ss(T_C1, T_C1 + 0.5, t), None
        lowC = a1 + Vector((0.08, -0.10, -0.03))
        if t < 9.9:
            u = ss(T_C1 + 0.5, 9.0, t)
            return True, dC, uC, lerp_d(POINT_T, REST_R, ss(T_C1 + 0.5, 9.1, t)), lerpv(a1 + Vector((0.0, -0.01, 0.03)), lowC, u), None
        if t < T_OWL + 0.6:
            tgt = owl_pt()
            tip = lerpv(lowC, tgt + Vector((-0.01, -0.03, 0.03)), ss(9.9, T_OWL - 0.45, t)).lerp(tgt, ss(T_OWL - 0.5, T_OWL, t))
            tip = tip - OWL_N * 0.0012 * math.exp(-((t - T_OWL - 0.05) / 0.06) ** 2)
            return True, lerpv(dC, dO, ss(9.9, 10.5, t)), lerpv(uC, uO, ss(9.9, 10.5, t)), lerp_d(REST_R, POINT, ss(9.9, 10.4, t)), tip, None
        lowO = owl_pt() + Vector((0.10, -0.10, 0.0))
        if t < 13.9:
            p = lerp_d(POINT, REST_R, ss(T_OWL + 0.7, T_OWL + 1.5, t))
            tip = lerpv(owl_pt(), lowO, ss(T_OWL + 0.6, T_OWL + 1.4, t)).lerp(off_screen_R(t), ss(13.0, 13.9, t))
            return True, dO, uO, p, tip, None
        return False, dO, uO, REST_R, off_screen_R(t), None
    # -------- seated at the table (body faces +x): pick two coins, drop them in the pouch, then point at the car
    dR = (1.0, -0.15, -0.25); uR = (0.35, 0.10, 1.0)
    restR = Vector((1.37, -0.98, DT + 0.030))
    mouth = BAG_P + Vector((0, 0, 0.21))
    pinch = dict(ci=0.3, cm=0.70, cr=0.74, cp=0.78, sp=0.05, th=0.5, tha=0.85, soft=0.9, fl=18.0)
    openh = dict(ci=0.13, cm=0.20, cr=0.27, cp=0.34, sp=0.07, th=0.22, tha=0.55, soft=0.65, fl=-6.0)   # v2: relaxed cascade, not spread
    if t < COINS[0]['tg'] - 1.0:
        return True, dR, uR, openh, None, (restR, 0.065, Vector((0, 0, 1)))
    for k, c in enumerate(COINS):
        cp = c['p'] + Vector((0, 0, DT + STACK * CT2 + 0.0095))
        prev_end = restR if k == 0 else (BAG_P + Vector((0.0, -0.03, 0.20)))
        t_start = c['tg'] - 1.0 if k == 0 else COINS[k - 1]['tr'] + 0.15
        uP = lerpv(uR, (0.25, 0.75, 1.0), ss(c['tg'] - 0.8, c['tg'] - 0.2, t) * (1 - ss(c['tr'], c['tr'] + 0.4, t)))
        if t < c['tg']:
            u = ss(t_start, c['tg'], t)
            pos = lerpv(prev_end, cp + Vector((-0.02, 0, 0.035)), ss(t_start, c['tg'] - 0.3, t)).lerp(cp, ss(c['tg'] - 0.35, c['tg'], t))
            pc = 0.15 + 0.85 * ss(c['tg'] - 0.6, c['tg'], t)
            return True, dR, uP, lerp_d(openh, pinch, ss(c['tg'] - 0.7, c['tg'] - 0.1, t)), None, (pos, 2 * CR2 + 0.0085 + (0.0324 if k == 0 else 0.02) * (1 - pc), Vector((0, 0, 1)))
        if t < c['tr']:
            u = ss(c['tg'] + 0.05, c['tl'], t)
            pos = lerpv(cp, mouth + Vector((0, -0.005, 0.0)), u) + Vector((0, 0, 0.06 * math.sin(math.pi * u)))
            return True, dR, uP, pinch, None, (pos, 2 * CR2 + 0.0085, Vector((0, 0, 1)))
        if t < c['tr'] + 0.15 or (k == len(COINS) - 1 and t < c['tr'] + 0.9):
            u = ss(c['tr'], c['tr'] + 0.25, t)
            pos = mouth + Vector((0, -0.005, 0.0)) + Vector((-0.01, -0.025, 0.012)) * u
            if k == len(COINS) - 1: pos = pos.lerp(restR, ss(c['tr'] + 0.2, c['tr'] + 0.9, t))
            return True, dR, uP, lerp_d(pinch, openh, u), None, (pos, 2 * CR2 + 0.0085 + 0.017 * u, Vector((0, 0, 1)))
    # rest, then raise and point at the car through the window
    T_P0 = 27.6; T_P1 = 28.5
    eye = EYE(t); car = CAR_P + Vector((0, 0, 0.65)); dirc = (car - eye).normalized()
    ptip = eye + dirc * 0.74 + Vector((0.0, -0.20, -0.15))
    bob = 0.018 * math.sin(2 * math.pi * 2.4 * (t - T_P1)) * ss(T_P1, T_P1 + 0.15, t) * (1 - ss(29.6, 30.2, t))
    ptip = ptip + Vector((0, 0, bob))
    if t < T_P0: return True, dR, uR, openh, None, (restR, 2 * CR2 + 0.0085 + 0.017, Vector((0, 0, 1)))
    if t < 33.6:
        u = ss(T_P0, T_P1, t); t0 = point_start()
        d = lerpv(dR, (dirc.x, dirc.y + 0.1, dirc.z), u); up = lerpv(uR, (0.05, 0.15, 1.0), u)
        p = lerp_d(dict(openh, ix=t0[1]), dict(SHOW, ix=(0.0, 0.0, 0.0)), ss(T_P0, T_P1, t)); p['th'] = t0[2] * (1 - u) + SHOW['th'] * u
        return True, d, up, p, t0[0].lerp(ptip, u), None
    u = ss(33.6, 35.0, t)
    return True, (dirc.x, dirc.y - 0.15, dirc.z + 0.05), (0.05, 0.15, 1.0), lerp_d(SHOW, openh, u), ptip.lerp(ptip + Vector((-0.05, 0.0, -0.10)), u), None

def point_start():
    """index tip, index angles and thumb flexion the resting (grip-solved) right hand has just before it rises to point,
    so the switch from grip-solved to tip-driven placement does not jump"""
    if 'PT0' not in G:
        tt = 27.6 - 1e-3; cm = camera(tt); vis, d, u, p, tip, grip = right_hand(tt)
        arm, (a, b) = pose_pinch('R', EYE(tt) + Vector((0, 0, -0.5)), d, u, p, cm, grip, shoulder_cam(cm, 'R', tt))
        pc_th = G['LASTPINCH']; G['PT0'] = (a.copy(), pinch_ix(pc_th[0]), pc_th[1])
    return G['PT0']

def left_hand(t):
    """only after the cut: holds the pouch rim and opens it (pinch on the cloth), then rests holding it"""
    if t < T_CUT: return False, (0.3, 1, -0.1), (0, 0, 1), REST_L, None, None
    dL = (1.0, -0.10, -0.35); uL = (-0.10, 0.25, 1.0)
    u = ss(T_BAG0, T_BAG1, t)
    r_m = 0.034 + (0.060 - 0.034) * u; z_m = 0.158 - 0.010 * u
    az = math.radians(155); rim = BAG_P + Vector((math.cos(az) * r_m, math.sin(az) * r_m, z_m - 0.004))
    pull = Vector((math.cos(az), math.sin(az), 0.6)) * 0.008 * ss(T_BAG0 - 0.1, T_BAG0 + 0.2, t) * (1 - ss(T_BAG1, T_BAG1 + 0.4, t))
    p = dict(ci=0.3, cm=0.55, cr=0.62, cp=0.68, sp=0.06, th=0.5, tha=0.85, soft=0.9, fl=0.0)
    return True, dL, uL, p, None, (rim + pull, 0.016, Vector((0, 1, 0)))

def pose_pinch(side, W0, d, u, p, cam_m, grip, sh):
    """solve index knuckle bend + thumb flexion so index and thumb tips sit target apart (relaxed pinch), centred on the grip point"""
    pos, tgt, ref = grip; best = None
    for pc in np.linspace(0.0, 1.0, 9):
        for th in np.linspace(0.15, 1.0, 9):
            q = dict(p); q['ix'] = pinch_ix(pc); q['th'] = th
            arm = pose_w(side, W0, d, u, P(**q), cam_m, None, shoulder=sh)
            dd = (tip_of(arm, 'index_3') - tip_of(arm, 'thumb_2')).length
            cost = abs(dd - tgt) + 0.006 * abs(pc - 0.5) + 0.006 * abs(th - 0.55)
            if best is None or cost < best[0]: best = (cost, pc, th)
    q = dict(p); q['ix'] = pinch_ix(best[1]); q['th'] = best[2]; G['LASTPINCH'] = (best[1], best[2])
    arm = pose_w(side, W0, d, u, P(**q), cam_m, None, shoulder=sh)
    a = tip_of(arm, 'index_3'); b = tip_of(arm, 'thumb_2'); off = pos - (a + b) / 2
    arm = pose_w(side, W0 + off, d, u, P(**q), cam_m, a + off, 'index_3', shoulder=sh)
    return arm, (a + off, b + off)

def P(**k): return hand_params(**k)

def arm_objs(side):
    key = 'arm' + side
    if key not in G: return []
    rig, ob = G[key]; cap = G.get(key + '_up'); objs = [ob] + ([cap] if cap else [])
    return objs + [h for h in G['HULLS'] if h.parent in objs]

L_UP = 0.285
def shoulder_world(side, t):
    yaw = math.radians(body_yaw(t)); return EYE(t) + Matrix.Rotation(yaw, 3, 'Z') @ Vector((0.18 if side == 'R' else -0.18, -0.02, -0.26))
def ik_forearm_dir(side, arm, t):
    """2-bone IK: elbow on the circle between shoulder and wrist, hanging down/outward; returns the forearm direction"""
    W = arm.matrix_world @ arm.pose.bones['hand'].head; E0 = arm.matrix_world @ arm.pose.bones['fa_a'].head
    Lf = (W - E0).length; S = shoulder_world(side, t); D = (W - S).length; dn = (W - S) / max(D, 1e-6)
    yaw = math.radians(body_yaw(t)); out = Matrix.Rotation(yaw, 3, 'Z') @ Vector((1.0 if side == 'R' else -1.0, 0, 0))
    h = Vector((0, 0, -1.0 if t < T_CUT else -0.35)) + out * 0.7; perp = h - dn * h.dot(dn)   # seated: elbow out, forearm clears the table edge
    perp = perp.normalized() if perp.length > 1e-6 else Vector((0, 0, -1))
    Lt = L_UP + Lf                                    # v2: long reaches protract the shoulder a little -> the elbow keeps a soft bend
    if D > 0.90 * Lt: S = S + dn * min(0.07, D - 0.90 * Lt); D = (W - S).length; dn = (W - S) / max(D, 1e-6); perp = (h - dn * h.dot(dn)).normalized()
    if D >= L_UP + Lf - 1e-3: E = S + dn * min(L_UP, D)
    else:
        a = (L_UP ** 2 - Lf ** 2 + D ** 2) / (2 * D); b = math.sqrt(max(L_UP ** 2 - a * a, 0.0)); E = S + dn * a + perp * b
    return tuple((W - E).normalized())

# ---------------------------------------------------------------- v2 secondary-motion layer (soft, natural hands; ported from pov2 arm_params)
# Every frame is rendered independently (sharded), so all filters are stateless: the raw hand function is sampled around t.
#  * gaussian smoothing of wrist position / direction / finger curls (no abrupt starts or stops; symmetric -> no lag at contacts)
#  * overlapping action: fingers follow the wrist with a per-finger lag (index 0.06 s ... pinky 0.13 s), 60/40 blend
#  * hand orientation trails the arm slightly; drag: fingers flex/extend against the wrist's velocity
#  * anticipation (small lift) before each grab, damped overshoot + settle after releases / arrivals
#  * slow fbm drift + low-amplitude tremor (calm; raised briefly after shock moments) + breath bob, different per hand
#  * all of it fades to zero inside contact windows, where the raw (contact-solved) pose is used exactly
SM_SIG = 0.15                     # smoothing sigma (s)
SM_DT = 1.0 / 48                  # sample step
SM_T0, SM_T1 = -0.50, 0.38        # sample window (covers the finger lag kernels)
FLAG = dict(ci=0.06, cm=0.084, cr=0.108, cp=0.132, th=0.05, sp=0.08)
CUTS = [T_CUT]                    # never smooth across a cut
# contact windows per side: (t0, t1, strength, kind) -> raw pose inside (strength 1 = exact, no noise), 0.3 s ramps
CONTACTS = {'R': [(T_VASE - 0.05, T_VASE + 0.8, 1.0, 'grab'), (T_C0 - 0.05, T_C1 + 0.1, 1.0, 'grab'), (T_OWL - 0.05, T_OWL + 0.65, 1.0, 'grab'),
                  (COINS[0]['tg'] - 0.05, COINS[0]['tg'] + 0.35, 1.0, 'grab'), (COINS[0]['tr'] - 0.15, COINS[0]['tr'] + 0.2, 1.0, 'rel'),
                  (COINS[1]['tg'] - 0.05, COINS[1]['tg'] + 0.35, 1.0, 'grab'), (COINS[1]['tr'] - 0.15, COINS[1]['tr'] + 0.2, 1.0, 'rel'),
                  (T_CUT - 0.01, COINS[0]['tg'] - 1.05, 0.6, 'rest'), (COINS[1]['tr'] + 0.95, 27.55, 0.6, 'rest'),
                  (27.45, 27.72, 1.0, 'rest')],          # exact at the grip-solved -> tip-driven switch (point_start, 27.6)
            'L': [(T_CUT - 0.01, 36.0, 0.85, 'rest')]}
# damped overshoot + settle after an arrival: (t0, amplitude m, freq Hz, decay s)
SETTLE = {'R': [(T_VASE + 1.6, 0.005, 1.6, 0.25), (9.0, 0.005, 1.6, 0.25), (T_OWL + 1.4, 0.005, 1.6, 0.25), (28.5, 0.006, 1.5, 0.3)], 'L': []}
SHOCKS = [(T_VRISE1, 0.5), (T_CF1, 0.5), (T_OF1, 0.5)]         # (t, gain): tremor raised briefly after these moments
NOISE_T0 = 0.0                                                 # noise time base (Seq 3 continues at 35)
SIDE_DELAY = None                                              # optional fn(side, t) -> delay (s) of that hand's raw timeline
NZH = {s: [Noise(900 + 31 * i + (0 if s == 'R' else 400)) for i in range(18)] for s in 'RL'}

def _seg(t):
    a, b = -1e9, 1e9
    for c in CUTS:
        if c <= t: a = max(a, c)
        else: b = min(b, c)
    return a, b - 1e-4

def _plateau(t, t0, t1, r=0.3):
    return ss(t0 - r, t0, t) * (1 - ss(t1, t1 + r, t))

def contact_w(side, t):
    return max([s_ * _plateau(t, a, b) for a, b, s_, k in CONTACTS[side]] + [0.0])

def tremor_amp(t):
    a = 1.0
    for ts, g in SHOCKS: a += g * ss(ts - 0.05, ts + 0.15, t) * math.exp(-max(t - ts - 0.15, 0.0) / 1.4)
    return a

def _raw(side, t):
    if SIDE_DELAY is not None: t = t - SIDE_DELAY(side, t)
    return (right_hand if side == 'R' else left_hand)(t)

def _rot(v, axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, Vector(axis).normalized()) @ Vector(v)

def hand_state(side, t):
    """smoothed + secondary motion version of right_hand / left_hand(t) (same return shape)"""
    raw = _raw(side, t); vis, d0, u0, p0, tip0, grip0 = raw
    c = contact_w(side, t)
    if c >= 0.999 or (grip0 is None and tip0 is None): return raw
    mode = grip0 is not None; a, b = _seg(t)
    acc = {}; W = 0.0; Wl = {k: 0.0 for k in FLAG}; Wr = 0.0
    pos_s = Vector((0, 0, 0)); vel = Vector((0, 0, 0)); dist_s = 0.0; d_s = Vector((0, 0, 0)); u_s = Vector((0, 0, 0))
    pl = {k: 0.0 for k in FLAG}
    n = int(round((SM_T1 - SM_T0) / SM_DT))
    for i in range(n + 1):
        tau = SM_T0 + i * SM_DT; ts = min(max(t + tau, a), b)
        r = raw if abs(tau) < 1e-9 else _raw(side, ts)
        if (r[5] is not None) != mode or (r[5] is None and r[4] is None): continue
        w = math.exp(-0.5 * (tau / SM_SIG) ** 2); wr = math.exp(-0.5 * ((tau + 0.035) / SM_SIG) ** 2)   # orientation trails 35 ms
        pp = r[5][0] if mode else r[4]
        pos_s += Vector(pp) * w; vel += Vector(pp) * (w * tau / SM_SIG ** 2); W += w
        if mode: dist_s += r[5][1] * w
        d_s += Vector(r[1]).normalized() * wr; u_s += Vector(r[2]).normalized() * wr; Wr += wr
        for k, v in r[3].items():
            if k not in p0: continue
            if isinstance(v, tuple): acc[k] = tuple(x + y * w for x, y in zip(acc.get(k, (0.0,) * len(v)), v))
            else: acc[k] = acc.get(k, 0.0) + v * w
        for k, lg in FLAG.items():
            wl = math.exp(-0.5 * ((tau + lg) / SM_SIG) ** 2); Wl[k] += wl; pl[k] += r[3].get(k, p0.get(k, 0.0)) * wl
    pos_s /= W; vel /= W; d_s = d_s / Wr; u_s = u_s / Wr
    p = {k: (tuple(x / W for x in v) if isinstance(v, tuple) else v / W) for k, v in acc.items()}
    for k in p0:
        if k not in p: p[k] = p0[k]
    for k in FLAG:   # overlapping action: fingers follow the wrist
        if k in p and Wl[k] > 0: p[k] = 0.6 * pl[k] / Wl[k] + 0.4 * p[k]
    # ---- secondary motion (fades out in contact)
    # (the contact blend at the end fades all of this out; no double attenuation)
    tn = t + NOISE_T0; k_ = 1.0; nz = NZH[side]; A = tremor_amp(t); sg = 1.0 if side == 'R' else -1.0; ph = 0.0 if side == 'R' else 3.7
    dn = d_s.normalized(); un = (u_s - dn * u_s.dot(dn)).normalized(); xn = dn.cross(un)
    off = Vector((fbm(nz[0], tn + ph, 0.32), fbm(nz[1], tn + ph, 0.28), fbm(nz[2], tn + ph, 0.30))) * 0.0032          # slow drift (~3 mm)
    off += Vector((nz[3](tn, 4.3), nz[4](tn, 4.7), nz[5](tn, 4.1))) * (0.00018 * A)                                  # tremor (0.2 mm calm)
    br = math.sin(2 * math.pi * (0.26 * tn + (0.0 if side == 'R' else 0.06)))                                       # breath bob, L a bit later
    off += Vector((0, 0, 0.0016 if side == 'R' else 0.0012)) * br
    # anticipation: a small lift ~0.3 s before each grab lands
    for a0, b0, s_, kind in CONTACTS[side]:
        if kind == 'grab': off += Vector((0, 0, 0.004)) * math.exp(-((t - a0 + 0.30) / 0.12) ** 2)
    # overshoot + settle after arrivals / releases
    for t0, amp, fq, dec in SETTLE[side]:
        if 0.0 < t - t0 < 1.4:
            q1 = _raw(side, t0 - 0.02); q0 = _raw(side, t0 - 0.30)
            P1 = Vector(q1[5][0] if q1[5] else q1[4]); P0_ = Vector(q0[5][0] if q0[5] else q0[4]); dv = P1 - P0_
            if dv.length > 1e-4: off += dv.normalized() * amp * math.exp(-(t - t0) / dec) * math.sin(2 * math.pi * fq * (t - t0))
    pos = pos_s + off * k_
    # orientation drift / tremor: flex about the hand's side axis, twist about the forearm, slight deviation
    fl = (2.2 * fbm(nz[6], tn + ph, 0.40) + 0.35 * A * nz[7](tn, 4.4)) * k_
    tw = (2.6 * fbm(nz[8], tn + ph, 0.33) + 0.35 * A * nz[9](tn, 3.9)) * k_ * sg
    dvd = (1.2 * fbm(nz[10], tn + ph, 0.37)) * k_
    dn2 = _rot(dn, xn, fl); un2 = _rot(un, xn, fl); un2 = _rot(un2, dn2, tw); dn2 = _rot(dn2, un2, dvd)
    # drag: fingers flex when the back of the hand leads, extend when the palm leads (pov2: from wrist velocity)
    p['drag'] = max(-0.35, min(0.35, 0.7 * vel.dot(un) / 0.5)) * (1 - c) + p0.get('drag', 0.0) * c
    for i, kk in enumerate(('ci', 'cm', 'cr', 'cp')):
        if kk in p: p[kk] += (0.022 * fbm(nz[11 + i], tn + ph, 0.45) + 0.008 * A * nz[15](tn + i, 4.0)) * k_
    if 'th' in p: p['th'] += 0.02 * fbm(nz[16], tn + ph, 0.4) * k_
    if 'sp' in p: p['sp'] = max(0.0, p['sp'] + 0.02 * fbm(nz[17], tn + ph, 0.35) * k_)
    # ---- blend to the raw (exact) pose in contact
    if c > 0:
        pos = pos.lerp(Vector(grip0[0] if mode else tip0), c)
        dn2 = dn2.lerp(Vector(d0).normalized(), c); un2 = un2.lerp(Vector(u0).normalized(), c)
        for k, v in p0.items():
            if k in p and not isinstance(v, tuple): p[k] = p[k] * (1 - c) + v * c
            elif k in p: p[k] = tuple(x * (1 - c) + y * c for x, y in zip(p[k], v))
        dist_s = (dist_s / W) * (1 - c) + (grip0[1] if mode else 0.0) * c
    elif mode: dist_s = dist_s / W
    if mode: return vis, tuple(dn2), tuple(un2), p, None, (pos, dist_s, grip0[2])
    return vis, tuple(dn2), tuple(un2), p, pos, None

def place_hand(side, t, cam_m):
    vis, d, u, p, tip, grip = hand_state(side, t)
    sh = shoulder_cam(cam_m, side, t)
    W0 = EYE(t) + Vector((0, 0, -0.5))
    tip = tip if tip is not None else EYE(t) + Vector((0, 0.3, -0.6))
    for it in range(3 if vis else 1):
        if grip is not None: arm, g = pose_pinch(side, W0, d, u, p, cam_m, grip, sh)
        else: arm = pose_w(side, W0, d, u, P(**p), cam_m, tip, 'index_3', shoulder=sh); g = None
        if vis and it < 2: d = ik_forearm_dir(side, arm, t)
    for o in arm_objs(side): o.hide_render = not vis
    return arm, g, vis

# ---------------------------------------------------------------- scene
def glow_card_mat(name, col, star=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = node(nt, 'ShaderNodeTexCoord'); A = val(nt, 'A', 0.0)
    x, y, z = sep(nt, tc.outputs['Object']); r = vm(nt, 'LENGTH', tc.outputs['Object'], out=1)
    core = mth(nt, 'POWER', mth(nt, 'SUBTRACT', 1.0, r, clamp=True), 3.0)
    if star:
        sx = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MULTIPLY', mth(nt, 'ABSOLUTE', y), 14.0), clamp=True), mth(nt, 'SUBTRACT', 1.0, mth(nt, 'ABSOLUTE', x), clamp=True))
        sy = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MULTIPLY', mth(nt, 'ABSOLUTE', x), 14.0), clamp=True), mth(nt, 'SUBTRACT', 1.0, mth(nt, 'ABSOLUTE', y), clamp=True))
        core = mth(nt, 'ADD', mth(nt, 'POWER', mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MULTIPLY', r, 2.5), clamp=True), 2.0), mth(nt, 'MAXIMUM', sx, sy))
    a = mth(nt, 'MULTIPLY', core, A, clamp=True)
    em = node(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (*col, 1); em.inputs['Strength'].default_value = 5.0
    trn = node(nt, 'ShaderNodeBsdfTransparent'); mx = node(nt, 'ShaderNodeMixShader'); o = node(nt, 'ShaderNodeOutputMaterial')
    link(nt, a, mx.inputs[0]); link(nt, trn.outputs[0], mx.inputs[1]); link(nt, em.outputs[0], mx.inputs[2]); link(nt, mx.outputs[0], o.inputs['Surface'])
    return m
def card(name, mat):
    me = bpy.data.meshes.new(name); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new(name, me); G['sc'].collection.objects.link(o); me.materials.append(mat); camera_only(o); return o
def billboard(o, pos, size, cam_m):
    o.matrix_world = Matrix.Translation(Vector(pos)) @ (cam_m.to_3x3().to_4x4()) @ Matrix.Diagonal((size, size, size, 1))

def build():
    sc = reset()
    if os.environ.get('DENOISE') == '0': sc.cycles.use_denoising = False     # local qemu tests only
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.22, 0.25, 0.30, 1)
    room = build_room(); build_props(); build_outside()
    vase = build_vase(); clock, clock_parts = build_clock(); owl, owl_parts = build_owl()
    gm = gold_plain('gold_items'); items = build_table_gold(gm); bag = build_bag()
    coins = []
    for k, c in enumerate(COINS):
        prof = [(0.0, -CT2 / 2), (CR2 - 0.0005, -CT2 / 2), (CR2, -CT2 / 2 + 0.0004), (CR2, CT2 / 2 - 0.0004), (CR2 - 0.0005, CT2 / 2), (0.0, CT2 / 2)]
        o = lathe('pick%d' % k, prof, gm, 40); o.rotation_mode = 'QUATERNION'; add_outline(o, 0.0004); coins.append(o)
    # lights: sun through the right-wall window, sky light from the window, warm room fill, pendant
    sun = light('sun', 'SUN', (1.0, 0.90, 0.76), 3.0); sun.data.angle = math.radians(2.0); aim(sun, (0.55, 0.30, -0.78))   # from behind the house: lights the street, not the room
    win = light('window', 'AREA', (0.82, 0.88, 1.0), 16.0, loc=(RWX - 0.05, (WIN[0] + WIN[1]) / 2, (WIN[2] + WIN[3]) / 2))
    win.data.shape = 'RECTANGLE'; win.data.size = WIN[1] - WIN[0]; win.data.size_y = WIN[3] - WIN[2]; aim(win, (-1, 0, -0.2))
    fill = light('roomfill', 'AREA', (1.0, 0.92, 0.82), 22.0, loc=(0.2, -0.3, 2.62)); fill.data.size = 3.0; aim(fill, (0, 0, -1))
    front = light('frontfill', 'AREA', (1.0, 0.93, 0.84), 9.0, loc=(0.0, -0.4, 2.1)); front.data.size = 1.6; aim(front, (0, 1, -0.55))
    sbf = light('sbfill', 'AREA', (1.0, 0.94, 0.86), 7.0, loc=(0.0, 0.2, 2.4)); sbf.data.size = 1.8; aim(sbf, (0, 0.55, -1))
    pend = light('pendant', 'POINT', (1.0, 0.80, 0.58), 15.0, 0.18, loc=(0.0, -0.4, 2.0))   # v2: softer
    for l_ in (fill, front, sbf):
        try: l_.visible_glossy = False
        except Exception: pass
    # polished gold must not mirror the sun disc (Seq 1 blow-out): gold-capable objects take sky/room light only
    nc = bpy.data.collections.new('rx_nogold')
    golds = [vase] + clock_parts + owl_parts + items + coins
    for o in golds: nc.objects.link(o)
    for co in nc.collection_objects: co.light_linking.link_state = 'EXCLUDE'
    sun.light_linking.receiver_collection = nc
    tapm = glow_card_mat('tapglow', (1.0, 0.82, 0.5))
    fx = {}
    for ev in ('vase', 'clock', 'owl'):
        fx[ev] = dict(tap=card('tap_' + ev, glow_card_mat('tap_' + ev, (1.0, 0.82, 0.5))),
                      sp=[card('sp_%s%d' % (ev, k), glow_card_mat('sp_%s%d' % (ev, k), (1.0, 0.85, 0.5), star=True)) for k in range(6)])
    S = dict(vase=vase, clock=clock, clock_parts=clock_parts, owl=owl, owl_parts=owl_parts, bag=bag, coins=coins, items=items, fx=fx)
    S['solids'] = dict(vase=[vase], clock=clock_parts, owl=owl_parts, bag=[bag], sideboard=[bpy.data.objects['sb']], table=[bpy.data.objects['dtable']],
                       coins=coins, items=items)
    compositor()
    return S

def skin_lights_pov2(cam_m, mid):
    if 'SKL2' not in G:
        k = light('skinfill', 'AREA', (1.0, 0.80, 0.64), 1.2, 0.6); b = light('skinbounce', 'AREA', (1.0, 0.76, 0.58), 0.6, 0.8)
        col = bpy.data.collections.new('rx_skin')
        for o in G['ARMS']: col.objects.link(o)
        for l_ in (k, b): l_.light_linking.receiver_collection = col
        G['SKL2'] = (k, b)
    k, b = G['SKL2']; R = cam_m.to_3x3(); c = cam_m.translation; mid = Vector(mid)
    k.location = c + R @ Vector((-0.35, 0.25, 0.05)); aim(k, tuple(mid - k.location))
    b.location = c + R @ Vector((0.1, -0.55, -0.35)); aim(b, tuple(mid - b.location))

def set_fx(S, ev, t, t0, contact_w, spread_r, t_done, cam_m, done_pt):
    f = S['fx'][ev]; ta = math.exp(-((t - t0 - 0.08) / 0.16) ** 2)
    f['tap'].hide_render = ta < 0.02 or t >= T_CUT
    f['tap'].active_material.node_tree.nodes['A'].outputs[0].default_value = 0.8 * ta
    billboard(f['tap'], contact_w + (cam_m.translation - contact_w).normalized() * 0.006, 0.008 + 0.014 * ta, cam_m)
    rr = np.random.RandomState(dict(vase=31, clock=47, owl=59)[ev])
    for k, sp in enumerate(f['sp']):
        s0 = t0 + 0.15 + k * 0.30 + rr.uniform(0, 0.1); life = 0.35
        if k == 5: s0 = t_done; aa = math.exp(-((t - t_done - 0.15) / 0.18) ** 2)
        else: aa = math.exp(-((t - s0 - life / 2) / (life / 3)) ** 2) if s0 - 0.2 < t < s0 + life + 0.2 else 0.0
        sp.hide_render = aa < 0.02 or t >= T_CUT
        if sp.hide_render: continue
        ang = rr.uniform(0, 2 * math.pi); rad = spread_r * (0.3 + 0.7 * (k + 1) / 5)
        wp = contact_w + Vector((math.cos(ang) * rad, 0, math.sin(ang) * rad * 0.8)) if k < 5 else done_pt
        sp.active_material.node_tree.nodes['A'].outputs[0].default_value = aa
        billboard(sp, wp + (cam_m.translation - wp).normalized() * 0.01, (0.006 if k < 5 else 0.013) * (0.6 + 0.4 * aa), cam_m)

def gold_values(nt, rv, rf, ve, lv=None):
    nt.nodes['RV'].outputs[0].default_value = rv; nt.nodes['RF'].outputs[0].default_value = rf; nt.nodes['VE'].outputs[0].default_value = ve
    if lv is not None: nt.nodes['LV'].outputs[0].default_value = lv

def frame_state(S, t):
    cam_m = camera(t); cam = G['CAM']; cam.matrix_world = cam_m
    # per-shot exposure trim so the sideboard, the table and the window shot read at the same brightness as Seq 1 (no jump at the cut)
    G['sc'].view_settings.exposure = L.CFG['EXPO'] + (0.45 if t < T_CUT else -0.30 + 0.35 * ss(26.6, 28.0, t))
    cam.data.lens = 24.0; cam.data.dof.aperture_fstop = 5.6 + 2.4 * ss(26.6, 28.0, t)   # f/8 for the window shot: hand and car both readable
    # --- gold growth
    after = t >= T_CUT
    # vase: veins from the fingertip, then liquid gold rises from the foot to the lip
    uv = ss(T_VASE, T_VASE + 1.0, t); ul = ss(T_VRISE0, T_VRISE1, t)
    ve = ss(T_VASE, T_VASE + 0.25, t) * (1 - 0.85 * ss(T_VRISE1 - 0.3, T_VRISE1 + 0.8, t))
    gold_values(S['vase'].active_material.node_tree, 0.002 + 0.09 * uv ** 0.8 if t >= T_VASE else -1.0, 1.0 if t >= T_VRISE1 + 0.5 else -1.0,
                0.16 * ve, -0.02 + 0.34 * ul if t >= T_VRISE0 else -1.0)
    # clock: the gold follows the fingertip trail, then floods the whole clock
    xB = -0.07 + 0.14 * ss(T_C0, T_C1, t) * 0.85 + 0.14 * 0.15 * min(1.0, max(0.0, (t - T_C0) / (T_C1 - T_C0)))
    rvC = (0.006 + 0.012 * ss(T_C0, T_C1, t) + 0.03 * ss(T_C1, T_C1 + 0.6, t)) if t >= T_C0 else -1.0
    rfC = (-0.004 + 0.34 * ss(T_C1 - 0.2, T_CF1, t) ** 1.3) if t >= T_C1 - 0.2 else -1.0
    if t >= T_CF1 + 0.5: rfC = 1.0
    rfC = max(rfC, 0.012 * ss(T_C0, T_C0 + 0.3, t) - 0.006 if t >= T_C0 else -1.0)
    veC = ss(T_C0, T_C0 + 0.25, t) * (1 - 0.85 * ss(T_CF1 - 0.3, T_CF1 + 0.8, t))
    for nm in ('clockwood', 'clockdial', 'clockhands'):
        nt = bpy.data.materials[nm].node_tree; gold_values(nt, rvC, rfC, 0.16 * veC)
        pB, _ = clock_top(xB); nt.nodes['B'].inputs[0].default_value = pB.x; nt.nodes['B'].inputs[2].default_value = pB.z
    # owl: from the head down to the plinth
    uo = ss(T_OWL, T_OWL + 0.8, t); uf = ss(T_OWL + 0.35, T_OF1, t)
    veO = ss(T_OWL, T_OWL + 0.25, t) * (1 - 0.85 * ss(T_OF1 - 0.3, T_OF1 + 0.8, t))
    rfO = (-0.004 + 0.24 * uf ** 1.2 if t >= T_OWL + 0.35 else -1.0) if t < T_OF1 + 0.5 else 1.0
    gold_values(bpy.data.materials['owl'].node_tree, 0.002 + 0.06 * uo ** 0.8 if t >= T_OWL else -1.0, rfO, 0.16 * veO)
    if after:   # everything is gold now, moved onto the dining table
        S['vase'].location = (1.86, -0.40, DT); gold_values(S['vase'].active_material.node_tree, 1.0, 1.0, 0.0, 1.0)
        S['clock'].location = (1.92, -0.86, DT); S['clock'].rotation_euler = (0, 0, math.radians(-110))
        S['owl'].location = (1.72, -0.64, DT); S['owl'].rotation_euler = (0, 0, math.radians(-80))
        for nm in ('clockwood', 'clockdial', 'clockhands'): gold_values(bpy.data.materials[nm].node_tree, 1.0, 1.0, 0.0)
        gold_values(bpy.data.materials['owl'].node_tree, 1.0, 1.0, 0.0)
    for o in S['items'] + [S['bag']]: o.hide_render = not after
    for o in S['items']:
        for h in G['HULLS']:
            if h.parent == o: h.hide_render = not after
    for h in G['HULLS']:
        if h.parent == S['bag']: h.hide_render = not after
    ob_ = ss(T_BAG0, T_BAG1, t); S['bag'].data.shape_keys.key_blocks['open'].value = ob_
    rc = 0.031 + 0.024 * ob_; G['CORD'].scale = (rc, rc, 1.0); G['CORD'].hide_render = not after
    # --- hands
    armR, gR, visR = place_hand('R', t, cam_m)
    armL, gL, visL = place_hand('L', t, cam_m)
    # picked coins: on the table, in the pinch, then falling into the pouch
    mouth = BAG_P + Vector((0, 0, 0.21))
    for k, (o, c) in enumerate(zip(S['coins'], COINS)):
        rest = c['p'] + Vector((0, 0, DT + STACK * CT2 + CT2 / 2 + 0.0002))
        hid = not after
        if t < c['tg'] or gR is None:
            if t < c['tg']: o.matrix_world = Matrix.Translation(rest)
        if gR is not None and c['tg'] <= t < c['tr']:
            a, b = gR; ax = (a - b).normalized(); ctr = (a + b) / 2 - Vector((0, 0, 0.0085 - 0.004 * ss(c['tg'], c['tg'] + 0.4, t)))
            ref = Vector((0, 0, 1)); n = (ref - ax * ref.dot(ax)).normalized(); yv = n.cross(ax)
            ub = ss(c['tg'], c['tg'] + 0.35, t)   # fingers close: the coin eases from flat on its stack into the pinch (no pop)
            qg = Matrix((ax, yv, n)).transposed().to_quaternion(); q0 = Matrix.Identity(3).to_quaternion()
            o.matrix_world = Matrix.Translation(rest.lerp(ctr, ub)) @ q0.slerp(qg, ub).to_matrix().to_4x4()
        if t >= c['tr']:
            dt_ = t - c['tr']; p0 = mouth + Vector((0, -0.005, 0.0))   # release point = grip centre at release (deterministic)
            z = p0.z - 0.5 * 9.81 * dt_ ** 2; zmin = BAG_P.z + 0.02 + 0.004 * k
            o.matrix_world = Matrix.Translation(Vector((BAG_P.x, BAG_P.y + 0.004 * k, max(z, zmin)))) @ Matrix.Rotation(0.3 * k, 4, 'Z')
        o.hide_render = hid
        for h in G['HULLS']:
            if h.parent == o: h.hide_render = hid
    # --- fx cards
    vc = VASE_P + VASE_CONTACT_L; set_fx(S, 'vase', t, T_VASE, vc, 0.05, T_VRISE1, cam_m, VASE_P + Vector((0.02, -0.04, 0.27)))
    cc = CLOCK_P + clock_top(-0.07)[0]; set_fx(S, 'clock', t, T_C0, cc, 0.04, T_CF1, cam_m, CLOCK_P + Vector((0.03, -0.045, 0.11)))
    oc = OWL_P + OWL_CONTACT_L; set_fx(S, 'owl', t, T_OWL, oc, 0.04, T_OF1, cam_m, OWL_P + Vector((-0.02, -0.045, 0.12)))
    # --- focus: on what the fingertip is doing (f/5.6 keeps the touching hand readable)
    if t < T_CUT:
        if t < 1.5: fp = Vector((1.2, -0.4, 1.1))
        elif t < 5.4: fp = VASE_P + Vector((0, 0, 0.12))
        elif t < 9.2: fp = CLOCK_P + Vector((0, 0, 0.13))
        elif t < 13.2: fp = OWL_P + Vector((0, 0, 0.13))
        else: fp = CLOCK_P + Vector((0, 0, 0.12))
        if 1.5 <= t < 13.2 and visR: fp = fp.lerp(tip_of(armR, 'middle_2'), 0.35)
    else:
        fp = BAG_P + Vector((0, -0.08, 0.10)) if t < 26.6 else BAG_P.lerp(CAR_P + Vector((0, 0, 0.8)), ss(26.6, 28.2, t))
    fd = (fp - cam_m.translation).length
    if t >= 26.6: fd = (1 - ss(26.6, 28.2, t)) * (BAG_P + Vector((0, -0.08, 0.1)) - cam_m.translation).length + ss(26.6, 28.2, t) * 0.85
    cam.data.dof.focus_distance = fd
    mid = tip_of(armR, 'middle_1') if visR else (tip_of(armL, 'middle_1') if visL else cam_m.translation + cam_m.to_3x3() @ Vector((0, -0.3, -0.5)))
    skin_lights_pov2(cam_m, mid)
    return dict(t=t, visR=visR, visL=visL, focus=fd)

# ---------------------------------------------------------------- checks (dry pass): penetration, contact gaps, DOF blur on the hand
_BVH = {}
def _bvh(o, dg, static):
    if static and o.name in _BVH: return _BVH[o.name]
    b = BVHTree.FromObject(o, dg); r = (b, o.matrix_world.inverted().copy(), o.matrix_world.to_3x3().copy())
    if static: _BVH[o.name] = r
    return r

def _inside(b, p):
    """ray parity (two directions must agree) so convex edges/rims do not give false penetrations"""
    votes = 0
    for d in (Vector((0.31, 0.77, 0.56)).normalized(), Vector((-0.6, 0.2, -0.77)).normalized()):
        o = Vector(p); c = 0
        for _ in range(40):
            loc, nrm, idx, dist = b.ray_cast(o, d)
            if loc is None: break
            c += 1; o = loc + d * 1e-5
        votes += c % 2
    return votes == 2

def check(S, t, meta, armR, armL):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
    res = {}
    cam = G['CAM']; cm = cam.matrix_world; f = cam.data.lens / 1000.0; N = cam.data.dof.aperture_fstop; Sd = cam.data.dof.focus_distance
    for side in 'RL':
        key = 'arm' + side
        if key not in G: continue
        rig, ob = G[key]
        if ob.hide_render: continue
        ev = ob.evaluated_get(dg); me = ev.to_mesh(); n = len(me.vertices)
        co = np.empty(n * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[::5]; ev.to_mesh_clear()
        W = np.array(ob.matrix_world); co = co @ W[:3, :3].T + W[:3, 3]
        worst = {}; gap = {}
        for nm, objs in S['solids'].items():
            static = nm in ('sideboard', 'table') or (nm in ('vase', 'clock', 'owl') and t < T_CUT)
            for o in objs:
                if o.hide_render: continue
                bb = np.array([o.matrix_world @ Vector(c) for c in o.bound_box]); lo = bb.min(0) - 0.01; hi = bb.max(0) + 0.01
                sel = np.all((co > lo) & (co < hi), 1)
                if not sel.any(): continue
                b, Mi, R3 = _bvh(o, dg, static)
                for p in co[sel]:
                    pl = Mi @ Vector(p); loc, nrm, idx, dist = b.find_nearest(pl)
                    if loc is None: continue
                    if (pl - loc).dot(nrm) < 0 and _inside(b, pl):
                        if dist > worst.get(nm, 0):
                            worst[nm] = dist; pv = Vector(p); bb_ = None
                            for pbn in rig.pose.bones:
                                h_ = rig.matrix_world @ pbn.head; tl_ = rig.matrix_world @ pbn.tail; seg = tl_ - h_
                                u_ = max(0.0, min(1.0, (pv - h_).dot(seg) / max(seg.length_squared, 1e-9))); dd_ = (h_ + seg * u_ - pv).length
                                if bb_ is None or dd_ < bb_[0]: bb_ = (dd_, pbn.name)
                            res.setdefault('penpt' + side, {})[nm] = [round(float(x), 3) for x in p] + [bb_[1]]
                    elif dist < gap.get(nm, 1.0): gap[nm] = dist
        res['pen' + side] = {k: round(v * 1000, 1) for k, v in worst.items()}
        res['gap' + side] = {k: round(v * 1000, 1) for k, v in gap.items() if v < 0.02}
        # DOF blur (circle of confusion, px at 1920 wide) at the index tip
        tip = tip_of(rig, 'index_3'); D = (cm.inverted() @ tip).z * -1
        coc = (f * f / (N * max(Sd - f, 1e-3))) * abs(D - Sd) / max(D, 1e-3)
        res['coc' + side] = round(coc / 0.036 * 1920, 1)
        res['tip' + side] = [round(x, 4) for x in tip]
    meta.update(res)
    meta['cam'] = [round(x, 5) for x in list(cm.translation) + list(cm.to_quaternion())]
    return meta
