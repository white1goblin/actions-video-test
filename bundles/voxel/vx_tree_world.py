# Sets, props, monster, POV hands, card. exec'd inside vx_tree.py (shared globals).
XB = 1000.0   # set B (ravine) offset in x (far beyond camera clip_end, so sets never see each other)
XC = -1000.0  # set C (mine tunnel) offset in x
HIDE = (0, 0, -500)

def tree(x, y, hgt=4, w=3.2):
    for z in range(hgt): box("trunk", (0.8, 0.8, 1), (x, y, z + 0.5), M["bark"])
    box("canopy", (w, w, 2), (x, y, hgt + 0.5), M["leaves"]); box("canopy", (w * 0.56, w * 0.56, 1), (x, y, hgt + 2), M["leaves"])

def scatter_trees(cx, cy, n, rx_, ry_, avoid, seed):
    rr = random.Random(seed); k = 0
    while k < n:
        x, y = cx + rr.uniform(-rx_, rx_), cy + rr.uniform(-ry_, ry_)
        if any(a[0] < x < a[1] and a[2] < y < a[3] for a in avoid): continue
        tree(x, y, rr.choice((4, 5, 5, 6)), rr.uniform(2.8, 3.8)); k += 1

def flowers(cx, cy, n, rx_, ry_, avoid, seed):
    rr = random.Random(seed)
    for i in range(n):
        x, y = cx + rr.uniform(-rx_, rx_), cy + rr.uniform(-ry_, ry_)
        if any(a[0] < x < a[1] and a[2] < y < a[3] for a in avoid): continue
        box("flower", (0.14, 0.14, 0.14), (x, y, 0.27), M["flowerR"] if i % 2 else M["flowerY"])
        box("fstem", (0.04, 0.04, 0.22), (x, y, 0.1), M["leaves"])

# =============== SET A: forest, treehouse, river, sign, mine mouth ===============
RIV0, RIV1 = -9.0, -5.0           # river strip in y
box("gA_n", (400, 200, 1.0), (0, RIV1 + 100, -0.5), M["grass"])
box("gA_s", (400, 200, 1.0), (0, RIV0 - 100, -0.5), M["grass"])
box("riverbed", (400, RIV1 - RIV0, 0.4), (0, (RIV0 + RIV1) / 2, -1.2), M["sand"])
box("bankN", (400, 0.05, 1.0), (0, RIV1 - 0.02, -0.5), M["dirt"]); box("bankS", (400, 0.05, 1.0), (0, RIV0 + 0.02, -0.5), M["dirt"])
water = box("water", (400, RIV1 - RIV0, 0.1), (0, (RIV0 + RIV1) / 2, -0.32), M["water"])
TRX, TRY = 0.0, 4.6               # treehouse tree
for z in range(8): box("bigtrunk", (1.2, 1.2, 1.0), (TRX, TRY, z + 0.5), M["bark"])
box("bigcanopy", (7, 7, 2.2), (TRX, TRY + 0.4, 9.0), M["leaves"]); box("bigcanopy2", (4.5, 4.5, 1.2), (TRX, TRY + 0.4, 10.6), M["leaves"])
for (dx, dy) in ((-3.2, 1.5), (3.3, -0.6), (2.6, 3.0), (-2.5, 3.3)): box("leafclump", (2.0, 2.0, 1.6), (TRX + dx, TRY + dy, 8.0), M["leaves"])
PLAT_Z = 5.0
box("platform", (5.0, 5.0, 0.25), (TRX, TRY + 0.4, PLAT_Z), M["planks"])
for (sx, sy) in ((-2.3, -1.9), (2.3, -1.9), (-2.3, 2.7), (2.3, 2.7)): box("strut", (0.2, 0.2, 1.2), (TRX + sx, TRY + sy, PLAT_Z - 0.7), M["bark"], rot=(0, 0, 0))
# ladder on the front (-y) face of the trunk
LAD_Y = TRY - 0.66
for sx in (-0.34, 0.34): box("ladrail", (0.08, 0.08, PLAT_Z + 0.2), (TRX + sx, LAD_Y, (PLAT_Z + 0.2) / 2), M["planks"])
for k in range(13): box("rung", (0.68, 0.07, 0.06), (TRX, LAD_Y, 0.3 + k * 0.4), M["planks"])
# treehouse states
TH_HALF, TH_FALLEN, TH_FULL = [], [], []
def wall(lst, w, h, loc, rotz=0):
    o = empty("wall", loc, (0, 0, rotz))
    for k in range(int(round(h / 0.5))): box("wplank", (w, 0.12, 0.46), (0, 0, 0.25 + k * 0.5), M["planks"], o)
    lst.append(o); return o
PZ = PLAT_Z + 0.125
# half built: back wall full, left wall half, posts, a stack of planks
wall(TH_HALF, 5.0, 2.0, (TRX, TRY + 2.85, PZ)); wall(TH_HALF, 2.5, 1.0, (TRX - 2.45, TRY + 1.6, PZ), R(90))
for (sx, sy) in ((-2.4, -2.0), (2.4, -2.0), (2.4, 2.8)):
    TH_HALF.append(box("post", (0.22, 0.22, 2.2), (TRX + sx, TRY + sy + 0.4 - 0.4, PZ + 1.1), M["bark"]))
for k in range(4): TH_HALF.append(box("stack", (1.6, 0.4, 0.1), (TRX + 1.2, TRY - 1.2, PZ + 0.05 + k * 0.11), M["planks"]))
# fallen state: back wall leaning, planks on the ground
o = wall(TH_FALLEN, 5.0, 1.0, (TRX, TRY + 2.85, PZ)); o.rotation_euler = (R(-25), 0, 0)
for (x, y, rz, rx_) in ((-1.5, 1.2, 20, 0), (1.8, 0.8, -35, 0), (0.6, -0.4, 70, 12), (-2.6, -0.2, -10, 0), (2.8, 2.0, 45, 30)):
    TH_FALLEN.append(box("fallenplank", (1.8, 0.45, 0.1), (TRX + x, TRY + y - 3.0, 0.06 + (0.25 if rx_ else 0)), M["planks"], rot=(R(rx_), 0, R(rz))))
TH_FALLEN.append(box("post", (0.22, 0.22, 2.2), (TRX + 2.4, TRY + 2.8, PZ + 1.1), M["bark"]))
# rebuilt: four walls with a door and window, roof, flag
wall(TH_FULL, 5.0, 2.0, (TRX, TRY + 2.85, PZ)); wall(TH_FULL, 5.0, 2.0, (TRX - 2.45, TRY + 0.4, PZ), R(90)); wall(TH_FULL, 5.0, 2.0, (TRX + 2.45, TRY + 0.4, PZ), R(90))
for sx in (-1.7, 1.7): wall(TH_FULL, 1.6, 2.0, (TRX + sx, TRY - 2.05, PZ))
TH_FULL.append(box("lintel", (1.8, 0.12, 0.5), (TRX, TRY - 2.05, PZ + 1.75), M["planks"]))
for k in range(4): TH_FULL.append(box("roof", (5.6 - k * 1.3, 5.6, 0.4), (TRX, TRY + 0.4, PZ + 2.2 + k * 0.4), M["cap"]))
FLAGPOLE = box("flagpole", (0.08, 0.08, 1.6), (TRX + 2.2, TRY - 1.6, PZ + 3.4), M["bark"]); TH_FULL.append(FLAGPOLE)
TH_FULL.append(box("roofflag", (0.7, 0.04, 0.45), (TRX + 2.58, TRY - 1.6, PZ + 3.95), M["flag"]))
FALLING = [box("fallp", (1.6, 0.4, 0.1), HIDE, M["planks"]) for _ in range(5)]
# stump, slime block
STUMP = (TRX - 3.0, TRY - 3.2)
box("stump", (0.9, 0.9, 0.6), (STUMP[0], STUMP[1], 0.3), M["bark"]); box("stumptop", (0.92, 0.92, 0.04), (STUMP[0], STUMP[1], 0.61), M["planks"])
SLIME_POS = (TRX, LAD_Y - 0.75, 0.45)
slime = empty("slime", HIDE)
box("slimeO", (0.9, 0.9, 0.9), (0, 0, 0), M["slime"], slime); box("slimeI", (0.55, 0.55, 0.55), (0, 0, 0), M["slimein"], slime)
slime2 = empty("slime2", HIDE)  # second slime block (climax / button)
box("slimeO2", (0.9, 0.9, 0.9), (0, 0, 0), M["slime"], slime2); box("slimeI2", (0.55, 0.55, 0.55), (0, 0, 0), M["slimein"], slime2)
# sign by the mine
SIGN = (4.6, 1.6)
for sx in (-1.2, 1.2): box("signpost", (0.18, 0.18, 2.4), (SIGN[0] + sx, SIGN[1], 1.2), M["bark"])
box("signboard", (3.2, 0.12, 1.4), (SIGN[0], SIGN[1] - 0.05, 1.85), M["planks"])
text("signtxt", "QUIET!\nIT HEARS YOU", 0.42, M["signink"], (SIGN[0], SIGN[1] - 0.12, 1.85))
# mine mouth in a hill (set A)
MA = (12.0, 13.0)
for (dx, w) in ((-4.5, 5.0), (4.5, 5.0)): box("hillA", (w, 6, 5.0), (MA[0] + dx, MA[1] + 3, 2.5), M["stone"])
box("hillAtop", (4.0, 6, 2.0), (MA[0], MA[1] + 3, 4.0), M["stone"])
box("hillAgr", (14.2, 6.2, 0.3), (MA[0], MA[1] + 3, 5.1), M["grass"])
box("mineholeA", (4.0, 0.2, 3.0), (MA[0], MA[1] + 2.0, 1.5), M["void"])
for sx in (-1.8, 1.8): box("mApost", (0.3, 0.3, 3.0), (MA[0] + sx, MA[1] - 0.1, 1.5), M["planks"])
box("mAbeam", (4.2, 0.3, 0.3), (MA[0], MA[1] - 0.1, 3.0), M["planks"])
for k in range(14): box("tieA", (1.2, 0.18, 0.06), (MA[0], MA[1] + 1.5 - k * 0.6, 0.03), M["planks"])
for sx in (-0.4, 0.4): box("railA", (0.06, 8.4, 0.06), (MA[0] + sx, MA[1] - 2.4, 0.09), M["rail"])
avoidA = [(-4.5, 6.8, -3, 8.5), (-200, 200, RIV0 - 0.8, RIV1 + 0.8), (5.5, 18, 5, 18), (-6, 4, -2.5, 2.5), (-3, 3, -40, -9)]
scatter_trees(0, 6, 34, 30, 16, avoidA, 3)
scatter_trees(0, -22, 12, 30, 7, avoidA, 4)
scatter_trees(0, 40, 40, 90, 18, [], 41)
for sgn in (-1, 1): scatter_trees(sgn * 60, 0, 16, 18, 40, avoidA, 42 + sgn)
flowers(0, 2, 60, 14, 9, avoidA, 5)
# set A small dynamic props
SPLASH = [box("splash", (0.18, 0.18, 0.18), HIDE, M["splash"]) for _ in range(14)]
mapL = box("mapL", (0.35, 0.02, 0.45), HIDE, M["paper"]); mapR = box("mapR", (0.35, 0.02, 0.45), HIDE, M["paper"])
for mo in (mapL, mapR): box("mapx", (0.08, 0.025, 0.08), (0.05, 0, 0.05), M["signink"], mo)
held_planks = empty("heldplanks", HIDE)
for k in range(3): box("hp", (0.25, 1.3, 0.08), (0, 0, k * 0.09), M["planks"], held_planks)
flag = empty("flag", HIDE)
box("fpole", (0.06, 0.06, 1.5), (0, 0, 0.55), M["bark"], flag)
box("fcloth", (0.04, 0.9, 0.55), (0, 0.47, 1.0), M["flag"], flag)
text("ftxt", "LEADER", 0.16, M["ink"], (0.03, 0.47, 1.0), rot=(R(90), 0, R(90)), parent=flag)
text("ftxt2", "LEADER", 0.16, M["ink"], (-0.03, 0.47, 1.0), rot=(R(90), 0, R(-90)), parent=flag)

# =============== SET B: ravine with plank bridges ===============
RW = 3.0  # half-width of the gap
for sgn in (-1, 1):
    cx = XB + sgn * (RW + 15)
    cx = XB + sgn * (RW + 100)
    box("gB", (200, 300, 0.5), (cx, 0, -0.25), M["grass"])
    box("gBd", (200, 300, 1.0), (cx, 0, -1.0), M["dirt"])
    box("gBs", (200, 300, 15.0), (cx, 0, -9.0), M["stone"])
    for k in range(9):  # voxel ledges on the ravine walls
        y = -24 + k * 6 + random.uniform(-1, 1); z = -3 - random.uniform(0, 9)
        box("ledge", (1.0, random.choice((1, 2, 3)), 1.0), (XB + sgn * (RW - 0.5), y, z), M["ore"] if k % 3 == 0 else M["stone"])
box("ravfloor", (2 * RW, 300, 1.0), (XB, 0, -16.0), M["stone"])
box("ravwater", (2 * RW, 300, 0.2), (XB, 0, -15.3), M["water"])
GB_Y = 9.0   # girl's bridge
GBRIDGE = []
for k in range(9):
    x = XB - RW - 0.3 + k * 0.62
    droop = max(0.0, x - (XB + 0.5)) * 0.18
    GBRIDGE.append((box("bplank", (0.6, 1.0, 0.12), (x, GB_Y, -0.06 - droop), M["planks"], rot=(0, R(10 if droop > 0 else 0), 0)), x, droop))
def bridge_sag(sag):
    """extra droop of the unsupported far end (sag 0..1) when someone stands out there"""
    for o, x, droop in GBRIDGE:
        ex = sag * max(0.0, x - (XB - 0.8)) * 0.32
        o.location = (x, GB_Y, -0.03 - droop - ex * (x - (XB - 0.8)) * 0.5)
        o.rotation_euler = (0, R((10 if droop > 0 else 0) + 22 * sag * min(1.0, max(0.0, x - (XB - 0.8)))), 0)
box("bpost", (0.15, 0.15, 1.0), (XB - RW - 0.4, GB_Y - 0.55, 0.5), M["bark"])
FALLPLANK = box("fallplank", (2.2, 0.5, 0.12), HIDE, M["planks"])
for k in range(4): box("bstack", (1.6, 0.5, 0.1), (XB - RW - 2.0, -1.2, 0.05 + k * 0.11), M["planks"])
scatter_trees(XB, 0, 16, 26, 30, [(XB - RW - 6, XB + RW + 6, -40, 40)], 7)
scatter_trees(XB - 14, 0, 8, 8, 28, [], 8)
flowers(XB - 10, 0, 40, 6, 20, [], 9)

# =============== SET C: mine tunnel (along y at x = XC) ===============
TY0, TY1 = -100.0, 12.0   # tunnel from deep end to mouth
TW = 2.6; TH = 4.0
box("tfloor", (2 * TW + 2, TY1 - TY0, 1.0), (XC, (TY0 + TY1) / 2, -0.5), M["stone"])
for sgn in (-1, 1): box("twall", (1.0, TY1 - TY0, TH + 1), (XC + sgn * (TW + 0.5), (TY0 + TY1) / 2, TH / 2), M["ore"])
box("tceil", (2 * TW + 2, TY1 - TY0, 1.0), (XC, (TY0 + TY1) / 2, TH + 0.5), M["deep"])
box("tend", (2 * TW, 1.0, TH), (XC, TY0 - 0.5, TH / 2), M["deep"])
LANTERNS = []; LANTERN_Y = []
rr = random.Random(12)
for k in range(int((TY1 - TY0) / 5)):
    y = TY1 - 2 - k * 5
    for sgn in (-1, 1): box("tpost", (0.3, 0.3, TH), (XC + sgn * (TW - 0.2), y, TH / 2), M["planks"])
    box("tbeam", (2 * TW, 0.3, 0.3), (XC, y, TH - 0.2), M["planks"])
    for j in range(3):  # wall blocks for voxel relief
        box("wblock", (0.6, rr.uniform(0.8, 2.2), rr.uniform(0.6, 1.6)), (XC + rr.choice((-1, 1)) * (TW - 0.25), y - 2.5 + rr.uniform(-1, 1), rr.uniform(0.3, 1.2)), M["stone"] if j else M["gravel"])
    if k % 2 == 0:
        sgn = 1 if (k // 2) % 2 else -1
        lx = XC + sgn * (TW - 0.6)
        box("lanc", (0.26, 0.26, 0.32), (lx, y - 0.1, 2.7), M["lamp"])
        box("lancap", (0.32, 0.32, 0.06), (lx, y - 0.1, 2.9), M["iron"])
        LANTERNS.append(light("lanL", "POINT", (lx, y - 0.35, 2.6), 70, (1.0, 0.55, 0.12), 0.25)); LANTERN_Y.append(y - 0.35)
for k in range(int((TY1 - TY0) / 0.6)): box("tieC", (1.3, 0.18, 0.06), (XC, TY1 - 0.3 - k * 0.6, 0.03), M["planks"])
for sx in (-0.5, 0.5): box("railC", (0.06, TY1 - TY0, 0.06), (XC + sx, (TY0 + TY1) / 2, 0.09), M["rail"])
# outside of the mouth: hillside, grass, trees
for sgn in (-1, 1): box("hillC", (20, 10, 9), (XC + sgn * (TW + 1 + 10), TY1 - 5, 4.5), M["stone"])
box("hillCtop", (2 * TW + 2, 10, 4.5), (XC, TY1 - 5, TH + 2.25), M["stone"])
box("hillCgr", (46, 10.2, 0.4), (XC, TY1 - 5, 9.1), M["grass"])
box("gC", (300, 200, 1.0), (XC, TY1 + 100, -0.5), M["grass"])
for sx in (-TW, TW): box("mCpost", (0.4, 0.4, TH), (XC + sx, TY1 + 0.1, TH / 2), M["planks"])
box("mCbeam", (2 * TW + 0.4, 0.4, 0.4), (XC, TY1 + 0.1, TH), M["planks"])
box("signC", (1.6, 0.1, 0.8), (XC + TW + 1.6, TY1 + 0.3, 1.4), M["planks"]); box("signCp", (0.15, 0.15, 1.4), (XC + TW + 1.6, TY1 + 0.35, 0.7), M["bark"])
text("signCt", "QUIET!", 0.3, M["signink"], (XC + TW + 1.6, TY1 + 0.24, 1.4))
scatter_trees(XC, TY1 + 18, 14, 25, 12, [(XC - 6, XC + 6, TY1, TY1 + 16)], 13)
scatter_trees(XC, TY1 + 50, 30, 70, 20, [], 14)
for sgn in (-1, 1): box("pathC", (1.2, 14, 0.02), (XC + sgn * 0.0, TY1 + 7, 0.01), M["dirt"])
# gravel pile (hook / crash site) at y = GRAV_Y
GRAV_Y = 0.0
GRAVEL = []
for (dx, dy, dz) in ((0, 0.75, 0), (-0.55, 0.75, 0), (0.55, 0.75, 0), (0, 1.35, 0), (-0.5, 1.3, 0), (0.5, 1.3, 0), (0, 1.0, 0.5), (-0.45, 1.05, 0.5),
                     (0.45, 1.05, 0.45), (-1.1, 0.4, 0), (1.15, 0.2, 0), (1.2, 1.1, 0), (-1.2, 1.4, 0), (0.0, -0.9, 0), (-1.4, -0.5, 0)):
    GRAVEL.append(box("gravel", (0.55, 0.55, 0.55), (XC + dx, GRAV_Y + dy, 0.27 + dz), M["gravel"]))
for (dx, dy, dz) in ((-0.2, 0.68, 0.62), (0.25, 0.72, 0.58)):   # rubble resting on his lap (index 15+)
    GRAVEL.append(box("gravel", (0.42, 0.42, 0.42), (XC + dx, GRAV_Y + dy, dz), M["gravel"], rot=(0, 0, R(20 if dx > 0 else -15))))
DUST = [box("dust", (0.12, 0.12, 0.12), HIDE, M["dust"]) for _ in range(16)]
glowitem = box("glowitem", (0.22, 0.22, 0.22), HIDE, M["glow"])
glowL = light("glowL", "POINT", HIDE, 0, (1.0, 0.62, 0.15), 0.2)

# kids' minecart
kcart = empty("kcart", HIDE)
box("kcfloor", (1.7, 1.9, 0.1), (0, 0, 0.3), M["iron"], kcart)
for sx in (-0.82, 0.82): box("kcside", (0.07, 1.9, 0.82), (sx, 0, 0.72), M["iron"], kcart)
for sy in (-0.92, 0.92): box("kcend", (1.7, 0.07, 0.82), (0, sy, 0.72), M["iron"], kcart)
box("kcrim", (1.8, 0.1, 0.08), (0, 0.95, 1.14), M["rail"], kcart); box("kcrim2", (1.8, 0.1, 0.08), (0, -0.95, 1.14), M["rail"], kcart)
for sx in (-0.6, 0.6):
    for sy in (-0.6, 0.6): box("kcwheel", (0.12, 0.34, 0.34), (sx, sy, 0.2), M["black"], kcart)

# =============== the rusty minecart centipede ===============
NSEG = 6; SEG_GAP = 1.95
CENT = []
crr = random.Random(77)
for i in range(NSEG):
    s = empty("cseg%d" % i, HIDE); seg = {"root": s, "legs": []}
    w = 1.5 if i else 1.7
    box("cfloor", (w, 1.6, 0.12), (0, 0, 0.45), M["rust"], s)
    for sx in (-w / 2, w / 2): box("cside", (0.09, 1.6, 0.8), (sx, 0, 0.86), M["rust"], s)
    for sy in (-0.8, 0.8): box("cend", (w, 0.09, 0.8), (0, sy, 0.86), M["rust"], s)
    for sx in (-w / 2 - 0.05, w / 2 + 0.05):
        for sy in (-0.5, 0.0, 0.5): box("rivet", (0.05, 0.08, 0.08), (sx, sy, 1.15), M["iron"], s)
    if i < NSEG - 1: box("coupler", (0.16, 0.5, 0.12), (0, -1.0, 0.6), M["iron"], s)
    for side in (-1, 1):
        for j, ly in enumerate((-0.5, 0.0, 0.5)):
            piv = empty("lp", (side * (w / 2 + 0.05), ly, 0.62), parent=s)
            box("leg", (0.09, 0.09, 0.75), (side * 0.18, 0, -0.32), M["iron"], piv, rot=(0, R(side * 28), 0))
            box("foot", (0.14, 0.18, 0.06), (side * 0.36, 0, -0.66), M["rail"], piv)
            seg["legs"].append((piv, side, j))
    for k in range(3 if i else 0):  # rubble in the open carts
        box("crubble", (0.4, 0.4, 0.4), (crr.uniform(-0.4, 0.4), crr.uniform(-0.4, 0.4), 0.75), M["gravel"], s, rot=(0, 0, R(crr.uniform(0, 90))))
    if i == 0:
        box("cplate", (1.8, 0.12, 1.0), (0, 0.86, 0.95), M["rust"], s)
        for sx in (-0.45, 0.45):
            box("hlamp", (0.42, 0.08, 0.36), (sx, 0.94, 1.05), M["head"], s)
            box("hrim", (0.52, 0.06, 0.46), (sx, 0.9, 1.05), M["iron"], s)
            box("brow", (0.62, 0.1, 0.12), (sx, 0.95, 1.33), M["black"], s, rot=(0, R(-18 if sx < 0 else 18), 0))
        for k in range(6): box("tooth", (0.1, 0.1, 0.28), (-0.5 + k * 0.2, 0.95, 0.42), M["rail"], s)
        for sx in (-0.5, 0.5):
            a1 = box("ant", (0.07, 0.07, 1.0), (sx, 0.6, 1.75), M["rail"], s, rot=(R(-25), R(sx * 30), 0))
        seg["spots"] = []
        for sx in (-0.45, 0.45):
            sp = light("hspot", "SPOT", (sx, 1.05, 1.05), 900, (1.0, 0.92, 0.7), 0.15); sp.parent = s
            sp.rotation_euler = (R(90), 0, 0); sp.data.spot_size = R(55); sp.data.spot_blend = 0.4
            seg["spots"].append(sp)
    CENT.append(seg)

HEADPOS = [0, 0, -500]
def place_centipede(f, y_head, x=None, z=0.0, dirsign=1, scuttle=True, roar=0.0, tilt=None):
    """Head at y_head travelling along +y*dirsign through the tunnel; segments trail behind."""
    x = XC if x is None else x
    for i, seg in enumerate(CENT):
        y = y_head - dirsign * i * SEG_GAP
        wob = 0.18 * math.sin(0.35 * f - i * 0.9)
        bob = 0.05 * abs(math.sin(0.5 * f - i))
        seg["root"].location = (x + wob, y, z + bob)
        if i == 0: HEADPOS[:] = [x + wob, y + 0.9, z + 1.05]
        rz = 0 if dirsign > 0 else 180
        seg["root"].rotation_euler = (R(roar * 6 if i == 0 else 0), 0, R(rz + 6 * math.cos(0.35 * f - i * 0.9)))
        if tilt: seg["root"].rotation_euler = tilt(i)
        for (piv, side, j) in seg["legs"]:
            ph = 0.7 * f + j * 2.1 + i * 1.3 + (math.pi if side > 0 else 0)
            piv.rotation_euler = (R(30 * math.sin(ph) if scuttle else 0), 0, 0)

def hide_centipede():
    HEADPOS[:] = [0, 0, -500]
    for seg in CENT: seg["root"].location = HIDE

def place_centipede_path(f, pts):
    """pts: list of (x, y, z, rx, ry, rz) per segment, for flights / arcs."""
    for seg, p in zip(CENT, pts):
        seg["root"].location = p[:3]; seg["root"].rotation_euler = (R(p[3]), R(p[4]), R(p[5]))
        for (piv, side, j) in seg["legs"]: piv.rotation_euler = (R(40 * math.sin(1.2 * f + j + side)), 0, 0)

# =============== camera, key light, POV hands, card ===============
cd = bpy.data.cameras.new("cam"); cd.lens = 28; cd.clip_end = 400; cd.clip_start = 0.04
cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = empty("tgt", (0, 1, 1))
c_ = cam.constraints.new("TRACK_TO"); c_.target = tgt; c_.track_axis = "TRACK_NEGATIVE_Z"; c_.up_axis = "UP_Y"
keyL = light("keyL", "POINT", (0, 0, 0), 0, (1.0, 0.85, 0.7), 0.6)
fillC = light("fillC", "POINT", HIDE, 0, (0.55, 0.65, 1.0), 2.0)

def hand(name):
    e = empty(name, (0, 0, 0), parent=cam)
    box(name + "_arm", (0.15, 0.15, 0.46), (0, 0, 0), M["hand"], e)
    th = box(name + "_thumb", (0.06, 0.15, 0.06), (0, 0.13, -0.17), M["hand"], e)
    th.hide_render = True
    hs = empty(name + "_held", (0, 0.0, -0.3), parent=e)
    box(name + "_hslime", (0.2, 0.2, 0.2), (0, 0, 0), M["slime"], hs); box(name + "_hslimei", (0.12, 0.12, 0.12), (0, 0, 0), M["slimein"], hs)
    hs.hide_render = True
    for o in hs.children: o.hide_render = True
    return {"e": e, "thumb": th, "held": hs}
HAND_R = hand("handR"); HAND_L = hand("handL")
for hd in (HAND_R, HAND_L):
    for o in [hd["e"]] + list(hd["e"].children_recursive):
        try:
            o.visible_shadow = False
        except Exception: pass

card = empty("card", (0, 0, -1.0), parent=cam)
box("cardbg", (4.0, 4.0, 0.01), (0, 0, -0.05), M["cardw"], card)
cardtxt = text("cardtxt", "ONE HOUR EARLIER", 0.05, M["cardk"], (0, 0, 0), rot=(0, 0, 0), parent=card)
for _o in [cardtxt] + list(card.children):
    _o.visible_shadow = False

# floating heart sprites (billboards) per kid
def heart_sprites(tag):
    out = []
    for i in range(10):
        o = face_plane("fh_%s_%d" % (tag, i), 0.2, HIDE, M["heartspr"], None, h=0.2 * 8 / 9)
        cc = o.constraints.new("TRACK_TO"); cc.target = cam; cc.track_axis = "TRACK_Y"; cc.up_axis = "UP_Z"
        try: o.visible_shadow = False
        except Exception: pass
        out.append(o)
    return out
FH = {"boy": heart_sprites("boy"), "girl": heart_sprites("girl")}
CRACKS = []
for i in range(2):
    o = face_plane("fcrack%d" % i, 0.2, HIDE, M["crackspr"], None, h=0.2 * 8 / 9)
    cc = o.constraints.new("TRACK_TO"); cc.target = cam; cc.track_axis = "TRACK_Y"; cc.up_axis = "UP_Z"
    CRACKS.append(o)

# sun / sky
sun = light("sun", "SUN", (0, 0, 30), 4.2, (1.0, 0.96, 0.88)); sun.data.angle = R(3)
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True
BG = wd.node_tree.nodes["Background"]
# gradient sky: horizon -> zenith on the view direction's z
_tc = wd.node_tree.nodes.new("ShaderNodeTexCoord"); _sep = wd.node_tree.nodes.new("ShaderNodeSeparateXYZ")
SKY = wd.node_tree.nodes.new("ShaderNodeValToRGB")
wd.node_tree.links.new(_tc.outputs["Generated"], _sep.inputs["Vector"]); wd.node_tree.links.new(_sep.outputs["Z"], SKY.inputs["Fac"])
wd.node_tree.links.new(SKY.outputs["Color"], BG.inputs["Color"])
SKY.color_ramp.elements[0].position = 0.0; SKY.color_ramp.elements[1].position = 0.3
def sky(hor, zen, strength):
    SKY.color_ramp.elements[0].color = (*hor, 1); SKY.color_ramp.elements[1].color = (*zen, 1)
    BG.inputs["Strength"].default_value = strength

girl = human("girl", "girl")
boy = human("boy", "boy")
