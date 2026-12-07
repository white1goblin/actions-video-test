# driver: blender -b -noaudio -P fz_render.py   env ITEMS="156-300,..." (GLOBAL film frames), OUTDIR, SAMP, RX, RY
# legacy items "sN" still render the style-test stills.
import bpy, os, sys, time, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fz_scenes as S
import fz_film as F
import fz_timeline as TL
from fz_lib import G
items = []
for part in os.environ.get('ITEMS', '200').split(','):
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
    n = int(it[1:]); st = getattr(S, 'scene%d' % n)(); meta = st(0.0, still=True) or {}; meta['scene'] = n
    render(os.path.join(OUT, 'still_%d.png' % n), meta)
fr = sorted(i for i in items if isinstance(i, int))
by = {}
for f in fr: by.setdefault(TL.scene_of(f), []).append(f)
for n in sorted(by):
    t1 = time.time()
    if n == 1: st0 = S.scene1(); st = lambda t, f: st0(t - TL.CLIP_OFF / 24.0)
    else:
        st1 = getattr(F, 'scene%d' % n)()
        st = (lambda t, f: st1(t, f)) if n == 5 else (lambda t, f: st1(t))
    print('SCENE', n, 'setup %.1fs' % (time.time() - t1), flush=True)
    for f in by[n]:
        t = f / 24.0; meta = st(t, f) or {}; meta['frame'] = f; meta['scene'] = n
        render(os.path.join(OUT, '%04d.png' % f), meta)
print('DONE', flush=True)
