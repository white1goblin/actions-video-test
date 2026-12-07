# render.py — GH runner render driver. env: ITEMS (still_<view> or frame numbers), OUTDIR, SAMP, RX, RY, DENOISE
import bpy, os, sys, math, time
from mathutils import Vector
sc = bpy.context.scene
items = [i for i in os.environ.get('ITEMS', 'still_front').split(',') if i]
OUT = os.environ.get('OUTDIR', '/tmp/out'); os.makedirs(OUT, exist_ok=True)
sc.render.engine = 'CYCLES'
sc.cycles.device = 'CPU'
sc.cycles.samples = int(os.environ.get('SAMP', '48'))
sc.cycles.use_denoising = os.environ.get('DENOISE', '1') == '1'
sc.cycles.denoiser = 'OPENIMAGEDENOISE'
try:
    sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'; sc.cycles.denoising_prefilter = 'ACCURATE'
except Exception: pass
sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.01
sc.render.resolution_x = int(os.environ.get('RX', '1080')); sc.render.resolution_y = int(os.environ.get('RY', '1920'))
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_depth = '8'
sc.cycles.max_bounces = 8; sc.cycles.transparent_max_bounces = 16
sc.render.use_persistent_data = True
cam = sc.camera
VIEWS = {'front': (0, 0.62, -0.02, 70), 'q34': (32, 0.62, -0.02, 70), 'bust': (0, 1.05, -0.09, 60), 'face': (0, 0.42, 0.0, 70),
         'hand': None}
for it in items:
    t0 = time.time()
    if it.startswith('still_'):
        v = it[6:]
        fr = int(os.environ.get('STILL_FRAME', '64'))
        if v == 'end': fr = sc.frame_end
        sc.frame_set(fr)
        if v in VIEWS and VIEWS[v]:
            cam.animation_data_clear() if cam.animation_data else None; cam.data.animation_data_clear() if cam.data.animation_data else None
            yaw, dist, dz, lens = VIEWS[v]
            fc = Vector(sc['fc']); tt = fc + Vector((0, 0, dz)); r = math.radians(yaw)
            cam.location = tt + Vector((math.sin(r) * dist, -math.cos(r) * dist, 0.01))
            cam.rotation_euler = (tt - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = lens
            rg = bpy.data.objects['Rig']; eyes = [(rg.matrix_world @ rg.pose.bones[b].head) for b in ('eye.L', 'eye.R')]
            ec = (eyes[0] + eyes[1]) * 0.5
            cam.data.dof.use_dof = True; cam.data.dof.focus_distance = (ec - cam.location).length; cam.data.dof.aperture_fstop = float(os.environ.get('FSTOP', '5.6'))
        sc.render.filepath = os.path.join(OUT, it + '.png')
    else:
        f = int(it); sc.frame_set(f)
        sc.render.filepath = os.path.join(OUT, 'f%04d.png' % f)
    bpy.ops.render.render(write_still=True)
    print('FRAME %s %.1f s' % (it, time.time() - t0), flush=True)
print('DONE')
