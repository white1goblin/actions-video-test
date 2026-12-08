# textures for gold-touch seq2 (no lettering anywhere): clock dial, rug, abstract wall art, building facade
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter
rr = np.random.RandomState(4)
# clock dial: cream face, minute ticks, bold hour bars, thin rings (no numerals)
N = 1024; im = Image.new('RGBA', (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = N / 2
d.ellipse([4, 4, N - 4, N - 4], fill=(236, 226, 200, 255))
for r_, w in ((0.97, 6), (0.80, 3), (0.74, 3)): d.ellipse([c - r_ * c, c - r_ * c, c + r_ * c, c + r_ * c], outline=(60, 45, 35, 255), width=w)
for k in range(60):
    a = k / 60 * 2 * np.pi; L = 0.12 if k % 5 == 0 else 0.05; w = 14 if k % 5 == 0 else 4; r0 = 0.92
    d.line([(c + np.sin(a) * c * r0, c - np.cos(a) * c * r0), (c + np.sin(a) * c * (r0 - L), c - np.cos(a) * c * (r0 - L))], fill=(45, 35, 30, 255), width=w)
d.ellipse([c - 0.25 * c, c - 0.25 * c, c + 0.25 * c, c + 0.25 * c], outline=(120, 95, 70, 255), width=2)
a = np.asarray(im).astype(float); a[..., :3] *= (0.93 + 0.07 * gaussian_filter(rr.rand(N, N), 8)[..., None] * 2)
Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save('tex/dial.png')
# rug: soft geometric wool rug
W, H = 1024, 768; y, x = np.mgrid[0:H, 0:W] / 256.0
base = np.ones((H, W, 3)) * np.array([0.80, 0.74, 0.66])
diam = (np.abs(((x * 2) % 2) - 1) + np.abs(((y * 2) % 2) - 1)) < 0.18
base[diam] = np.array([0.42, 0.50, 0.55])
bord = (x < 0.18) | (x > W / 256 - 0.18) | (y < 0.18) | (y > H / 256 - 0.18)
base[bord] = np.array([0.30, 0.35, 0.40])
base *= (0.9 + 0.2 * gaussian_filter(rr.rand(H, W), 1.2))[..., None]
Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8)).save('tex/rug.png')
# abstract wall art: soft colour fields
W, H = 768, 1024; art = np.ones((H, W, 3)) * np.array([0.93, 0.90, 0.84])
for k, (cx, cy, r, col) in enumerate(((0.35, 0.35, 0.28, (0.82, 0.55, 0.42)), (0.65, 0.62, 0.30, (0.36, 0.52, 0.56)), (0.42, 0.78, 0.16, (0.90, 0.78, 0.48)))):
    Y, X = np.mgrid[0:H, 0:W]; m = np.clip(1.4 - np.hypot(X / W - cx, (Y / H - cy) * 1.33) / r, 0, 1) ** 0.7
    art = art * (1 - m[..., None] * 0.85) + np.array(col) * m[..., None] * 0.85
art = gaussian_filter(art, (2, 2, 0)) * (0.95 + 0.1 * gaussian_filter(rr.rand(H, W), 1.0))[..., None]
Image.fromarray((np.clip(art, 0, 1) * 255).astype(np.uint8)).save('tex/art.png')
# facade across the street: plaster + window grid with reflections
W, H = 1024, 1024; f = np.ones((H, W, 3)) * np.array([0.84, 0.78, 0.68])
f *= (0.94 + 0.12 * gaussian_filter(rr.rand(H, W), 6))[..., None]
for wy in range(60, H - 80, 170):
    for wx in range(50, W - 100, 160):
        f[wy:wy + 110, wx:wx + 80] = np.array([0.35, 0.42, 0.50]) + 0.25 * np.linspace(0, 1, 110)[:, None, None] * np.array([0.6, 0.6, 0.5])
        f[wy + 52:wy + 58, wx:wx + 80] = (0.92, 0.9, 0.86); f[wy:wy + 110, wx + 37:wx + 43] = (0.92, 0.9, 0.86)
        f[wy + 110:wy + 118, wx - 6:wx + 86] = (0.95, 0.93, 0.9)
Image.fromarray((np.clip(f, 0, 1) * 255).astype(np.uint8)).save('tex/facade.png')
print('ok')
