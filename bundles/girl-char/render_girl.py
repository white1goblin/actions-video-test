# render_girl.py — stills / expression grid frames / animation frames of the girl character.
#   ITEMS=portrait,profile,expr_neutral,...,0-95  OUTDIR=dir  (SAMP, RX, RY, DENOISE env as gl.py)
import bpy, os, sys, time, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import gl as L, build_girl as BG, shots as S
from mathutils import Vector, Matrix

EXPR = {
    'neutral': {},
    'blink': {'blink_L': 1.0, 'blink_R': 1.0},
    'worried': {'brow_worried_L': 1.0, 'brow_worried_R': 1.0, 'brow_down_L': 0.15, 'brow_down_R': 0.15, 'frown': 0.35, 'mouth_press': 0.2},
    'scared': {'brow_worried_L': 1.0, 'brow_worried_R': 1.0, 'brow_up_L': 0.6, 'brow_up_R': 0.6, 'wide_L': 0.8, 'wide_R': 0.8, 'mouth_open': 0.3, 'frown': 0.3},
    'smile': {'smile': 0.55, 'squint_L': 0.25, 'squint_R': 0.25, 'brow_up_L': 0.1, 'brow_up_R': 0.1},
    'talk_A': {'vis_A': 1.0},
    'talk_O': {'vis_O': 1.0},
}
# Persian line "نمی‌دونم" (namidunam, "I don't know"): viseme track (frame, key)
LINE = [(58, 'vis_E', 0.35), (61, 'vis_A', 0.9), (64, 'vis_MBP', 1.0), (67, 'vis_I', 0.9), (70, 'vis_E', 0.45), (73, 'vis_U', 1.0),
        (77, 'vis_E', 0.3), (80, 'vis_A', 0.85), (84, 'vis_MBP', 1.0)]

def setup():
    L.reset()
    BG.build(); BG.build_face_details(); BG.build_hair(); BG.build_clothes(); BG.build_rig(); BG.pose_idle()
    S.world_bg()
    eC = BG.CH['eyeC']; hc = Vector((0, eC[0][1] + 0.02, eC[0][2] - 0.02)); S.lights(hc)
    L.compositor()
    return hc

def set_keys(vals):
    kb = BG.CH['body'].data.shape_keys.key_blocks
    for k in kb[1:]: k.value = vals.get(k.name, 0.0)

def look_at_world(target_world):
    """move the eyes_look control so both eyes aim at a world point (eyes_look is parented to Root, never posed)"""
    arm = BG.CH['arm']; pb = arm.pose.bones['eyes_look']; eC = BG.CH['eyeC']
    mid = (Vector(eC[0]) + Vector(eC[1])) / 2
    d = (Vector(target_world) - mid).normalized(); want = mid + d * 0.45
    rest = pb.bone.head_local
    pb.location = pb.bone.matrix_local.to_3x3().inverted() @ (want - rest)

def animate(cam_eye):
    arm = BG.CH['arm']; kb = BG.CH['body'].data.shape_keys.key_blocks; sc = L.G['sc']
    sc.frame_start = 0; sc.frame_end = 95
    def kf(obj_path, frame, val):
        k, attr = obj_path; setattr(k, 'value', val) if attr == 'value' else None; k.keyframe_insert(attr, frame=frame)
    def sk(name, frame, v): kb[name].value = v; kb[name].keyframe_insert('value', frame=frame)
    for k in kb[1:]: k.value = 0; k.keyframe_insert('value', frame=0)
    # blinks
    for f0 in (8, 66):
        for nm in ('blink_L', 'blink_R'):
            sk(nm, f0, 0); sk(nm, f0 + 2, 1); sk(nm, f0 + 4, 1); sk(nm, f0 + 7, 0)
    # eyes: camera -> left (screen left) -> camera
    eC = BG.CH['eyeC']; mid = (Vector(eC[0]) + Vector(eC[1])) / 2
    left = mid + Vector((-0.6, -0.5, -0.02))
    pb = arm.pose.bones['eyes_look']
    for f, tgt in ((0, cam_eye), (16, cam_eye), (21, left), (40, left), (45, cam_eye), (95, cam_eye)):
        look_at_world(tgt); pb.keyframe_insert('location', frame=f)
    # head: slight turn toward the look, then back + small settle
    hb = arm.pose.bones['head']; hb.rotation_mode = 'XYZ'; nb = arm.pose.bones['neck_01']; nb.rotation_mode = 'XYZ'
    for f, yaw, nod in ((0, 0, 0), (18, 0, 0), (28, 7, -1.5), (42, 7, -1.5), (52, -1, 1.0), (60, 0, 2.0), (95, 1.5, 1.0)):
        hb.rotation_euler = (math.radians(nod), math.radians(-yaw * 0.6), 0); hb.keyframe_insert('rotation_euler', frame=f)
        nb.rotation_euler = (0, math.radians(-yaw * 0.4), 0); nb.keyframe_insert('rotation_euler', frame=f)
    # brows go worried (and stay), slight frown
    for nm in ('brow_worried_L', 'brow_worried_R'): sk(nm, 48, 0); sk(nm, 56, 0.85); sk(nm, 95, 0.8)
    sk('frown', 50, 0); sk('frown', 58, 0.25); sk('frown', 95, 0.2)
    # the line: visemes with short attack/release, mouth closes at the end
    vis = sorted(set(v for _, v, _ in LINE))
    for v in vis: sk(v, LINE[0][0] - 3, 0)
    for i, (f, v, a) in enumerate(LINE):
        for o in vis:
            if o != v: kb[o].value = 0.0; kb[o].keyframe_insert('value', frame=f)
        sk(v, f, a)
    for v in vis: sk(v, LINE[-1][0] + 4, 0)
    # interpolation: bezier for everything (default) ; hair sway runs from drivers
    arm['hair_sway'] = 1.4; arm.keyframe_insert('["hair_sway"]', frame=0)

def main():
    items = os.environ.get('ITEMS', 'portrait').split(','); out = os.environ.get('OUTDIR', '/tmp/gc2/out'); os.makedirs(out, exist_ok=True)
    hc = setup(); sc = L.G['sc']; RX, RY = sc.render.resolution_x, sc.render.resolution_y
    if os.environ.get('SAVE'):
        cam = S.cam_orbit(hc + Vector((0, 0, -0.05)), -16, 1.6, 110, pitch_deg=3)
        animate(cam.translation.copy()); sc.frame_set(0)
        bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=os.environ['SAVE'], compress=True); print('SAVED', flush=True)
    frames = []
    for it in items:
        if not it: continue
        if it[0].isdigit():
            if '-' in it: a, b = it.split('-'); frames += list(range(int(a), int(b) + 1))
            else: frames.append(int(it))
            continue
        t0 = time.time(); sc.frame_set(0); set_keys({})
        sc.render.resolution_x, sc.render.resolution_y = RX, RY
        if it == 'portrait': S.cam_orbit(hc + Vector((0, 0, float(os.environ.get('CAMZ', '-0.05')))), float(os.environ.get('YAW', '-16')), 1.6, float(os.environ.get('LENS', '110')), pitch_deg=3)
        elif it == 'profile': S.cam_orbit(Vector((0, -0.055, hc.z - 0.05)), -90, 1.6, 110, pitch_deg=2)
        elif it == 'back': S.cam_orbit(hc + Vector((0, 0.03, -0.05)), 180, 1.6, 100, pitch_deg=2)
        elif it == 'hand':
            tt = BG.CH['tat']; arm = BG.CH['arm']; bpy.context.view_layer.update()
            # follow the posed right hand: camera looks at the back of the hand
            hb = arm.pose.bones['hand_r']; M = arm.matrix_world @ hb.matrix
            c = M @ Vector((0, 0.05, 0)); S.cam_orbit(c, -100, 0.5, 120, pitch_deg=10)
        elif it.startswith('expr_'):
            set_keys(EXPR[it[5:]]); sc.render.resolution_x, sc.render.resolution_y = int(os.environ.get('EX_RX', '600')), int(os.environ.get('EX_RY', '720'))
            S.cam_orbit(hc + Vector((0, 0, -0.012)), -12, 1.2, float(os.environ.get('EX_LENS', '185')), pitch_deg=1)
        sc.render.filepath = os.path.join(out, 'still_%s.png' % it)
        bpy.ops.render.render(write_still=True); print('FRAME %s %.1f' % (it, time.time() - t0), flush=True)
    if frames:
        cam = S.cam_orbit(hc + Vector((0, 0, -0.05)), -16, 1.6, 110, pitch_deg=3)
        animate(cam.translation.copy())
        sc.render.resolution_x, sc.render.resolution_y = RX, RY
        for f in frames:
            t0 = time.time(); sc.frame_set(f); sc.render.filepath = os.path.join(out, '%04d.png' % f)
            bpy.ops.render.render(write_still=True); print('FRAME %d %.1f' % (f, time.time() - t0), flush=True)
    print('DONE', flush=True)
main()
