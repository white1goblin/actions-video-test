# zombie-3am post (pov2 look): bloom from bright areas, small chroma on flashes, vignette, grain. No timeline effects (lids/fade) for stills.
# usage: python3 pov_post.py in_dir out_dir
import sys, os, json, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom
def film_grade(a):
    """low-key film grade: teal/cold shadows + mids, neutral-warm highlights (skin stays warm), reds kept, soft S-curve"""
    lum = (a * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(2, keepdims=True)
    sh = np.clip(1 - lum / 0.45, 0, 1) ** 1.5; hi = np.clip((lum - 0.5) / 0.5, 0, 1)
    a = a + sh * np.array([-0.012, 0.004, 0.016], np.float32) + hi * np.array([0.012, 0.004, -0.010], np.float32)
    red = np.clip((a[..., :1] - np.maximum(a[..., 1:2], a[..., 2:3]) - 0.12) * 4, 0, 1)    # protect emergency red
    m = 1 - red * 0.0
    a = np.clip(a, 0, 1); a = a + (a - a * a) * (a - 0.5) * 0.35      # gentle S-curve
    return np.clip(a, 0, 1)
def process(img, f, meta):
    a = np.asarray(img).astype(np.float32) / 255.0; H, W = a.shape[:2]
    lum = a.max(2); br = a * np.clip((lum - 0.72) / 0.28, 0, 1)[..., None]
    s = 4; sm = br[::s, ::s]; bl = np.zeros_like(sm)
    for sig, w in ((2, 0.5), (6, 0.4), (16, 0.3), (40, 0.2)):
        bl += w * np.stack([gaussian_filter(sm[..., c], sig * W / 1920 * 4 / s) for c in range(3)], 2)
    bl = zoom(bl, (H / bl.shape[0], W / bl.shape[1], 1), order=1)[:H, :W]
    a = 1 - (1 - a) * (1 - np.clip(bl * 1.1, 0, 1))
    fl = float(meta.get('flash', 0.0))
    sh = int(round(1 + 4 * min(fl, 1.0)))
    if sh > 1: a[..., 0] = np.roll(a[..., 0], sh, 1); a[..., 2] = np.roll(a[..., 2], -sh, 1)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); nx = (xx / W - 0.5) * 2; ny = (yy / H - 0.5) * 2
    vig = np.clip(1 - 0.32 * (nx * nx * 0.8 + ny * ny) ** 1.3, 0.3, 1); a *= vig[..., None]
    a = a + (1 - a) * min(0.12, fl * 0.35) * np.array([0.75, 0.92, 1.0])
    if meta.get('grade') == 'film': a = film_grade(a)
    rng = np.random.RandomState(f); a += (rng.rand(H, W, 1).astype(np.float32) - 0.5) * 0.018
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True)
    for fn in sorted(os.listdir(src)):
        st = fn[:-4]
        if not fn.endswith('.png') or not st.isdigit(): continue
        f = int(st); jp = os.path.join(src, st + '.json')
        meta = json.load(open(jp)) if os.path.exists(jp) else {}
        process(Image.open(os.path.join(src, fn)).convert('RGB'), f, meta).save(os.path.join(dst, fn)); print('post', fn, flush=True)
