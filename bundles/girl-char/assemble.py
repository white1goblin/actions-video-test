# assemble.py — post (bloom/vignette/grain as Floor Zero) + deliverable sheets + mp4.  python3 assemble.py FRAMES_DIR OUT_DIR
import sys, os, glob, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gc_post
src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
def post(p, seed=3): return gc_post.process(Image.open(p).convert('RGB'), seed)
def font(sz):
    for f in ('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/dejavu/DejaVuSans.ttf'):
        if os.path.exists(f): return ImageFont.truetype(f, sz)
    return ImageFont.load_default()
st = {os.path.basename(p)[6:-4]: p for p in glob.glob(os.path.join(src, 'still_*.png'))}
if 'portrait' in st:
    pf = post(st['portrait']); pf.save(os.path.join(out, 'portrait_front.jpg'), quality=93)
    con = Image.open(os.path.join(HERE, 'concept_crop.jpg')).convert('RGB'); H = pf.height
    con = con.resize((int(con.width * H / con.height), H), Image.LANCZOS)
    cmp = Image.new('RGB', (con.width + pf.width + 16, H), (14, 14, 16)); cmp.paste(con, (0, 0)); cmp.paste(pf, (con.width + 16, 0))
    d = ImageDraw.Draw(cmp); f = font(28); d.text((16, H - 44), 'concept', fill=(220, 220, 220), font=f); d.text((con.width + 32, H - 44), '3D render (Blender/Cycles)', fill=(220, 220, 220), font=f)
    cmp.save(os.path.join(out, 'compare.jpg'), quality=92)
for k in ('profile', 'back', 'hand'):
    if k in st: post(st[k]).save(os.path.join(out, k + '.jpg'), quality=93)
names = ['neutral', 'blink', 'worried', 'scared', 'smile', 'talk_A', 'talk_O']
ex = [n for n in names if 'expr_' + n in st]
if ex:
    ims = [post(st['expr_' + n], i) for i, n in enumerate(ex)]; W, H = ims[0].size; cols = 4; rows = (len(ims) + cols - 1) // cols
    g = Image.new('RGB', (W * cols, H * rows), (14, 14, 16)); d = ImageDraw.Draw(g); f = font(max(18, W // 18))
    labels = {'neutral': 'neutral', 'blink': 'blink', 'worried': 'worried', 'scared': 'scared', 'smile': 'slight smile', 'talk_A': "talking 'A' (آ)", 'talk_O': "talking 'O' (اُ)"}
    for i, (n, im) in enumerate(zip(ex, ims)):
        x, y = (i % cols) * W, (i // cols) * H; g.paste(im, (x, y)); d.text((x + 14, y + H - f.size - 16), labels[n], fill=(235, 235, 235), font=f)
    g.save(os.path.join(out, 'expressions.jpg'), quality=92)
fr = sorted(glob.glob(os.path.join(src, '[0-9][0-9][0-9][0-9].png')))
if fr:
    sq = os.path.join(out, '_seq'); os.makedirs(sq, exist_ok=True)
    for i, p in enumerate(fr): post(p, i).save(os.path.join(sq, '%05d.png' % i))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '24', '-i', os.path.join(sq, '%05d.png'), '-vf', 'format=yuv420p', '-c:v', 'libx264',
                    '-preset', 'slow', '-crf', '16', '-movflags', '+faststart', os.path.join(out, 'anim_test.mp4')], check=True)
    Image.open(os.path.join(sq, '%05d.png' % (len(fr) // 2))).save(os.path.join(out, 'anim_mid.jpg'), quality=90)
print('assembled', sorted(os.listdir(out)))
