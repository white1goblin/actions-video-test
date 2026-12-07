# Floor Zero scenes. Each build_* creates geometry at an offset; scene_N() builds a full shot and returns a state fn.
import bpy, math, os, time
import numpy as np
from mathutils import Matrix, Vector
from fz_lib import *

O = Vector
def V3(o, x, y, z): return (o[0] + x, o[1] + y, o[2] + z)

def mats():
    if 'MATS' in G: return G['MATS']
    m = {}
    m['steel'] = surf('steel', base_fn=brushed_fn(lin('#5d646c'), lin('#8a929b')), toon=0.3, rough=0.32, spec=0.5, metal=0.85)
    m['steel_dk'] = surf('steel_dk', base_fn=brushed_fn(lin('#3a3f46'), lin('#555c64')), toon=0.3, rough=0.36, spec=0.5, metal=0.85)
    m['chrome'] = surf('chrome', base=lin('#b9c0c8'), toon=0.15, rough=0.12, spec=0.6, metal=1.0)
    m['seam'] = surf('seam', base=lin('#16181b'), toon=0.6, rough=0.6)
    m['rubber'] = surf('rubber', base_fn=noise_tint(lin('#1a1b1d'), lin('#26272a'), 30), toon=0.5, rough=0.55, spec=0.4)
    m['ceil'] = surf('ceil', base=lin('#2c2f33'), toon=0.5, rough=0.5, metal=0.6)
    m['lightpanel'] = flat_emit('lightpanel', (0.86, 0.93, 1.0), 4.0)
    m['glass_blk'] = surf('glass_blk', base=lin('#050506'), toon=0.1, rough=0.08, spec=0.8, coat=1.0)
    m['concrete'] = surf('concrete', base_fn=noise_tint(lin('#2d302e'), lin('#4a4d48'), 3.5, 0.3, 0.75), toon=0.6, rough=0.9,
                         bump_fn=lambda nt: _nz(nt, 25), bump=0.15)
    m['concrete_dk'] = surf('concrete_dk', base_fn=noise_tint(lin('#1d1f1e'), lin('#323431'), 3.0, 0.3, 0.75), toon=0.6, rough=0.9)
    m['floor_wet'] = surf('floor_wet', base_fn=noise_tint(lin('#151617'), lin('#2a2b2b'), 6, 0.3, 0.8), toon=0.45, rough=0.42, spec=0.4, coat=0.15)
    m['pipe'] = surf('pipe', base_fn=noise_tint(lin('#2b2a28'), lin('#4c4339'), 8), toon=0.5, rough=0.45, metal=0.7)
    m['door'] = surf('door', base_fn=noise_tint(lin('#28302f'), lin('#3c4442'), 5), toon=0.55, rough=0.55, metal=0.4)
    m['housing'] = surf('housing', base=lin('#202224'), toon=0.5, rough=0.5, metal=0.5)
    m['red_lens'] = flat_emit('red_lens', (1.0, 0.07, 0.04), 9.0)
    m['red_dead'] = surf('red_dead', base=lin('#3a0b08'), toon=0.4, rough=0.2, coat=1.0)
    m['plastic'] = surf('plastic', base_fn=noise_tint(lin('#bdb5a3'), lin('#a49c8a'), 6), toon=0.55, rough=0.55)
    m['plastic_dk'] = surf('plastic_dk', base=lin('#2a2a2b'), toon=0.55, rough=0.5)
    m['wood'] = surf('wood', base_fn=noise_tint(lin('#2b211a'), lin('#3d2e22'), 4), toon=0.55, rough=0.6)
    G['MATS'] = m; return m

def _nz(nt, s):
    n = node(nt, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = s; n.inputs['Detail'].default_value = 8
    tc = node(nt, 'ShaderNodeTexCoord'); link(nt, tc.outputs['Object'], n.inputs['Vector']); return n.outputs['Fac']

def img_emit_mat(name, png, col, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    t = tex_node(nt, png); em = node(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (*col, 1)
    st = mth(nt, 'MULTIPLY', t.outputs['Alpha'], strength); link(nt, st, em.inputs['Strength'])
    tr = node(nt, 'ShaderNodeBsdfTransparent'); mx = node(nt, 'ShaderNodeMixShader')
    link(nt, t.outputs['Alpha'], mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, em.outputs[0], mx.inputs[2])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, mx.outputs[0], o.inputs['Surface'])
    m['tex'] = t.name; m['em'] = em.name; return m

# ---------------------------------------------------------------- elevator car (floor centre at o; doors in the +y wall)
EL = dict(x=0.8, y=0.8, h=2.35, dx=0.45, dh=2.1)
def build_elevator(o=(0, 0, 0), doors_open=0.0, lit=1.0):
    m = mats(); X, Y, H = EL['x'], EL['y'], EL['h']; T = 0.04
    E = {}
    box('el_floor', o[0] - X, o[0] + X, o[1] - Y, o[1] + Y, o[2] - T, o[2], m['rubber'])
    box('el_ceil', o[0] - X, o[0] + X, o[1] - Y, o[1] + Y, o[2] + H, o[2] + H + T, m['ceil'])
    box('el_back', o[0] - X, o[0] + X, o[1] - Y - T, o[1] - Y, o[2], o[2] + H, m['steel'])
    box('el_left', o[0] - X - T, o[0] - X, o[1] - Y, o[1] + Y, o[2], o[2] + H, m['steel'])
    box('el_right', o[0] + X, o[0] + X + T, o[1] - Y, o[1] + Y, o[2], o[2] + H, m['steel'])
    box('el_fl', o[0] - X, o[0] - EL['dx'], o[1] + Y - 0.02, o[1] + Y + 0.02, o[2], o[2] + H, m['steel_dk'], 0.002)
    box('el_fr', o[0] + EL['dx'], o[0] + X, o[1] + Y - 0.02, o[1] + Y + 0.02, o[2], o[2] + H, m['steel_dk'], 0.002)
    box('el_hdr', o[0] - EL['dx'], o[0] + EL['dx'], o[1] + Y - 0.02, o[1] + Y + 0.02, o[2] + EL['dh'], o[2] + H, m['steel_dk'])
    # wall panel seams
    for k, x in enumerate((-0.4, 0.0, 0.4)):
        box('seam_b%d' % k, o[0] + x - 0.003, o[0] + x + 0.003, o[1] - Y, o[1] - Y + 0.002, o[2] + 0.05, o[2] + H - 0.05, m['seam'])
    for k, y in enumerate((-0.4, 0.0, 0.4)):
        for sgn, nm in ((-1, 'l'), (1, 'r')):
            box('seam_%s%d' % (nm, k), o[0] + sgn * X - 0.002, o[0] + sgn * X + 0.002, o[1] + y - 0.003, o[1] + y + 0.003, o[2] + 0.05, o[2] + H - 0.05, m['seam'])
    # handrails (chrome) on back + sides
    cyl_between('rail_b', V3(o, -0.6, -Y + 0.05, 0.92), V3(o, 0.6, -Y + 0.05, 0.92), 0.017, m['chrome'], outline=0.0015)
    for sgn, nm in ((-1, 'l'), (1, 'r')):
        cyl_between('rail_' + nm, V3(o, sgn * (X - 0.05), -0.6, 0.92), V3(o, sgn * (X - 0.05), 0.5, 0.92), 0.017, m['chrome'], outline=0.0015)
    # doors
    E['doorL'] = box('doorL', o[0] - EL['dx'], o[0], o[1] + Y + 0.02, o[1] + Y + 0.045, o[2], o[2] + EL['dh'], m['steel'], 0.002)
    E['doorR'] = box('doorR', o[0], o[0] + EL['dx'], o[1] + Y + 0.02, o[1] + Y + 0.045, o[2], o[2] + EL['dh'], m['steel'], 0.002)
    for d, s in ((E['doorL'], -1), (E['doorR'], 1)): d.location.x = s * EL['dx'] * 0.98 * doors_open
    # ceiling light panel + light
    E['lp'] = box('lpanel', o[0] - 0.5, o[0] + 0.5, o[1] - 0.5, o[1] + 0.5, o[2] + H - 0.012, o[2] + H, m['lightpanel'])
    camera_only(E['lp'])
    E['L'] = light('el_light', 'AREA', (0.84, 0.92, 1.0), 42.0 * lit, 1.0, loc=V3(o, 0, 0, H - 0.03)); E['L'].data.shape = 'SQUARE'
    E['L0'] = 42.0
    # control panel on the right front wall segment
    px, pz0, pz1, py = o[0] + 0.625, o[2] + 0.92, o[2] + 1.58, o[1] + Y - 0.02
    box('panel', px - 0.1, px + 0.1, py - 0.012, py, pz0, pz1, m['steel_dk'], 0.0015, bevel=0.004)
    E['btn'] = []
    for i in range(5):
        z = o[2] + 1.0 + 0.085 * i
        b = lathe('btn%d' % (i + 1), [(0.0, 0.0), (0.024, 0.0), (0.024, 0.006), (0.021, 0.009), (0.0, 0.009)], m['chrome'], 48)
        b.matrix_world = Matrix.Translation((px, py - 0.012, z)) @ Matrix.Rotation(math.radians(90), 4, 'X')
        add_outline(b, 0.0008)
        rm = flat_emit('ring%d' % (i + 1), (1.0, 0.72, 0.42), 0.0)
        r = lathe('ring%d' % (i + 1), [(0.0245, 0.0), (0.030, 0.0), (0.030, 0.003), (0.0245, 0.003)], rm, 48)
        r.matrix_world = Matrix.Translation((px, py - 0.012, z)) @ Matrix.Rotation(math.radians(90), 4, 'X')
        dm = label_mat('btnlbl%d' % (i + 1), 'btn%d.png' % (i + 1), (0.5, 0.5, 0.5), lin('#141414'), alpha_bg=True, toon=0.4, rough=0.4)
        quad('btnq%d' % (i + 1), (px, py - 0.0215, z), (1, 0, 0), (0, 0, 1), 0.036, 0.036, dm)
        E['btn'].append((b, rm, z, (px, py - 0.0215, z)))
    # floor display (black glass, Persian digit)
    E['disp'] = []
    c = (px, py - 0.013, o[2] + 1.49); w = 0.11
    box('disp_panel', c[0] - w / 2, c[0] + w / 2, c[1] - 0.006, c[1], c[2] - w * 0.36, c[2] + w * 0.36, m['glass_blk'], 0.0012)
    dm = img_emit_mat('dispm_panel', 'disp5.png', (1.0, 0.16, 0.04), 7.0)
    quad('dispq_panel', (c[0], c[1] - 0.0065, c[2]), (1, 0, 0), (0, 0, 1), w * 0.5, w * 0.62, dm); E['disp'].append(dm)
    # header: wide black-glass LED strip above the doors (digit normally; text line in S3)
    c = (o[0], o[1] + Y - 0.022, o[2] + 2.225)
    box('disp_hdr', c[0] - 0.27, c[0] + 0.27, c[1] - 0.006, c[1], c[2] - 0.075, c[2] + 0.075, m['glass_blk'], 0.0012)
    dm = img_emit_mat('dispm_hdr', 'disp5.png', (1.0, 0.16, 0.04), 7.0)
    quad('dispq_hdr', (c[0], c[1] - 0.0065, c[2]), (1, 0, 0), (0, 0, 1), 0.08, 0.1, dm); E['disp'].append(dm)
    E['hdr_txt'] = img_emit_mat('dispm_hdrtxt', 'presence.png', (1.0, 0.16, 0.04), 0.0)
    quad('dispq_hdrtxt', (c[0], c[1] - 0.0066, c[2]), (1, 0, 0), (0, 0, 1), 0.50, 0.50 * 198 / 1803, E['hdr_txt'])
    return E

def set_display(E, digit):
    for dm in E['disp']:
        dm.node_tree.nodes[dm['tex']].image = bpy.data.images.get('disp%d.png' % digit) or bpy.data.images.load(os.path.join(TEX, 'disp%d.png' % digit))

RELAX = dict(ci=0.12, cm=0.2, cr=0.28, cp=0.34, th=0.2, tha=0.5, sp=0.25, fl=-5.0, dv=0.0, tw=0.0)
def hp(**kw):
    d = dict(RELAX); d.update(kw); return hand_params(**d)
# ---------------------------------------------------------------- scene 1: elevator, hand presses ۵
def ease(a, b, t):
    if t <= a: return 0.0
    if t >= b: return 1.0
    x = (t - a) / (b - a); return x * x * (3 - 2 * x)

def scene1():
    sc = reset(); m = mats(); E = build_elevator()
    compositor(fog_amt=0.0)
    btn5 = Vector(E['btn'][4][3])
    EYE = btn5 + Vector((-0.36, -0.46, 0.20)); TGT = Vector((0.60, 0.78, 1.30))
    rng = np.random.RandomState(5)
    def state(t, still=False):
        # camera: subtle vibration once the car moves (t > 2.3)
        mv = ease(2.25, 2.5, t) * (1 - ease(5.95, 6.15, t))
        jolt = 0.004 * math.exp(-max(t - 2.3, 0) * 6) * (t > 2.3) + 0.007 * math.exp(-max(t - 6.05, 0) * 7) * (t > 6.05) * math.cos((t - 6.05) * 30)
        vib = mv * 0.0012
        r1 = rng.RandomState if False else None
        ph = t * 31.0
        off = Vector((vib * math.sin(ph * 1.7), vib * math.sin(ph * 2.3 + 1) - jolt, 0))
        roll = mv * 0.12 * math.sin(ph * 1.3)
        Cm = set_cam(EYE + off, TGT + off * 0.5, roll=roll, lens=21, focus=0.62, fstop=4.0)
        # hand: rises from below, presses, withdraws
        if still: u, push, back = 1.0, 1.0, 0.0
        else: u = ease(0.25, 1.55, t); push = ease(1.55, 1.72, t) * (1 - ease(1.72, 1.95, t)); back = ease(2.0, 3.2, t)
        pr = hand_params(ci=-0.06, cm=0.82, cr=0.92, cp=0.98, th=0.62, tha=0.3, sp=0.1, fl=-8.0, dv=4.0, tw=-10.0)
        rl = hand_params(ci=0.35, cm=0.45, cr=0.5, cp=0.55, th=0.3, tha=0.4, sp=0.2, fl=10.0, dv=0.0, tw=0.0)
        k = min(u * 1.4, 1.0) * (1 - back * 0.85)
        p = {kk: rl[kk] + (pr[kk] - rl[kk]) * k for kk in pr}
        tip = btn5 + Vector((0, -0.002 + 0.006 * push, 0))
        low = Vector((0.10, -0.42, 0.10))   # camera-space offset when the hand is out of frame / lowered
        Cinv = Cm.inverted()
        tc = Cinv @ tip
        d = np.array((-0.10, 0.62, -1.0)); d /= np.linalg.norm(d)
        Wc = np.array(tc) - d * 0.175
        w = (1.0 - u) if back == 0 else back * 0.9
        target = tip.lerp(Cm @ (tc + low), w)
        pose_arm('R', Wc, d, (-0.55, 0.45, 0.6), p, Cm, tip_target=target, shoulder=(0.18, -0.26, 0.08))
        if 'SKL' not in G: skin_lights(Cm, btn5 + Vector((0, -0.15, -0.1)), rim_col=(0.75, 0.85, 1.0), rim=0.8)
        # button 5 lights on press
        lit = 1.0 if still else ease(1.68, 1.75, t)
        E['btn'][4][1].node_tree.nodes['Emission'].inputs['Strength'].default_value = 9.0 * lit
        # display
        if still: dg = 0
        else:
            dg = 5
            for tt, dd in ((2.8, 4), (3.3, 3), (3.75, 2), (4.15, 1), (4.62, 0)):
                if t >= tt: dg = dd
        set_display(E, dg)
        # flicker once (4.35-4.6 s)
        fl = 1.0
        if not still and 4.35 <= t < 4.6:
            fl = (0.08, 0.6, 0.03, 0.25, 0.9, 0.05)[int((t - 4.35) / 0.0417) % 6]
        E['L'].data.energy = E['L0'] * fl
        G['MATS']['lightpanel'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 4.0 * fl
        move_skin_lights(Cm, btn5 + Vector((0, -0.15, -0.1)), scale=fl)
        G['SKL'][2].data.energy = 0.8 * fl
        return dict(t=t, digit=dg, flicker=fl)
    return state

# ---------------------------------------------------------------- creature: tall, thin, unnatural humanoid shadow (metaball)
def creature_mat():
    m = bpy.data.materials.new('shadow'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    pb = node(nt, 'ShaderNodeBsdfPrincipled'); pb.inputs['Base Color'].default_value = (0.006, 0.005, 0.007, 1); pb.inputs['Roughness'].default_value = 0.85
    pb.inputs['Specular IOR Level'].default_value = 0.2
    lw = node(nt, 'ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 9.0; nz.inputs['Detail'].default_value = 6
    edge = mth(nt, 'MULTIPLY', mth(nt, 'POWER', lw.outputs['Facing'], 2.0), mth(nt, 'ADD', 0.4, nz.outputs['Fac']))
    tr = node(nt, 'ShaderNodeBsdfTransparent'); mx = node(nt, 'ShaderNodeMixShader')
    link(nt, mth(nt, 'MULTIPLY', edge, 0.5, clamp=True), mx.inputs[0]); link(nt, pb.outputs[0], mx.inputs[1]); link(nt, tr.outputs[0], mx.inputs[2])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, mx.outputs[0], o.inputs['Surface'])
    return m

def build_creature(pos, face_dir, h=2.45, thick=1.0):
    """faces face_dir (xy). Proportions stretched: tiny pelvis, long thin limbs, arms to the knees, tilted elongated head, no face."""
    mb = bpy.data.metaballs.new('creature'); mb.resolution = 0.012; mb.render_resolution = 0.008; mb.threshold = 0.6
    k = h / 2.45
    P = lambda x, y, z: Vector((x * k, y * k, z * k))
    C = lambda mb_, a_, b_, r_: capsule_ball(mb_, a_, b_, r_ * thick * k)
    for s in (-1, 1):
        C(mb, P(s * 0.13, 0.02, 0.05), P(s * 0.12, -0.05, 0.62), 0.045)          # shins (knees bent backwards a little)
        C(mb, P(s * 0.12, -0.05, 0.62), P(s * 0.10, 0.02, 1.15), 0.055)          # thighs
        C(mb, P(s * 0.13, 0.02, 0.05), P(s * 0.15, -0.12, 0.02), 0.035)          # long feet
    C(mb, P(0, 0.02, 1.12), P(0, 0.06, 1.55), 0.09)                               # thin waist
    C(mb, P(0, 0.06, 1.55), P(0, 0.02, 1.86), 0.12)                               # narrow chest
    sh = {-1: P(-0.25, 0.03, 1.98), 1: P(0.23, 0.0, 1.90)}                        # asymmetric shoulders
    C(mb, sh[-1], sh[1], 0.06)
    el = {-1: P(-0.31, -0.03, 1.42), 1: P(0.30, -0.06, 1.38)}
    wr = {-1: P(-0.30, -0.10, 0.88), 1: P(0.31, -0.14, 0.84)}
    for s in (-1, 1):
        C(mb, sh[s], el[s], 0.04); C(mb, el[s], wr[s], 0.033)
        for j, (dx, dz) in enumerate(((-0.03, -0.30), (0.0, -0.34), (0.03, -0.29))):   # three long fingers
            C(mb, wr[s], wr[s] + P(s * dx, -0.04, dz), 0.012)
    C(mb, P(0, 0.0, 1.95), P(0.03, -0.05, 2.12), 0.045)                           # neck, leaning forward
    e = mb.elements.new(); e.type = 'ELLIPSOID'; e.co = P(0.07, -0.10, 2.28); e.radius = 0.12 * k * (1 + 0.5 * (thick - 1))
    e.size_x, e.size_y, e.size_z = 0.75, 0.85, 1.35
    e.rotation = Matrix.Rotation(math.radians(-24), 3, 'Y').to_quaternion()      # head tilted to one side
    ob = bpy.data.objects.new('creature', mb); G['sc'].collection.objects.link(ob)
    mb.materials.append(creature_mat())
    ang = math.atan2(face_dir[1], face_dir[0]) + math.pi / 2                     # model faces -y
    ob.matrix_world = Matrix.Translation(pos) @ Matrix.Rotation(ang, 4, 'Z')
    return ob

# ---------------------------------------------------------------- corridor of floor zero (runs along +x; elevator door in its y=0.82 wall)
CY0, CY1, CH = 0.82, 2.62, 2.7
REDS = [(-2.2, 1), (1.6, 1), (4.8, 0), (8.2, 1), (11.0, 1), (13.9, 0), (16.6, 1), (19.6, 0), (22.8, 1), (25.0, 0)]   # (x, wall 0=y0 1=y1)
def build_corridor(o=(0, 0, 0), red_state=None, Lx=26.5):
    m = mats(); ox, oy, oz = o; T = 0.1
    red_state = red_state or {}
    box('c_floor', ox - 3.2, ox + Lx, oy + CY0, oy + CY1, oz - T, oz, m['floor_wet'])
    box('c_ceil', ox - 3.2, ox + Lx, oy + CY0, oy + CY1, oz + CH, oz + CH + T, m['concrete_dk'])
    box('c_far', ox + Lx - 0.05, ox + Lx, oy + CY0, oy + CY1, oz, oz + CH, m['concrete_dk'])
    box('c_near', ox - 3.2, ox - 3.15, oy + CY0, oy + CY1, oz, oz + CH, m['concrete_dk'])
    box('c_w1', ox - 3.2, ox + Lx, oy + CY1, oy + CY1 + T, oz, oz + CH, m['concrete'])
    # elevator-side wall with the door opening (x -0.5..0.5, z<2.15) and the control-room door (x 11.6..12.5, z<2.1)
    for nm, a, b in (('a', -3.2, -0.5), ('b', 0.5, 11.6), ('c', 12.5, Lx)):
        box('c_w0' + nm, ox + a, ox + b, oy + CY0 - T, oy + CY0, oz, oz + CH, m['concrete'])
    box('c_w0top', ox - 0.5, ox + 0.5, oy + CY0 - T, oy + CY0, oz + 2.15, oz + CH, m['concrete'])
    box('c_w0top2', ox + 11.6, ox + 12.5, oy + CY0 - T, oy + CY0, oz + 2.1, oz + CH, m['concrete'])
    # painted lower band on both walls
    band = surf('band', base_fn=noise_tint(lin('#16201d'), lin('#24302b'), 4), toon=0.55, rough=0.6)
    for nm, y0, y1 in (('1', CY1 - 0.006, CY1), ):
        box('band' + nm, ox - 3.15, ox + Lx - 0.05, oy + y0, oy + y1, oz, oz + 1.0, band)
    for nm, a, b in (('a', -3.15, -0.55), ('b', 0.55, 11.55), ('c', 12.55, Lx - 0.05)):
        box('band0' + nm, ox + a, ox + b, oy + CY0, oy + CY0 + 0.006, oz, oz + 1.0, band)
    # elevator jamb
    for s in (-1, 1): box('jamb%d' % s, ox + s * 0.5 - 0.04, ox + s * 0.5 + 0.04, oy + CY0 - 0.02, oy + CY0 + 0.03, oz, oz + 2.19, m['steel_dk'], 0.0015)
    box('jambtop', ox - 0.54, ox + 0.54, oy + CY0 - 0.02, oy + CY0 + 0.03, oz + 2.15, oz + 2.21, m['steel_dk'], 0.0015)
    # pipes + cable tray
    cyl_between('pipe1', (ox - 3.2, oy + 2.36, oz + 2.5), (ox + Lx, oy + 2.36, oz + 2.5), 0.07, m['pipe'], outline=0.003)
    cyl_between('pipe2', (ox - 3.2, oy + 2.18, oz + 2.56), (ox + Lx, oy + 2.18, oz + 2.56), 0.04, m['pipe'], outline=0.003)
    box('tray', ox - 3.2, ox + Lx, oy + 1.0, oy + 1.3, oz + 2.55, oz + 2.57, m['housing'], 0.002)
    for x in np.arange(-2.5, Lx, 2.0):
        box('clamp%.1f' % x, ox + x, ox + x + 0.03, oy + 2.1, oy + CY1, oz + 2.42, oz + 2.62, m['housing'])
    # side doors (closed, recessed)
    for k, (x, w) in enumerate(((4.0, 1), (7.4, 0), (17.2, 1), (21.0, 0))):
        y = oy + (CY1 - 0.03 if w else CY0 + 0.03)
        box('sdoor%d' % k, ox + x - 0.45, ox + x + 0.45, y - 0.03, y + 0.03, oz, oz + 2.05, m['door'], 0.002)
        box('sfrm%d' % k, ox + x - 0.5, ox + x + 0.5, y - 0.04, y + 0.04, oz + 2.05, oz + 2.12, m['housing'], 0.002)
    # control room door: half open into the room, faint CRT glow inside
    leaf = box('ctrl_leaf', 0, 0.88, -0.045, 0, 0, 2.06, m['door'], 0.002)
    leaf.matrix_world = Matrix.Translation((ox + 11.62, oy + CY0 - 0.05, oz)) @ Matrix.Rotation(math.radians(-58), 4, 'Z')
    box('ctrl_room_b', ox + 10.5, ox + 14.0, oy - 2.5, oy - 2.4, oz, oz + 2.6, m['concrete_dk'])
    box('ctrl_room_f', ox + 10.5, ox + 14.0, oy - 2.5, oy + CY0 - 0.1, oz - 0.1, oz, m['floor_wet'])
    box('ctrl_room_c', ox + 10.5, ox + 14.0, oy - 2.5, oy + CY0 - 0.1, oz + 2.6, oz + 2.7, m['concrete_dk'])
    for nm, x in (('l', 10.5), ('r', 14.0)): box('ctrl_room_' + nm, ox + x - 0.05, ox + x, oy - 2.5, oy + CY0 - 0.1, oz, oz + 2.6, m['concrete_dk'])
    g = light('ctrl_glow', 'POINT', (0.45, 0.85, 0.8), 6.0, 0.3, loc=(ox + 12.4, oy - 1.4, oz + 1.0))
    # flag sign «اتاق کنترل», double sided, sticking out of the wall above the door
    sx = ox + 11.45; sz = oz + 2.3
    box('fsign', sx - 0.012, sx + 0.012, oy + CY0, oy + CY0 + 0.56, sz - 0.11, sz + 0.11, m['housing'], 0.0015)
    sm = label_mat('sign_ctrl', 'control.png', lin('#d9d4c4'), lin('#111111'), toon=0.45, rough=0.5)
    quad('fsign_a', (sx - 0.013, oy + CY0 + 0.28, sz), (0, -1, 0), (0, 0, 1), 0.52, 0.163, sm)
    quad('fsign_b', (sx + 0.013, oy + CY0 + 0.28, sz), (0, 1, 0), (0, 0, 1), 0.52, 0.163, sm)
    box('fsign_arm', sx - 0.006, sx + 0.006, oy + CY0, oy + CY0 + 0.6, sz + 0.11, sz + 0.13, m['steel_dk'])
    # emergency lights
    RL = []
    for k, (x, w) in enumerate(REDS):
        st = red_state.get(k, 1.0)
        y = oy + (CY1 if w else CY0); s = -1 if w else 1
        box('rh%d' % k, ox + x - 0.14, ox + x + 0.14, min(y, y + s * 0.09), max(y, y + s * 0.09), oz + 2.18, oz + 2.32, m['housing'], 0.0015)
        lens = box('rl%d' % k, ox + x - 0.11, ox + x + 0.11, min(y + s * 0.09, y + s * 0.095), max(y + s * 0.09, y + s * 0.095), oz + 2.2, oz + 2.3,
                   m['red_lens'] if st > 0.05 else m['red_dead'])
        if st > 0.05:
            if st < 0.99:
                mm = flat_emit('red_dim%d' % k, (1.0, 0.07, 0.04), 9.0 * st); lens.data.materials[0] = mm
            l = light('red%d' % k, 'POINT', (1.0, 0.05, 0.025), 32.0 * st, 0.05, loc=(ox + x, y + s * 0.2, oz + 2.18)); RL.append(l)
    # «طبقه صفر» painted on the wall opposite the elevator
    wm = label_mat('wall_zero', 'wall_zero.png', (0.5, 0.5, 0.5), lin('#cfc8b6'), alpha_bg=True, toon=0.6, rough=0.85)
    quad('wall_zero', (ox + 0.75, oy + CY1 - 0.008, oz + 1.62), (1, 0, 0), (0, 0, 1), 1.35, 1.35 * 383 / 1219, wm)
    return RL

def red_glow_world():
    sc = G['sc']; sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.004, 0.002, 0.002, 1)

def scene2():
    reset(); m = mats(); E = build_elevator(doors_open=1.0); build_corridor(red_state={3: 0.0, 5: 0.25})
    set_display(E, 0); red_glow_world()
    compositor(fog=(0.03, 0.006, 0.006), fog_amt=0.35, mist=(3.0, 18.0))
    def state(t, still=True):
        Cm = set_cam((-0.12, 0.30, 1.60), (1.25, 2.62, 1.40), roll=-1.0, lens=20, focus=2.4, fstop=4.0)
        # right hand reaching toward the doors (they opened before it got there)
        pose_arm('R', (0.08, -0.17, -0.45), (-0.15, 0.55, -0.82), (-0.3, 0.85, 0.4), hp(fl=-8.0, tw=-15.0, sp=0.3), Cm)
        pose_arm('L', (0.15, -0.31, -0.40), (-0.2, 0.6, -0.75), (-0.5, 0.5, 0.7), hp(ci=0.2, cm=0.3, cr=0.38, cp=0.45, fl=8.0), Cm)
        skin_lights(Cm, Cm @ Vector((0, -0.3, -0.5)), rim_col=(1.0, 0.12, 0.06), rim=0.9)
        return dict()
    return state

def scene3():
    reset(); m = mats(); E = build_elevator(doors_open=1.0, lit=1.0); build_corridor(red_state={3: 0.0, 5: 0.25})
    set_display(E, 0); red_glow_world()
    build_creature(Vector((9.0, 1.80, 0)), (-1, 0), thick=1.7)
    cb = light('cr_back', 'POINT', (1.0, 0.10, 0.05), 22.0, 0.3, loc=(11.0, 1.7, 2.45)); cb.visible_glossy = False
    light('cr_far', 'AREA', (1.0, 0.14, 0.07), 40.0, 1.6, loc=(24.0, 1.72, 1.4)); cf = G['sc'].objects['cr_far']; cf.rotation_euler = (0, math.radians(90), 0); cf.visible_glossy = False
    compositor(fog=(0.035, 0.007, 0.007), fog_amt=0.6, mist=(2.0, 17.0))
    def state(t, still=True):
        Cm = set_cam((0.05, 1.50, 1.58), (9.0, 1.80, 1.28), roll=1.5, lens=30, focus=9.0, fstop=4.0)
        pose_arm('R', (0.09, -0.17, -0.50), (-0.25, 0.8, -0.5), (0.1, 0.25, 1.0), hp(ci=0.06, cm=0.1, cr=0.16, cp=0.22, sp=0.42, fl=-14.0), Cm)
        pose_arm('L', (0.10, -0.20, -0.48), (-0.28, 0.78, -0.5), (0.15, 0.25, 1.0), hp(ci=0.1, cm=0.14, cr=0.2, cp=0.26, sp=0.38, fl=-10.0), Cm)
        skin_lights(Cm, Cm @ Vector((0, -0.35, -0.4)), rim_col=(1.0, 0.12, 0.06), rim=1.0)
        return dict()
    return state

def scene4():
    reset(); m = mats(); E = build_elevator(doors_open=0.0, lit=0.0)
    # lights behind her (x < 7) are already off
    build_corridor(red_state={0: 0, 1: 0, 2: 0, 3: 0.0, 5: 0.6})
    red_glow_world()
    compositor(fog=(0.03, 0.006, 0.006), fog_amt=0.55, mist=(1.5, 16.0))
    sc = G['sc']; sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.6
    cam = G['CAM']
    def pose_at(tt):
        bob = 0.025 * math.sin(tt * 2 * math.pi * 2.6); sway = 0.012 * math.sin(tt * 2 * math.pi * 1.3)
        eye = Vector((6.6 + 4.2 * tt, 1.85 + sway, 1.52 + bob))
        Cm = set_cam(eye, eye + Vector((7.0, -0.25, -0.08)), roll=4.0 + 2.0 * math.sin(tt * 2 * math.pi * 1.3), lens=20, focus=4.0, fstop=4.0)
        sw = math.sin(tt * 2 * math.pi * 1.3)          # arm swing phase
        p = hp(ci=0.5, cm=0.58, cr=0.64, cp=0.7, th=0.4, tha=0.35, sp=0.08, fl=4.0)
        pose_arm('R', (0.12 - 0.03 * sw, -0.22 + 0.06 * sw, -0.42 - 0.06 * sw), (-0.3, 0.75 - 0.15 * sw, -0.6), (-0.6, 0.2, 0.75), p, Cm,
                 shoulder=(0.20, -0.26, 0.14))
        return Cm
    def key(fr):
        cam.keyframe_insert('location', frame=fr); cam.keyframe_insert('rotation_quaternion', frame=fr)
        arm = G['armR'][0]; arm.keyframe_insert('location', frame=fr); arm.keyframe_insert('rotation_quaternion', frame=fr); arm.keyframe_insert('scale', frame=fr)
        for pb in arm.pose.bones: pb.keyframe_insert('rotation_quaternion', frame=fr)
        cap = G['armR_up']; cap.keyframe_insert('location', frame=fr); cap.keyframe_insert('rotation_euler', frame=fr); cap.keyframe_insert('scale', frame=fr)
    def state(t, still=True):
        t0 = 0.30   # arm mid forward swing -> fast
        for d, fr in ((-0.5, 9.5), (0.5, 10.5), (0.0, 10)):
            Cm = pose_at(t0 + d / 24.0)
            if 'SKL' not in G: skin_lights(Cm, Cm @ Vector((0.1, -0.35, -0.45)), rim_col=(1.0, 0.12, 0.06), rim=1.0)
            # decompose matrices into keyable channels
            for o in (cam, G['armR'][0], G['armR_up']):
                mw = o.matrix_world.copy(); o.rotation_mode = 'QUATERNION' if o is not G['armR_up'] else 'XYZ'
                loc, rot, scl = mw.decompose(); o.location = loc; o.scale = scl
                if o.rotation_mode == 'QUATERNION': o.rotation_quaternion = rot
                else: o.rotation_euler = rot.to_euler()
            key(fr)
        sc.frame_set(10)
        move_skin_lights(cam.matrix_world, cam.matrix_world @ Vector((0.1, -0.35, -0.45)))
        return dict()
    return state

# ---------------------------------------------------------------- scene 5: control room, three CRT CCTV monitors
def crt_feed(src_png, label_png, out_png, seed):
    """CCTV look in numpy (inside Blender): mono green-grey, contrast, scanlines, noise, vignette, Persian camera label + rec dot"""
    im = bpy.data.images.load(src_png); W, H = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)[..., :3]
    lum = (a[..., 0] * 0.3 + a[..., 1] * 0.59 + a[..., 2] * 0.11)
    lum = lum / max(np.percentile(lum, 99.5), 1e-3)
    lum = np.clip((lum ** 0.7) * 1.05, 0, 1)
    rng = np.random.RandomState(seed)
    lum = lum + (rng.rand(H, W) - 0.5) * 0.10
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    lum *= 0.80 + 0.20 * (np.sin(yy * math.pi / 1.5) ** 2)
    r2 = ((xx / W - 0.5) * 2) ** 2 + ((yy / H - 0.5) * 2) ** 2
    lum *= np.clip(1 - 0.35 * r2, 0.2, 1)
    out = np.stack([lum * 0.78, lum * 0.98, lum * 0.88], -1)
    def paste(png, x0, y0, hpx, col):
        li = bpy.data.images.load(os.path.join(TEX, png)); lw, lh = li.size
        la = np.array(li.pixels[:], dtype=np.float32).reshape(lh, lw, 4)[..., 3]
        wpx = int(hpx * lw / lh); ys = (np.arange(hpx) * lh / hpx).astype(int); xs = (np.arange(wpx) * lw / wpx).astype(int)
        al = la[ys][:, xs][..., None]      # bottom-up rows (Blender pixel order)
        y1 = H - y0; ya = y1 - hpx
        reg = out[ya:y1, x0:x0 + wpx]; out[ya:y1, x0:x0 + wpx] = reg * (1 - al) + np.array(col) * al
    hp = max(14, H // 11)
    paste(label_png, W - int(hp * 3.2) - 8, 6, hp, (0.95, 1.0, 0.95))     # top-right (RTL)
    paste('rec.png', 26, 6, hp, (0.95, 1.0, 0.95))
    cx, cy, rr = 16, H - 6 - hp // 2, max(4, hp // 4)
    out[(xx - cx) ** 2 + (yy - cy) ** 2 < rr * rr] = (1.0, 0.1, 0.08)
    o = bpy.data.images.new(os.path.basename(out_png), W, H); px = np.concatenate([out, np.ones((H, W, 1), np.float32)], -1)
    o.pixels.foreach_set(px.astype(np.float32).ravel()); o.filepath_raw = out_png; o.file_format = 'PNG'; o.save()
    return o

def screen_mat(name, img):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    t = node(nt, 'ShaderNodeTexImage', extension='EXTEND', interpolation='Cubic'); t.image = img
    uv = node(nt, 'ShaderNodeTexCoord'); link(nt, uv.outputs['UV'], t.inputs['Vector'])
    em = node(nt, 'ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.6; link(nt, t.outputs['Color'], em.inputs['Color'])
    gl = node(nt, 'ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.06; gl.inputs['Color'].default_value = (0.5, 0.5, 0.5, 1)
    lw = node(nt, 'ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.12
    mx = node(nt, 'ShaderNodeMixShader'); link(nt, lw.outputs['Fresnel'], mx.inputs[0]); link(nt, em.outputs[0], mx.inputs[1]); link(nt, gl.outputs[0], mx.inputs[2])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, mx.outputs[0], o.inputs['Surface'])
    return m

def build_room(o=(0, 0, 0)):
    m = mats(); ox, oy, oz = o
    box('r_floor', ox - 2, ox + 2, oy - 2.2, oy + 1.7, oz - 0.1, oz, m['floor_wet'])
    box('r_ceil', ox - 2, ox + 2, oy - 2.2, oy + 1.7, oz + 2.6, oz + 2.7, m['concrete_dk'])
    box('r_wf', ox - 2, ox + 2, oy + 1.6, oy + 1.7, oz, oz + 2.6, m['concrete'])
    box('r_wb', ox - 2, ox + 2, oy - 2.2, oy - 2.1, oz, oz + 2.6, m['concrete'])
    box('r_wl', ox - 2.0, ox - 1.9, oy - 2.2, oy + 1.7, oz, oz + 2.6, m['concrete'])
    box('r_wr', ox + 1.9, ox + 2.0, oy - 2.2, oy + 1.7, oz, oz + 2.6, m['concrete'])
    box('desk', ox - 1.5, ox + 1.5, oy + 0.95, oy + 1.6, oz + 0.72, oz + 0.77, m['wood'], 0.002, bevel=0.004)
    box('desk_front', ox - 1.5, ox + 1.5, oy + 1.0, oy + 1.04, oz + 0.05, oz + 0.72, m['housing'], 0.002)
    box('keyboard', ox - 0.16, ox + 0.16, oy + 0.95, oy + 1.07, oz + 0.77, oz + 0.795, m['plastic_dk'], 0.0012, bevel=0.004)
    box('papers', ox + 0.55, ox + 0.85, oy + 0.98, oy + 1.18, oz + 0.77, oz + 0.775, surf('paper', base=lin('#4f4b43'), toon=0.6, rough=0.9), 0.001)
    box('rack', ox + 1.45, ox + 1.9, oy - 0.2, oy + 0.6, oz, oz + 1.9, m['housing'], 0.002)
    for k in range(7):
        box('rack_u%d' % k, ox + 1.44, ox + 1.45, oy - 0.15, oy + 0.55, oz + 0.3 + k * 0.22, oz + 0.45 + k * 0.22, m['plastic_dk'], 0.001)
        led = box('led%d' % k, ox + 1.435, ox + 1.44, oy + 0.45, oy + 0.47, oz + 0.38 + k * 0.22, oz + 0.40 + k * 0.22,
                  flat_emit('led%d' % k, (0.2, 1.0, 0.3) if k % 3 else (1.0, 0.25, 0.05), 4.0))
    chair = box('chair_seat', ox - 0.25, ox + 0.25, oy + 0.25, oy + 0.7, oz + 0.45, oz + 0.52, m['plastic_dk'], 0.002)
    box('chair_back', ox - 0.24, ox + 0.24, oy + 0.2, oy + 0.26, oz + 0.52, oz + 1.0, m['plastic_dk'], 0.002)
    cyl_between('cable', (ox - 1.5, oy + 1.55, oz + 0.76), (ox - 1.5, oy + 1.55, oz + 0.0), 0.01, m['housing'])
    # door + red light above it on the back wall (behind her)
    box('r_door', ox - 0.45, ox + 0.45, oy - 2.1, oy - 2.05, oz, oz + 2.05, m['door'], 0.002)
    box('r_redbox', ox - 0.08, ox + 0.08, oy - 2.1, oy - 2.02, oz + 2.15, oz + 2.27, m['red_lens'])
    light('r_red', 'POINT', (1.0, 0.05, 0.025), 20.0, 0.05, loc=(ox, oy - 1.9, oz + 2.2))
    light('r_fill', 'AREA', (0.7, 0.8, 1.0), 6.0, 1.2, loc=(ox, oy - 0.3, oz + 2.55))
    # three CRTs
    MON = []
    box('shelf', ox - 0.62, ox + 0.62, oy + 1.08, oy + 1.6, oz + 1.20, oz + 1.24, m['wood'], 0.002)
    for nm, x in (('l', -0.6), ('r', 0.58)): box('shelfleg' + nm, ox + x, ox + x + 0.03, oy + 1.5, oy + 1.55, oz + 0.77, oz + 1.2, m['housing'])
    for i, (x, zb_) in enumerate(((-0.27, 1.24), (0.27, 1.24), (0.0, 0.77))):
        cx = ox + x; fy = oy + 1.12; zb = oz + zb_
        box('crt%d' % i, cx - 0.24, cx + 0.24, fy, fy + 0.40, zb + 0.02, zb + 0.44, m['plastic'], 0.0022, bevel=0.015)
        box('crtb%d' % i, cx - 0.17, cx + 0.17, fy + 0.38, fy + 0.52, zb + 0.08, zb + 0.38, m['plastic'], 0.002, bevel=0.01)
        box('crtbez%d' % i, cx - 0.21, cx + 0.21, fy - 0.012, fy, zb + 0.06, zb + 0.39, m['plastic_dk'], 0.0015)
        def fn(u, v, cx=cx, fy=fy, zb=zb):
            X = (u - 0.5) * 0.36; Z = (v - 0.5) * 0.28
            return (cx + X, fy - 0.014 - 0.012 * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2), zb + 0.225 + Z)
        scr = grid_obj('screen%d' % i, 16, 12, fn, None)
        # flip so the front (normal) faces -y
        L = light('crtl%d' % i, 'AREA', (0.5, 0.9, 0.85), 3.0, 0.36, loc=(cx, fy - 0.08, zb + 0.225)); aim(L, (0, -1, -0.2))
        MON.append((scr, L))
    return MON

def scene5():
    reset(); m = mats()
    OUT = os.environ.get('OUTDIR', '/tmp')
    # CCTV source world: elevator + corridor far away, the room at origin with the shadow standing behind her spot
    E = build_elevator(o=(100, 0, 0), doors_open=0.0); set_display(E, 0)
    build_corridor(o=(100, 0, 0), red_state={3: 0.0, 5: 0.25})
    MON = build_room()
    cr = build_creature(Vector((0.15, -0.75, 0)), (0, 1), h=2.3, thick=1.6)
    sc = G['sc']; cam = G['CAM']
    feeds = []
    sc.render.resolution_x, sc.render.resolution_y = 320, 240; samp0 = sc.cycles.samples; sc.cycles.samples = 16
    cam.data.dof.use_dof = False; sc.use_nodes = False
    fl_ = light('feedfill', 'POINT', (0.9, 0.9, 1.0), 40.0, 0.3, loc=(0.1, -1.7, 2.1))
    ft = time.time()
    for i, (eye, tgt, lens) in enumerate((((97.3, 1.45, 2.42), (110, 1.8, 1.1), 18), ((100.7, -0.7, 2.25), (99.7, 0.5, 0.8), 14),
                                          ((1.75, 1.45, 2.45), (-0.4, -0.9, 0.9), 14))):
        set_cam(eye, tgt, lens=lens)
        sc.render.filepath = os.path.join(OUT, 'feed_src%d.png' % i); bpy.ops.render.render(write_still=True)
        feeds.append(crt_feed(sc.render.filepath, 'cam%d.png' % (i + 1), os.path.join(OUT, 'feed%d.png' % i), i))
    G['feed_s'] = round(time.time() - ft, 1)
    bpy.data.objects.remove(fl_)
    sc.render.resolution_x, sc.render.resolution_y = CFG['RX'], CFG['RY']; sc.cycles.samples = samp0; cam.data.dof.use_dof = True
    cr.hide_render = True
    for (s_, L), f in zip(MON, feeds): s_.data.materials.append(screen_mat('scr_' + f.name, f))
    compositor(fog_amt=0.0)
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.003, 0.004, 0.005, 1)
    def state(t, still=True):
        Cm = set_cam((0.0, 0.08, 1.42), (0.0, 1.12, 1.12), roll=0.0, lens=19, focus=1.05, fstop=3.2)
        pf = hp(ci=0.08, cm=0.1, cr=0.14, cp=0.18, th=0.15, tha=0.6, sp=0.32, fl=-4.0)
        pose_w('R', (0.26, 0.98, 0.80), (0.12, 1.0, -0.06), (0, 0, 1), pf, Cm, shoulder=(0.18, -0.32, 0.06))
        pose_w('L', (-0.28, 1.0, 0.80), (-0.10, 1.0, -0.06), (0, 0, 1), dict(pf, sp=0.3, th=0.2), Cm, shoulder=(0.18, -0.32, 0.06))
        skin_lights(Cm, Vector((0, 1.05, 0.8)), rim_col=(0.5, 0.95, 0.85), rim=0.9)
        return dict(feed_s=G['feed_s'])
    return state

# ---------------------------------------------------------------- scene 6: the fork — «خروج» stairwell left, dark «طبقه منفی یک» corridor right
def scene6():
    reset(); m = mats()
    W0 = 3.0
    box('f_floor', -2.3, 2.3, -1.5, W0, -0.1, 0, m['floor_wet'])
    box('f_ceil', -2.3, 2.3, -1.5, W0 + 0.2, 2.8, 2.9, m['concrete_dk'])
    box('f_wl', -2.3, -2.2, -1.5, W0, 0, 2.8, m['concrete']); box('f_wr', 2.2, 2.3, -1.5, W0, 0, 2.8, m['concrete'])
    for nm, a, b in (('a', -2.2, -1.9), ('b', -0.45, 0.45), ('c', 1.9, 2.2)): box('f_front' + nm, a, b, W0, W0 + 0.2, 0, 2.8, m['concrete'])
    for nm, a, b in (('l', -1.9, -0.45), ('r', 0.45, 1.9)): box('f_lint' + nm, a, b, W0, W0 + 0.2, 2.25, 2.8, m['concrete'])
    pale = surf('pale', base_fn=noise_tint(lin('#8a9690'), lin('#a8b2aa'), 3), toon=0.6, rough=0.8)
    # stairwell (left): stairs up along +y, pale walls, cold fluorescent tube
    box('s_floor', -1.9, -0.45, W0, W0 + 1.2, -0.1, 0, m['concrete'])
    for k in range(14):
        box('step%d' % k, -1.9, -0.45, W0 + 0.6 + k * 0.28, W0 + 6.0, 0, 0.17 * (k + 1), m['concrete'], 0.0015)
    box('s_wl', -2.0, -1.9, W0, W0 + 6, 0, 5.2, pale); box('s_wr', -0.45, -0.35, W0 + 0.2, W0 + 6, 0, 5.2, pale)
    box('s_ceil', -2.0, -0.35, W0, W0 + 6, 4.6, 4.7, pale); box('s_end', -2, -0.35, W0 + 4.6, W0 + 4.7, 0, 5.2, pale)
    cyl_between('s_rail', (-1.82, W0 + 0.6, 0.95), (-1.82, W0 + 4.6, 0.95 + 0.17 * 14.3), 0.02, m['chrome'], outline=0.0015)
    tube = cyl_between('s_tube', (-1.6, W0 + 1.3, 2.62), (-0.75, W0 + 1.3, 2.62), 0.018, flat_emit('tube', (0.85, 0.95, 1.0), 12.0))
    light('s_light', 'AREA', (0.82, 0.93, 1.0), 70.0, 0.9, loc=(-1.17, W0 + 1.3, 2.55)).data.shape = 'RECTANGLE'
    light('s_light2', 'POINT', (0.82, 0.93, 1.0), 40.0, 0.2, loc=(-1.17, W0 + 3.4, 3.6))
    # exit sign: green box, white Persian text, lit
    box('ex_box', -1.62, -0.72, W0 - 0.1, W0, 2.3, 2.62, m['housing'], 0.0015)
    em = label_mat('exit', 'exit.png', (0.01, 0.30, 0.10), (0.95, 1.0, 0.95), emit_ink=5.0, emit_bg=0.8, toon=0.3)
    quad('ex_q', (-1.17, W0 - 0.101, 2.46), (1, 0, 0), (0, 0, 1), 0.86, 0.29, em)
    light('ex_glow', 'POINT', (0.2, 1.0, 0.45), 4.0, 0.1, loc=(-1.17, W0 - 0.35, 2.45))
    # right: dark corridor going deep, one dying red light far away
    box('d_floor', 0.45, 1.9, W0, W0 + 16, -0.1, 0, m['floor_wet'])
    box('d_ceil', 0.45, 1.9, W0, W0 + 16, 2.4, 2.5, m['concrete_dk'])
    box('d_wl', 0.35, 0.45, W0 + 0.2, W0 + 16, 0, 2.4, m['concrete_dk']); box('d_wr', 1.9, 2.0, W0, W0 + 16, 0, 2.4, m['concrete_dk'])
    box('d_end', 0.45, 1.9, W0 + 16, W0 + 16.1, 0, 2.4, m['concrete_dk'])
    box('d_red', 1.85, 1.9, W0 + 11.0, W0 + 11.2, 2.0, 2.1, flat_emit('dred', (1.0, 0.07, 0.04), 4.0))
    light('d_redl', 'POINT', (1.0, 0.05, 0.025), 6.0, 0.05, loc=(1.7, W0 + 11.1, 2.0))
    cyl_between('d_pipe', (0.6, W0 + 0.2, 2.3), (0.6, W0 + 16, 2.3), 0.05, m['pipe'], outline=0.002)
    # minus-one sign: dark plate, dirty white letters, lit by a caged bulb above
    box('m1_box', 0.55, 1.8, W0 - 0.06, W0, 2.3, 2.62, m['housing'], 0.0015)
    sm = label_mat('minus1', 'minus1.png', lin('#1b1c1e'), lin('#c9c2b0'), emit_ink=0.6, toon=0.5)
    quad('m1_q', (1.175, W0 - 0.061, 2.46), (1, 0, 0), (0, 0, 1), 1.18, 1.18 * 274 / 1277, sm)
    light('m1_bulb', 'SPOT', (1.0, 0.72, 0.45), 30.0, 0.03, loc=(1.175, W0 - 0.35, 2.78)).rotation_euler = (math.radians(30), 0, 0)
    bulb = box('m1_bulbg', 1.155, 1.195, W0 - 0.37, W0 - 0.33, 2.72, 2.76, flat_emit('bulb', (1.0, 0.7, 0.4), 3.0))
    # control-room door frame behind / around the camera + red light over it
    box('cr_jl', -0.62, -0.5, -0.9, -0.8, 0, 2.15, m['steel_dk'], 0.002); box('cr_jr', 0.5, 0.62, -0.9, -0.8, 0, 2.15, m['steel_dk'], 0.002)
    box('cr_hdr', -0.62, 0.62, -0.9, -0.8, 2.1, 2.2, m['steel_dk'], 0.002)
    for nm, a, b in (('a', -2.3, -0.62), ('b', 0.62, 2.3)): box('cr_wall' + nm, a, b, -0.95, -0.85, 0, 2.8, m['concrete'])
    box('cr_wtop', -0.62, 0.62, -0.95, -0.85, 2.2, 2.8, m['concrete'])
    leaf = box('cr_leaf', 0, 1.0, 0, 0.05, 0, 2.08, m['door'], 0.002)
    leaf.matrix_world = Matrix.Translation((0.5, -0.82, 0)) @ Matrix.Rotation(math.radians(70), 4, 'Z')
    light('cr_red', 'POINT', (1.0, 0.05, 0.025), 35.0, 0.05, loc=(0, -0.6, 2.35))
    light('f_dim', 'AREA', (0.75, 0.85, 1.0), 18.0, 0.8, loc=(0.2, 1.3, 2.75))
    G['sc'].world.node_tree.nodes['Background'].inputs[0].default_value = (0.003, 0.003, 0.004, 1)
    compositor(fog=(0.012, 0.012, 0.016), fog_amt=0.45, mist=(3.0, 14.0))
    def state(t, still=True):
        Cm = set_cam((0.0, -0.55, 1.6), (0.0, W0, 1.75), roll=0.0, lens=17, focus=4.0, fstop=4.0)
        # right hand on the edge of the door leaf, left hand on the jamb
        pose_arm('R', (0.13, -0.30, -0.42), (-0.2, 0.7, -0.7), (-0.35, 0.45, 0.8), hp(fl=-6.0), Cm)
        pose_arm('L', (0.16, -0.34, -0.40), (-0.22, 0.68, -0.7), (-0.4, 0.4, 0.8), hp(ci=0.18, cm=0.26, cr=0.34, cp=0.4, fl=2.0), Cm)
        skin_lights(Cm, Cm @ Vector((0, -0.3, -0.5)), rim_col=(1.0, 0.15, 0.08), rim=0.7)
        return dict()
    return state
