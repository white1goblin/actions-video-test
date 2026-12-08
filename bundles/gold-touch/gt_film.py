# Gold Touch, Sequence 1 (0:00-0:25): morning room, silver coin turns to gold under the right index finger.
# Same look as the POV-hands test (pov2): Cycles, Toon+Principled surf(), camera-only inverted-hull outlines,
# pov2 rigged slim hand (fz_lib: sleeveless, faint fine-line tattoo on the right hand), AgX Medium High Contrast.
import bpy, math, os
import numpy as np
from mathutils import Matrix, Vector, Quaternion
from fz_lib import *
import fz_lib as L
import pov_motion as M
from pov_motion import ss, Track, Noise, fbm, nrm

TOP = 0.76                       # desk top
WY = 0.95                        # front wall (window wall)
WX0, WX1, WZ0, WZ1 = -0.72, 0.52, 1.00, 2.25
CR = 0.019; CT = 0.0024          # coin radius / thickness (large old silver coin, 38 mm)
C0 = Vector((0.015, 0.235, TOP + CT / 2 + 0.0002))
CONTACT_L = Vector((0.004, -0.0105, CT / 2))   # touch point, coin-local (near edge, toward the camera)
T_TOUCH = 8.0; T_VEIN = 1.5; T_FILL0 = 8.75; T_FILL = 1.45; T_GOLD = T_FILL0 + T_FILL   # gold complete ~10.2 s
T_GRIP = 13.05

def wood_fn(c1, c2, scale=6.0, vec_scale=(1, 1, 1), bd='X'):
    """pov2 wood (wave bands + distortion, constant ramp)"""
    def f(nt):
        tc = node(nt, 'ShaderNodeTexCoord')
        mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = vec_scale; link(nt, tc.outputs['Object'], mp.inputs['Vector'])
        w = node(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction=bd); w.inputs['Scale'].default_value = scale
        w.inputs['Distortion'].default_value = 6.0; w.inputs['Detail'].default_value = 3
        link(nt, mp.outputs['Vector'], w.inputs['Vector'])
        r = node(nt, 'ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'
        r.color_ramp.elements[0].color = (*c1, 1); r.color_ramp.elements[1].position = 0.6; r.color_ramp.elements[1].color = (*c2, 1)
        link(nt, w.outputs['Fac'], r.inputs['Fac']); return r.outputs['Color']
    return f

def tr(keys): return Track(keys)
def vtr(keys):
    tx = Track([(t, v[0]) for t, v in keys]); ty = Track([(t, v[1]) for t, v in keys]); tz = Track([(t, v[2]) for t, v in keys])
    return lambda t: Vector((tx(t), ty(t), tz(t)))

# ---------------------------------------------------------------- camera (eye path + look target, natural head noise)
EYE = vtr([(0.0, (0.02, -0.20, 1.21)), (2.6, (0.01, -0.19, 1.21)), (5.0, (0.0, -0.15, 1.18)), (6.6, (0.0, -0.13, 1.17)),
           (8.0, (0.012, 0.04, 1.01)), (9.6, (0.015, 0.06, 0.985)), (11.2, (0.015, 0.065, 0.98)), (12.8, (0.01, 0.01, 1.05)),
           (14.6, (0.0, -0.12, 1.16)), (25.0, (-0.005, -0.10, 1.15))])
TGT = vtr([(0.0, (0.22, 0.95, 1.50)), (2.8, (-0.02, 0.95, 1.38)), (3.4, (-0.02, 0.92, 1.30)), (5.0, (0.0, 0.26, TOP + 0.02)),
           (6.6, (0.02, 0.25, TOP + 0.01)), (8.0, (0.018, 0.238, TOP)), (12.6, (0.018, 0.238, TOP + 0.005))])
LENS = tr([(0, 24.0), (6.0, 24.0), (8.4, 34.0), (11.2, 38.0), (12.8, 32.0), (15.0, 32.0), (25.0, 33.0)])
NZ = [Noise(300 + 11 * i) for i in range(6)]

def coin_center_lift(t):
    """coin path after it is gripped (world)"""
    return vtr([(T_GRIP, tuple(C0)), (13.5, (0.02, 0.22, TOP + 0.05)), (14.6, (0.0, 0.12, 0.99)), (16.0, (-0.01, 0.10, 1.02)),
                (20.0, (0.0, 0.10, 1.03)), (25.0, (0.005, 0.095, 1.035))])(t)

def camera(t):
    eye = EYE(t)
    if t < 13.0: tgt = TGT(t)
    else:   # follow the lifted coin with a soft lag
        u = ss(13.0, 15.2, t); tgt = TGT(12.6).lerp(coin_center_lift(max(t - 0.25, T_GRIP)), u)
    d = (tgt - eye).normalized()
    q = d.to_track_quat('-Z', 'Y')
    # handheld head drift: slow, small, aperiodic (no shake); a touch more while looking around
    k = 1.0 + 0.6 * (1 - ss(3.0, 5.5, t))
    yaw = k * 0.55 * fbm(NZ[0], t, 0.22) + 0.25 * fbm(NZ[3], t, 0.7)
    pit = k * 0.45 * fbm(NZ[1], t, 0.2) + 0.2 * fbm(NZ[4], t, 0.8)
    rol = 0.6 * fbm(NZ[2], t, 0.15) - 0.8
    # tiny surprised lean/jolt when the coin turns gold and on the line «صبر کن»
    pit += 0.9 * math.exp(-((t - 10.25) / 0.18) ** 2) + 0.5 * math.exp(-((t - 11.0) / 0.2) ** 2)
    R = q.to_matrix() @ Matrix.Rotation(math.radians(yaw), 3, 'Y') @ Matrix.Rotation(math.radians(pit), 3, 'X') @ Matrix.Rotation(math.radians(rol), 3, 'Z')
    return Matrix.Translation(eye) @ R.to_4x4(), (tgt - eye).length

def build_room():
    m = {}
    m['wall'] = surf('wall', base_fn=noise_tint(lin('#e4dccd'), lin('#d9d0bf'), 2.5), toon=0.6, rough=0.9, spec=0.1)
    m['ceil'] = surf('ceil', base=lin('#ece7dc'), toon=0.6, rough=0.95, spec=0.05)
    m['floor'] = surf('floor', base_fn=L.noise_tint(lin('#8a6446'), lin('#75533a'), 3.0), toon=0.45, rough=0.45, spec=0.4)
    m['wood'] = surf('wood', base_fn=wood_fn(lin('#9c7048'), lin('#8a603d'), 3.0, (0.12, 1, 1), 'Y'), toon=0.5, rough=0.4, spec=0.45)
    m['wood_d'] = surf('wood_d', base_fn=wood_fn(lin('#6a4a33'), lin('#5a3f2b'), 4.0, (0.2, 1, 1)), toon=0.5, rough=0.45, spec=0.4)
    m['white'] = surf('whitewood', base=lin('#f2efe8'), toon=0.55, rough=0.5, spec=0.3)
    m['sheet'] = surf('sheet', base=lin('#e8e8ee'), toon=0.55, rough=0.9, sheen=0.4)
    m['duvet'] = surf('duvet', base_fn=noise_tint(lin('#c98f7a'), lin('#b98170'), 6.0), toon=0.45, rough=0.95, spec=0.08, sheen=0.9)
    m['curtain'] = surf('curtain', base=lin('#f3ede0'), toon=0.5, rough=0.95, sheen=0.7)
    m['cup'] = surf('cup', base=lin('#e9e2d6'), toon=0.45, rough=0.18, spec=0.6)
    m['coffee'] = surf('coffee', base=lin('#3a2214'), toon=0.2, rough=0.05, spec=0.7)
    m['paper'] = surf('paper', base=lin('#efeadb'), toon=0.6, rough=0.9, spec=0.1)
    m['metal'] = surf('metal', base=lin('#9aa1ab'), toon=0.3, rough=0.25, spec=0.8, metal=0.6)
    m['pot'] = surf('pot', base=lin('#c4704a'), toon=0.5, rough=0.7, spec=0.2)
    m['leaf'] = surf('leaf', base_fn=noise_tint(lin('#3f7a35'), lin('#2e5f2a'), 40), toon=0.5, rough=0.55, spec=0.3)
    m['soil'] = surf('soil', base=lin('#3a281c'), toon=0.5, rough=1.0)
    m['lampm'] = surf('lampm', base=lin('#d9d2c2'), toon=0.4, rough=0.35, spec=0.5)
    books = [surf('book%d' % i, base=lin(c), toon=0.55, rough=0.6) for i, c in enumerate(('#3d7a78', '#a8505a', '#3e5a8a', '#c9a24a', '#5f8a4f', '#6a4a8a'))]
    # shell
    box('floor', -1.6, 1.9, -2.4, WY, -0.05, 0.0, m['floor'])
    box('ceil', -1.6, 1.9, -2.4, WY, 2.6, 2.65, m['ceil'])
    box('wallL', -1.65, -1.6, -2.4, WY, 0, 2.6, m['wall']); box('wallR', 1.9, 1.95, -2.4, WY, 0, 2.6, m['wall'])
    box('wallB', -1.6, 1.9, -2.45, -2.4, 0, 2.6, m['wall'])
    for nm, a in (('wwL', (-1.6, WX0, 0, 2.65)), ('wwR', (WX1, 1.9, 0, 2.65)), ('wwB', (WX0, WX1, 0, WZ0)), ('wwT', (WX0, WX1, WZ1, 2.65))):
        box(nm, a[0], a[1], WY, WY + 0.16, a[2], a[3], m['wall'])
    box('skirt', -1.6, 1.9, WY - 0.015, WY, 0, 0.09, m['white'])
    fw = 0.05
    for nm, a in (('fL', (WX0, WX0 + fw, WZ0, WZ1)), ('fR', (WX1 - fw, WX1, WZ0, WZ1)), ('fB', (WX0, WX1, WZ0, WZ0 + fw)), ('fT', (WX0, WX1, WZ1 - fw, WZ1)),
                  ('fM', (-0.125, -0.085, WZ0, WZ1)), ('fH', (WX0, WX1, 1.78, 1.82))):
        box(nm, a[0], a[1], WY + 0.03, WY + 0.09, a[2], a[3], m['white'], outline=0.004)
    box('sill', WX0 - 0.08, WX1 + 0.08, WY - 0.09, WY + 0.03, WZ0 - 0.035, WZ0, m['white'], outline=0.004)
    # sheer curtains bunched at the sides + rod
    def curtain_fn(x0, x1, side):
        def f(u, v):
            x = x0 + u * (x1 - x0); z = 0.62 + v * 1.9
            y = WY - 0.12 + 0.03 * math.sin(u * 2 * math.pi * 6 + 0.4 * side) + 0.01 * math.sin(u * 2 * math.pi * 15)
            return (x, y, z)
        return f
    for side, (x0, x1) in ((-1, (-1.05, -0.68)), (1, (0.48, 0.80))):
        c = grid_obj('curtain%d' % side, 60, 6, curtain_fn(x0, x1, side), m['curtain'])
        c.modifiers.new('sol', 'SOLIDIFY').thickness = 0.005
    box('rod', -1.1, 0.86, WY - 0.14, WY - 0.11, 2.52, 2.54, m['metal'])
    # outside (camera-only backdrop, bright morning)
    om = bpy.data.materials.new('outside'); om.use_nodes = True; nt = om.node_tree; nt.nodes.clear()
    ti = tex_node(nt, 'outside.png'); em = node(nt, 'ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0
    link(nt, ti.outputs['Color'], em.inputs['Color']); o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, em.outputs[0], o.inputs['Surface'])
    out = quad('outside', (-0.1, WY + 3.0, 1.2), (1, 0, 0), (0, 0, 1), 9.6, 5.4, om); camera_only(out)
    # desk
    box('desktop', -0.78, 0.78, -0.02, 0.72, TOP - 0.035, TOP, m['wood'], outline=0.004, bevel=0.004)
    for lx, ly in ((-0.74, 0.02), (0.74, 0.02), (-0.74, 0.68), (0.74, 0.68)):
        box('leg', lx - 0.025, lx + 0.025, ly - 0.025, ly + 0.025, 0, TOP - 0.035, m['wood_d'], outline=0.003)
    box('drawer', 0.30, 0.74, 0.0, 0.5, TOP - 0.2, TOP - 0.035, m['wood_d'], outline=0.003)
    # props
    for k, (h, c, rz) in enumerate(((0.032, 2, 0.1), (0.026, 3, -0.06), (0.03, 0, 0.18))):
        z0 = TOP + sum(x[0] for x in ((0.032,), (0.026,), (0.03,))[:k])
        b = box('book%d' % k, -0.11, 0.11, -0.15, 0.15, 0, h, books[c], outline=0.003); b.location = (-0.50, 0.46, z0); b.rotation_euler = (0, 0, rz)
    nb = box('notebook', -0.10, 0.10, -0.14, 0.14, 0, 0.006, m['paper'], outline=0.002); nb.location = (-0.27, 0.40, TOP); nb.rotation_euler = (0, 0, 0.32)
    pen = box('pen', -0.004, 0.004, -0.075, 0.075, 0, 0.008, books[1]); pen.location = (-0.20, 0.38, TOP + 0.007); pen.rotation_euler = (0, 0, -0.5)
    cup = lathe('mug', [(0.0, 0.0), (0.038, 0.0), (0.042, 0.005), (0.044, 0.10), (0.040, 0.10), (0.037, 0.01), (0.0, 0.01)], m['cup'], 40)
    cup.location = (0.42, 0.50, TOP); add_outline(cup, 0.0025)
    cf = lathe('coffee', [(0.0, 0.082), (0.039, 0.082), (0.0, 0.0821)], m['coffee'], 30); cf.parent = cup
    hV = []; hF = []
    for i in range(13):
        a = math.pi * (i / 12) - math.pi / 2; c = Vector((0.044 + 0.022 * math.cos(a), 0, 0.052 + 0.026 * math.sin(a)))
        for k in range(8):
            b = 2 * math.pi * k / 8; hV.append(tuple(c + Vector((0.006 * math.cos(b) * math.cos(a), 0.006 * math.sin(b), 0.006 * math.cos(b) * math.sin(a)))))
    for i in range(12):
        for k in range(8): hF.append((i * 8 + k, i * 8 + (k + 1) % 8, (i + 1) * 8 + (k + 1) % 8, (i + 1) * 8 + k))
    hdl = mesh_obj('mughandle', hV, hF, m['cup'], True); hdl.parent = cup; hdl.rotation_euler = (0, 0, 2.4)
    pot = lathe('pot', [(0, 0), (0.05, 0), (0.065, 0.11), (0.06, 0.11), (0.0, 0.1)], m['pot'], 32); pot.location = (-0.56, 0.62, TOP); add_outline(pot, 0.002)
    soil = lathe('soil', [(0, 0.095), (0.058, 0.095), (0, 0.0951)], m['soil'], 24); soil.parent = pot
    rng = np.random.RandomState(3)
    for k in range(11):   # leaves: flattened ellipsoids on stems
        a = rng.uniform(0, 2 * math.pi); el = rng.uniform(0.35, 1.0); L_ = rng.uniform(0.07, 0.12)
        lf = lathe('leaf%d' % k, [(0, -0.5), (0.25, -0.35), (0.35, 0.0), (0.25, 0.35), (0, 0.5)], m['leaf'], 12)
        lf.scale = (0.32 * L_, 0.08 * L_, L_); lf.location = (-0.56 + math.cos(a) * 0.03, 0.62 + math.sin(a) * 0.03, TOP + 0.1 + 0.4 * L_ * el)
        lf.rotation_euler = (math.cos(a) * (1.2 - el), math.sin(a) * (1.2 - el) * -1, a)
    pc = lathe('pencup', [(0.0, 0), (0.033, 0), (0.033, 0.1), (0.029, 0.1), (0.029, 0.005)], m['metal'], 24); pc.location = (0.62, 0.22, TOP)
    for k in range(3):
        p = box('pp%d' % k, -0.004, 0.004, -0.004, 0.004, 0, 0.15, books[k + 2]); p.location = (0.62 + 0.01 * math.cos(k * 2), 0.22 + 0.01 * math.sin(k * 2), TOP + 0.01)
        p.rotation_euler = (0.15 * math.cos(k * 2.1), 0.15 * math.sin(k * 2.1), 0)
    lb = lathe('lampbase', [(0, 0), (0.07, 0), (0.07, 0.015), (0.02, 0.025), (0, 0.025)], m['lampm'], 24); lb.location = (0.62, 0.62, TOP)
    la = box('lamparm', -0.008, 0.008, -0.008, 0.008, 0, 0.36, m['lampm']); la.location = (0.62, 0.62, TOP + 0.02); la.rotation_euler = (0.25, -0.2, 0)
    sh = lathe('lampshade', [(0.02, 0.0), (0.05, -0.02), (0.085, -0.1), (0.082, -0.1), (0.047, -0.02), (0.018, 0.0)], m['lampm'], 32)
    sh.location = (0.56, 0.55, TOP + 0.39); sh.rotation_euler = (0.35, 0.3, 0); add_outline(sh, 0.002)
    # bed (right side of the room), shelf with books, frames
    box('bedframe', 0.95, 1.88, -1.7, 0.55, 0.10, 0.30, m['wood_d'], outline=0.004, bevel=0.01)
    box('mattress', 0.98, 1.85, -1.67, 0.52, 0.30, 0.48, m['sheet'], bevel=0.04)
    dv = box('duvet', 0.96, 1.87, -1.4, 0.50, 0.47, 0.56, m['duvet'], bevel=0.035); s_ = dv.modifiers.new('s', 'SUBSURF'); s_.levels = 2; s_.render_levels = 2
    pl = box('pillow', 1.05, 1.78, 0.18, 0.48, 0.48, 0.62, m['sheet']); s_ = pl.modifiers.new('s', 'SUBSURF'); s_.levels = 3; s_.render_levels = 3
    box('headboard', 0.93, 1.90, 0.55, 0.60, 0.10, 1.05, m['wood_d'], outline=0.004, bevel=0.01)
    box('shelf', -1.6, -1.38, -0.6, 0.5, 1.45, 1.48, m['white'], outline=0.004)
    y0 = -0.55
    for k in range(10):
        w = 0.025 + 0.015 * ((k * 7) % 3); h = 0.18 + 0.04 * ((k * 5) % 3)
        box('sb%d' % k, -1.58, -1.41, y0, y0 + w, 1.48, 1.48 + h, books[k % 6], outline=0.003); y0 += w + 0.004
    for k, (yy, zz, w, h) in enumerate(((-0.2, 1.7, 0.3, 0.4), (0.25, 1.85, 0.22, 0.28))):
        box('frame%d' % k, -1.6, -1.585, yy, yy + w, zz, zz + h, m['wood_d'], outline=0.002)
        box('art%d' % k, -1.585, -1.58, yy + 0.02, yy + w - 0.02, zz + 0.02, zz + h - 0.02, books[(k * 3 + 1) % 6])
    return m

# ---------------------------------------------------------------- coin: silver -> gold (mask grows from the contact point)
def coin_material():
    m = bpy.data.materials.new('coin'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = node(nt, 'ShaderNodeTexCoord'); P = tc.outputs['Object']
    RV = val(nt, 'RV', 0.0); RF = val(nt, 'RF', 0.0); VE = val(nt, 'VE', 0.0)
    CPv = node(nt, 'ShaderNodeCombineXYZ', name='CP'); CPv.inputs[0].default_value = CONTACT_L.x; CPv.inputs[1].default_value = CONTACT_L.y; CPv.inputs[2].default_value = CONTACT_L.z
    dist = vm(nt, 'DISTANCE', P, CPv.outputs[0], out=1)
    nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 180; nz.inputs['Detail'].default_value = 4; link(nt, P, nz.inputs['Vector'])
    dn = mth(nt, 'ADD', dist, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', nz.outputs['Fac'], 0.5), 0.010))
    # veins: noise-distorted voronoi cell edges (branching cracks), only inside the vein front
    dP = vm(nt, 'ADD', P, vscale(nt, vm(nt, 'SUBTRACT', nz.outputs['Color'], (0.5, 0.5, 0.5)), 0.004))
    vo = node(nt, 'ShaderNodeTexVoronoi', voronoi_dimensions='3D', feature='DISTANCE_TO_EDGE'); vo.inputs['Scale'].default_value = 230; link(nt, dP, vo.inputs['Vector'])
    vo2 = node(nt, 'ShaderNodeTexVoronoi', voronoi_dimensions='3D', feature='DISTANCE_TO_EDGE'); vo2.inputs['Scale'].default_value = 640; link(nt, dP, vo2.inputs['Vector'])
    w = mth(nt, 'ADD', 0.10, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', RV, dn, clamp=True), 12.0))     # veins thicken behind the front
    line = mth(nt, 'SUBTRACT', 1.0, mth(nt, 'DIVIDE', vo.outputs['Distance'], w), clamp=True)
    line2 = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', 1.0, mth(nt, 'DIVIDE', vo2.outputs['Distance'], 0.05), clamp=True), 0.8)
    front = mth(nt, 'SUBTRACT', 1.0, mth(nt, 'DIVIDE', mth(nt, 'SUBTRACT', dn, RV), 0.0012), clamp=True)
    vein = mth(nt, 'MULTIPLY', mth(nt, 'MAXIMUM', line, line2), front)
    fill = mth(nt, 'SUBTRACT', 1.0, mth(nt, 'DIVIDE', mth(nt, 'SUBTRACT', dn, RF), 0.0025), clamp=True)
    g = mth(nt, 'MAXIMUM', fill, mth(nt, 'MULTIPLY', vein, 0.95))
    # surface relief (rosette, beaded border, raised rim): same map on both faces
    x, y, z = sep(nt, P)
    u = mth(nt, 'ADD', mth(nt, 'DIVIDE', x, 2 * CR), 0.5); v = mth(nt, 'ADD', mth(nt, 'DIVIDE', y, 2 * CR), 0.5)
    hi = node(nt, 'ShaderNodeTexImage', extension='CLIP', interpolation='Cubic')
    hi.image = bpy.data.images.get('coin_h.png') or bpy.data.images.load(os.path.join(L.TEX, 'coin_h.png')); hi.image.colorspace_settings.name = 'Non-Color'
    link(nt, comb(nt, u, v, 0.0), hi.inputs['Vector'])
    face = mth(nt, 'GREATER_THAN', mth(nt, 'ABSOLUTE', z), CT * 0.45)
    hgt = mth(nt, 'MULTIPLY', hi.outputs['Color'], face)
    wear = node(nt, 'ShaderNodeTexNoise'); wear.inputs['Scale'].default_value = 900; wear.inputs['Detail'].default_value = 6; link(nt, P, wear.inputs['Vector'])
    bp = node(nt, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.55; bp.inputs['Distance'].default_value = 0.0005
    link(nt, mth(nt, 'ADD', hgt, mth(nt, 'MULTIPLY', wear.outputs['Fac'], 0.06)), bp.inputs['Height'])
    # silver: slightly tarnished in the recesses; gold: warm polished
    silver = mixc(nt, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', 1.0, hgt), face), (0.50, 0.51, 0.53), (0.30, 0.31, 0.33))
    gold = mixc(nt, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', 1.0, hgt), face), (1.0, 0.66, 0.22), (0.80, 0.46, 0.12))
    col = mixc(nt, g, silver, gold)
    pb = node(nt, 'ShaderNodeBsdfPrincipled'); pb.inputs['Metallic'].default_value = 1.0
    link(nt, col, pb.inputs['Base Color']); link(nt, bp.outputs['Normal'], pb.inputs['Normal'])
    rough = mth(nt, 'ADD', mth(nt, 'MULTIPLY', g, -0.20), mth(nt, 'ADD', 0.44, mth(nt, 'MULTIPLY', wear.outputs['Fac'], 0.06)))
    link(nt, rough, pb.inputs['Roughness'])
    # glow in the veins while they spread (fantasy accent), fades once the coin is gold
    em = node(nt, 'ShaderNodeEmission')
    link(nt, vscale(nt, (2.2, 0.95, 0.12), mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', vein, VE), mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MULTIPLY', fill, 0.75)))), em.inputs['Color'])
    ad = node(nt, 'ShaderNodeAddShader'); link(nt, pb.outputs[0], ad.inputs[0]); link(nt, em.outputs[0], ad.inputs[1])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, ad.outputs[0], o.inputs['Surface'])
    return m

def build_coin():
    n = 96; prof = [(0.0, -CT / 2), (CR - 0.0006, -CT / 2), (CR, -CT / 2 + 0.0005), (CR, CT / 2 - 0.0005), (CR - 0.0006, CT / 2), (0.0, CT / 2)]
    c = lathe('coin', prof, coin_material(), n)
    c.rotation_mode = 'QUATERNION'; add_outline(c, 0.0005)
    return c

def val(nt, name, v=0.0):
    n = node(nt, 'ShaderNodeValue', name=name, label=name); n.outputs[0].default_value = v; return n.outputs[0]

def glow_card_mat(name, col, star=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = node(nt, 'ShaderNodeTexCoord'); A = val(nt, 'A', 0.0)
    x, y, z = sep(nt, tc.outputs['Object']); r = vm(nt, 'LENGTH', tc.outputs['Object'], out=1)
    core = mth(nt, 'POWER', mth(nt, 'SUBTRACT', 1.0, r, clamp=True), 3.0)
    if star:   # four-point twinkle
        sx = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MULTIPLY', mth(nt, 'ABSOLUTE', y), 14.0), clamp=True), mth(nt, 'SUBTRACT', 1.0, mth(nt, 'ABSOLUTE', x), clamp=True))
        sy = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MULTIPLY', mth(nt, 'ABSOLUTE', x), 14.0), clamp=True), mth(nt, 'SUBTRACT', 1.0, mth(nt, 'ABSOLUTE', y), clamp=True))
        core = mth(nt, 'ADD', mth(nt, 'POWER', mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MULTIPLY', r, 2.5), clamp=True), 2.0), mth(nt, 'MAXIMUM', sx, sy))
    a = mth(nt, 'MULTIPLY', core, A, clamp=True)
    em = node(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (*col, 1); em.inputs['Strength'].default_value = 6.0
    trn = node(nt, 'ShaderNodeBsdfTransparent'); mx = node(nt, 'ShaderNodeMixShader'); o = node(nt, 'ShaderNodeOutputMaterial')
    link(nt, a, mx.inputs[0]); link(nt, trn.outputs[0], mx.inputs[1]); link(nt, em.outputs[0], mx.inputs[2]); link(nt, mx.outputs[0], o.inputs['Surface'])
    return m
def card(name, mat):
    me = bpy.data.meshes.new(name); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new(name, me); G['sc'].collection.objects.link(o); me.materials.append(mat); camera_only(o); return o
def billboard(o, pos, size, cam_m):
    o.matrix_world = Matrix.Translation(Vector(pos)) @ (cam_m.to_3x3().to_4x4()) @ Matrix.Diagonal((size, size, size, 1))

# ---------------------------------------------------------------- hands
def P(**k): return hand_params(**k)
REST_R = dict(ci=0.14, cm=0.18, cr=0.22, cp=0.27, sp=0.18, th=0.18, tha=0.4)
REST_L = dict(ci=0.15, cm=0.19, cr=0.24, cp=0.29, sp=0.15, th=0.18, tha=0.4)
POINT = dict(ci=0.02, cm=0.45, cr=0.55, cp=0.62, sp=0.05, th=0.45, tha=0.3)
PINCH = dict(ci=0.45, cm=0.92, cr=0.98, cp=1.0, sp=0.0, th=0.6, tha=0.85)

def lerp_d(a, b, u): return {k: a[k] * (1 - u) + b[k] * u for k in a}
def lerpv(a, b, u): return Vector(a).lerp(Vector(b), u)

def shoulder_cam(cam_m, side, t):
    """shoulders hang from the torso, not the head: world point, returned in the camera space pose_arm expects"""
    eye = EYE(t); w = Vector((0.18 if side == 'R' else -0.18, eye.y - 0.02, eye.z - 0.26))
    c = cam_m.inverted() @ w
    return (c.x if side == 'R' else -c.x, c.y, c.z)

def right_hand(t):
    """returns (W, d, u, params, tip_target or None, grip_center or None)"""
    rest_tip = Vector((0.115, 0.205, TOP + 0.0075))
    touch = C0 + Vector((CONTACT_L.x, CONTACT_L.y, CT / 2 + 0.0062))
    hover = touch + Vector((0.004, -0.03, 0.028))
    d_rest = (-0.30, 1.0, -0.10); u_rest = (0.0, 0.0, 1.0)
    d_pt = (-0.22, 1.0, -0.62); u_pt = (0.05, 0.55, 1.0)
    idle = 0.03 * fbm(NZ[5], t, 0.6)
    if t < 6.6:
        p = dict(REST_R); p['ci'] += idle; p['cm'] += idle * 0.5
        return None, d_rest, u_rest, p, rest_tip, None
    if t < T_TOUCH + 0.9:
        u = ss(6.6, T_TOUCH, t)
        # arc the fingertip up and over, then down onto the coin (a light, deliberate tap)
        tip = lerpv(rest_tip, touch, u) + Vector((0, 0, 0.035 * math.sin(math.pi * u) ** 1.2))
        pz = 0.0015 * math.exp(-((t - T_TOUCH - 0.05) / 0.06) ** 2)   # tiny press on contact
        tip = tip - Vector((0, 0, pz))
        if t > T_TOUCH + 0.45: tip = lerpv(touch, hover, ss(T_TOUCH + 0.45, T_TOUCH + 0.9, t))
        return None, lerpv(d_rest, d_pt, ss(6.6, 7.6, t)), lerpv(u_rest, u_pt, ss(6.6, 7.6, t)), lerp_d(REST_R, POINT, ss(6.7, 7.5, t)), tip, None
    if t < 12.3:
        p = dict(POINT); p['ci'] += 0.04 * ss(10.1, 10.5, t) * (1 - ss(11.6, 12.3, t))   # fingers twitch back when it turns gold
        tip = hover + Vector((0, -0.012, 0.01)) * ss(10.15, 10.6, t) * (1 - ss(11.4, 12.3, t))
        return None, d_pt, u_pt, p, tip, None
    if t < T_GRIP:
        u = ss(12.3, T_GRIP, t)
        g = C0 + Vector((0, 0, 0.004 + 0.03 * math.sin(math.pi * u) * (1 - u)))
        return None, lerpv(d_pt, (-0.35, 1.0, -0.55), u), lerpv(u_pt, (0.15, 0.2, 1.0), u), lerp_d(POINT, PINCH, ss(12.3, 12.9, t)), None, g
    # gripped: lift and turn it in the light
    u = ss(T_GRIP, 15.0, t)
    d = lerpv((-0.35, 1.0, -0.55), (-0.55, 0.55, 0.62), u)
    up = lerpv((0.15, 0.2, 1.0), (0.85, -0.1, 0.45), u)
    p = dict(PINCH); p['tw'] = 18 * math.sin((t - 15.0) * 0.9) * ss(15.0, 16.0, t) + 8 * math.sin((t - 15) * 0.37)
    return None, d, up, p, None, coin_center_lift(t)

def left_hand(t):
    idle = 0.03 * fbm(NZ[4], t + 50, 0.5)
    p = dict(REST_L); p['ci'] += idle; p['cm'] -= idle * 0.5
    tip = Vector((-0.12, 0.215, TOP + 0.0075))
    # small involuntary lift of the left fingers when the coin turns gold
    tip = tip + Vector((0, -0.006, 0.006)) * ss(10.1, 10.5, t) * (1 - ss(12.0, 13.5, t))
    return None, (0.32, 1.0, -0.10), (0.0, 0.0, 1.0), p, tip, None

def tip_of(arm, bone): return arm.matrix_world @ arm.pose.bones[bone].tail

def place_hand(side, t, cam_m):
    W, d, u, p, tip, grip = (right_hand if side == 'R' else left_hand)(t)
    sh = shoulder_cam(cam_m, side, t)
    W0 = (C0 + Vector((0.2 if side == 'R' else -0.2, -0.2, 0.05)))
    if grip is not None:
        # solve index curl + thumb flexion so the two tips sit on opposite rims of the coin (pinch)
        best = None; tgt = 2 * CR + 0.009
        for ci in np.linspace(0.2, 0.9, 8):
            for th in np.linspace(0.15, 1.05, 8):
                p['ci'] = ci; p['th'] = th
                arm = pose_w(side, W0, d, u, P(**p), cam_m, None, shoulder=sh)
                dd = (tip_of(arm, 'index_3') - tip_of(arm, 'thumb_2')).length
                cost = abs(dd - tgt) + 0.004 * abs(ci - 0.45) + 0.004 * abs(th - 0.6)
                if best is None or cost < best[0]: best = (cost, ci, th)
        p['ci'], p['th'] = best[1], best[2]
        arm = pose_w(side, W0, d, u, P(**p), cam_m, None, shoulder=sh)
        a = tip_of(arm, 'index_3'); b = tip_of(arm, 'thumb_2'); mid = (a + b) / 2
        off = grip - mid
        arm.matrix_world = Matrix.Translation(off) @ arm.matrix_world
        bpy.context.view_layer.update()
        arm = pose_w(side, W0 + off, d, u, P(**p), cam_m, (a + off), 'index_3', shoulder=sh)   # re-place the upper arm too
        return arm, (a + off, b + off)
    arm = pose_w(side, W0, d, u, P(**p), cam_m, tip, 'index_3', shoulder=sh)
    return arm, None

# ---------------------------------------------------------------- scene
def build():
    sc = reset()
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.05, 0.055, 0.065, 1)
    build_room()
    coin = build_coin()
    # lights: morning sun through the window (real shadows), sky through the window, soft room bounce
    sun = light('sun', 'SUN', (1.0, 0.86, 0.68), 1.6); sun.data.angle = math.radians(2.0)
    aim(sun, (0.30, -0.78, -0.58))
    win = light('window', 'AREA', (0.78, 0.86, 1.0), 17.0, loc=(-0.1, WY - 0.06, 1.62)); win.data.shape = 'RECTANGLE'
    win.data.size = WX1 - WX0; win.data.size_y = WZ1 - WZ0; aim(win, (0, -1, -0.25))
    bounce = light('bounce', 'AREA', (1.0, 0.9, 0.78), 4.0, loc=(0.0, 0.3, 2.5)); bounce.data.size = 2.0; aim(bounce, (0, 0, -1))
    back = light('backfill', 'AREA', (1.0, 0.92, 0.84), 2.5, loc=(0.2, -1.6, 1.6)); back.data.size = 2.0; aim(back, (0, 1, -0.3))
    lamp_glow = light('coinpt', 'POINT', (1.0, 0.72, 0.3), 0.0, 0.004)
    # the polished coin would mirror the sun disc straight into the lens (white blow-out): coin takes window/room light only
    nc = bpy.data.collections.new('rx_nocoin'); nc.objects.link(coin)
    for co in nc.collection_objects: co.light_linking.link_state = 'EXCLUDE'
    sun.light_linking.receiver_collection = nc
    # sparkle cards
    smat = glow_card_mat('spark', (1.0, 0.85, 0.5), star=True); gmat = glow_card_mat('tapglow', (1.0, 0.82, 0.5))
    sparks = [card('spark%d' % k, smat if k == 0 else glow_card_mat('spark%d' % k, (1.0, 0.85, 0.5), star=True)) for k in range(7)]
    tap = card('tap', gmat)
    S = dict(coin=coin, sparks=sparks, tap=tap, coinpt=lamp_glow, skin=None)
    compositor()
    return S

def skin_lights_pov2(cam_m, mid):
    """pov2 test style: warm key + warm bounce that follow the camera and touch only the arms (arms still get every room light)"""
    if 'SKL2' not in G:
        k = light('skinfill', 'AREA', (1.0, 0.80, 0.64), 1.2, 0.6); b = light('skinbounce', 'AREA', (1.0, 0.76, 0.58), 0.6, 0.8)
        col = bpy.data.collections.new('rx_skin')
        for o in G['ARMS']: col.objects.link(o)
        for l_ in (k, b): l_.light_linking.receiver_collection = col
        G['SKL2'] = (k, b)
    k, b = G['SKL2']; R = cam_m.to_3x3(); c = cam_m.translation; mid = Vector(mid)
    k.location = c + R @ Vector((-0.35, 0.25, 0.05)); aim(k, tuple(mid - k.location))
    b.location = c + R @ Vector((0.1, -0.55, -0.35)); aim(b, tuple(mid - b.location))

def frame_state(S, t):
    cam_m, dist = camera(t); cam = G['CAM']; cam.matrix_world = cam_m
    cam.data.lens = LENS(t); cam.data.dof.aperture_fstop = 2.8
    armR, grip = place_hand('R', t, cam_m)
    armL, _ = place_hand('L', t, cam_m)
    # coin transform
    coin = S['coin']
    if grip is None:
        coin.matrix_world = Matrix.Translation(C0)
        cpos = C0.copy()
    else:
        a, b = grip; ax = (a - b).normalized(); ctr = coin_center_lift(t)
        eye = cam_m.translation
        u = ss(T_GRIP, 14.8, t)
        ref = Vector((0, 0, 1)).lerp((eye - ctr).normalized(), u)
        n = (ref - ax * ref.dot(ax)).normalized()
        spin = math.radians(38 * math.sin((t - 15.2) * 0.75) * ss(15.0, 16.2, t) + 14 * math.sin((t - 15.2) * 1.9) * ss(16.0, 17.0, t))
        n = Matrix.Rotation(spin, 3, ax) @ n
        yv = n.cross(ax)
        Rm = Matrix((ax, yv, n)).transposed()
        coin.matrix_world = Matrix.Translation(ctr) @ Rm.to_4x4()
        cpos = ctr
    # gold growth
    nt = coin.active_material.node_tree
    uv = ss(T_TOUCH, T_TOUCH + T_VEIN, t); uf = ss(T_FILL0, T_GOLD, t)
    nt.nodes['RV'].outputs[0].default_value = 0.0005 + 0.05 * (uv ** 0.8) if t >= T_TOUCH else -1.0
    nt.nodes['RF'].outputs[0].default_value = -0.003 + 0.054 * uf if t >= T_FILL0 else -1.0
    ve = ss(T_TOUCH, T_TOUCH + 0.25, t) * (1 - 0.85 * ss(T_GOLD - 0.3, T_GOLD + 0.8, t))
    nt.nodes['VE'].outputs[0].default_value = 0.16 * ve
    # warm light the gold throws on the fingertip while it changes
    S['coinpt'].location = coin.matrix_world @ Vector((0, 0, 0.01)); S['coinpt'].data.energy = 0.0; S['coinpt'].hide_render = True
    # tap glow + sparkles along the vein front
    tpw = coin.matrix_world @ CONTACT_L
    ta = math.exp(-((t - T_TOUCH - 0.08) / 0.16) ** 2)
    S['tap'].hide_render = ta < 0.02
    nt2 = S['tap'].active_material.node_tree; nt2.nodes['A'].outputs[0].default_value = 0.85 * ta
    billboard(S['tap'], tpw + (cam_m.translation - tpw).normalized() * 0.004, 0.006 + 0.012 * ta, cam_m)
    rr = np.random.RandomState(11)
    for k, sp in enumerate(S['sparks']):
        t0 = T_TOUCH + 0.15 + k * 0.28 + rr.uniform(0, 0.12); life = 0.35
        aa = math.exp(-((t - t0 - life / 2) / (life / 3)) ** 2) if t0 - 0.2 < t < t0 + life + 0.2 else 0.0
        if k == 6: t0 = T_GOLD; aa = math.exp(-((t - T_GOLD - 0.15) / 0.18) ** 2)   # completion glint
        sp.hide_render = aa < 0.02
        if aa < 0.02: continue
        rv = 0.0005 + 0.05 * (ss(T_TOUCH, T_TOUCH + T_VEIN, t0 + life / 2) ** 0.8)
        ang = rr.uniform(0, 2 * math.pi)
        lp = CONTACT_L + Vector((math.cos(ang), math.sin(ang), 0)) * min(rv, 0.6 * CR + 0.4 * rv)
        lp.x = max(-CR * 0.95, min(CR * 0.95, lp.x)); lp.y = max(-CR * 0.95, min(CR * 0.95, lp.y))
        if k == 6: lp = Vector((-0.008, 0.006, CT / 2))
        wp = coin.matrix_world @ lp
        sp.active_material.node_tree.nodes['A'].outputs[0].default_value = aa
        billboard(sp, wp + (cam_m.translation - wp).normalized() * 0.003, (0.004 if k < 6 else 0.009) * (0.6 + 0.4 * aa), cam_m)
    # focus on the coin/hands (room/window while looking up)
    look_room = 1 - ss(3.4, 4.8, t)
    cam.data.dof.focus_distance = look_room * 1.25 + (1 - look_room) * (cpos - cam_m.translation).length
    mid = (tip_of(armR, 'middle_1') + tip_of(armL, 'middle_1')) / 2
    skin_lights_pov2(cam_m, mid)
    return dict(t=t, coin=list(cpos))
