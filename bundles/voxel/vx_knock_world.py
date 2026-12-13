# Sets for "Knock Knock": Mila's small blocky house at the forest edge (exterior + interior + unfinished lantern),
# the forest with a small cave, torches, the glowing crystal, the Shadow, particles, fog volume, sky, camera.
# exec'd inside vx_knock.py (shared globals). House front (door) faces -y; the forest wraps the back and sides; cave to the north-west.
HIDE = (0, 0, -500)
rng = random.Random(11)

def dyn(o):
    for x in [o] + list(o.children_recursive): x["dyn"] = 1
    return o

def block(x, y, z, mat, name="blk"):
    """unit block with its bottom at z"""
    return box(name, (1, 1, 1), (x, y, z + 0.5), mat)

# =============== ground + path ===============
# block terrain (mc1): whole 1 m blocks, flat where the story happens, terraced hills out to the horizon
FLAT = (-20, 20, -24, 26)
def terrain_h(x, y):
    e = max(FLAT[0] - x, x - FLAT[1], FLAT[2] - y, y - FLAT[3], 0)
    if e <= 0: return 0
    n = 2.6 * math.sin(x * 0.11 + 1.3) + 2.2 * math.cos(y * 0.093 + 0.4) + 1.6 * math.sin((x + y) * 0.051) + 1.2 * math.sin(x * 0.27 - y * 0.19)
    return int(max(0, min(16, math.floor(e * 0.32 + n * min(1.0, e / 10.0) + 0.3))))
TR = 100
_H = {}
for _x in range(-TR, TR + 1):
    for _y in range(-TR, TR + 1): _H[(_x, _y)] = terrain_h(_x, _y)
def build_terrain():
    V, Fc, MI = [], [], []
    def quad(a, b, c, d, mi):
        k = len(V); V.extend([a, b, c, d]); Fc.append((k, k + 1, k + 2, k + 3)); MI.append(mi)
    for (x, y), h in _H.items():
        x0, x1, y0, y1 = x - 0.5, x + 0.5, y - 0.5, y + 0.5
        quad((x0, y0, h), (x1, y0, h), (x1, y1, h), (x0, y1, h), 0)
        for (dx, dy) in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            hn = _H.get((x + dx, y + dy), -1)
            for z in range(max(hn, -1), h):
                mi = 0 if z == h - 1 else 1
                if dx == 1: quad((x1, y0, z), (x1, y1, z), (x1, y1, z + 1), (x1, y0, z + 1), mi)
                if dx == -1: quad((x0, y1, z), (x0, y0, z), (x0, y0, z + 1), (x0, y1, z + 1), mi)
                if dy == 1: quad((x1, y1, z), (x0, y1, z), (x0, y1, z + 1), (x1, y1, z + 1), mi)
                if dy == -1: quad((x0, y0, z), (x1, y0, z), (x1, y0, z + 1), (x0, y0, z + 1), mi)
    me = bpy.data.meshes.new("terrain"); me.from_pydata(V, [], Fc); me.update()
    me.materials.append(M["grassblk"]); me.materials.append(M["dirtw"])
    me.polygons.foreach_set("material_index", MI); me.update()
    ob = bpy.data.objects.new("terrain", me); sc.collection.objects.link(ob)
    return ob
TERRAIN = build_terrain()
box("ground", (1200, 1200, 1), (0, 0, -0.52), M["grassblk"])
for y in range(-14, -2): box("path", (1.0, 1.0, 0.04), (0, y + 0.5, 0.02), M["path"])

# =============== MILA'S HOUSE (outer x -3.5..3.5, y -3..3; interior x -2.5..2.5, y -2..2; walls z 0..4) ===============
HX, HY = 3, 2.5
WALL = {"front": [], "back": [], "left": [], "right": []}
DOOR_HOLE = {(0, 0), (0, 1)}
FRONT_WIN = {(-2, 1), (2, 1)}
BACK_WIN = {(1, 1), (1, 2)}
SIDE_WIN = {(0, 1)}
WINDOWS = []
for xi in range(-3, 4):
    for z in range(4):
        corner = xi in (-3, 3)
        mat = M["logv"] if corner else (M["cobble"] if z == 0 else M["oak"])
        if (xi, z) not in DOOR_HOLE and (xi, z) not in FRONT_WIN: WALL["front"].append(block(xi, -2.5, z, mat, "wf"))
        if (xi, z) not in BACK_WIN: WALL["back"].append(block(xi, 2.5, z, mat, "wb"))
for yi in (-1.5, -0.5, 0.5, 1.5):
    for z in range(4):
        mat = M["cobble"] if z == 0 else M["oak"]
        for side, x in (("left", -3), ("right", 3)):
            if (round(yi + 0.5), z) in SIDE_WIN and yi == -0.5: continue
            WALL[side].append(block(x, yi, z, mat, "ws"))
for (xi, z) in FRONT_WIN: WINDOWS.append(box("win", (1.0, 0.08, 1.0), (xi, -2.5, z + 0.5), M["glass"]))
WINDOWS.append(box("winb", (1.0, 0.08, 2.0), (1, 2.5, 2.0), M["glass"]))
for x in (-3, 3): WINDOWS.append(box("wins", (0.08, 1.0, 1.0), (x, -0.5, 1.5), M["glass"]))
for w in WINDOWS: w.visible_shadow = False
# window frames (spruce) so the panes read
for (xi, z) in FRONT_WIN:
    box("wfr", (1.0, 0.14, 0.1), (xi, -3.02, z + 0.05), M["spruce"]); box("wfr", (0.1, 0.14, 1.0), (xi, -3.02, z + 0.5), M["spruce"])
# roof: stepped spruce gable along x, eave overhang; solid attic
ROOF = []
for k in range(4):
    ROOF.append(box("roof", (8.2, 7.4 - 2 * k, 1.0), (0, 0, 4.5 + k), M["spruce"]))
ROOF.append(box("ridge", (8.4, 0.9, 0.5), (0, 0, 8.2), M["log"]))
CEIL = box("ceil", (6.0, 5.0, 0.12), (0, 0, 3.94), M["spruce"])
CHIMNEY = [block(2, 1.5, z, M["cobble"], "chim") for z in range(4, 9)]
box("floor", (6.0, 5.0, 0.05), (0, 0, 0.025), M["oak"])
box("rug", (2.4, 1.6, 0.03), (0.2, -0.6, 0.06), M["wool_r"])
box("step", (1.0, 0.6, 0.12), (0, -3.3, 0.06), M["cobble"])
# door (old, spruce) with a peephole; the new door (oak + gold knocker) is for the morning
DOOR = empty("door", (0, -2.5, 0))
box("doorp", (0.98, 0.1875, 1.98), (0, 0, 1.0), M["sdoor"], DOOR)
box("peep", (0.11, 0.24, 0.11), (0, 0, 1.52), M["iron"], DOOR); box("peepg", (0.06, 0.25, 0.06), (0, 0, 1.52), M["black"], DOOR)
KNOB = box("knob", (0.08, 0.3, 0.08), (0.36, 0, 1.0), M["iron"], DOOR)
NEWDOOR = empty("newdoor", HIDE)          # origin on the hinge (x = -0.5); rotate z to open
box("ndoorp", (0.98, 0.1875, 1.98), (0.5, 0, 1.0), M["odoor"], NEWDOOR)
box("ndknock", (0.26, 0.05, 0.26), (0.5, -0.12, 1.42), M["gold"], NEWDOOR); box("ndknockh", (0.12, 0.06, 0.12), (0.5, -0.12, 1.42), M["spruce"], NEWDOOR)
box("ndknob", (0.08, 0.3, 0.08), (0.86, 0, 1.0), M["gold"], NEWDOOR)
# boards for the barricade montage (hidden until used)
BOARDS = [box("board", (1.15, 0.1, 0.22), HIDE, M["oak"]) for _ in range(6)]

# =============== interior props ===============
TABLE = [box("table", (1.0, 1.0, 0.12), (-1.8, 1.3, 0.94), M["craft"]), box("tleg", (0.16, 0.16, 0.9), (-1.8, 1.3, 0.45), M["spruce"])]
CHEST = [box("chest", (0.875, 0.875, 0.75), (1.9, 1.4, 0.4), M["chest"]), box("chestl", (0.9, 0.9, 0.1), (1.9, 1.4, 0.72), M["chest"]),
         box("chestk", (0.14, 0.05, 0.16), (1.9, 0.98, 0.6), M["iron"])]
CHEST_HOME0 = [(1.9, 1.4, 0.4), (1.9, 1.4, 0.72), (1.9, 0.98, 0.6)]
box("shelf", (0.3, 1.6, 0.08), (-2.35, -0.3, 2.3), M["spruce"])
for k, c in enumerate(((0.2, 0.5, 0.8), (0.8, 0.3, 0.2), (0.3, 0.7, 0.3))):
    box("jar", (0.18, 0.18, 0.24), (-2.35, -0.85 + k * 0.4, 2.46), mat_flat("jar%d" % k, c, emit=0.02, rough=0.3))
# hanging frying pan on the left wall (setup for the gag)
def pan(name, parent=None):
    e = empty(name, HIDE, parent=parent)
    box(name + "_disc", (0.46, 0.46, 0.05), (0, 0, 0), M["iron"], e)
    box(name + "_face", (0.36, 0.36, 0.01), (0, 0, -0.03), M["steel"], e)        # bright pan bottom so the face reads
    for (w, d, dx, dy) in ((0.5, 0.05, 0, 0.24), (0.5, 0.05, 0, -0.24), (0.05, 0.5, 0.24, 0), (0.05, 0.5, -0.24, 0)):
        box(name + "_rim", (w, d, 0.1), (dx, dy, 0.03), M["iron"], e)
    box(name + "_handle", (0.08, 0.45, 0.06), (0, -0.46, 0.02), M["spruce"], e)
    return e
PAN_WALL = pan("panwall"); PAN_WALL.location = (-2.44, 1.0, 1.9); PAN_WALL.rotation_euler = (0, R(90), 0)
PAN = dyn(pan("pan"))
# THE LANTERN (big, unfinished): stone pedestal, iron frame, gold plates, two amber panes, one side open + a leaning plank, empty socket
LAN = (-0.6, 1.1)
box("lped", (1.0, 1.0, 0.8), (LAN[0], LAN[1], 0.4), M["sbrick"])
for dx in (-0.42, 0.42):
    for dy in (-0.42, 0.42): box("lpost", (0.1, 0.1, 1.6), (LAN[0] + dx, LAN[1] + dy, 1.6), M["iron"])
box("lbase", (0.98, 0.98, 0.1), (LAN[0], LAN[1], 0.85), M["gold"]); box("ltop", (1.0, 1.0, 0.1), (LAN[0], LAN[1], 2.42), M["gold"])
box("lroof1", (0.72, 0.72, 0.2), (LAN[0], LAN[1], 2.56), M["iron"]); box("lroof2", (0.4, 0.4, 0.2), (LAN[0], LAN[1], 2.74), M["iron"])
box("lring", (0.2, 0.05, 0.2), (LAN[0], LAN[1], 2.95), M["gold"])
LPANES = [box("lpane", (0.84, 0.03, 1.48), (LAN[0], LAN[1] + 0.42, 1.64), M["amberglass"]),
          box("lpane", (0.03, 0.84, 1.48), (LAN[0] - 0.42, LAN[1], 1.64), M["amberglass"]),
          box("lpane", (0.84, 0.03, 0.55), (LAN[0], LAN[1] - 0.42, 1.18), M["amberglass"])]     # front: only the lower half fitted
noshadow(LPANES)
box("lplank", (0.14, 0.05, 1.7), (LAN[0] + 0.62, LAN[1] - 0.3, 0.88), M["oak"], rot=(R(-8), R(14), 0))
box("lrod", (0.08, 0.08, 0.62), (LAN[0], LAN[1], 1.2), M["gold"])
box("lcup", (0.3, 0.3, 0.06), (LAN[0], LAN[1], 1.52), M["gold"])
LRING = box("lringglow", (0.2, 0.2, 0.012), (LAN[0], LAN[1], 1.556), M["sockglow"])     # faint cool glow in the empty socket
LRING.visible_shadow = False
# socket = a low square gold collar (r1-r6 prongs could read as fingers / a hand)
for (w, d, dx, dy) in ((0.30, 0.05, 0, 0.125), (0.30, 0.05, 0, -0.125), (0.05, 0.20, 0.125, 0), (0.05, 0.20, -0.125, 0)):
    box("lcollar", (w, d, 0.07), (LAN[0] + dx, LAN[1] + dy, 1.585), M["gold"])
SOCKET = (LAN[0], LAN[1], 1.7)
LAN_L = light("lanL", "POINT", (LAN[0], LAN[1], 1.7), 0, (0.8, 0.95, 1.0), 0.15)

# =============== torches ===============
TORCHES = []
def torch(name, pos, tilt=(0, 0), stick=0.6, power=25):
    e = empty(name, pos, rot=(R(tilt[0]), R(tilt[1]), 0))
    box(name + "_stick", (0.125, 0.125, stick), (0, 0, stick / 2), M["spruce"], e)
    fl = empty(name + "_fl", (0, 0, stick + 0.06), parent=e)
    o1 = box(name + "_flo", (0.125, 0.125, 0.125), (0, 0, 0), M["flamepx"], fl); o2 = box(name + "_flc", (0.0625, 0.0625, 0.0625), (0, 0, 0.07), M["flamecore"], fl)
    noshadow([o1, o2])
    lt = light(name + "_L", "POINT", (0, 0, 0), power, (1.0, 0.55, 0.22), 0.08); lt.parent = fl; lt.location = (0, 0, 0.12)
    d = {"e": e, "fl": fl, "L": lt, "power": power, "pos": pos, "top": (pos[0], pos[1], pos[2] + stick + 0.06), "seed": len(TORCHES) * 7 + 3}
    TORCHES.append(d); return d
T_WALL_L = torch("twl", (-1.05, -3.05, 1.7), tilt=(-22, 0), stick=0.45, power=18)
T_WALL_R = torch("twr", (1.05, -3.05, 1.7), tilt=(-22, 0), stick=0.45, power=18)
POSTS = [(-1.7, -6.0), (1.7, -6.0), (-1.7, -9.5), (1.7, -9.5)]
for (x, y) in POSTS:
    box("tpost", (0.25, 0.25, 1.17), (x, y, 0.585), M["oak"])
for x in (-1.7, 1.7):           # oak fence rails between the torch posts (MC fence)
    for z in (0.45, 0.9): box("frail", (0.125, 3.25, 0.19), (x, -7.75, z), M["oak"])
T_POSTS = [torch("tp%d" % i, (x, y, 1.17), stick=0.5, power=22) for i, (x, y) in enumerate(POSTS)]
T_IN = torch("tin", (2.44, -0.9, 1.7), tilt=(0, 22), stick=0.45, power=14)       # interior wall torch (right wall)
T_HAND = dyn(torch("thand", HIDE, stick=0.5, power=22)["e"])                   # the torch Mila is placing
T_HANDD = TORCHES[-1]
box("tfpost", (0.25, 0.25, 1.2), (-9.0, 5.2, 0.6), M["oak"])
T_FOREST = torch("tforest", (-9.0, 5.2, 1.2), stick=0.4, power=30)               # a torch on a tall pole by the forest path (the Shadow eats it)

def flicker(f, td, scale=1.0, on=True):
    if not on:
        td["fl"].scale = (0.001, 0.001, 0.001); td["L"].data.energy = 0; return
    rr = math.sin(f * 0.9 + td["seed"]) * 0.5 + math.sin(f * 2.3 + td["seed"] * 1.7) * 0.3
    s = scale * (1.0 + 0.10 * rr)
    td["fl"].scale = (s, s, s * (1.0 + 0.15 * rr)); td["L"].data.energy = td["power"] * scale * (1.0 + 0.18 * rr)

# =============== forest ===============
TREES = []
def tree(x, y, h, big=False):
    """classic MC oak: log trunk h high, two 5x5 layers (corners cut), a 3x3 layer, a plus on top"""
    z0 = _H.get((int(x), int(y)), 0)
    for z in range(h): block(x, y, z0 + z, M["logv"], "trunk")
    lm = M["leaves"] if rng.random() < 0.6 else M["leaves2"]
    w = 5 if not big else 7
    for zl in (z0 + h - 2, z0 + h - 1):
        box("leafA", (w, w - 2, 1), (x, y, zl + 0.5), lm); box("leafA", (w - 2, w, 1), (x, y, zl + 0.5), lm)
    box("leafB", (3, 3, 1) if not big else (5, 5, 1), (x, y, z0 + h + 0.5), lm)
    box("leafC", (3, 1, 1), (x, y, z0 + h + 1.5), lm); box("leafC", (1, 3, 1), (x, y, z0 + h + 1.5), lm)
    TREES.append((x, y, h))
CAVE = (-12.0, 12.0)
def clear(x, y):
    if abs(x) < 6.0 and -16 < y < 6.0: return False              # house + yard + path
    if -18 < x < -6 and 7 < y < 20: return False                   # cave hill
    if abs(x - CAVE[0]) < 4 and CAVE[1] - 9 < y < CAVE[1]: return False   # clearing in front of the cave
    return True
placed = 0
while placed < 70:
    x = round(rng.uniform(-46, 46)); y = round(rng.uniform(-30, 52))
    if not clear(x, y): continue
    if y < -6 and rng.random() < 0.75: continue                     # keep the front meadow open
    if any((x - a) ** 2 + (y - b) ** 2 < 20 for (a, b, _) in TREES): continue
    tree(x, y, rng.choice((4, 5, 5, 6)), big=rng.random() < 0.2); placed += 1
_far = 0
while _far < 170:           # distant forest on the hills, out to the horizon
    x = round(rng.uniform(-95, 95)); y = round(rng.uniform(-95, 95))
    if max(abs(x), abs(y)) < 30 or not clear(x, y): continue
    if y < -40 and abs(x) < 25 and rng.random() < 0.7: continue
    if any((x - a) ** 2 + (y - b) ** 2 < 16 for (a, b, _) in TREES): continue
    tree(x, y, rng.choice((4, 5, 5, 6)), big=rng.random() < 0.15); _far += 1
for (x, y) in ((-6, 4), (6, 5), (-7, -1), (7, 0), (-9, 8), (5, 9)):     # framing trees right at the forest edge
    if not any((x - a) ** 2 + (y - b) ** 2 < 9 for (a, b, _) in TREES): tree(x, y, 5)
BUSHES = [(-4.6, -4.0), (4.4, -3.6), (-8.5, 3.0), (-9.0, 6.5)]
BUSH_OBJ = [box("bush", (1.0, 1.0, 1.0), (x, y, 0.5), M["leavesO"]) for (x, y) in BUSHES]
FLOWERS = []
def no_sprite(x, y):
    if -5.5 < x < 5.5 and -6.5 < y < 4.5: return True           # house, porch, the wall Groan sits against
    if abs(x) < 1.4 and -16 < y < -3: return True                 # path
    if abs(x - CAVE[0]) < 5 and CAVE[1] - 10 < y < CAVE[1] + 6: return True
    if math.dist((x, y), (-9.0, 5.2)) < 2.2 or math.dist((x, y), (-9.7, 2.1)) < 1.5: return True     # forest torch / shot 34
    if math.dist((x, y), (-7.4, 1.0)) < 1.6: return True          # shot 31
    return False
SPRITES = build_sprites(no_sprite, _H, rng)

# =============== the cave (hollow stone hill, mouth on -y) ===============
cx, cy = CAVE
for (x0, x1, y0, y1, z0, z1, m) in (
        (-4, 4, 4, 5, 0, 5, "stone"), (-4, -2, -2, 4, 0, 5, "stone"), (2, 4, -2, 4, 0, 5, "stone"), (-2, 2, -2, 4, 3, 5, "stone"),
        (-2, -1, -2, -0.5, 0, 3, "stone"), (1, 2, -2, -0.5, 0, 3, "stone"), (-1, 1, -2, -0.5, 2.6, 3, "stone"),
        (-3.5, 3.5, -1.5, 4.5, 5, 6, "grass"), (-2, 2, 0, 3.5, 6, 7, "grass"), (-4, 4, -2.5, -2, 0, 1.0, "cobble")):
    box("cave", (x1 - x0, y1 - y0, z1 - z0), (cx + (x0 + x1) / 2, cy + (y0 + y1) / 2, (z0 + z1) / 2), M[m])
box("cavefloor", (4, 6, 0.05), (cx, cy + 1, 0.03), M["dirt"])
CAVE_GEMS = []
for (dx, dy, dz) in ((-1.85, 2.5, 1.4), (1.85, 1.2, 0.9), (-1.0, 3.85, 2.2), (1.2, 3.85, 0.5), (-1.85, 0.6, 2.4)):
    g = box("cgem", (0.16, 0.16, 0.3), (cx + dx, cy + dy, dz), M["crystal"], rot=(R(25), R(15), R(45))); CAVE_GEMS.append(g)
box("cstub", (0.6, 0.6, 0.5), (cx, cy + 2.6, 0.25), M["stone"])
CAVE_L = light("caveL", "POINT", (cx, cy + 2.4, 1.2), 0, (0.55, 0.95, 1.0), 0.3)

# =============== crystal prop ===============
def crystal(name):
    e = empty(name, HIDE)
    box(name + "_c", (0.16, 0.16, 0.34), (0, 0, 0), M["crystalc"], e, rot=(0, 0, R(45)))
    box(name + "_o", (0.22, 0.22, 0.24), (0, 0, 0), M["crystal"], e, rot=(0, 0, R(45)))
    box(name + "_t", (0.10, 0.10, 0.12), (0, 0, 0.21), M["crystal"], e, rot=(0, 0, R(45)))
    box(name + "_b", (0.10, 0.10, 0.12), (0, 0, -0.21), M["crystal"], e, rot=(0, 0, R(45)))
    for o in e.children: o.visible_shadow = False
    lt = light(name + "_L", "POINT", (0, 0, 0), 0, (0.6, 0.95, 1.0), 0.12); lt.parent = e
    return {"e": dyn(e), "L": lt}
CRY = crystal("crystal")

# =============== flower (for the morning knock) ===============
FLOWER = empty("flower", HIDE)
box("fl_stem", (0.06, 0.06, 0.5), (0, 0, 0.25), M["stem"], FLOWER); box("fl_leaf", (0.18, 0.05, 0.08), (0.08, 0, 0.2), M["stem"], FLOWER)
for dx, dz in ((0.09, 0), (-0.09, 0), (0, 0.09), (0, -0.09)): box("fl_pet", (0.12, 0.06, 0.12), (dx, 0, 0.56 + dz), M["petal"], FLOWER)
box("fl_mid", (0.08, 0.08, 0.08), (0, 0, 0.56), M["yellow"], FLOWER)
dyn(FLOWER)

CLOUDS = build_clouds()
# =============== the SHADOW (mc1): a tall MC-style mob (8 px head with a jaw, long thin limbs) + a few smoke-cube particles ===============
SH = empty("shadow", HIDE)
SHM = build_shadow_mob(SH)
SH_CUBES = []
srng = random.Random(5)
for i in range(26):
    h = srng.random() ** 0.8 * 2.1
    rad = 0.55 * (1.0 - 0.45 * abs(h - 1.0)) * srng.uniform(0.3, 1.0)
    a = srng.uniform(0, 2 * math.pi); s = srng.uniform(0.16, 0.42) * (1.0 - 0.3 * h / 2.1)
    s *= 0.4
    o = box("shc", (s, s, s), (0, 0, 0), M["smoke"] if srng.random() < 0.5 else M["smoke2"], SH)
    SH_CUBES.append({"o": o, "a": a, "r": rad, "h": h, "w": srng.uniform(0.6, 1.6), "ph": srng.uniform(0, 6.3)})
SH_EYES = [box("sheye", (2 * P, 0.004, 1 * P), (sx * 2 * P, 4 * P + 0.002, 2 * P), M["sheye"], SHM["head"]) for sx in (1, -1)]
SH_EYEL = light("sheyeL", "POINT", (0, 0.45, 1.66), 0, (1.0, 0.7, 0.3), 0.05); SH_EYEL.parent = SH
noshadow(SH_EYES)
dyn(SH)
STREAM = [box("stream", (0.12, 0.12, 0.12), HIDE, M["flame"]) for _ in range(16)]
noshadow(STREAM); [dyn(o) for o in STREAM]

# =============== particles ===============
MOTES = [box("mote", (0.05, 0.05, 0.05), HIDE, M["mote"]) for _ in range(60)]
STARS = []
for _ in range(6):        # 4-point cartoon star: two crossed bars
    st = box("star", (0.16, 0.03, 0.05), HIDE, M["star"]); box("starb", (0.05, 0.03, 0.16), (0, 0, 0), M["star"], st); STARS.append(st)
# wall-hole dressing for the frying-pan gag: crack lines + jagged chunks round the broken block (hidden until used)
CRACKS = [box("crack", (0.012, 0.03, 0.03), HIDE, M["black"]) for _ in range(10)]
CHUNKS = [box("chunk", (0.14, 0.14, 0.14), HIDE, M["oak"]) for _ in range(6)]
DEBRIS = [box("debris", (0.18, 0.18, 0.18), HIDE, M["oak"]) for _ in range(30)]
SHARDS = [box("shard", (0.2, 0.2, 0.2), HIDE, M["smoke"]) for _ in range(40)]
noshadow(MOTES + STARS)
for o in MOTES + STARS + DEBRIS + SHARDS: dyn(o)
BLAST = box("blast", (1, 1, 1), HIDE, M["blast"]); BLAST.visible_shadow = False; dyn(BLAST)
BLAST_L = light("blastL", "POINT", HIDE, 0, (1.0, 0.98, 0.92), 0.3); dyn(BLAST_L)

# =============== fog volume (colour + density set per shot) ===============
FOG = box("fog", (160, 160, 40), (0, 0, 19.9), M["black"])
fm = bpy.data.materials.new("fogm"); fm.use_nodes = True
_N = fm.node_tree.nodes; _L = fm.node_tree.links
for n in list(_N): _N.remove(n)
FOGV = _N.new("ShaderNodeVolumePrincipled"); FOGV.inputs["Density"].default_value = 0.02; FOGV.inputs["Anisotropy"].default_value = 0.45
FOGOUT = _N.new("ShaderNodeOutputMaterial"); _L.new(FOGV.outputs["Volume"], FOGOUT.inputs["Volume"])
# homogeneous twin (same optics: scatter = col*d, absorption = (1-col)*d); Principled Volume requests the "density" attribute,
# which makes Cycles ray-march it; this pair has no spatial dependency, so Cycles samples it analytically
FOGS = _N.new("ShaderNodeVolumeScatter"); FOGA = _N.new("ShaderNodeVolumeAbsorption"); FOGADD = _N.new("ShaderNodeAddShader")
_L.new(FOGS.outputs["Volume"], FOGADD.inputs[0]); _L.new(FOGA.outputs["Volume"], FOGADD.inputs[1])
FOG.data.materials[0] = fm
FOG.visible_shadow = False
def fog_nodes(homog=True):
    for l in list(FOGOUT.inputs["Volume"].links): _L.remove(l)
    _L.new((FOGADD.outputs["Shader"] if homog else FOGV.outputs["Volume"]), FOGOUT.inputs["Volume"])
def fog(col, dens, aniso=0.45):
    FOGV.inputs["Color"].default_value = (*col, 1); FOGV.inputs["Density"].default_value = dens; FOGV.inputs["Anisotropy"].default_value = aniso
    FOGS.inputs["Color"].default_value = (*col, 1); FOGS.inputs["Density"].default_value = dens; FOGS.inputs["Anisotropy"].default_value = aniso
    FOGA.inputs["Color"].default_value = (*col, 1); FOGA.inputs["Density"].default_value = dens
    FOG.hide_render = dens <= 0.0

# =============== sky + sun/moon ===============
sun = light("sun", "SUN", (0, 0, 30), 3.0, (1.0, 0.6, 0.3)); sun.data.angle = R(1.5)
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True
WN = wd.node_tree.nodes; WL = wd.node_tree.links
BG = WN["Background"]
_tc = WN.new("ShaderNodeTexCoord"); _sep = WN.new("ShaderNodeSeparateXYZ"); _ma = WN.new("ShaderNodeMath"); _ma.operation = "MULTIPLY_ADD"
_ma.inputs[1].default_value = 0.5; _ma.inputs[2].default_value = 0.5
SKY = WN.new("ShaderNodeValToRGB")
WL.new(_tc.outputs["Generated"], _sep.inputs["Vector"]); WL.new(_sep.outputs["Z"], _ma.inputs[0]); WL.new(_ma.outputs["Value"], SKY.inputs["Fac"])
SKYADD = sky_extras(WN, WL, _tc, SKY.outputs["Color"], BG.inputs["Color"])
SKY_POS = [0.0, 0.48, 0.52, 0.62, 0.95]
for _ in range(max(0, len(SKY_POS) - len(SKY.color_ramp.elements))): SKY.color_ramp.elements.new(0.5)
for i, p in enumerate(SKY_POS): SKY.color_ramp.elements[i].position = p
def sky(cols, strength):
    for i, c in enumerate(cols): SKY.color_ramp.elements[i].color = (*c, 1)
    BG.inputs["Strength"].default_value = strength
def sun_dir(az_deg, elev_deg):
    """az: compass direction the light comes FROM (0 = +y north, 90 = +x east)"""
    sun.rotation_euler = (R(90 - elev_deg), 0, R(180 - az_deg))

# =============== characters ===============
mila = human("mila", "mila"); dyn(mila["root"])
groan = human("groan", "groan"); dyn(groan["root"])
CHARS = [mila, groan]
PROJ_EXTRA = {}

# =============== camera (rotation computed directly so a dutch roll is possible; keyed for motion blur) ===============
cd = bpy.data.cameras.new("cam"); cd.lens = 35; cd.clip_end = 400; cd.clip_start = 0.03
cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36
cam = bpy.data.objects.new("cam", cd); sc.collection.objects.link(cam); sc.camera = cam; cam["dyn"] = 1
keyL = light("keyL", "AREA", HIDE, 0, (1.0, 0.85, 0.7), 1.0); keyL.data.size = 1.2
rimL = light("rimL", "AREA", HIDE, 0, (0.6, 0.75, 1.0), 1.0); rimL.data.size = 1.0
for _l in (keyL, rimL):
    _l["dyn"] = 1
    try: _l.data.cycles.cast_shadow = True
    except Exception: pass

# =============== production props (shots 2-66) ===============
CURTAIN = dyn(box("curtain", (1.15, 0.05, 2.05), HIDE, M["wool_r"]))           # back window, inside; slides along x
CURT_OPEN = (2.05, 1.93, 2.0); CURT_SHUT = (1.0, 1.93, 2.0)
HAMMER = empty("hammer", HIDE)
box("hm_h", (0.05, 0.05, 0.34), (0, 0, 0.17), M["spruce"], HAMMER); box("hm_hd", (0.16, 0.07, 0.07), (0, 0, 0.34), M["iron"], HAMMER)
dyn(HAMMER)
BOARDS += [box("board", (1.15, 0.1, 0.22), HIDE, M["oak"]) for _ in range(6)]
for b_ in BOARDS: dyn(b_)
GIFTS = []
for nm, parts in (("cake", [((0.34, 0.34, 0.16), (0, 0, 0.08), "white"), ((0.36, 0.36, 0.05), (0, 0, 0.18), "wool_r")]),
                  ("fish", [((0.12, 0.42, 0.12), (0, 0, 0), "steel"), ((0.12, 0.12, 0.16), (0, -0.25, 0), "steel")]),
                  ("melon", [((0.3, 0.3, 0.3), (0, 0, 0), "leaves2")]),
                  ("bread", [((0.16, 0.4, 0.12), (0, 0, 0), "path")])):
    g_ = empty("gift_" + nm, HIDE)
    for (sz, lc, mt) in parts: box("g_" + nm, sz, lc, M[mt], g_)
    GIFTS.append(dyn(g_))
SMOKE = [box("smk", (0.09, 0.09, 0.09), HIDE, M["smoke2"]) for _ in range(14)]
noshadow(SMOKE); [dyn(o) for o in SMOKE]
# the other zombies of the button joke: Groan's body plan, different sweaters
ZOMBIES = []
for zi, col in enumerate(((0.75, 0.55, 0.10), (0.15, 0.35, 0.55), (0.55, 0.12, 0.15), (0.25, 0.45, 0.25))):
    z_ = human("zomb%d" % zi, "groan", sweater=(col[0], col[1], col[2], 1.0)); dyn(z_["root"]); z_["seed"] = 11 + 13 * zi
    ZOMBIES.append(z_)
CHARS += ZOMBIES
