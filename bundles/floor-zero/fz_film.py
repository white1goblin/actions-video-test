# Floor Zero ep1 — full 60 s film. One shared world (elevator, corridor, control room, fork), per-scene state(t_global).
import bpy, math, os, time
import numpy as np
from mathutils import Matrix, Vector, Quaternion
from fz_lib import *
import fz_scenes as FS
import fz_timeline as TL
from fz_timeline import ease
import pov_motion as M

XD = TL.XD; CY0, CY1, CH = FS.CY0, FS.CY1, FS.CH
T_ROOM = Matrix.Translation((XD, -1.28, 0)) @ Matrix.Rotation(math.pi, 4, 'Z')          # room local -> world
T_FORK = Matrix.Translation((32.8, -0.38, 0)) @ Matrix.Rotation(-math.pi / 2, 4, 'Z')   # fork local -> world
def RW(x, y, z): return T_ROOM @ Vector((x, y, z))
def FW(x, y, z): return T_FORK @ Vector((x, y, z))

def placed(fn, T, *a, **k):
    before = set(bpy.data.objects); res = fn(*a, **k)
    for o in bpy.data.objects:
        if o not in before and o.parent is None: o.matrix_world = T @ o.matrix_world
    return res

# ================================================================ corridor (x CX0..CX1, y CY0..CY1), elevator door at x 0, control door at XD
def build_corridor2():
    m = FS.mats(); T = 0.1; A, B = TL.CX0, TL.CX1; R = {}
    box('c_floor', A, B, CY0, CY1, -T, 0, m['floor_wet'])
    box('c_ceil', A, B, CY0, CY1, CH, CH + T, m['concrete_dk'])
    box('c_far', B, B + 0.05, CY0, CY1, 0, CH, m['concrete_dk']); box('c_near', A - 0.05, A, CY0, CY1, 0, CH, m['concrete_dk'])
    box('c_w1', A, B, CY1, CY1 + T, 0, CH, m['concrete'])
    for nm, a, b in (('a', A, -0.5), ('b', 0.5, XD - 0.45), ('c', XD + 0.45, B)):
        box('c_w0' + nm, a, b, CY0 - T, CY0, 0, CH, m['concrete'])
    box('c_w0top', -0.5, 0.5, CY0 - T, CY0, 2.15, CH, m['concrete']); box('c_w0top2', XD - 0.45, XD + 0.45, CY0 - T, CY0, 2.1, CH, m['concrete'])
    band = surf('band', base_fn=noise_tint(lin('#16201d'), lin('#24302b'), 4), toon=0.55, rough=0.6)
    box('band1', A, B, CY1 - 0.006, CY1, 0, 1.0, band)
    for nm, a, b in (('a', A, -0.55), ('b', 0.55, XD - 0.5), ('c', XD + 0.5, B)): box('band0' + nm, a, b, CY0, CY0 + 0.006, 0, 1.0, band)
    for s in (-1, 1): box('jamb%d' % s, s * 0.5 - 0.04, s * 0.5 + 0.04, CY0 - 0.02, CY0 + 0.03, 0, 2.19, m['steel_dk'], 0.0015)
    box('jambtop', -0.54, 0.54, CY0 - 0.02, CY0 + 0.03, 2.15, 2.21, m['steel_dk'], 0.0015)
    for s in (-1, 1): box('cjamb%d' % s, XD + s * 0.47 - 0.03, XD + s * 0.47 + 0.03, CY0 - 0.02, CY0 + 0.02, 0, 2.13, m['housing'], 0.0015)
    box('cjambtop', XD - 0.5, XD + 0.5, CY0 - 0.02, CY0 + 0.02, 2.1, 2.16, m['housing'], 0.0015)
    cyl_between('pipe1', (A, 2.36, 2.5), (B, 2.36, 2.5), 0.07, m['pipe'], outline=0.003)
    cyl_between('pipe2', (A, 2.18, 2.56), (B, 2.18, 2.56), 0.04, m['pipe'], outline=0.003)
    box('tray', A, B, 1.0, 1.3, 2.55, 2.57, m['housing'], 0.002)
    for x in np.arange(A + 0.7, B, 2.0): box('clamp%.1f' % x, x, x + 0.03, 2.1, CY1, 2.42, 2.62, m['housing'])
    for k, (x, w) in enumerate(((4.0, 1), (7.4, 0), (17.2, 1), (21.0, 0), (-6.5, 1), (-12.0, 0), (25.0, 1), (-16.0, 1))):
        y = (CY1 - 0.03 if w else CY0 + 0.03)
        box('sdoor%d' % k, x - 0.45, x + 0.45, y - 0.03, y + 0.03, 0, 2.05, m['door'], 0.002)
        box('sfrm%d' % k, x - 0.5, x + 0.5, y - 0.04, y + 0.04, 2.05, 2.12, m['housing'], 0.002)
    # control-room door leaf (hinge at XD-0.43, opens into the room = -y) + inside thumb-turn
    leaf = box('ctrl_leaf', 0, 0.88, -0.045, 0, 0, 2.06, m['door'], 0.002)
    box('ctrl_knob', 0.78, 0.82, -0.075, -0.045, 1.02, 1.08, m['chrome'], 0.001).parent = leaf
    box('ctrl_handle', 0.74, 0.84, 0.0, 0.03, 1.0, 1.03, m['chrome'], 0.001).parent = leaf
    R['leaf'] = leaf
    # flag sign «اتاق کنترل» (bigger, faces the runner), lit by a caged bulb
    sx, sz = XD - 0.78, 2.26
    box('fsign', sx - 0.014, sx + 0.014, CY0 + 0.02, CY0 + 1.02, sz - 0.15, sz + 0.15, m['housing'], 0.0015)
    sm = label_mat('sign_ctrl', 'control_big.png', lin('#ddd8c8'), lin('#0d0d0d'), toon=0.45, rough=0.55)
    quad('fsign_a', (sx - 0.015, CY0 + 0.52, sz), (0, -1, 0), (0, 0, 1), 0.92, 0.92 * 248 / 895, sm)
    quad('fsign_b', (sx + 0.015, CY0 + 0.52, sz), (0, 1, 0), (0, 0, 1), 0.92, 0.92 * 248 / 895, sm)
    box('fsign_arm', sx - 0.006, sx + 0.006, CY0, CY0 + 1.05, sz + 0.15, sz + 0.17, m['steel_dk'])
    box('cbulb', sx - 0.5 - 0.02, sx - 0.5 + 0.02, CY0 + 0.5, CY0 + 0.54, 2.55, 2.6, flat_emit('cbulb', (1.0, 0.75, 0.5), 4.0))
    light('ctrl_bulb', 'POINT', (1.0, 0.78, 0.55), 7.0, 0.05, loc=(sx - 0.5, CY0 + 0.52, 2.52))
    # emergency lights
    RL = []
    for k, (x, w, kind) in enumerate(TL.REDS):
        y = (CY1 if w else CY0); s = -1 if w else 1
        box('rh%d' % k, x - 0.14, x + 0.14, min(y, y + s * 0.09), max(y, y + s * 0.09), 2.18, 2.32, m['housing'], 0.0015)
        mm = flat_emit('redlens%d' % k, (1.0, 0.07, 0.04), 9.0)
        lens = box('rl%d' % k, x - 0.11, x + 0.11, min(y + s * 0.09, y + s * 0.095), max(y + s * 0.09, y + s * 0.095), 2.2, 2.3,
                   mm if kind != 'dead' else m['red_dead'])
        l = light('red%d' % k, 'POINT', (1.0, 0.05, 0.025), 32.0, 0.05, loc=(x, y + s * 0.2, 2.18))
        RL.append((l, mm, kind))
    wm = label_mat('wall_zero', 'wall_zero.png', (0.5, 0.5, 0.5), lin('#cfc8b6'), alpha_bg=True, toon=0.6, rough=0.85)
    quad('wall_zero', (0.75, CY1 - 0.008, 1.62), (1, 0, 0), (0, 0, 1), 1.35, 1.35 * 383 / 1219, wm)
    R['reds'] = RL
    return R

def set_reds(R, t, mult=1.0):
    for k, (l, mm, kind) in enumerate(R['reds']):
        lv = TL.red_level(k, t) * mult
        l.data.energy = 32.0 * lv; l.hide_render = lv < 0.01
        if kind != 'dead': mm.node_tree.nodes['Emission'].inputs['Strength'].default_value = 9.0 * max(lv, 0.02)

def set_leaf(R, deg):
    R['leaf'].matrix_world = Matrix.Translation((XD - 0.43, CY0 - 0.05, 0)) @ Matrix.Rotation(math.radians(deg), 4, 'Z')

# ================================================================ control room (local coords as fz_scenes.build_room; entrance hole in the back wall, exit door in the left wall)
def build_room2():
    m = FS.mats(); R = {}
    box('r_floor', -2, 2, -2.2, 1.7, -0.1, 0, m['floor_wet']); box('r_ceil', -2, 2, -2.2, 1.7, 2.6, 2.7, m['concrete_dk'])
    box('r_wf', -2, 2, 1.6, 1.7, 0, 2.6, m['concrete'])
    for nm, a, b in (('a', -2, -0.45), ('b', 0.45, 2)): box('r_wb' + nm, a, b, -2.2, -2.1, 0, 2.6, m['concrete'])
    box('r_wbt', -0.45, 0.45, -2.2, -2.1, 2.1, 2.6, m['concrete'])
    for nm, a, b in (('a', -2.2, -1.53), ('b', -0.27, 1.7)): box('r_wl' + nm, -2.0, -1.9, a, b, 0, 2.6, m['concrete'])
    box('r_wlt', -2.0, -1.9, -1.53, -0.27, 2.17, 2.6, m['concrete'])
    box('r_wr', 1.9, 2.0, -2.2, 1.7, 0, 2.6, m['concrete'])
    box('desk', -1.5, 1.5, 0.95, 1.6, 0.72, 0.77, m['wood'], 0.002, bevel=0.004)
    box('desk_front', -1.5, 1.5, 1.0, 1.04, 0.05, 0.72, m['housing'], 0.002)
    box('keyboard', -0.16, 0.16, 0.95, 1.07, 0.77, 0.795, m['plastic_dk'], 0.0012, bevel=0.004)
    box('papers', 0.55, 0.85, 0.98, 1.18, 0.77, 0.775, surf('paper', base=lin('#4f4b43'), toon=0.6, rough=0.9), 0.001)
    box('mug', -0.75, -0.68, 1.1, 1.17, 0.77, 0.86, surf('mug', base=lin('#6b2a22'), toon=0.5, rough=0.4), 0.001)
    box('rack', 1.45, 1.9, -0.2, 0.6, 0, 1.9, m['housing'], 0.002)
    for k in range(7):
        box('rack_u%d' % k, 1.44, 1.45, -0.15, 0.55, 0.3 + k * 0.22, 0.45 + k * 0.22, m['plastic_dk'], 0.001)
        box('led%d' % k, 1.435, 1.44, 0.45, 0.47, 0.38 + k * 0.22, 0.40 + k * 0.22, flat_emit('led%d' % k, (0.2, 1.0, 0.3) if k % 3 else (1.0, 0.25, 0.05), 4.0))
    box('chair_seat', -0.6, -0.1, 0.25, 0.7, 0.45, 0.52, m['plastic_dk'], 0.002); box('chair_back', -0.59, -0.11, 0.2, 0.26, 0.52, 1.0, m['plastic_dk'], 0.002)
    cyl_between('cable', (-1.5, 1.55, 0.76), (-1.5, 1.55, 0.0), 0.01, m['housing'])
    R['redm'] = flat_emit('r_redm', (1.0, 0.07, 0.04), 9.0)
    box('r_redbox', -0.08, 0.08, -2.1, -2.02, 2.15, 2.27, R['redm'])
    R['red'] = light('r_red', 'POINT', (1.0, 0.05, 0.025), 20.0, 0.05, loc=(0, -1.9, 2.2))
    R['fill'] = light('r_fill', 'AREA', (0.7, 0.8, 1.0), 6.0, 1.2, loc=(0, -0.3, 2.55))
    MON = []
    box('shelf', -0.62, 0.62, 1.08, 1.6, 1.20, 1.24, m['wood'], 0.002)
    for nm, x in (('l', -0.6), ('r', 0.58)): box('shelfleg' + nm, x, x + 0.03, 1.5, 1.55, 0.77, 1.2, m['housing'])
    for i, (x, zb) in enumerate(((-0.27, 1.24), (0.27, 1.24), (0.0, 0.77))):
        cx = x; fy = 1.12
        box('crt%d' % i, cx - 0.24, cx + 0.24, fy, fy + 0.40, zb + 0.02, zb + 0.44, m['plastic'], 0.0022, bevel=0.015)
        box('crtb%d' % i, cx - 0.17, cx + 0.17, fy + 0.38, fy + 0.52, zb + 0.08, zb + 0.38, m['plastic'], 0.002, bevel=0.01)
        box('crtbez%d' % i, cx - 0.21, cx + 0.21, fy - 0.012, fy, zb + 0.06, zb + 0.39, m['plastic_dk'], 0.0015)
        def fn(u, v, cx=cx, fy=fy, zb=zb):
            X = (u - 0.5) * 0.36; Z = (v - 0.5) * 0.28
            return (cx + X, fy - 0.014 - 0.012 * (1 - (2 * u - 1) ** 2) * (1 - (2 * v - 1) ** 2), zb + 0.225 + Z)
        scr = grid_obj('screen%d' % i, 16, 12, fn, None)
        L = light('crtl%d' % i, 'AREA', (0.5, 0.9, 0.85), 3.0, 0.36, loc=(cx, fy - 0.08, zb + 0.225)); aim(L, (0, -1, -0.2))
        MON.append((scr, L))
    R['mon'] = MON
    return R

# ================================================================ fork (local coords as fz_scenes.scene6: door frame at y -0.85, fork wall at y 3)
def build_fork():
    m = FS.mats(); W0 = 3.0; HV = 3.5; F = {}
    box('f_floor', -2.3, 2.3, -0.85, W0, -0.1, 0, m['floor_wet'])
    box('f_ceil', -2.3, 2.3, -0.85, W0 + 0.2, HV, HV + 0.1, m['concrete_dk'])
    box('f_wl', -2.4, -2.3, -0.85, W0, 0, HV, m['concrete']); box('f_wr', 2.3, 2.4, -0.85, W0, 0, HV, m['concrete'])
    for nm, a, b in (('a', -2.3, -1.9), ('b', -0.45, 0.45), ('c', 1.9, 2.3)): box('f_front' + nm, a, b, W0, W0 + 0.2, 0, HV, m['concrete'])
    for nm, a, b in (('l', -1.9, -0.45), ('r', 0.45, 1.9)): box('f_lint' + nm, a, b, W0, W0 + 0.2, 2.25, HV, m['concrete'])
    pale = surf('pale', base_fn=noise_tint(lin('#8a9690'), lin('#a8b2aa'), 3), toon=0.6, rough=0.8)
    box('s_floor', -1.9, -0.45, W0, W0 + 1.2, -0.1, 0, m['concrete'])
    for k in range(14): box('step%d' % k, -1.9, -0.45, W0 + 0.6 + k * 0.28, W0 + 6.0, 0, 0.17 * (k + 1), m['concrete'], 0.0015)
    box('s_wl', -2.0, -1.9, W0, W0 + 6, 0, 5.2, pale); box('s_wr', -0.45, -0.35, W0 + 0.2, W0 + 6, 0, 5.2, pale)
    box('s_ceil', -2.0, -0.35, W0, W0 + 6, 4.6, 4.7, pale); box('s_end', -2, -0.35, W0 + 4.6, W0 + 4.7, 0, 5.2, pale)
    cyl_between('s_rail', (-1.82, W0 + 0.6, 0.95), (-1.82, W0 + 4.6, 0.95 + 0.17 * 14.3), 0.02, m['chrome'], outline=0.0015)
    cyl_between('s_tube', (-1.6, W0 + 1.3, 2.62), (-0.75, W0 + 1.3, 2.62), 0.018, flat_emit('tube', (0.85, 0.95, 1.0), 12.0))
    light('s_light', 'AREA', (0.82, 0.93, 1.0), 70.0, 0.9, loc=(-1.17, W0 + 1.3, 2.55)).data.shape = 'RECTANGLE'
    light('s_light2', 'POINT', (0.82, 0.93, 1.0), 40.0, 0.2, loc=(-1.17, W0 + 3.4, 3.6))
    box('ex_box', -1.62, -0.72, W0 - 0.1, W0, 2.3, 2.62, m['housing'], 0.0015)
    em = label_mat('exit', 'exit.png', (0.01, 0.30, 0.10), (0.95, 1.0, 0.95), emit_ink=5.0, emit_bg=0.8, toon=0.3)
    quad('ex_q', (-1.17, W0 - 0.101, 2.46), (1, 0, 0), (0, 0, 1), 0.86, 0.29, em)
    light('ex_glow', 'POINT', (0.2, 1.0, 0.45), 4.0, 0.1, loc=(-1.17, W0 - 0.35, 2.45))
    box('d_floor', 0.45, 1.9, W0, W0 + 16, -0.1, 0, m['floor_wet'])
    box('d_ceil', 0.45, 1.9, W0, W0 + 16, 2.4, 2.5, m['concrete_dk'])
    box('d_wl', 0.35, 0.45, W0 + 0.2, W0 + 16, 0, 2.4, m['concrete_dk']); box('d_wr', 1.9, 2.0, W0, W0 + 16, 0, 2.4, m['concrete_dk'])
    box('d_end', 0.45, 1.9, W0 + 16, W0 + 16.1, 0, 2.4, m['concrete_dk'])
    box('d_red', 1.85, 1.9, W0 + 11.0, W0 + 11.2, 2.0, 2.1, flat_emit('dred', (1.0, 0.07, 0.04), 4.0))
    light('d_redl', 'POINT', (1.0, 0.05, 0.025), 6.0, 0.05, loc=(1.7, W0 + 11.1, 2.0))
    cyl_between('d_pipe', (0.6, W0 + 0.2, 2.3), (0.6, W0 + 16, 2.3), 0.05, m['pipe'], outline=0.002)
    box('m1_box', 0.55, 1.8, W0 - 0.06, W0, 2.3, 2.62, m['housing'], 0.0015)
    sm = label_mat('minus1', 'minus1.png', lin('#1b1c1e'), lin('#c9c2b0'), emit_ink=0.6, toon=0.5)
    quad('m1_q', (1.175, W0 - 0.061, 2.46), (1, 0, 0), (0, 0, 1), 1.18, 1.18 * 274 / 1277, sm)
    light('m1_bulb', 'SPOT', (1.0, 0.72, 0.45), 30.0, 0.03, loc=(1.175, W0 - 0.35, 2.78)).rotation_euler = (math.radians(30), 0, 0)
    box('m1_bulbg', 1.155, 1.195, W0 - 0.37, W0 - 0.33, 2.72, 2.76, flat_emit('bulb', (1.0, 0.7, 0.4), 3.0))
    # the choice, in the world: question stencilled across the wall above the two openings, A / B plates hanging in each opening
    qm = label_mat('q_what', 'q_what.png', (0.5, 0.5, 0.5), lin('#d8d0bc'), emit_ink=0.35, alpha_bg=True, toon=0.6, rough=0.85)
    quad('q_q', (0.0, W0 - 0.008, 3.02), (1, 0, 0), (0, 0, 1), 2.7, 2.7 * 261 / 1560, qm)
    light('q_lamp', 'SPOT', (1.0, 0.85, 0.7), 60.0, 0.05, loc=(0.0, W0 - 1.2, HV - 0.05)).rotation_euler = (math.radians(-52), 0, 0)
    for nm, x, w, png, asp, ink in (('A', -1.175, 1.38, 'optA.png', 185 / 1335, '#d9f2df'), ('B', 1.175, 1.40, 'optB.png', 173 / 1634, '#e6ddcb')):
        h = w * asp + 0.07; z = 2.02
        box('opt%s_plate' % nm, x - w / 2 - 0.03, x + w / 2 + 0.03, W0 + 0.06, W0 + 0.09, z - h / 2, z + h / 2, m['housing'], 0.0015)
        pm = label_mat('opt' + nm, png, lin('#101112'), lin(ink), emit_ink=1.6, toon=0.5, rough=0.6)
        quad('opt%s_q' % nm, (x, W0 + 0.059, z), (1, 0, 0), (0, 0, 1), w, w * asp, pm)
        for s in (-1, 1): cyl_between('opt%s_ch%d' % (nm, s), (x + s * (w / 2 - 0.05), W0 + 0.075, z + h / 2), (x + s * (w / 2 - 0.05), W0 + 0.075, 2.25), 0.005, m['steel_dk'])
    # door frame + exit leaf (closed = 180 deg; opens outwards to 70 deg)
    box('cr_jl', -0.68, -0.6, -0.95, -0.8, 0, 2.2, m['steel_dk'], 0.002); box('cr_jr', 0.6, 0.68, -0.95, -0.8, 0, 2.2, m['steel_dk'], 0.002)
    box('cr_hdr', -0.68, 0.68, -0.95, -0.8, 2.12, 2.2, m['steel_dk'], 0.002)
    F['leaf'] = box('cr_leaf', 0, 1.2, 0, 0.05, 0, 2.1, m['door'], 0.002)
    box('cr_leafbar', 0.95, 1.1, -0.04, 0.0, 1.0, 1.05, m['chrome'], 0.001).parent = F['leaf']
    light('f_dim', 'AREA', (0.75, 0.85, 1.0), 22.0, 0.8, loc=(0.2, 1.3, HV - 0.1))
    return F

def set_exit_leaf(F, open_):
    ang = math.radians(180 - 110 * open_)
    F['leaf'].matrix_world = T_FORK @ Matrix.Translation((0.6, -0.85, 0)) @ Matrix.Rotation(ang, 4, 'Z')

# ================================================================ world
def build_world():
    sc = reset(); m = FS.mats(); W = {}
    W['E'] = FS.build_elevator(doors_open=0.0)
    W['C'] = build_corridor2()
    W['R'] = placed(build_room2, T_ROOM)
    W['F'] = placed(build_fork, T_FORK)
    cr = FS.build_creature(Vector((0, 0, 0)), (1, 0), h=2.45, thick=1.7); W['cr'] = cr
    G['sc'].world.node_tree.nodes['Background'].inputs[0].default_value = (0.004, 0.002, 0.002, 1)
    compositor(fog=(0.03, 0.006, 0.006), fog_amt=0.4, mist=(2.0, 17.0))
    nt = sc.node_tree; W['fog'] = [n for n in nt.nodes if n.bl_idname == 'CompositorNodeMath'][0]
    W['fogmix'] = [n for n in nt.nodes if n.bl_idname == 'CompositorNodeMixRGB'][0]
    # arms (built once, hidden pose) + camera-relative skin lights
    Cm = set_cam((0, 0, 1.6), (0, 1, 1.6))
    for s in 'RL': pose_arm(s, HIDE['W'], HIDE['d'], HIDE['u'], hp(), Cm)
    skin_lights(Cm, Cm @ Vector((0, -0.3, -0.5)), rim_col=(1.0, 0.12, 0.06), rim=0.9)
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5
    return W

def set_fog(W, amt, col, mist=None):
    W['fog'].inputs[1].default_value = amt; W['fogmix'].inputs[2].default_value = (*col, 1)
    if mist: G['sc'].world.mist_settings.start = mist[0]; G['sc'].world.mist_settings.depth = mist[1]

def place_creature(W, pos, face_yaw_deg, vis=True):
    W['cr'].hide_render = not vis
    W['cr'].matrix_world = Matrix.Translation(pos) @ Matrix.Rotation(math.radians(face_yaw_deg + 90), 4, 'Z')

def elevator_state(W, t, digit=0, txt=False):
    E = W['E']; fl = TL.elev_light(t)
    E['L'].data.energy = E['L0'] * fl; E['L'].hide_render = fl < 0.01
    G['MATS']['lightpanel'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 4.0 * fl + 0.02
    op = TL.elev_doors(t)
    E['doorL'].location.x = -EL['dx'] * 0.98 * op; E['doorR'].location.x = EL['dx'] * 0.98 * op
    FS.set_display(E, digit)
    for dm in E['disp']: dm.node_tree.nodes[dm['em']].inputs['Strength'].default_value = 0.0 if txt else 7.0
    E['hdr_txt'].node_tree.nodes[E['hdr_txt']['em']].inputs['Strength'].default_value = (7.0 if txt else 0.0)
    return fl
EL = FS.EL

# ================================================================ camera: look-at keys -> yaw/pitch channels (PCHIP), + handheld noise
NZ = [M.Noise(900 + 7 * i) for i in range(8)]
class CamTrack:
    def __init__(self, keys):
        rows = []; prev = None
        for k in keys:
            t, eye, tgt = k[0], Vector(k[1]), Vector(k[2]); roll = k[3] if len(k) > 3 else 0.0; lens = k[4] if len(k) > 4 else 21
            d = (tgt - eye).normalized(); yaw = math.degrees(math.atan2(d.y, d.x)); pitch = math.degrees(math.asin(max(-1, min(1, d.z))))
            if prev is not None:
                while yaw - prev > 180: yaw -= 360
                while yaw - prev < -180: yaw += 360
            if len(k) > 5 and k[5] is not None: yaw = k[5] + 360 * round((prev - k[5]) / 360) if prev is not None else k[5]   # explicit yaw (turn direction)
            prev = yaw; rows.append((t, eye.x, eye.y, eye.z, yaw, pitch, roll, lens))
        A = np.array(rows); self.tr = [M.Track(list(zip(A[:, 0], A[:, j]))) for j in range(1, 8)]
    def __call__(self, t):
        return [float(tr(t)) for tr in self.tr]

def cam_set(vals, hand=1.0, extra=None, focus=None, fstop=4.0, t=0.0):
    x, y, z, yaw, pitch, roll, lens = vals
    yaw += hand * 0.35 * M.fbm(NZ[0], t, 0.35); pitch += hand * 0.28 * M.fbm(NZ[1], t, 0.3); roll += hand * 0.25 * M.fbm(NZ[2], t, 0.25)
    z += hand * 0.003 * math.sin(t * 2 * math.pi * 0.27)
    if extra: x += extra[0]; y += extra[1]; z += extra[2]; yaw += extra[3]; pitch += extra[4]; roll += extra[5]
    eye = Vector((x, y, z)); cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    d = Vector((cy * cp, sy * cp, sp))
    return set_cam(eye, eye + d * 3.0, roll=roll, lens=lens, focus=focus or 3.0, fstop=fstop)

# ================================================================ hands: keys (t, kind, W, d, u, params) kind 'c' camera space / 'w' world / 'run' / 'hide'
RELAX = dict(ci=0.12, cm=0.2, cr=0.28, cp=0.34, th=0.2, tha=0.5, sp=0.25, fl=-5.0, dv=0.0, tw=0.0)
def hp(**kw):
    d = dict(RELAX); d.update(kw); return hand_params(**d)
HIDE = dict(W=(0.13, -0.78, -0.30), d=(-0.2, 0.9, -0.3), u=(-0.5, 0.3, 0.8))
FIST = hp(ci=0.55, cm=0.62, cr=0.68, cp=0.72, th=0.45, tha=0.35, sp=0.08, fl=4.0)
OPEN = hp(ci=0.06, cm=0.08, cr=0.12, cp=0.16, sp=0.42, fl=-12.0)
def run_pose(side, t):
    ph = TL.run_phase(t); sw = math.sin(math.pi * ph + (0 if side == 'R' else math.pi)); v = min(TL.run_v(t) / 3.0, 1.0)
    W = (0.12 - 0.03 * sw * v, -0.25 + 0.07 * sw * v, -0.40 - 0.08 * sw * v); d = (-0.3, 0.72 - 0.2 * sw * v, -0.6)
    return W, d, (-0.6, 0.2, 0.75)
def _cam_space(side, key, Cm, t):
    kind = key[1]
    if kind == 'hide': W, d, u = HIDE['W'], HIDE['d'], HIDE['u']
    elif kind == 'run': W, d, u = run_pose(side, t)
    elif kind == 'c': W, d, u = key[2], key[3], key[4]
    else:
        Wd = key[2](t) if callable(key[2]) else key[2]
        Ci = Cm.inverted(); R = Ci.to_3x3()
        W = np.array(Ci @ Vector(Wd)); d = np.array(R @ Vector(key[3])); u = np.array(R @ Vector(key[4]))
        if side == 'L': mx = np.array([-1, 1, 1.0]); W, d, u = W * mx, d * mx, u * mx
    p = key[5] if len(key) > 5 and key[5] else (FIST if kind == 'run' else RELAX)
    return np.array(W, float), M.nrm(np.array(d, float)), M.nrm(np.array(u, float)), p
def hand_eval(side, keys, t, Cm):
    if t <= keys[0][0]: k0 = k1 = keys[0]; s = 0
    elif t >= keys[-1][0]: k0 = k1 = keys[-1]; s = 0
    else:
        i = max(j for j in range(len(keys)) if keys[j][0] <= t); k0, k1 = keys[i], keys[i + 1]
        s = ease(k0[0], k1[0], t)
    a = _cam_space(side, k0, Cm, t); b = _cam_space(side, k1, Cm, t)
    W = a[0] + (b[0] - a[0]) * s; d = M.nrm(a[1] + (b[1] - a[1]) * s); u = M.nrm(a[2] + (b[2] - a[2]) * s)
    p = {kk: a[3][kk] + (b[3][kk] - a[3][kk]) * s for kk in a[3]}
    tr = 0.0025 * np.array([M.fbm(NZ[3 + (side == 'L')], t, 1.3), M.fbm(NZ[5], t + (side == 'L') * 9, 1.1), 0])
    sh = (0.20, -0.26, 0.14) if (k0[1] == 'run' or k1[1] == 'run') else None
    pose_arm(side, W + tr, d, u, p, Cm, shoulder=sh)
    hidden = (a[0][1] < -0.6 and b[0][1] < -0.6)
    for o in (G['arm' + side][1], G['arm' + side + '_up']): o.hide_render = hidden

# ================================================================ per-frame driver with motion blur (keys camera + arm rigs at t +- half frame)
def keyed_objects():
    obs = [G['CAM']]
    for s in 'RL': obs += [G['arm' + s][0], G['arm' + s + '_up']]
    return obs
def render_prep(pose_fn, t, blur=True):
    obs = keyed_objects()
    for o in obs: o.animation_data_clear()
    sc = G['sc']
    if not blur:
        pose_fn(t); sc.render.use_motion_blur = False; return
    sc.render.use_motion_blur = True
    for dt, fr in ((-0.5 / 24, 9.5), (0.5 / 24, 10.5), (0.0, 10.0)):
        pose_fn(t + dt)
        for o in obs:
            mw = o.matrix_world.copy(); loc, rot, scl = mw.decompose()
            o.location = loc; o.scale = scl
            if o.rotation_mode == 'QUATERNION':
                qp = G.setdefault('QPREV', {})
                if fr != 9.5 and o.name in qp: rot.make_compatible(qp[o.name])
                o.rotation_quaternion = rot; qp[o.name] = rot.copy()
            else: o.rotation_euler = rot.to_euler('XYZ')
            for path in ('location', 'scale', 'rotation_quaternion' if o.rotation_mode == 'QUATERNION' else 'rotation_euler'):
                o.keyframe_insert(path, frame=fr)
            if o.type == 'ARMATURE':
                for pb in o.pose.bones: pb.keyframe_insert('rotation_quaternion', frame=fr)
    sc.frame_set(10)

# ================================================================ SCENE 2 (8-17 s): speaker, display, doors open by themselves, corridor, slow head turn
S1_EYE = Vector((0.625, 0.8 - 0.02 - 0.012, 1.34)) + Vector((-0.36, -0.46, 0.20)); S1_TGT = Vector((0.60, 0.78, 1.30))
HDR = Vector((0.0, 0.778, 2.225))
def scene2():
    W = build_world()
    cam = CamTrack([(8.0, S1_EYE, S1_TGT), (8.7, S1_EYE + Vector((0, 0, 0.005)), (0.58, 0.78, 1.36)),
                    (9.7, (0.14, 0.14, 1.58), HDR), (10.6, (0.12, 0.12, 1.58), HDR + Vector((0.02, 0, -0.03))),
                    (11.15, (0.08, 0.24, 1.60), (0.0, 0.82, 1.38)), (11.7, (0.08, 0.28, 1.60), (0.0, 0.82, 1.45)),
                    (12.6, (0.05, 0.48, 1.60), (0.75, 2.62, 1.62)), (13.6, (0.05, 0.52, 1.60), (2.8, 2.4, 1.5)),
                    (14.4, (0.05, 0.60, 1.60), (0.6, 2.62, 1.55)), (15.3, (0.05, 0.66, 1.60), (0.2, 2.62, 1.52)),
                    (16.2, (0.02, 0.88, 1.59), (-3.0, 2.3, 1.45)), (17.0, (0.0, 1.0, 1.58), (-16.0, 1.75, 1.28), 0, 24)])
    R = [(8.0, 'hide'), (10.85, 'hide'), (11.45, 'w', (0.07, 0.56, 1.30), (-0.08, 0.95, 0.15), (0.25, -0.15, 0.95), OPEN),
         (11.95, 'w', (0.07, 0.46, 1.26), (-0.08, 0.95, 0.05), (0.25, -0.15, 0.95), hp(ci=0.2, cm=0.25, cr=0.3, cp=0.35, sp=0.3)),
         (12.7, 'hide')]
    L = [(8.0, 'hide'), (15.4, 'hide'), (16.3, 'w', (-0.43, 0.74, 1.32), (-0.35, 0.93, 0.05), (-0.75, 0.0, 0.65),
                                             hp(ci=0.55, cm=0.6, cr=0.62, cp=0.65, th=0.5, sp=0.1, fl=-6.0)), (17.0, 'w', (-0.43, 0.74, 1.32), (-0.35, 0.93, 0.05), (-0.75, 0.0, 0.65), hp(ci=0.6, cm=0.65, cr=0.66, cp=0.68, th=0.5, sp=0.1, fl=-6.0))]
    def pose(t):
        thud = 0.0035 * math.exp(-max(t - 13.25, 0) * 9) * (t > 13.25)
        Cm = cam_set(cam(t), extra=(0, 0, -thud, 0, -thud * 60, 0), focus=2.2 if t > 12 else 0.8, t=t)
        hand_eval('R', R, t, Cm); hand_eval('L', L, t, Cm)
        move_skin_lights(Cm, Cm @ Vector((0, -0.3, -0.5)), scale=1.0)
        return Cm
    def state(t):
        fl = elevator_state(W, t, 0); set_reds(W['C'], t); set_leaf(W['C'], -58); set_exit_leaf(W['F'], 0)
        place_creature(W, Vector((-16.0, 1.75, 0)), 0, vis=False)
        G['SKL'][2].data.color = (0.75, 0.85, 1.0) if t < 11.6 else (1.0, 0.2, 0.1); G['SKL'][2].data.energy = 0.8
        op = TL.elev_doors(t); set_fog(W, 0.35 * op, (0.03, 0.006, 0.006), (3.0, 18.0))
        render_prep(pose, t, blur=True)
        return dict(doors=round(op, 2))
    return state

# ================================================================ SCENE 3 (17-25 s): the shadow, blackout, closer; step back; display; lights die; rush out and run
def scene3():
    W = build_world()
    cam = CamTrack([(17.0, (0.0, 1.0, 1.58), (-16.0, 1.75, 1.28), 0, 24), (18.1, (-0.03, 1.02, 1.585), (-16.0, 1.75, 1.30), 0.6, 26),
                    (19.0, (-0.03, 1.02, 1.585), (-8.4, 1.75, 1.20), 0.8, 26), (19.35, (-0.02, 0.96, 1.58), (-8.4, 1.75, 1.15), 0.5, 26),
                    (20.15, (0.02, 0.25, 1.57), (-0.5, 1.6, 1.25), 0, 22), (20.75, (0.02, 0.08, 1.57), HDR, 0, 21),
                    (21.45, (0.02, 0.06, 1.57), HDR + Vector((0.03, 0, -0.02)), 0, 21), (21.95, (0.03, 0.12, 1.57), (-0.2, 1.4, 1.3), 0, 21),
                    (22.35, (0.04, 0.18, 1.57), (0.1, 1.5, 1.35), 0, 21), (22.85, (0.05, 0.95, 1.56), (2.5, 2.0, 1.45), 0, 21),
                    (23.2, (TL.run_x(23.2), TL.run_y(23.2), 1.56), (TL.run_x(23.2) + 6, 1.72, 1.45), 0, 20)])
    R = [(17.0, 'hide'), (19.25, 'hide'), (19.85, 'c', (0.09, -0.17, -0.50), (-0.25, 0.8, -0.5), (0.1, 0.25, 1.0), OPEN),
         (20.5, 'c', (0.10, -0.24, -0.46), (-0.25, 0.75, -0.55), (0.1, 0.25, 1.0), hp(ci=0.25, cm=0.3, cr=0.35, cp=0.4, sp=0.3)),
         (20.9, 'hide'), (22.15, 'hide'), (22.5, 'c', (0.08, -0.12, -0.42), (-0.1, 0.5, -0.85), (-0.3, 0.9, 0.3), OPEN), (22.95, 'run'), (25.0, 'run')]
    jamb = (17.0, 'w', (-0.43, 0.74, 1.32), (-0.35, 0.93, 0.05), (-0.75, 0.0, 0.65), hp(ci=0.6, cm=0.65, cr=0.66, cp=0.68, th=0.5, sp=0.1, fl=-6.0))
    L = [jamb, (19.2,) + jamb[1:], (19.5, 'hide'), (19.9, 'c', (0.10, -0.20, -0.48), (-0.28, 0.78, -0.5), (0.15, 0.25, 1.0), OPEN),
         (20.5, 'c', (0.12, -0.26, -0.45), (-0.28, 0.75, -0.55), (0.15, 0.25, 1.0), hp(ci=0.25, cm=0.3, cr=0.35, cp=0.4, sp=0.3)),
         (20.9, 'hide'), (22.7, 'hide'), (23.1, 'run'), (25.0, 'run')]
    def pose(t):
        ex = [0, 0, 0, 0, 0, 0]
        if t >= 22.9:
            k = ease(22.9, 23.4, t); ph = TL.run_phase(t)
            ex = [0, 0.02 * math.sin(math.pi * ph) * k, -0.03 * math.cos(2 * math.pi * ph) * k, 0, -1.2 * math.cos(2 * math.pi * ph) * k, 1.6 * math.sin(math.pi * ph) * k]
            vals = cam(t)
            if t > 23.2:
                vals[0] = TL.run_x(t); vals[1] = TL.run_y(t); vals[3] = 2.0 * math.sin(t * 0.9); vals[4] = -4.0; vals[6] = 20
            Cm = cam_set(vals, hand=1.5, extra=ex, focus=4.0, t=t)
        else:
            jolt = 0.006 * math.exp(-max(t - TL.ELEV_DIE, 0) * 8) * (t > TL.ELEV_DIE)
            Cm = cam_set(cam(t), extra=(0, 0, -jolt, 0, -jolt * 80, 0), focus=9.0 if t < 19.3 else 1.0, t=t)
        hand_eval('R', R, t, Cm); hand_eval('L', L, t, Cm)
        dark = TL.CR_BLACKOUT[0] <= t < TL.CR_BLACKOUT[1]
        move_skin_lights(Cm, Cm @ Vector((0, -0.3, -0.5)), scale=0.12 if dark else (0.9 if t < TL.ELEV_DIE else 0.55))
        return Cm
    def state(t):
        txt = 20.4 <= t
        elevator_state(W, t, 0, txt=txt); set_reds(W['C'], t); set_leaf(W['C'], -58); set_exit_leaf(W['F'], 0)
        cx = TL.creature_x(t); sway = 0.04 * math.sin(t * 1.7)
        place_creature(W, Vector((cx, 1.75 + sway, 0)), 0, vis=not (TL.CR_BLACKOUT[0] <= t < TL.CR_BLACKOUT[1]) and t < 22.0)
        G['SKL'][2].data.color = (1.0, 0.12, 0.06); G['SKL'][2].data.energy = 1.0
        set_fog(W, 0.55, (0.035, 0.007, 0.007), (2.0, 17.0))
        render_prep(pose, t, blur=True)
        return dict(cx=round(cx, 2))
    return state

# ================================================================ SCENE 4 (25-37 s): the run, lights die behind, look back, «اتاق کنترل», slam, lock, three knocks
def scene4():
    W = build_world()
    # yaw offsets: look back over the left shoulder 28.0-29.4; door turn 33.9 ->; inside: turn around to face the door
    look = M.Track([(27.95, 0), (28.35, 150), (28.95, 158), (29.4, 4), (29.6, 0)])
    lookp = M.Track([(27.95, 0), (28.35, -6), (29.4, -2), (29.6, 0)])
    inside = CamTrack([(33.95, (29.55, 1.72, 1.57), (31.0, 1.0, 1.5), 0, 20), (34.4, (30.05, 0.85, 1.57), (30.15, -2.0, 1.45), 0, 20, -88),
                       (34.75, (30.30, 0.05, 1.57), (30.2, -2.0, 1.45), 0, 20, -95), (35.1, (30.38, -0.18, 1.57), (29.9, 0.8, 1.35), 0, 20, 112),
                       (35.4, (30.38, -0.22, 1.57), (30.15, 0.8, 1.30), 0, 20), (35.75, (30.36, -0.25, 1.57), (30.3, 0.8, 1.15), 0, 20),
                       (36.0, (30.33, -0.26, 1.57), (30.1, 0.8, 1.40), 0, 20), (37.0, (30.32, -0.30, 1.57), (30.05, 0.8, 1.42), 0, 20)])
    leafpt = lambda t: (Matrix.Translation((XD - 0.43, CY0 - 0.05, 0)) @ Matrix.Rotation(math.radians(TL.ctrl_leaf_angle(t)), 4, 'Z')) @ Vector((0.62, -0.12, 1.22))
    R = [(25.0, 'run'), (33.75, 'run'), (34.25, 'c', (0.13, -0.14, -0.42), (-0.2, 0.55, -0.8), (-0.4, 0.85, 0.35), OPEN),
         (34.7, 'w', leafpt, (0.1, 0.6, 0.8), (0, -1, 0.15), OPEN), (35.2, 'w', leafpt, (0.1, 0.6, 0.8), (0, -1, 0.15), OPEN),
         (35.9, 'w', (30.12, 0.64, 1.30), (0.05, 0.55, 0.85), (0, -1, 0.1), hp(ci=0.1, cm=0.12, cr=0.16, cp=0.2, sp=0.3, fl=-25)),
         (36.95, 'w', (30.12, 0.64, 1.30), (0.05, 0.55, 0.85), (0, -1, 0.1), hp(ci=0.18, cm=0.22, cr=0.26, cp=0.3, sp=0.25, fl=-25))]
    knob = (XD - 0.43 + 0.80, CY0 - 0.05 - 0.10, 1.05)
    L = [(25.0, 'run'), (33.6, 'run'), (34.1, 'hide'), (35.25, 'hide'), (35.5, 'w', knob, (0.3, 0.8, 0.2), (-0.2, -0.2, 0.95), hp(ci=0.5, cm=0.6, cr=0.65, cp=0.7, th=0.7, tha=0.2, sp=0.05)),
         (35.7, 'w', knob, (0.3, 0.8, 0.2), (-0.6, -0.2, 0.75), hp(ci=0.55, cm=0.62, cr=0.66, cp=0.7, th=0.75, tha=0.2, sp=0.05)), (36.1, 'hide'), (37.0, 'hide')]
    def pose(t):
        if t < 33.95:
            ph = TL.run_phase(t); x, y = TL.run_x(t), TL.run_y(t); v = TL.run_v(t) / 3.5
            bob = -0.034 * math.cos(2 * math.pi * ph) * (0.6 + 0.4 * v); sway = 0.022 * math.sin(math.pi * ph)
            yaw = look(t) + 1.5 * math.sin(math.pi * ph) + 2.0 * math.sin(t * 0.7) - 26 * ease(33.2, 33.95, t)
            pitch = -3.5 + lookp(t) - 1.5 * math.cos(2 * math.pi * ph) + 6 * ease(31.0, 33.0, t) * (1 - ease(33.2, 33.9, t))
            roll = 2.2 * math.sin(math.pi * ph) + (-6 if look(t) > 60 else 0)
            Cm = cam_set((x, y + sway, 1.56 + bob, yaw, pitch, roll, 20), hand=1.5, focus=4.0, t=t)
        else:
            k = ease(33.95, 34.4, t)
            shake = 0.004 * math.exp(-max(t - TL.SLAM, 0) * 10) * (t > TL.SLAM)
            kn = sum(0.0018 * math.exp(-max(t - kt, 0) * 14) * (t > kt) for kt in TL.KNOCKS_S4)
            Cm = cam_set(inside(t), hand=1.0 + 0.4 * (1 - k), extra=(0, 0, -shake, 0, -shake * 60 - kn * 120, 0), focus=0.9 if t > 34.6 else 2.0, t=t)
        hand_eval('R', R, t, Cm); hand_eval('L', L, t, Cm)
        move_skin_lights(Cm, Cm @ Vector((0, -0.3, -0.5)), scale=0.6 if t < 34.3 else 0.75)
        return Cm
    def state(t):
        elevator_state(W, t, 0, txt=True); set_reds(W['C'], t); set_leaf(W['C'], TL.ctrl_leaf_angle(t)); set_exit_leaf(W['F'], 0)
        cx = TL.creature_x(t)
        place_creature(W, Vector((cx, 1.72, 0)), 0, vis=t < 30.5)
        G['SKL'][2].data.color = (1.0, 0.12, 0.06) if t < 34.3 else (0.5, 0.95, 0.85); G['SKL'][2].data.energy = 1.0
        set_fog(W, 0.55 if t < 34.3 else 0.1, (0.03, 0.006, 0.006), (1.5, 16.0))
        W['R']['red'].data.energy = 20.0
        render_prep(pose, t, blur=True)
        return dict(x=round(TL.run_x(t), 2), cx=round(cx, 2))
    return state

# ================================================================ SCENE 5 (37-49 s): CCTV — monitor 3 shows the room without her; the shadow comes in; nobody; «تو اولین نفر نیستی.»
FEEDCAMS = {0: ((31.0, 2.35, 2.45), (19.0, 1.5, 1.0), 16), 1: ((0.68, -0.68, 2.25), (-0.35, 0.55, 0.8), 14),
            2: (tuple(RW(1.75, 1.45, 2.45)), tuple(RW(-0.4, -0.9, 0.9)), 14)}
def crt_text_img(png, out_png, W=320, H=240, seed=1, hfrac=0.22):
    """black CRT with Persian text (pale green), scanlines + noise, as a Blender image"""
    li = bpy.data.images.load(os.path.join(TEX, png)); lw, lh = li.size
    la = np.array(li.pixels[:], dtype=np.float32).reshape(lh, lw, 4)[..., 3]
    out = np.zeros((H, W, 3), np.float32) + 0.015
    wpx = int(W * 0.86); hpx = int(wpx * lh / lw)
    ys = (np.arange(hpx) * lh / hpx).astype(int); xs = (np.arange(wpx) * lw / wpx).astype(int); al = la[ys][:, xs][..., None]
    y0 = (H - hpx) // 2; x0 = (W - wpx) // 2
    out[y0:y0 + hpx, x0:x0 + wpx] = out[y0:y0 + hpx, x0:x0 + wpx] * (1 - al) + np.array((0.78, 1.0, 0.86)) * al
    rng = np.random.RandomState(seed); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    out *= (0.80 + 0.20 * (np.sin(yy * math.pi / 1.5) ** 2))[..., None]
    out += (rng.rand(H, W, 1) - 0.5) * 0.05
    o = bpy.data.images.new(os.path.basename(out_png), W, H); px = np.concatenate([np.clip(out, 0, 1), np.ones((H, W, 1), np.float32)], -1)
    o.pixels.foreach_set(px.astype(np.float32).ravel()); return o

def scene5():
    W = build_world(); sc = G['sc']; cam_o = G['CAM']
    OUT = os.environ.get('OUTDIR', '/tmp'); os.makedirs(OUT, exist_ok=True)
    MON = W['R']['mon']
    feedfill = [light('feedfill%d' % i, 'POINT', (0.9, 0.9, 1.0), 0.0, 0.3, loc=FEEDCAMS[i][0]) for i in range(3)]
    for f in feedfill:      # feed fills exist before light linking? (linking was set in build_world) -> exclude arms manually
        f.light_linking.receiver_collection = bpy.data.collections.get('rx_noskin')
    S = {}
    def render_feed(i, t, seed):
        arms = [o for o in G['ARMS']]; hid = [o.hide_render for o in arms]
        for o in arms: o.hide_render = True
        eye, tgt, lens = FEEDCAMS[i]
        rx, ry, samp, dof, mb = sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples, cam_o.data.dof.use_dof, sc.render.use_motion_blur
        m0 = cam_o.matrix_world.copy(); lens0 = cam_o.data.lens
        for o in keyed_objects(): o.animation_data_clear()
        sc.render.resolution_x, sc.render.resolution_y = 320, 240; sc.cycles.samples = 16; cam_o.data.dof.use_dof = False; sc.use_nodes = False
        sc.render.use_motion_blur = False
        feedfill[i].data.energy = (40.0, 25.0, 30.0)[i]
        set_cam(eye, tgt, lens=lens)
        sc.render.filepath = os.path.join(OUT, 'feed_src%d.png' % i); bpy.ops.render.render(write_still=True)
        feedfill[i].data.energy = 0.0
        sc.render.resolution_x, sc.render.resolution_y = rx, ry; sc.cycles.samples = samp; cam_o.data.dof.use_dof = dof; sc.use_nodes = True
        sc.render.use_motion_blur = mb; cam_o.matrix_world = m0; cam_o.data.lens = lens0
        for o, h in zip(arms, hid): o.hide_render = h
        return sc.render.filepath
    def to_screen(i, src, seed):
        img = FS.crt_feed(src, 'cam%d.png' % (i + 1), os.path.join(OUT, 'feed%d_%d.png' % (i, seed)), seed)
        S[i]['tex'].image = img; S[i]['em'].inputs['Strength'].default_value = 1.6
    # base world state at 38 s for the static feeds
    def world_at(t, feed_t=None):
        elevator_state(W, t, 0, txt=True); set_reds(W['C'], t); set_leaf(W['C'], 0.0); set_exit_leaf(W['F'], 0)
        W['R']['red'].data.energy = 20.0
    world_at(38.0)
    place_creature(W, Vector((TL.creature_x(38.0), 1.72, 0)), 0, vis=True)
    t0 = time.time()
    srcs = {0: render_feed(0, 38.0, 0), 1: render_feed(1, 38.0, 1)}
    place_creature(W, Vector((0, 0, 0)), 0, vis=False)
    srcs[2] = render_feed(2, 38.0, 2); empty3 = srcs[2] + '.empty.png'
    import shutil; shutil.copy(srcs[2], empty3); srcs[2] = empty3
    G['feed_s'] = round(time.time() - t0, 1)
    for i, (scr, L) in enumerate(MON):
        mat = FS.screen_mat('scr%d' % i, bpy.data.images.new('blank%d' % i, 8, 8)); scr.data.materials.append(mat)
        S[i] = dict(tex=[n for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage'][0], em=mat.node_tree.nodes['Emission'], L=L)
    txt_img = crt_text_img('notfirst.png', 'notfirst_crt.png')
    black_img = bpy.data.images.new('crtblack', 8, 8); black_img.pixels.foreach_set(np.tile(np.array([0.01, 0.012, 0.012, 1], np.float32), 64))
    m3 = RW(0, 1.106, 0.995); m1 = RW(-0.27, 1.106, 1.465); m2 = RW(0.27, 1.106, 1.465); spot = RW(0, 0.08, 1.42)
    cam = CamTrack([(37.0, (30.32, -0.30, 1.57), (30.05, 0.8, 1.42), 0, 20), (37.35, (30.32, -0.35, 1.57), (31.2, 0.2, 1.45), 0, 20, 30),
                    (37.95, (30.2, -0.75, 1.56), (30.0, -2.4, 1.25), 0, 19, -92), (38.7, tuple(spot), (30.0, -2.4, 1.22), 0, 19),
                    (39.2, tuple(spot), tuple(m1), 0, 19), (39.75, tuple(spot), tuple(m2), 0, 19), (40.2, tuple(spot), tuple(m3), 0, 19),
                    (42.0, tuple(RW(0, 0.62, 1.12)), tuple(m3), 0, 24), (43.55, tuple(RW(0, 0.64, 1.12)), tuple(m3), 0, 24),
                    (43.85, tuple(RW(0, 0.55, 1.18)), tuple(RW(1.0, -1.0, 1.3)), 0, 20, 40), (44.25, tuple(RW(0, 0.45, 1.2)), tuple(RW(0, -2.1, 1.3)), 0, 19, 90),
                    (45.35, tuple(RW(0.02, 0.45, 1.2)), tuple(RW(-0.1, -2.1, 1.25)), 0, 19), (45.85, tuple(RW(0, 0.6, 1.13)), tuple(m3), 0, 24, -90),
                    (49.0, tuple(RW(0, 0.66, 1.11)), tuple(m3), 0, 25)])
    desk = lambda s: (tuple(RW(0.26 * s, 0.98, 0.80)), tuple(T_ROOM.to_3x3() @ Vector((0.12 * s, 1.0, -0.06))), (0, 0, 1))
    pf = hp(ci=0.08, cm=0.1, cr=0.14, cp=0.18, th=0.15, tha=0.6, sp=0.32, fl=-4.0)
    grip = hp(ci=0.35, cm=0.4, cr=0.45, cp=0.5, th=0.3, tha=0.5, sp=0.2, fl=-4.0)
    R = [(37.0, 'w', (30.12, 0.64, 1.30), (0.05, 0.55, 0.85), (0, -1, 0.1), hp(ci=0.18, cm=0.22, cr=0.26, cp=0.3, sp=0.25, fl=-25)), (37.4, 'hide'), (38.4, 'hide'),
         (38.95, 'w') + desk(1) + (pf,), (41.5, 'w') + desk(1) + (pf,), (42.8, 'w') + desk(1) + (grip,), (43.55, 'w') + desk(1) + (grip,), (43.8, 'hide'),
         (45.6, 'hide'), (46.0, 'w') + desk(1) + (grip,), (49.0, 'w') + desk(1) + (grip,)]
    L = [(37.0, 'hide'), (38.5, 'hide'), (39.05, 'w') + desk(-1) + (dict(pf, sp=0.3, th=0.2),), (42.8, 'w') + desk(-1) + (grip,), (43.55, 'w') + desk(-1) + (grip,),
         (43.8, 'hide'), (45.7, 'hide'), (46.15, 'w') + desk(-1) + (grip,), (49.0, 'w') + desk(-1) + (grip,)]
    def pose(t):
        Cm = cam_set(cam(t), hand=0.8, focus=0.55 if t > 41 and not (43.7 < t < 45.6) else (2.2 if 43.7 < t < 45.6 else 1.1), fstop=3.2, t=t)
        hand_eval('R', R, t, Cm); hand_eval('L', L, t, Cm)
        move_skin_lights(Cm, Cm @ Vector((0, -0.3, -0.5)), scale=0.8)
        return Cm
    hold = [None]
    def state(t, frame=0):
        world_at(t)
        place_creature(W, Vector((0, 0, 0)), 0, vis=False)
        G['SKL'][2].data.color = (0.5, 0.95, 0.85); G['SKL'][2].data.energy = 0.9
        set_fog(W, 0.0, (0.01, 0.01, 0.01))
        # monitor 3 feed: the door opens 40.4-41.3 (only on the feed), the shadow walks in 41.0-43.2 and stands behind her spot
        def feed3_at(tt, seed):
            set_leaf(W['C'], -75.0 * ease(40.4, 41.3, tt))
            a = ease(41.0, 43.2, tt); p = Vector((XD, 0.95, 0)).lerp(Vector((XD - 0.05, -0.82, 0)), a)
            place_creature(W, p + Vector((0.03 * math.sin(tt * 3.1), 0, 0)), -90 + 8 * math.sin(tt * 1.3), vis=tt >= 41.0)
            src = render_feed(2, tt, seed)
            set_leaf(W['C'], 0.0); place_creature(W, Vector((0, 0, 0)), 0, vis=False)
            return src
        if t < 40.35: f3 = srcs[2]
        elif t < 43.6: f3 = feed3_at(t, frame)
        else:
            if hold[0] is None:
                import shutil; src = feed3_at(43.5, 7); hold[0] = src + '.hold.png'; shutil.copy(src, hold[0])
            f3 = hold[0]
        for i in range(3):
            if t < 45.85:
                to_screen(i, f3 if i == 2 else srcs[i], frame * 3 + i)
                S[i]['L'].data.energy = 3.0
            else:
                on = (i == 2 and t >= 46.55)
                S[i]['tex'].image = txt_img if on else black_img
                S[i]['em'].inputs['Strength'].default_value = 1.4 if on else 0.4
                S[i]['L'].data.energy = 1.6 if on else 0.15
        render_prep(pose, t, blur=True)
        return dict(feed_s=G['feed_s'])
    return state

# ================================================================ SCENE 6 (49-59.9 s): speaker, red light blinks, three knocks, exit door opens itself, the fork + the choice
def scene6():
    W = build_world()
    spot2 = RW(0, 0.66, 1.11)
    cam = CamTrack([(49.0, tuple(spot2), tuple(RW(0, 1.106, 0.995)), 0, 25), (49.4, tuple(spot2 + Vector((0, 0.05, 0.02))), tuple(RW(0, 1.106, 1.02)), 0, 24),
                    (50.3, (30.1, -1.3, 1.57), (30.6, 0.2, 1.5), 0, 21, 72), (50.9, (30.1, -1.2, 1.57), (30.0, 0.86, 1.75), 0, 21),
                    (53.2, (30.1, -1.15, 1.57), (30.0, 0.86, 1.72), 0, 22), (53.95, (30.15, -1.1, 1.57), (31.95, -0.38, 1.35), 0, 21),
                    (54.55, (30.7, -0.85, 1.58), (31.95, -0.38, 1.45), 0, 20), (55.0, (31.5, -0.42, 1.59), (34.5, -0.38, 1.9), 0, 19),
                    (55.6, (32.45, -0.38, 1.6), (35.8, -0.38, 2.45), 0, 17), (56.5, (32.6, -0.30, 1.6), (35.8, 0.12, 2.42), 0, 17),
                    (57.4, (32.75, -0.38, 1.6), (35.8, -0.95, 2.40), 0, 17), (58.2, (32.85, -0.40, 1.6), (35.8, -0.45, 2.45), 0, 17)])
    R = [(49.0, 'w', tuple(RW(0.26, 0.98, 0.80)), tuple(T_ROOM.to_3x3() @ Vector((0.12, 1.0, -0.06))), (0, 0, 1), hp(ci=0.35, cm=0.4, cr=0.45, cp=0.5, th=0.3, tha=0.5, sp=0.2)),
         (49.5, 'hide'), (51.0, 'hide'), (51.4, 'c', (0.10, -0.30, -0.36), (-0.2, 0.75, -0.6), (-0.5, 0.3, 0.8), FIST), (53.4, 'c', (0.10, -0.30, -0.36), (-0.2, 0.75, -0.6), (-0.5, 0.3, 0.8), FIST),
         (53.85, 'hide'), (54.05, 'hide'), (54.45, 'c', (0.08, -0.14, -0.44), (-0.12, 0.5, -0.85), (-0.3, 0.9, 0.3), OPEN), (54.9, 'c', (0.10, -0.22, -0.42), (-0.15, 0.6, -0.78), (-0.3, 0.9, 0.3), hp(ci=0.2, cm=0.25, cr=0.3, cp=0.35, sp=0.3)),
         (55.35, 'hide'), (59.9, 'hide')]
    jl = (FW(-0.6, -0.8, 1.25)[0] + 0.02, FW(-0.6, -0.8, 1.25)[1] - 0.06, 1.25)
    L = [(49.0, 'w', tuple(RW(-0.26, 0.98, 0.80)), tuple(T_ROOM.to_3x3() @ Vector((-0.12, 1.0, -0.06))), (0, 0, 1), hp(ci=0.35, cm=0.4, cr=0.45, cp=0.5, th=0.3, tha=0.5, sp=0.2)),
         (49.45, 'hide'), (54.6, 'hide'), (54.95, 'w', jl, (0.9, 0.4, 0.1), (-0.3, 0.3, 0.9), hp(ci=0.5, cm=0.55, cr=0.6, cp=0.62, th=0.5, sp=0.1)), (55.3, 'hide'), (59.9, 'hide')]
    def pose(t):
        kn = sum(0.0022 * math.exp(-max(t - kt, 0) * 12) * (t > kt) for kt in TL.KNOCKS_S6)
        ex = (0, 0, 0, 0, -kn * 140, 0)
        if 54.3 < t < 55.6:
            ph = (t - 54.3) * 3.2; k = ease(54.3, 54.6, t) * (1 - ease(55.3, 55.6, t))
            ex = (0, 0, -0.02 * math.cos(2 * math.pi * ph) * k, 0, -0.8 * math.cos(2 * math.pi * ph) * k, 1.2 * math.sin(math.pi * ph) * k)
        Cm = cam_set(cam(t), hand=0.9, extra=ex, focus=3.3 if t > 54.8 else 2.0, t=t)
        hand_eval('R', R, t, Cm); hand_eval('L', L, t, Cm)
        move_skin_lights(Cm, Cm @ Vector((0, -0.3, -0.5)), scale=0.8)
        return Cm
    txt_img = crt_text_img('notfirst.png', 'notfirst_crt6.png')
    black_img = bpy.data.images.new('crtblack6', 8, 8); black_img.pixels.foreach_set(np.tile(np.array([0.01, 0.012, 0.012, 1], np.float32), 64))
    for i, (scr, Lm) in enumerate(W['R']['mon']):
        mat = FS.screen_mat('scr6_%d' % i, txt_img if i == 2 else black_img); scr.data.materials.append(mat)
        mat.node_tree.nodes['Emission'].inputs['Strength'].default_value = 1.4 if i == 2 else 0.4
        Lm.data.energy = 1.6 if i == 2 else 0.15
    def state(t):
        elevator_state(W, t, 0, txt=True); set_reds(W['C'], t); set_leaf(W['C'], 0.0); set_exit_leaf(W['F'], TL.exit_leaf(t))
        place_creature(W, Vector((0, 0, 0)), 0, vis=False)
        rr = TL.room_red(t); W['R']['red'].data.energy = 26.0 * rr; W['R']['redm'].node_tree.nodes['Emission'].inputs['Strength'].default_value = 9.0 * rr + 0.2
        G['SKL'][2].data.color = (1.0, 0.15, 0.08) if t < 54.6 else (0.75, 0.9, 1.0); G['SKL'][2].data.energy = 0.8
        fk = ease(54.3, 55.2, t); set_fog(W, 0.45 * fk, (0.012, 0.012, 0.016), (3.0, 14.0))
        render_prep(pose, t, blur=True)
        return dict(red=rr)
    return state
