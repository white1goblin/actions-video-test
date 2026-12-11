# New beats for the 3-minute cut (absolute frames, OFF = 0). exec'd at the end of vx_apple_anim.py.
OFF = 0
def fwd(rz): return (-math.sin(R(rz)), math.cos(R(rz)))
def fix_holds():
    for ob in bpy.data.objects:
        if ob in (cam, tgt, sun, blastL) or not (ob.animation_data and ob.animation_data.action): continue
        for fc in ob.animation_data.action.fcurves:
            if fc.data_path not in ("location", "rotation_euler"): continue
            kps = fc.keyframe_points
            for i in range(len(kps) - 1):
                if kps[i + 1].co.x - kps[i].co.x > 20: kps[i].interpolation = "CONSTANT"
def hand(ch, side, f):
    fix_holds(); sc.frame_set(f); return ch["arm" + side].matrix_world @ Vector((0, 0, -11 * P))
def stand(ch, f, loc, rz):
    pose(ch, f, loc=loc, rz=rz, rx=0, hip=(0, 0, 0), head=(0, 0, 0), armL=(0, 0, 0), armR=(0, 0, 0), legL=0, legR=0)
def jump(ch, f0, f1, a, b, hgt):
    rz = heading(a, b)
    for f in range(f0, f1 + 1, 2):
        t = (f - f0) / (f1 - f0)
        pose(ch, f, loc=(lerp(a[0], b[0], t), lerp(a[1], b[1], t), hgt * math.sin(math.pi * t)), rz=rz,
             hip=(12, 0, 0), legL=45, legR=-30, armL=(155, 0, -20), armR=(155, 0, 20))

# props that must not show by day
LK(fakec["root"], 1, 6.0, 7.8, HID); LK(fakec["root"], 1120, 6.0, 7.8, HID); LK(fakec["root"], 1121, 6.0, 7.8, 0)
LK(hcover, 1, -19.0, 2.0, HID)
creepBS = M["creep"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
creepBS.default_value = 0; creepBS.keyframe_insert("default_value", frame=1)
for o in SPARK: LK(o, 1, 0, 0, HID)

# ==================== A: the race (1-510) ====================
_keep = [rod, bottle] + list(bottle.children) + list(tears) + list(aura)
hide_char(boy, 1, False, keep=_keep); hide_char(girl, 1, False, keep=_keep)
face(girl, 1, "n"); face(boy, 1, "n")
for f in range(1, 401, 8):
    LK(apple, f, 0, 1.55, 1.18 + 0.03 * math.sin(f / 8.0)); RK(apple, f, 0, 0, f * 3)
for i, o in enumerate(SPARK):
    a = i * 2.4; x, y, z = 0.32 * math.cos(a), 1.55 + 0.32 * math.sin(a) * 0.6, 1.2 + 0.25 * math.sin(i * 1.7)
    LK(o, 1, x, y, z); LK(o, 150, x, y, z); LK(o, 151, 0, 0, HID); SK(o, 151, 1.0)
    for f in range(1, 151, 4): SK(o, f, 1.4 if (f // 4 + i) % 4 == 0 else 0.0)
shot(1, 90, (-20, -26, 14), (0, 1.5, 1.0), (-7, -12, 5), (0, 1.5, 1.1), 22, 24)
shot(91, 150, (0.15, 0.1, 1.45), (0, 1.55, 1.2), (0.05, 0.45, 1.32), (0, 1.55, 1.2), 40, 46)
# girl wakes up to it
stand(girl, 1, (-22, 0.6, 0), -90)
shot(151, 215, (-19.6, 1.1, 1.7), (-22, 0.6, 1.45), (-19.9, 1.0, 1.65), (-22, 0.6, 1.45), 30, 33)
face(girl, 151, "n"); face(girl, 165, "sho"); emote(girl, "exc", 166, 190); face(girl, 185, "hap")
pose(girl, 194, hip=(0, 0, 0), armL=(0, 0, 0), armR=(0, 0, 0)); pose(girl, 202, hip=(25, 0, 0), armL=(-40, 0, -10), armR=(-40, 0, 10))
# boy wakes up to it
BRZ = heading((18, 6), (5.8, 0.9)); BF = fwd(BRZ)
stand(boy, 1, (18, 6, 0), BRZ)
shot(216, 280, (18 + BF[0] * 2.4 + 0.4, 6 + BF[1] * 2.4 - 0.6, 1.7), (18, 6, 1.45), (18 + BF[0] * 2.1 + 0.4, 6 + BF[1] * 2.1 - 0.6, 1.65), (18, 6, 1.45), 30, 33)
face(boy, 216, "n"); face(boy, 228, "sho"); emote(boy, "exc", 229, 252); face(boy, 246, "hap")
pose(boy, 256, hip=(0, 0, 0), armL=(0, 0, 0), armR=(0, 0, 0)); pose(boy, 264, hip=(25, 0, 0), armL=(-40, 0, -10), armR=(-40, 0, 10))
# the sprint: hay hurdle for her, lava pit for him
face(girl, 281, "ang"); face(boy, 281, "ang")
walk(girl, 281, 360, (-22, 0.6), (-8, 0.6), cyc=10, amp=45, run=True, settle=False)
jump(girl, 360, 372, (-8, 0.6), (-6, 0.6), 1.1)
walk(girl, 373, 400, (-6, 0.6), (-0.72, 0.6), cyc=10, amp=45, run=True, settle=False)
walk(boy, 281, 376, (18, 6), (5.8, 0.9), cyc=10, amp=45, run=True, settle=False)
jump(boy, 376, 392, (5.8, 0.9), (1.6, 0.7), 1.3)
walk(boy, 393, 400, (1.6, 0.7), (0.72, 0.6), cyc=10, amp=45, run=True, settle=False)
face(boy, 378, "sho"); face(boy, 392, "ang")
def gx(f): return lerp(-22, -8, min(1, max(0, (f - 281) / 79.0)))
def bxy(f):
    t = min(1, max(0, (f - 281) / 95.0)); return (lerp(18, 5.8, t), lerp(6, 0.9, t))
shot(281, 318, lambda f: (gx(f) + 2.2, -2.6, 1.2), lambda f: (gx(f) + 0.2, 0.6, 1.0), lens0=26)
shot(319, 350, lambda f: (bxy(f)[0] - 1.0, bxy(f)[1] - 3.2, 1.2), lambda f: (bxy(f)[0] - 0.4, bxy(f)[1], 1.0), lens0=26)
shot(351, 400, (3.6, -2.7, 0.6), (3.5, 0.8, 1.2), (3.1, -2.5, 0.6), (3.0, 0.8, 1.2), 20, 20)
# both grab at once, stare-down, the pig
pose(girl, 401, loc=(-0.72, 0.6, 0), rz=-90, hip=(0, 0, 0), legL=0, legR=0, armL=(40, 0, -10), armR=(40, 0, 10))
pose(boy, 401, loc=(0.72, 0.6, 0), rz=90, hip=(0, 0, 0), legL=0, legR=0, armL=(40, 0, -10), armR=(40, 0, 10))
LK(apple, 401, 0, 1.55, 1.18); LK(apple, 406, 0, 1.1, 1.8); LK(apple, 412, 0, 0.6, 1.24); LK(apple, 510, 0, 0.6, 1.24)
pose(girl, 405, armL=(140, 0, -10), armR=(140, 0, 10)); pose(boy, 405, armL=(140, 0, -10), armR=(140, 0, 10))
for ch in (girl, boy):
    pose(ch, 412, hip=(-8, 0, 0), armL=(72, 0, -12), armR=(72, 0, 12), head=(0, 0, 0))
    pose(ch, 478, head=(0, 0, 0)); pose(ch, 510, hip=(-8, 0, 0), armL=(72, 0, -12), armR=(72, 0, 12))
face(girl, 412, "ang"); face(boy, 412, "ang")
emote(girl, "anger", 414, 450); emote(boy, "anger", 418, 452)
face(girl, 430, "n"); face(girl, 433, "ang"); face(boy, 437, "n"); face(boy, 440, "ang")
mob_walk(piggy, 440, 470, (6.0, -3.5), (-0.7, -0.45), cyc=10)
RK(piggy["root"], 474, 0, 0, 0); RK(piggy["head"], 474, 0, 0, 0); RK(piggy["head"], 480, 25, 0, 0)
emote(piggy, "heart", 475, 490, z=1.35)
pose(girl, 484, head=(28, 0, 0)); pose(boy, 484, head=(28, 0, 0))
emote(girl, "anger", 486, 508); emote(boy, "anger", 488, 508)
emote(piggy, "exc", 492, 508, z=1.35); RK(piggy["head"], 494, 0, 0, 0)
mob_walk(piggy, 498, 600, (-0.7, -0.45), (14, -10), cyc=10)
pose(girl, 510, head=(0, 0, 0)); pose(boy, 510, head=(0, 0, 0))
shot(401, 450, (0, -3.0, 1.6), (0, 0.8, 1.35), (0, -2.7, 1.55), (0, 0.8, 1.35), 28, 30)
shot(451, 510, (0.6, -2.2, 0.5), (-0.1, 0.5, 1.2), (0.6, -2.1, 0.5), (-0.1, 0.5, 1.25), 22, 22)

# ==================== C: prank 3, the sand trap (1501-1860) ====================
PL = (-12.0, -14.0)
GRZ = heading((-16, -10.5), (-12.55, -13.55)); gf = fwd(GRZ)
stand(girl, 1501, (-16, -10.5, 0), GRZ); face(girl, 1501, "hap")
for f in range(1501, 1541, 2):
    t = (f - 1501) / 40.0; s = math.sin(2 * math.pi * (f - 1501) / 20.0)
    x, y = lerp(-16, -12.55, t), lerp(-10.5, -13.55, t)
    pose(girl, f, loc=(x, y, 0.02 * abs(s)), rz=GRZ, hip=(12, 0, 0), legL=18 * s, legR=-18 * s, armL=(60, 0, -12), armR=(60, 0, 12))
    LK(apple, f, x + gf[0] * 0.5, y + gf[1] * 0.5, 1.0); RK(apple, f, 0, 0, 0)
LK(apple, 1500, -16 + gf[0] * 0.5, -10.5 + gf[1] * 0.5, 1.0)
pose(girl, 1550, hip=(50, 0, 0), armL=(85, 0, -12), armR=(85, 0, 12))
LK(apple, 1546, -12.55 + gf[0] * 0.5, -13.55 + gf[1] * 0.5, 0.9); LK(apple, 1556, PL[0], PL[1], 0.2)
pose(girl, 1560, hip=(0, 0, 0), armL=(0, 0, 0), armR=(0, 0, 0))
emote(girl, "laugh", 1556, 1572)
walk(girl, 1562, 1580, (-12.55, -13.55), (-15.5, -16.0), cyc=10, amp=45, run=True, settle=False)
pose(girl, 1583, loc=(-15.5, -16.0, -0.3), rz=heading((-15.5, -16.0), PL), hip=(30, 0, 0), legL=0, legR=0, armL=(30, 0, -10), armR=(30, 0, 10))
shot(1501, 1590, (-10.2, -17.6, 2.4), (-13.2, -13.4, 1.4), (-10.5, -17.2, 2.3), (-13.4, -13.8, 1.3), 26, 28)
# the boy finds the bait
BRZ = heading((-10.2, -16.0), PL)
stand(boy, 1591, (-8.0, -18.5, 0), heading((-8, -18.5), (-10.2, -16.0))); face(boy, 1591, "n")
walk(boy, 1593, 1615, (-8.0, -18.5), (-10.2, -16.0), cyc=16)
emote(boy, "note", 1593, 1612)
pose(boy, 1617, rz=BRZ); face(boy, 1617, "hap"); emote(boy, "heart", 1618, 1640)
pose(boy, 1640, head=(0, 0, 40)); pose(boy, 1648, head=(0, 0, -40)); pose(boy, 1656, head=(0, 0, 0))
walk(boy, 1658, 1672, (-10.2, -16.0), PL, cyc=20, amp=18, bob=0.02, settle=False)
pose(boy, 1672, loc=(PL[0], PL[1], 0), rz=BRZ, hip=(0, 0, 0), legL=0, legR=0, armL=(0, 0, 0), armR=(0, 0, 0))
pose(boy, 1676, hip=(40, 0, 0), armL=(70, 0, -8), armR=(70, 0, 8))
shot(1591, 1680, (-8.9, -12.6, 1.7), (-10.6, -15.6, 1.2), (-9.3, -12.4, 1.6), (-11.4, -14.8, 1.1), 30, 32)
# click: the sand drops
LK(platf, 1677, PL[0], PL[1], 3.0); LK(platf, 1678, PL[0], PL[1], HID)
for (b, ox, oy, lay) in SAND:
    d = rnd.randint(0, 3); z0 = 3.45 + lay * 0.75; z1 = 0.375 + lay * 0.75
    LK(b, 1677 + d, PL[0] + ox, PL[1] + oy, z0)
    for k in range(0, 24, 2):
        z = z0 - 0.5 * 9.8 * (k / 24.0) ** 2
        if z <= z1: break
        LK(b, 1677 + d + k, PL[0] + ox, PL[1] + oy, z)
    LK(b, 1677 + d + k, PL[0] + ox, PL[1] + oy, z1)
pose(boy, 1790, armR=(170, 0, 0)); pose(boy, 1679, hip=(0, 0, 0), head=(-30, 0, 0), armL=(0, 0, 0), armR=(170, 0, 0)); face(boy, 1679, "sho"); emote(boy, "exc", 1680, 1702)
for f in range(1674, 1792, 4):
    h = hand(boy, "R", f) if f >= 1679 else hand(boy, "R", 1676)
    LK(apple, f, h.x, h.y, h.z + 0.1)
puffs(smoke, 1695, 1745, (PL[0], PL[1], 0.6), spread=1.0)
pose(boy, 1704, head=(0, 0, 0)); face(boy, 1712, "ang")
shot(1681, 1740, (PL[0] - 0.67 * 3.6, PL[1] + 0.74 * 3.6, 2.4), (PL[0], PL[1], 1.4), (PL[0] - 0.67 * 4.0, PL[1] + 0.74 * 4.0, 2.5), (PL[0], PL[1], 1.4), 28, 28)
# she takes the apple from his stuck hand and pats his head
GS = (-13.0, -12.9); GRZ2 = heading(GS, PL)
walk(girl, 1745, 1775, (-15.5, -16.0), GS, cyc=16)
pose(girl, 1745, loc=(-15.5, -16.0, 0), hip=(0, 0, 0))
pose(girl, 1778, rz=GRZ2); face(girl, 1748, "hap")
pose(girl, 1782, armR=(160, 0, 0)); pose(girl, 1790, armR=(150, 0, 0)); pose(girl, 1800, armR=(60, 0, 0))
for f in range(1792, 1846, 4):
    h = hand(girl, "R", f); LK(apple, f, h.x, h.y, h.z + 0.05)
pose(boy, 1792, armR=(0, 0, 0)); emote(boy, "anger", 1794, 1832)
emote(girl, "laugh", 1796, 1832)
for k, f in enumerate(range(1834, 1846, 3)): pose(girl, f, armL=(115 if k % 2 else 95, 0, 0))
pose(girl, 1846, armL=(0, 0, 0))
walk(girl, 1848, 1860, GS, (-15.0, -10.5), cyc=16, settle=False)
for f in range(1848, 1861, 2):
    t = (f - 1848) / 12.0; LK(apple, f, lerp(GS[0], -15, t), lerp(GS[1], -10.5, t), 1.05)
pose(boy, 1850, head=(20, 0, 0)); pose(boy, 1854, head=(-10, 0, 0)); pose(boy, 1860, head=(0, 0, 0))
shot(1741, 1860, (-10.06, -11.24, 1.6), (-12.5, -13.45, 1.5), (-9.8, -11.0, 1.65), (-12.6, -13.3, 1.5), 30, 30)

# ==================== D: prank 4, the hidden hole (1861-2220) ====================
dL = bpy.data.lights.new("dfill", "POINT"); dLo = bpy.data.objects.new("dfill", dL); sc.collection.objects.link(dLo)
dLo.location = (-17.0, -1.5, 3.2); dL.color = (0.75, 0.8, 1.0); dL.shadow_soft_size = 2.0
for f, e in ((1860, 0), (1861, 140), (2220, 140), (2221, 0)): dL.energy = e; dL.keyframe_insert("energy", frame=f)
HO = (-19.0, 2.0)
stand(boy, 1861, (-19.0, 2.9, 0), 180); face(boy, 1861, "hap")
pose(boy, 1865, armL=(70, 0, -8), armR=(70, 0, 8))
LK(hcover, 1899, HO[0], 2.4, HID)
for f in range(1866, 1900, 4):
    h = hand(boy, "L", f); LK(hcover, f, HO[0], h.y - 0.05, h.z)
pose(boy, 1893, hip=(0, 0, 0)); pose(boy, 1899, hip=(50, 0, 0), armL=(85, 0, -8), armR=(85, 0, 8))
LK(hcover, 1900, HO[0], HO[1], -0.02)
pose(boy, 1906, hip=(0, 0, 0), armL=(0, 0, 0), armR=(0, 0, 0)); face(boy, 1906, "lau"); emote(boy, "laugh", 1906, 1930)
walk(boy, 1932, 1950, (-19.0, 2.9), (-18.3, 7.2), cyc=10, amp=45, run=True)
shot(1861, 1950, (-19.0, -1.2, 1.8), (-19.0, 2.4, 0.8), (-19.0, -0.9, 1.7), (-19.0, 3.5, 0.9), 28, 28)
# the girl strolls in, tossing the apple
stand(girl, 1951, (-14.5, 2.0, 0), 90); face(girl, 1951, "hap")
walk(girl, 1955, 2008, (-14.5, 2.0), (-18.95, 2.0), cyc=18, settle=False)
emote(girl, "note", 1958, 2000)
for f in range(1951, 2010, 2):
    t = max(0, (f - 1955) / 53.0); gx = lerp(-14.5, -18.95, t)
    LK(apple, f, gx - 0.35, 2.25, 1.05 + 0.9 * abs(math.sin(math.pi * (f - 1951) / 16.0)))
LK(hcover, 2009, HO[0], HO[1], -0.02); LK(hcover, 2013, HO[0], HO[1], -1.72)
pose(girl, 2009, loc=(-18.95, 2.0, 0), legL=0, legR=0, armL=(0, 0, 0), armR=(0, 0, 0))
pose(girl, 2014, loc=(HO[0], HO[1], -1.45), armL=(0, 0, 0), armR=(0, 0, 0))
face(girl, 2010, "sho"); emote(girl, "exc", 2011, 2030)
for k, f in enumerate(range(2009, 2031, 2)):
    t = k / 10.0; z = lerp(1.7, 0.69, t) + 1.2 * math.sin(math.pi * t) * (1 - t * 0.3)
    LK(apple, f, lerp(-19.3, HO[0], t), lerp(2.25, HO[1], t), z)
LK(apple, 2032, HO[0], HO[1], 0.77); LK(apple, 2035, HO[0], HO[1], 0.69)
face(girl, 2040, "ang")
shot(1951, 2010, (-14.2, -1.6, 1.5), (-14.9, 2.0, 1.1), (-18.6, -1.6, 1.4), (-19.2, 2.0, 0.9), 28, 28)
shot(2011, 2050, (-20.9, 1.7, 0.6), (HO[0], HO[1], 0.55), (-20.7, 1.75, 0.6), (HO[0], HO[1], 0.55), 32, 36)
# the boy gloats, pats her head, walks off with the apple
walk(boy, 2051, 2075, (-18.3, 7.2), (-19.0, 3.0), cyc=16)
pose(boy, 2078, rz=180); face(boy, 2051, "lau"); emote(boy, "laugh", 2060, 2098)
pose(boy, 2082, hip=(40, 0, 0), armL=(80, 0, -8))
for k, f in enumerate(range(2084, 2100, 4)):
    pose(boy, f, armL=(100 if k % 2 == 0 else 80, 0, -8)); LK(apple, f, HO[0], HO[1], 0.69 + (0.05 if k % 2 == 0 else 0))
pose(boy, 2104, armL=(0, 0, 0)); pose(boy, 2110, armR=(90, 0, 8))
LK(apple, 2114, HO[0], HO[1], 0.69)
for f in range(2116, 2140, 2):
    h = hand(boy, "R", f); LK(apple, f, h.x, h.y, h.z + 0.05)
pose(boy, 2122, hip=(0, 0, 0), armR=(170, 0, 0))
emote(girl, "anger", 2120, 2172)
walk(boy, 2140, 2215, (-19.0, 3.0), (-21.5, 9.5), cyc=18)
emote(boy, "note", 2146, 2210)
for f in range(2140, 2221, 2):
    t = min(1.0, (f - 2140) / 75.0); x, y = lerp(-19.0, -21.5, t), lerp(3.0, 9.5, t)
    LK(apple, f, x, y, 2.15 + 0.6 * abs(math.sin(math.pi * (f - 2140) / 18.0)))
shot(2051, 2130, (-21.4, 1.4, 0.8), (-19.0, 2.6, 0.8), (-21.3, 1.3, 0.85), (-19.0, 2.8, 0.9), 26, 27)
shot(2131, 2220, (-21.6, 0.6, 1.2), (-19.4, 5.0, 1.0), (-21.7, 0.5, 1.25), (-19.8, 6.0, 1.2), 26, 26)
LK(apple, 2221, 0, 0, HID); LK(apple, 3420, 0, 0, HID)
pose(girl, 2220, loc=(HO[0], HO[1], -1.45))
LK(hcover, 2220, HO[0], HO[1], -1.72)

# ==================== F: creeper in the cart + ravine jump (2941-3420) ====================
def yF(f):
    if f < 3222: return 30 - 0.18 * (f - 2941)
    if f <= 3270: return lerp(-20.5, -26.5, (f - 3222) / 48.0)
    return -26.5 - 0.18 * (f - 3270)
def zF(f):
    if 3222 <= f <= 3270: return 0.12 + 2.0 * math.sin(math.pi * (f - 3222) / 48.0)
    return 0.12
for f in range(2941, 3421, 2):
    cy, cz = yF(f), zF(f); jig = 0.015 * math.sin(f * 1.9) if cz < 0.2 else 0
    LK(cart, f, 30, cy, cz)
    RK(cart, f, (-12 * math.cos(math.pi * (f - 3222) / 48.0)) if 3222 <= f <= 3270 else 0, 0, 0)
    LK(girl["root"], f, 30, cy - 0.35, SEAT + (cz - 0.12) + jig); LK(boy["root"], f, 30, cy + 0.3, SEAT + (cz - 0.12) - jig)
pose(girl, 2941, rz=180, rx=0, hip=(-5, 0, 0), legL=75, legR=75, armL=(40, 0, -20), armR=(40, 0, 20), head=(0, 0, 0))
pose(boy, 2941, rz=0, rx=0, hip=(-5, 0, 0), legL=90, legR=90, armL=(40, 0, -20), armR=(40, 0, 20), head=(0, 0, 0))
face(girl, 2941, "hap"); face(boy, 2941, "hap")
# the dazed creeper drops in
dzr = dz["root"]
for k, f in enumerate(range(2941, 2959, 2)):
    t = k / 8.0; LK(dzr, f, 30.2, yF(f) + 0.75, lerp(5.0, 0.25, t * t)); RK(dzr, f, 0, 0, 180 + 40 * (1 - t))
for f in range(2959, 3041, 2):
    LK(dzr, f, 30, yF(f) + 0.72, 0.25); RK(dzr, f, 0, 0, 180)
face(girl, 2962, "sho"); face(boy, 2962, "sho"); emote(girl, "exc", 2963, 2985); emote(boy, "exc", 2964, 2986)
pose(girl, 2966, head=(0, 0, 150))
for f in range(2978, 3042, 3):
    creepBS.default_value = 3.0 * ((f // 3) % 2); creepBS.keyframe_insert("default_value", frame=f)
creepBS.default_value = 0; creepBS.keyframe_insert("default_value", frame=3072)
shot(2941, 3020, lambda f: (32.2, yF(f) - 2.4, 1.7), lambda f: (30.0, yF(f) + 0.4, 1.2), lens0=26)
# the kick
pose(boy, 3030, legR=90); pose(boy, 3038, legR=60); pose(boy, 3041, legR=135, hip=(-25, 0, 0)); pose(boy, 3048, legR=90, hip=(-5, 0, 0))
for k, f in enumerate(range(3041, 3071, 2)):
    t = k / 24.0 * 2; y0 = yF(3041) + 0.72
    LK(dzr, f, 30, y0 + 5 * t, 0.25 + 5 * t - 4.9 * t * t + 1.0); RK(dzr, f, -k * 25, 0, 180)
LK(dzr, 3071, 0, 0, HID); LK(dzr, 3420, 0, 0, HID)
by = yF(3041) + 0.72 + 5 * (28 / 24.0)
LK(blast, 3070, 30, by, HID); LK(blast, 3071, 30, by, 2.0); SK(blast, 3071, 0.3); SK(blast, 3080, 2.2)
LK(blast, 3084, 30, by, 2.0); LK(blast, 3085, 30, by, HID)
LK(blastL, 3070, 30, by, 2.0)
for f, e in ((3070, 0), (3071, 20000), (3080, 6000), (3090, 0)):
    blastL.data.energy = e; blastL.data.keyframe_insert("energy", frame=f)
face(boy, 3074, "lau"); face(girl, 3074, "hap")
pose(girl, 3074, head=(0, 0, 150), armL=(170, 0, -20), armR=(170, 0, 20)); pose(boy, 3074, armL=(170, 0, -20), armR=(170, 0, 20))
emote(girl, "laugh", 3076, 3092); emote(boy, "laugh", 3077, 3092)
shot(3021, 3090, lambda f: (32.6, yF(f) + 0.3, 1.6), lambda f: (30.0, yF(f) + 0.5, 1.2), lens0=30)
# the ravine ahead
pose(boy, 3098, rz=0); pose(boy, 3106, rz=180, armL=(40, 0, -20), armR=(40, 0, 20))
pose(girl, 3098, head=(0, 0, 0), armL=(40, 0, -20), armR=(40, 0, 20))
face(girl, 3176, "sho"); face(boy, 3177, "sho"); emote(girl, "exc", 3176, 3198); emote(boy, "exc", 3178, 3198)
shot(3091, 3214, lambda f: (34.0, yF(f) - 3.5, 1.8), lambda f: (30.0, yF(f) - 0.5, 0.8), lens0=28)
# the jump
for ch in (girl, boy):
    pose(ch, 3222, armL=(40, 0, -20), armR=(40, 0, 20)); pose(ch, 3228, armL=(170, 0, -25), armR=(170, 0, 25))
    pose(ch, 3268, armL=(170, 0, -25), armR=(170, 0, 25)); pose(ch, 3276, armL=(40, 0, -20), armR=(40, 0, 20))
face(girl, 3246, "hap"); face(boy, 3246, "lau")
shot(3215, 3300, (35.2, -23.0, 3.4), (30.0, -23.5, 0.3), (35.2, -23.6, 3.3), (30.0, -24.5, 0.3), 22, 22, shake=(3270, 3290, 0.12))
for o in SPARK: o.location = (30, -26.6, 0.2)
burst(SPARK, 3271, (30, -26.6, 0.2), vel=(1.0, 3.0), up=(1.0, 3.0), dur=16, floor=0.05)
# relief, crane out into the dark
emote(girl, "laugh", 3310, 3350); emote(boy, "laugh", 3312, 3350)
for k, f in enumerate(range(3304, 3360, 6)):
    pose(girl, f, hip=(-5 - 10 * (k % 2), 0, 0)); pose(boy, f, hip=(-5 - 10 * ((k + 1) % 2), 0, 0))
pose(girl, 3366, head=(0, 0, 160)); face(girl, 3366, "hap"); face(boy, 3366, "hap")
shot(3301, 3420, lambda f: (30.3, yF(f) - 3.4 - 6 * smooth((f - 3330) / 90.0), 1.5 + 5 * smooth((f - 3330) / 90.0)),
     lambda f: (30.0, yF(f), 0.9), lens0=28)

for f, e in ((2640, 0), (2641, 160), (3420, 160), (3421, 0)):
    cartL.data.energy = e; cartL.data.keyframe_insert("energy", frame=f)

# ==================== G fix: the cart is parked at dawn ====================
LK(cart, 3421, 12, -61.3, 0.12); RK(cart, 3421, 0, 0, 0); LK(cart, 3990, 12, -61.3, 0.12)

# ==================== H: the pig steals the show (3721-4320) ====================
PG = piggy["root"]
LK(PG, 3720, 4.5, -63.75, 0); RK(PG, 3722, 0, 0, 90); RK(PG, 3734, 0, 0, -90)
for f in range(3722, 3736, 2):
    a = lerp(90, -90, (f - 3722) / 12.0); d = fwd(a)
    LK(H0, f, 4.5 + d[0] * 0.85, -63.75 + d[1] * 0.85, 0.68)
LK(H0, 3740, 5.35, -63.75, 0.68); SK(H0, 3744, 1.0)
for k, f in enumerate(range(3746, 3792, 6)):
    RK(piggy["head"], f, 15 if k % 2 else -5, 0, 0); SK(H0, f, max(0.0, 1.0 - k * 0.14))
SK(H0, 3792, 0.0); LK(H0, 3793, 0, 0, HID)
for o in SPARK:
    a = rnd.uniform(0, 6.28); o.location = (4.5, -63.75, 0.9)
puffs(SPARK, 3790, 3812, (4.6, -63.75, 0.8), spread=0.5)
emote(piggy, "heart", 3796, 3812, z=1.35)
shot(3721, 3810, (7.2, -65.4, 0.9), (4.6, -63.75, 0.6), (7.0, -65.2, 0.85), (4.6, -63.75, 0.6), 32, 36)
# the kids team up
GXY, BXY = (10.55, -63.0), (9.55, -63.0)
face(girl, 3812, "sho"); face(boy, 3812, "sho")
for ch, p in ((girl, GXY), (boy, BXY)):
    pose(ch, 3822, loc=(p[0], p[1], -0.625), legL=90, legR=90)
    pose(ch, 3832, loc=(p[0], p[1], 0), rz=180, hip=(0, 0, 0), legL=0, legR=0, armL=(0, 0, 0), armR=(0, 0, 0), head=(0, 0, 0))
    pose(ch, 3842, head=(0, 0, -60))
pose(girl, 3860, head=(0, 0, -80)); pose(boy, 3860, head=(0, 0, 80))
face(girl, 3862, "ang"); face(boy, 3862, "ang"); emote(girl, "anger", 3864, 3896); emote(boy, "anger", 3866, 3896)
shot(3811, 3900, (10.05, -67.6, 1.3), (10.05, -63.0, 1.0), (10.05, -67.3, 1.3), (10.05, -63.0, 1.0), 28, 30)
# the dive and the bonk
pose(girl, 3904, loc=(GXY[0], GXY[1], 0), rz=90, head=(0, 0, 0), hip=(30, 0, 0), armL=(60, 0, -10), armR=(60, 0, 10))
pose(boy, 3904, loc=(BXY[0], BXY[1], 0), rz=-90, head=(0, 0, 0), hip=(30, 0, 0), armL=(60, 0, -10), armR=(60, 0, 10))
mob_walk(piggy, 3905, 3950, (4.5, -63.75), (10.05, -64.7), cyc=8, amp=40)
mob_walk(piggy, 3951, 3972, (10.05, -64.7), (10.6, -61.9), cyc=8, amp=40)
mob_walk(piggy, 3973, 3982, (10.6, -61.9), (11.5, -61.4), cyc=8, amp=40)
LK(PG, 3983, 11.5, -61.4, 0); LK(PG, 3986, 11.8, -61.35, 0.8); LK(PG, 3989, 12.0, -61.3, 0.3); RK(PG, 3989, 0, 0, 0)
pose(girl, 3956, loc=(GXY[0], GXY[1], 0), hip=(30, 0, 0)); pose(boy, 3956, loc=(BXY[0], BXY[1], 0), hip=(30, 0, 0))
pose(girl, 3961, loc=(10.3, -63.0, 0.15), hip=(60, 0, 0), armL=(150, 0, -10), armR=(150, 0, 10))
pose(boy, 3961, loc=(9.8, -63.0, 0.15), hip=(60, 0, 0), armL=(150, 0, -10), armR=(150, 0, 10))
pose(girl, 3970, loc=(10.85, -63.0, -0.625), hip=(-20, 0, 0), legL=90, legR=90, armL=(30, 0, -20), armR=(30, 0, 20))
pose(boy, 3970, loc=(9.25, -63.0, -0.625), hip=(-20, 0, 0), legL=90, legR=90, armL=(30, 0, -20), armR=(30, 0, 20))
face(girl, 3962, "sho"); face(boy, 3962, "sho")
emote(girl, "dizzy", 3968, 4002); emote(boy, "dizzy", 3969, 4002)
for f in range(3972, 4004, 4):
    w = 12 * math.sin(f / 2.0); pose(girl, f, head=(0, w, 0)); pose(boy, f, head=(0, -w, 0))
shot(3901, 3990, (10.05, -68.5, 1.7), (10.05, -63.0, 0.8), (10.05, -68.0, 1.6), (10.4, -62.6, 0.8), 24, 25, shake=(3961, 3968, 0.05))
# the cart rolls off with the pig
def yH(f):
    if f < 3995: return -61.3
    t = min(f, 4060) - 3995; y = -61.3 + 0.5 * 0.12 / 65.0 * t * t
    if f > 4060: y += 0.12 * (min(f, 4236) - 4060)
    return y
for f in range(3990, 4321, 2):
    LK(cart, f, 12, yH(f), 0.12)
    if f >= 3990: LK(PG, f, 12, yH(f), 0.3)
emote(piggy, "heart", 3996, 4030, z=1.35)
face(girl, 4004, "ang"); face(boy, 4004, "ang")
for ch, p in ((girl, (10.85, -63.0)), (boy, (9.25, -63.0))):
    pose(ch, 4004, loc=(p[0], p[1], -0.625), head=(0, 0, 0))
    pose(ch, 4010, loc=(p[0], p[1], 0), rz=0, hip=(0, 0, 0), legL=0, legR=0, armL=(0, 0, 0), armR=(0, 0, 0))
walk(girl, 4012, 4100, (10.85, -63.0), (11.4, -55.5), cyc=10, amp=45, run=True, settle=False)
walk(boy, 4013, 4100, (9.25, -63.0), (10.6, -56.5), cyc=10, amp=45, run=True, settle=False)
emote(girl, "anger", 4016, 4050); emote(boy, "anger", 4018, 4050)
shot(3991, 4100, (14.8, -67.0, 2.0), (11.5, -57.0, 1.0), (14.6, -66.5, 2.0), (11.5, -55.0, 1.0), 26, 26)
walk(girl, 4101, 4248, (11.4, -55.5), (11.4, -38.8), cyc=10, amp=45, run=True, settle=False)
walk(boy, 4101, 4248, (10.6, -56.5), (10.6, -39.0), cyc=10, amp=45, run=True, settle=False)
shot(4101, 4230, (20.0, -62.0, 3.0), (12.0, -48.0, 1.0), (26.0, -70.0, 14.0), (12.0, -42.0, 1.0), 24, 24)
# the tag: the pig burps gold, the kids give up and laugh
RK(PG, 4238, 0, 0, 0); RK(PG, 4244, 0, 0, 180)
for ch in (girl, boy):
    pose(ch, 4250, hip=(30, 0, 0), legL=0, legR=0, armL=(20, 0, -10), armR=(20, 0, 10))
    for k, f in enumerate(range(4252, 4276, 4)): pose(ch, f, hip=(25 + 8 * (k % 2), 0, 0))
RK(piggy["head"], 4258, 0, 0, 0); RK(piggy["head"], 4262, 25, 0, 0); RK(piggy["head"], 4268, 0, 0, 0)
for o in SPARK: o.location = (12, yH(4236) - 0.7, 0.9)
burst(SPARK, 4263, (12, yH(4236) - 0.7, 0.9), vel=(0.5, 1.6), up=(0.5, 2.0), dur=20, floor=0.05)
emote(piggy, "heart", 4270, 4300, z=1.35)
pose(girl, 4278, hip=(0, 0, 0), head=(0, 0, 70)); pose(boy, 4278, hip=(0, 0, 0), head=(0, 0, -70))
face(girl, 4280, "hap"); face(boy, 4280, "lau")
emote(girl, "laugh", 4282, 4318); emote(boy, "laugh", 4283, 4318)
for k, f in enumerate(range(4284, 4320, 4)):
    pose(girl, f, hip=(8 + 12 * (k % 2), 0, 0)); pose(boy, f, hip=(-6 + 14 * ((k + 1) % 2), 0, 0))
shot(4231, 4320, (15.8, -39.6, 1.6), (11.6, -37.6, 0.9), (15.6, -39.4, 1.55), (11.6, -37.6, 0.9), 30, 32)
sc.view_settings.exposure = 0.3; sc.keyframe_insert("view_settings.exposure", frame=4296)
sc.view_settings.exposure = -9.0; sc.keyframe_insert("view_settings.exposure", frame=4320)
