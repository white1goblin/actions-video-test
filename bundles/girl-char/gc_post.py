# post (as pov2): bloom from highlights only, vignette, light chroma fringe, grain.  usage: python3 fz_post.py in_dir out_dir
import sys, os, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom
def process(img, seed):
    a = np.asarray(img).astype(np.float32) / 255.0; H, W = a.shape[:2]
    lum = a.max(2); br = a * np.clip((lum - 0.70) / 0.30, 0, 1)[..., None]
    s = 4; sm = br[::s, ::s]; bl = np.zeros_like(sm)
    for sig, w in ((2, 0.5), (6, 0.4), (16, 0.3), (40, 0.2)):
        bl += w * np.stack([gaussian_filter(sm[..., c], sig * W / 1080 * 4 / s) for c in range(3)], 2)
    bl = zoom(bl, (H / bl.shape[0], W / bl.shape[1], 1), order=1)[:H, :W]
    a = 1 - (1 - a) * (1 - np.clip(bl * 1.1, 0, 1))
    a[..., 0] = np.roll(a[..., 0], 1, 1); a[..., 2] = np.roll(a[..., 2], -1, 1)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); nx = (xx / W - 0.5) * 2; ny = (yy / H - 0.5) * 2
    a *= np.clip(1 - 0.30 * (nx * nx + ny * ny * 0.8) ** 1.3, 0.3, 1)[..., None]
    a += (np.random.RandomState(seed).rand(H, W, 1).astype(np.float32) - 0.5) * 0.02
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True)
    for i, fn in enumerate(sorted(os.listdir(src))):
        if not fn.endswith('.png') or fn.startswith('feed'): continue
        process(Image.open(os.path.join(src, fn)).convert('RGB'), i).save(os.path.join(dst, fn)); print('post', fn, flush=True)
