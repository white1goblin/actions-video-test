# Per-shot animation for shots 6-69 (executed inside anim_full.py's globals, after anim_core.py).
# A_SETUP[n](G): one-time extras (props swapped/rebuilt, fx prepared, background life created) after the storyboard staging.
# A_STATE[n](f, G): pure function of the local frame f (1..L): camera, characters, fx. Never reads state of earlier frames.
A_SETUP, A_STATE = {}, {}
PIPS = {14: 1.8, 34: 1.8, 49: 1.9, 55: 1.9}       # bigger pips where the totem is small in frame
def AS(n):
    def d(fn): A_SETUP[n] = fn; return fn
    return d
def AT(n):
    def d(fn): A_STATE[n] = fn; return fn
    return d
def ZBc(): return CH["ZB"]
def VLc(): return CH["VL"]
def fdir(facing): a = math.radians(facing); return Vector((math.sin(a), -math.cos(a), 0.0))
def V(*a): return Vector(a)
def eyep(tag, f=None, path=None, dz=0.0):
    p = Vector(C[tag]["eye"])
    if path and f is not None: d = vkeys(path, f, 3); p = p + Vector(d)
    return p + Vector((0, 0, dz))
def nobow(ch, side="L", aim_pitch=0.0):
    for o in list(bpy.data.objects):
        if o.name.split(".")[0] == "bow": bpy.data.objects.remove(o, do_unlink=True)
    return bow(ch, aim_pitch=aim_pitch, side=side, arrow=False)
def arrow_at(o, p, d):
    o.location = p; o.rotation_euler = Vector(d).normalized().to_track_quat("X", "Z").to_euler()
def rebuild_totem(pips=3, crack=0, glow=True):
    old = ob1("totem"); mw = old.matrix_world.copy()
    for o in list(bpy.data.objects):
        if o.name.startswith("totem"): bpy.data.objects.remove(o, do_unlink=True)
    t = totem("tot2", pips=pips, crack=crack, glow=glow); t.matrix_world = mw; bpy.context.view_layer.update(); tob(t); base_loc(t); base_rot(t)
    return t
CRACK1 = [(0.1, 4.6), (-0.2, 3.8), (0.25, 3.0), (-0.1, 2.2)]
CRACK2 = [(0.3, 1.4), (-0.2, 0.6), (0.2, -0.3), (-0.3, -1.0), (0.5, 4.2), (0.9, 3.9)]
def crack_pieces(t, pts):
    l = []; pz = 0.032
    for i, (cx, cz) in enumerate(pts):
        o = boxes("crk%d" % i, [cbox((0, 0, 0), (0.45 * pz, 0.2 * pz, 1.0 * pz), M("050505"))], shadow=False)
        o.parent = t; o.location = (cx * pz, -0.58 * pz, cz * pz); tob(o); l.append(o)
    return l
def grains(loc, n=14, name="grn"):
    sand = M("e8c070", 0.3); l = []
    rs = random.Random(5)
    for i in range(n):
        o = cube_("%s%d" % (name, i), 0.008, sand); o["ph"] = rs.uniform(0, 1); o["dx"] = rs.uniform(-0.004, 0.004); l.append(o)
    return l
def grains_step(l, f, loc, on, s=1.0, top=0.19, fall=0.045):
    t = (f - 1) / FPS
    for o in l:
        ph = (t * 3.2 + o["ph"]) % 1.0
        o.location = (loc[0] + o["dx"], loc[1], loc[2] + (top - ph * fall) * s); k = 1.0 if on else 0.001
        o.scale = (k, k, k * 1.5)
def pip_sock(emit):
    return tsock(mat_emit_sock(M(PIP_HEX, emit)))
def day_life(birds=3, leaves=4, seed=1, sy=(0.74, 0.92)):
    if birds: life_birds(birds, seed=seed, sy=sy)
    if leaves: life_leaves(leaves, seed=seed)

# =================================== ACT 1 (shots 6-20) ===================================
@AS(6)
def _(G):
    nobow(JJ, "L"); G["arrow"] = tob(arrow((0, 0, 0))); G["p_rel"] = (hand(JJ, "R") + hand(JJ, "L")) / 2
    tgt = Vector((ISLAND_C[0] - 0.9 + B / 2 + 0.02, ISLAND_C[1], B * 0.55)); G["tgt"] = tgt
    day_life(2, 3, 6); life_rings([(-10.2, -8.6), (-11.8, -6.4)], 34)
@AT(6)
def _(f, G):
    camf(f, L, push=0.55, t1=30, whip=(50, 8, G["tgt"] + Vector((0.6, -0.3, 0.25))), shakes=[(58, 6, 0.7)])
    rel = lambda ch: (pose(ch, "bow_draw"), armR(ch, -60, 10, 0.3), rot(ch, "Chest", "Z", -6))
    act(JJ, f, keys=[(1, "bow_low"), (6, "base", 14, "ao"), (46, rel, 4, "snap"), (54, "base", 14, "sm")],
        moods=[(1, "happy"), (16, "determined"), (28, "happy"), (46, "laugh", "laugh"), (58, "happy")], wink=[(30, 37)], talk=[(47, 55)],
        head=[(1, (0, 0, 0)), (28, (6, -4, 4), 6, "ao"), (40, (0, 0, 0), 6)])
    a = G["arrow"]
    if f < 46:
        hr, hl_ = hand(JJ, "R"), hand(JJ, "L"); arrow_at(a, (hr + hl_) / 2, hl_ - hr); a.scale = (1, 1, 1) if f >= 12 else (0.001,) * 3
    else:
        p0 = Vector(G["p_rel"]); d = G["tgt"] - p0
        x = cl((f - 46) / 12.0)
        if x < 1: arrow_at(a, p0 + d * x + Vector((0, 0, 0.25 * math.sin(math.pi * x))), d); a.scale = (1, 1, 1)
        else:
            wob = 10 * math.exp(-(f - 58) / 5.0) * math.sin((f - 58) * 2.2)
            arrow_at(a, G["tgt"] - d.normalized() * 0.22, d + Vector((0, 0, 0.02 * wob)))

@AS(7)
def _(G):
    fl = ob1("lilyflower")
    if fl: attach(fl, MK, "Chest")
    life_rings([lambda f: C["Mikey"]["loc"]], 30, 0.7, 0.05)
@AT(7)
def _(f, G):
    camf(f, L, truck=(0.45, 0.05))
    t = (f - 1) / FPS
    sigh = lambda ch, f_: rot(ch, "Chest", "Y", -5 * math.sin(math.pi * seg(f_, 58, 76)))
    act(MK, f, moods=[(1, "sleepy", "yawn"), (28, "sleepy", "sleepy"), (46, "neutral", "sleepy"), (58, "envy", "envy"), (84, "sleepy", "sleepy")],
        head=[(1, (0, -10, 0)), (24, (0, 0, 0), 10), (46, (-14, 0, 6), 10, "ao"), (82, (-4, 0, 0), 12)], extra=sigh, breath=1.6,
        off=lambda f_: (0.02 * t, 0.0, 0.022 * wv((f_ - 1) / FPS, 0.5)), rotf=lambda f_: (2.5 * (f_ - 1) / FPS, 0, 2 * wv((f_ - 1) / FPS, 0.3)))

@AS(8)
def _(G):
    v = VLc(); camp = cam.location.copy()
    d = (Vector(C["VL"]["loc"]) - camp); d.z = 0; d.normalize(); r = Vector((d.y, -d.x, 0))     # camera right on the ground
    G["path"] = [(1, tuple(r * 0.9), 1, "lin"), (2, tuple(-r * 0.9), 70, "lin")]
    life_rings([lambda f: C["Mikey"]["loc"]], 30, 0.7, 0.05); day_life(2, 2, 8)
@AT(8)
def _(f, G):
    v = VLc()
    camf(f, L, follow=lambda f_: eyep("VL", f_, G["path"]), follow_k=0.85, focus_pt=lambda f_: eyep("VL", f_, G["path"]))
    act(v, f, path=G["path"], walk=[(1, 72, 1.3, 14, "shuffle")], talk=[(8, 26), (44, 64)], yaw=[(1, (-35, 0, 0), 1)], dart_amp=0.3,
        head=[(1, (0, 0, 0)), (30, (0, 0, 8), 12)])
    act(MK, f, head=[(1, (0, 0, 0)), (6, (20, 0, 0), 30, "sm"), (40, (34, 0, 14), 16, "sm")], moods=[(1, "neutral"), (40, "sad")],
        off=lambda f_: (0, 0, 0.02 * wv((f_ - 1) / FPS, 0.5)))

@AT(9)
def _(f, G):
    camf(f, L, push=0.35)
    t = (f - 1) / FPS
    def ex(ch, f_):
        k = 1 - seg(f_, 54, 62); rot(ch, "R_Arm", "Y", 7 * k * math.sin(2 * math.pi * 1.4 * t))
        rot(ch, "Chest", "Y", 4 * math.sin(math.pi * seg(f_, 56, 74)))
    act(JJ, f, moods=[(1, "neutral"), (30, "envy")], look=[(0, (0.0, 0.0)), (18, (-0.4, 0.0)), (48, (-0.45, -0.05)), (66, (-0.3, 0.05)), (82, (-0.42, 0.0))],
        extra=ex, talk=[(72, 80), (84, 92)], head_amp=0.6)

@AS(10)
def _(G):
    capture_cam()
    wf = M("e8e4dc"); d = 0.16; w = 2 * d * 18 / CB["lens"] * 0.94; h = w * RY / RX * 0.94; bt = 0.022
    it = [cbox((0, h / 2, 0), (w + bt, bt, 0.02), wf), cbox((0, -h / 2, 0), (w + bt, bt, 0.02), wf), cbox((w / 2, 0, 0), (bt, h, 0.02), wf), cbox((-w / 2, 0, 0), (bt, h, 0.02), wf)]
    o = boxes("winfg", it, shadow=False); o.matrix_world = Matrix.Translation(CB["loc"] + CB["fwd"] * d) @ CB["q"].to_matrix().to_4x4()
    G["gl"] = [tlight(o_) for o_ in objs("totem_glow")]
    life_motes(22, (0.8, 3.0), 10, "fff4dc", (0.006, 0.012), 0.6)
@AT(10)
def _(f, G):
    camf(f, L, push=0.75, ease_k="out")
    for L_ in G["gl"]:
        p = sum(math.exp(-((f - k) / 3.0) ** 2) for k in (22, 31, 40))
        lpow(L_, 0.8 + 1.2 * p)

@AS(11)
def _(G):
    life_sway(["fern"], 4, 0.5); day_life(3, 3, 11)
@AT(11)
def _(f, G):
    camf(f, L, orbit=8.0)
    rec = ("bow_back", {"turn": 20, "nod": -10})
    act(JJ, f, keys=[(1, "bow_low"), (6, "base", 10, "ao"), (48, rec, 4, "snap"), (54, "base", 10, "sm")], wink=[(22, 30)],
        moods=[(1, "happy"), (40, "determined"), (50, "happy")], talk=[(10, 20)], head=[(1, (0, 0, 0)), (20, (-10, 0, 6), 6, "ao"), (34, (0, 0, 0), 8)])
    shake = lambda ch, f_: rot(ch, "head", "Z", 16 * math.sin(2 * math.pi * 2.4 * (f_ - 16) / FPS) * seg(f_, 16, 19) * (1 - seg(f_, 36, 40)))
    act(MK, f, extra=shake, moods=[(1, "neutral"), (12, "scared"), (50, "shock"), (60, "scared")], talk=[(18, 30)])

@AS(12)
def _(G):
    t = ob1("totem"); recenter(t); tob(t); G["t"] = t
    G["t_end"] = (Vector(t.location), Euler(t.rotation_euler))
    G["t_up"] = Vector((7.6, 6.95, SHELF_TOP + 0.32)); G["yaw"] = math.radians(face_cam_yaw(G["t_up"]))
    a = ob1("arrow"); tob(a); G["a"] = (a, Vector(a.location), Euler(a.rotation_euler))
    G["gl"] = [tlight(o_) for o_ in objs("totem_glow")]
    life_motes(18, (0.8, 3.0), 12, "fff4dc", (0.006, 0.012), 0.6)
@AT(12)
def _(f, G):
    camf(f, L, whip_in=(10, 55, 4), shakes=[(13, 6, 0.8)])
    t = G["t"]
    up = G["t_up"]
    if f < 13:
        t.location = up; t.rotation_euler = Euler((0, 0, G["yaw"]))
    else:
        a = (f - 13) / FPS
        tip = back(cl((f - 13) / 8.0), 1.2)
        x = up + Vector((-0.22 * tip, 0.10 * tip, 0.04 * math.sin(math.pi * cl((f - 13) / 8.0))))
        if f > 21:
            g = (f - 21) / FPS; x = x + Vector((-0.5 * g, 0.2 * g, -0.5 * 9.8 * g * g))
        t.location = x; t.rotation_euler = Euler((math.radians(-40 * tip - 420 * max(0, a - 0.33)), math.radians(15 * tip), G["yaw"]))
    for L_ in G["gl"]: lpow(L_, 1.0 + 0.6 * math.exp(-((f - 14) / 3.0) ** 2))
    ao, ae, ar = G["a"]; d = Vector((1, 0, 0)); d.rotate(ar)
    if f <= 13:
        x = cl((f - 1) / 12.0); ao.location = ae - d * (3.0 * (1 - x)); ao.rotation_euler = ar
    else:
        g = (f - 13) / FPS; ao.location = ae - d * (0.6 * g) + Vector((0, 0, 0.8 * g - 4.9 * g * g)); ao.location.z = max(SHELF_TOP + 0.01 if g < 0.3 else 0.03, ao.location.z)
        ao.rotation_euler = Euler((ar.x + 6 * g, ar.y + 2 * g, ar.z + 9 * g))

@AS(13)
def _(G):
    t = rebuild_totem(3, 0, True); G["t"] = t
    G["crk"] = crack_pieces(t, CRACK1)
    G["gl"] = [tlight(o_) for o_ in objs("tot2_glow")]
@AT(13)
def _(f, G):
    camf(f, L, push=0.12)
    t = G["t"]; b = base_loc(t); r = base_rot(t)
    h = 0.14 * (1 - cl((f - 1) / 4.0)) ** 2 + (0.025 * math.sin(math.pi * cl((f - 5) / 5.0)) if 5 <= f <= 10 else 0)
    t.location = b + Vector((0, 0, h)); t.rotation_euler = Euler((r.x + math.radians(6) * math.exp(-f / 5.0) * math.sin(f * 1.3), r.y, r.z))
    for i, o in enumerate(G["crk"]): o.scale = (1, 1, max(0.001, cl((f - (18 + 3 * i)) / 2.0)))
    for L_ in G["gl"]: lpow(L_, 1.0 - 0.75 * math.exp(-((f - 31) / 1.5) ** 2) + 0.6 * math.exp(-((f - 34) / 2.0) ** 2))

@AS(14)
def _(G):
    d = (Vector(C["Mikey"]["loc"]) - Vector(C["JJ"]["loc"])); d.z = 0; d.normalize(); G["d"] = d
    G["pg"] = fx_prep("pglow"); G["pl"] = [tlight(o) for o in objs("pglow_pt")] + [tlight(o) for o in objs("totem_glow")]
    life_motes(16, (1.0, 4.0), 14, "fff4dc", (0.006, 0.012), 0.6)
@AT(14)
def _(f, G):
    camf(f, L, push=0.6)
    d = G["d"]; t = (f - 1) / FPS
    tug = lambda f_: tuple(d * (0.07 * math.sin(2 * math.pi * 1.3 * (f_ - 24) / FPS) * seg(f_, 22, 26) * (1 - seg(f_, 58, 62))))
    lean = lambda s: (lambda ch, f_: rot(ch, "Chest", "Y", s * 6 * math.sin(2 * math.pi * 1.3 * (f_ - 24) / FPS) * seg(f_, 22, 26) * (1 - seg(f_, 58, 62))))
    still = lambda f_: 1.3 * seg(f_, 62, 70)
    for tag, sgn in (("JJ", -1), ("Mikey", 1)):
        ch = C[tag]["ch"]
        act(ch, f, keys=[(1, "run"), (14, "base", 8, "ao")], path=[(1, tuple(d * (0.7 * sgn)), 1, "lin"), (2, (0, 0, 0), 18, "out")],
            walk=[(1, 18, 2.6, 26, "run")], off=tug, extra=lean(sgn), tremble=1.2 if f > 66 else 0.0,
            moods=[(1, "angry"), (64, "shock")], talk=[(24, 32), (40, 48)] if tag == "JJ" else [(28, 36), (44, 52)],
            look=None if f < 62 else [(0, (0, 0)), (62, (0.0, -0.45)), (80, (0.1, -0.4))], head=[(1, (0, 0, 0)), (68, (0, 8, 0), 8)])
    k = 1 + 1.8 * seg(f, 62, 96) + 0.25 * seg(f, 62, 70) * wv(t, 6.0)
    for o in G["pg"]:
        vis(o, 0.7 + 0.5 * seg(f, 62, 96)); r0 = base_rot(o); o.rotation_euler = (r0.x, r0.y, r0.z + 0.8 * t)
    for L_ in G["pl"]: lpow(L_, k)

@AS(15)
def _(G):
    d = (Vector(C["Mikey"]["loc"]) - Vector(C["JJ"]["loc"])); d.z = 0; d.normalize(); G["d"] = d
    G["fl"] = fx_prep("flash"); G["sp"] = fx_prep("sparks"); G["lt"] = [tlight(o) for o in objs("flash_pt")]
    for o in G["fl"] + G["sp"]: vis(o, 0.001)
@AT(15)
def _(f, G):
    camf(f, L, shakes=[(5, 9, 2.2)])
    d = G["d"]
    for tag, sgn in (("JJ", 1), ("Mikey", -1)):
        ch = C[tag]["ch"]
        act(ch, f, keys=[(1, "both_fwd"), (5, "base", 5, "snap")], path=[(1, tuple(d * (0.3 * sgn)), 1, "lin"), (5, (0, 0, 0), 6, "back")],
            yaw=[(1, (0, 22, 0), 1, "lin"), (5, (0, 0, 0), 6, "back")], moods=[(1, "angry"), (5, "shock")], auto_look=False)
    k = popf(f, 5, 2, 3, 10)
    for o in G["fl"]: vis(o, 0.001 + k)
    for o in G["sp"]:
        vis(o, 0.001 + (0.3 + 1.4 * cl((f - 5) / 14.0)) * (1 - 0.6 * seg(f, 18, 36)) * (1 if f >= 5 else 0))
        r0 = base_rot(o); o.rotation_euler = (r0.x, r0.y, r0.z + 0.05 * (f - 5))
    for L_ in G["lt"]: lpow(L_, 0.001 + 3 * k)

@AS(16)
def _(G):
    G["du"] = fx_prep("dust")
    life_motes(14, (1.0, 3.5), 16, "fff4dc", (0.006, 0.012), 0.6)
@AT(16)
def _(f, G):
    camf(f, L, push=0.5)
    lyb = lambda ch: (pose(ch, "sit_floor"), rot(ch, "Chest", "Y", -40), headrot(ch, nod=-12))
    act(JJ, f, keys=[(1, lyb), (46, "base", 32, "sm")], blinks=[30, 33, 70], moods=[(1, "closed"), (26, "blank")], breath=1.8,
        head=[(1, (0, 0, 0)), (62, (-10, 0, 0), 14), (80, (8, 0, 0), 12)])
    tw = lambda ch, f_: rot(ch, "R_Arm", "Y", 14 * math.sin(math.pi * seg(f_, 70, 78)))
    act(MK, f, extra=tw, breath=1.6)
    for o in G["du"]:
        b = base_loc(o); o.location = b + Vector((0.05 * wv(f / FPS, 0.2), 0, -0.3 * seg(f, 1, 96)))
        r0 = base_rot(o); o.rotation_euler = (r0.x, r0.y, r0.z + 0.004 * f); vis(o, 1 - 0.35 * seg(f, 40, 96))

@AT(17)
def _(f, G):
    camf(f, L, push=0.25)
    hands = lambda ch, f_: (rot(ch, "R_Arm", "X", -8 * math.sin(2 * math.pi * 0.7 * (f_ - 10) / FPS) * seg(f_, 10, 14) * (1 - seg(f_, 44, 50))),
                            rot(ch, "L_Arm", "X", 8 * math.sin(2 * math.pi * 0.7 * (f_ - 10) / FPS + 1) * seg(f_, 10, 14) * (1 - seg(f_, 44, 50))))
    act(JJ, f, moods=[(1, "neutral"), (52, "shock")], look=[(0, (0.0, -0.05)), (12, (0.0, -0.5)), (30, (0.25, -0.45)), (40, (-0.2, -0.5)), (50, (0.0, 0.15)), (74, (0.15, 0.1))],
        blinks=[8, 46, 84], talk=[(60, 70)], extra=hands, head_amp=0.6)

@AT(18)
def _(f, G):
    camf(f, L, push=0.25)
    feel = lambda ch, f_: (rot(ch, "R_Arm", "Y", 10 * math.sin(2 * math.pi * 1.1 * (f_ - 24) / FPS) * seg(f_, 24, 28) * (1 - seg(f_, 58, 62))),
                           rot(ch, "L_Arm", "Y", -10 * math.sin(2 * math.pi * 1.1 * (f_ - 24) / FPS) * seg(f_, 24, 28) * (1 - seg(f_, 58, 62))))
    act(MK, f, moods=[(1, "blank"), (12, "shock")], look=[(0, (0.0, 0.0)), (18, (0.0, -0.45)), (40, (0.3, -0.3)), (52, (-0.3, -0.35)), (62, (0.0, 0.2))],
        blinks=[6, 48, 86], talk=[(64, 76)], extra=feel, head_amp=0.6, head=[(1, (0, 0, 0)), (12, (0, -6, 0), 4, "snap"), (20, (0, 0, 0), 8)])

@AT(19)
def _(f, G):
    camf(f, L, live=0.25)
    for ch in (JJ, MK):
        act(ch, f, keys=[(1, "stand"), (15, "base", 5, "snap")], moods=[(1, "blank"), (15, "scream")], blinks=[8], tremble=1.6 if f > 18 else 0.0,
            look=[(0, (0.0, 0.0))], auto_look=False)

@AS(20)
def _(G):
    hg = ob1("hourglass"); recenter(hg); tob(hg); G["hg"] = hg
    G["fz"] = fx_prep("fizzle")
    for o in G["fz"]: vis(o, 0.001)
    G["hl"] = [tlight(o) for o in objs("hg_glow")]
    G["gr"] = grains(None); G["hgc"] = Vector(hg.location)
    G["d_hg"] = (Vector(hg.location) - cam.location).length
@AT(20)
def _(f, G):
    camf(f, L, push=0.15, rack=(48, 66, G["d_hg"], 18.0) if f >= 40 else None)
    if f < 40: cam.data.dof.focus_distance = G["d_hg"]
    for ch in (JJ, MK):
        act(ch, f, keys=[(1, "stand"), (4, "base", 6, "snap")], moods=[(1, "determined"), (16, "sad"), (44, "shock")],
            look=[(0, (0, 0)), (10, (0.0, -0.3)), (34, (0.3, -0.1)), (46, (0.4, 0.1))])
    k = popf(f, 8, 2, 6, 12)
    for o in G["fz"]:
        vis(o, 0.001 + k); b = base_loc(o); o.location = b + Vector((0, 0, 0.12 * cl((f - 8) / 20.0)))
    hg = G["hg"]; r = base_rot(hg)
    fl = ease((f - 28) / 14.0, "ao") if f >= 28 else 0.0
    hg.rotation_euler = Euler((r.x + math.radians(180) * (1 - fl), r.y, r.z)); hg.location = G["hgc"] + Vector((0, 0, 0.06 * math.sin(math.pi * cl((f - 28) / 14.0))))
    for L_ in G["hl"]: lpow(L_, 0.25 + 2.2 * seg(f, 38, 46))
    grains_step(G["gr"], f, G["hgc"] - Vector((0, 0, 0.18)), f >= 42)

# =================================== ACT 2 (shots 21-43) ===================================
@AS(21)
def _(G):
    life_sway(["reeds"], 3.5, 0.45); day_life(3, 3, 21); life_rings([(-8.9, -9.6), (-10.6, -6.2)], 36)
@AT(21)
def _(f, G):
    camf(f, L, orbit=6.0)
    dm = fdir(C["Mikey"]["put"][2]); dj = fdir(C["JJ"]["put"][2])
    act(MK, f, keys=[(1, "walk"), (30, "base", 10, "ao")], path=[(1, tuple(-dm * 1.0), 1, "lin"), (2, (0, 0, 0), 30, "out")],
        walk=[(1, 32, 1.5, 16, "waddle")], moods=[(1, "angry"), (66, "happy")], talk=[(40, 48)], head=[(1, (0, 0, 0)), (64, (-20, 0, 0), 10)])
    act(JJ, f, keys=[(1, "walk"), (40, "base", 6, "snap"), (58, "stand", 16, "sm")], path=[(1, tuple(-dj * 1.4), 1, "lin"), (2, (0, 0, 0), 38, "lin")],
        yaw=[(1, (0, -22, 0), 1, "lin"), (40, (0, 0, 0), 6, "snap"), (58, (0, -22, 0), 16, "sm")], walk=[(1, 40, 1.9, 30, "walk")],
        moods=[(1, "happy"), (40, "shock"), (60, "neutral"), (70, "happy")], talk=[(42, 50)], head=[(1, (0, 0, 0)), (66, (20, 0, 0), 10)])

@AT(22)
def _(f, G):
    camf(f, L, push=0.3)
    act(JJ, f, keys=[(1, "bow_low"), (6, "base", 22, "sm")], tremble=1.4 if f > 20 else 0.4, cross=lambda f_: 0.55 * seg(f_, 30, 36),
        moods=[(1, "determined", "neutral"), (14, "strain", "strain")], talk=[(30, 46)], auto_look=False, look=[(0, (0, 0))])

@AS(23)
def _(G):
    a = ob1("arrow"); recenter(a); tob(a); G["a"] = a; G["ap"] = Vector(a.location); G["ar"] = Euler(a.rotation_euler)
@AT(23)
def _(f, G):
    camf(f, L, live=0.25)
    act(JJ, f, blinks=[26], look=[(0, (0.0, -0.35))], auto_look=False, head=[(1, (0, 0, 0)), (12, (0, 5, 0), 6)])
    a = G["a"]; ap = G["ap"]; ar = G["ar"]
    if f < 4: z = 0.85
    else:
        g = (f - 4) / FPS; z = max(0.0, 0.85 - 4.9 * g * g)
        if z <= 0.0:
            fl = (f - 4) - math.sqrt(0.85 / 4.9) * FPS; z = 0.05 * abs(math.sin(math.pi * cl(fl / 4.0))) * (1 if fl < 4 else 0)
    tip = cl((f - 4) / 8.0)
    a.location = ap + Vector((0, 0, z)); a.rotation_euler = Euler((ar.x, ar.y + math.radians(-70 * (1 - tip)), ar.z))

@AS(24)
def _(G):
    life_rings([lambda f: C["JJ"]["loc"]], 26, 0.6, 0.05); day_life(2, 2, 24)
@AT(24)
def _(f, G):
    camf(f, L, follow=lambda f_: eyep("JJ", f_, [(1, (-0.35, -0.35, 0.12), 1, "lin"), (2, (0, 0, 0), 16, "out")]), follow_k=0.6)
    act(JJ, f, path=[(1, (-0.35, -0.35, 0.12), 1, "lin"), (2, (0, 0, 0), 16, "out")], walk=[(1, 16, 1.4, 14, "walk")],
        yaw=[(1, (0, 34, 0), 1, "lin"), (14, (0, 0, 0), 20, "sm")], moods=[(1, "happy", "happy"), (16, "closed", "happy")], talk=[(22, 40)],
        off=lambda f_: (0, 0, 0.02 * wv((f_ - 1) / FPS, 0.6) * seg(f_, 30, 36)))

@AS(25)
def _(G):
    ph = ob1("padhat"); recenter(ph); tob(ph); G["ph"] = ph; G["phd"] = Vector(ph.location) - head_c(JJ)
    life_rings([lambda f: C["JJ"]["loc"]], 14, 0.4, 0.06)
    sp = splash((C["JJ"]["loc"].x, C["JJ"]["loc"].y, WATER_Z), 26, 0.4, 0.9, seed=25); G["sp"] = [recenter(sp, "bottom")]; tob(sp); vis(sp, 0.001)
@AT(25)
def _(f, G):
    camf(f, L, live=0.25)
    act(JJ, f, path=[(1, (0, 0, -1.35), 1, "lin"), (12, (0, 0, 0), 9, "back")], blinks=[34], look=[(0, (0, 0))], auto_look=False, moods=[(1, "blank")])
    for o in G["sp"]: vis(o, 0.001 + popf(f, 13, 3, 4, 10))
    bpy.context.view_layer.update(); G["ph"].location = head_c(JJ) + G["phd"]

@AT(26)
def _(f, G):
    camf(f, L, live=0.3)
    lau = lambda ch, f_: (rot(ch, "Chest", "Y", -6 * abs(math.sin(2 * math.pi * 3 * (f_ - 12) / FPS)) * seg(f_, 12, 15)),
                          rot(ch, "R_Arm", "Y", 8 * math.sin(2 * math.pi * 3 * (f_ - 12) / FPS) * seg(f_, 12, 15)),
                          rot(ch, "L_Arm", "Y", -8 * math.sin(2 * math.pi * 3 * (f_ - 12) / FPS) * seg(f_, 12, 15)))
    act(MK, f, moods=[(1, "happy"), (12, "laugh")], head=[(1, (0, 0, 0)), (8, (0, 9, 0), 3, "snap"), (12, (0, -4, 0), 6)], extra=lau, talk=[(14, 46)],
        rotf=lambda f_: (0, 0, 5 * math.sin(2 * math.pi * 1.5 * (f_ - 12) / FPS) * seg(f_, 12, 16)))

@AS(27)
def _(G):
    G["sn"] = fx_prep("snap")
    for o in G["sn"]: vis(o, 0.001)
@AT(27)
def _(f, G):
    camf(f, L, push=0.3, shakes=[(34, 6, 1.2)])
    shk = lambda ch, f_: (rot(ch, "R_Arm", "X", -12 * math.sin(2 * math.pi * 4 * (f_ - 40) / FPS) * seg(f_, 40, 43) * (1 - seg(f_, 54, 58))),
                          rot(ch, "L_Arm", "X", 12 * math.sin(2 * math.pi * 4 * (f_ - 40) / FPS) * seg(f_, 40, 43) * (1 - seg(f_, 54, 58))))
    act(JJ, f, keys=[(1, "bow_draw"), (34, "base", 4, "snap")], extra=shk, moods=[(1, "strain", "strain"), (34, "scared"), (56, "sad")],
        talk=[(36, 50)], head=[(1, (0, 0, 0)), (58, (0, 10, 0), 8), (74, (0, 0, 0), 8)])
    act(MK, f, keys=[(1, "base"), (8, "touch", 14, "sm"), (34, "base", 6, "back")], moods=[(1, "neutral"), (12, "happy"), (36, "shock"), (56, "soft")], talk=[(10, 20)])
    for o in G["sn"]: vis(o, 0.001 + popf(f, 34, 2, 3, 8))

@AS(28)
def _(G):
    life_rings([lambda f: C["Mikey"]["loc"]], 16, 0.7, 0.06)
@AT(28)
def _(f, G):
    camf(f, L, orbit=8.0)
    act(MK, f, keys=[(1, "float_back"), (24, "base", 6, "ao")], walk=[(26, 72, 3.0, 26, "flail")], moods=[(1, "happy"), (24, "strain")],
        talk=[(4, 12), (30, 44), (50, 64)], rotf=lambda f_: (0, 0, 14 * math.sin(2 * math.pi * 1.2 * (f_ - 26) / FPS) * seg(f_, 26, 32)),
        off=lambda f_: (0, 0, 0.02 * wv((f_ - 1) / FPS, 0.6)))

@AS(29)
def _(G):
    nobow(JJ, "L", 50); G["a"] = tob(arrow((0, 0, 0))); G["p0"] = (hand(JJ, "R") + hand(JJ, "L")) / 2
    fo = ob1("fish"); recenter(fo); tob(fo); G["fish"] = fo; G["apex"] = Vector(fo.location); G["fr"] = Euler(fo.rotation_euler)
    sp = ob1("splash"); recenter(sp, "bottom"); tob(sp); G["sp"] = sp; vis(sp, 0.001)
    for o in objs("arrow"):
        if o != G["a"]: o.scale = (0.001,) * 3
    day_life(2, 2, 29)
@AT(29)
def _(f, G):
    ap = G["apex"]
    camf(f, L, follow=lambda f_: eyep("JJ").lerp(ap, 0.65 * seg(f_, 20, 40)), follow_k=1.0)
    rel = lambda ch: (pose(ch, "bow_up"), armR(ch, -40, 20, 0.3))
    act(JJ, f, keys=[(1, "bow_low"), (4, "base", 14, "sm"), (22, rel, 3, "snap"), (30, "base", 12, "sm")], moods=[(1, "closed", "strain"), (40, "shock"), (52, "closed", "strain")],
        talk=[(10, 20)])
    fo = G["fish"]; w0 = Vector((ap.x - 0.1, ap.y, WATER_Z))
    if f < 18: fo.location = w0 - Vector((0, 0, 0.4)); fo.rotation_euler = G["fr"]
    elif f <= 40:
        x = (f - 18) / 22.0; fo.location = w0.lerp(ap, x) + Vector((0, 0, 0.35 * math.sin(math.pi * x) * 0)); fo.location.z = lerp(w0.z, ap.z, 1 - (1 - x) ** 2)
        fo.rotation_euler = Euler((G["fr"].x, G["fr"].y + 0.6 * (1 - x), G["fr"].z + 0.3 * math.sin(f)))
    else:
        g = (f - 40) / FPS; fo.location = ap + Vector((-0.2 * g, -2.4 * g, 1.2 * g - 4.9 * g * g)); fo.rotation_euler = Euler((G["fr"].x + 9 * g, G["fr"].y + 6 * g, G["fr"].z))
    vis(G["sp"], 0.001 + popf(f, 18, 3, 4, 12))
    a = G["a"]; pb = hand(JJ, "L") if f < 22 else None
    if f < 22: hr = hand(JJ, "R"); arrow_at(a, (hr + pb) / 2, pb - hr)
    else:
        p0 = Vector(G["p0"]); x = (f - 22) / 18.0; d = ap - p0
        if x <= 1: arrow_at(a, p0 + d * x, d)
        else: g = (f - 40) / FPS; arrow_at(a, ap + d.normalized() * 3.0 * g + Vector((0, 0, -4.9 * g * g)), d + Vector((0, 0, -2 * g)))

@AS(30)
def _(G):
    fo = ob1("fish"); recenter(fo); tob(fo); G["fish"] = fo; G["fl"] = Vector(fo.location); G["fr"] = Euler(fo.rotation_euler)
@AT(30)
def _(f, G):
    camf(f, L, live=0.25)
    act(MK, f, moods=[(1, "neutral"), (6, "shock"), (16, "blank")], look=[(0, (0, 0)), (7, (0.0, -0.55))], auto_look=False, blinks=[24, 40],
        off=lambda f_: (0, 0, -0.03 * math.exp(-max(0, f_ - 5) / 4.0) * (1 if f_ >= 5 else 0)))
    fo = G["fish"]; b = G["fl"]; r = G["fr"]
    if f < 5: fo.location = b + Vector((0, 0, 0.8 * (1 - (f - 1) / 4.0) ** 1.5))
    else:
        k = math.exp(-(f - 5) / 14.0); fo.location = b + Vector((0, 0, 0.05 * k * abs(math.sin((f - 5) * 0.8))))
        fo.rotation_euler = Euler((r.x + math.radians(28) * k * math.sin((f - 5) * 0.8), r.y, r.z + math.radians(8) * k * math.sin((f - 5) * 0.5)))
    if f in (28, 29, 30):
        fo.scale = (1, 1, 0.6) if f == 29 else (1, 1, 1)

@AS(31)
def _(G):
    # restaged (fix round 2): a clean side view in the deep water north of the dock post, the torpedo run ends head-first
    # on the island's east face (x = -11.71) at f52
    c = C["Mikey"]; old = Vector(c["loc"]); new = Vector((-9.2, -6.2, old.z))
    c["loc"] = new; c["eye"] = Vector(c["eye"]) + (new - old); c["head"] = Vector(c["head"]) + (new - old)
    x, y, fc, pt, rl = c["put"]; c["put"] = (new.x, new.y, -90.0, pt, rl)
    d = fdir(-90.0); G["dir"] = d
    G["path"] = [(1, (1.2, 0, 0), 1, "lin"), (2, (0, 0, 0), 38, "lin"), (40, (-0.8, 0, 0), 12, "in"), (52, (-0.4, 0, 0.1), 10, "out")]
    shot_cam((-9.9, -3.25, -0.85), (-10.4, -6.2, -1.0), 28, 5.6); capture_cam()
    ul = bpy.data.objects.get("uwlight")
    if ul: ul.location = (cam.location.x, cam.location.y - 1.5, WATER_Z - 0.05)
    uw_life((-10.4, -6.2), warm=False)
    old_b = ob1("bubbles")
    if old_b: old_b.scale = (0.001,) * 3
    life_bubbles(lambda f: eyep("Mikey", f, G["path"]), 18, 31, 2, (0.02, 0.05), 0.08, 0.5)
    hit = Vector((-11.65, -6.2, Vector(c["eye"]).z)); G["hit"] = hit
    db = scatter("debris", hit, 26, 0.35, 0.05, ["6b4a2a", "5a3a1e", "7a5a30", "3a8a2a"], seed=31); recenter(db); tob(db); vis(db, 0.001); G["db"] = db
@AT(31)
def _(f, G):
    camf(f, L, follow=lambda f_: eyep("Mikey", f_, G["path"]) - G["dir"] * 0.6, follow_k=0.75, world=tuple(G["dir"] * 0.9), keep_pivot=False, shakes=[(52, 8, 2.0)])
    act(MK, f, keys=[(1, "flail"), (10, "base", 6, "ao")], path=G["path"], yaw=[(1, (0, -80, 0), 1, "lin"), (8, (0, 0, 0), 8, "ao")],
        walk=[(1, 12, 1.5, 30, "flail")], moods=[(1, "scared"), (12, "determined"), (34, "shock"), (56, "closed")],
        rotf=lambda f_: (0, 0, 8 * math.sin(2 * math.pi * 2 * (f_ - 56) / FPS) * seg(f_, 56, 60) * (1 - seg(f_, 66, 72))))
    db = G["db"]; k = popf(f, 52, 2, 6, 14); vis(db, 0.001 + k * (0.6 + 0.8 * cl((f - 52) / 12.0)))

@AS(32)
def _(G):
    rs = random.Random(32); G["drops"] = []
    for i in range(5):
        o = cube_("drop%d" % i, 0.025, M("cfe8ff", 0.4, 0.7)); o["p"] = (-8.6 + rs.uniform(-0.3, 0.3), -8.5 + rs.uniform(-0.4, -0.1)); o["t0"] = rs.randint(0, 30)
        G["drops"].append(o)
    life_rings([(-8.6, -8.85), (-8.3, -8.9)], 22, 0.15, 0.03); day_life(2, 2, 32)
@AT(32)
def _(f, G):
    camf(f, L, push=-0.6)
    rub = lambda ch, f_: rot(ch, "R_Arm", "X", 8 * math.sin(2 * math.pi * 1.2 * (f_ - 1) / FPS) * (1 - seg(f_, 50, 60)) + 6 * math.sin(2 * math.pi * 1.2 * (f_ - 1) / FPS) * seg(f_, 80, 90))
    act(MK, f, extra=rub, moods=[(1, "sad"), (60, "strain"), (70, "sad")], breath=1.6, head=[(1, (0, 0, 0)), (40, (0, 0, 10), 14), (80, (0, 0, -4), 14)])
    stretch = lambda ch: (pose(ch, "lie"), armR(ch, 160, 10, 0.1), armL(ch, 160, 10, 0.1))
    act(JJ, f, keys=[(1, "base"), (8, stretch, 14, "ao"), (30, "base", 18, "sm")], moods=[(1, "sleepy", "yawn"), (34, "closed", "sleepy")],
        talk=[(64, 72), (92, 100)], breath=2.2, auto_look=f < 34)
    for o in G["drops"]:
        a = (f + o["t0"]) % 24; g = a / FPS; z = 0.05 - 4.9 * g * g
        o.location = (o["p"][0], o["p"][1], max(WATER_Z, z)); o.scale = (1, 1, 1.6) if z > WATER_Z else (0.001,) * 3

@AS(33)
def _(G):
    t = rebuild_totem(2, 1, True); G["t"] = t; G["crk"] = crack_pieces(t, CRACK2)
    G["ps"] = pip_sock(PIP_EMIT); G["gl"] = [tlight(o) for o in objs("tot2_glow")]
    life_motes(10, (0.4, 1.5), 33, "fff4dc", (0.004, 0.008), 0.6)
@AT(33)
def _(f, G):
    camf(f, L, push=0.12)
    t = G["t"]; r = base_rot(t)
    t.rotation_euler = Euler((r.x, r.y + math.radians(9) * math.exp(-f / 6.0) * math.cos(f * 0.5), r.z))
    for i, o in enumerate(G["crk"]): o.scale = (1, 1, max(0.001, cl((f - (26 + 2 * i)) / 2.0)))
    fl = 0.55 + 0.45 * (1 if (int(f * 0.9) % 5) in (0, 1, 3) else 0) * (1 if f > 30 else 1) - 0.4 * (f > 30 and f % 7 in (0, 1))
    G["ps"].default_value = PIP_EMIT * max(0.1, fl)
    for L_ in G["gl"]: lpow(L_, max(0.1, fl))

@AS(34)
def _(G):
    life_sway(["reeds"], 3.0, 0.45); life_rings([(-7.0, -9.6), (-10.2, -9.2)], 30)
    G["gl"] = [tlight(o) for o in objs("totem_glow")]
@AT(34)
def _(f, G):
    camf(f, L, push=0.6, t1=56, shakes=[(56, 6, 1.2)])
    z = ZBc()
    act(z, f, keys=[(1, "creep"), (56, "base", 4, "snap")], path=[(1, (1.4, 0.1, 0), 1, "lin"), (2, (0, 0, 0), 52, "lin")], walk=[(1, 54, 1.1, 16, "shuffle")],
        moods=[(1, "soft")], look=[(0, (0.0, -0.4)), (30, (0.3, -0.45)), (56, (0.4, 0.5)), (80, (0.3, 0.45))], head=[(1, (0, 14, 0)), (56, (0, 0, 0), 6, "back")])
    act(JJ, f, breath=2.4, talk=[(20, 34), (62, 76), (92, 104)], auto_look=False, blinks=[])
    for L_ in G["gl"]: lpow(L_, 1.0 + 1.5 * seg(f, 58, 70))

@AS(35)
def _(G):
    G["pg"] = fx_prep("pglow"); G["pl"] = [tlight(o) for o in objs("pglow_pt")] + [tlight(o) for o in objs("totem_glow")]
    day_life(2, 3, 35)
@AT(35)
def _(f, G):
    camf(f, L, orbit=6.0)
    t = (f - 1) / FPS
    act(VLc(), f, path=[(1, (0, 0, 0)), (10, (0.08, 0, 0), 60, "sm")], head=[(1, (0, 0, 0)), (30, (0, 0, 12), 8, "ao")], moods=[(1, "neutral"), (30, "soft")], talk=[(30, 40)])
    act(ZBc(), f, path=[(1, (0, 0, 0)), (10, (-0.08, 0, 0), 60, "sm")], talk=[(50, 68)], dart_amp=0.3)
    for o in G["pg"]:
        r0 = base_rot(o); o.rotation_euler = (r0.x, r0.y, r0.z + 0.6 * t); vis(o, 1 + 0.1 * wv(t, 1.3))
    for L_ in G["pl"]: lpow(L_, 1 + 0.25 * wv(t, 1.3))

@AS(36)
def _(G):
    hg = ob1("hourglass"); G["g"] = cube_("lastgrain", 0.01, M("e8c070", 0.3)); G["hgl"] = Vector(hg.location)
@AT(36)
def _(f, G):
    camf(f, L, push=0.3)
    hnd = lambda ch, f_: (rot(ch, "R_Arm", "X", -6 * math.sin(2 * math.pi * 0.6 * f_ / FPS)), rot(ch, "L_Arm", "X", 6 * math.sin(2 * math.pi * 0.6 * f_ / FPS + 1)))
    act(ZBc(), f, moods=[(1, "sad"), (20, "shock")], tremble=1.4, extra=hnd, look=[(0, (0.0, -0.4)), (40, (0.2, -0.45)), (60, (-0.1, -0.4))])
    act(VLc(), f, walk=[(1, 84, 0.6, 5, "shuffle")], dart_amp=0.2)
    g = G["g"]; x = cl((f - 4) / 10.0); hg = G["hgl"]
    g.location = hg + Vector((0, 0, 0.18 - 0.14 * x * x)); s = 1.0 if f < 15 else 0.001; g.scale = (s, s, s)

@AS(37)
def _(G):
    sc_ = ob1("scrap"); recenter(sc_); tob(sc_); G["sc"] = sc_; vis(sc_, 0.001)
    G["dv"] = fdir(C["VL"]["put"][2]); G["dz"] = fdir(C["ZB"]["put"][2])
    life_leaves(4, seed=37)
@AT(37)
def _(f, G):
    camf(f, L, push=-0.8, crane=0.4)
    act(VLc(), f, path=[(1, (0, 0, 0)), (2, tuple(G["dv"] * 2.6), 82, "lin")], walk=[(1, 84, 1.2, 14, "shuffle")], talk=[(10, 30), (50, 70)], dart_amp=0.2)
    dz = G["dz"]
    act(ZBc(), f, keys=[(1, "base"), (44, ("reach_back", {"nod": 10}), 4, "snap"), (60, ("stand", {"nod": 22}), 20, "sm")],
        path=[(1, (0, 0, 0)), (20, tuple(dz * 0.5), 22, "sm"), (44, tuple(dz * 0.32), 4, "snap")], walk=[(20, 42, 1.2, 14, "walk")],
        moods=[(1, "sad"), (46, "shock"), (60, "sad")])
    vis(G["sc"], 0.001 + (1.0 if f >= 46 else 0.0) * back(cl((f - 46) / 3.0)))

@AT(38)
def _(f, G):
    camf(f, L, push=0.08, live=0.4)
    act(ZBc(), f, look=[(0, (0.0, -0.45)), (22, (0.6, 0.1)), (44, (0.5, 0.15))], blinks=[40], moods=[(1, "soft"), (30, "sad")], head_amp=0.15, sway=0.2, breath=0.5)

@AS(39)
def _(G):
    G["lp"] = fx_prep("leafpile")
    for tag in ("ZB", "JJ", "Mikey"): G[tag] = fdir(C[tag]["put"][2])
@AT(39)
def _(f, G):
    camf(f, L, world=(0, 4.2, 0), ease_k="lin", keep_pivot=False)
    for tag, dist, hz, amp, kind in (("ZB", 4.6, 2.7, 32, "run"), ("JJ", 4.6, 2.9, 34, "run"), ("Mikey", 3.7, 2.2, 22, "waddle")):
        act(CH[tag], f, path=[(1, (0, 0, 0)), (2, tuple(G[tag] * dist), 70, "lin")], walk=[(1, 72, hz, amp, kind)])
    for o in G["lp"]:
        b = base_loc(o); o.location = b + Vector((0.2 * wv(f / FPS, 0.5), 2.2 * (f - 1) / 71.0, -0.6 * (f - 1) / 71.0)); r0 = base_rot(o); o.rotation_euler = (r0.x, r0.y, r0.z + 0.01 * f)

@AS(40)
def _(G):
    life_leaves(5, seed=40)
@AT(40)
def _(f, G):
    camf(f, L, world=(0, 2.0, 0), world0=(0, -2.0, 0), ease_k="lin", keep_pivot=False)
    act(JJ, f, path=[(1, (0, -3.0, 0), 1, "lin"), (2, (0, 1.5, 0), 70, "lin")], walk=[(1, 72, 2.9, 34, "run")], moods=[(1, "happy", "laugh")], talk=[(20, 34)])
    act(MK, f, path=[(1, (0, -1.0, 0), 1, "lin"), (2, (0, 0.8, 0), 70, "lin")], walk=[(1, 72, 2.2, 20, "waddle")], moods=[(1, "strain")], talk=[(40, 56)])

@AS(41)
def _(G):
    G["d"] = fdir(C["JJ"]["put"][2]); d = G["d"]
    G["path"] = [(1, tuple(-d * 1.8), 1, "lin"), (2, tuple(d * 1.6), 58, "lin")]
    life_sway(["fern"], 6, 0.7); life_leaves(4, seed=41)
@AT(41)
def _(f, G):
    camf(f, L, follow=lambda f_: eyep("JJ", f_, G["path"]), follow_k=0.7)
    act(JJ, f, path=G["path"], walk=[(1, 60, 2.9, 34, "run")], head=[(1, (55, 0, 0), 1, "lin"), (18, (0, 0, 0), 6, "snap"), (34, (55, 0, 0), 8, "sm")],
        moods=[(1, "happy"), (20, "neutral"), (36, "happy")], talk=[(20, 26)])
    gn = lambda ch, f_: rot(ch, "head", "Y", 6 * math.sin(2 * math.pi * 3 * f_ / FPS))
    act(VLc(), f, extra=gn, talk=[(6, 24), (36, 56)], walk=[(1, 60, 0.8, 6, "shuffle")], dart_amp=0.2)

@AS(42)
def _(G):
    G["fl"] = fx_prep("flash"); G["lp"] = fx_prep("leafpile"); G["lt"] = [tlight(o) for o in objs("flash_pt")]
    for o in G["fl"] + G["lp"]: vis(o, 0.001)
    G["pj"] = [(1, (-2.4, -0.7, 0), 1, "lin"), (2, (0, 0, 0), 46, "sm")]; G["pm"] = [(1, (-2.4, 0.7, 0), 1, "lin"), (2, (0, 0, 0), 46, "sm")]
    life_sway(["fern"], 6, 0.7)
@AT(42)
def _(f, G):
    mid = lambda f_: (eyep("JJ", f_, G["pj"]) + eyep("Mikey", f_, G["pm"])) / 2
    camf(f, L, follow=mid, follow_k=0.6, shakes=[(48, 8, 2.2)])
    for tag, P_, yw, pt in (("JJ", G["pj"], 30, 28), ("Mikey", G["pm"], -160, 20)):
        act(CH[tag], f, keys=[(1, "run"), (6, "point", 6, "ao"), (36, "run", 6, "sm"), (48, "base", 4, "snap")], path=P_,
            yaw=[(1, (yw, pt, 0), 1, "lin"), (40, (yw * 0.5, pt, 0), 8, "sm"), (48, (0, 0, 0), 4, "snap")], walk=[(1, 46, 2.7, 26, "run")],
            moods=[(1, "angry"), (48, "scream")], talk=[(10, 22), (26, 36)] if tag == "Mikey" else [(14, 24), (28, 38)])
    k = popf(f, 48, 2, 2, 6)
    for o in G["fl"]: vis(o, 0.001 + k)
    for L_ in G["lt"]: lpow(L_, 0.001 + 2.5 * k)
    for o in G["lp"]:
        e = cl((f - 48) / 10.0); vis(o, 0.001 + (0.3 + 1.1 * e if f >= 48 else 0)); b = base_loc(o); o.location = b + Vector((0, 0, -0.5 * seg(f, 58, 84)))

@AS(43)
def _(G):
    G["dz"] = fdir(C["ZB"]["put"][2]); G["lp"] = fx_prep("leafpile"); tlight(sun)
@AT(43)
def _(f, G):
    camf(f, L, crane=1.2, push=-0.6)
    act(ZBc(), f, path=[(1, (0, 0, 0)), (2, tuple(G["dz"] * 4.2), 60, "lin")], walk=[(1, 62, 2.6, 30, "run")])
    for ch in (JJ, MK): act(ch, f, breath=2.0, moods=[(1, "sad")], head=[(1, (0, 0, 0)), (30, (10, 0, 0), 20), (70, (-6, 0, 0), 20)])
    lpow(sun, lerp(3.2, 1.0, seg(f, 10, 64)))

# =================================== ACT 3 (shots 44-58) ===================================
@AS(44)
def _(G):
    life_sway(["fern"], 3, 0.4); life_motes(10, (2.0, 6.0), 44, "e8f0ff", (0.008, 0.014), 0.5); life_leaves(3, seed=44)
@AT(44)
def _(f, G):
    camf(f, L, push=0.4)
    act(JJ, f, breath=2.3, head=[(1, (0, 0, 0)), (40, (0, -8, 0), 3, "snap"), (44, (0, 0, 0), 8)], moods=[(1, "sad")])
    fid = lambda ch, f_: rot(ch, "R_Arm", "Y", 10 * math.sin(math.pi * seg(f_, 70, 84)))
    act(MK, f, breath=2.3, extra=fid, moods=[(1, "sad")])

@AT(45)
def _(f, G):
    camf(f, L, push=0.3)
    out = lambda ch: (pose(ch, "both_fwd"), legs(ch, 90, 90, 1.5, 1.5))
    act(JJ, f, keys=[(1, "base"), (46, out, 20, "sm")], yaw=[(1, (0, 0, 0)), (44, (14, 0, 0), 20, "sm")], moods=[(1, "sad")],
        look=[(0, (0.0, -0.45)), (20, (0.15, -0.5)), (46, (0.25, 0.0)), (64, (0.4, 0.1))], talk=[(72, 80)], head=[(1, (0, 12, 0)), (46, (0, 0, 0), 14)])

@AT(46)
def _(f, G):
    camf(f, L, push=0.2)
    shrug = lambda ch, f_: (rot(ch, "Chest", "Y", 5 * math.sin(math.pi * seg(f_, 50, 64))), rot(ch, "R_Arm", "X", -6 * math.sin(math.pi * seg(f_, 50, 64))), rot(ch, "L_Arm", "X", 6 * math.sin(math.pi * seg(f_, 50, 64))))
    act(MK, f, moods=[(1, "sad"), (34, "soft"), (56, "strain"), (66, "soft")], look=[(0, (0.0, -0.5)), (30, (0.1, -0.4)), (68, (0.0, 0.4)), (90, (0.05, 0.35))],
        extra=shrug, talk=[(84, 94)], head_amp=0.5)

@AS(47)
def _(G):
    life_motes(8, (2.0, 5.0), 47, "e8f0ff", (0.008, 0.014), 0.5)
@AT(47)
def _(f, G):
    camf(f, L, orbit=6.0)
    reach0 = lambda ch: (pose(ch, "touch"), armR(ch, -60, 0, 0.0))
    act(MK, f, keys=[(1, reach0), (8, "base", 26, "sm")], moods=[(1, "soft"), (84, "happy")])
    draw0 = lambda ch: (pose(ch, "bow_low"), legs(ch, 90, 90, 1.5, 1.5))
    act(JJ, f, keys=[(1, draw0), (40, "base", 30, "sm")], moods=[(1, "neutral", "neutral"), (40, "determined", "neutral"), (84, "happy", "neutral")])

@AS(48)
def _(G):
    G["pg"] = fx_prep("pglow"); G["pl"] = [tlight(o) for o in objs("pglow_pt")]; tlight(sun)
    for o in G["pg"]: vis(o, 0.001)
    life_leaves(4, seed=48)
@AT(48)
def _(f, G):
    camf(f, L, push=0.5, t1=60, whip=(64, 6, (-70, 0)))
    crouch = lambda ch: (pose(ch, "stand"), legs(ch, 45, 45, 1.3, 1.3), rot(ch, "Chest", "Y", 18))
    for tag, ht in (("JJ", 20), ("Mikey", 15)):
        act(CH[tag], f, keys=[(1, crouch), (26, "base", 8, "ao")], path=[(1, (0, 0, -0.2), 1, "lin"), (26, (0, 0, 0.28), 6, "out"), (32, (0, 0, 0), 5, "in")],
            head=[(1, (ht, 0, 0), 1, "lin"), (16, (0, 0, 0), 8, "ao")], look=[(0, (0, 0)), (10, (-0.4, 0.1)), (40, (-0.2, 0.05))],
            moods=[(1, "sad"), (10, "shock")], talk=[(38, 50)] if tag == "JJ" else None)
    k = popf(f, 6, 3, 6, 14)
    for o in G["pg"]: vis(o, 0.001 + k)
    for L_ in G["pl"]: lpow(L_, 0.001 + 1.5 * k)
    lpow(sun, lerp(0.25, 1.0, seg(f, 8, 26)))

@AS(49)
def _(G):
    t = [o for o in objs("totem") if o.parent is not None]
    for o in t: o.scale = (1.6, 1.6, 1.6)
    yaw = fac(tuple(C["Mikey"]["loc"][:2]), (ISLAND_C[0], ISLAND_C[1])) - C["Mikey"]["put"][2]; G["yaw"] = yaw
    d = fdir(C["Mikey"]["put"][2] + yaw); G["path"] = [(1, tuple(-d * 1.0), 1, "lin"), (2, tuple(d * 2.2), 82, "lin")]
    old = ob1("bubbles")
    if old: old.scale = (0.001,) * 3
    life_rings([lambda f: Vector(C["Mikey"]["loc"]) + Vector(vkeys(G["path"], f, 3))], 8, 0.4, 0.05, 30)
    life_birds(3, seed=49, col="1a1418")
@AT(49)
def _(f, G):
    camf(f, L, crane=-1.2, push=1.0)
    act(MK, f, path=G["path"], yaw=[(1, (G["yaw"], 0, 0), 1)], walk=[(1, 84, 2.0, 22, "flail")], moods=[(1, "determined")])
    act(ZBc(), f, look=[(0, (0.3, 0.3)), (20, (-0.3, 0.4)), (50, (0.4, 0.3)), (70, (0.0, 0.4))], head=[(1, (0, 0, 0)), (30, (-15, 0, 0), 12), (60, (10, 0, 0), 12)])

@AS(50)
def _(G):
    G["pg"] = [o for o in fx_prep("pglow") if o.type == "MESH"]; G["pl"] = [tlight(o) for o in objs("pglow") + objs("totem_glow") if o.type == "LIGHT"]
    life_sway(["reeds"], 3, 0.5)
@AT(50)
def _(f, G):
    camf(f, L, orbit=-8.0)
    t = (f - 1) / FPS
    act(ZBc(), f, keys=[(1, "hold_up"), (10, "base", 8, "ao")], moods=[(1, "soft"), (10, "scared")], talk=[(20, 40)])
    strug = lambda ch, f_: (rot(ch, "Chest", "Z", 10 * math.sin(2 * math.pi * 2.0 * (f_ - 16) / FPS) * seg(f_, 16, 20)), rot(ch, "L_Arm", "Y", 15 * math.sin(2 * math.pi * 2.0 * (f_ - 16) / FPS + 1) * seg(f_, 16, 20)))
    act(MK, f, keys=[(1, "run"), (10, "base", 6, "ao")], path=[(1, (0.8, 0, 0), 1, "lin"), (2, (0, 0, 0), 9, "out")], walk=[(1, 10, 2.6, 26, "run")],
        extra=strug, moods=[(1, "determined"), (14, "scared")], talk=[(30, 40), (56, 66)])
    k = 0.3 + 0.9 * seg(f, 12, 40) + 0.12 * wv(t, 4.0)
    for o in G["pg"]:
        vis(o, k)
        if "halo" not in o.name and o.type == "MESH": r0 = base_rot(o); o.rotation_euler = (r0.x, r0.y, r0.z + 0.8 * t)
    for L_ in G["pl"]: lpow(L_, k)

@AS(51)
def _(G):
    life_birds(2, seed=51, col="1a1418"); life_leaves(2, seed=51)
@AT(51)
def _(f, G):
    camf(f, L, push=0.2)
    br = lambda ch, f_: rot(ch, "Chest", "Y", -6 * math.sin(math.pi * seg(f_, 18, 42)))
    act(JJ, f, tremble=0.7, extra=br, blinks=[14, 50], moods=[(1, "determined")], breath=0.6, dart_amp=0.3)

@AT(52)
def _(f, G):
    camf(f, L, push=0.03, live=0.3)
    act(JJ, f, moods=[(1, "neutral"), (12, "determined")], blinks=[30], look=[(0, (0, 0))], auto_look=False, head_amp=0.0, breath=0.3, sway=0.1)

@AS(53)
def _(G):
    t = ob1("totem"); recenter(t); tob(t); G["t"] = t; G["tp"] = Vector(t.location); G["tr"] = Euler(t.rotation_euler)
    a = ob1("arrow"); recenter(a); tob(a); G["a"] = a; G["ap"] = Vector(a.location); G["ar"] = Euler(a.rotation_euler)
    G["fl"] = fx_prep("flash"); G["sp"] = fx_prep("sparks"); G["lt"] = [tlight(o) for o in objs("flash_pt")]
    for o in G["fl"] + G["sp"]: vis(o, 0.001)
    G["h0"] = Vector((-13.3, -7.3, 1.35))
@AT(53)
def _(f, G):
    camf(f, L, whip_in=(8, -70, 0), shakes=[(8, 8, 2.0)])
    act(ZBc(), f, keys=[(1, "hold_fwd"), (8, "base", 4, "snap")], yaw=[(1, (0, 15, 0), 1), (8, (0, 0, 0), 5, "back")], moods=[(1, "scared"), (8, "shock")])
    act(MK, f, keys=[(1, "reach_back"), (8, "base", 4, "snap")], yaw=[(1, (0, 12, 0), 1), (8, (0, 0, 0), 5, "back")], moods=[(1, "scared"), (8, "shock")])
    t = G["t"]; tp = G["tp"]; tr = G["tr"]
    if f < 8: t.location = G["h0"]; t.rotation_euler = Euler((0, 0, tr.z))
    elif f <= 14: x = (f - 8) / 6.0; t.location = G["h0"].lerp(tp, 1 - (1 - x) ** 2); t.rotation_euler = Euler((tr.x * x, tr.y * x, tr.z))
    else:
        g = (f - 14) / FPS; t.location = tp + Vector((0.9 * g, 0.9 * g, 1.2 * g - 4.9 * g * g)); t.rotation_euler = Euler((tr.x + 8 * g, tr.y + 5 * g, tr.z))
        if t.location.z < WATER_Z - 0.2: t.scale = (0.001,) * 3
    a = G["a"]; ap = G["ap"]; d = Vector((1, 0, 0)); d.rotate(G["ar"])
    if f <= 8: x = (f - 1) / 7.0; a.location = ap - d * (3.5 * (1 - x)); a.rotation_euler = G["ar"]
    else: g = (f - 8) / FPS; a.location = ap + d * (-0.8 * g) + Vector((0, 0, 0.5 * g - 4.9 * g * g)); a.rotation_euler = Euler((G["ar"].x + 10 * g, G["ar"].y, G["ar"].z + 6 * g))
    k = popf(f, 8, 2, 2, 8)
    for o in G["fl"]: vis(o, 0.001 + k)
    for o in G["sp"]: vis(o, 0.001 + (0.4 + 1.2 * cl((f - 8) / 12.0)) * (1 - seg(f, 18, 34)) * (1 if f >= 8 else 0))
    for L_ in G["lt"]: lpow(L_, 0.001 + 2.0 * k)

@AS(54)
def _(G):
    uw_life(DEEP, warm=True)
    t = ob1("totem"); recenter(t); tob(t); G["t"] = t
    old = ob1("bubbles")
    if old: old.scale = (0.001,) * 3
    G["path"] = [(1, (0, 0, 0.18), 1, "lin"), (2, (0, 0, -0.28), 58, "sm")]
    life_bubbles(lambda f: eyep("JJ", f, G["path"]) + Vector((0.08, -0.3, -0.12)), 16, 54, 3, (0.025, 0.06), 0.06, 0.6)
@AT(54)
def _(f, G):
    camf(f, L, push=0.35, world=(0, 0, -0.2), keep_pivot=False)
    act(JJ, f, path=G["path"], walk=[(1, 60, 0.5, 34, "flail")], talk=[(8, 30)], moods=[(1, "scared", "shock"), (40, "scared", "scream")],
        rotf=lambda f_: (4 * wv((f_ - 1) / FPS, 0.2), 3 * wv((f_ - 1) / FPS, 0.33), 3 * wv((f_ - 1) / FPS, 0.27, 1)), dart_amp=1.2, look_bias=(0, 0.3))
    t = G["t"]; b = base_loc(t); r = base_rot(t)
    t.location = b + Vector((0.02 * wv(f / FPS, 0.4), 0, -0.45 * (f - 1) / 59.0)); t.rotation_euler = Euler((r.x + 0.02 * f, r.y + 0.6 * wv(f / FPS, 0.3), r.z + 0.015 * f))

@AS(55)
def _(G):
    uw_life((-15.6, -3.9), warm=True)
    for o in objs("totem"):
        if o.parent is not None: o.scale = (1.6, 1.6, 1.6)
    d = fdir(C["Mikey"]["put"][2]) + Vector((0, 0, -0.45)); G["d"] = d
    G["path"] = [(1, tuple(-d * 1.8 + Vector((0, 0, 0.3))), 1, "lin"), (2, (0, 0, 0), 44, "out"), (46, tuple(d * 0.3), 14, "sm")]
    old = ob1("bubbles")
    if old: old.scale = (0.001,) * 3
    life_bubbles(lambda f: eyep("Mikey", f, G["path"]) - d * 0.5, 18, 55, 2, (0.02, 0.05), 0.1, 0.5)
@AT(55)
def _(f, G):
    camf(f, L, follow=lambda f_: eyep("Mikey", f_, G["path"]), follow_k=0.35)
    act(MK, f, path=G["path"], moods=[(1, "determined")], walk=[(1, 60, 1.6, 10, "flail")])
    act(JJ, f, path=[(1, (0, 0, 0)), (2, (0, 0, -0.15), 58, "sm")], walk=[(1, 60, 0.5, 30, "flail")], dart_amp=1.2)

@AS(56)
def _(G):
    uw_life((-15.8, -3.6), warm=True); life_sway(["stems"], 4, 0.3)
@AT(56)
def _(f, G):
    camf(f, L, push=0.3)
    fl = lambda f_: (0, 0, 0.02 * wv((f_ - 1) / FPS, 0.4))
    act(JJ, f, keys=[(1, "stand"), (10, "base", 18, "sm")], head=[(1, (0, 0, 0)), (40, (0, 10, 0), 5, "ao"), (46, (0, 0, 0), 6)], off=fl, look=[(0, (0, 0)), (30, (0.3, 0.05))])
    act(MK, f, head=[(1, (0, 0, 0)), (42, (0, 10, 0), 5, "ao"), (48, (0, 0, 0), 6)], off=fl, look=[(0, (0, 0)), (30, (-0.3, 0.05))])

@AS(57)
def _(G):
    hg = ob1("hourglass"); G["hgl"] = Vector(hg.location); G["g"] = cube_("lastgrain", 0.009, M("e8c070", 0.4))
    G["hl"] = [tlight(o) for o in objs("hg_glow")]
    if SUN_DISC: tob(SUN_DISC[0]); base_loc(SUN_DISC[0])
@AT(57)
def _(f, G):
    camf(f, L, live=0.25)
    g = G["g"]; x = cl((f - 8) / 10.0); hg = G["hgl"]
    g.location = hg + Vector((0, 0, 0.19 - 0.15 * x * x)); s = 1.0 if f < 19 else 0.001; g.scale = (s, s, s)
    for L_ in G["hl"]: lpow(L_, 1.0 if f < 19 else 0.15)
    if SUN_DISC: SUN_DISC[0].location = base_loc(SUN_DISC[0]) + Vector((0, 0, -1.5 * f / 36.0))

@AS(58)
def _(G):
    G["sp"] = [recenter(o, "bottom") for o in objs("splash")]; [tob(o) for o in G["sp"]]
    G["fl"] = fx_prep("flash"); G["sh"] = fx_prep("shards"); G["lt"] = [tlight(o) for o in objs("flash_pt")]
    for o in G["sp"] + G["fl"] + G["sh"]: vis(o, 0.001)
    life_rings([DEEP], 18, 0.5, 0.06, 40); life_birds(2, seed=58, col="1a1418")
@AT(58)
def _(f, G):
    camf(f, L, shakes=[(10, 10, 2.5)])
    for o in G["sp"]:
        bs = o.get("bs", None) or tuple(o.scale); o["bs"] = bs
        if f < 10: o.scale = (0.001,) * 3
        else:
            up = 1 - (1 - cl((f - 10) / 12.0)) ** 2; dn = seg(f, 26, 60)
            o.scale = (bs[0] * (0.6 + 0.5 * up), bs[1] * (0.6 + 0.5 * up), bs[2] * max(0.001, up * (1 - 0.75 * dn)))
    k = popf(f, 10, 2, 3, 14)
    for o in G["fl"]: vis(o, 0.001 + k)
    for L_ in G["lt"]: lpow(L_, 0.001 + 3 * k)
    for o in G["sh"]:
        vis(o, 0.001 + (0.5 + 0.8 * cl((f - 12) / 14.0) if f >= 12 else 0)); b = base_loc(o); o.location = b + Vector((0, 0, -0.9 * seg(f, 14, 60)))
        r0 = base_rot(o); o.rotation_euler = (r0.x, r0.y, r0.z + 0.02 * max(0, f - 12))

# =================================== RESOLUTION (shots 59-69) ===================================
@AS(59)
def _(G):
    life_rings([lambda f: C["JJ"]["loc"], lambda f: C["Mikey"]["loc"]], 18, 0.5, 0.05); life_birds(2, seed=59, col="1a1418")
@AT(59)
def _(f, G):
    camf(f, L, push=0.3)
    tr = lambda f_: (0, 0, 0.025 * wv((f_ - 1) / FPS, 0.55))
    knock = lambda ch, f_: bend(ch, "R_Arm_Bottom", -1.6 - 0.35 * abs(math.sin(2 * math.pi * 2.5 * (f_ - 44) / FPS)) * seg(f_, 44, 46) * (1 - seg(f_, 68, 72)))
    act(JJ, f, keys=[(1, "tread"), (28, "base", 12, "ao")], path=[(1, (0, 0, -0.6), 1, "lin"), (4, (0, 0, 0), 12, "back")], off=tr,
        moods=[(1, "shock", "scream"), (24, "neutral"), (50, "happy")], talk=[(60, 66)])
    act(MK, f, keys=[(1, "tread"), (36, "base", 10, "ao")], path=[(1, (0, 0, -0.6), 1, "lin"), (6, (0, 0, 0), 12, "back")], off=tr, extra=knock,
        moods=[(1, "shock"), (24, "neutral"), (56, "happy")], talk=[(70, 76)])

@AS(60)
def _(G):
    s = ob1("shard"); recenter(s); tob(s); G["s"] = s
    G["ps"] = pip_sock(PIP_EMIT * 1.3); G["pl"] = [tlight(o) for o in objs("pip_glow")]
    if SUN_DISC: tob(SUN_DISC[0]); base_loc(SUN_DISC[0])
@AT(60)
def _(f, G):
    camf(f, L, push=0.1)
    s = G["s"]; b = base_loc(s); r = base_rot(s); t = (f - 1) / FPS
    s.location = b + Vector((0, 0, 0.012 * wv(t, 0.8))); s.rotation_euler = Euler((r.x + math.radians(5) * wv(t, 0.6), r.y + math.radians(4) * wv(t, 0.5, 1), r.z))
    hz = lerp(1.5, 4.5, (f - 1) / 59.0); ph = 2 * math.pi * (1.5 * t + 1.5 * t * t * (f - 1) / 59.0)
    on = 1.0 if math.sin(ph) > -0.2 else 0.25
    G["ps"].default_value = PIP_EMIT * 1.3 * on
    for L_ in G["pl"]: lpow(L_, on)
    if SUN_DISC: SUN_DISC[0].location = base_loc(SUN_DISC[0]) + Vector((0, 0, -3.0 * f / 60.0))

@AS(61)
def _(G):
    p = cam.location; G["dz"] = (C["ZB"]["eye"] - p).length; G["dv"] = (C["VL"]["eye"] - p).length; G["dm"] = (C["Mikey"]["eye"] - p).length
@AT(61)
def _(f, G):
    camf(f, L, push=0.4)
    d = G["dz"] if f < 34 else lerp(G["dz"], G["dv"], seg(f, 34, 48)) if f < 56 else lerp(G["dv"], G["dm"] - 0.4, seg(f, 56, 64))
    cam.data.dof.focus_distance = d if f < 56 else max(0.5, d)
    act(MK, f, head=[(1, (0, 0, 0)), (38, (-38, 0, 0), 10, "ao"), (60, (-25, 0, 0), 6, "snap")], moods=[(1, "neutral"), (24, "soft"), (58, "shock")],
        talk=[(28, 34), (62, 70)], look=[(0, (0, 0)), (34, (-0.4, 0)), (58, (0, 0.1))])
    act(VLc(), f, walk=[(1, 96, 0.8, 8, "shuffle")], talk=[(20, 40)], dart_amp=0.2)
    act(ZBc(), f, breath=1.8, moods=[(1, "sad")])

@AS(62)
def _(G):
    dm = fdir(C["Mikey"]["put"][2]); dj = fdir(C["JJ"]["put"][2])
    G["pm"] = [(1, tuple(-dm * 2.6), 1, "lin"), (2, (0, 0, 0), 56, "out")]
    G["pj"] = [(1, tuple(-dj * 1.6), 1, "lin"), (2, (0, 0, 0), 60, "out")]
    life_sway(["reeds"], 3.5, 0.5); life_rings([lambda f: Vector(C["JJ"]["loc"]) + Vector(vkeys(G["pj"], f, 3)), lambda f: Vector(C["ZB"]["loc"]) + Vector(vkeys(G["pj"], f, 3))], 12, 0.5, 0.05)
    life_birds(2, seed=62, col="1a1418")
@AT(62)
def _(f, G):
    mid = lambda f_: (eyep("Mikey", f_, G["pm"]) + eyep("JJ", f_, G["pj"])) / 2
    camf(f, L, follow=mid, follow_k=0.5)
    act(MK, f, path=G["pm"], walk=[(1, 58, 2.6, 30, "run")], moods=[(1, "happy")])
    act(VLc(), f, path=G["pm"], walk=[(1, 58, 1.8, 18, "shuffle")], talk=[(30, 40)], dart_amp=0.2)
    act(JJ, f, path=G["pj"], walk=[(1, 60, 1.3, 16, "walk")], moods=[(1, "happy")])
    act(ZBc(), f, path=G["pj"], walk=[(1, 60, 1.3, 14, "shuffle")])

@AS(63)
def _(G):
    G["fl"] = fx_prep("flash"); G["pg"] = fx_prep("pglow"); G["lt"] = [tlight(o) for o in objs("flash_pt")] + [tlight(o) for o in objs("pglow_pt")]
    for o in G["fl"]: vis(o, 0.001)
    G["ps"] = pip_sock(PIP_EMIT * 1.3); G["pl"] = [tlight(o) for o in objs("pip_glow")]
    if SUN_DISC: tob(SUN_DISC[0]); base_loc(SUN_DISC[0])
@AT(63)
def _(f, G):
    camf(f, L, push=0.3, shakes=[(34, 6, 1.4)])
    for tag in ("JJ", "Mikey"):
        act(CH[tag], f, keys=[(1, "stand"), (4, "base", 10, "ao")], moods=[(1, "determined"), (36, "shock")])
    for tag in ("VL", "ZB"):
        act(CH[tag], f, keys=[(1, "stand"), (12, "base", 12, "sm")], moods=[(1, C[tag]["mood"])])
    k = popf(f, 34, 2, 2, 10)
    for o in G["fl"]: vis(o, 0.001 + k * 2.5)
    for o in G["pg"]: vis(o, 0.6 + 0.4 * seg(f, 10, 34) + 1.2 * k)
    for L_ in G["lt"]: lpow(L_, 0.6 + 3 * k)
    on = 1.0 if f < 36 else 0.0
    G["ps"].default_value = PIP_EMIT * 1.3 * on + 0.0001
    for L_ in G["pl"]: lpow(L_, max(0.001, on))
    if SUN_DISC: SUN_DISC[0].location = base_loc(SUN_DISC[0]) + Vector((0, 0, -3.0 - 3.0 * f / 60.0))

@AT(64)
def _(f, G):
    camf(f, L, push=0.3)
    sq = lambda ch, f_: rot(ch, "Chest", "Y", -4 * abs(math.sin(2 * math.pi * 1.5 * (f_ - 56) / FPS)) * seg(f_, 56, 60))
    act(VLc(), f, keys=[(1, "hands_look"), (40, "base", 12, "ao")], moods=[(1, "neutral", "neutral"), (8, "happy")], blinks=[4, 70],
        look=[(0, (0, 0)), (12, (0.0, -0.45)), (36, (0.0, 0.0))], talk=[(50, 72)], extra=sq)
    for tag, dx in (("JJ", -0.25), ("Mikey", 0.25)):
        act(CH[tag], f, keys=[(1, "stand"), (44, "base", 10, "ao")], path=[(1, (dx, -0.15, 0), 1), (44, (0, 0, 0), 10, "back")], extra=sq,
            moods=[(1, "shock"), (46, "happy")])

@AS(65)
def _(G):
    G["d"] = fdir(C["ZB"]["put"][2]); life_birds(2, seed=65, col="1a1418")
@AT(65)
def _(f, G):
    camf(f, L, push=-0.6)
    mun = lambda ch, f_: rot(ch, "head", "Y", 5 * math.sin(2 * math.pi * 3 * f_ / FPS) * seg(f_, 28, 32))
    act(ZBc(), f, path=[(1, (0, 0, 0)), (2, tuple(G["d"] * 2.0), 70, "lin")], walk=[(1, 72, 1.2, 14, "shuffle")], extra=mun,
        head=[(1, (0, 0, 0)), (6, (0, -12, 0), 6, "ao"), (20, (0, 0, 0), 8)], talk=[(20, 40), (50, 66)])

@AS(66)
def _(G):
    G["pg"] = fx_prep("pglow"); G["pl"] = [tlight(o) for o in objs("pglow_pt")]
    for o in G["pg"]: vis(o, 0.001)
    G["an"] = [o for o in (ob1("chicken"), ob1("cow")) if o]
    for o in G["an"]: tob(o); base_loc(o)
@AT(66)
def _(f, G):
    camf(f, L, whip_in=(9, 55, 0))
    k = popf(f, 14, 2, 8, 14)
    for o in G["pg"]: vis(o, 0.001 + k)
    for L_ in G["pl"]: lpow(L_, 0.001 + 1.5 * k)
    for i, o in enumerate(G["an"]):
        h = 0.15 * math.sin(math.pi * cl((f - 14 - 2 * i) / 8.0)); o.location = base_loc(o) + Vector((0, 0, h))

@AS(67)
def _(G):
    op = ob1("chicken"); tob(op); G["op"] = op
    cl_ = chicken(tuple(op.location), 0.0, beak_open=False); cl_.matrix_world = op.matrix_world.copy(); tob(cl_); G["cl"] = cl_
    cw = ob1("cow"); tob(cw); G["cw"] = cw; base_rot(cw)
@AT(67)
def _(f, G):
    camf(f, L, live=0.25)
    op, c_ = G["op"], G["cl"]
    o_ = f >= 16
    vis(op, 1.0 if o_ else 0.001); vis(c_, 0.001 if o_ else 1.0)
    r = base_rot(G["cw"]); G["cw"].rotation_euler = Euler((r.x, r.y, r.z + math.radians(2) * wv(f / FPS, 1.4)))

@AS(68)
def _(G):
    G["cr"] = [recenter(o) for o in objs("shard")]; [tob(o) for o in G["cr"]]
    G["du"] = fx_prep("dust")
    for o in G["du"]: vis(o, 0.001)
@AT(68)
def _(f, G):
    camf(f, L, live=0.25)
    for o in G["cr"]: vis(o, max(0.001, 1 - seg(f, 8, 16)))
    for o in G["du"]:
        vis(o, 0.001 + (1 - 0.4 * seg(f, 16, 36)) * (1 if f >= 9 else 0)); b = base_loc(o); o.location = b + Vector((0.45 * seg(f, 12, 36), 0.1 * seg(f, 12, 36), 0.1 * seg(f, 12, 36)))

@AS(69)
def _(G):
    cw = ob1("cow"); tob(cw); G["cw"] = cw; base_rot(cw)
@AT(69)
def _(f, G):
    camf(f, L, live=0.25)
    for tag, y0, f0 in (("JJ", 50, 6), ("VL", -35, 12), ("Mikey", -50, 16)):
        act(CH[tag], f, yaw=[(1, (y0, 0, 0), 1), (f0, (0, 0, 0), 18, "sm")], moods=[(1, C[tag]["mood"])], blinks=[40], look=[(0, (0, 0))], auto_look=False,
            head=[(1, (y0 * 0.3, 0, 0), 1), (f0 + 4, (0, 0, 0), 14, "sm")])
    r = base_rot(G["cw"]); G["cw"].rotation_euler = Euler((r.x, r.y, r.z + math.radians(4) * math.sin(math.pi * seg(f, 30, 40))))
