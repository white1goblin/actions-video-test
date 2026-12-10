# "Only Sound" (sin-only-sound) driver. Entry name kept as pov_render.py so pov-hands.yml runs it.
# FRAMES = film frame numbers 0..4319 (24 fps). Frames of different shots are rendered in separate Blender processes.
import bpy, os, sys, json, time, subprocess, traceback
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
def parse_frames(s):
    out = []
    for part in s.split(','):
        part = part.strip()
        if not part: continue
        if '-' in part: a, b = part.split('-'); out += list(range(int(a), int(b) + 1))
        else: out.append(int(part))
    return out
import importlib.util
spec = importlib.util.spec_from_file_location('stable', os.path.join(HERE, 'stable.py')); ST = importlib.util.module_from_spec(spec); spec.loader.exec_module(ST)
FR = parse_frames(os.environ.get('FRAMES', '0'))
groups = {}
for f in FR: groups.setdefault(ST.shot_of(f), []).append(f)
OUT = os.environ.get('OUTDIR', os.path.join(os.getcwd(), 'frames')); os.makedirs(OUT, exist_ok=True)
if len(groups) > 1 and not os.environ.get('ZGROUP'):
    for g, fl in groups.items():
        env = dict(os.environ); env['ZGROUP'] = str(g); env['FRAMES'] = ','.join(map(str, fl))
        print('SUBPROCESS', g, fl, flush=True)
        subprocess.run([bpy.app.binary_path, '-b', '-noaudio', '-P', os.path.abspath(__file__)], env=env)
    print('DONE'); sys.exit(0)
SID = list(groups.keys())[0]
T0 = time.time()
if SID is None or SID.startswith('card'):
    import numpy as np
    RX = int(os.environ.get('RX', '1280')); RY = int(os.environ.get('RY', '720'))
    img = bpy.data.images.new('black', RX, RY); img.pixels.foreach_set(np.tile(np.array([0, 0, 0, 1], np.float32), RX * RY))
    for f in FR:
        img.filepath_raw = os.path.join(OUT, '%04d.png' % f); img.file_format = 'PNG'; img.save()
        sid = SID or 'none'; T = (f - ST.START.get(sid, f)) / 24.0
        json.dump(dict(shot=sid, card=sid, T=T, scene=ST.shot_info(sid)[1] if SID else 0), open(os.path.join(OUT, '%04d.json' % f), 'w'))
        print('FRAME', f, sid, 'took 0.0s', flush=True)
    print('DONE'); sys.exit(0)
try:
    import sshots as SH
    SH.setup(SID)
except Exception:
    traceback.print_exc(); print('Error: setup failed', SID, flush=True); sys.exit(1)
from sbase import sc
print('SCENE setup done %.1fs' % (time.time() - T0), flush=True)
for f in FR:
    t1 = time.time()
    try:
        meta = SH.frame(SID, f)
    except Exception:
        traceback.print_exc(); print('Error: frame setup failed', SID, f, flush=True); continue
    sc.render.filepath = os.path.join(OUT, '%04d.png' % f)
    bpy.ops.render.render(write_still=True)
    if SID in os.environ.get('DEBUGCAM', '').split(','):
        import debugcam; debugcam.shoot(f, OUT, meta)
    meta['render_s'] = round(time.time() - t1, 1)
    json.dump(meta, open(os.path.join(OUT, '%04d.json' % f), 'w'))
    print('FRAME', f, SID, 'took %.1fs' % (time.time() - t1), 'total %.1fs' % (time.time() - T0), flush=True)
print('DONE')
