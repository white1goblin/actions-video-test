# ssets.py — the sets of "Only Sound". Each shot process builds only the set it needs (all sets live near the origin).
import bpy
from mathutils import Euler
import math
import numpy as np
from mathutils import Vector, Matrix
from sbase import *

S = {}   # handles of the current set: objects, lights, pivots

# ------------------------------------------------------------------ shared materials
def mats():
    if 'wallpaint' in MAT: return
    pbr('wallpaint', base_fn=grime(lin('#b9b5aa'), lin('#a29d90'), 1.2, 0.35, 0.8, streak=1.0), rough=0.86, spec=0.25,
        bump_fn=lambda nt: noise(nt, texco(nt), 60.0, 4), bump=0.08)
    pbr('wallpaint_d', base_fn=grime(lin('#8d9388'), lin('#73796f'), 1.5, 0.35, 0.8, streak=1.0), rough=0.82, spec=0.25,
        bump_fn=lambda nt: noise(nt, texco(nt), 60.0, 4), bump=0.08)
    pbr('concrete', base_fn=grime(lin('#7c7b77'), lin('#5f5e5a'), 2.0, 0.3, 0.8), rough=0.92, spec=0.2,
        bump_fn=lambda nt: noise(nt, texco(nt), 30.0, 6), bump=0.25)
    pbr('concrete_step', base_fn=grime(lin('#83817b'), lin('#5c5a55'), 3.0, 0.3, 0.8), rough=0.88, spec=0.25,
        bump_fn=lambda nt: noise(nt, texco(nt), 40.0, 6), bump=0.3)
    pbr('floortile', base_fn=tiles(lin('#c9c6bd'), lin('#6e6a60'), 3.3, 0.1, dirt=0.35), rough_fn=rough_var(0.25, 0.45, 3.0), spec=0.5,
        bump_fn=tiles_bump(3.3), bump=0.4)
    pbr('walltile', base_fn=tiles(lin('#d8d8d2'), lin('#8a8980'), 6.6, 0.06, dirt=0.25, axes='xz'), rough_fn=rough_var(0.12, 0.3, 3.0), spec=0.6,
        bump_fn=tiles_bump(6.6), bump=0.3)
    pbr('walltileY', base_fn=tiles(lin('#d8d8d2'), lin('#8a8980'), 6.6, 0.06, dirt=0.25, axes='yz'), rough_fn=rough_var(0.12, 0.3, 3.0), spec=0.6,
        bump_fn=tiles_bump(6.6), bump=0.3)
    pbr('ceiling', base_fn=grime(lin('#a9a7a0'), lin('#8d8b84'), 1.0, 0.3, 0.8), rough=0.95, spec=0.1)
    pbr('steel', base=lin('#a8adb2'), rough=0.28, metal=1.0)
    pbr('steel_dirty', base_fn=grime(lin('#8e9398'), lin('#5d5f5f'), 6.0, 0.35, 0.8), rough_fn=rough_var(0.3, 0.6, 8.0), metal=1.0)
    pbr('doorpaint', base_fn=grime(lin('#5d6a64'), lin('#4b5651'), 3.0, 0.35, 0.8), rough_fn=rough_var(0.35, 0.6, 6.0), spec=0.5,
        bump_fn=lambda nt: noise(nt, texco(nt), 80.0, 3), bump=0.05)
    pbr('wooddoor', base_fn=wood(lin('#6a4b33'), lin('#4f3725'), 2.5), rough=0.45, spec=0.4, coat=0.1)
    pbr('woodfloor', base_fn=wood(lin('#7a5a3e'), lin('#5c412b'), 1.6, (1, 6, 1)), rough_fn=rough_var(0.3, 0.5, 4.0), spec=0.45)
    pbr('whiteenamel', base_fn=grime(lin('#e4e3de'), lin('#cfcdc6'), 4.0, 0.3, 0.8), rough=0.22, spec=0.6, coat=0.3)
    pbr('blackplastic', base=lin('#16171a'), rough=0.45, spec=0.4)
    pbr('rubber', base=lin('#0e0e0f'), rough=0.7, spec=0.2)
    pbr('glass', base=(0.9, 0.92, 0.93), rough=0.02, spec=0.5, trans=1.0, ior=1.5)
    pbr('fabric_blue', base_fn=grime(lin('#3f5470'), lin('#33445c'), 8.0, 0.3, 0.8), rough=0.95, sheen=0.6)
    pbr('fabric_grey', base_fn=grime(lin('#7c7a76'), lin('#66645f'), 8.0, 0.3, 0.8), rough=0.95, sheen=0.6)
    pbr('fabric_beige', base_fn=grime(lin('#bfb39c'), lin('#a89c84'), 8.0, 0.3, 0.8), rough=0.95, sheen=0.6)
    pbr('towel', base_fn=grime(lin('#5f7f8a'), lin('#527079'), 30.0, 0.3, 0.8), rough=1.0, sheen=1.0, bump_fn=lambda nt: noise(nt, texco(nt), 900.0, 2), bump=0.5, bump_dist=0.001)
    pbr('cardboard', base_fn=grime(lin('#9a7a55'), lin('#7f6344'), 5.0, 0.3, 0.8), rough=0.9)
    pbr('bloodfloor', base=lin('#2c0504'), rough=0.25, spec=0.5)
    emit_mat('exit_red', (1.0, 0.04, 0.02), 5.0)
    emit_mat('exit_text', (1.0, 0.85, 0.8), 0.0)
    emit_mat('emerg_lamp', (1.0, 0.86, 0.62), 6.0)
    emit_mat('moonwin', (0.35, 0.45, 0.65), 1.2)

def reg(name, o):
    S[name] = o; return o

def exit_sign(name, pos, facing_y=-1, size=0.34, energy=4.0):
    """red illuminated EXIT sign (box + glowing face + lettering) with a real red light"""
    mats()
    sgn = -1 if facing_y < 0 else 1
    b = box(name + '_box', pos[0] - size / 2, pos[0] + size / 2, pos[1] - 0.04, pos[1] + 0.04, pos[2] - 0.075, pos[2] + 0.075, MAT['whiteenamel'], 0.004)
    face = box(name + '_face', pos[0] - size / 2 + 0.012, pos[0] + size / 2 - 0.012, pos[1] + sgn * 0.04, pos[1] + sgn * 0.043, pos[2] - 0.065, pos[2] + 0.065, MAT['exit_red'], 0)
    t = text(name + '_txt', 'EXIT', 0.085, pbr(name + '_lt', base=(0.95, 0.9, 0.85), rough=0.5, emit=(1.0, 0.92, 0.88), emit_strength=6.0),
             (pos[0], pos[1] + sgn * 0.0445, pos[2] - 0.003), rot=(90, 0, 0 if sgn < 0 else 180))
    L = light(name + '_L', 'AREA', (1.0, 0.07, 0.03), energy, loc=(pos[0], pos[1] + sgn * 0.12, pos[2] - 0.05)); L.data.size = 0.3
    aim(L, (0, sgn, -0.6))
    return b, face, t, L

def door_leaf(name, w, h, t, mat, handle='lever', side=1, peephole=False, window=None):
    """door leaf in a pivot at the hinge. leaf extends along +X from hinge (side=1) or -X; returns pivot"""
    piv = bpy.data.objects.new(name, None); sc.collection.objects.link(piv)
    x0, x1 = (0.0, w) if side > 0 else (-w, 0.0)
    if window:
        wx0, wx1, wz0, wz1 = window
        parts = [(x0, x1, 0, wz0), (x0, x1, wz1, h), (x0, x0 + (wx0 if side > 0 else w - wx1), wz0, wz1), (x0 + (wx1 if side > 0 else w - wx0), x1, wz0, wz1)]
        for i, (a, b_, c, d) in enumerate(parts):
            p = box(name + '_p%d' % i, a, b_, -t / 2, t / 2, c, d, mat, 0.002); p.parent = piv
        g = box(name + '_glass', x0 + (wx0 if side > 0 else w - wx1), x0 + (wx1 if side > 0 else w - wx0), -0.004, 0.004, wz0, wz1, MAT['wiredglass'] if 'wiredglass' in MAT else MAT['glass'], 0)
        g.parent = piv; S[name + '_glass'] = g
    else:
        leaf = box(name + '_leaf', x0, x1, -t / 2, t / 2, 0.0, h, mat, 0.003); leaf.parent = piv
        if mat == MAT.get('wooddoor'):
            for k, (z0, z1) in enumerate(((0.18, 0.95), (1.1, 1.9))):
                for sg in (-1, 1):
                    pn = box(name + '_pan%d%d' % (k, sg), x0 + 0.12, x1 - 0.12, sg * t / 2 - 0.004, sg * t / 2 + 0.004, z0, z1, mat, 0.006); pn.parent = piv
    hx = (w - 0.07) if side > 0 else -(w - 0.07)
    if handle == 'lever':
        for sg in (-1, 1):
            r = cyl(name + '_rose%d' % sg, 0.027, 0.012, MAT['steel'], 24, (hx, sg * (t / 2 + 0.006), 1.02), 'Y'); r.parent = piv
            lv = box(name + '_lever%d' % sg, hx - 0.13 * side if False else min(hx, hx - 0.13 * side), max(hx, hx - 0.13 * side), sg * (t / 2 + 0.035) - 0.009, sg * (t / 2 + 0.035) + 0.009, 1.012, 1.03, MAT['steel'], 0.006)
            lv.parent = piv; st = cyl(name + '_st%d' % sg, 0.009, 0.035, MAT['steel'], 12, (hx, sg * (t / 2 + 0.018), 1.02), 'Y'); st.parent = piv
    elif handle == 'pull':
        for sg in (-1, 1):
            hp = tube(name + '_pull%d' % sg, [(hx, sg * (t / 2), 0.85), (hx, sg * (t / 2 + 0.06), 0.88), (hx, sg * (t / 2 + 0.06), 1.22), (hx, sg * (t / 2), 1.25)], 0.012, MAT['steel_dirty'], 10)
            hp.parent = piv
    if peephole:
        ph = cyl(name + '_peep', 0.009, t + 0.01, pbr('brass', base=lin('#b58a48'), rough=0.3, metal=1.0), 20, (w / 2 * side, 0, 1.55), 'Y'); ph.parent = piv
        S['peep_local'] = Vector((w / 2 * side, 0, 1.55))
    return piv

# ================================================================== LAUNDRY ROOM (floor 5)
# room x -2.6..2.6, y -2.2..2.6, z 0..2.7. hallway door x -1.35..-0.45 (front wall y=2.6, opens into the hall),
# EXIT (service stairs) door x 0.95..1.85 in the same wall. folding table centre (0,-1.0); she sits under it, eyes at (0.05,-1.2,0.74)
def build_laundry():
    mats(); X0, X1, Y0, Y1, H = -2.6, 2.6, -2.2, 2.6, 2.7
    box('l_floor', X0, X1, Y0, Y1 + 2.5, -0.05, 0.0, MAT['floortile'], 0)
    box('l_ceil', X0, X1, Y0, Y1, H, H + 0.05, MAT['ceiling'], 0)
    box('l_wallW', X0 - 0.12, X0, Y0, Y1, 0, H, MAT['wallpaint'], 0); box('l_wallE', X1, X1 + 0.12, Y0, Y1, 0, H, MAT['wallpaint'], 0)
    box('l_wallS', X0, X1, Y0 - 0.12, Y0, 0, H, MAT['wallpaint'], 0)
    box('l_tileW', X0, X0 + 0.01, Y0, Y1, 0, 1.3, MAT['walltileY'], 0); box('l_tileS', X0, X1, Y0, Y0 + 0.01, 0, 1.3, MAT['walltile'], 0)
    # front wall with two openings
    for nm, a, b in (('fa', X0, -1.35), ('fb', -0.45, 0.95), ('fc', 1.85, X1)):
        box('l_front_' + nm, a, b, Y1, Y1 + 0.15, 0, H, MAT['wallpaint'], 0)
        box('l_ftile_' + nm, a, b, Y1 - 0.01, Y1, 0, 1.3, MAT['walltile'], 0)
    box('l_front_t1', -1.35, -0.45, Y1, Y1 + 0.15, 2.08, H, MAT['wallpaint'], 0); box('l_front_t2', 0.95, 1.85, Y1, Y1 + 0.15, 2.08, H, MAT['wallpaint'], 0)
    for nm, x0, x1 in (('h', -1.35, -0.45), ('e', 0.95, 1.85)):   # door frames
        for k, (a, b_, z0, z1) in enumerate(((x0 - 0.05, x0, 0, 2.13), (x1, x1 + 0.05, 0, 2.13), (x0 - 0.05, x1 + 0.05, 2.08, 2.13))):
            box('l_fr%s%d' % (nm, k), a, b_, Y1 - 0.02, Y1 + 0.17, z0, z1, MAT['doorpaint'], 0.003)
    # hallway door: open, swung into the hall (hinge at x -1.35)
    hd = door_leaf('l_hdoor', 0.9, 2.06, 0.045, MAT['wooddoor'], 'lever', 1); hd.location = (-1.35, Y1 + 0.17, 0.0); hd.rotation_euler = (0, 0, math.radians(-100)); reg('hdoor', hd)
    # EXIT door: closed steel door with push bar
    ed = door_leaf('l_edoor', 0.9, 2.06, 0.05, MAT['doorpaint'], 'lever', 1); ed.location = (0.95, Y1 + 0.08, 0.0); reg('edoor', ed)
    exit_sign('l_exit', (1.4, Y1 - 0.045, 2.32), facing_y=-1)
    # hallway beyond: corridor along x
    box('l_hall_floor', -4, 4, Y1 + 0.15, Y1 + 2.0, -0.05, 0, MAT['floortile'], 0)
    box('l_hall_far', -4, 4, Y1 + 2.0, Y1 + 2.1, 0, H, MAT['wallpaint_d'], 0); box('l_hall_ceil', -4, 4, Y1 + 0.15, Y1 + 2.0, H, H + 0.05, MAT['ceiling'], 0)
    for k, x in enumerate((-3.2, 0.2, 3.0)):
        dd = door_leaf('l_hall_d%d' % k, 0.9, 2.06, 0.045, MAT['wooddoor'], 'lever', 1); dd.location = (x, Y1 + 2.0 - 0.03, 0)
    em = box('l_emerg', -2.3, -2.0, Y1 + 1.95, Y1 + 2.0, 2.25, 2.33, MAT['emerg_lamp'], 0.003); reg('emerg', em)
    S['L_emerg'] = light('l_emergL', 'AREA', (1.0, 0.66, 0.4), 30.0, loc=(-2.15, Y1 + 1.85, 2.2)); S['L_emerg'].data.size = 0.25; aim(S['L_emerg'], (0.3, -1, -1))
    # washers + dryers along the west wall
    for k, y in enumerate((1.6, 0.85, 0.1, -0.65)):
        washer('l_w%d' % k, (X0 + 0.36, y, 0.0), stacked=(k % 2 == 1))
    # shelves + baskets + bottles on the east wall
    for z in (0.9, 1.5):
        box('l_shelf%.1f' % z, X1 - 0.42, X1, -1.8, 0.6, z, z + 0.025, MAT['steel_dirty'], 0.003)
    for k in range(6):
        cyl('l_bottle%d' % k, 0.05, 0.26, pbr('bottle%d' % k, base=[lin('#d8d3c7'), lin('#3a6fb0'), lin('#e1c25b')][k % 3], rough=0.35, spec=0.5), 18,
            (X1 - 0.2, -1.6 + k * 0.33, 0.9 + 0.025 + 0.13))
    for k, (x, y) in enumerate(((X1 - 0.35, 1.3), (-1.9, -1.9), (1.2, -1.85))):
        basket('l_basket%d' % k, (x, y, 0.0))
    # folding table (she hides under it)
    box('l_table_top', -0.85, 0.85, -1.42, -0.62, 0.96, 1.0, pbr('laminate', base_fn=grime(lin('#cfc8b6'), lin('#b9b2a0'), 3.0, 0.3, 0.8), rough=0.4, spec=0.5), 0.004)
    box('l_table_apron', -0.8, 0.8, -1.38, -0.66, 0.92, 0.96, MAT['steel_dirty'], 0.002)
    for x in (-0.78, 0.78):
        for y in (-1.36, -0.68):
            cyl('l_leg%.2f%.2f' % (x, y), 0.016, 0.92, MAT['steel_dirty'], 12, (x, y, 0.46))
    # small high window (moonlight) on the west wall
    box('l_win', X0 - 0.01, X0 + 0.005, -1.7, -0.9, 2.15, 2.5, MAT['moonwin'], 0)
    S['L_moon'] = light('l_moonL', 'AREA', (0.45, 0.58, 0.85), 45.0, loc=(X0 + 0.1, -1.3, 2.32)); S['L_moon'].data.size = 0.8; aim(S['L_moon'], (1, 0.4, -0.75))
    # drain + a dark stain on the floor
    cyl('l_drain', 0.09, 0.004, MAT['steel_dirty'], 24, (0.3, 0.6, 0.002))
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.004, 0.005, 0.008, 1)
    S['L_fill'] = light('l_fill', 'AREA', (0.5, 0.6, 0.85), 6.0, loc=(0.0, 0.3, 2.6)); S['L_fill'].data.size = 3.0; aim(S['L_fill'], (0, 0, -1))
    S['EXIT_POS'] = Vector((1.4, Y1, 1.0)); S['HALLDOOR'] = Vector((-0.9, Y1, 0.0))
    return S
def washer(name, p, stacked=False):
    x, y, z = p
    box(name + '_body', x - 0.33, x + 0.33, y - 0.32, y + 0.32, z, z + 0.86, MAT['whiteenamel'], 0.012)
    box(name + '_panel', x + 0.33, x + 0.335, y - 0.3, y + 0.3, z + 0.72, z + 0.84, MAT['blackplastic'], 0.002)
    ring = cyl(name + '_ring', 0.2, 0.03, MAT['steel'], 40, (x + 0.34, y, z + 0.45), 'X')
    gl = cyl(name + '_glass', 0.165, 0.02, pbr(name + '_g', base=(0.15, 0.17, 0.18), rough=0.05, spec=0.8, trans=0.6), 40, (x + 0.35, y, z + 0.45), 'X')
    k = cyl(name + '_knob', 0.025, 0.02, MAT['steel'], 16, (x + 0.345, y + 0.18, z + 0.78), 'X')
    if stacked:
        box(name + '_dry', x - 0.33, x + 0.33, y - 0.32, y + 0.32, z + 0.88, z + 1.70, MAT['whiteenamel'], 0.012)
        cyl(name + '_dring', 0.19, 0.03, MAT['steel'], 40, (x + 0.34, y, z + 1.3), 'X')
def basket(name, p):
    x, y, z = p
    m = pbr(name + '_m', base=lin('#4e6f9a'), rough=0.5, spec=0.4)
    o = cyl(name, 0.24, 0.32, m, 24, (x, y, z + 0.16), r1=0.27)
    c = cyl(name + '_cl', 0.23, 0.08, MAT['fabric_beige'], 24, (x, y, z + 0.30)); displace(c, 0.03, 0.15, 2)

# ================================================================== BEDROOM (floor 3)
# room x -1.8..1.8, y -1.8..1.8; bed along the west wall; nightstand at (-0.55, 1.45); window on north wall; door east wall y -1.2..-0.3
def build_bedroom():
    mats(); X0, X1, Y0, Y1, H = -1.8, 1.8, -1.8, 1.8, 2.6
    box('b_floor', X0, X1, Y0, Y1, -0.05, 0, MAT['woodfloor'], 0); box('b_ceil', X0, X1, Y0, Y1, H, H + 0.05, MAT['ceiling'], 0)
    wp = pbr('b_paint', base_fn=grime(lin('#8e8a92'), lin('#7c7880'), 1.0, 0.35, 0.8), rough=0.88, spec=0.2)
    box('b_wallW', X0 - 0.1, X0, Y0, Y1, 0, H, wp, 0); box('b_wallS', X0, X1, Y0 - 0.1, Y0, 0, H, wp, 0)
    box('b_wallE1', X1, X1 + 0.1, Y0, -1.2, 0, H, wp, 0); box('b_wallE2', X1, X1 + 0.1, -0.3, Y1, 0, H, wp, 0); box('b_wallE3', X1, X1 + 0.1, -1.2, -0.3, 2.08, H, wp, 0)
    # north wall with window x -0.2..1.2, z 0.9..2.2
    box('b_wallN1', X0, -0.2, Y1, Y1 + 0.1, 0, H, wp, 0); box('b_wallN2', 1.2, X1, Y1, Y1 + 0.1, 0, H, wp, 0)
    box('b_wallN3', -0.2, 1.2, Y1, Y1 + 0.1, 0, 0.9, wp, 0); box('b_wallN4', -0.2, 1.2, Y1, Y1 + 0.1, 2.2, H, wp, 0)
    for k, (a, b_, c, d) in enumerate(((-0.25, -0.2, 0.85, 2.25), (1.2, 1.25, 0.85, 2.25), (-0.25, 1.25, 0.85, 0.9), (-0.25, 1.25, 2.2, 2.25), (0.47, 0.53, 0.9, 2.2))):
        box('b_wf%d' % k, a, b_, Y1 - 0.02, Y1 + 0.06, c, d, MAT['whiteenamel'], 0.003)
    box('b_sill', -0.3, 1.3, Y1 - 0.16, Y1, 0.86, 0.9, MAT['whiteenamel'], 0.004)
    box('b_glass', -0.2, 1.2, Y1 + 0.03, Y1 + 0.035, 0.9, 2.2, pbr('b_winglass', base=(0.6, 0.65, 0.7), rough=0.03, spec=0.5, trans=0.95), 0)
    # outside: dark city, a few distant fires, moon glow
    city_backdrop(Y1 + 14, 0.0)
    # curtains
    for k, (x0, x1) in enumerate(((-0.7, -0.15), (1.15, 1.7))):
        c = box('b_curt%d' % k, x0, x1, Y1 - 0.12, Y1 - 0.08, 0.2, 2.45, pbr('curt%d' % k, base_fn=grime(lin('#3c4552'), lin('#323a46'), 5, 0.3, 0.8), rough=0.95, sheen=0.5), 0)
        displace(c, 0.035, 0.12, 3)
    # bed
    box('b_bedframe', X0 + 0.02, X0 + 1.45, -0.4, 1.75, 0.0, 0.32, MAT['wooddoor'], 0.01)
    mtr = box('b_duvet', X0 + 0.05, X0 + 1.42, -0.35, 1.5, 0.32, 0.52, pbr('duvet', base_fn=grime(lin('#b7bcc4'), lin('#a3a8b0'), 3, 0.3, 0.8), rough=0.95, sheen=0.7), 0.04)
    displace(mtr, 0.03, 0.25, 3)
    pil = box('b_pillow', X0 + 0.15, X0 + 1.3, 1.35, 1.7, 0.5, 0.64, pbr('pillow', base=lin('#c9ccd2'), rough=0.95, sheen=0.7), 0.05); displace(pil, 0.015, 0.2, 2)
    box('b_headboard', X0 + 0.02, X0 + 1.45, 1.72, 1.79, 0.0, 1.05, MAT['wooddoor'], 0.01)
    # nightstand + lamp (dead) + phone spot
    box('b_ns', -0.32, 0.12, 1.3, 1.75, 0.0, 0.55, MAT['wooddoor'], 0.008); box('b_ns_dr', -0.29, 0.09, 1.295, 1.3, 0.3, 0.5, MAT['wooddoor'], 0.004)
    cyl('b_lampbase', 0.06, 0.3, MAT['whiteenamel'], 24, (0.0, 1.62, 0.7)); cyl('b_lampshade', 0.14, 0.2, MAT['fabric_beige'], 32, (0.0, 1.62, 0.92), r1=0.1)
    cyl('b_glass_w', 0.035, 0.1, MAT['glass'], 20, (-0.2, 1.62, 0.6))
    S['PHONE_REST'] = Matrix.Translation((-0.13, 1.45, 0.555)) @ Matrix.Rotation(math.radians(8), 4, 'Z')
    # wardrobe + desk chair silhouette
    box('b_wardrobe', 0.6, X1 - 0.02, -1.78, -1.2, 0, 2.2, MAT['wooddoor'], 0.01)
    box('b_chair', 1.0, 1.45, 0.6, 1.05, 0.43, 0.48, MAT['wooddoor'], 0.006)
    # door (east wall) + light switch beside it
    dd = door_leaf('b_door', 0.9, 2.06, 0.045, MAT['wooddoor'], 'lever', 1); dd.location = (X1 + 0.05, -1.2, 0); dd.rotation_euler = (0, 0, math.radians(90)); reg('door', dd)
    for k, (a, b_, c, d) in enumerate(((-1.25, -1.2, 0, 2.13), (-0.3, -0.25, 0, 2.13), (-1.25, -0.25, 2.08, 2.13))):
        box('b_dfr%d' % k, X1 - 0.02, X1 + 0.12, a, b_, c, d, MAT['whiteenamel'], 0.003)
    box('b_switchplate', X1 - 0.012, X1, -0.18, -0.1, 1.08, 1.2, MAT['whiteenamel'], 0.004)
    rk = bpy.data.objects.new('b_rocker_piv', None); sc.collection.objects.link(rk); rk.location = (X1 - 0.012, -0.14, 1.14)
    r = box('b_rocker', -0.012, 0.0, -0.022, 0.022, -0.032, 0.032, MAT['whiteenamel'], 0.003); r.parent = rk; reg('rocker', rk)
    S['SWITCH'] = Vector((X1 - 0.02, -0.14, 1.14))
    box('b_doorgap_glow', X1 + 0.02, X1 + 0.06, -1.15, -0.35, 0.0, 0.006, emit_mat('gap', (1.0, 0.62, 0.35), 0.0), 0)
    S['L_moon'] = light('b_moon', 'AREA', (0.42, 0.55, 0.85), 55.0, loc=(0.5, Y1 - 0.1, 1.6)); S['L_moon'].data.size = 1.3; S['L_moon'].data.size_y = 1.3; S['L_moon'].data.shape = 'RECTANGLE'
    aim(S['L_moon'], (-0.2, -1, -0.35))
    S['L_fire'] = light('b_fire', 'AREA', (1.0, 0.45, 0.18), 8.0, loc=(0.5, Y1 - 0.1, 1.2)); S['L_fire'].data.size = 1.0; aim(S['L_fire'], (0.3, -1, 0.1))
    return S
def city_backdrop(y, z0, n=14, seed=4, fires=((-6, 0.8), (9, 0.5))):
    rng = np.random.RandomState(seed)
    fac = facade_mat('city_fac')
    for k in range(n):
        x = -24 + k * 3.8 + rng.uniform(-0.6, 0.6); h = rng.uniform(8, 30); d = rng.uniform(4, 10)
        box('city%d' % k, x - 1.7, x + 1.7, y + rng.uniform(0, 8), y + 8 + d, -20, z0 - 8 + h, fac, 0)
    sky = WORLD.node_tree; bg = sky.nodes['Background']
    for k, (fx, s) in enumerate(fires):
        L = light('fire%d' % k, 'POINT', (1.0, 0.42, 0.12), 3000.0 * s, 2.0, loc=(fx, y + 3, z0 - 12))
def facade_mat(name):
    if name in MAT: return MAT[name]
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    v = texco(nt, 'Object'); sp = node(nt, 'ShaderNodeSeparateXYZ'); link(nt, v, sp.inputs[0])
    gx = mth(nt, 'FRACT', mth(nt, 'MULTIPLY', sp.outputs['X'], 0.45)); gz = mth(nt, 'FRACT', mth(nt, 'MULTIPLY', sp.outputs['Z'], 0.33))
    win = mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', mth(nt, 'GREATER_THAN', gx, 0.25), mth(nt, 'LESS_THAN', gx, 0.75)),
              mth(nt, 'MULTIPLY', mth(nt, 'GREATER_THAN', gz, 0.3), mth(nt, 'LESS_THAN', gz, 0.82)))
    wn = node(nt, 'ShaderNodeTexWhiteNoise'); wn.noise_dimensions = '3D'
    cm = node(nt, 'ShaderNodeCombineXYZ'); link(nt, mth(nt, 'FLOOR', mth(nt, 'MULTIPLY', sp.outputs['X'], 0.45)), cm.inputs[0]); link(nt, mth(nt, 'FLOOR', mth(nt, 'MULTIPLY', sp.outputs['Z'], 0.33)), cm.inputs[1])
    link(nt, sp.outputs['Y'], cm.inputs[2]); link(nt, cm.outputs[0], wn.inputs['Vector'])
    lit = mth(nt, 'MULTIPLY', win, mth(nt, 'GREATER_THAN', wn.outputs['Value'], 0.97))   # power is out: very few lit (candles / generators)
    pb = node(nt, 'ShaderNodeBsdfPrincipled'); pb.inputs['Roughness'].default_value = 0.9
    link(nt, mixc(nt, win, lin('#2c2b2e'), (0.008, 0.009, 0.012)), pb.inputs['Base Color'])
    em = node(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (1.0, 0.55, 0.25, 1); link(nt, mth(nt, 'MULTIPLY', lit, 0.8), em.inputs['Strength'])
    ad = node(nt, 'ShaderNodeAddShader'); link(nt, pb.outputs[0], ad.inputs[0]); link(nt, em.outputs[0], ad.inputs[1])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, ad.outputs[0], o.inputs['Surface']); MAT[name] = m; return m
def night_sky(horizon=(0.05, 0.03, 0.025), zenith=(0.004, 0.006, 0.014), strength=1.0):
    nt = WORLD.node_tree; nt.nodes.clear()
    tc = node(nt, 'ShaderNodeTexCoord'); sp = node(nt, 'ShaderNodeSeparateXYZ'); link(nt, tc.outputs['Generated'], sp.inputs[0])
    nm = node(nt, 'ShaderNodeVectorMath'); nm.operation = 'NORMALIZE'; link(nt, tc.outputs['Generated'], nm.inputs[0])
    sp2 = node(nt, 'ShaderNodeSeparateXYZ'); link(nt, nm.outputs[0], sp2.inputs[0])
    h = mth(nt, 'POWER', mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MAXIMUM', sp2.outputs['Z'], 0.0), clamp=True), 6.0)
    cl = noise(nt, tc.outputs['Generated'], 3.0, 6)
    c = mixc(nt, h, zenith, horizon)
    c = mixc(nt, mth(nt, 'MULTIPLY', ramp_s(nt, cl, 0.45, 0.75), 0.6), c, (zenith[0] * 2.4, zenith[1] * 2.4, zenith[2] * 2.2))
    bg = node(nt, 'ShaderNodeBackground'); link(nt, c, bg.inputs['Color']); bg.inputs['Strength'].default_value = strength
    o = node(nt, 'ShaderNodeOutputWorld'); link(nt, bg.outputs[0], o.inputs['Surface'])
def ramp_s(nt, x, lo, hi):
    r = node(nt, 'ShaderNodeMapRange'); link(nt, x, r.inputs[0]); r.inputs[1].default_value = lo; r.inputs[2].default_value = hi; return r.outputs[0]

# ================================================================== APARTMENT ENTRY + KITCHEN (floor 3) and the corridor outside
# entry hall x -0.6..0.6, y -3.5..0; front door in wall y=0 (x -0.45..0.45, hinge at x=-0.45, opens inward toward -y)
# kitchen x -0.6..2.2, y -3.5..-2.2 (sink at (1.6,-3.35)); building corridor outside: x -6..6, y 0.12..1.82
def build_entry():
    """entry hall x -0.6..0.6, y -2.4..0 (front door in wall y=0, hinge x=-0.45, opens inward), open kitchen x 0.6..2.4, y -2.4..-0.5,
    counter along the east wall with the sink at (2.05,-1.25); corridor outside y 0.12..1.82"""
    mats(); H = 2.6
    box('e_floor', -0.6, 2.4, -2.6, 0.0, -0.05, 0, MAT['woodfloor'], 0)
    wp = pbr('e_paint', base_fn=grime(lin('#c2bdb2'), lin('#ada89c'), 1.0, 0.35, 0.8), rough=0.88, spec=0.2)
    box('e_ceil', -0.6, 2.4, -2.6, 0.0, H, H + 0.05, MAT['ceiling'], 0)
    box('e_wallW', -0.7, -0.6, -2.6, 0, 0, H, wp, 0); box('e_wallS', -0.6, 2.4, -2.7, -2.6, 0, H, wp, 0)
    box('e_wallE', 2.4, 2.5, -2.6, 0, 0, H, wp, 0); box('e_wallNk', 0.7, 2.4, -0.5, -0.4, 0, H, wp, 0)
    box('e_wallN1', -0.6, -0.45, 0, 0.12, 0, H, wp, 0); box('e_wallN2', 0.45, 0.7, -0.4, 0.12, 0, H, wp, 0); box('e_wallN3', -0.45, 0.45, 0, 0.12, 2.08, H, wp, 0)
    for k, (a, b_, c, d) in enumerate(((-0.5, -0.45, 0, 2.13), (0.45, 0.5, 0, 2.13), (-0.5, 0.5, 2.08, 2.13))):
        box('e_dfr%d' % k, a, b_, -0.02, 0.14, c, d, MAT['whiteenamel'], 0.003)
    fd = door_leaf('e_door', 0.9, 2.06, 0.05, MAT['wooddoor'], 'lever', 1, peephole=True); fd.location = (-0.45, 0.06, 0.0); reg('door', fd)
    cyl('e_bolt', 0.022, 0.02, MAT['steel'], 20, (0.38, 0.03, 1.25), 'Y')
    box('e_hookrail', -0.6, -0.58, -1.6, -0.6, 1.65, 1.72, MAT['wooddoor'], 0.004)
    for k, y in enumerate((-1.45, -1.0)):
        c = box('e_coat%d' % k, -0.58, -0.42, y - 0.22, y + 0.22, 0.75, 1.66, pbr('coat%d' % k, base=[lin('#3d3a35'), lin('#5a2d2a')][k], rough=0.9, sheen=0.5), 0.05); displace(c, 0.03, 0.2, 2)
    box('e_bench', -0.58, -0.2, -2.35, -1.75, 0.0, 0.45, MAT['wooddoor'], 0.008)
    box('e_rug', -0.4, 0.4, -1.2, -0.3, 0.0, 0.008, MAT['fabric_grey'], 0.004)
    # kitchen counter on the east wall, sink, tap (dripping), window above
    box('e_counter', 1.78, 2.4, -2.5, -0.55, 0, 0.73, pbr('cab', base=lin('#d9d5cb'), rough=0.5, spec=0.4), 0.006)
    ct = pbr('ctop', base_fn=grime(lin('#5b5b58'), lin('#484846'), 8, 0.3, 0.8), rough=0.3, spec=0.5)
    box('e_ctop1', 1.75, 2.42, -2.52, -1.49, 0.88, 0.92, ct, 0.004); box('e_ctop2', 1.75, 2.42, -1.01, -0.52, 0.88, 0.92, ct, 0.004)
    box('e_ctop3', 1.75, 1.86, -1.49, -1.01, 0.88, 0.92, ct, 0.004); box('e_ctop4', 2.29, 2.42, -1.49, -1.01, 0.88, 0.92, ct, 0.004)
    si = pbr('sinkin', base=(0.35, 0.36, 0.37), rough=0.35, metal=1.0)
    box('e_sink_b', 1.88, 2.27, -1.47, -1.03, 0.74, 0.75, si, 0.005)
    for k, (a, b_, c, d) in enumerate(((1.86, 1.88, -1.49, -1.01), (2.27, 2.29, -1.49, -1.01), (1.86, 2.29, -1.49, -1.47), (1.86, 2.29, -1.03, -1.01))):
        box('e_sink_w%d' % k, a, b_, c, d, 0.74, 0.925, si, 0.003)
    tube('e_tap', [(2.36, -1.25, 0.92), (2.36, -1.25, 1.18), (2.29, -1.25, 1.24), (2.17, -1.25, 1.22), (2.14, -1.25, 1.17)], 0.013, MAT['steel'], 14)
    S['TAP_TIP'] = Vector((2.14, -1.25, 1.155)); S['SINK_BOTTOM'] = Vector((2.12, -1.25, 0.76))
    cyl('e_taph', 0.02, 0.05, MAT['steel'], 14, (2.36, -1.36, 0.95))
    drop = bpy.data.objects.new('e_drop_piv', None); sc.collection.objects.link(drop)
    d0 = cyl('e_drop', 0.0035, 0.009, pbr('water', base=(0.8, 0.85, 0.9), rough=0.0, spec=0.5, trans=1.0, ior=1.33), 12, (0, 0, 0)); d0.parent = drop; reg('drop', drop)
    box('e_kwin', 2.42, 2.43, -2.2, -1.6, 1.15, 1.9, emit_mat('kwin', (0.16, 0.2, 0.3), 0.05), 0)
    for k, (a, b_, c, d) in enumerate(((-2.2, -1.6, 1.5, 1.54), (-1.92, -1.88, 1.15, 1.9), (-2.24, -1.56, 1.11, 1.15), (-2.24, -1.56, 1.9, 1.94), (-2.24, -2.2, 1.11, 1.94), (-1.6, -1.56, 1.11, 1.94))):
        box('e_kmul%d' % k, 2.395, 2.42, a, b_, c, d, MAT['whiteenamel'], 0.002)
    S['L_kmoon'] = light('e_kmoon', 'AREA', (0.45, 0.55, 0.8), 40.0, loc=(2.3, -1.9, 1.55)); S['L_kmoon'].data.size = 0.6; aim(S['L_kmoon'], (-1, 0.3, -0.4))
    box('e_fridge', 1.75, 2.4, -0.5 - 0.0, -0.45, 0, 0.0, MAT['whiteenamel'], 0) if False else None
    box('e_upper', 2.05, 2.4, -2.5, -1.7, 1.45, 2.2, pbr('cab2', base=lin('#d9d5cb'), rough=0.5, spec=0.4), 0.006)
    tw = box('e_towel_hang', -0.12, 0.12, -0.012, 0.012, -0.16, 0.0, MAT['towel'], 0.008); tw.location = (1.77, -0.9, 0.9); tw.rotation_euler = (0, 0, math.radians(90)); reg('towel_hang', tw)
    t2 = box('e_towel', -0.12, 0.12, -0.08, 0.08, -0.015, 0.015, MAT['towel'], 0.012); displace(t2, 0.006, 0.05, 2); t2.hide_render = True; reg('towel', t2)
    S['L_hall'] = light('e_hallfill', 'AREA', (0.6, 0.65, 0.8), 2.5, loc=(0, -1.0, 2.5)); S['L_hall'].data.size = 1.0; aim(S['L_hall'], (0, 0, -1))
    build_corridor(0.12, door_x=0.0)
    return S
def build_corridor(y0, door_x=0.0, length=12.0, emerg=((1.6, 'N'), (-3.4, 'S'), (0.85, 'S')), tag='c'):
    """building corridor along X, starting at wall y=y0 (the apartment door wall) to y0+1.7. emergency battery lamps."""
    W = 1.7; H = 2.6; x0 = -length / 2; x1 = length / 2
    box(tag + '_floor', x0, x1, y0, y0 + W, -0.05, 0, MAT['floortile'], 0)
    box(tag + '_ceil', x0, x1, y0, y0 + W, H, H + 0.05, MAT['ceiling'], 0)
    box(tag + '_wallN', x0, x1, y0 + W, y0 + W + 0.1, 0, H, MAT['wallpaint_d'], 0)
    box(tag + '_wallS_a', x0, door_x - 0.5, y0 - 0.1, y0, 0, H, MAT['wallpaint_d'], 0); box(tag + '_wallS_b', door_x + 0.5, x1, y0 - 0.1, y0, 0, H, MAT['wallpaint_d'], 0)
    box(tag + '_wallS_c', door_x - 0.5, door_x + 0.5, y0 - 0.1, y0, 2.13, H, MAT['wallpaint_d'], 0)
    for k, x in enumerate((-3.6, 3.4)):
        dd = door_leaf(tag + '_dS%d' % k, 0.9, 2.06, 0.045, MAT['wooddoor'], 'lever', 1); dd.location = (x - 0.45, y0 + 0.03, 0)
    box(tag + '_wainN', x0, x1, y0 + W - 0.01, y0 + W, 0, 1.0, pbr(tag + '_wain', base_fn=grime(lin('#4e5a57'), lin('#404a47'), 1.5, 0.3, 0.8), rough=0.6, spec=0.4), 0)
    box(tag + '_endW', x0 - 0.1, x0, y0, y0 + W, 0, H, MAT['wallpaint_d'], 0); box(tag + '_endE', x1, x1 + 0.1, y0, y0 + W, 0, H, MAT['wallpaint_d'], 0)
    for k, x in enumerate((-4.5, -1.8, 2.2, 4.6)):
        dd = door_leaf(tag + '_dN%d' % k, 0.9, 2.06, 0.045, MAT['wooddoor'], 'lever', 1); dd.location = (x - 0.45, y0 + W - 0.03, 0)
        box(tag + '_numN%d' % k, x - 0.06, x + 0.06, y0 + W - 0.06, y0 + W - 0.055, 1.6, 1.68, MAT['steel'], 0.002)
    for k, (ex, side) in enumerate(emerg):
        yy = y0 + W - 0.06 if side == 'N' else y0 + 0.06
        u = box(tag + '_em%d' % k, ex - 0.17, ex + 0.17, yy - 0.04, yy + 0.04, 2.2, 2.32, MAT['whiteenamel'], 0.006)
        for sx in (-1, 1):
            lh = cyl(tag + '_emh%d%d' % (k, sx), 0.03, 0.05, MAT['emerg_lamp'], 16, (ex + sx * 0.12, yy + (-0.05 if side == 'N' else 0.05), 2.18), 'Y')
        L = light(tag + '_emL%d' % k, 'SPOT', (1.0, 0.78, 0.55), 110.0, 0.04, loc=(ex, yy + (-0.1 if side == 'N' else 0.1), 2.15), spot=(110, 0.6))
        aim(L, (0, -0.7 if side == 'N' else 0.7, -1)); S[tag + '_emL%d' % k] = L
    # blood smear on the floor + a dragged trail
    bs = box(tag + '_blood', 0.6, 1.5, y0 + 0.6, y0 + 1.05, 0.0, 0.002, MAT['bloodfloor'], 0); displace(bs, 0.0005, 0.1, 2)
    return S
def build_wiredglass():
    if 'wiredglass' in MAT: return
    m = bpy.data.materials.new('wiredglass'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    gl = node(nt, 'ShaderNodeBsdfGlass'); gl.inputs['Roughness'].default_value = 0.08; gl.inputs['IOR'].default_value = 1.5
    tr = node(nt, 'ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (0.85, 0.88, 0.85, 1)
    v = texco(nt, 'Object'); sp = node(nt, 'ShaderNodeSeparateXYZ'); link(nt, v, sp.inputs[0])
    a = mth(nt, 'GREATER_THAN', mth(nt, 'ABSOLUTE', mth(nt, 'SINE', mth(nt, 'MULTIPLY', sp.outputs['X'], 250.0))), 0.97)
    b = mth(nt, 'GREATER_THAN', mth(nt, 'ABSOLUTE', mth(nt, 'SINE', mth(nt, 'MULTIPLY', sp.outputs['Z'], 250.0))), 0.97)
    wire = mth(nt, 'MAXIMUM', a, b)
    mx = node(nt, 'ShaderNodeMixShader'); mx.inputs[0].default_value = 0.6; link(nt, tr.outputs[0], mx.inputs[1]); link(nt, gl.outputs[0], mx.inputs[2])
    df = node(nt, 'ShaderNodeBsdfPrincipled'); df.inputs['Base Color'].default_value = (0.3, 0.3, 0.3, 1); df.inputs['Metallic'].default_value = 1.0
    mw = node(nt, 'ShaderNodeMixShader'); link(nt, wire, mw.inputs[0]); link(nt, mx.outputs[0], mw.inputs[1]); link(nt, df.outputs[0], mw.inputs[2])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, mw.outputs[0], o.inputs['Surface']); MAT['wiredglass'] = m

# ================================================================== STAIRWELL (floors 3..6), switchback
# floors at z = 0 (F4), 3 (F5), 6 (F6), -3 (F3). shaft x 0..2.7, y 0..4.4. floor landing y 0..0.95, mid landing y 3.45..4.4.
# flight A (up, +y) on x 0.05..1.25 from y 0.95 to 3.45 rising 1.5; flight B (up, -y) on x 1.45..2.65 from y 3.45 to 0.95 rising 1.5.
# floor door in wall x=0 at y 0.05..0.95 (opens into the corridor at x<0).
STEP_N, STEP_R, STEP_T = 9, 1.5 / 9, 2.5 / 9
def build_stairs(floors=(-3, 0, 3), corridor_at=3.0):
    mats(); X0, X1, Y0, Y1 = 0.0, 2.7, 0.0, 4.4
    zb, zt = floors[0] - 0.3, floors[-1] + 3.0 + 2.8
    box('s_wallW_a', X0 - 0.2, X0, Y0, Y1, zb, zt, MAT['concrete'], 0) if False else None
    for z in list(floors) + [floors[-1] + 3.0]:
        # floor landing + mid landing slabs
        box('s_land%.0f' % z, X0, X1, Y0, 0.95, z - 0.2, z, MAT['concrete_step'], 0.01)
        if z < floors[-1] + 3.0 or True:
            box('s_mid%.0f' % z, X0, X1, 3.45, Y1, z + 1.5 - 0.2, z + 1.5, MAT['concrete_step'], 0.01)
        # walls around this level (west wall with door opening)
        box('s_wW%.0f_a' % z, X0 - 0.2, X0, 0.95, Y1, z - 0.2, z + 3.0, MAT['wallpaint_d'], 0)
        box('s_wW%.0f_b' % z, X0 - 0.2, X0, Y0, 0.95, z + 2.1, z + 3.0, MAT['wallpaint_d'], 0)
        if abs(z - corridor_at) > 0.01:
            box('s_wW%.0f_c' % z, X0 - 0.2, X0, Y0, 0.95, z - 0.2, z + 2.1, MAT['wallpaint_d'], 0)
            dd = door_leaf('s_door%.0f' % z, 0.9, 2.06, 0.05, MAT['doorpaint'], 'pull', 1); dd.location = (X0 - 0.06, 0.05, z); dd.rotation_euler = (0, 0, math.radians(90))
        box('s_wE%.0f' % z, X1, X1 + 0.2, Y0, Y1, z - 0.2, z + 3.0, MAT['wallpaint_d'], 0)
        box('s_wS%.0f' % z, X0, X1, Y0 - 0.2, Y0, z - 0.2, z + 3.0, MAT['wallpaint_d'], 0)
        box('s_wN%.0f' % z, X0, X1, Y1, Y1 + 0.2, z - 0.2, z + 3.0, MAT['wallpaint_d'], 0)
        # painted floor number
        fl = {-3: '3', 0: '4', 3: '5', 6: '6'}.get(int(round(z)), '')
        if fl:
            text('s_num%.0f' % z, fl, 0.42, pbr('numpaint' + fl, base=lin('#c9c2b0'), rough=0.8), (X1 - 0.005, 0.5, z + 1.55), rot=(90, 0, 90))
            text('s_lbl%.0f' % z, 'FLOOR', 0.09, MAT['numpaint' + fl], (X1 - 0.005, 0.5, z + 1.25), rot=(90, 0, 90))
        # emergency battery lamp above each floor door + on the mid landing wall
        box('s_emf%.0f' % z, X0, X0 + 0.08, 0.3, 0.6, z + 2.35, z + 2.45, MAT['whiteenamel'], 0.005)
        Lf = light('s_emLf%.0f' % z, 'SPOT', (1.0, 0.8, 0.58), 60.0, 0.05, loc=(X0 + 0.12, 0.45, z + 2.32), spot=(120, 0.7)); aim(Lf, (0.7, 0.3, -1)); S['s_emLf%.0f' % z] = Lf
        ul = box('s_em%.0f' % z, 1.2, 1.5, Y1 - 0.08, Y1, z + 1.5 + 2.0, z + 1.5 + 2.1, MAT['whiteenamel'], 0.005)
        L = light('s_emL%.0f' % z, 'SPOT', (1.0, 0.8, 0.58), 70.0, 0.05, loc=(1.35, Y1 - 0.12, z + 1.5 + 1.98), spot=(120, 0.7)); aim(L, (0, -0.6, -1)); S['s_emL%.0f' % z] = L
        if z <= floors[-1]:
            for k in range(STEP_N):   # flight A
                zz = z + (k + 1) * STEP_R; y = 0.95 + k * STEP_T
                box('s_A%.0f_%d' % (z, k), 0.05, 1.25, y, 3.45 if k == STEP_N - 1 else y + STEP_T + 0.02, zz - 0.2 if k else z - 0.05, zz, MAT['concrete_step'], 0.006)
                box('s_An%.0f_%d' % (z, k), 0.05, 1.25, y - 0.012, y + 0.03, zz - 0.012, zz + 0.002, pbr('nosing', base=lin('#3b3d3f'), rough=0.6, metal=0.5) if 'nosing' not in MAT else MAT['nosing'], 0.002)
            for k in range(STEP_N):   # flight B
                zz = z + 1.5 + (k + 1) * STEP_R; y = 3.45 - k * STEP_T
                box('s_B%.0f_%d' % (z, k), 1.45, 2.65, 0.95 if k == STEP_N - 1 else y - STEP_T - 0.02, y, zz - 0.2 if k else z + 1.45, zz, MAT['concrete_step'], 0.006)
                box('s_Bn%.0f_%d' % (z, k), 1.45, 2.65, y - 0.03, y + 0.012, zz - 0.012, zz + 0.002, MAT['nosing'], 0.002)
            box('s_spine%.0f' % z, 1.25, 1.45, 0.95, 3.45, z, z + 1.5 + 0.05, MAT['concrete'], 0) if False else None
            # inner railing between flights (steel posts + handrail following the pitch)
            for fl_, xr, za, ya, yb in (('A', 1.3, z, 0.95, 3.45), ('B', 1.4, z + 1.5, 3.45, 0.95)):
                pts = [(xr, ya, za + 0.9), (xr, yb, za + 1.5 + 0.9)]
                tube('s_rail%s%.0f' % (fl_, z), pts, 0.022, MAT['steel_dirty'], 12)
                for k in range(5):
                    u = k / 4; yy = ya + (yb - ya) * u; zz0 = za + 1.5 * u
                    cyl('s_post%s%.0f%d' % (fl_, z, k), 0.012, 0.9, MAT['steel_dirty'], 10, (xr, yy, zz0 + 0.45))
            tube('s_wallrail%.0f' % z, [(0.09, 0.95, z + 0.9), (0.09, 3.45, z + 2.4)], 0.02, MAT['steel_dirty'], 12)
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.002, 0.0025, 0.0035, 1)
    S['L_shaft'] = light('s_shaft', 'AREA', (0.6, 0.68, 0.85), 60.0, loc=(1.35, 2.2, floors[-1] + 5.6)); S['L_shaft'].data.size = 1.5; aim(S['L_shaft'], (0, 0, -1))
    # corridor on floor 5 through the open doorway (for the run in shot 19)
    if corridor_at is not None:
        piv = bpy.data.objects.new('s_corr_piv', None); sc.collection.objects.link(piv)
        dd = door_leaf('s_door_open', 0.9, 2.06, 0.05, MAT['doorpaint'], 'pull', 1); dd.location = (X0 - 0.06, 0.05, corridor_at); dd.rotation_euler = (0, 0, math.radians(160)); S['door5'] = dd
    return S
def step_z(x, y, z_floor):
    """walking surface height on the switchback at (x, y) for the level starting at z_floor"""
    if y <= 0.95: return z_floor
    if y >= 3.45: return z_floor + 1.5
    if x < 1.35: return z_floor + STEP_R * min(STEP_N, max(0, math.floor((y - 0.95) / STEP_T) + 1))
    return z_floor + 1.5 + STEP_R * min(STEP_N, max(0, math.floor((3.45 - y) / STEP_T) + 1))
def barricade(z):
    """dresser + chairs + mattress jammed into flight A of level z (the way up to floor 6)"""
    mats()
    wd = pbr('dresser', base_fn=wood(lin('#5a3f2c'), lin('#46301f'), 2.0), rough=0.55, spec=0.4)
    def tilt_in_place(o, eul_deg):   # box() geometry sits in world coords with the origin at 0: rotate about the box's own centre
        c = sum((Vector(v) for v in o.bound_box), Vector()) / 8.0
        R = Euler(tuple(math.radians(x) for x in eul_deg)).to_matrix().to_4x4()
        o.matrix_world = Matrix.Translation(c) @ R @ Matrix.Translation(-c)
    d = box('bar_dresser', 0.12, 1.18, 1.25, 1.75, z + 2 * STEP_R, z + 2 * STEP_R + 1.05, wd, 0.01); tilt_in_place(d, (-4, 0, 3))
    for k in range(3):
        box('bar_drw%d' % k, 0.15, 1.15, 1.49, 1.5, z + 3 * STEP_R + 0.1 + k * 0.28, z + 3 * STEP_R + 0.33 + k * 0.28, wd, 0.004).parent = d
    mt = box('bar_mattress', 0.15, 1.15, 1.95, 2.12, z + 0.6, z + 2.4, pbr('mattress', base_fn=grime(lin('#cfc9bd'), lin('#a8a092'), 4, 0.3, 0.8), rough=0.95, sheen=0.5), 0.05)
    tilt_in_place(mt, (-24, 0, 4)); displace(mt, 0.02, 0.3, 2)
    for k, (x, y, zz, r) in enumerate(((0.45, 1.6, z + 1.42, 30), (0.95, 1.65, z + 1.38, -50))):
        c = bpy.data.objects.new('bar_chair%d' % k, None); sc.collection.objects.link(c); c.location = (x, y, zz); c.rotation_euler = (math.radians(70 + 20 * k), math.radians(r), 0)
        box('bar_seat%d' % k, -0.22, 0.22, -0.22, 0.22, 0.42, 0.46, wd, 0.004).parent = c
        box('bar_back%d' % k, -0.22, 0.22, 0.19, 0.22, 0.46, 0.92, wd, 0.004).parent = c
        for sx in (-0.19, 0.19):
            for sy in (-0.19, 0.19): box('bar_l%d%.2f%.2f' % (k, sx, sy), sx - 0.018, sx + 0.018, sy - 0.018, sy + 0.018, 0, 0.42, wd, 0.002).parent = c
    bx = box('bar_box', 0.2, 0.7, 1.0, 1.45, z + STEP_R, z + STEP_R + 0.35, MAT['cardboard'], 0.01); tilt_in_place(bx, (0, 0, 14))
def photo_frame(pos, rot_deg=20):
    mats()
    piv = bpy.data.objects.new('photo_piv', None); sc.collection.objects.link(piv); piv.location = pos; piv.rotation_euler = (0, 0, math.radians(rot_deg))
    fr = pbr('photoframe', base=lin('#2a1d15'), rough=0.4, spec=0.5)
    for k, (a, b_, c, d) in enumerate(((-0.13, 0.13, -0.105, -0.09), (-0.13, 0.13, 0.09, 0.105), (-0.13, -0.115, -0.09, 0.09), (0.115, 0.13, -0.09, 0.09))):
        box('ph_fr%d' % k, a, b_, c, d, 0, 0.018, fr, 0.002).parent = piv
    pm = pbr('photo_img', base=(1, 1, 1), rough=0.3); nt = pm.node_tree; pb = first(nt)
    tx = node(nt, 'ShaderNodeTexImage'); tx.image = bpy.data.images.load(os.path.join(HERE, 'tex', 'photo.png')); link(nt, texco(nt, 'UV'), tx.inputs[0]); link(nt, tx.outputs['Color'], pb.inputs['Base Color'])
    p = uvplane('ph_img', 0.23, 0.18, pm); p.parent = piv; p.location = (0, 0, 0.008)
    # glass: intact / cracked (shader value CRACK)
    gm = bpy.data.materials.new('photoglass'); gm.use_nodes = True; nt = gm.node_tree; nt.nodes.clear()
    CR = val(nt, 'CRACK', 0.0)
    vo = node(nt, 'ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 9.0; link(nt, texco(nt, 'Object'), vo.inputs['Vector'])
    cr = mth(nt, 'MULTIPLY', mth(nt, 'LESS_THAN', vo.outputs['Distance'], 0.012), CR)
    gb = node(nt, 'ShaderNodeBsdfGlossy'); gb.inputs['Roughness'].default_value = 0.02
    tr = node(nt, 'ShaderNodeBsdfTransparent')
    fr_ = node(nt, 'ShaderNodeFresnel'); fr_.inputs['IOR'].default_value = 1.5
    mx = node(nt, 'ShaderNodeMixShader'); link(nt, mth(nt, 'ADD', fr_.outputs[0], 0.05), mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, gb.outputs[0], mx.inputs[2])
    wb = node(nt, 'ShaderNodeBsdfDiffuse'); wb.inputs['Color'].default_value = (0.8, 0.82, 0.85, 1)
    m2 = node(nt, 'ShaderNodeMixShader'); link(nt, mth(nt, 'MULTIPLY', cr, 0.9), m2.inputs[0]); link(nt, mx.outputs[0], m2.inputs[1]); link(nt, wb.outputs[0], m2.inputs[2])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, m2.outputs[0], o.inputs['Surface'])
    bpm = node(nt, 'ShaderNodeBump') ; bpm.inputs['Strength'].default_value = 0.6; link(nt, cr, bpm.inputs['Height']); link(nt, bpm.outputs['Normal'], gb.inputs['Normal'])
    g = uvplane('ph_glass', 0.235, 0.185, gm); g.parent = piv; g.location = (0, 0, 0.014)
    S['photo'] = piv
    # loose glass shards appear after the crunch
    sh = []
    rng = np.random.RandomState(5)
    for k in range(10):
        s = mesh_obj('ph_shard%d' % k, [(0, 0, 0), (rng.uniform(0.01, 0.03), rng.uniform(-0.01, 0.01), 0), (rng.uniform(0, 0.02), rng.uniform(0.01, 0.025), 0)], [(0, 1, 2)], MAT['glass'])
        s.parent = piv; s.location = (rng.uniform(-0.18, 0.18), rng.uniform(-0.15, 0.15), 0.002); s.rotation_euler = (0, 0, rng.uniform(0, 6.28)); s.hide_render = True; sh.append(s)
    S['shards'] = sh
    return piv
def first(nt): return next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED')

# ================================================================== SERVICE STAIRS + ROOF DOOR
# narrow straight flight along +y: x -0.55..0.55, from y 0 (z 0) to y 4.2 (z 2.7), top landing y 4.2..5.4, roof door in wall y=5.4 (double doors x -0.5..0.5)
def build_service():
    mats(); build_wiredglass()
    n = 16; rise = 2.7 / n; tread = 4.2 / n
    for k in range(n):
        box('v_st%d' % k, -0.55, 0.55, k * tread, k * tread + tread + 0.02, k * rise - 0.25, (k + 1) * rise, MAT['concrete_step'], 0.006)
        box('v_nose%d' % k, -0.55, 0.55, k * tread - 0.01, k * tread + 0.03, (k + 1) * rise - 0.012, (k + 1) * rise + 0.002, pbr('vnose', base=lin('#8c1f18'), rough=0.6) if 'vnose' not in MAT else MAT['vnose'], 0.002)
    box('v_land', -0.55, 0.55, 4.2, 5.4, 2.45, 2.7, MAT['concrete_step'], 0.01)
    box('v_bottom', -0.55, 0.55, -1.5, 0.0, -0.25, 0.0, MAT['concrete_step'], 0.01)
    box('v_wallW', -0.75, -0.55, -1.5, 5.4, -0.3, 5.5, MAT['wallpaint_d'], 0); box('v_wallE', 0.55, 0.75, -1.5, 5.4, -0.3, 5.5, MAT['wallpaint_d'], 0)
    box('v_ceil', -0.55, 0.55, -1.5, 5.4, 5.3, 5.5, MAT['concrete'], 0); box('v_wallS', -0.55, 0.55, -1.7, -1.5, -0.3, 5.5, MAT['wallpaint_d'], 0)
    tube('v_rail', [(0.47, -0.3, 0.9), (0.47, 0.0, 0.9), (0.47, 4.2, 3.6), (0.47, 4.6, 3.6)], 0.021, MAT['steel_dirty'], 12)
    for k in range(6):
        y = 0.2 + k * 0.8; cyl('v_brk%d' % k, 0.008, 0.08, MAT['steel_dirty'], 8, (0.51, y, 0.9 + y / 4.2 * 2.7 - 0.04), 'X')
    # roof door frame + double doors with pull handles
    Y = 5.4
    box('v_wallN_a', -0.55, -0.5, Y, Y + 0.2, 2.7, 5.4, MAT['wallpaint_d'], 0); box('v_wallN_b', 0.5, 0.55, Y, Y + 0.2, 2.7, 5.4, MAT['wallpaint_d'], 0)
    box('v_wallN_c', -0.55, 0.55, Y, Y + 0.2, 2.7 + 2.08, 5.4, MAT['wallpaint_d'], 0)
    dl = door_leaf('v_doorL', 0.5, 2.06, 0.05, MAT['doorpaint'], 'pull', 1, window=(0.12, 0.38, 1.3, 1.8)); dl.location = (-0.5, Y + 0.1, 2.7); S['doorL'] = dl
    dr = door_leaf('v_doorR', 0.5, 2.06, 0.05, MAT['doorpaint'], 'pull', -1, window=(0.12, 0.38, 1.3, 1.8)); dr.location = (0.5, Y + 0.1, 2.7); S['doorR'] = dr
    S['HANDLE_L'] = Vector((-0.5 + 0.43, Y + 0.1 - 0.085, 2.7 + 1.05)); S['HANDLE_R'] = Vector((0.5 - 0.43, Y + 0.1 - 0.085, 2.7 + 1.05))
    exit_sign('v_exit', (0.0, Y - 0.04, 2.7 + 2.3), facing_y=-1, size=0.3, energy=5.0)
    # emergency bulkhead light above the landing
    cyl('v_bulk', 0.08, 0.05, MAT['emerg_lamp'], 20, (0.0, 4.6, 5.26))
    S['L_bulk'] = light('v_bulkL', 'POINT', (1.0, 0.72, 0.5), 22.0, 0.05, loc=(0.0, 4.6, 5.2))
    # light leaking around the doors from the helicopter searchlight outside (animated)
    S['L_leak'] = light('v_leak', 'AREA', (0.85, 0.9, 1.0), 0.0, loc=(0, Y + 0.6, 3.8)); S['L_leak'].data.size = 1.2; aim(S['L_leak'], (0, -1, -0.3))
    lk = box('v_leakcard', -0.5, 0.5, Y + 0.35, Y + 0.36, 2.7, 4.8, emit_mat('leak', (0.85, 0.9, 1.0), 0.0), 0); S['leakcard'] = lk
    sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.0008, 0.0009, 0.0012, 1)
    return S
def chain(name, path, link_len=0.032, wire=0.0045, mat=None):
    """steel chain along a polyline: alternating torus links"""
    mat = mat or MAT['steel_dirty']
    pts = np.array(path, float); seg = np.linalg.norm(np.diff(pts, axis=0), axis=1); s = np.r_[0, np.cumsum(seg)]; L = s[-1]
    n = max(2, int(L / (link_len * 0.78)))
    objs = []
    me = torus_mesh(name + '_me', link_len * 0.5, wire)
    for i in range(n):
        u = (i + 0.5) / n * L; p = np.array([np.interp(u, s, pts[:, k]) for k in range(3)])
        u2 = min(L, u + 0.01); q = np.array([np.interp(u2, s, pts[:, k]) for k in range(3)])
        d = Vector(q - p).normalized() if np.linalg.norm(q - p) > 1e-6 else Vector((0, 0, 1))
        o = bpy.data.objects.new('%s_%d' % (name, i), me); sc.collection.objects.link(o)
        o.rotation_mode = 'QUATERNION'
        qd = d.to_track_quat('Y', 'Z'); qr = Quaternion(d, math.radians(90 * (i % 2)))
        o.rotation_quaternion = qr @ qd; o.location = Vector(p); objs.append(o)
    if not me.materials: me.materials.append(mat)
    return objs
def torus_mesh(name, R, r, nu=16, nv=8, stretch=1.6):
    if name in bpy.data.meshes: return bpy.data.meshes[name]
    V = []; F = []
    for i in range(nu):
        a = 2 * math.pi * i / nu
        for j in range(nv):
            b = 2 * math.pi * j / nv
            x = (R * 0.62 + r * math.cos(b)) * math.cos(a); y = (R + r * math.cos(b)) * math.sin(a) * stretch * 0.62; z = r * math.sin(b)
            V.append((x, y, z))
    for i in range(nu):
        for j in range(nv): F.append((i * nv + j, ((i + 1) % nu) * nv + j, ((i + 1) % nu) * nv + (j + 1) % nv, i * nv + (j + 1) % nv))
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update(); me.polygons.foreach_set('use_smooth', [True] * len(me.polygons)); return me
def padlock(name, pos, open_=True):
    p = bpy.data.objects.new(name, None); sc.collection.objects.link(p); p.location = pos
    b = box(name + '_b', -0.022, 0.022, -0.01, 0.01, -0.05, 0.0, pbr('brasslock', base=lin('#a8823e'), rough=0.35, metal=1.0), 0.004); b.parent = p
    sh = tube(name + '_sh', [(-0.013, 0, 0.0), (-0.013, 0, 0.03 + (0.015 if open_ else 0)), (0.0, 0, 0.045 + (0.015 if open_ else 0)), (0.013, 0, 0.03 + (0.015 if open_ else 0)), (0.013, 0, 0.012 if open_ else 0.0)], 0.0035, MAT['steel'], 10)
    sh.parent = p; return p

# ================================================================== ROOFTOP
# roof x -12..12, y -10..14 at z 0; parapet 1.1 m. stair bulkhead x -1.2..1.2, y -2.6..0 with the roof door on its north face (y=0)
def build_roof():
    mats()
    night_sky()
    mem = pbr('roofmem', base_fn=grime(lin('#3e3e3d'), lin('#2c2c2b'), 0.8, 0.3, 0.8), rough_fn=rough_var(0.5, 0.85, 2.0), spec=0.35,
              bump_fn=lambda nt: noise(nt, texco(nt), 12.0, 6), bump=0.2)
    box('r_roof', -12, 12, -10, 14, -0.4, 0.0, mem, 0)
    for k, (a, b_, c, d) in enumerate(((-12.3, 12.3, 14, 14.3), (-12.3, 12.3, -10.3, -10), (-12.3, -12, -10, 14), (12, 12.3, -10, 14))):
        box('r_par%d' % k, a, b_, c, d, 0, 1.1, MAT['concrete'], 0.01)
        box('r_cap%d' % k, a - 0.03, b_ + 0.03, c - 0.03, d + 0.03, 1.1, 1.16, MAT['steel_dirty'], 0.004)
    # stair bulkhead + door
    box('r_bulk', -1.3, 1.3, -2.8, -0.12, 0.0, 2.9, MAT['concrete'], 0.01)
    box('r_bulkF1', -1.3, -0.52, -0.12, 0.0, 0.0, 2.9, MAT['concrete'], 0.005); box('r_bulkF2', 0.52, 1.3, -0.12, 0.0, 0.0, 2.9, MAT['concrete'], 0.005)
    box('r_bulkF3', -0.52, 0.52, -0.12, 0.0, 2.1, 2.9, MAT['concrete'], 0.005); box('r_bulk_cap', -1.35, 1.35, -2.85, 0.05, 2.9, 3.0, MAT['steel_dirty'], 0.004)
    build_wiredglass()
    S['rdoorL'] = door_leaf('r_doorL', 0.5, 2.06, 0.05, MAT['doorpaint'], 'pull', 1, window=(0.12, 0.38, 1.3, 1.8)); S['rdoorL'].location = (-0.5, 0.03, 0.0)
    S['rdoorR'] = door_leaf('r_doorR', 0.5, 2.06, 0.05, MAT['doorpaint'], 'pull', -1, window=(0.12, 0.38, 1.3, 1.8)); S['rdoorR'].location = (0.5, 0.03, 0.0)
    # phone glow behind the door (hook): emissive backing behind the wired-glass windows + light spill through the gaps
    gm = bpy.data.materials.new('doorglow'); gm.use_nodes = True; nt = gm.node_tree; nt.nodes.clear()
    DG = val(nt, 'DOORGLOW', 0.0); em = node(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (0.55, 0.68, 1.0, 1)
    gr = node(nt, 'ShaderNodeTexGradient'); gr.gradient_type = 'SPHERICAL'; mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Location'].default_value = (0.5, 0.0, 0.5)
    mp.inputs['Scale'].default_value = (1.6, 1.6, 1.6); link(nt, texco(nt, 'Generated'), mp.inputs['Vector']); link(nt, mp.outputs['Vector'], gr.inputs['Vector'])
    link(nt, mth(nt, 'MULTIPLY', DG, mth(nt, 'ADD', 0.2, gr.outputs['Fac'])), em.inputs['Strength'])
    o_ = node(nt, 'ShaderNodeOutputMaterial'); link(nt, em.outputs[0], o_.inputs['Surface'])
    box('r_doorhole', -0.52, 0.52, -0.11, -0.1, 0.0, 2.1, gm, 0)
    box('r_doorgap', -0.5, 0.5, 0.0, 0.06, 0.0, 0.008, gm, 0)
    S['L_inside'] = light('r_inside', 'AREA', (0.6, 0.75, 1.0), 0.0, loc=(0.0, 0.25, 1.5)); S['L_inside'].data.size = 0.6; aim(S['L_inside'], (0, 1, -0.4))
    # HVAC units, vents, pipes, water tank, antenna
    for k, (x, y, w, d, h) in enumerate(((5.0, 4.0, 2.2, 1.4, 1.3), (-6.0, 6.5, 1.6, 1.6, 1.0), (7.5, -5.0, 1.2, 2.4, 1.1))):
        box('r_hvac%d' % k, x - w / 2, x + w / 2, y - d / 2, y + d / 2, 0, h, MAT['steel_dirty'], 0.02)
        cyl('r_fan%d' % k, min(w, d) * 0.3, 0.05, MAT['blackplastic'], 32, (x, y, h + 0.03))
    for k, (x, y) in enumerate(((-3, 9), (2, 11), (9, 2))):
        cyl('r_vent%d' % k, 0.12, 0.7, MAT['steel_dirty'], 16, (x, y, 0.35)); cyl('r_ventcap%d' % k, 0.2, 0.06, MAT['steel_dirty'], 16, (x, y, 0.73))
    cyl('r_tank', 1.3, 2.4, pbr('tank', base_fn=grime(lin('#6b6f70'), lin('#4f5253'), 2, 0.3, 0.8), rough=0.6, metal=0.6), 40, (-8.5, -6.0, 3.6))
    for k in range(4):
        a = k * math.pi / 2 + 0.6; cyl('r_tleg%d' % k, 0.06, 2.4, MAT['steel_dirty'], 10, (-8.5 + 1.0 * math.cos(a), -6.0 + 1.0 * math.sin(a), 1.2))
    tube('r_pipe', [(-12, 2, 0.3), (-2, 2, 0.3), (-2, -3.5, 0.3)], 0.08, MAT['steel_dirty'], 14)
    cyl('r_mast', 0.04, 9.0, MAT['steel_dirty'], 10, (10.5, 12.5, 4.5))
    # helipad marking (H in a circle) near the north edge — where the helicopter waited
    hm = pbr('paint_y', base=lin('#c9b24a'), rough=0.7)
    ring = cyl('r_padring', 3.0, 0.004, hm, 64, (0.0, 9.0, 0.002)); inner = cyl('r_padin', 2.8, 0.006, mem, 64, (0.0, 9.0, 0.003))
    for a, b_, c, d in ((-1.0, -0.7, 7.8, 10.2), (0.7, 1.0, 7.8, 10.2), (-0.7, 0.7, 8.85, 9.15)):
        box('r_H%.1f' % a, a, b_, c, d, 0.0, 0.008, hm, 0)
    # city around: dark towers, a few fires
    rng = np.random.RandomState(9); fac = facade_mat('city_fac')
    for k in range(40):
        ang = rng.uniform(0, 2 * math.pi); r = rng.uniform(35, 140); x, y = r * math.cos(ang), r * math.sin(ang)
        w = rng.uniform(8, 20); h = rng.uniform(-10, 40)
        o = box('rc%d' % k, x - w / 2, x + w / 2, y - w / 2, y + w / 2, -40, h, fac, 0)
    for k, (x, y, s) in enumerate(((-60, 80, 1.0), (90, 40, 0.7), (30, -110, 0.8))):
        light('rfire%d' % k, 'POINT', (1.0, 0.42, 0.12), 60000.0 * s, 4.0, loc=(x, y, -5))
    S['L_moon'] = light('r_moon', 'SUN', (0.55, 0.65, 0.95), 0.5, 2.0); aim(S['L_moon'], (0.4, -0.6, -0.5))
    S['L_city'] = light('r_city', 'AREA', (1.0, 0.55, 0.3), 1200.0, loc=(0, 30, -8)); S['L_city'].data.size = 40; aim(S['L_city'], (0, -1, 0.3))
    helicopter()
    return S
def helicopter():
    """light utility/rescue helicopter (~11 m), pivot 'heli' at the main rotor hub; searchlight + nav lights"""
    piv = bpy.data.objects.new('heli', None); sc.collection.objects.link(piv); piv.rotation_mode = 'XYZ'; S['heli'] = piv
    paint = pbr('heli_paint', base_fn=grime(lin('#2f3a2f'), lin('#252d25'), 3, 0.3, 0.8), rough=0.4, spec=0.5, coat=0.2)
    stripe = pbr('heli_stripe', base=lin('#c8c2b0'), rough=0.4, spec=0.5)
    # fuselage: lathe profile along +Y (nose +Y)
    prof = [(0.0, 2.6), (0.55, 2.4), (0.95, 1.8), (1.1, 0.8), (1.1, -0.6), (0.85, -1.6), (0.45, -2.3), (0.3, -2.6)]
    V = []; F = []; nseg = 28
    for i, (r, y) in enumerate(prof):
        for k in range(nseg):
            a = 2 * math.pi * k / nseg; V.append((r * math.cos(a) * 0.85, y, r * math.sin(a) * (1.0 if math.sin(a) > 0 else 0.8)))
    for i in range(len(prof) - 1):
        for k in range(nseg): F.append((i * nseg + k, i * nseg + (k + 1) % nseg, (i + 1) * nseg + (k + 1) % nseg, (i + 1) * nseg + k))
    fus = mesh_obj('heli_fus', V, F, paint, True); fus.parent = piv; fus.location = (0, 0, -1.4)
    sm = fus.modifiers.new('sub', 'SUBSURF'); sm.levels = 1; sm.render_levels = 2
    cw = pbr('heli_glass', base=(0.02, 0.025, 0.03), rough=0.05, spec=0.9)
    can = mesh_obj('heli_canopy', [(x * 1.01, y, z * 1.01) for (x, y, z) in V[:3 * nseg]], [f for f in F if max(f) < 3 * nseg], cw, True); can.parent = piv; can.location = (0, 0.05, -1.35)
    boom = cyl('heli_boom', 0.28, 5.2, paint, 16, (0, -4.9, -1.0), 'Y', r1=0.14); boom.parent = piv
    fin = box('heli_fin', -0.06, 0.06, -7.6, -6.9, -1.0, 0.4, paint, 0.03); fin.parent = piv
    hs = box('heli_hstab', -0.9, 0.9, -6.9, -6.5, -1.05, -0.98, paint, 0.02); hs.parent = piv
    for sx in (-1, 1):
        sk = tube('heli_skid%d' % sx, [(sx * 1.0, 2.0, -2.75), (sx * 1.0, 1.6, -2.85), (sx * 1.0, -1.8, -2.85)], 0.045, MAT['steel_dirty'], 10); sk.parent = piv
        for y in (1.0, -1.0):
            st = tube('heli_strut%d%.0f' % (sx, y), [(sx * 0.6, y, -2.1), (sx * 1.0, y, -2.85)], 0.04, MAT['steel_dirty'], 8); st.parent = piv
    mast = cyl('heli_mast', 0.12, 0.5, MAT['steel_dirty'], 12, (0, 0, -0.2)); mast.parent = piv
    hub = cyl('heli_hub', 0.25, 0.15, MAT['steel_dirty'], 16, (0, 0, 0.05)); hub.parent = piv
    # motion-blurred rotor disc (translucent streaks) + 4 visible blade ghosts
    rd = bpy.data.materials.new('rotor'); rd.use_nodes = True; nt = rd.node_tree; nt.nodes.clear()
    tc = texco(nt, 'Object'); sp = node(nt, 'ShaderNodeSeparateXYZ'); link(nt, tc, sp.inputs[0])
    ang = mth(nt, 'ARCTAN2', sp.outputs['Y'], sp.outputs['X']); ROT = val(nt, 'ROTOR', 0.0)
    bl = mth(nt, 'POWER', mth(nt, 'ABSOLUTE', mth(nt, 'SINE', mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', ang, ROT), 2.0))), 18.0)
    a = mth(nt, 'ADD', 0.07, mth(nt, 'MULTIPLY', bl, 0.35))
    df = node(nt, 'ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (0.03, 0.03, 0.03, 1)
    tr = node(nt, 'ShaderNodeBsdfTransparent'); mx = node(nt, 'ShaderNodeMixShader'); link(nt, a, mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, df.outputs[0], mx.inputs[2])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, mx.outputs[0], o.inputs['Surface'])
    disc = cyl('heli_rotor', 5.4, 0.02, rd, 64, (0, 0, 0.14)); disc.parent = piv
    tdisc = cyl('heli_trotor', 0.85, 0.02, rd, 32, (0.2, -7.2, -0.6), 'X'); tdisc.parent = piv
    # lights
    nav = [(-1.0, 0.5, -1.3, (1, 0.05, 0.03)), (1.0, 0.5, -1.3, (0.05, 1, 0.1))]
    S['heli_nav'] = []
    for k, (x, y, z, c) in enumerate(nav):
        b = cyl('heli_nav%d' % k, 0.06, 0.06, emit_mat('nav%d' % k, c, 30.0), 12, (x * 1.0, y, z)); b.parent = piv
    strobe = cyl('heli_strobe', 0.07, 0.05, emit_mat('strobe', (1, 1, 1), 0.0), 12, (0, -7.6, 0.45)); strobe.parent = piv; S['strobe'] = MAT['strobe']
    sl = cyl('heli_slight', 0.16, 0.2, MAT['steel'], 20, (0, 2.0, -2.45)); sl.parent = piv
    S['search'] = light('heli_search', 'SPOT', (0.92, 0.95, 1.0), 400000.0, 0.15, spot=(9, 0.25)); S['search'].parent = piv; S['search'].location = (0, 2.0, -2.6)
    # visible beam (thin volume cone)
    vm = bpy.data.materials.new('beam'); vm.use_nodes = True; nt = vm.node_tree; nt.nodes.clear()
    pv = node(nt, 'ShaderNodeVolumePrincipled'); pv.inputs['Density'].default_value = 0.0; pv.name = 'PV'
    pv.inputs['Color'].default_value = (0.8, 0.85, 0.9, 1)
    BD = val(nt, 'BEAMD', 0.012); link(nt, mth(nt, 'MULTIPLY', BD, mth(nt, 'ADD', 0.4, mth(nt, 'MULTIPLY', noise(nt, texco(nt, 'Object'), 0.7, 4), 0.9))), pv.inputs['Density'])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, pv.outputs[0], o.inputs['Volume'])
    cone = cyl('heli_beam', 0.12, 1.0, vm, 32, (0, 0, 0), r1=1.0, cap=True); cone.parent = S['search']
    S['beam'] = cone
    return piv
def set_beam(length):
    c = S['beam']; r = math.tan(math.radians(4.5)) * length
    c.scale = (r, r, length); c.location = (0, 0, -length / 2)   # spot points -Z in its own space
    c.rotation_euler = (0, math.radians(180), 0)
