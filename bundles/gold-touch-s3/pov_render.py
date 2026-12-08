# Gold Touch seq2 driver (name kept so the pov-hands workflow runs it): blender -b -noaudio -P pov_render.py
# env FRAMES "0-839" or "10,20", OUTDIR, SAMP, RX/RY, EXPO; CHECK=1 adds penetration/DOF/camera checks to the per-frame json;
# DRY=1 evaluates frames without rendering (writes a tiny placeholder png so the workflow's post step still works)
import os, sys, time, json
os.environ.setdefault('RX', '1920'); os.environ.setdefault('RY', '1080'); os.environ.setdefault('EXPO', '0.0'); os.environ.setdefault('SAMP', '64')
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
import gt_film as F
from fz_lib import G
fr = []
for p in os.environ.get('FRAMES', '200').split(','):
    p = p.strip()
    if not p: continue
    if '-' in p: a, b = p.split('-'); fr += list(range(int(a), int(b) + 1))
    else: fr.append(int(p))
DRY = os.environ.get('DRY') == '1'; CHECK = DRY or os.environ.get('CHECK') == '1'
OUT = os.environ.get('OUTDIR', os.path.join(os.getcwd(), 'raw')); os.makedirs(OUT, exist_ok=True)
t00 = time.time(); S = F.build(); print('SCENE built %.1fs' % (time.time() - t00), flush=True)
for f in fr:
    t1 = time.time(); meta = F.frame_state(S, f / 24.0); meta['frame'] = f
    if CHECK:
        try: F.check(S, f / 24.0, meta, G['armR'][0], G['armL'][0])
        except Exception as e: meta['check_err'] = repr(e)
    path = os.path.join(OUT, '%04d.png' % f)
    if DRY:
        im = bpy.data.images.get('dry') or bpy.data.images.new('dry', 8, 8); im.filepath_raw = path; im.file_format = 'PNG'; im.save()
    else:
        G['sc'].render.filepath = path; bpy.ops.render.render(write_still=True)
    meta['render_s'] = round(time.time() - t1, 1); json.dump(meta, open(os.path.join(OUT, '%04d.json' % f), 'w'))
    print('FRAME', f, 'took %.1fs' % (time.time() - t1), 'total %.1fs' % (time.time() - t00), json.dumps({k: meta[k] for k in meta if k.startswith(('pen', 'coc'))}), flush=True)
print('DONE', flush=True)
