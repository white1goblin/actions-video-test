# "Knock Knock" Minecraft look (mc1), per-frame layer. exec'd after vx_knock_shots.py, so it overrides face(), shadow(), look(), sun_dir()
# and wraps apply() / post():
#  - flat pixel faces: pupils, lids, brows and mouths snap to whole pixels (eye/brow/mouth pixel swaps)
#  - the Shadow is posed as a mob (lean, reaching arms, jaw that opens to eat light, bursts apart)
#  - bright shader-style looks: saturated sky with a square sun / square moon / pixel stars, crisp sun, soft sky ambient, clouds tinted per look
#  - outdoors: fog cut to a light haze (heavy fog kept for the crimson climax), wides kept sharp (f/8+), long-lens close-ups
#  - post: highlight bloom
try:
    import mathutils
except Exception:
    mathutils = None

# ---------------- faces ----------------
def face(ch, f, look=(0.0, 0.0), open_=1.0, brow=(0.0, 0.0), mouth="n", blink=True, blush=False, browin=0.0, ps=1.0):
    F = ch["F"]; ew, eh, ex, ez = F["ew"], F["eh"], F["ex"], F["ez"]; fy = F["fy"]; kind = F["kind"]
    if blink and ((f + ch["seed"]) % 79) < 2.5: open_ = 0.0
    c = 1.0 - max(0.0, min(1.0, open_))
    nrow = int(round(eh / P)); c = round(c * nrow) / float(nrow)
    lx = max(-1, min(1, look[0])); ly = max(-1, min(1, look[1]))
    for i, sx in enumerate((1, -1)):
        offx = 0.5 * P if lx > 0.25 else (-0.5 * P if lx < -0.25 else -sx * 0.5 * P)
        offz = 0.0
        if kind != "mila": offz = 0.5 * P if ly > 0.3 else -0.5 * P
        pu = F["pup"][i]; pu.scale = (1, 1, 1); pu.rotation_euler = (0, 0, 0)
        pu.location = (sx * ex + offx, fy + 0.0006, ez + eh / 2 + offz)
        F["gl"][i].location = (0.25 * P, 0.0006, 0.5 * P); F["gl"][i].scale = (1, 1, 1)
        F["gl2"][i].hide_render = True
        lid = F["lid"][i]; lid.scale = (1, 1, max(0.001, c)); lid.hide_render = c < 0.01
        pu.hide_render = c > 0.99; F["gl"][i].hide_render = c > 0.4
        rz = round(brow[0]); bz = F["bz"] + rz * P
        bz = max(ez + eh + 0.5 * P, min(7.5 * P, bz))
        inner = P if brow[1] > 8 else (-P if brow[1] < -8 else 0.0)
        bo, bi = F["brow"][i], F["browi"][i]
        bo.rotation_euler = (0, 0, 0); bi.rotation_euler = (0, 0, 0)
        bo.location = (sx * (ex + 0.5 * P), fy, bz); bi.location = (sx * (ex - 0.5 * P), fy, max(ez + eh + 0.5 * P, min(7.5 * P, bz + inner)))
    mw, mz = F["mw"], F["mz"]; mo, mc, th = F["mouth"], F["mc"], F["teeth"]
    for o in mc + th: o.hide_render = True
    def M_(w, h, zc):
        mo.scale = (w * P / mw, 1, h); mo.location = (0, fy, zc)
    def corners(dx, dz):
        for k, s_ in enumerate((1, -1)): mc[k].hide_render = False; mc[k].location = (s_ * dx * P, fy, mz + dz * P)
    def teeth(z):
        for k, s_ in enumerate((1, -1)): th[k].hide_render = False; th[k].location = (s_ * 0.5 * P, fy + 0.0006, z)
    big = kind != "mila"
    if mouth == "n": M_(2, 1, mz)
    elif mouth == "smile": M_(2, 1, mz); corners(1.5, 1)
    elif mouth == "bigsmile":
        if big: M_(4, 1, mz); corners(2.5, 1); th[0].hide_render = False; th[0].location = (0.5 * P, fy + 0.0006, mz)
        else: M_(2, 2, mz - 0.5 * P); corners(1.5, 1)
    elif mouth in ("frown", "wobble"): M_(2, 1, mz); corners(1.5, -1)
    elif mouth == "o": M_(2, 2, mz - 0.5 * P)
    elif mouth == "sigh": M_(2, 1, mz - 0.0)
    elif mouth == "scream": M_(4, 2, mz - 0.5 * P)
    elif mouth == "grit": M_(4, 1, mz); teeth(mz)
    elif mouth == "open": M_(4, 2, mz - 0.5 * P); teeth(mz)
    else: M_(2, 1, mz)
    if "blush" in F:
        for o in F["blush"]: o.hide_render = not blush

# ---------------- the Shadow (mob) ----------------
SHM_BASE = {id(o): (tuple(o.location), tuple(o.rotation_euler)) for o in SHM["parts"]}
def shadow(f, loc, rz=0.0, scale=1.0, lean=0.0, eyes=1.0, mouth=0.0, burst=0.0, burst_c=None):
    SH.location = loc; SH.rotation_euler = (0, 0, R(rz)); SH.scale = (scale, scale, scale)
    sw = math.sin(f * 0.09)
    SHM["hip"].rotation_euler = (R(-lean * 22 + 3 * math.sin(f * 0.05)), 0, R(4 * math.sin(f * 0.037)))
    SHM["armL"].rotation_euler = (R(18 + 35 * lean + 8 * sw), 0, R(8)); SHM["armR"].rotation_euler = (R(18 + 35 * lean - 8 * sw), 0, R(-8))
    SHM["legL"].rotation_euler = (R(12 * lean * math.sin(f * 0.2)), 0, 0); SHM["legR"].rotation_euler = (R(-12 * lean * math.sin(f * 0.2)), 0, 0)
    SHM["neck"].rotation_euler = (R(-6 * mouth + 4 * math.sin(f * 0.06)), 0, R(5 * math.sin(f * 0.043)))
    SHM["jawp"].rotation_euler = (R(-38 * mouth), 0, 0)
    for o in SHM["parts"]:
        l0, r0 = SHM_BASE[id(o)]; o.location = l0; o.rotation_euler = r0; o.scale = (1, 1, 1); o.hide_render = False
    for i, c in enumerate(SH_CUBES):
        a = c["a"] + f * 0.035 * c["w"]; r = (0.32 + 0.55 * c["r"]) * (1 + 0.18 * math.sin(f * 0.11 * c["w"] + c["ph"]))
        x, y, z = r * math.cos(a), r * math.sin(a), 0.2 + c["h"] * 0.85 + 0.06 * math.sin(f * 0.15 + c["ph"])
        y -= lean * (max(0.0, z) / 2.1) ** 1.5 * 0.9
        if burst > 0:
            rr = random.Random(i * 3); d = burst * rr.uniform(1.5, 4.0)
            x += x / (abs(x) + 0.1) * d * rr.uniform(0.3, 1.0); y += -d * rr.uniform(0.6, 1.4); z += d * rr.uniform(-0.3, 0.8)
        o = c["o"]; o.location = (x, y, z); o.rotation_euler = (f * 0.02 * c["w"] + c["ph"], f * 0.03 * c["w"], c["ph"])
        s_ = (1.0 - 0.8 * burst) if burst else 1.0; o.scale = (s_, s_, s_)
    if burst > 0:
        for j, o in enumerate(SHM["parts"]):
            rr = random.Random(50 + j); l0, r0 = SHM_BASE[id(o)]; d = burst * rr.uniform(1.0, 2.5)
            o.location = (l0[0] + rr.uniform(-1, 1) * d, l0[1] - d * rr.uniform(0.5, 1.2), l0[2] + d * rr.uniform(-0.2, 0.6))
            o.rotation_euler = (r0[0] + d * rr.uniform(-3, 3), r0[1] + d * rr.uniform(-3, 3), r0[2] + d * rr.uniform(-3, 3))
            s_ = max(0.05, 1.0 - 0.9 * burst); o.scale = (s_, s_, s_); o.hide_render = burst > 0.97
    for e in SH_EYES:
        e.scale = (1, 1, max(0.05, eyes)); e.hide_render = eyes < 0.05 or burst > 0.6
    SH_EYEL.data.energy = 1.2 * eyes

# ---------------- looks: bright, saturated, MC sky ----------------
#            sky: ground, horizon, glow, mid, zenith | strength | sun az, elev, energy, colour | fog colour, density | exposure | grade
LOOKS.update({
    "sunset":  (((0.06, 0.04, 0.03), (1.0, 0.40, 0.08), (1.0, 0.52, 0.18), (0.50, 0.40, 0.55), (0.10, 0.17, 0.50)), 1.15, (305, 6, 4.8, (1.0, 0.62, 0.30)),
                ((1.0, 0.78, 0.58), 0.010), 0.45, dict(lift=(0.01, 0.0, 0.0), gain=(1.04, 1.0, 0.95), sat=1.2, vig=0.18)),
    "night":   (((0.004, 0.006, 0.016), (0.04, 0.07, 0.19), (0.04, 0.07, 0.19), (0.022, 0.04, 0.12), (0.008, 0.016, 0.055)), 2.2, (200, 38, 0.9, (0.55, 0.68, 1.0)),
                ((0.45, 0.6, 1.0), 0.016), 1.25, dict(lift=(0.0, 0.006, 0.022), gain=(0.96, 1.0, 1.08), sat=1.08, vig=0.26)),
    "act2":    (((0.10, 0.09, 0.06), (0.72, 0.84, 1.0), (0.95, 0.85, 0.62), (0.36, 0.55, 1.0), (0.14, 0.32, 0.95)), 1.1, (250, 16, 4.6, (1.0, 0.88, 0.66)),
                ((0.80, 0.88, 1.0), 0.010), 0.15, dict(lift=(0.0, 0.0, 0.0), gain=(1.03, 1.0, 0.96), sat=1.2, vig=0.18)),
    "act2dusk":(((0.06, 0.04, 0.03), (1.0, 0.45, 0.12), (1.0, 0.55, 0.22), (0.45, 0.40, 0.55), (0.10, 0.16, 0.45)), 1.15, (250, 5, 3.4, (1.0, 0.66, 0.32)),
                ((1.0, 0.74, 0.48), 0.020), 0.55, dict(lift=(0.01, 0.0, 0.0), gain=(1.04, 1.0, 0.94), sat=1.18, vig=0.22)),
    "act2night":(((0.004, 0.007, 0.012), (0.04, 0.08, 0.17), (0.04, 0.08, 0.17), (0.02, 0.045, 0.10), (0.007, 0.018, 0.05)), 2.2, (200, 40, 0.9, (0.58, 0.75, 0.95)),
                ((0.45, 0.65, 0.85), 0.016), 1.3, dict(lift=(0.0, 0.008, 0.02), gain=(0.97, 1.0, 1.05), sat=1.08, vig=0.26)),
    "morning": (((0.10, 0.09, 0.07), (0.92, 0.86, 0.78), (1.0, 0.86, 0.66), (0.40, 0.60, 1.0), (0.16, 0.36, 0.95)), 1.15, (100, 18, 4.8, (1.0, 0.9, 0.72)),
                ((0.92, 0.94, 1.0), 0.008), 0.1, dict(lift=(0.0, 0.0, 0.0), gain=(1.03, 1.0, 0.96), sat=1.2, vig=0.16)),
})
NIGHTS = {"night", "act2night"}
SUNNY = {"sunset", "act2", "act2dusk", "morning"}
CLOUD_TINT = {"sunset": ((1.0, 0.72, 0.60), 0.55), "act2dusk": ((1.0, 0.70, 0.55), 0.5), "act2": ((1.0, 1.0, 1.0), 0.45), "morning": ((1.0, 0.98, 0.95), 0.45),
              "night": ((0.18, 0.22, 0.36), 0.05), "act2night": ((0.18, 0.24, 0.32), 0.05), "crimson": ((0.3, 0.05, 0.05), 0.02), "blast": ((1, 1, 1), 0.2)}
WNODES = sc.world.node_tree.nodes
CUR = {"look": None}
def _sky_vec(prefix, az, el, size):
    S = mathutils.Vector((math.sin(R(az)) * math.cos(R(el)), math.cos(R(az)) * math.cos(R(el)), math.sin(R(el)))).normalized()
    U = S.cross(mathutils.Vector((0, 0, 1)))
    if U.length < 1e-4: U = mathutils.Vector((1, 0, 0))
    U.normalize(); V = U.cross(S).normalized()
    WNODES[prefix + "S"].inputs[1].default_value = S; WNODES[prefix + "U"].inputs[1].default_value = U; WNODES[prefix + "V"].inputs[1].default_value = V
def sun_dir(az_deg, elev_deg):
    sun.rotation_euler = (R(90 - elev_deg), 0, R(180 - az_deg))
    try:
        _sky_vec("SUN", az_deg, elev_deg, 0); _sky_vec("MOON", az_deg, max(elev_deg, 18), 0)
    except Exception: pass
def look(name, fogd=None, expo=None, sun_e=None):
    skyc, st, (az, el, se, scol), (fc, fd), ex, gr = LOOKS[name]
    sky(skyc, st); sun_dir(az, el); sun.data.energy = se if sun_e is None else sun_e; sun.data.color = scol
    try: sun.data.angle = R(0.6)
    except Exception: pass
    fog(fc, fd if fogd is None else fogd)
    sc.view_settings.exposure = (ex if expo is None else expo) + (0.25 if name in NIGHTS else 0.0)
    GRADE["g"] = dict(gr)
    CUR["look"] = name
    try:
        WNODES["SUNK"].inputs[1].default_value = 1.0 if name in SUNNY else 0.0
        WNODES["MOONK"].inputs[1].default_value = 1.0 if name in NIGHTS else 0.0
        WNODES["STARK"].inputs[1].default_value = 1.0 if name in NIGHTS else 0.0
        cc, ce = CLOUD_TINT.get(name, ((1, 1, 1), 0.3))
        b = M["cloud"].node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*cc, 1); b.inputs["Emission Color"].default_value = (*cc, 1); b.inputs["Emission Strength"].default_value = ce
        for o in CLOUDS: o.hide_render = name in ("crimson", "blast")
    except Exception: pass

# ---------------- per-frame camera / atmosphere rules ----------------
FILL = light("mcfill", "AREA", HIDE, 0, (1.0, 0.86, 0.7), 1.0); FILL.data.size = 4.0; FILL["dyn"] = 1
def _inside(c): return -2.5 < c[0] < 2.5 and -2.0 < c[1] < 2.0 and c[2] < 3.9
def _box_hit(a, b):
    return bool(seg_hits(a, b))
def mc_after(f):
    name = CUR["look"]; shot = shot_of(src_frame(f))[0] + 1
    c = tuple(cam.location); inside = _inside(c)
    # 1. fog: light haze outdoors; the crimson/blast climax and the Shadow-eats-torch shot keep theirs
    if not inside and name not in ("crimson", "blast"):
        k = 0.5 if shot == 34 else 0.18
        col = tuple(FOGV.inputs["Color"].default_value)[:3]; d = FOGV.inputs["Density"].default_value
        fog(col, d * k)
    # 2. interiors: soft bounce fill from the ceiling (shader-style ambient, not noir)
    FILL.location = HIDE; FILL.data.energy = 0
    if inside and name not in ("blast",):
        FILL.location = (0.0, 0.0, 3.6); FILL.rotation_euler = (0, 0, 0)
        FILL.data.energy = 55 if name in NIGHTS else (35 if name != "crimson" else 20)
        FILL.data.color = (1.0, 0.84, 0.66) if name != "crimson" else (1.0, 0.45, 0.35)
    # 3. wides sharp: depth of field only on close shots
    if cd.dof.use_dof:
        fd_ = cd.dof.focus_distance
        if not inside: cd.dof.aperture_fstop = max(cd.dof.aperture_fstop, 11.0 if fd_ > 4.0 else 5.6)
        elif fd_ > 3.0: cd.dof.aperture_fstop = max(cd.dof.aperture_fstop, 5.6)
    # 4. long-lens close-ups: a wide lens close to a face -> pull back and zoom in (same framing at the focus plane, less distortion)
    g = GRADE.get("g", {})
    lens = cd.lens; fdist = cd.dof.focus_distance if cd.dof.use_dof else CAMSTATE.get("focus", 0) or 0
    if lens < 40 and 0.15 < fdist < 1.6 and not g.get("peep"):
        fw = cam.rotation_euler.to_matrix() @ mathutils.Vector((0, 0, -1))
        foc = mathutils.Vector(c) + fw * fdist
        for k in (2.0, 1.8, 1.6, 1.4, 1.25):
            if lens * k > 70: continue
            nc = foc - fw * fdist * k
            if inside and not _inside(tuple(nc)): continue
            if _box_hit(tuple(nc), tuple(mathutils.Vector(c) + fw * 0.05)): continue
            cam.location = nc; cd.lens = lens * k
            if cd.dof.use_dof: cd.dof.focus_distance = fdist * k
            break

_apply0 = apply
def apply(f):
    _apply0(f)
    try: mc_after(f)
    except Exception as ex_:
        print("mc_after failed", f, ex_, flush=True)

# ---------------- post: highlight bloom (shader-style glow) ----------------
def mc_bloom(path):
    try:
        im = bpy.data.images.load(path); w, h = im.size
        a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(h, w, 4)
        rgb = a[..., :3]
        lum = rgb[..., 0] * 0.2126 + rgb[..., 1] * 0.7152 + rgb[..., 2] * 0.0722
        hi = np.clip((lum - 0.72) / 0.28, 0, 1)[..., None] * rgb
        k = 8; hh, ww = h // k, w // k
        sm = hi[:hh * k, :ww * k].reshape(hh, k, ww, k, 3).mean(axis=(1, 3))
        for _ in range(3):
            sm = (np.roll(sm, 1, 0) + np.roll(sm, -1, 0) + np.roll(sm, 1, 1) + np.roll(sm, -1, 1) + 2 * sm) / 6.0
        up = np.repeat(np.repeat(sm, k, 0), k, 1)
        pad = np.zeros_like(rgb); pad[:up.shape[0], :up.shape[1]] = up
        a[..., :3] = np.clip(rgb + 0.35 * pad, 0, 1)
        im.pixels.foreach_set(a.ravel()); im.filepath_raw = path; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im)
    except Exception as ex_:
        print("bloom failed", ex_, flush=True)
