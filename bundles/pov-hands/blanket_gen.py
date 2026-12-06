# Procedural duvet height field (numpy only). Imported by pov_scene.py; previewable without Blender.
import numpy as np

def vnoise(x, y, freq, seed):
    """smooth value noise, numpy only (Blender's Python has no scipy)"""
    r = np.random.RandomState(seed); g = r.uniform(-1, 1, (64, 64))
    X = np.asarray(x, float) * freq; Y = np.asarray(y, float) * freq
    xi = np.floor(X).astype(int); yi = np.floor(Y).astype(int); fx = X - xi; fy = Y - yi
    sx = fx * fx * fx * (fx * (fx * 6 - 15) + 10); sy = fy * fy * fy * (fy * (fy * 6 - 15) + 10)
    a = g[yi % 64, xi % 64]; b = g[yi % 64, (xi + 1) % 64]; c = g[(yi + 1) % 64, xi % 64]; d = g[(yi + 1) % 64, (xi + 1) % 64]
    return (a * (1 - sx) + b * sx) * (1 - sy) + (c * (1 - sx) + d * sx) * sy

def blanket_grid(B, nx=240, ny=200):
    """returns V (ny+1, nx+1, 3) vertex positions in metres"""
    u = np.linspace(0, 1, nx + 1)[None, :]; v = np.linspace(0, 1, ny + 1)[:, None]
    X0 = B['x0'] - 0.30; X1 = B['x1'] + 0.30
    x = X0 + u * (X1 - X0) + 0 * v; y = -0.36 + v * (B['y1'] + 0.36 + 0.10) + 0 * u
    top = B['top'] + 0.035
    # body under the cover
    legs = sum(0.045 * np.exp(-((x - lx) / 0.13) ** 2) for lx in (0.11, 0.29)) * (1 - 0.4 * np.clip((y - 0.2) / 0.6, 0, 1))
    knee = 0.04 * np.exp(-((y - 0.12) / 0.2) ** 2) * np.exp(-((x - 0.2) / 0.25) ** 2)
    hip = 0.05 * np.exp(-((y + 0.25) / 0.15) ** 2) * np.exp(-((x - 0.2) / 0.32) ** 2)
    z = top + legs + knee + hip
    # domain-warped, anisotropic ridged folds: long soft folds running diagonally off the knees toward the sides
    wx = x + 0.10 * vnoise(x, y, 2.0, 1); wy = y + 0.10 * vnoise(x, y, 2.0, 2)
    ang = 0.4 * np.tanh((x - 0.2) / 0.2) + 0.8 * vnoise(x, y, 1.0, 3)            # fold direction field
    ca, sa = np.cos(ang), np.sin(ang)
    a_ = wx * ca + wy * sa; b_ = -wx * sa + wy * ca                       # a_: along fold, b_: across fold
    folds = np.zeros_like(x)
    for k, (f_across, f_along, amp) in enumerate(((4.0, 0.8, 0.020), (8.0, 1.6, 0.011), (16.0, 3.0, 0.005), (28.0, 5.0, 0.0012))):
        n = vnoise(a_ * f_along / f_across + 7 * k, b_, f_across, 10 + k)
        folds += amp * (1.0 - 2.2 * np.abs(n))                            # ridged
    mask = 0.55 + 0.45 * np.clip(vnoise(x, y, 1.5, 30) * 1.5 + 0.3, 0, 1)  # some calmer areas
    z = z + folds * mask
    # gentle valley between the legs
    z -= 0.012 * np.exp(-((x - 0.2) / 0.035) ** 2) * np.clip((y + 0.1) / 0.3, 0, 1)
    # hanging sides: drop and fold vertically
    side_d = np.maximum(B['x0'] - x, 0) + np.maximum(x - B['x1'], 0)
    k = np.clip(side_d / 0.06, 0, 1)
    z = z * (1 - k) + (top - side_d * 1.7) * k
    sgn = np.where(x > B['x1'], 1.0, -1.0)
    hx = 0.022 * np.sin(y * 31 + x * 3) + 0.014 * (1 - np.abs(np.sin(y * 19 + 1.3))) + 0.01 * vnoise(x, y, 6, 40)
    xs = np.where(x > B['x1'], B['x1'], B['x0']) + sgn * (0.035 * k + 0.03 * np.clip((side_d - 0.06) / 0.2, 0, 1) + hx * np.clip(side_d / 0.08, 0, 1))
    x = np.where(side_d > 0, xs, x); z = np.where(side_d > 0, np.maximum(z, 0.22), z)
    # over the footboard
    e = np.maximum(y - B['y1'] + 0.02, 0)
    z = z - e * 2.4; y = np.where(e > 0, np.minimum(y, B['y1'] + 0.02 + 0.01 * np.sin(x * 40)), y)
    # folded-back hem at the chest
    hv = np.clip((0.07 - v) / 0.07, 0, 1) * (v < 0.07)
    z = z + (0.04 * np.sin(hv * np.pi) + 0.012) * (v < 0.07) + 0 * u
    y = y - 0.02 * hv
    return np.dstack([x, y, z])

if __name__ == '__main__':
    from PIL import Image
    B = dict(x0=-0.34, x1=0.78, y0=-1.18, y1=0.86, top=0.50)
    P = blanket_grid(B, 330, 285); Z = P[..., 2]
    gy, gx = np.gradient(Z); L = np.array([-0.5, 0.6, 0.62]); L /= np.linalg.norm(L)
    n = np.dstack([-gx * 120, -gy * 120, np.ones_like(Z)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    Image.fromarray((np.clip(n @ L, 0, 1)[::-1] * 255).astype(np.uint8)).resize((660, 570)).save('/tmp/blanket_shade.png')
