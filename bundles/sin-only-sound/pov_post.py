# "Only Sound" post: mild bloom, vignette, film grain; peephole mask; corner clock (scene 7 on); title cards; flashes/fades.
# usage: python3 pov_post.py in_dir out_dir
import sys, os, json, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter, zoom
FONTS = ['/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf']
FONTSB = ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf']
FONTM = ['/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf', '/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf']
def font(size, kind='r'):
    for p in {'r': FONTS, 'b': FONTSB, 'm': FONTM}[kind]:
        if os.path.exists(p): return ImageFont.truetype(p, size)
    try: return ImageFont.load_default(size)
    except Exception: return ImageFont.load_default()
def ss(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def bloom(a, W, H, thr=0.7, k=0.55):
    lum = a.max(2); br = a * np.clip((lum - thr) / (1 - thr), 0, 1)[..., None]
    s = 4; sm = br[::s, ::s]; bl = np.zeros_like(sm)
    for sig, w in ((2, 0.45), (6, 0.35), (18, 0.25), (45, 0.15)):
        bl += w * np.stack([gaussian_filter(sm[..., c], sig * W / 1920 * 4 / s) for c in range(3)], 2)
    bl = zoom(bl, (H / bl.shape[0], W / bl.shape[1], 1), order=1)[:H, :W]
    return 1 - (1 - a) * (1 - np.clip(bl * k, 0, 1))
def card(W, H, sid, T):
    im = Image.new('RGB', (W, H), (0, 0, 0)); d = ImageDraw.Draw(im)
    if sid == 'card1':
        a = ss(0.25, 0.9, T) * (1 - ss(2.3, 2.9, T))
        f = font(int(H * 0.052)); s = '15 minutes earlier'
        tw = d.textlength(s, font=f); c = int(225 * a)
        d.text(((W - tw) / 2, H * 0.47), s, font=f, fill=(c, c, c))
    elif sid == 'card2':
        a1 = ss(0.4, 1.1, T) * (1 - ss(5.2, 5.9, T)); a2 = ss(2.4, 3.1, T) * (1 - ss(5.2, 5.9, T))
        f1 = font(int(H * 0.075), 'b'); f2 = font(int(H * 0.042))
        s1 = 'WOULD YOU SURVIVE?'; s2 = 'PART 2 SOON'
        tw = d.textlength(s1, font=f1); c = int(235 * a1); d.text(((W - tw) / 2, H * 0.40), s1, font=f1, fill=(c, c, c))
        tw = d.textlength(s2, font=f2); c = int(200 * a2); d.text(((W - tw) / 2, H * 0.55), s2, font=f2, fill=(int(c * 1.0), int(c * 0.25), int(c * 0.2)))
    return im
def peephole(a, W, H, f):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W / 2, H / 2; R = H * 0.47
    r = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / R
    m = np.clip((1.0 - r) / 0.025, 0, 1)
    edge = np.clip(1 - (1 - r) / 0.22, 0, 1) ** 2               # darkening toward the rim of the lens
    a = a * (1 - 0.55 * edge)[..., None]
    # slight colour fringing at the rim
    sh = 2; a[..., 0] = np.where(r > 0.8, np.roll(a[..., 0], sh, 1), a[..., 0]); a[..., 2] = np.where(r > 0.8, np.roll(a[..., 2], -sh, 1), a[..., 2])
    a = a * m[..., None]
    a = a * np.array([0.96, 1.0, 0.95])
    return a
def clock(im, s, W, H):
    d = ImageDraw.Draw(im, 'RGBA'); f = font(int(H * 0.034), 'm'); txt = s + ' AM'
    tw = d.textlength(txt, font=f); x = W - tw - W * 0.035; y = H * 0.045
    d.text((x + 2, y + 2), txt, font=f, fill=(0, 0, 0, 160)); d.text((x, y), txt, font=f, fill=(235, 235, 230, 215))
    return im
def process(img, f, meta):
    W, H = img.size
    sid = meta.get('shot', ''); T = float(meta.get('T', 0.0))
    if meta.get('card'): return card(W, H, meta['card'], T)
    a = np.asarray(img).astype(np.float32) / 255.0
    a = bloom(a, W, H, 0.72, 0.5 + 0.5 * float(meta.get('flash', 0.0)))
    fl = float(meta.get('flash', 0.0))
    if fl > 0: a = a + (1 - a) * min(0.55, fl * 0.6) * np.array([0.92, 0.96, 1.0])
    if meta.get('peep'): a = peephole(a, W, H, f)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); nx = (xx / W - 0.5) * 2; ny = (yy / H - 0.5) * 2
    vig = np.clip(1 - 0.30 * (nx * nx * 0.8 + ny * ny) ** 1.3, 0.35, 1); a *= vig[..., None]
    # fades: film start, into/out of the cards, end
    k = 1.0
    if sid == 's01': k *= ss(0.0, 1.2, T)
    if sid == 's03': k *= 1 - ss(3.55, 4.0, T)
    if sid == 's04': k *= ss(0.0, 0.5, T)
    k *= 1 - float(meta.get('fadeout', 0.0))
    a *= k
    rng = np.random.RandomState(f); g = rng.normal(0, 1, (H, W, 1)).astype(np.float32)
    g = gaussian_filter(g, (0.6, 0.6, 0)) * 0.022
    lum = a.mean(2, keepdims=True); a = a + g * (0.6 + 0.8 * (1 - lum))
    im = Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
    if meta.get('clock') and not meta.get('peep'): im = clock(im, meta['clock'], W, H)
    return im
if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True)
    for fn in sorted(os.listdir(src)):
        st = fn[:-4]
        if not fn.endswith('.png') or not st.isdigit(): continue
        f = int(st); jp = os.path.join(src, st + '.json')
        meta = json.load(open(jp)) if os.path.exists(jp) else {}
        process(Image.open(os.path.join(src, fn)).convert('RGB'), f, meta).save(os.path.join(dst, fn)); print('post', fn, flush=True)
