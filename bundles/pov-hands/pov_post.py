# v2 post: bloom, radial motion blur on the blast, capped flash, vignette, eyelids, fade, grain.
# usage: python3 pov_post.py in_dir out_dir      (reads NNNN.png + optional NNNN.json written by pov_render.py)
import sys, os, json, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom, map_coordinates
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pov_motion as M

def radial_blur(a, cx, cy, amount, n=12):
    """zoom blur toward (cx,cy) in pixels; amount = max scale delta (0.05 = 5%)"""
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    acc = np.zeros_like(a); wsum = 0.0
    for i in range(n):
        s = 1.0 - amount * i / (n - 1)
        w = 1.0 - 0.5 * i / (n - 1)
        X = cx + (xx - cx) * s; Y = cy + (yy - cy) * s
        for c in range(3):
            acc[..., c] += w * map_coordinates(a[..., c], [Y, X], order=1, mode='nearest')
        wsum += w
    return acc / wsum

def process(img, f, meta=None):
    t = f / M.FPS; e = M.fx(t)
    a = np.asarray(img).astype(np.float32) / 255.0
    H, W = a.shape[:2]
    # radial motion blur on the blast (centred on the burst's screen position)
    mb = (meta or {}).get('mblur', e.get('mblur', 0.0))
    if mb > 0.03:
        cx = (meta or {}).get('bx', 0.5) * W; cy = (meta or {}).get('by', 0.55) * H
        a = radial_blur(a, cx, cy, 0.045 * mb)
    # bloom from bright areas only (skin never crosses this threshold)
    lum = a.max(2)
    br = a * np.clip((lum - 0.72) / 0.28, 0, 1)[..., None]
    s = 4; sm = br[::s, ::s]; bl = np.zeros_like(sm)
    for sig, w in ((2, 0.5), (6, 0.4), (16, 0.3), (40, 0.2)):
        bl += w * np.stack([gaussian_filter(sm[..., c], sig * W / 1920 * 4 / s) for c in range(3)], 2)
    bl = zoom(bl, (H / bl.shape[0], W / bl.shape[1], 1), order=1)[:H, :W]
    a = 1 - (1 - a) * (1 - np.clip(bl * 1.1, 0, 1))
    # chroma shift on impact (small)
    sh = int(round(1 + 4 * min(e['flash'], 1.0) + 2 * min(e['shake'], 1.0)))
    if sh > 1:
        a[..., 0] = np.roll(a[..., 0], sh, 1); a[..., 2] = np.roll(a[..., 2], -sh, 1)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx / W - 0.5) * 2; ny = (yy / H - 0.5) * 2
    r2 = nx * nx * 0.8 + ny * ny
    vig = np.clip(1 - 0.32 * r2 ** 1.3, 0.3, 1)
    a *= vig[..., None]
    # flash: capped so the frame never goes white
    fl = min(e.get('flash_cap', 0.28), e['flash'] * 0.35)
    a = a + (1 - a) * fl * np.array([0.75, 0.92, 1.0])
    c = e['lids']
    if c > 0.005:
        top = -1.15 + 1.15 * c + 0.18 * nx * nx; bot = 1.15 - 1.15 * c - 0.12 * nx * nx
        soft = 0.10 + 0.25 * c
        m = np.clip((ny - top) / soft, 0, 1) * np.clip((bot - ny) / soft, 0, 1)
        a *= m[..., None]
    a *= e['fade']
    rng = np.random.RandomState(f)
    a += (rng.rand(H, W, 1).astype(np.float32) - 0.5) * 0.018
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))

if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True)
    for fn in sorted(os.listdir(src)):
        if not fn.endswith('.png') or not fn[:4].isdigit(): continue
        f = int(fn[:4]); jp = os.path.join(src, fn[:4] + '.json')
        meta = json.load(open(jp)) if os.path.exists(jp) else None
        process(Image.open(os.path.join(src, fn)).convert('RGB'), f, meta).save(os.path.join(dst, fn))
        print('post', fn, flush=True)
