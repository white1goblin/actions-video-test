# textures for gold-touch seq1: coin relief height map (no lettering) + daylight view outside the window
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
N = 1024; y, x = (np.mgrid[0:N, 0:N] + 0.5) / N * 2 - 1; r = np.hypot(x, y); a = np.arctan2(y, x)
h = np.zeros((N, N))
h += (r > 0.88) * (r < 0.99) * 1.0                                  # raised rim
h += ((r > 0.80) & (r < 0.84)) * 0.55                               # inner ring
dots = (np.cos(a * 60) > 0.6) * ((r > 0.845) & (r < 0.875)); h += dots * 0.5   # beaded border
# eight-petal rosette + leaves
pet = np.abs(np.cos(a * 4)) ** 0.6 * 0.52; h += (r < pet + 0.04) * (r > 0.08) * (0.65 - 0.4 * r)
pet2 = np.abs(np.cos(a * 4 + np.pi / 4)) ** 0.8 * 0.70; h += ((r < pet2) & (r > pet + 0.06)) * 0.35
h += (r < 0.10) * 0.9; h += ((r > 0.12) & (r < 0.15)) * 0.4
# 16 small arcs between the rosette and ring
arcs = ((r > 0.72) & (r < 0.76)) * (np.cos(a * 16) > -0.2); h += arcs * 0.35
h = gaussian_filter(np.clip(h, 0, 1), 2.2) * (r < 1.0)
Image.fromarray((h * 255).astype(np.uint8)).save('tex/coin_h.png')

# outside: morning sky, distant soft buildings and trees (painterly, bright)
W, H = 2048, 1152; rr = np.random.RandomState(5)
yy = (np.arange(H) / H)[:, None, None]
sky = np.array([0.62, 0.78, 0.98]) * (1 - yy) + np.array([0.98, 0.93, 0.82]) * yy    # row 0 = top
img = np.ones((H, W, 3)) * sky
# soft clouds
cl = gaussian_filter(rr.rand(H // 8, W // 8), 6); cl = np.kron(cl, np.ones((8, 8)))[:H, :W]
cl = np.clip((cl - 0.5) * 9, 0, 1) * (yy[..., 0] < 0.45); img = img * (1 - 0.6 * cl[..., None]) + 0.6 * cl[..., None] * np.array([1.0, 0.98, 0.95])
# buildings
x = 0
while x < W:
    w = rr.randint(90, 260); top = int(H * rr.uniform(0.38, 0.62)); c = np.array([0.86, 0.80, 0.72]) * rr.uniform(0.75, 1.05)
    img[top:, x:x + w] = c
    for wy in range(top + 20, H, 46):
        for wx in range(x + 14, x + w - 24, 40): img[wy:wy + 24, wx:wx + 16] = c * 0.62 + np.array([0.08, 0.1, 0.14])
    x += w + rr.randint(10, 60)
# trees in front
tr = np.zeros((H, W))
for k in range(70):
    cx = rr.randint(0, W); cy = rr.randint(int(H * 0.62), H); R = rr.randint(60, 170)
    Y, X = np.ogrid[0:H, 0:W]; tr = np.maximum(tr, np.clip(1.2 - np.hypot(X - cx, (Y - cy) * 1.3) / R, 0, 1))
nz = gaussian_filter(rr.rand(H, W), 3); m = np.clip((tr + (nz - 0.5) * 0.9) * 4 - 0.6, 0, 1)
leaf = np.array([0.30, 0.48, 0.20]) * (0.7 + 0.6 * gaussian_filter(rr.rand(H, W), 4))[..., None]
img = img * (1 - m[..., None]) + leaf * m[..., None]
img = gaussian_filter(img, (1.5, 1.5, 0))
Image.fromarray((np.clip(img, 0, 1) ** (1 / 1.0) * 255).astype(np.uint8)).save('tex/outside.png')
print('ok')
