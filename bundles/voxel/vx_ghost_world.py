# Sky Course (one floating parkour map over the void), props, camera, POV hands, sky + sun timer.
# exec'd inside vx_ghost.py (shared globals). Course runs along +y; the sun sets in the +y/+x direction.
HIDE = (0, 0, -500)
rng = random.Random(7)

def block(x, y, top, mat, s=1.0, name="blk"):
    return box(name, (s, s, s), (x, y, top - s / 2), mat)

def plat(name, x0, x1, y0, y1, top, mat, under=True, seed=1):
    """floating island slab: 1-block top layer + stepped underside (dirt then stone), like a sky-island map"""
    box(name, (x1 - x0, y1 - y0, 1.0), ((x0 + x1) / 2, (y0 + y1) / 2, top - 0.5), mat)
    if not under: return
    rr = random.Random(seed); k = 0
    while True:
        k += 1; ins = k * rr.choice((0.5, 1.0))
        a0, a1, b0, b1 = x0 + ins, x1 - ins, y0 + ins, y1 - ins
        if a1 - a0 < 1 or b1 - b0 < 1 or k > 4: break
        box(name + "_u", (a1 - a0, b1 - b0, 1.0), ((a0 + a1) / 2, (b0 + b1) / 2, top - 0.5 - k), M["dirt"] if k == 1 else M["stone"])

# =============== START: Ghost Gate platform + RECORD BOARD ===============
plat("gateplat", -6, 6, -6, 5, 0, M["quartz"], seed=2)
GATE_Y = 3.0
for sx in (-2.3, 2.3):
    for z in range(5): box("gpil", (0.9, 0.9, 1.0), (sx, GATE_Y, z + 0.5), M["obsid"])
box("glint", (5.5, 0.9, 0.9), (0, GATE_Y, 5.45), M["obsid"])
text("gatetxt", "GHOST GATE", 0.42, M["bglass"], (0, GATE_Y - 0.47, 5.45))
text("gatetxtb", "GHOST GATE", 0.42, M["bglass"], (0, GATE_Y + 0.47, 5.45), rot=(R(90), 0, R(180)))
PORTAL = box("portal", (3.7, 0.08, 5.0), (0, GATE_Y, 2.5), M["portal"])
# rules sign (left of the gate)
SIGNP = (-4.4, 2.6)
for sx in (-1.15, 1.15): box("signpost", (0.16, 0.16, 2.3), (SIGNP[0] + sx, SIGNP[1], 1.15), M["fence"])
box("signboard", (2.7, 0.12, 1.5), (SIGNP[0], SIGNP[1], 1.75), M["fence"])
text("signtxt", "GHOST GATE\nshows the fastest run ever.\nGhosts show where you WENT,\nnot what you BUILT.", 0.17, M["signink"], (SIGNP[0], SIGNP[1] - 0.07, 1.75))
# record board: huge, double sided (readable from the gate and from the course)
BOARD_Y = 4.4; BOARD_Z = 9.4; BW, BH = 13.6, 6.0
for sx in (-5.6, 5.6): box("bpost", (0.9, 0.9, BOARD_Z - BH / 2), (sx, BOARD_Y, (BOARD_Z - BH / 2) / 2), M["quartz"])
box("board", (BW, 0.36, BH), (0, BOARD_Y, BOARD_Z), M["dark"])
for (w, h, dx, dz) in ((BW + 0.5, 0.3, 0, BH / 2), (BW + 0.5, 0.3, 0, -BH / 2), (0.3, BH, BW / 2, 0), (0.3, BH, -BW / 2, 0)):
    box("bframe", (w, 0.5, h), (dx, BOARD_Y, BOARD_Z + dz), M["gold"])
BOARD = {"A": [], "B": [], "C": []}
BOARD_LINES = {
    "A": [("FASTEST RUN:", 1.05, 1.25, "boardtxt"), ("???  \u2014  3:12", -1.05, 1.75, "boardtxt")],
    "B": [("FASTEST RUN:", 1.85, 0.95, "boardtxt"), ("???  \u2014  3:12", 0.25, 1.30, "boardtxt"), ("DATE: TOMORROW", -1.65, 1.20, "boardhot")],
    "C": [("FASTEST RUN:", 1.85, 0.95, "boardtxt"), ("PIP + NOVA + YOU", 0.20, 1.20, "boardfin"), ("3:12", -1.70, 1.35, "boardtxt")],
}
for st, lines in BOARD_LINES.items():
    for (body, dz, size, mk) in lines:
        BOARD[st].append(text("bt" + st, body, size, M[mk], (0, BOARD_Y - 0.2, BOARD_Z + dz)))
        BOARD[st].append(text("btb" + st, body, size, M[mk], (0, BOARD_Y + 0.2, BOARD_Z + dz), rot=(R(90), 0, R(180))))
def board_state(st):
    for k, objs in BOARD.items():
        for o in objs: o.hide_render = (k != st)
# Pip-jump post (fence post on a lone block off the platform corner) + landing block
PJ_POST = (6.7, -2.2)
block(PJ_POST[0], PJ_POST[1], 0, M["quartz"])
box("pjfence", (0.25, 0.25, 1.5), (PJ_POST[0], PJ_POST[1], 0.75), M["fence"])
box("pjfencecap", (0.32, 0.32, 0.12), (PJ_POST[0], PJ_POST[1], 1.5), M["fence"])
PJ_LAND = (6.7, 0.6)
block(PJ_LAND[0], PJ_LAND[1], 0, M["quartz"])
BUSH = (-4.4, -3.4)
BUSHO = [box("bush", (1.3, 1.3, 1.1), (BUSH[0], BUSH[1], 0.55), M["leaves"]), box("bush2", (0.8, 0.8, 0.5), (BUSH[0] + 0.1, BUSH[1], 1.3), M["leaves"])]
BUSH0 = [tuple(o.location) for o in BUSHO]

# =============== beacons (checkpoints) ===============
BEACONS = []
def beacon(x, y, top, gold=False, beamlen=90.0):
    base = box("bbase", (1, 1, 1), (x, y, top + 0.5), M["gold"] if gold else M["iron"])
    cap = box("bcap", (0.8, 0.8, 0.3), (x, y, top + 1.15), M["bglass"] if not gold else mat_emit("bglassG", (1.0, 0.72, 0.22), 3.0))
    beam = box("bbeam", (0.42 if not gold else 0.7, 0.42 if not gold else 0.7, beamlen), (x, y, top + 1.3 + beamlen / 2), M["beamG"] if gold else M["beam"])
    lt = light("blight", "POINT", (x, y, top + 2.0), 60 if not gold else 120, (0.45, 0.95, 1.0) if not gold else (1.0, 0.75, 0.3), 0.4)
    d = {"base": base, "cap": cap, "beam": beam, "light": lt, "pos": (x, y, top)}
    BEACONS.append(d); return d
BC0 = beacon(-5.2, 0.0, 0)

# =============== RAINBOW: single-block jumps (one is a sneaky carpet) ===============
RAINBOW = [(0.0, 8.5, 0, "red"), (1.0, 11.5, 0, "orange"), (-0.5, 14.5, 1, "yellow"), (-1.0, 17.5, 1, "lime"), (0.0, 20.5, 1, "cyan"),
           (1.0, 23.5, 2, "blue"), (0.0, 26.5, 2, "purple"), (-1.0, 29.5, 2, "magenta")]
RB = {}
for (x, y, z, c) in RAINBOW: RB[c] = block(x, y, z, M["w_" + c])
CARPET = (2.0, 14.5, 0.0)
box("carpet", (1.0, 1.0, 0.0625), (CARPET[0], CARPET[1], CARPET[2] - 0.031), M["w_yellow"])
plat("cp1", -2.5, 2.5, 31.5, 35.5, 2, M["quartz"], seed=3)
BC1 = beacon(1.6, 34.6, 2)

# =============== ICE path + LADDERS on floating pillars ===============
for y in range(36, 41): block(0, y, 2, M["ice"])
for x in range(-1, -7, -1): block(x, 40, 2, M["ice"])
for y in range(41, 47): block(-6, y, 2, M["ice"])
SHORTCUT = [(0, y) for y in range(41, 47)]
for (x, y) in SHORTCUT: block(x, y, 2, M["ice"])
def pillar(cx, cy, top, bottom=-7):
    box("pillar", (3, 3, top - bottom), (cx, cy, (top + bottom) / 2), M["sbrick"])
    box("pillartop", (3.1, 3.1, 0.25), (cx, cy, top - 0.12), M["quartz"])
pillar(-6, 48, 6); pillar(-2, 54, 6); pillar(2, 59, 6)
LAD_Y = 46.5 - 0.05
for sx in (-0.34, 0.34): box("ladrail", (0.08, 0.08, 4.0), (-6 + sx, LAD_Y, 4.0), M["fence"])
for k in range(10): box("rung", (0.68, 0.07, 0.06), (-6, LAD_Y, 2.2 + k * 0.4), M["fence"])
for (x, y) in ((-5.0, 50.6), (-4.0, 51.6)): block(x, y, 6, M["ice"])
block(0, 56.5, 6, M["ice"])
plat("cp2", 0, 5, 60.5, 64.5, 6, M["quartz"], seed=4)
BC2 = beacon(4.0, 63.6, 6)

# =============== CRUMBLE bridge (blocks vanish at sunset reset) ===============
CRUMBLE = []
for y in range(65, 85):
    if y in (69, 79): continue
    CRUMBLE.append((block(2.5, y, 6, M["crack"], name="crumb"), y))
plat("cp3", -2, 4, 85, 90, 6, M["quartz"], seed=5)
BC3 = beacon(-1.3, 85.7, 6)
LANTERN = (-0.9, 88.6)
box("lantern", (0.36, 0.36, 0.42), (LANTERN[0], LANTERN[1], 6.21), M["lamp"]); box("lancap", (0.42, 0.42, 0.08), (LANTERN[0], LANTERN[1], 6.46), M["iron"])
LANT_L = light("lanternL", "POINT", (LANTERN[0], LANTERN[1] + 0.3, 6.9), 0, (1.0, 0.55, 0.15), 0.3)

# =============== FINAL GAP, last fence post, FINISH ===============
GAP_EDGE = 90.0
LAST_POST = (-2.0, 100.6)
block(LAST_POST[0], LAST_POST[1], 6, M["quartz"])
box("lpfence", (0.25, 0.25, 1.5), (LAST_POST[0], LAST_POST[1], 6.75), M["fence"]); box("lpcap", (0.32, 0.32, 0.12), (LAST_POST[0], LAST_POST[1], 7.5), M["fence"])
plat("finish", -1, 5, 102, 108, 6, M["quartz"], seed=6)
for (x0, x1, y0, y1) in ((-1, 5, 102, 102.3), (-1, 5, 107.7, 108), (-1, -0.7, 102, 108), (4.7, 5, 102, 108)):
    box("goldtrim", (x1 - x0, y1 - y0, 0.1), ((x0 + x1) / 2, (y0 + y1) / 2, 6.03), M["gold"])
BCF = beacon(1.5, 107.2, 6, gold=True)

# =============== clouds (flat MC clouds, below and above) ===============
for i in range(46):
    x = rng.uniform(-110, 110); y = rng.uniform(-80, 260)
    if abs(x) < 9 and -10 < y < 115: continue
    box("cloud", (rng.choice((8, 12, 16, 20)), rng.choice((6, 8, 12)), 1.2), (x, y, rng.uniform(-16, -11)), M["cloud"])
for i in range(14):
    box("cloudhi", (rng.choice((12, 20, 28)), rng.choice((8, 12)), 1.5), (rng.uniform(-150, 150), rng.uniform(-60, 280), rng.uniform(34, 44)), M["cloud"])

# =============== dynamic props ===============
def slime_block(nm):
    e = empty(nm, HIDE)
    box(nm + "O", (0.98, 0.98, 0.98), (0, 0, 0), M["slime"], e); box(nm + "I", (0.6, 0.6, 0.6), (0, 0, 0), M["slimein"], e)
    return e
slime = slime_block("slime"); slime2 = slime_block("slime2")
VDUST = [box("vdust", (0.2, 0.2, 0.2), HIDE, M["dustv"] if _ % 3 else M["crack"]) for _ in range(72)]
SPARK = [box("spark", (0.09, 0.09, 0.09), HIDE, M["spark"]) for _ in range(28)]
for o in VDUST + SPARK:
    try: o.visible_shadow = False
    except Exception: pass

# =============== camera, key light, POV hands, card ===============
cd = bpy.data.cameras.new("cam"); cd.lens = 24; cd.clip_end = 420; cd.clip_start = 0.04
cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam
tgt = empty("tgt", (0, 1, 1))
c_ = cam.constraints.new("TRACK_TO"); c_.target = tgt; c_.track_axis = "TRACK_NEGATIVE_Z"; c_.up_axis = "UP_Y"
keyL = light("keyL", "POINT", (0, 0, 0), 0, (1.0, 0.85, 0.7), 0.6)
fillL = light("fillL", "POINT", HIDE, 0, (0.55, 0.65, 1.0), 2.0)

def hand(name):
    """POV arm: skin fist at the far end, coloured sleeve + white cuff at the near end so it reads as a hand"""
    e = empty(name, (0, 0, 0), parent=cam)
    arm = box(name + "_arm", (0.15, 0.15, 0.46), (0, 0, 0), M["hand"], e)
    slv = box(name + "_sleeve", (0.168, 0.168, 0.25), (0, 0, 0.115), M["sleeve"], e)
    cuf = box(name + "_cuff", (0.176, 0.176, 0.045), (0, 0, -0.012), M["cuff"], e)
    th = box(name + "_thumb", (0.06, 0.15, 0.06), (0, 0.13, -0.17), M["hand"], e)
    th.hide_render = True
    hs = empty(name + "_held", (0, 0.0, -0.3), parent=e)
    box(name + "_hslime", (0.2, 0.2, 0.2), (0, 0, 0), M["slime"], hs); box(name + "_hslimei", (0.12, 0.12, 0.12), (0, 0, 0), M["slimein"], hs)
    for o in [hs] + list(hs.children): o.hide_render = True
    return {"e": e, "arm": arm, "thumb": th, "held": hs, "sleeve": slv, "cuff": cuf}
HAND_R = hand("handR"); HAND_L = hand("handL")
for hd in (HAND_R, HAND_L):
    for o in [hd["e"]] + list(hd["e"].children_recursive):
        try: o.visible_shadow = False
        except Exception: pass

card = empty("card", (0, 0, -1.0), parent=cam)
box("cardbg", (4.0, 4.0, 0.01), (0, 0, -0.05), M["cardw"], card)
cardtxt = text("cardtxt", "TEN MINUTES EARLIER", 0.05, M["cardk"], (0, 0, 0), rot=(0, 0, 0), parent=card)
for _o in [cardtxt] + list(card.children): _o.visible_shadow = False

# =============== sky: void below, sunset above, square sun sinking onto the red reset line ===============
sun = light("sun", "SUN", (0, 0, 30), 3.5, (1.0, 0.7, 0.4)); sun.data.angle = R(2)
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True
WN = wd.node_tree.nodes; WL = wd.node_tree.links
BG = WN["Background"]
_tc = WN.new("ShaderNodeTexCoord"); _sep = WN.new("ShaderNodeSeparateXYZ"); _ma = WN.new("ShaderNodeMath"); _ma.operation = "MULTIPLY_ADD"
_ma.inputs[1].default_value = 0.5; _ma.inputs[2].default_value = 0.5
SKY = WN.new("ShaderNodeValToRGB")
WL.new(_tc.outputs["Generated"], _sep.inputs["Vector"]); WL.new(_sep.outputs["Z"], _ma.inputs[0]); WL.new(_ma.outputs["Value"], SKY.inputs["Fac"])
WL.new(SKY.outputs["Color"], BG.inputs["Color"])
SKY_POS = [0.0, 0.40, 0.50, 0.56, 0.80]
for _ in range(max(0, len(SKY_POS) - len(SKY.color_ramp.elements))): SKY.color_ramp.elements.new(0.5)
for i, p in enumerate(SKY_POS): SKY.color_ramp.elements[i].position = p
def sky(cols, strength):
    for i, c in enumerate(cols): SKY.color_ramp.elements[i].color = (*c, 1)
    BG.inputs["Strength"].default_value = strength

SUN_AZ = (0.38, 0.925)   # horizontal direction to the sun (normalised)
SUN_D = 330.0
SUN_HS = 30.0            # half size of the square sun (about 5.2 degrees): big enough to read as the countdown
LINE_Z = -1.0            # the red "reset line" in the sky (sun touching it = timer running out)
sun_disc = box("sundisc", (2 * SUN_HS, 0.1, 2 * SUN_HS), HIDE, M["sun"])
sun_halo = box("sunhalo", (2 * SUN_HS * 1.9, 0.1, 2 * SUN_HS * 1.9), HIDE, M["sunhalo"])
timer_line = box("timerline", (900, 0.5, 3.2), (SUN_AZ[0] * (SUN_D + 8), SUN_AZ[1] * (SUN_D + 8), LINE_Z), M["timer"],
                 rot=(0, 0, math.atan2(-SUN_AZ[0], SUN_AZ[1])))
for o in (sun_disc, sun_halo, timer_line):
    o.visible_shadow = False
    try: o.visible_diffuse = False; o.visible_glossy = True
    except Exception: pass

def place_sun(elev_deg):
    """square sun at elevation (deg, centre) along SUN_AZ; the part below the reset line is cut off"""
    zc = SUN_D * math.tan(R(elev_deg))
    top, bot = zc + SUN_HS, max(zc - SUN_HS, LINE_Z + 0.8)
    rz = math.atan2(-SUN_AZ[0], SUN_AZ[1])
    if top <= bot:
        sun_disc.location = HIDE; sun_halo.location = HIDE
    else:
        sun_disc.location = (SUN_AZ[0] * SUN_D, SUN_AZ[1] * SUN_D, (top + bot) / 2); sun_disc.scale = (1, 1, (top - bot) / (2 * SUN_HS))
        sun_disc.rotation_euler = (0, 0, rz)
        hb = max(zc - SUN_HS * 1.9, LINE_Z + 0.8); ht = zc + SUN_HS * 1.9
        if False and ht > hb:   # halo read as a pale box in r1: off
            sun_halo.location = (SUN_AZ[0] * (SUN_D + 4), SUN_AZ[1] * (SUN_D + 4), (ht + hb) / 2); sun_halo.scale = (1, 1, (ht - hb) / (2 * SUN_HS * 1.9))
            sun_halo.rotation_euler = (0, 0, rz)
        else: sun_halo.location = HIDE
    # sun lamp shines from that direction (light travels -d)
    e = R(max(elev_deg, 1.5) + 6.0)          # keep a usable key angle even when the disc is on the line
    a = math.pi / 2 - e
    b = math.atan2(SUN_AZ[0], -SUN_AZ[1])
    sun.rotation_euler = (a, 0, b)

# =============== characters ===============
pip = human("pip", "pip")
nova = human("nova", "nova")
ghost = human("ghost", "you")
gpip = human("gpip", "pip", ghost=True, gmat=M["ghostk"], kidface=True)
gnova = human("gnova", "nova", ghost=True, gmat=M["ghostk"], kidface=True)
CHARS = [pip, nova, ghost, gpip, gnova]
PROJ_EXTRA = {}
