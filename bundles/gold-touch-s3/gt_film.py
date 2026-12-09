# Gold Touch, Sequence 3 (1:00-1:35 of the film; local t = 0..35 s, 840 frames @ 24): "first problem".
# Continues the end of Seq 2 (seated at the dining table under the window, table full of gold, right hand lowering
# from pointing at the car). The happy music cuts. A glass of water: her fingers close around it, gold veins spread from
# the contact, glass AND water turn to gold, she snaps her hand back ("na... man faghat mikhastam ab bokhoram!").
# The phone on the table buzzes; she picks it up, gold creeps over it from her thumb, the screen glitches and dies.
# Narration over both hands raised in front of her eyes; she turns them, looks at her fingers, then leans back and
# hides them in her jeans pockets. The head lifts back to the gold glass and the dead gold phone.
# Same look, hands and pipeline as Seq 1/2: the Seq 2 scene is imported from gt_s2.py (verbatim copy + 2 tiny hooks)
# and its module globals (EYE, camera, body_yaw, right_hand, left_hand, T_CUT) are re-pointed to this sequence.
import bpy, math, os
import numpy as np
from mathutils import Matrix, Vector, Quaternion
from fz_lib import *
import fz_lib as L
from pov_motion import ss, Noise, fbm
import gt_s2 as S2
from gt_s2 import (DT, BAG_P, CAR_P, COINS, CR2, CT2, vtr, lerpv, lerp_d, val, gold_fx_mat, gold_plain, REST_R, REST_L, REACH,
                   P, tip_of, pinch_ix, pose_pinch, arm_objs, glow_card_mat, card, billboard, skin_lights_pov2, gold_values)

# ---------------------------------------------------------------- Seq 2 end state (captured BEFORE re-pointing the S2 globals)
END_CAM = S2.camera(35.0)
END_R = S2.right_hand(35.0)          # (vis, d, u, params, tip, None)
END_L = S2.left_hand(35.0)           # (vis, d, u, params, None, grip on the pouch rim)
END_EYE = S2.EYE(35.0)

# ---------------------------------------------------------------- layout (world; body faces +x, her right is -y)
GL_P = Vector((1.335, -1.10, DT)); GL_H = 0.118; WATER_Z = 0.082
def gl_r(z): return 0.031 + 0.006 * max(0.0, min(z, GL_H)) / GL_H          # outer glass radius at local height z
PH_P = Vector((1.29, -0.86, DT)); PW = 0.071; PL = 0.148; PT = 0.0085       # phone: width x length x thickness
HIP_X = 0.80; BODY_Y = -0.84; WAIST = Vector((0.84, BODY_Y, 0.63))
TH = {s: (Vector((HIP_X, BODY_Y + sg * 0.080, 0.535)), Vector((1.28, BODY_Y + sg * 0.072, 0.53))) for s, sg in (('R', -1), ('L', 1))}
TH_R0, TH_R1 = 0.085, 0.064
def th_r(s): return TH_R0 + (TH_R1 - TH_R0) * s / (TH['R'][1] - TH['R'][0]).length
POCK_PH0, POCK_PH1 = math.radians(-28), math.radians(100)    # pocket panel spans this angle around the thigh (0 = top, + = outer side)
def pock_s_open(ph): return 0.13 + 0.08 * (ph - POCK_PH0) / (POCK_PH1 - POCK_PH0)
POCK_S_END = 0.31
def thigh_pt(side, s, ph, off):
    a, b = TH[side]; ax = (b - a).normalized(); out = Vector((0, -1, 0)) if side == 'R' else Vector((0, 1, 0))
    up = Vector((0, 0, 1)); up = (up - ax * up.dot(ax)).normalized()
    return a + ax * s + (up * math.cos(ph) + out * math.sin(ph)) * (th_r(s) + off), ax, (up * math.cos(ph) + out * math.sin(ph))

# ---------------------------------------------------------------- timeline (local seconds)
T_RL = 1.4                                  # right hand lowered out of frame
T_RR0 = 2.35; T_G = 4.1; T_GF = 6.7         # reach for the glass (v2: starts earlier -> slower, softer reach), contact, glass fully gold
T_WG0 = 5.5; T_WG1 = 7.0                    # the water surface turns to gold
T_PB = 6.95; T_PB1 = 7.4                    # hand snaps back (v2: 0.45 s, softer)
T_CH = 7.55                                 # character line (Leda) ~3.2 s
T_BUZZ = 10.6                               # phone buzzes, screen wakes
T_PR0 = 11.15; T_PG = 12.6; T_PL1 = 13.7    # reach (v2: slower), grip, lifted to the face
T_FL0 = 14.05; T_DEAD = 14.6; T_PF = 16.0   # screen glitches, dies; phone fully gold
T_N1 = 15.0                                 # narrator 1 (6.05 s)
T_PD0 = 16.8; T_PD1 = 17.9; T_PW = 18.7     # phone set down, released, hand out of frame
T_UP0 = 19.0; T_UP1 = 20.1                  # both hands rise in front of the eyes
T_N2 = 21.5                                 # narrator 2 (5.9 s)
T_TU0 = 22.4; T_TU1 = 23.3; T_TB0 = 24.3; T_TB1 = 25.0   # right hand turns to show its back, then back
T_HD0 = 25.85; T_HD1 = 26.55; T_HD2 = 27.15 # hide: lean back + down to the pocket mouths, in
T_LIFT0 = 29.3; T_LIFT1 = 31.4              # head lifts back to the gold glass and phone

# ---------------------------------------------------------------- camera (continues Seq 2's last frame exactly)
E0 = END_EYE; TG0 = Vector((8.25, -0.97, 0.5))
EYE3 = vtr([(0.0, tuple(E0)), (0.5, (0.97, -0.84, 1.245)), (2.2, (0.96, -0.86, 1.20)), (3.0, (0.98, -0.88, 1.18)), (4.1, (1.04, -0.93, 1.12)),
            (6.9, (1.045, -0.935, 1.115)), (7.25, (0.95, -0.87, 1.19)), (8.4, (0.935, -0.86, 1.205)), (10.2, (0.94, -0.85, 1.20)),
            (11.5, (0.95, -0.85, 1.19)), (12.6, (0.96, -0.85, 1.18)), (13.7, (0.94, -0.85, 1.20)), (16.6, (0.95, -0.85, 1.195)),
            (18.0, (0.95, -0.85, 1.19)), (19.0, (0.94, -0.84, 1.20)), (20.1, (0.93, -0.84, 1.21)), (25.7, (0.93, -0.84, 1.21)),
            (26.6, (0.765, -0.84, 1.14)), (29.2, (0.76, -0.84, 1.135)), (31.4, (0.92, -0.85, 1.20)), (35.0, (0.97, -0.87, 1.185))])
TGT3 = vtr([(0.0, tuple(TG0)), (0.45, (8.1, -0.98, 0.45)), (1.3, (3.0, -1.02, 0.80)), (2.2, (1.40, -1.06, 0.80)), (3.2, (1.37, -1.08, 0.80)),
            (4.2, (1.34, -1.09, DT + 0.06)), (6.9, (1.345, -1.09, DT + 0.065)), (7.25, (1.35, -1.08, DT + 0.08)), (10.2, (1.34, -1.07, DT + 0.06)),
            (11.3, (1.31, -0.87, DT + 0.01)), (12.6, (1.30, -0.87, DT + 0.01)), (13.7, (1.24, -0.875, 1.03)), (16.7, (1.245, -0.875, 1.025)),
            (17.9, (1.31, -0.88, DT + 0.02)), (18.9, (1.35, -0.98, DT + 0.03)), (20.1, (1.30, -0.84, 1.13)), (21.4, (1.30, -0.86, 1.125)),
            (22.6, (1.30, -0.92, 1.135)), (24.5, (1.30, -0.91, 1.13)), (25.6, (1.30, -0.83, 1.12)), (26.6, (1.10, -0.84, 0.585)),
            (29.2, (1.11, -0.84, 0.585)), (31.4, (1.40, -0.98, 0.80)), (35.0, (1.38, -0.99, 0.79))])
NZ = S2.NZ

def EYE(t): return EYE3(t)
def body_yaw(t): return -90.0

def camera(t):
    eye = EYE(t); tgt = TGT3(t).lerp(S2.smooth_vec(TGT3, t, S2.CAM_SIG, 0.0, 35.0), ss(0.0, 0.6, t))   # v2: softer glances
    d = (tgt - eye).normalized(); q = d.to_track_quat('-Z', 'Y')
    tt = t + 35.0 + 37.0                    # same drift formula and phase as Seq 2 after its cut -> seamless at t=0
    yaw = 0.55 * fbm(NZ[0], tt, 0.22) + 0.22 * fbm(NZ[3], tt, 0.7)
    pit = 0.45 * fbm(NZ[1], tt, 0.2) + 0.18 * fbm(NZ[4], tt, 0.8)
    rol = 0.5 * fbm(NZ[2], tt, 0.15) - 0.6
    # recoil jolt when she snaps the hand back from the glass; small freeze-shiver while the phone dies
    pit += 1.6 * math.exp(-((t - T_PB - 0.12) / 0.14) ** 2) - 0.5 * math.exp(-((t - T_PB - 0.42) / 0.2) ** 2)
    yaw += 0.16 * math.sin(2 * math.pi * 4.0 * t) * ss(T_FL0, T_FL0 + 0.2, t) * (1 - ss(T_DEAD + 0.4, T_DEAD + 1.0, t))
    R = q.to_matrix() @ Matrix.Rotation(math.radians(yaw), 3, 'Y') @ Matrix.Rotation(math.radians(pit), 3, 'X') @ Matrix.Rotation(math.radians(rol), 3, 'Z')
    return Matrix.Translation(eye) @ R.to_4x4()

# re-point the Seq 2 module so its hand/IK helpers work for this sequence (seated, body faces +x the whole time)
S2.EYE = EYE; S2.body_yaw = body_yaw; S2.camera = camera; S2.T_CUT = -1.0

# ---------------------------------------------------------------- materials (fake clear glass / water / phone screen)
def glass_sh(tint=(0.95, 0.985, 0.975), ior=1.45, rough=0.03, edge=0.25):
    def f(nt):
        tr = node(nt, 'ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (*tint, 1)
        gl = node(nt, 'ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = rough
        fr = node(nt, 'ShaderNodeFresnel'); fr.inputs['IOR'].default_value = ior
        lw = node(nt, 'ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
        fac = mth(nt, 'ADD', mth(nt, 'MULTIPLY', fr.outputs[0], 0.9), mth(nt, 'MULTIPLY', lw.outputs['Facing'], edge), clamp=True)
        geo = node(nt, 'ShaderNodeNewGeometry')      # exit (back-facing) surfaces: plain transparent (Fresnel TIR there made the glass read black)
        fac = mth(nt, 'MULTIPLY', fac, mth(nt, 'SUBTRACT', 1.0, geo.outputs['Backfacing']))
        mx = node(nt, 'ShaderNodeMixShader'); link(nt, fac, mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, gl.outputs[0], mx.inputs[2])
        return mx.outputs[0]
    return f

def screen_sh(nt):
    """lock-screen wallpaper (emission * ON) with horizontal glitch bands (GL), over black glass"""
    t = tex_node(nt, 'wallpaper.png'); ON = val(nt, 'ON', 0.0); GL = val(nt, 'GL', 0.0); GP = val(nt, 'GP', 0.0)
    uv = node(nt, 'ShaderNodeTexCoord'); x, y, z = sep(nt, uv.outputs['UV'])
    band = mth(nt, 'LESS_THAN', mth(nt, 'FRACT', mth(nt, 'ADD', mth(nt, 'MULTIPLY', y, 9.0), GP)), 0.18)
    shift = mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', band, GL), 0.08)
    link(nt, comb(nt, mth(nt, 'FRACT', mth(nt, 'ADD', x, shift)), y, 0.0), t.inputs['Vector'])
    col = mixc(nt, mth(nt, 'MULTIPLY', band, mth(nt, 'MULTIPLY', GL, 0.7)), t.outputs['Color'], (0.55, 0.85, 1.0))
    em = node(nt, 'ShaderNodeEmission'); link(nt, col, em.inputs['Color']); link(nt, mth(nt, 'MULTIPLY', ON, 1.5), em.inputs['Strength'])
    gl = node(nt, 'ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.10; gl.inputs['Color'].default_value = (0.05, 0.05, 0.055, 1)
    df = node(nt, 'ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (0.01, 0.01, 0.012, 1)
    mg = node(nt, 'ShaderNodeMixShader'); mg.inputs[0].default_value = 0.35; link(nt, df.outputs[0], mg.inputs[1]); link(nt, gl.outputs[0], mg.inputs[2])
    ad = node(nt, 'ShaderNodeAddShader'); link(nt, mg.outputs[0], ad.inputs[0]); link(nt, em.outputs[0], ad.inputs[1])
    return ad.outputs[0]

def jeans_fn(stitch_v=None):
    def f(nt):
        tc = node(nt, 'ShaderNodeTexCoord')
        nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 60; nz.inputs['Detail'].default_value = 6; link(nt, tc.outputs['Object'], nz.inputs['Vector'])
        w = node(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='DIAGONAL'); w.inputs['Scale'].default_value = 900.0; link(nt, tc.outputs['Object'], w.inputs['Vector'])
        c = mixc(nt, mth(nt, 'ADD', mth(nt, 'MULTIPLY', nz.outputs['Fac'], 0.7), mth(nt, 'MULTIPLY', w.outputs['Fac'], 0.25)), lin('#2c4566'), lin('#4a6a92'))
        if stitch_v is None: return c
        x, y, z = sep(nt, tc.outputs['UV'])
        edge = mth(nt, 'LESS_THAN', y, 0.045)                                                         # folded pocket edge, a bit darker
        c = mixc(nt, mth(nt, 'MULTIPLY', edge, 0.35), c, lin('#1d3049'))
        line = mth(nt, 'MULTIPLY', mth(nt, 'LESS_THAN', mth(nt, 'ABSOLUTE', mth(nt, 'SUBTRACT', y, stitch_v)), 0.010),
                   mth(nt, 'LESS_THAN', mth(nt, 'FRACT', mth(nt, 'MULTIPLY', x, 70.0)), 0.6))           # dashed tan top-stitch
        return mixc(nt, line, c, lin('#c49a55'))
    return f

# ---------------------------------------------------------------- props
def build_glass():
    prof = [(0.0, 0.0), (0.0305, 0.0), (0.031, 0.002), (gl_r(GL_H), GL_H), (gl_r(GL_H) - 0.0025, GL_H), (gl_r(0.012) - 0.0025, 0.012), (0.0, 0.012)]
    CL = Vector((0.0, -gl_r(0.07), 0.07))      # replaced after the grip is solved (index contact)
    m = gold_fx_mat('glass', None, 'radial', CL, 0.12, base_sh_fn=glass_sh())
    g = lathe('glass', prof, m, 64); g.location = GL_P; add_outline(g, 0.0008)
    ri = lambda z: gl_r(z) - 0.0025 - 0.0004
    wprof = [(0.0, 0.0125), (ri(0.0125), 0.0125), (ri(WATER_Z), WATER_Z), (ri(WATER_Z) - 0.0015, WATER_Z + 0.0012), (0.0, WATER_Z + 0.0006)]
    wm = gold_fx_mat('water', None, 'radial', Vector((0, -ri(WATER_Z), WATER_Z)), 0.08, base_sh_fn=glass_sh((0.86, 0.94, 0.97), 1.33, 0.02, 0.15))
    w = lathe('water', wprof, wm, 64); w.location = GL_P
    return g, w

def build_phone():
    CL = Vector((-PW / 2, 0.0, PT / 2))        # thumb edge (local -x); refined after the grip is solved
    body = gold_fx_mat('phonebody', lin('#2b2d31'), 'radial', CL, 0.15, rough=0.32, spec=0.55, toon=0.4, metal=0.55)
    ph = box('phone', -PW / 2, PW / 2, -PL / 2, PL / 2, -PT / 2, PT / 2, body, outline=0.0009, bevel=0.0035)
    ph.rotation_mode = 'QUATERNION'
    sm = gold_fx_mat('phonescreen', None, 'radial', CL, 0.15, base_sh_fn=screen_sh)
    w, h = PW - 0.0045, PL - 0.0045; z = PT / 2 + 0.00025
    sc_ = mesh_obj('phonescreen', [(-w / 2, -h / 2, z), (w / 2, -h / 2, z), (w / 2, h / 2, z), (-w / 2, h / 2, z)], [(0, 1, 2, 3)], sm,
                   uv={0: (0, 0), 1: (1, 0), 2: (1, 1), 3: (0, 1)})
    sc_.parent = ph
    for mt in (body, sm):     # a deeper, more saturated gold for the flat phone (the flat face mirrors the pale ceiling and read creamy)
        for nd in mt.node_tree.nodes:
            if nd.type == 'MIX_RGB' and abs(nd.inputs[1].default_value[0] - 0.70) < 1e-3 and abs(nd.inputs[2].default_value[0] - 0.95) < 1e-3:
                nd.inputs[1].default_value = (0.56, 0.28, 0.045, 1); nd.inputs[2].default_value = (0.84, 0.46, 0.09, 1)
    cam_m = surf('phonecam', base=lin('#111114'), toon=0.4, rough=0.2, spec=0.7)
    bump = box('phonecamb', -0.012, 0.012, PL / 2 - 0.034, PL / 2 - 0.008, -PT / 2 - 0.0012, -PT / 2 + 0.0002, cam_m, bevel=0.002); bump.parent = ph
    return ph, sc_, bump

def loft(name, rings, mat_idx_fn, mats):
    n = len(rings[0]); V = [v for r in rings for v in r]; F = []
    for j in range(len(rings) - 1):
        for k in range(n): F.append((j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k))
    F.append(tuple(range(len(rings) - 1, -1, -1)) if False else tuple((len(rings) - 1) * n + k for k in range(n)))
    o = mesh_obj(name, V, F, mats[0], True)
    for m in mats[1:]: o.data.materials.append(m)
    for i, p in enumerate(o.data.polygons): p.material_index = mat_idx_fn(i // n if i < (len(rings) - 1) * n else len(rings) - 1)
    return o

TORSO = [(0.00, 0.080, 0.128, 0.000), (0.15, 0.072, 0.116, 0.002), (0.35, 0.070, 0.116, 0.004), (0.55, 0.080, 0.126, 0.012),
         (0.68, 0.080, 0.136, 0.010), (0.80, 0.070, 0.146, 0.002), (0.92, 0.058, 0.140, -0.010), (1.00, 0.042, 0.062, -0.010)]
TORSO_L0 = 0.40
def rib_fn(c1, c2):
    """fine vertical rib knit of the sleeveless top (gives the fabric form when she looks down)"""
    def f(nt):
        tc = node(nt, 'ShaderNodeTexCoord'); x, y, z = sep(nt, tc.outputs['Object'])
        ang = node(nt, 'ShaderNodeMath', operation='ARCTAN2'); link(nt, y, ang.inputs[0]); link(nt, x, ang.inputs[1])
        w = mth(nt, 'MULTIPLY', mth(nt, 'ADD', mth(nt, 'SINE', mth(nt, 'MULTIPLY', ang.outputs[0], 70.0)), 1.0), 0.5)
        nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; link(nt, tc.outputs['Object'], nz.inputs['Vector'])
        return mixc(nt, mth(nt, 'ADD', mth(nt, 'MULTIPLY', w, 0.55), mth(nt, 'MULTIPLY', nz.outputs['Fac'], 0.3)), c2, c1)
    return f
def build_body():
    """her own body below the eyes (only seen when she looks down at her lap): sleeveless top, bare shoulders, jeans, chair"""
    top = surf('top', base_fn=rib_fn(lin('#5d7482'), lin('#4b6270')), toon=0.5, rough=0.95, spec=0.1, sheen=0.6)
    skin = G['SKIN_UP']
    rings = []
    for (h, a, b, c) in TORSO:
        ring = []
        for k in range(40):
            th = 2 * math.pi * k / 40; ca, sa = math.cos(th), math.sin(th)
            aa = a * (1.0 if ca > 0 else 0.85)                    # flatter back
            ring.append((c + aa * ca, b * sa, h * TORSO_L0))
        rings.append(ring)
    torso = loft('torso', rings, lambda j: 1 if j >= 6 else 0, [top, skin]); add_outline(torso, 0.0015)
    torso.rotation_mode = 'QUATERNION'
    jeans = surf('jeans', base_fn=jeans_fn(), toon=0.5, rough=0.9, spec=0.15, sheen=0.25)
    pocket = surf('jeanspocket', base_fn=jeans_fn(0.09), toon=0.5, rough=0.9, spec=0.15, sheen=0.25)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=20, radius=1.0, location=(0.815, BODY_Y, 0.575)); pel = bpy.context.active_object
    pel.name = 'pelvis'; pel.scale = (0.12, 0.168, 0.082); pel.data.materials.append(jeans)
    for p in pel.data.polygons: p.use_smooth = True
    thighs = []
    for side in 'RL':
        a, b = TH[side]
        o = capsule_mesh('thigh' + side, a, b, TH_R0, TH_R1, jeans, 48); add_outline(o, 0.0015); thighs.append(o)
    # front pocket panels: a cloth sheet lifted off the thigh; shape key 'full' bulges it when the hand is inside
    pockets = []
    for side in 'RL':
        nx, ny = 26, 16
        def pt(u, v, full):
            ph = POCK_PH0 + u * (POCK_PH1 - POCK_PH0); s0 = pock_s_open(ph); s = s0 + v * (POCK_S_END - s0)
            wph = max(0.0, math.sin(math.pi * u)) ** 0.6; wv = 1 - v ** 2.2
            hand = math.exp(-((ph - math.radians(14)) / math.radians(42)) ** 2)
            off = 0.0018 + (0.006 * wph * math.exp(-v / 0.12) if not full else (0.006 + 0.032 * hand) * wph * (1 - v ** 5))
            return tuple(thigh_pt(side, s, ph, off)[0])
        o = grid_obj('pocket' + side, nx, ny, lambda u, v: pt(u, v, False), pocket)
        if side == 'L':      # mirrored winding so normals point outward
            for p in o.data.polygons: p.flip()
        sk = o.shape_key_add(name='basis'); sk2 = o.shape_key_add(name='full')
        for j in range(ny + 1):
            for i in range(nx + 1): sk2.data[j * (nx + 1) + i].co = pt(i / nx, j / ny, True)
        sol = o.modifiers.new('sol', 'SOLIDIFY'); sol.thickness = 0.0022; sol.offset = 1.0
        pockets.append(o)
    oak = bpy.data.materials['oak']
    box('chairseat', 0.56, 1.00, BODY_Y - 0.21, BODY_Y + 0.21, 0.40, 0.445, oak, outline=0.002, bevel=0.006)
    for lx in (0.59, 0.97):
        for ly in (BODY_Y - 0.18, BODY_Y + 0.18): box('chairleg', lx - 0.015, lx + 0.015, ly - 0.015, ly + 0.015, 0.0, 0.40, oak)
    return torso, pel, thighs, pockets

def place_torso(torso, t):
    nb = EYE(t) + Vector((-0.075, 0.0, -0.21)); up = (nb - WAIST); Ln = up.length; z = up / Ln
    x = Vector((1, 0, 0)); x = (x - z * x.dot(z)).normalized(); y = z.cross(x)
    Rm = Matrix((x, y, z)).transposed()
    torso.matrix_world = Matrix.Translation(WAIST) @ Rm.to_4x4() @ Matrix.Diagonal((1, 1, Ln / TORSO_L0, 1))

# ---------------------------------------------------------------- hands
OPENH = dict(ci=0.13, cm=0.20, cr=0.27, cp=0.34, sp=0.07, th=0.22, tha=0.55, soft=0.65, fl=-6.0)   # v2: relaxed cascade
GRAB = dict(ci=0.3, cm=0.42, cr=0.42, cp=0.38, sp=0.04, th=0.5, tha=0.9, soft=0.9, fl=0.0)          # wrap on the glass
PINCH = dict(ci=0.3, cm=0.30, cr=0.34, cp=0.40, sp=0.10, th=0.5, tha=0.85, soft=0.9, fl=4.0)       # phone held by its long edges
SPLAY = dict(ci=-0.02, cm=0.02, cr=0.06, cp=0.12, sp=0.55, th=0.05, tha=0.7, soft=0.55, fl=-16.0)    # snapped back, fingers spread
LOOK = dict(ci=0.10, cm=0.15, cr=0.21, cp=0.28, sp=0.17, th=0.16, tha=0.5, soft=0.65, fl=-8.0)      # hands raised, looking at them (v2: softer cascade)
FLAT = dict(ci=0.05, cm=0.06, cr=0.08, cp=0.10, sp=0.04, th=0.12, tha=0.30, soft=0.5, fl=4.0)       # sliding into a pocket
FWD = Vector((1, 0, 0)); RGT = Vector((0, -1, 0)); UPW = Vector((0, 0, 1))

def off_R(t): return EYE(t) + RGT * 0.16 + FWD * 0.04 + UPW * -0.50       # just above the lap, below the frame
def off_L(t): return EYE(t) - RGT * 0.16 + FWD * 0.04 + UPW * -0.50

GC = GL_P + Vector((0, 0, 0.068)); GD = 2 * gl_r(0.068) + 0.0085          # glass grip centre / pad distance
GD_OPEN = GD + 0.035
def PH_GRIP0(): return PH_P + Vector((0, 0, PT + 0.0045))
GDP = PW + 0.0085
uG = (0.05, -1.0, 0.35)                     # back of the hand faces right/up: palm on the glass's right side, thumb on the near side
uP = (0.25, 1.0, 1.0)                       # rolled pinch over the phone (as the Seq 2 coins)
dG = (1.0, 0.25, -0.1)

def hold_pt(t):
    """where the phone is held while she looks at it: ~30 cm in front of the eye, a bit low and right"""
    return EYE(t) + FWD * 0.29 + RGT * 0.035 + UPW * -0.165

def tremble(t, amp, seed=0):
    return Vector((fbm(NZ[5 + seed % 3], t + seed, 2.6, 2), fbm(NZ[6 - seed % 2], t + 7 + seed, 2.3, 2), fbm(NZ[7], t + 3 + seed, 2.5, 2))) * (0.6 * amp)

def raise_tip(side, t):
    sg = 1 if side == 'R' else -1
    if side == 'R': return EYE(t) + FWD * 0.335 + RGT * 0.072 + UPW * -0.02     # v2: a bit further + lower (less huge in frame)
    return EYE(t) + FWD * 0.315 + RGT * -0.078 + UPW * -0.038                     # left: nearer, lower, wider (asymmetry)

def raise_du(side, t, turn=0.0):
    sg = 1 if side == 'R' else -1
    d = (FWD * 0.32 + RGT * (-sg * 0.22) + UPW * 0.92).normalized()
    u0 = FWD.copy(); u0 = (u0 - d * u0.dot(d)).normalized()
    if turn:     # pronate: rotate the back of the hand toward her eyes about the forearm
        u0 = (u0 * math.cos(turn) + d.cross(u0) * (sg * math.sin(turn))).normalized()
    return tuple(d), tuple(u0)

PH_HAND = math.radians(8)
def pocket_tip(side, s, off): return thigh_pt(side, s, PH_HAND, off)

def hide_path(side, t):
    """(d, u, params, tip) from the raised pose down into the front pocket"""
    sg = 1 if side == 'R' else -1
    mouth, ax, nrm = pocket_tip(side, pock_s_open(PH_HAND) + 0.005, 0.016)
    deep, _, _ = pocket_tip(side, POCK_S_END - (0.035 if side == 'R' else 0.055), 0.0075 if side == 'R' else 0.009)   # v2: left a little shallower
    above = mouth + nrm * 0.05 - ax * 0.03
    dP = (ax + Vector((0, 0, -0.18 if side == 'R' else -0.13))).normalized(); uP_ = nrm
    uP_ = (uP_ * math.cos(math.radians(6 * sg)) + dP.cross(uP_) * math.sin(math.radians(6 * sg))).normalized()   # v2: slight different roll per hand
    dR, uR = raise_du(side, t)
    u1 = ss(T_HD0, T_HD1, t); u2 = ss(T_HD1, T_HD2, t)
    tip = raise_tip(side, t).lerp(above, ss(T_HD0, T_HD1 - 0.1, t)).lerp(mouth, ss(T_HD1 - 0.15, T_HD1 + 0.05, t)).lerp(deep, u2)
    d = lerpv(dR, dP, ss(T_HD0 + 0.1, T_HD1, t)); u = lerpv(uR, uP_, ss(T_HD0 + 0.1, T_HD1, t))
    p = lerp_d(LOOK, FLAT, ss(T_HD0, T_HD1, t))
    if side == 'L': p = lerp_d(p, dict(FLAT, ci=0.12, cm=0.15, cr=0.19, cp=0.24), ss(T_HD1, T_HD2, t))
    return tuple(d), tuple(u), p, tip

def raised(side, t):
    """hands up in front of the eyes, slow finger flex; the right hand turns to show its back"""
    sg = 1 if side == 'R' else -1
    turn = 0.0
    if side == 'R': turn = math.radians(150) * (ss(T_TU0, T_TU1, t) - ss(T_TB0, T_TB1, t))
    d, u = raise_du(side, t, turn)
    p = dict(LOOK)
    if side == 'L': p.update(ci=0.14, cm=0.20, cr=0.27, cp=0.35, sp=0.12, fl=-12.0)    # left more relaxed / curled
    per, ph0, am = (2.9, 20.6, 1.0) if side == 'R' else (3.4, 21.3, 0.75)              # different flex rhythm per hand
    fl = 0.5 - 0.5 * math.cos(2 * math.pi * (t - ph0) / per)        # slow flex of the fingers (curl and open)
    k = ss(20.4, 21.4, t) * (1 - ss(T_HD0 - 0.5, T_HD0, t))
    for i, (key, amp) in enumerate((('ci', 0.15), ('cm', 0.18), ('cr', 0.20), ('cp', 0.22))):
        fli = 0.5 - 0.5 * math.cos(2 * math.pi * (t - ph0 - 0.07 * i) / per)              # wave: pinky follows the index
        p[key] = p[key] + am * amp * fli * k
    p['sp'] = p['sp'] * (1 - 0.5 * fl * k)
    tip = raise_tip(side, t) + tremble(t, 0.0018, 1 if side == 'R' else 2)
    if side == 'R': tip = tip + UPW * 0.03 * (ss(T_TU0, T_TU1, t) - ss(T_TB0, T_TB1, t)) + RGT * 0.01 * (ss(T_TU0, T_TU1, t) - ss(T_TB0, T_TB1, t))
    return d, u, p, tip

def right_hand(t):
    """-> (visible, d, u, params, tip_target, grip(center, target_dist, ref_up) or None)"""
    if t < T_RL:      # Seq 2's last pose -> lowered below the frame
        vis, d0, u0, p0, tip0, _ = END_R; u = ss(0.0, T_RL, t)
        return t < T_RL - 0.15, tuple(lerpv(d0, (0.6, -0.2, -0.75), u)), tuple(lerpv(u0, (0.1, -0.3, 1.0), u)), lerp_d(p0, REST_R, u), tip0.lerp(off_R(t), u), None
    if t < T_RR0: return False, (0.6, -0.2, -0.75), (0.1, -0.3, 1.0), REST_R, off_R(t), None
    # ---- the glass (grip-solved the whole time it is in view)
    if t < T_PB:
        a0 = off_R(t) + Vector((0.10, 0.0, 0.10))
        appr = GC + Vector((-0.035, -0.075, 0.03))
        pos = a0.lerp(appr, ss(T_RR0, T_G - 0.45, t)).lerp(GC, ss(T_G - 0.5, T_G, t))
        dist = GD_OPEN + 0.02 * (1 - ss(T_RR0, T_G - 0.6, t)) - (GD_OPEN - GD) * ss(T_G - 0.6, T_G, t)
        p = lerp_d(OPENH, GRAB, ss(T_RR0 + 0.3, T_G - 0.2, t))
        return True, dG, uG, p, None, (pos, dist, Vector((0, 0, 1)))
    if t < 9.4:
        back = GC + Vector((-0.13, -0.10, 0.07))
        u = ss(T_PB, T_PB1, t)
        pos = GC.lerp(back, u) + tremble(t, 0.0025 * ss(T_PB1, T_PB1 + 0.3, t), 3)
        low = off_R(t) + Vector((0.12, 0.0, 0.05))
        pos = pos.lerp(low, ss(8.4, 9.3, t))
        dist = GD + (0.115 - GD) * ss(T_PB, T_PB + 0.2, t)
        p = lerp_d(lerp_d(GRAB, SPLAY, ss(T_PB, T_PB + 0.25, t)), REST_R, ss(8.2, 9.2, t))
        return t < 9.25, dG, lerpv(uG, (0.2, -0.6, 1.0), u), p, None, (pos, dist, Vector((0, 0, 1)))
    if t < T_PR0: return False, (0.6, -0.2, -0.75), (0.1, -0.3, 1.0), REST_R, off_R(t), None
    # ---- the phone
    if t < T_PG:
        a0 = off_R(t) + Vector((0.12, 0.02, 0.06)); g0 = PH_GRIP0()
        pos = a0.lerp(g0 + Vector((-0.02, 0.0, 0.045)), ss(T_PR0, T_PG - 0.35, t)).lerp(g0, ss(T_PG - 0.4, T_PG, t))
        dist = GDP + 0.03 * (1 - ss(T_PG - 0.5, T_PG, t))
        return True, (1.0, -0.15, -0.25), uP, lerp_d(OPENH, PINCH, ss(T_PR0 + 0.2, T_PG - 0.15, t)), None, (pos, dist, Vector((0, 0, 1)))
    if t < T_PD1:
        g0 = PH_GRIP0(); u = ss(T_PG + 0.05, T_PL1, t); ud = ss(T_PD0, T_PD1, t)
        hp = hold_pt(t) + tremble(t, 0.0022 * ss(T_PL1, T_PL1 + 0.4, t) * (1 - ud), 4)
        pos = g0.lerp(hp, u) + Vector((0, 0, 0.05 * math.sin(math.pi * u)))
        pos = pos.lerp(g0, ud) + Vector((0, 0, 0.04 * math.sin(math.pi * ud)))
        uu = lerpv(uP, (0.35, 0.25, 1.0), u * (1 - ud))
        return True, (1.0, -0.15, -0.25), tuple(uu), PINCH, None, (pos, GDP, Vector((0, 0, 1)))
    if t < T_PW + 0.2:
        g0 = PH_GRIP0(); u = ss(T_PD1, T_PD1 + 0.3, t)
        pos = g0 + Vector((-0.02, 0.0, 0.04)) * u
        pos = pos.lerp(off_R(t) + Vector((0.12, 0.02, 0.06)), ss(T_PD1 + 0.25, T_PW, t))
        return t < T_PW, (1.0, -0.15, -0.25), uP, lerp_d(PINCH, OPENH, u), None, (pos, GDP + 0.03 * u, Vector((0, 0, 1)))
    if t < T_UP0: return False, (0.6, -0.2, -0.75), (0.1, -0.3, 1.0), REST_R, off_R(t), None
    # ---- raised in front of the eyes, then hidden in the pocket
    return up_and_hide('R', t)

def up_and_hide(side, t):
    off = off_R(t) if side == 'R' else off_L(t)
    if t < T_UP1:
        d, u, p, tip = raised(side, t); w = ss(T_UP0, T_UP1, t)
        return t > T_UP0 + 0.25, tuple(lerpv((0.6, -0.2 if side == 'R' else 0.2, -0.75), d, w)), u, lerp_d(REST_R, p, w), off.lerp(tip, w), None
    if t < T_HD0: d, u, p, tip = raised(side, t); return True, d, u, p, tip, None
    d, u, p, tip = hide_path(side, t)
    return True, d, u, p, tip, None

def left_hand(t):
    if t < 1.5:     # lets go of the pouch rim, lowers out of frame
        vis, d0, u0, p0, _, (pos0, dist0, ref) = END_L
        r = ss(0.25, 0.75, t)
        pos = pos0 + Vector((-0.01, 0.01, 0.03)) * r
        pos = pos.lerp(off_L(t) + Vector((0.12, 0.0, 0.08)), ss(0.7, 1.5, t))
        return t < 1.4, d0, u0, lerp_d(p0, REST_L, ss(0.3, 1.2, t)), None, (pos, dist0 + 0.03 * r, ref)
    if t < T_UP0: return False, (0.6, 0.2, -0.75), (0.1, 0.3, 1.0), REST_L, off_L(t), None
    return up_and_hide('L', t)

S2.right_hand = right_hand; S2.left_hand = left_hand

# ---------------------------------------------------------------- v2 secondary-motion config (see gt_s2.hand_state)
L_DELAY = 0.14
def SIDE_DELAY(side, t):
    """the left hand runs a little behind the right while both are raised / hidden (breaks the mirror symmetry)"""
    return L_DELAY * ss(T_UP0 - 0.6, T_UP0 - 0.2, t) if side == 'L' else 0.0
S2.SIDE_DELAY = SIDE_DELAY
S2.CUTS = []
S2.NOISE_T0 = 35.0           # hand drift/tremor continue Seq 2's noise timeline -> seamless at t = 0
# glass window ends a little before the snap (the smoothed recoil eases out of the grip); pockets: raw only once the hand is deep inside
S2.CONTACTS = {'R': [(T_G - 0.05, T_PB - 0.08, 1.0, 'grab'), (T_PG - 0.05, T_PG + 0.3, 1.0, 'grab'), (T_PD1 - 0.35, T_PD1 + 0.1, 1.0, 'rel'),
                     (T_HD2 - 0.1, 36.0, 0.9, 'rest')],
               'L': [(-1.0, 0.3, 0.85, 'rest'), (T_HD2 - 0.1 + L_DELAY, 36.0, 0.9, 'rest')]}
S2.SETTLE = {'R': [(T_PB1, 0.010, 1.7, 0.22), (T_PD1 + 0.5, 0.005, 1.5, 0.25), (T_UP1, 0.006, 1.4, 0.3)],
             'L': [(T_UP1 + L_DELAY, 0.005, 1.25, 0.32)]}
S2.SHOCKS = [(T_PB + 0.1, 2.0), (T_DEAD, 1.6), (T_UP1, 0.5)]

# ---------------------------------------------------------------- scene
def build():
    S = S2.build()
    if os.environ.get('DENOISE') == '0': G['sc'].cycles.use_denoising = False     # local qemu tests only (OIDN is too slow emulated)
    # ^ Seq 2 room, street, car, gold vase/clock/owl, gold table items, pouch, picked coins, lights
    g, w = build_glass(); ph, scr, bump = build_phone()
    torso, pel, thighs, pockets = None, None, [], []
    # arms must exist before build_body (it uses the bare-skin material) -> pose once
    cm = camera(0.0); G['CAM'].matrix_world = cm
    for sd in 'RL': L.pose_w(sd, EYE(0.0) + Vector((0.3, 0, -0.4)), (1, 0, -0.3), (0, 0, 1), P(**REST_R), cm)   # cheap: just creates the rigs
    torso, pel, thighs, pockets = build_body()
    nc = bpy.data.collections['rx_nogold']
    for o in (g, w, ph, scr, bump): nc.objects.link(o)
    S.update(glass=g, water=w, phone=ph, screen=scr, torso=torso, pelvis=pel, thighs=thighs, pockets=pockets)
    S['tapg'] = card('tap_glass', glow_card_mat('tap_glass', (1.0, 0.78, 0.45))); S['tapp'] = card('tap_phone', glow_card_mat('tap_phone', (1.0, 0.78, 0.45)))
    S['solids'] = dict(table=[bpy.data.objects['dtable']], glass=[g], phone=[ph], bag=[S['bag']], vase=[S['vase']], clock=S['clock_parts'],
                       owl=S['owl_parts'], items=S['items'], coins=S['coins'], torso=[torso], pocket=pockets, thigh=thighs)
    solve_contacts(S)
    return S

import json, hashlib, inspect
def contact_key():
    src = inspect.getsource(right_hand) + inspect.getsource(camera) + repr((GRAB, PINCH, OPENH, GC, GD, GDP, uG, uP, dG, PH_P, GL_P, tuple(EYE(T_G)), tuple(EYE(T_PG)), tuple(TGT3(T_G)), tuple(TGT3(T_PG)))) + \
          inspect.getsource(S2.pose_pinch) + inspect.getsource(S2.place_hand) + inspect.getsource(S2.ik_forearm_dir) + \
          inspect.getsource(S2.hand_state) + repr(S2.CONTACTS) + repr((S2.REST_R, S2.SM_SIG, S2.CAM_SIG))
    return hashlib.md5(src.encode()).hexdigest()

def solve_contacts(S):
    """cached in contacts.json (keyed by the hand/camera code); RESOLVE=1 forces a fresh solve"""
    fn = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'contacts.json'); key = contact_key()
    c = None
    if os.path.exists(fn) and os.environ.get('RESOLVE') != '1':
        c = json.load(open(fn))
        if c.get('key') != key: print('contacts.json is stale -> solving again', flush=True); c = None
    if c is None:
        solve_contacts_now(S); c = dict(key=key, GL_CL=list(G['GL_CL']), CLw=list(G['CLw']), PH_AX0=list(G['PH_AX0']))
        try: json.dump(c, open(fn, 'w'), indent=1)
        except Exception: pass
    G['GL_CL'] = Vector(c['GL_CL']); G['CLw'] = Vector(c['CLw']); G['PH_AX0'] = Vector(c['PH_AX0'])
    for nm, v in (('glass', G['GL_CL']), ('water', G['CLw']), ('phonebody', Vector((-PW / 2 + 0.002, 0.012, PT / 2))), ('phonescreen', Vector((-PW / 2 + 0.002, 0.012, PT / 2)))):
        cp = bpy.data.materials[nm].node_tree.nodes['CP']
        for i, x in enumerate(v): cp.inputs[i].default_value = x

def solve_contacts_now(S):
    """pose the hand at the two contact moments once: gold veins start exactly under the index pad (glass) / thumb (phone),
    and the phone lies on the table at the angle the pinch will pick it up at (no rotation pop when it is lifted)"""
    cm = camera(T_G); arm, g, vis = S2.place_hand('R', T_G, cm); a, b = g      # a = index tip, b = thumb tip
    hd = Vector((a.x - GL_P.x, a.y - GL_P.y, 0)).normalized(); zc = max(0.02, min(GL_H - 0.01, a.z - GL_P.z))
    CL = hd * gl_r(zc) + Vector((0, 0, zc)); G['GL_CL'] = CL
    for nm in ('glass',):
        nt = bpy.data.materials[nm].node_tree; cp = nt.nodes['CP']
        for i, v in enumerate(CL): cp.inputs[i].default_value = v
    ri = gl_r(WATER_Z) - 0.003; CLw = hd * ri + Vector((0, 0, WATER_Z)); G['CLw'] = CLw
    cp = bpy.data.materials['water'].node_tree.nodes['CP']
    for i, v in enumerate(CLw): cp.inputs[i].default_value = v
    cm = camera(T_PG); arm, g, vis = S2.place_hand('R', T_PG, cm); a, b = g
    ax = Vector((a.x - b.x, a.y - b.y, 0)).normalized()
    G['PH_AX0'] = ax           # phone local +x (width) = thumb -> index direction, flat on the table
    for nm in ('phonebody', 'phonescreen'):
        cp = bpy.data.materials[nm].node_tree.nodes['CP']
        for i, v in enumerate(Vector((-PW / 2 + 0.002, 0.012, PT / 2))): cp.inputs[i].default_value = v
    G['TIP_G'] = (a.copy(), b.copy())

def phone_matrix(center, ax, n):
    ax = ax.normalized(); n = (n - ax * n.dot(ax)).normalized(); y = n.cross(ax)
    return Matrix.Translation(center) @ Matrix((ax, y, n)).transposed().to_4x4()

def phone_rest():
    ax = G['PH_AX0']; return phone_matrix(PH_P + Vector((0, 0, PT / 2 + 0.0002)), ax, Vector((0, 0, 1)))

def gold_curve(t, t0, t1, rmax, rv0=0.002, rvmax=0.05, tf0=None, tf1=None, rf_max=0.18, full=None, k_emit=0.16, tdone=None):
    """veins (RV) from the contact at t0, fill front (RF) from tf0 to tf1, everything gold after `full`"""
    if t < t0: return -1.0, -1.0, 0.0
    rv = rv0 + rvmax * ss(t0, t1, t) ** 0.8
    rf = (-0.004 + rf_max * ss(tf0, tf1, t) ** 1.25) if t >= tf0 else -1.0
    if full is not None and t >= full: rf = 1.0
    ve = ss(t0, t0 + 0.25, t) * (1 - 0.85 * ss(tdone - 0.3, tdone + 0.8, t))
    return rv, rf, k_emit * ve

def frame_state(S, t):
    cam_m = camera(t); cam = G['CAM']; cam.matrix_world = cam_m
    # exposure trim: Seq 2 window shot -> table (as Seq 2), a touch brighter on the lap (under the table edge)
    G['sc'].view_settings.exposure = L.CFG['EXPO'] + 0.05 - 0.35 * ss(0.4, 2.0, t) + 0.20 * (ss(T_HD0, T_HD1 + 0.2, t) - ss(T_LIFT0, T_LIFT1, t))
    cam.data.lens = 24.0; cam.data.dof.aperture_fstop = 8.0 - 2.4 * ss(0.3, 2.0, t)
    # --- Seq 2 gold, all on the table now
    S['vase'].location = (1.86, -0.40, DT); gold_values(S['vase'].active_material.node_tree, 1.0, 1.0, 0.0, 1.0)
    S['clock'].location = (1.92, -0.86, DT); S['clock'].rotation_euler = (0, 0, math.radians(-110))
    S['owl'].location = (1.72, -0.64, DT); S['owl'].rotation_euler = (0, 0, math.radians(-80))
    for nm in ('clockwood', 'clockdial', 'clockhands'): gold_values(bpy.data.materials[nm].node_tree, 1.0, 1.0, 0.0)
    gold_values(bpy.data.materials['owl'].node_tree, 1.0, 1.0, 0.0)
    for o in S['items'] + [S['bag']]: o.hide_render = False
    for h in G['HULLS']:
        if h.parent in S['items'] or h.parent == S['bag'] or h.parent in S['coins']: h.hide_render = False
    S['bag'].data.shape_keys.key_blocks['open'].value = 1.0; G['CORD'].scale = (0.055, 0.055, 1.0); G['CORD'].hide_render = False
    for k, o in enumerate(S['coins']):      # the two coins dropped into the pouch in Seq 2
        o.matrix_world = Matrix.Translation(Vector((BAG_P.x, BAG_P.y + 0.004 * k, BAG_P.z + 0.02 + 0.004 * k))) @ Matrix.Rotation(0.3 * k, 4, 'Z'); o.hide_render = False
    for ev in S['fx'].values():
        ev['tap'].hide_render = True
        for sp in ev['sp']: sp.hide_render = True
    # --- glass + water -> gold
    rv, rf, ve = gold_curve(t, T_G, T_G + 1.3, 0.13, rvmax=0.045, tf0=T_G + 0.7, tf1=T_GF, rf_max=0.15, full=T_GF + 0.4, tdone=T_GF)
    gold_values(bpy.data.materials['glass'].node_tree, rv, rf, ve)
    for h in G['HULLS']:      # inverted-hull outline only once the glass is opaque gold (through clear glass the far-side hull shows black)
        if h.parent == S['glass']: h.hide_render = t < T_GF + 0.35
    rv, rf, ve = gold_curve(t, T_WG0, T_WG0 + 0.6, 0.08, rvmax=0.03, tf0=T_WG0 + 0.3, tf1=T_WG1, rf_max=0.075, full=T_WG1 + 0.3, tdone=T_WG1)
    gold_values(bpy.data.materials['water'].node_tree, rv, rf, ve)
    # --- hands
    armR, gR, visR = S2.place_hand('R', t, cam_m)
    armL, gL, visL = S2.place_hand('L', t, cam_m)
    # --- phone: on the table -> pinched by its long edges -> lifted to face her -> set back down
    ph = S['phone']; rest = phone_rest()
    if gR is not None and T_PG <= t < T_PD1 + 0.02:
        a, b = gR; ax = a - b; ctr = (a + b) / 2
        u = ss(T_PG + 0.05, T_PL1, t) * (1 - ss(T_PD0, T_PD1, t))
        n_face = (cam_m.translation - ctr).normalized(); n = Vector((0, 0, 1)).lerp(n_face, u)
        n = (n - ax.normalized() * n.dot(ax.normalized())).normalized()
        ph.matrix_world = phone_matrix(ctr - n * 0.0085, ax, n)
        ub = ss(T_PG, T_PG + 0.12, t)     # first frames of the grip: blend from the exact rest pose
        if ub < 1:
            ph.matrix_world = Matrix.Translation(rest.translation.lerp(ph.matrix_world.translation, ub)) @ \
                rest.to_quaternion().slerp(ph.matrix_world.to_quaternion(), ub).to_matrix().to_4x4()
    else:
        ph.matrix_world = rest
    on = 0.0
    if t >= T_BUZZ: on = ss(T_BUZZ, T_BUZZ + 0.15, t)
    glit = 0.0
    if T_FL0 <= t < T_DEAD:
        rr = np.random.RandomState(int(t * 24)); on = on * (0.25 + 0.75 * (rr.rand() > 0.35)); glit = rr.uniform(0.4, 1.0)
        nts = bpy.data.materials['phonescreen'].node_tree; nts.nodes['GP'].outputs[0].default_value = rr.uniform(0, 1)
    if t >= T_DEAD: on = 0.35 * math.exp(-(t - T_DEAD) / 0.06) if t < T_DEAD + 0.25 else 0.0   # last faint flash, then black
    nts = bpy.data.materials['phonescreen'].node_tree; nts.nodes['ON'].outputs[0].default_value = on; nts.nodes['GL'].outputs[0].default_value = glit
    buzz = 0.0012 * math.sin(2 * math.pi * 31 * t) * (ss(T_BUZZ, T_BUZZ + 0.05, t) - ss(T_BUZZ + 0.55, T_BUZZ + 0.6, t)) if t < T_PG else 0.0
    if buzz: ph.matrix_world = Matrix.Translation(Vector((buzz, 0.4 * buzz, 0))) @ ph.matrix_world
    rv, rf, ve = gold_curve(t, T_PG + 0.08, T_PG + 1.7, 0.16, rvmax=0.06, tf0=T_PG + 1.2, tf1=T_PF, rf_max=0.17, full=T_PF + 0.4, tdone=T_PF)
    gold_values(bpy.data.materials['phonebody'].node_tree, rv, rf, ve)
    rv2, rf2, ve2 = gold_curve(t, T_PG + 0.6, T_PG + 1.9, 0.16, rvmax=0.05, tf0=T_DEAD + 0.1, tf1=T_PF + 0.2, rf_max=0.17, full=T_PF + 0.6, tdone=T_PF + 0.2)
    gold_values(bpy.data.materials['phonescreen'].node_tree, rv2, rf2, ve2)
    # --- tap glows (dimmer than Seq 2: this time it is not a happy discovery)
    for key, t0, getp in (('tapg', T_G, lambda: GL_P + G['GL_CL']), ('tapp', T_PG + 0.08, lambda: ph.matrix_world @ Vector((-PW / 2, 0.012, PT / 2)))):
        ta = math.exp(-((t - t0 - 0.1) / 0.2) ** 2); o = S[key]
        o.hide_render = ta < 0.02
        o.active_material.node_tree.nodes['A'].outputs[0].default_value = 0.55 * ta
        if not o.hide_render:
            pw = getp(); billboard(o, pw + (cam_m.translation - pw).normalized() * 0.006, 0.008 + 0.012 * ta, cam_m)
    # --- her body (seen only on the lap shot) + pocket bulge
    place_torso(S['torso'], t)
    vis_body = T_HD0 - 0.4 <= t < T_LIFT1 + 0.3
    for o in [S['torso'], S['pelvis']] + S['thighs'] + S['pockets']:
        o.hide_render = not vis_body
        for h in G['HULLS']:
            if h.parent == o: h.hide_render = not vis_body
    for o, sd in zip(S['pockets'], 'RL'):
        tt_ = t - (SIDE_DELAY(sd, t) if sd == 'L' else 0.0); o.data.shape_keys.key_blocks['full'].value = ss(T_HD1, T_HD2, tt_)
    # --- focus
    if t < 1.8: fp = (CAR_P + Vector((0, 0, 0.8))).lerp(GL_P + Vector((0, 0, 0.06)), ss(0.4, 1.8, t))
    elif t < 10.3: fp = GL_P + Vector((0, 0, 0.06))
    elif t < T_PG + 0.3: fp = PH_P.lerp(GL_P, 0.15) if t < T_PR0 else PH_P
    elif t < T_PD0: fp = ph.matrix_world.translation
    elif t < T_UP0: fp = PH_P.lerp(GL_P, 0.5)
    elif t < T_HD0 + 0.3: fp = (raise_tip('R', t) + raise_tip('L', t)) / 2 + UPW * -0.05
    elif t < T_LIFT0: fp = (pocket_tip('R', 0.24, 0.0)[0] + pocket_tip('L', 0.24, 0.0)[0]) / 2
    else: fp = ((pocket_tip('R', 0.24, 0.0)[0] + pocket_tip('L', 0.24, 0.0)[0]) / 2).lerp(PH_P.lerp(GL_P, 0.5), ss(T_LIFT0, T_LIFT1, t))
    fd = (fp - cam_m.translation).length
    if t < 1.8: fd = 0.85 * (1 - ss(0.4, 1.8, t)) + fd * ss(0.4, 1.8, t)      # Seq 2 ended focused at 0.85 m
    cam.data.dof.focus_distance = fd
    mid = tip_of(armR, 'middle_1') if visR else (tip_of(armL, 'middle_1') if visL else cam_m.translation + cam_m.to_3x3() @ Vector((0, -0.3, -0.5)))
    if visR and visL: mid = (tip_of(armR, 'middle_1') + tip_of(armL, 'middle_1')) / 2
    skin_lights_pov2(cam_m, mid)
    return dict(t=t, visR=visR, visL=visL, focus=fd)

def check(S, t, meta, armR, armL):
    return S2.check(S, t, meta, armR, armL)
