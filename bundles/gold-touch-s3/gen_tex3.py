# seq3 textures (numpy only): phone lock-screen wallpaper (abstract, NO text/clock/icons), 512x1080 portrait
import numpy as np, os
from PIL import Image
from scipy.ndimage import gaussian_filter
H, W = 1080, 512; y, x = np.mgrid[0:H, 0:W] / np.array([H, W])[:, None, None]
a = np.zeros((H, W, 3))
top = np.array([0.30, 0.22, 0.62]); bot = np.array([0.98, 0.62, 0.48])
a[:] = top * (1 - y[..., None]) + bot * y[..., None]
rng = np.random.RandomState(5)
for k in range(7):   # soft blurred blobs
    cx, cy, r = rng.uniform(0, 1), rng.uniform(0, 1), rng.uniform(0.12, 0.3); c = rng.uniform(0.3, 1.0, 3)
    m = np.exp(-(((x - cx) * 2.1) ** 2 + (y - cy) ** 2) / (2 * r * r))[..., None]; a = a * (1 - 0.45 * m) + c * 0.45 * m
wave = 0.5 + 0.5 * np.sin(18 * x + 9 * y + 3 * np.sin(6 * y)); a *= (0.92 + 0.08 * wave)[..., None]
for c in range(3): a[..., c] = gaussian_filter(a[..., c], 2)
Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).save(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex', 'wallpaper.png'))
print('ok')
