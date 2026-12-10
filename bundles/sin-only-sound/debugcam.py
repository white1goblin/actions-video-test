# third-person debug view of a POV frame (where the eye, hands, girl body and props really are)
import bpy, os, math, json
from mathutils import Vector, Matrix
from sbase import CAM, CAM_D, sc, cyl, emit_mat, yaw_pitch_matrix, yaw_of, pitch_of
def shoot(f, OUT, meta):
    Cm = CAM.matrix_world.copy(); eye = Cm.translation.copy()
    fwd = (Cm.to_3x3() @ Vector((0, 0, -1))); fh = Vector((fwd.x, fwd.y, 0)).normalized() if fwd.xy.length > 1e-3 else Vector((0, 1, 0))
    side = fh.cross(Vector((0, 0, 1)))
    mk = bpy.data.objects.get('dbg_eye') or cyl('dbg_eye', 0.02, 0.02, emit_mat('dbgm', (1, 0, 1), 20.0), 12, (0, 0, 0))
    mk.location = eye
    for o in bpy.data.objects:
        if o.type not in ('MESH', 'CURVES') or o.hide_render or not o.visible_camera: continue
        cs_ = [o.matrix_world @ Vector(c) for c in o.bound_box]
        mn = Vector((min(c.x for c in cs_), min(c.y for c in cs_), min(c.z for c in cs_))); mx = Vector((max(c.x for c in cs_), max(c.y for c in cs_), max(c.z for c in cs_)))
        if all(mn[i] - 0.25 <= eye[i] <= mx[i] + 0.25 for i in range(3)):
            print('FRAME NEAR', f, o.name, tuple(round(v, 2) for v in mn), tuple(round(v, 2) for v in mx), flush=True)
    ty, tp = CAM_D.type, CAM_D.dof.use_dof; lens = CAM_D.lens; cs = CAM_D.clip_start
    CAM_D.type = 'PERSP'; CAM_D.dof.use_dof = False; CAM_D.lens = 18; CAM_D.clip_start = 0.25
    sideview = meta.get('shot') in os.environ.get('DEBUGSIDE', '').split(',')
    if meta.get('shot') in os.environ.get('DEBUGHAND', '').split(','):
        import sbase as SB
        for s in 'RL':
            if SB.HMESH[s].hide_render: continue
            Mh = SB.hand_m(s)
            for nm, off, col in (('p', 0.035, (1, 0, 0)), ('n', -0.035, (0, 0.3, 1))):
                o = bpy.data.objects.get('dbg_%s%s' % (s, nm)) or cyl('dbg_%s%s' % (s, nm), 0.008, 0.008, emit_mat('dbgc' + nm, col, 30.0), 10, (0, 0, 0))
                o.location = Mh @ Vector((0, 0.06, off))
            hp = Mh @ Vector((0, 0.06, 0))
            pos = hp + (eye - hp).normalized() * 0.45 + Vector((0, 0, 0.12))
            d = hp - pos; CAM_D.type = 'PERSP'; CAM_D.dof.use_dof = False; CAM_D.lens = 35; CAM_D.clip_start = 0.02
            CAM.matrix_world = yaw_pitch_matrix(pos, yaw_of(d), pitch_of(d))
            sc.render.filepath = os.path.join(OUT, '%04d.png' % (f + 20000)); bpy.ops.render.render(write_still=True)
            json.dump({'shot': meta.get('shot')}, open(os.path.join(OUT, '%04d.json' % (f + 20000)), 'w'))
            print('FRAME', f + 20000, 'debughand', s, flush=True)
            break
    hidden = []
    if sideview:
        pre = ('l_', 'b_', 'e_', 'c_', 's_', 'v_', 'r_', 'k5_', 'city', 'rc', 'bar_', 'ph_', 'heli')
        for o in bpy.data.objects:
            if o.name.startswith(pre) and not o.hide_render and o.type != 'LIGHT': o.hide_render = True; hidden.append(o)
        pos = eye + side * 2.2 - Vector((0, 0, 0.35)); tgt = eye - Vector((0, 0, 0.45)) + fh * 0.2
    else:
        pos = eye - fh * 1.1 + side * 0.9 + Vector((0, 0, 0.45))
        tgt = eye + fh * 0.35 - Vector((0, 0, 0.45))
    d = tgt - pos; CAM.matrix_world = yaw_pitch_matrix(pos, yaw_of(d), pitch_of(d))
    ex = sc.view_settings.exposure; sc.view_settings.exposure = ex + 2.0
    sc.render.filepath = os.path.join(OUT, '%04d.png' % (f + 10000)); bpy.ops.render.render(write_still=True)
    m = dict(meta); m.pop('peep', None); json.dump(m, open(os.path.join(OUT, '%04d.json' % (f + 10000)), 'w'))
    sc.view_settings.exposure = ex; CAM.matrix_world = Cm; CAM_D.type = ty; CAM_D.dof.use_dof = tp; CAM_D.lens = lens; CAM_D.clip_start = cs
    mk.location = (0, 0, -100)
    for o in hidden: o.hide_render = False
    print('FRAME', f + 10000, 'debugcam', flush=True)
