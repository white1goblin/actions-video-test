"""Night-city rooftop background with parallax layers + per-frame animated city FX."""
import math, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops

W, H, MARGIN, SS = 1080, 1920, 150, 2
GROUND = 1490
PARAPET = 1205          # top of the rooftop wall
FLOOR = 1275            # where the rooftop floor starts
FACT = {'back': 0.18, 'mid': 0.5, 'near': 1.0}

def mix(a, b, u):
    u = max(0.0, min(1.0, u))
    return tuple(int(a[i] + (b[i] - a[i]) * u) for i in range(3))

BW, BH = (W + 2 * MARGIN) * SS, (H + 2 * MARGIN) * SS

def T(x, y):
    return ((x + MARGIN) * SS, (y + MARGIN) * SS)

def _font(fontfn, size):
    return fontfn('Bangers-Regular.ttf', size)

ANTENNAS = []      # (x, y, phase) mid layer blinking lights
SEARCH = [(-60, 1150, 0.0, (180, 160, 255)), (1120, 1180, 2.1, (255, 150, 200)), (430, 1200, 4.0, (140, 220, 255))]

def _bloom(rgba_or_rgb, emis, radius):
    """add blurred emissive light onto a layer; for RGBA, glow also raises alpha"""
    small = emis.resize((emis.width // 4, emis.height // 4), Image.BILINEAR)
    bl = small.filter(ImageFilter.GaussianBlur(radius)).resize(emis.size, Image.BILINEAR)
    bl2 = small.filter(ImageFilter.GaussianBlur(radius / 4)).resize(emis.size, Image.BILINEAR)
    light = ImageChops.add(bl, bl2)
    if rgba_or_rgb.mode == 'RGB':
        return ImageChops.add(ImageChops.add(rgba_or_rgb, light), emis)
    r, g, b, a = rgba_or_rgb.split()
    rgb = ImageChops.add(ImageChops.add(Image.merge('RGB', (r, g, b)), light), emis)
    lum = light.convert('L').point(lambda v: min(255, v * 2))
    a = ImageChops.lighter(a, lum)
    return Image.merge('RGBA', (*rgb.split(), a))

def build_back(fontfn):
    rnd = random.Random(11)
    img = Image.new('RGB', (BW, BH))
    d = ImageDraw.Draw(img)
    # sky gradient: deep navy -> violet -> hot magenta city glow at the horizon
    stops = [(-MARGIN, (4, 5, 18)), (450, (16, 12, 44)), (850, (48, 20, 78)), (1100, (128, 38, 96)), (1300, (210, 80, 110))]
    for y in range(-MARGIN, H + MARGIN):
        for (y0, c0), (y1, c1) in zip(stops, stops[1:]):
            if y0 <= y <= y1:
                c = mix(c0, c1, ((y - y0) / (y1 - y0)) ** 1.2); break
        else:
            c = stops[-1][1]
        d.line([T(-MARGIN, y), T(W + MARGIN, y)], fill=c, width=SS + 1)
    emis = Image.new('RGB', (BW, BH))
    e = ImageDraw.Draw(emis)
    for _ in range(260):
        x, y = rnd.uniform(-MARGIN, W + MARGIN), rnd.uniform(-MARGIN, 620)
        r = rnd.uniform(0.6, 2.0) * SS; a = rnd.randint(90, 255)
        X, Y = T(x, y); d.ellipse([X - r, Y - r, X + r, Y + r], fill=(a, a, min(255, a + 20)))
    # moon with craters
    mx, my, mr = 840, 520, 78
    X, Y = T(mx, my); R = mr * SS
    e.ellipse([X - R * 2.0, Y - R * 2.0, X + R * 2.0, Y + R * 2.0], fill=(22, 18, 40))
    e.ellipse([X - R * 1.25, Y - R * 1.25, X + R * 1.25, Y + R * 1.25], fill=(55, 48, 80))
    d.ellipse([X - R, Y - R, X + R, Y + R], fill=(246, 236, 220))
    for cx_, cy_, cr in [(-0.35, -0.2, 0.22), (0.3, 0.25, 0.17), (0.1, -0.45, 0.12), (-0.15, 0.45, 0.1), (0.45, -0.15, 0.09)]:
        d.ellipse([X + (cx_ - cr) * R, Y + (cy_ - cr) * R, X + (cx_ + cr) * R, Y + (cy_ + cr) * R], fill=(222, 210, 196))
    d.chord([X - R, Y - R, X + R, Y + R], 60, 240, fill=None)
    # clouds: long soft bands lit from below
    cl = Image.new('RGBA', (BW // 2, BH // 2))
    cd = ImageDraw.Draw(cl)
    for _ in range(26):
        x = rnd.uniform(-MARGIN, W + MARGIN); y = rnd.uniform(120, 760)
        w_ = rnd.uniform(160, 420); h_ = rnd.uniform(18, 42)
        col = mix((40, 26, 70), (150, 70, 120), (y - 120) / 640)
        X, Y = (x + MARGIN) * SS / 2, (y + MARGIN) * SS / 2
        cd.ellipse([X - w_, Y - h_, X + w_, Y + h_], fill=col + (rnd.randint(70, 150),))
    cl = cl.filter(ImageFilter.GaussianBlur(18)).resize((BW, BH), Image.BILINEAR)
    img = img.convert('RGBA'); img.alpha_composite(cl); img = img.convert('RGB')
    d = ImageDraw.Draw(img)
    # far skyline
    x = -MARGIN
    while x < W + MARGIN:
        w_ = rnd.uniform(40, 120); top = rnd.uniform(800, 1050)
        col = mix((40, 22, 72), (70, 34, 92), rnd.random())
        d.rectangle([T(x, top), T(x + w_, 1400)], fill=col)
        if rnd.random() < 0.3:
            d.polygon([T(x + w_ * 0.3, top), T(x + w_ * 0.5, top - rnd.uniform(20, 70)), T(x + w_ * 0.7, top)], fill=col)
        for wy in range(int(top) + 10, 1300, 14):
            for wx in range(int(x) + 6, int(x + w_) - 6, 11):
                if rnd.random() < 0.16:
                    c = rnd.choice([(255, 200, 120), (255, 170, 200), (160, 200, 255)])
                    c = tuple(int(v * rnd.uniform(0.35, 0.7)) for v in c)
                    e.rectangle([T(wx, wy), T(wx + 4, wy + 6)], fill=c)
        x += w_ + rnd.uniform(-10, 6)
    img = _bloom(img, emis, 10)
    # horizon haze
    hz = Image.new('RGBA', (BW, BH)); hd = ImageDraw.Draw(hz)
    for y in range(850, 1400):
        a = int(170 * ((y - 850) / 550) ** 1.5)
        hd.line([T(-MARGIN, y), T(W + MARGIN, y)], fill=(190, 70, 120, min(a, 170)), width=SS + 1)
    img = img.convert('RGBA'); img.alpha_composite(hz)
    return img.convert('RGB')

def build_mid(fontfn):
    rnd = random.Random(23)
    img = Image.new('RGBA', (BW, BH))
    d = ImageDraw.Draw(img)
    emis = Image.new('RGB', (BW, BH)); e = ImageDraw.Draw(emis)
    ANTENNAS.clear()
    x = -MARGIN - 20
    signs = [('CR7', (255, 50, 70)), ('LEO', (60, 200, 255)), ('GOAT', (255, 80, 220)), ('SIUU', (255, 200, 60))]
    si = 0
    while x < W + MARGIN:
        w_ = rnd.uniform(95, 210)
        top = rnd.uniform(430, 900)
        if abs(x + w_ / 2 - 540) < 200: top = max(top, rnd.uniform(700, 900))  # keep centre lower behind fighters
        base = (13, 12, 30)
        d.rectangle([T(x, top), T(x + w_, 1500)], fill=base + (255,))
        # rim light from the magenta horizon on the right edge
        d.rectangle([T(x + w_ - 5, top), T(x + w_, 1500)], fill=(120, 50, 120, 255))
        d.rectangle([T(x, top), T(x + w_, top + 4)], fill=(90, 60, 140, 255))
        kind = rnd.random()
        if kind < 0.35:   # spire + blinking light
            sx = x + w_ / 2; sh = rnd.uniform(60, 160)
            d.polygon([T(sx - 10, top), T(sx, top - sh), T(sx + 10, top)], fill=base + (255,))
            d.line([T(sx, top - sh), T(sx, top - sh - 40)], fill=(60, 60, 90, 255), width=3 * SS)
            ANTENNAS.append((sx, top - sh - 40, rnd.uniform(0, 6)))
        elif kind < 0.6:  # stepped crown
            d.rectangle([T(x + w_ * 0.15, top - 40), T(x + w_ * 0.85, top)], fill=base + (255,))
            d.rectangle([T(x + w_ * 0.3, top - 75), T(x + w_ * 0.7, top - 40)], fill=base + (255,))
            ANTENNAS.append((x + w_ * 0.5, top - 80, rnd.uniform(0, 6)))
        # window grid
        style = rnd.choice(['warm', 'cool', 'mixed'])
        for wy in range(int(top) + 18, 1300, 22):
            for wx in range(int(x) + 12, int(x + w_) - 14, 16):
                p = rnd.random()
                if p < 0.42:
                    if style == 'warm' or (style == 'mixed' and rnd.random() < 0.5):
                        c = (255, 196, 110)
                    else:
                        c = (150, 205, 255)
                    c = tuple(int(v * rnd.uniform(0.45, 1.0)) for v in c)
                    e.rectangle([T(wx, wy), T(wx + 8, wy + 12)], fill=c)
                else:
                    d.rectangle([T(wx, wy), T(wx + 8, wy + 12)], fill=(24, 22, 48, 255))
        # vertical neon sign on some buildings
        if rnd.random() < 0.55 and w_ > 120 and top < 760:
            txt, col = signs[si % len(signs)]; si += 1
            fx = x + w_ * 0.12; fy = top + 60
            f = _font(fontfn, int(44 * SS))
            d.rectangle([T(fx - 8, fy - 10), T(fx + 46, fy + len(txt) * 50 + 6)], fill=(8, 6, 16, 255))
            e.rectangle([T(fx - 8, fy - 10), T(fx + 46, fy + len(txt) * 50 + 6)], outline=tuple(v // 2 for v in col), width=2 * SS)
            for k, ch in enumerate(txt):
                X, Y = T(fx + 19, fy + k * 50 + 22)
                e.text((X, Y), ch, font=f, fill=col, anchor='mm')
        x += w_ + rnd.uniform(4, 30)
    # haze rising from the streets
    img = _bloom(img, emis, 12)
    hz = Image.new('RGBA', (BW, BH)); hd = ImageDraw.Draw(hz)
    for y in range(950, 1500):
        a = int(210 * ((y - 950) / 550) ** 1.6)
        hd.line([T(-MARGIN, y), T(W + MARGIN, y)], fill=(170, 60, 120, min(a, 210)), width=SS + 1)
    r, g, b, a = img.split()
    base = Image.merge('RGB', (r, g, b))
    hzc = Image.merge('RGB', hz.split()[:3])
    base = Image.composite(hzc, base, hz.split()[3])
    return Image.merge('RGBA', (*base.split(), a))

def build_near(fontfn):
    rnd = random.Random(5)
    img = Image.new('RGBA', (BW, BH))
    d = ImageDraw.Draw(img)
    emis = Image.new('RGB', (BW, BH)); e = ImageDraw.Draw(emis)
    # billboard on the right, standing on the parapet
    bx0, bx1, by0, by1 = 650, 1150, 830, 1080
    for px in (bx0 + 60, bx1 - 60):
        d.rectangle([T(px - 7, by1), T(px + 7, PARAPET)], fill=(28, 26, 40, 255))
        for yy in range(int(by1), PARAPET, 40):
            d.line([T(px - 7, yy), T(px + 7, yy + 40)], fill=(40, 38, 56, 255), width=2 * SS)
    d.rectangle([T(bx0, by0), T(bx1, by1)], fill=(10, 8, 22, 255))
    e.rectangle([T(bx0 + 6, by0 + 6), T(bx1 - 6, by1 - 6)], outline=(255, 60, 160), width=4 * SS)
    f1 = _font(fontfn, int(76 * SS)); f2 = _font(fontfn, int(40 * SS))
    X, Y = T((bx0 + bx1) / 2, by0 + 85)
    e.text((X, Y), 'CR7  vs  LEO', font=f1, fill=(80, 230, 255), anchor='mm')
    X, Y = T((bx0 + bx1) / 2, by0 + 175)
    e.text((X, Y), 'THE GOAT FIGHT  •  TONIGHT', font=f2, fill=(255, 210, 80), anchor='mm')
    for k in range(18):  # bulbs on top edge
        bx = bx0 + 15 + k * (bx1 - bx0 - 30) / 17
        X, Y = T(bx, by0 - 8); r = 4 * SS
        e.ellipse([X - r, Y - r, X + r, Y + r], fill=(255, 230, 170))
    # water tower on the left
    tx = 120
    for lx in (tx - 75, tx - 25, tx + 25, tx + 75):
        d.line([T(lx, 1060), T(lx + (lx - tx) * 0.15, PARAPET)], fill=(30, 24, 30, 255), width=6 * SS)
    d.line([T(tx - 80, 1130), T(tx + 80, 1130)], fill=(30, 24, 30, 255), width=4 * SS)
    d.rectangle([T(tx - 95, 900), T(tx + 95, 1065)], fill=(52, 34, 34, 255))
    for k in range(9):
        xx = tx - 95 + k * 190 / 8
        d.line([T(xx, 900), T(xx, 1065)], fill=(38, 24, 26, 255), width=2 * SS)
    d.rectangle([T(tx - 95, 960), T(tx + 95, 966)], fill=(30, 20, 22, 255))
    d.polygon([T(tx - 108, 905), T(tx, 840), T(tx + 108, 905)], fill=(40, 26, 30, 255))
    d.rectangle([T(tx + 70, 900), T(tx + 95, 1065)], fill=(130, 60, 100, 120))  # rim light
    # parapet wall
    d.rectangle([T(-MARGIN, PARAPET), T(W + MARGIN, FLOOR)], fill=(34, 32, 48, 255))
    d.rectangle([T(-MARGIN, PARAPET - 10), T(W + MARGIN, PARAPET + 2)], fill=(70, 66, 92, 255))
    d.rectangle([T(-MARGIN, PARAPET - 10), T(W + MARGIN, PARAPET - 7)], fill=(190, 120, 170, 255))
    for xx in range(-MARGIN, W + MARGIN, 64):
        d.line([T(xx, PARAPET + 2), T(xx, FLOOR)], fill=(28, 26, 40, 255), width=SS)
    # neon strip along the parapet base
    e.line([T(-MARGIN, FLOOR - 6), T(W + MARGIN, FLOOR - 6)], fill=(0, 200, 255), width=3 * SS)
    # AC units
    for ax in (330, 830):
        d.rectangle([T(ax - 70, PARAPET - 75), T(ax + 70, PARAPET - 10)], fill=(58, 58, 74, 255))
        d.rectangle([T(ax - 70, PARAPET - 75), T(ax + 70, PARAPET - 70)], fill=(120, 110, 150, 255))
        X, Y = T(ax + 25, PARAPET - 43); r = 24 * SS
        d.ellipse([X - r, Y - r, X + r, Y + r], fill=(30, 30, 40, 255))
        for k in range(4):
            a = k * math.pi / 4
            d.line([(X - math.cos(a) * r, Y - math.sin(a) * r), (X + math.cos(a) * r, Y + math.sin(a) * r)], fill=(70, 70, 90, 255), width=2 * SS)
        for k in range(5):
            d.line([T(ax - 60, PARAPET - 65 + k * 10), T(ax - 15, PARAPET - 65 + k * 10)], fill=(40, 40, 52, 255), width=2 * SS)
    # floor: wet concrete gradient with perspective tiles
    for y in range(FLOOR, H + MARGIN):
        u = (y - FLOOR) / (H + MARGIN - FLOOR)
        c = mix((44, 36, 62), (24, 22, 34), u ** 0.7)
        d.line([T(-MARGIN, y), T(W + MARGIN, y)], fill=c + (255,), width=SS + 1)
    vx, vy = 540, 900
    for k in range(-14, 15):
        xb = 540 + k * 150
        x0 = vx + (xb - vx) * (FLOOR - vy) / (H + MARGIN - vy)
        d.line([T(x0, FLOOR), T(xb, H + MARGIN)], fill=(20, 18, 30, 200), width=2 * SS)
    yy = FLOOR; step = 22
    while yy < H + MARGIN:
        d.line([T(-MARGIN, yy), T(W + MARGIN, yy)], fill=(20, 18, 30, 200), width=2 * SS)
        yy += step; step *= 1.28
    # reflections of the city on the wet floor (blurred streaks)
    refl = Image.new('RGB', (BW // 4, BH // 4)); rd = ImageDraw.Draw(refl)
    for k in range(40):
        x = rnd.uniform(-MARGIN, W + MARGIN)
        col = rnd.choice([(255, 60, 160), (60, 200, 255), (255, 190, 90), (140, 110, 255)])
        col = tuple(int(v * rnd.uniform(0.25, 0.55)) for v in col)
        y0 = FLOOR + rnd.uniform(0, 30); y1 = y0 + rnd.uniform(120, 420)
        w_ = rnd.uniform(3, 12)
        rd.rectangle([(x + MARGIN - w_) * SS / 4, (y0 + MARGIN) * SS / 4, (x + MARGIN + w_) * SS / 4, (y1 + MARGIN) * SS / 4], fill=col)
    refl = refl.filter(ImageFilter.GaussianBlur(5)).resize((BW, BH), Image.BILINEAR)
    # puddles: brighter reflection only inside puddle shapes
    pm = Image.new('L', (BW, BH)); pd = ImageDraw.Draw(pm)
    for px, py, rx, ry in [(130, 1720, 170, 38), (920, 1640, 140, 30), (600, 1900, 230, 50), (300, 1380, 90, 16), (1000, 1360, 80, 14)]:
        X, Y = T(px, py); pd.ellipse([X - rx * SS, Y - ry * SS, X + rx * SS, Y + ry * SS], fill=255)
    pm = pm.filter(ImageFilter.GaussianBlur(4 * SS))
    floor_mask = Image.new('L', (BW, BH)); ImageDraw.Draw(floor_mask).rectangle([T(-MARGIN, FLOOR), T(W + MARGIN, H + MARGIN)], fill=110)
    floor_mask = ImageChops.lighter(floor_mask, pm)
    refl = Image.composite(refl, Image.new('RGB', (BW, BH)), floor_mask)
    refl = ImageChops.add(refl, Image.composite(refl, Image.new('RGB', (BW, BH)), pm))
    # helipad
    X, Y = T(540, GROUND)
    for rr, wdt, col in [(420, 7, (230, 190, 60, 200)), (395, 3, (230, 190, 60, 150))]:
        d.ellipse([X - rr * SS, Y - rr * 0.29 * SS, X + rr * SS, Y + rr * 0.29 * SS], outline=col, width=wdt * SS)
    fh = _font(fontfn, int(170 * SS))
    hl = Image.new('L', (int(220 * SS), int(220 * SS)))
    ImageDraw.Draw(hl).text((110 * SS, 110 * SS), 'H', font=fh, fill=150, anchor='mm')
    hl = hl.resize((int(220 * SS), int(64 * SS)), Image.BILINEAR)
    hcol = Image.new('RGBA', hl.size, (230, 190, 60, 255)); hcol.putalpha(hl)
    img.alpha_composite(hcol, (int(X - 110 * SS), int(Y - 32 * SS)))
    img = _bloom(img, emis, 9)
    r, g, b, a = img.split()
    rgb = ImageChops.add(Image.merge('RGB', (r, g, b)), refl)
    return Image.merge('RGBA', (*rgb.split(), a))

_L = None
def layers(fontfn):
    global _L
    if _L is None:
        _L = {'back': build_back(fontfn), 'mid': build_mid(fontfn), 'near': build_near(fontfn)}
    return _L

def lcam(cx, cy, z, f):
    return 540 + (cx - 540) * f, 960 + (cy - 960) * f, 1 + (z - 1) * f

def crop(layer, cx, cy, z):
    x0 = cx - W / 2 / z; y0 = cy - H / 2 / z
    box = ((x0 + MARGIN) * SS, (y0 + MARGIN) * SS, (x0 + MARGIN + W / z) * SS, (y0 + MARGIN + H / z) * SS)
    return layer.resize((W * SS, H * SS), Image.BILINEAR, box=box)

def LP(C, f, p):
    """project a world point of parallax layer f to supersampled screen coords"""
    cx, cy, z = lcam(C.cx, C.cy, C.z, f)
    return ((p[0] - (cx - W / 2 / z)) * z * SS, (p[1] - (cy - H / 2 / z)) * z * SS), z

def compose(C, fontfn, t):
    L = layers(fontfn)
    img = crop(L['back'], *lcam(C.cx, C.cy, C.z, FACT['back'])).convert('RGBA')
    # searchlights sweep the sky (between back and mid)
    beams = Image.new('RGB', (W // 2, H // 2)); bd = ImageDraw.Draw(beams)
    for bx, by, ph, col in SEARCH:
        (X, Y), z = LP(C, 0.35, (bx, by))
        ang = -math.pi / 2 + 0.55 * math.sin(t * 0.7 + ph)
        ln = 2600; spread = 0.07
        p1 = (X / 4 + math.cos(ang - spread) * ln, Y / 4 + math.sin(ang - spread) * ln)
        p2 = (X / 4 + math.cos(ang + spread) * ln, Y / 4 + math.sin(ang + spread) * ln)
        bd.polygon([(X / 4, Y / 4), p1, p2], fill=tuple(int(v * 0.22) for v in col))
    beams = beams.filter(ImageFilter.GaussianBlur(10)).resize((W * SS, H * SS), Image.BILINEAR)
    img = Image.merge('RGBA', (*ImageChops.add(img.convert('RGB'), beams).split(), Image.new('L', img.size, 255)))
    img.alpha_composite(crop(L['mid'], *lcam(C.cx, C.cy, C.z, FACT['mid'])))
    d = ImageDraw.Draw(img, 'RGBA')
    for ax, ay, ph in ANTENNAS:
        on = (math.sin(t * 3.2 + ph) > 0.2)
        if not on: continue
        (X, Y), z = LP(C, FACT['mid'], (ax, ay))
        for rr, a in ((14, 60), (8, 120), (3.5, 255)):
            r = rr * z * SS
            d.ellipse([X - r, Y - r, X + r, Y + r], fill=(255, 40, 40, a))
    img.alpha_composite(crop(L['near'], C.cx, C.cy, C.z))
    return img.convert('RGB')

def draw_rain(C, d, t, P):
    fr = int(t * 60)
    rnd = random.Random(fr * 104729)
    for _ in range(170):
        x = rnd.uniform(-200, 1300); y = rnd.uniform(-150, 2000)
        ln = rnd.uniform(40, 90); a = rnd.randint(40, 110)
        d.line([P((x, y)), P((x - ln * 0.18, y + ln))], fill=(190, 200, 255, a), width=max(1, int(C.s(rnd.uniform(1.5, 3)))))
    for _ in range(28):  # splashes on the floor
        x = rnd.uniform(-100, 1180); y = rnd.uniform(FLOOR + 30, 2000)
        X, Y = P((x, y)); r = C.s(rnd.uniform(5, 12)) * (0.5 + (y - FLOOR) / 800)
        d.ellipse([X - r, Y - r * 0.3, X + r, Y + r * 0.3], outline=(200, 210, 255, 120), width=max(1, int(C.s(1.5))))

def lightning(C, d, g, t, strikes):
    for ts, sx in strikes:
        dt = t - ts
        if not (0 <= dt < 0.35): continue
        if 0.08 < dt < 0.14: continue  # flicker
        k = 1 - dt / 0.35
        rnd = random.Random(int(ts * 100))
        pts = [(sx, -150)]
        x, y = sx, -150
        while y < 900:
            y += rnd.uniform(40, 90); x += rnd.uniform(-60, 60); pts.append((x, y))
        sp = [LP(C, 0.35, p)[0] for p in pts]
        d.line(sp, fill=(235, 225, 255, int(255 * k)), width=max(1, int(C.s(5))), joint='curve')
        gp = [(X / SS / 2, Y / SS / 2) for X, Y in sp]
        g.line(gp, fill=tuple(int(v * k) for v in (170, 150, 255)), width=int(C.gs(30)))
        for j in range(3, len(pts) - 2, 3):
            bx, by = pts[j]; br = [(bx, by)]
            for _ in range(4):
                bx += rnd.uniform(-70, 70); by += rnd.uniform(30, 70); br.append((bx, by))
            d.line([LP(C, 0.35, p)[0] for p in br], fill=(220, 210, 255, int(200 * k)), width=max(1, int(C.s(2.5))))
