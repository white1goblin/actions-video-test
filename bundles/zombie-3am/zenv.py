# zenv.py — new sets for the 3AM zombie sequel, built on top of pov_scene (same helpers, same toon-ish look).
# Layout (metres, world):  bedroom x -1.55..1.45, y -1.35..2.05 (pov2, untouched) + door in the right wall (y 0.95..1.85)
#   main corridor  x 1.50..3.30, y -14..3.5        fluorescent fixtures at x=2.4 every 2.4 m
#   side corridor  x 3.30..12.5, y -10..-8.2       branches off the main corridor at y -10..-8.2
#   security room  x 6.0..10.5, y -13.5..-10.0     glass window x 6.4..8.6, door x 9.0..9.9, lock panel at x 10.15
#   stairwell      x 12.5..16.5, y -11.5..-6.0     door in wall x=12.5 (y -9.55..-8.65) with a dark glass panel
#   street         z = -7 (3rd floor), y 6..70 beyond the bedroom window
import bpy, math, numpy as np
from mathutils import Vector, Matrix
from pov_scene import *          # sc, MAT, box, surf, flat_emit, light, aim, lin, camera_only, plane, lathe, cyl, add_outline, node, link, mth, sep, comb, val, LT

ENV = {}          # name -> object
FLUO = []         # (emissive obj, area light, base energy)
RED = []          # emergency lights
NEW = []          # every new mesh (added to the glow receiver collection)
def reg(o):
    NEW.append(o); return o
def B(name, x0, x1, y0, y1, z0, z1, mat, outline=0.0, bevel=0.0):
    o = box(name, x0, x1, y0, y1, z0, z1, mat, outline, bevel); ENV[name] = o; return reg(o)

# ------------------------------------------------------------------ materials
def tiles_fn(c1, c2, scale=2.2):
    def f(nt):
        tc = node(nt, 'ShaderNodeTexCoord'); ch = node(nt, 'ShaderNodeTexChecker'); ch.inputs['Scale'].default_value = scale
        ch.inputs['Color1'].default_value = (*c1, 1); ch.inputs['Color2'].default_value = (*c2, 1)
        link(nt, tc.outputs['Object'], ch.inputs['Vector'])
        nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; link(nt, tc.outputs['Object'], nz.inputs['Vector'])
        mx = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY'); mx.inputs[0].default_value = 0.35
        link(nt, ch.outputs['Color'], mx.inputs[6]); link(nt, nz.outputs['Color'], mx.inputs[7]); return mx.outputs[2]
    return f
def grime_fn(c1, c2, scale=1.6):
    def f(nt):
        tc = node(nt, 'ShaderNodeTexCoord'); nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 6
        link(nt, tc.outputs['Object'], nz.inputs['Vector'])
        r = node(nt, 'ShaderNodeValToRGB'); r.color_ramp.elements[0].position = 0.4; r.color_ramp.elements[1].position = 0.7
        r.color_ramp.elements[0].color = (*c1, 1); r.color_ramp.elements[1].color = (*c2, 1)
        link(nt, nz.outputs['Fac'], r.inputs[0]); return r.outputs[0]
    return f
MAT['cwall'] = surf('cwall', base_fn=grime_fn(lin('#8b8f86'), lin('#6f7368')), toon=0.6, rough=0.85, spec=0.15)
MAT['cwain'] = surf('cwain', base_fn=grime_fn(lin('#4c5a58'), lin('#3c4645')), toon=0.55, rough=0.6, spec=0.3)
MAT['cfloor'] = surf('cfloor', base_fn=tiles_fn(lin('#6a6660'), lin('#5c5852'), 1.6), toon=0.4, rough=0.35, spec=0.5)
MAT['cceil'] = surf('cceil', base=lin('#8e9090'), toon=0.6, rough=0.95, spec=0.05)
MAT['door'] = surf('doorm', base_fn=wood_fn(lin('#6b5038'), lin('#5a422e'), 3.0, (0.2, 1, 1)), toon=0.5, rough=0.45, spec=0.35)
MAT['adoor'] = surf('adoor', base=lin('#4a3a30'), toon=0.5, rough=0.5, spec=0.3)
MAT['metal_d'] = surf('metal_d', base=lin('#4b5158'), toon=0.35, rough=0.35, spec=0.7)
MAT['steel'] = surf('steel', base=lin('#9aa1a8'), toon=0.3, rough=0.2, spec=0.9)
MAT['fixture'] = surf('fixture', base=lin('#c8c8c4'), toon=0.5, rough=0.5, spec=0.3)
MAT['red_case'] = surf('red_case', base=lin('#5a1010'), toon=0.4, rough=0.4, spec=0.5)
MAT['concrete'] = surf('concrete', base_fn=grime_fn(lin('#6c6c6a'), lin('#55524e'), 2.5), toon=0.55, rough=0.9, spec=0.1)
MAT['asphalt'] = surf('asphalt', base_fn=grime_fn(lin('#26272a'), lin('#1b1c1e'), 0.4), toon=0.4, rough=0.6, spec=0.35)
MAT['curb'] = surf('curb', base=lin('#5a5a58'), toon=0.5, rough=0.9, spec=0.1)
MAT['tyre'] = surf('tyre', base=lin('#141414'), toon=0.4, rough=0.7, spec=0.2)
MAT['carglass'] = surf('carglass', base=lin('#0c1014'), toon=0.2, rough=0.08, spec=0.9)
MAT['monitor'] = flat_emit('monitor', (0.35, 0.55, 0.75), 1.6)
MAT['led_r'] = flat_emit('led_r', (1.0, 0.06, 0.04), 8.0)
MAT['led_g'] = flat_emit('led_g', (0.1, 1.0, 0.25), 0.0)
MAT['fluo'] = flat_emit('fluo', (0.92, 0.97, 1.0), 6.0)
MAT['redlamp'] = flat_emit('redlamp', (1.0, 0.08, 0.04), 0.0)
MAT['exit'] = flat_emit('exitsign', (0.15, 0.9, 0.35), 2.0)
MAT['keypad'] = surf('keypad', base=lin('#202428'), toon=0.3, rough=0.3, spec=0.7)
def facade_mat(name, base_c, seed):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = node(nt, 'ShaderNodeTexCoord'); x, y, z = sep(nt, tc.outputs['Object'])
    bx = node(nt, 'ShaderNodeTexBrick'); bx.inputs['Scale'].default_value = 1.0
    gx = mth(nt, 'FRACT', mth(nt, 'MULTIPLY', x, 0.42)); gz = mth(nt, 'FRACT', mth(nt, 'MULTIPLY', z, 0.32))
    win = mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', mth(nt, 'GREATER_THAN', gx, 0.25), mth(nt, 'LESS_THAN', gx, 0.75)),
              mth(nt, 'MULTIPLY', mth(nt, 'GREATER_THAN', gz, 0.3), mth(nt, 'LESS_THAN', gz, 0.8)))
    wn = node(nt, 'ShaderNodeTexWhiteNoise', noise_dimensions='2D')
    link(nt, comb(nt, mth(nt, 'FLOOR', mth(nt, 'ADD', mth(nt, 'MULTIPLY', x, 0.42), seed)), mth(nt, 'FLOOR', mth(nt, 'MULTIPLY', z, 0.32)), 0), wn.inputs['Vector'])
    lit = mth(nt, 'MULTIPLY', win, mth(nt, 'GREATER_THAN', wn.outputs['Value'], 0.9))
    pb = node(nt, 'ShaderNodeBsdfPrincipled'); pb.inputs['Base Color'].default_value = (*base_c, 1); pb.inputs['Roughness'].default_value = 0.9
    dark = node(nt, 'ShaderNodeMix', data_type='RGBA'); link(nt, win, dark.inputs[0]); dark.inputs[6].default_value = (*base_c, 1); dark.inputs[7].default_value = (0.01, 0.012, 0.016, 1)
    link(nt, dark.outputs[2], pb.inputs['Base Color'])
    em = node(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.62, 0.32, 1); link(nt, mth(nt, 'MULTIPLY', lit, 1.6), em.inputs['Strength'])
    ad = node(nt, 'ShaderNodeAddShader'); link(nt, pb.outputs[0], ad.inputs[0]); link(nt, em.outputs[0], ad.inputs[1])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, ad.outputs[0], o.inputs['Surface']); return m
def dark_glass_mat(name, refl=0.85, tint=(0.03, 0.04, 0.05), rough=0.02, trans=0.18):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    gl = node(nt, 'ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = rough; gl.inputs['Color'].default_value = (refl, refl, refl, 1)
    tr = node(nt, 'ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (*tint, 1)
    fr = node(nt, 'ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.5
    f2 = mth(nt, 'ADD', mth(nt, 'MULTIPLY', fr.outputs[0], 1.0 - trans), trans * 0.0 + (1.0 - trans) * 0.35, clamp=True)
    mx = node(nt, 'ShaderNodeMixShader'); link(nt, f2, mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, gl.outputs[0], mx.inputs[2])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, mx.outputs[0], o.inputs['Surface']); return m
def clear_glass_mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    gl = node(nt, 'ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.03
    tr = node(nt, 'ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (0.9, 0.95, 0.95, 1)
    fr = node(nt, 'ShaderNodeLayerWeight'); fr.inputs['Blend'].default_value = 0.12
    smudge = node(nt, 'ShaderNodeTexNoise'); smudge.inputs['Scale'].default_value = 7.0
    f = mth(nt, 'ADD', mth(nt, 'MULTIPLY', fr.outputs['Fresnel'], 0.8), mth(nt, 'MULTIPLY', smudge.outputs['Fac'], 0.06), clamp=True)
    mx = node(nt, 'ShaderNodeMixShader'); link(nt, f, mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, gl.outputs[0], mx.inputs[2])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, mx.outputs[0], o.inputs['Surface']); return m
MAT['secglass'] = clear_glass_mat('secglass')
MAT['stairglass'] = dark_glass_mat('stairglass')

# ------------------------------------------------------------------ bedroom door (right wall), replaces pov2 'wallR'
DY0, DY1, DZ = 0.95, 1.85, 2.10
w = bpy.data.objects.get('wallR')
if w: bpy.data.objects.remove(w)
B('wallR_a', 1.45, 1.5, -1.35, DY0, 0, 2.6, MAT['wall']); B('wallR_b', 1.45, 1.5, DY1, 2.05, 0, 2.6, MAT['wall'])
B('wallR_c', 1.45, 1.5, DY0, DY1, DZ, 2.6, MAT['wall'])
B('wallR_ca', 1.5, 1.505, -1.35, DY0 - 0.06, 0, 2.7, MAT['cwall']); B('wallR_cb', 1.5, 1.505, DY1 + 0.06, 2.1, 0, 2.7, MAT['cwall'])
B('wallR_cc', 1.5, 1.505, DY0 - 0.06, DY1 + 0.06, DZ + 0.06, 2.7, MAT['cwall'])
B('wainR_a', 1.505, 1.52, -1.35, DY0 - 0.06, 0, 0.95, MAT['cwain']); B('wainR_b', 1.505, 1.52, DY1 + 0.06, 2.1, 0, 0.95, MAT['cwain'])
for nm, a in (('dfr_a', (DY0 - 0.06, DY0, 0, DZ + 0.06)), ('dfr_b', (DY1, DY1 + 0.06, 0, DZ + 0.06)), ('dfr_t', (DY0 - 0.06, DY1 + 0.06, DZ, DZ + 0.06))):
    B(nm, 1.42, 1.53, a[0], a[1], a[2], a[3], MAT['wood_d'], outline=0.003)
DOOR_PIV = bpy.data.objects.new('door_piv', None); sc.collection.objects.link(DOOR_PIV); DOOR_PIV.location = (1.47, DY1 - 0.01, 0.0)
leaf = B('door_leaf', -0.02, 0.02, -(DY1 - DY0) + 0.02, 0.0, 0.005, DZ - 0.01, MAT['door'], outline=0.003); leaf.parent = DOOR_PIV
for k, z0 in enumerate((0.25, 1.15)):
    p = B('door_panel%d' % k, -0.03, 0.03, -(DY1 - DY0) + 0.12, -0.12, z0, z0 + 0.7, MAT['wood_d']); p.parent = DOOR_PIV
HANDLE_PIV = bpy.data.objects.new('handle_piv', None); sc.collection.objects.link(HANDLE_PIV); HANDLE_PIV.parent = DOOR_PIV; HANDLE_PIV.location = (-0.03, -(DY1 - DY0) + 0.09, 1.02)
hb = B('handle_rose', -0.012, 0.0, -0.03, 0.03, -0.03, 0.03, MAT['steel']); hb.parent = HANDLE_PIV
hl = B('handle_lever', -0.05, -0.03, -0.012, 0.12, -0.011, 0.011, MAT['steel'], outline=0.0015); hl.parent = HANDLE_PIV; hl.location = (0, -0.0, 0)
def set_door(open_deg, handle_deg=0.0):
    DOOR_PIV.rotation_euler = (0, 0, math.radians(open_deg)); HANDLE_PIV.rotation_euler = (math.radians(handle_deg), 0, 0)

# ------------------------------------------------------------------ main corridor
CX0, CX1, CY0, CY1, CH = 1.50, 3.30, -14.0, 3.5, 2.7
B('c_floor', CX0, CX1, CY0, CY1, -0.05, 0.0, MAT['cfloor'])
B('c_ceil', CX0, CX1, CY0, CY1, CH, CH + 0.05, MAT['cceil'])
B('c_wallE_a', CX1, CX1 + 0.05, -8.2, CY1, 0, CH, MAT['cwall']); B('c_wallE_b', CX1, CX1 + 0.05, CY0, -10.0, 0, CH, MAT['cwall'])
B('c_wallE_c', CX1, CX1 + 0.05, -10.0, -8.2, 2.25, CH, MAT['cwall'])
B('c_wallN', CX0, CX1, CY1, CY1 + 0.05, 0, CH, MAT['cwall']); B('c_wallS', CX0, CX1, CY0 - 0.05, CY0, 0, CH, MAT['cwall'])
# west wall = outside of the bedroom wall + further west wall beyond the bedroom
B('c_wallW_b', 1.5, 1.52, CY0, -1.35, 0, CH, MAT['cwall']); B('c_wallW_c', 1.5, 1.52, 2.1, CY1, 0, CH, MAT['cwall'])
for side, x0, x1 in (('W', 1.52, 1.535), ('E', CX1 - 0.015, CX1)):
    for k, (ya, yb) in enumerate(((CY0, -10.0), (-8.2, CY1)) if side == 'E' else ((CY0, DY0 - 0.06), (DY1 + 0.06, CY1))):
        B('wain%s%d' % (side, k), x0, x1, ya, yb, 0, 0.95, MAT['cwain'])
# other apartment doors (closed) + the end double door
for k, (xw, yc) in enumerate(((1.535, -3.5), (1.535, -7.0), (CX1 - 0.015, -1.5), (CX1 - 0.015, -5.0), (CX1 - 0.015, -12.0), (1.535, -11.5))):
    s = 1 if xw < 2 else -1
    xa, xb = (xw, xw + 0.035) if s > 0 else (xw - 0.035, xw)
    B('adoor%d' % k, xa, xb, yc - 0.45, yc + 0.45, 0, 2.1, MAT['adoor'], outline=0.003)
    hx = xb if s > 0 else xa
    B('adh%d' % k, hx - 0.01, hx + 0.01, yc + 0.3, yc + 0.4, 1.0, 1.03, MAT['steel'])
B('enddoorL', 1.75, 2.38, CY0 + 0.0, CY0 + 0.05, 0, 2.2, MAT['metal_d'], outline=0.003); B('enddoorR', 2.42, 3.05, CY0 + 0.0, CY0 + 0.05, 0, 2.2, MAT['metal_d'], outline=0.003)
B('endwin', 2.0, 2.8, CY0 + 0.05, CY0 + 0.06, 1.4, 1.9, MAT['carglass'])
B('exit_main', 2.2, 2.6, CY0 + 0.06, CY0 + 0.09, 2.35, 2.5, MAT['exit'])

def fixture(name, x, y, along='y', L=1.2):
    if along == 'y':
        B(name + '_h', x - 0.11, x + 0.11, y - L / 2, y + L / 2, CH - 0.06, CH, MAT['fixture'], outline=0.002)
        e = B(name + '_e', x - 0.08, x + 0.08, y - L / 2 + 0.04, y + L / 2 - 0.04, CH - 0.065, CH - 0.055, MAT['fluo'].copy())
    else:
        B(name + '_h', x - L / 2, x + L / 2, y - 0.11, y + 0.11, CH - 0.06, CH, MAT['fixture'], outline=0.002)
        e = B(name + '_e', x - L / 2 + 0.04, x + L / 2 - 0.04, y - 0.08, y + 0.08, CH - 0.065, CH - 0.055, MAT['fluo'].copy())
    camera_only(e)
    L_ = light(name + '_L', 'AREA', (0.88, 0.95, 1.0), 38.0, loc=(x, y, CH - 0.08)); L_.data.shape = 'RECTANGLE'
    L_.data.size, L_.data.size_y = (0.14, L - 0.1) if along == 'y' else (L - 0.1, 0.14)
    FLUO.append((e, L_, 38.0))
def redlamp(name, x, y, z, nrm):
    c = B(name + '_c', x - 0.07, x + 0.07, y - 0.07, y + 0.07, z - 0.05, z + 0.05, MAT['red_case'])
    g = B(name + '_g', x - 0.05, x + 0.05, y - 0.05, y + 0.05, z - 0.06, z - 0.04, MAT['redlamp']); camera_only(g)
    L_ = light(name + '_L', 'POINT', (1.0, 0.07, 0.03), 0.0, 0.05, loc=(x + nrm[0] * 0.12, y + nrm[1] * 0.12, z - 0.08))
    RED.append((g, L_))
for k, y in enumerate(np.arange(2.2, CY0 + 0.5, -2.4)): fixture('cf%d' % k, 2.4, float(y))
for k, y in enumerate((0.0, -4.8, -9.6, -13.0)): redlamp('cr%d' % k, CX0 + 0.1, y, CH - 0.15, (1, 0))

# ------------------------------------------------------------------ side corridor (toward security room + stairwell)
SX0, SX1, SY0, SY1 = CX1, 12.5, -10.0, -8.2
B('s_floor', SX0, SX1, SY0, SY1, -0.05, 0.0, MAT['cfloor']); B('s_ceil', SX0, SX1, SY0, SY1, CH, CH + 0.05, MAT['cceil'])
B('s_wallN', SX0, SX1, SY1, SY1 + 0.05, 0, CH, MAT['cwall'])
B('s_wainN', SX0, SX1, SY1 - 0.015, SY1, 0, 0.95, MAT['cwain'])
# south wall with the security window (x 6.4..8.6, z 0.95..2.05) and door (x 9.0..9.9)
GX0, GX1, GZ0, GZ1 = 6.4, 8.6, 0.95, 2.05
for nm, a in (('s_wS1', (SX0, GX0, 0, CH)), ('s_wS2', (GX0, GX1, 0, GZ0)), ('s_wS3', (GX0, GX1, GZ1, CH)), ('s_wS4', (GX1, 9.0, 0, CH)),
              ('s_wS5', (9.0, 9.9, 2.1, CH)), ('s_wS6', (9.9, SX1, 0, CH))):
    B(nm, a[0], a[1], SY0 - 0.12, SY0, a[2], a[3], MAT['cwall'])
B('s_wainS1', SX0, GX0, SY0, SY0 + 0.015, 0, 0.95, MAT['cwain']); B('s_wainS2', GX1, 9.0, SY0, SY0 + 0.015, 0, 0.95, MAT['cwain'])
B('s_wainS3', 9.9, SX1, SY0, SY0 + 0.015, 0, 0.95, MAT['cwain'])
for nm, a in (('gfr_b', (GX0 - 0.05, GX1 + 0.05, GZ0 - 0.05, GZ0)), ('gfr_t', (GX0 - 0.05, GX1 + 0.05, GZ1, GZ1 + 0.05)),
              ('gfr_l', (GX0 - 0.05, GX0, GZ0, GZ1)), ('gfr_r', (GX1, GX1 + 0.05, GZ0, GZ1))):
    B(nm, a[0], a[1], SY0 - 0.13, SY0 + 0.02, a[2], a[3], MAT['metal_d'], outline=0.002)
SECGLASS = B('secglass', GX0, GX1, SY0 - 0.065, SY0 - 0.055, GZ0, GZ1, MAT['secglass'])
B('gsill', GX0 - 0.05, GX1 + 0.05, SY0 - 0.02, SY0 + 0.12, GZ0 - 0.08, GZ0 - 0.05, MAT['metal_d'])   # pass-through counter
SDOOR = B('secdoor', 9.0, 9.9, SY0 - 0.08, SY0 - 0.03, 0, 2.1, MAT['metal_d'], outline=0.003)
B('secdoor_bar', 9.08, 9.14, SY0 - 0.03, SY0 + 0.02, 0.95, 1.1, MAT['steel'])
# electronic lock panel (corridor side, right of the door)
PANEL = Vector((10.18, SY0 + 0.012, 1.30))
B('panel_body', PANEL.x - 0.075, PANEL.x + 0.075, SY0, SY0 + 0.03, PANEL.z - 0.12, PANEL.z + 0.12, MAT['keypad'], outline=0.002)
for i in range(3):
    for j in range(4):
        B('key%d%d' % (i, j), PANEL.x - 0.05 + i * 0.035 - 0.012, PANEL.x - 0.05 + i * 0.035 + 0.012, SY0 + 0.03, SY0 + 0.036,
          PANEL.z - 0.09 + j * 0.033 - 0.012, PANEL.z - 0.09 + j * 0.033 + 0.012, MAT['steel'])
LED_R = B('led_r', PANEL.x - 0.045, PANEL.x - 0.01, SY0 + 0.03, SY0 + 0.038, PANEL.z + 0.07, PANEL.z + 0.09, MAT['led_r']); camera_only(LED_R)
LED_G = B('led_g', PANEL.x + 0.01, PANEL.x + 0.045, SY0 + 0.03, SY0 + 0.038, PANEL.z + 0.07, PANEL.z + 0.09, MAT['led_g']); camera_only(LED_G)
LT['led'] = light('ledL', 'POINT', (1.0, 0.07, 0.04), 0.15, 0.01, loc=(PANEL.x - 0.03, SY0 + 0.07, PANEL.z + 0.08))
for k, x in enumerate((4.6, 7.0, 9.4, 11.6)): fixture('sf%d' % k, float(x), -9.1, along='x')
for k, x in enumerate((5.5, 11.0)): redlamp('sr%d' % k, float(x), SY1 - 0.1, CH - 0.15, (0, -1))
# stairwell door at the end of the side corridor, with a dark glass panel
B('st_wall_a', SX1, SX1 + 0.12, SY0, -9.55, 0, CH, MAT['cwall']); B('st_wall_b', SX1, SX1 + 0.12, -8.65, SY1, 0, CH, MAT['cwall'])
B('st_wall_c', SX1, SX1 + 0.12, -9.55, -8.65, 2.1, CH, MAT['cwall'])
STDOOR = B('st_door', SX1 + 0.04, SX1 + 0.08, -9.55, -8.65, 0, 2.1, MAT['metal_d'])
STGLASS = B('st_glass', SX1 + 0.035, SX1 + 0.085, -9.38, -8.82, 1.12, 1.92, MAT['stairglass'])
# cut the glass hole: rebuild the door leaf around the glass
bpy.data.objects.remove(STDOOR)
for nm, a in (('st_d1', (-9.55, -9.38, 0, 2.1)), ('st_d2', (-8.82, -8.65, 0, 2.1)), ('st_d3', (-9.38, -8.82, 0, 1.12)), ('st_d4', (-9.38, -8.82, 1.92, 2.1))):
    B(nm, SX1 + 0.04, SX1 + 0.08, a[0], a[1], a[2], a[3], MAT['metal_d'])
B('st_bar', SX1 + 0.08, SX1 + 0.12, -9.45, -8.75, 1.0, 1.06, MAT['steel'])
B('exit_side', SX1 - 0.02, SX1, -9.3, -8.9, 2.25, 2.4, MAT['exit'])

# ------------------------------------------------------------------ security room interior
RX0, RX1, RY0, RY1 = 6.0, 10.5, -13.5, SY0 - 0.12
B('r_floor', RX0, RX1, RY0, RY1, -0.05, 0.0, MAT['cfloor']); B('r_ceil', RX0, RX1, RY0, RY1, CH, CH + 0.05, MAT['cceil'])
B('r_wallS', RX0, RX1, RY0 - 0.05, RY0, 0, CH, MAT['cwall']); B('r_wallW', RX0 - 0.05, RX0, RY0, RY1, 0, CH, MAT['cwall'])
B('r_wallE', RX1, RX1 + 0.05, RY0, RY1, 0, CH, MAT['cwall'])
B('r_desk', 6.3, 8.9, -11.2, -10.55, 0.72, 0.76, MAT['metal_d'], outline=0.003)
for k, x in enumerate((6.6, 7.3, 8.0)):
    B('r_mon%d' % k, x, x + 0.55, -11.05, -11.0, 0.82, 1.18, MAT['keypad'])
    m = B('r_scr%d' % k, x + 0.02, x + 0.53, -10.999, -10.995, 0.84, 1.16, MAT['monitor']); camera_only(m)
B('r_lockers', 9.4, 10.45, -13.45, -12.95, 0, 1.9, MAT['metal_d'], outline=0.003)
B('r_shelf', 6.05, 6.4, -13.4, -11.8, 0, 1.6, MAT['metal_d'], outline=0.003)
LT['sec_mon'] = light('sec_mon', 'AREA', (0.45, 0.65, 0.95), 14.0, loc=(7.6, -10.95, 1.0)); LT['sec_mon'].data.size = 1.6; aim(LT['sec_mon'], (0, 1, 0.1))
LT['sec_lamp'] = light('sec_lamp', 'POINT', (1.0, 0.72, 0.45), 6.0, 0.15, loc=(8.6, -11.6, 2.2))

# ------------------------------------------------------------------ stairwell interior
TX0, TX1, TY0, TY1 = SX1 + 0.12, 16.5, -11.5, -6.0
B('t_floor', TX0, TX1, TY0, TY1, -0.05, 0.0, MAT['concrete']); B('t_ceil', TX0, TX1, TY0, TY1, 5.4, 5.45, MAT['concrete'])
B('t_wallE', TX1, TX1 + 0.05, TY0, TY1, -3.0, 5.4, MAT['concrete']); B('t_wallS', TX0, TX1, TY0 - 0.05, TY0, -3.0, 5.4, MAT['concrete'])
B('t_wallN', TX0, TX1, TY1, TY1 + 0.05, -3.0, 5.4, MAT['concrete'])
for k in range(10):   # flight down (y -7.4..-6.2 band), stepping toward +x
    B('t_dn%d' % k, TX0 + 0.6 + k * 0.28, TX0 + 0.88 + k * 0.28, -7.6, -6.05, -0.17 * (k + 1), -0.17 * k, MAT['concrete'])
for k in range(10):   # flight up
    B('t_up%d' % k, TX0 + 0.6 + k * 0.28, TX0 + 0.88 + k * 0.28, -11.45, -9.95, 0.0, 0.17 * (k + 1), MAT['concrete'])
B('t_rail', TX0 + 0.5, TX1 - 0.4, -7.65, -7.6, 0.9, 0.94, MAT['steel'])
LT['stair'] = light('stairL', 'POINT', (0.75, 0.82, 0.95), 4.0, 0.2, loc=(15.5, -8.5, 4.5))
LT['stair_dn'] = light('stairdn', 'POINT', (1.0, 0.1, 0.05), 0.0, 0.1, loc=(15.8, -6.8, -2.0))

# ------------------------------------------------------------------ street below the bedroom window
ZS = -7.0
STREET = []
def SB(*a, **k):
    o = B(*a, **k); STREET.append(o); return o
SB('st_road', -40, 40, 6.0, 70.0, ZS - 0.1, ZS, MAT['asphalt'])
SB('st_walk_n', -40, 40, 2.2, 6.0, ZS, ZS + 0.15, MAT['curb']); SB('st_walk_s', -40, 40, 22.0, 26.0, ZS, ZS + 0.15, MAT['curb'])
SB('st_facade_own', -40, 40, 2.19, 2.2, ZS, 0.0, MAT['concrete'])
MAT['fac1'] = facade_mat('fac1', lin('#3b3a3d'), 3.0); MAT['fac2'] = facade_mat('fac2', lin('#4a3c34'), 11.0)
for k, (x0, x1, h, m) in enumerate(((-40, -14, 22, 'fac1'), (-14, 2, 16, 'fac2'), (2, 20, 26, 'fac1'), (20, 40, 14, 'fac2'))):
    SB('bld%d' % k, x0, x1, 26.0, 40.0, ZS, ZS + h, MAT[m])
for k in range(13):   # lane dashes
    SB('dash%d' % k, -30 + k * 5, -28 + k * 5, 13.95, 14.05, ZS, ZS + 0.005, MAT['paper'])
LAMPS = []
for k, x in enumerate((-16.0, 0.0, 16.0)):
    SB('pole%d' % k, x - 0.06, x + 0.06, 6.3, 6.42, ZS, ZS + 5.5, MAT['metal_d'])
    SB('arm%d' % k, x - 0.05, x + 0.05, 6.3, 7.6, ZS + 5.4, ZS + 5.5, MAT['metal_d'])
    LAMPS.append(light('slamp%d' % k, 'POINT', (1.0, 0.6, 0.3), 380.0 if k != 1 else 60.0, 0.3, loc=(x, 7.5, ZS + 5.2)))
def car(name, x, y, rot, col, tilt=(0, 0)):
    piv = bpy.data.objects.new(name, None); sc.collection.objects.link(piv); piv.location = (x, y, ZS); piv.rotation_euler = (math.radians(tilt[0]), math.radians(tilt[1]), math.radians(rot))
    mc = surf(name + '_paint', base=col, toon=0.35, rough=0.25, spec=0.7)
    parts = [SB(name + '_body', -2.2, 2.2, -0.9, 0.9, 0.3, 0.95, mc, outline=0.01, bevel=0.08), SB(name + '_cab', -1.1, 1.2, -0.8, 0.8, 0.95, 1.45, mc, outline=0.01, bevel=0.1),
             SB(name + '_win', -1.0, 1.1, -0.82, 0.82, 1.0, 1.4, MAT['carglass'])]
    for i, (wx, wy) in enumerate(((-1.4, -0.85), (1.4, -0.85), (-1.4, 0.85), (1.4, 0.85))):
        t_ = cyl(name + '_w%d' % i, MAT['tyre'], 16, 1, 1); reg(t_); STREET.append(t_)
        t_.scale = (0.33, 0.33, 0.22); t_.rotation_euler = (math.radians(90), 0, 0); t_.location = (wx, wy + (0.11 if wy > 0 else -0.11), 0.33); parts.append(t_)
    for p in parts: p.parent = piv
    return piv
car('car1', -4.5, 11.0, 28, lin('#7a1f1f')); car('car2', -1.6, 12.6, -62, lin('#2c3e5c')); car('car3', 6.5, 16.5, 170, lin('#c9c4b8'), tilt=(0, 78))
car('car4', 13.0, 9.0, 5, lin('#3d4a3a'))
def smoke_mat():
    m = bpy.data.materials.new('smoke'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = node(nt, 'ShaderNodeTexCoord'); x, y, z = sep(nt, tc.outputs['UV'])
    nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 6; link(nt, tc.outputs['Object'], nz.inputs['Vector'])
    dx = mth(nt, 'SUBTRACT', x, 0.5); dz = mth(nt, 'SUBTRACT', z, 0.5)
    r = mth(nt, 'SQRT', mth(nt, 'ADD', mth(nt, 'MULTIPLY', dx, dx), mth(nt, 'MULTIPLY', dz, dz)))
    a = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', 0.5, r, clamp=True), mth(nt, 'SUBTRACT', mth(nt, 'MULTIPLY', nz.outputs['Fac'], 2.2), 0.7, clamp=True))
    a = mth(nt, 'MULTIPLY', a, 1.6, clamp=True)
    df = node(nt, 'ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (0.4, 0.4, 0.42, 1)
    tr = node(nt, 'ShaderNodeBsdfTransparent'); mx = node(nt, 'ShaderNodeMixShader'); o = node(nt, 'ShaderNodeOutputMaterial')
    link(nt, a, mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, df.outputs[0], mx.inputs[2]); link(nt, mx.outputs[0], o.inputs['Surface'])
    return m
MAT['smoke'] = smoke_mat()
SMOKE = []
for k in range(6):
    s_ = plane('smoke%d' % k, -1.5 - k * 0.6, 1.5 + k * 0.6, 0, 3.0 + k * 1.6, MAT['smoke']); reg(s_); STREET.append(s_)
    s_.location = (-3.0 + 0.35 * k + 0.6 * math.sin(k * 1.7), 11.6 + 0.25 * k, ZS + 0.9 + k * 1.1); s_.rotation_euler = (0, math.radians(8 * math.sin(k)), math.radians(12 * math.cos(k * 2.1)))
    SMOKE.append(s_)
LT['fire'] = light('carfire', 'POINT', (1.0, 0.45, 0.15), 120.0, 0.4, loc=(-3.6, 11.5, ZS + 1.2))
STREET_LIGHTS = LAMPS + [LT['fire']]

# ------------------------------------------------------------------ light states
def set_fluo(levels):
    """levels: list of 0..1 per fixture (len FLUO) or a scalar"""
    for i, (e, L_, E) in enumerate(FLUO):
        v = levels if isinstance(levels, (int, float)) else levels[i]
        L_.data.energy = E * v; e.active_material.node_tree.nodes['Emission'].inputs['Strength'].default_value = 6.0 * v + 0.02
def set_red(v):
    for g, L_ in RED: L_.data.energy = 9.0 * v
    MAT['redlamp'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 12.0 * v
def set_bedroom_lights(on):
    for k in ('moon', 'window', 'city'):
        if k in LT: LT[k].hide_render = not on
def set_street(on):
    for o in STREET_LIGHTS: o.hide_render = not on
def set_led(red=1.0, green=0.0):
    MAT['led_r'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 8.0 * red
    MAT['led_g'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 8.0 * green
    LT['led'].data.color = (1.0, 0.07, 0.04) if red >= green else (0.1, 1.0, 0.25); LT['led'].data.energy = 0.15 * max(red, green)

# the palm glow must light the new sets too (pov2 linked it to the bedroom only)
def link_glow(extra=()):
    rx = bpy.data.collections.get('rx_room')
    if rx is None: return
    for o in NEW + list(extra):
        try:
            if o.type in ('MESH', 'CURVE') and o.name not in rx.objects: rx.objects.link(o)
        except (ReferenceError, RuntimeError): pass
