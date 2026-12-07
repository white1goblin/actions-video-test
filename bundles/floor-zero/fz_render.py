# driver: blender -b -noaudio -P fz_render.py   env ITEMS="s1,s3,0-5" (sN = still of scene N, numbers = scene-1 clip frames), OUTDIR, SAMP, RX, RY
import bpy, os, sys, time, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fz_scenes as S
from fz_lib import G
items = []
for part in os.environ.get('ITEMS', 's1').split(','):
    part = part.strip()
    if not part: continue
    if part.startswith('s'): items.append(part)
    elif '-' in part: a, b = part.split('-'); items += [int(x) for x in range(int(a), int(b) + 1)]
    else: items.append(int(part))
OUT = os.environ.get('OUTDIR', os.path.join(os.getcwd(), 'raw')); os.makedirs(OUT, exist_ok=True)
t00 = time.time()
def render(path, meta):
    sc = G['sc']; t1 = time.time(); sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    meta['render_s'] = round(time.time() - t1, 1); json.dump(meta, open(path[:-4] + '.json', 'w'))
    print('FRAME', os.path.basename(path), 'render %.1fs' % meta['render_s'], 'total %.1fs' % (time.time() - t00), flush=True)
for it in [i for i in items if isinstance(i, str)]:
    n = int(it[1:]); t1 = time.time()
    st = getattr(S, 'scene%d' % n)(); meta = st(0.0, still=True) or {}; meta['setup_s'] = round(time.time() - t1, 1); meta['scene'] = n
    render(os.path.join(OUT, 'still_%d.png' % n), meta)
fr = [i for i in items if isinstance(i, int)]
if fr:
    st = S.scene1()
    for f in fr:
        meta = st(f / 24.0); meta['frame'] = f
        render(os.path.join(OUT, '%04d.png' % f), meta)
print('DONE', flush=True)
