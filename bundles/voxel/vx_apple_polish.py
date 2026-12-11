# Polish pass (absolute frames). exec'd after vx_apple_new.py, before the interpolation pass.
OFF = 0

def lin(c): return tuple(v ** 2.2 for v in c)

# ---------- 1. blinking eyelids ----------
def fc_val(ob, path, f, default=0.0):
    ad = ob.animation_data
    if not (ad and ad.action): return default
    fc = ad.action.fcurves.find(path)
    return fc.evaluate(f) if fc else default

def visible_face(ch, f):
    for k, o in ch["faces"].items():
        if fc_val(o, "hide_render", f, 1.0) < 0.5: return k
    return None

LIDS = {}
for ch, col in ((girl, (0.93, 0.80, 0.71)), (boy, (0.88, 0.68, 0.52))):
    m = mat_flat(ch["root"].name + "_lid", lin(col), rough=0.8)
    lids = [face_plane(ch["root"].name + "_lid%d" % i, 2 * P, (sx * 2 * P, 4 * P + 0.006, 4 * P), m, ch["head"], h=2 * P) for i, sx in enumerate((-1, 1))]
    for o in lids: HK(o, 1, True)
    brnd = random.Random(31 if ch is girl else 47)
    f = 40 + brnd.randint(0, 40)
    while f < 4310:
        k = visible_face(ch, f)
        if k in ("n", "sho", "ang") and visible_face(ch, f + 4) == k:
            for o in lids: HK(o, f, False); HK(o, f + 3, True)
        f += brnd.randint(62, 110)

# ---------- 2. the fire potion is set up in act 1 ----------
for o in [bottle] + list(bottle.children): HK(o, 239, False); HK(o, 262, True)
pose(boy, 236, armL=(0, 0, 0)); pose(boy, 241, armL=(140, 0, -45)); pose(boy, 256, armL=(140, 0, -45))
potE = M["potion"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
potC = M["potion"].node_tree.nodes["Principled BSDF"].inputs["Base Color"]
for f, e, c in ((1, 2.0, (1.0, 0.45, 0.10)), (237, 2.0, (1.0, 0.45, 0.10)), (238, 0.0, (0.75, 0.08, 0.01)), (262, 0.0, (0.75, 0.08, 0.01)), (263, 2.0, (1.0, 0.45, 0.10))):
    potE.default_value = e; potE.keyframe_insert("default_value", frame=f)
    potC.default_value = (*c, 1); potC.keyframe_insert("default_value", frame=f)
SK(bottle, 238, 1.8); SK(bottle, 262, 1.8); SK(bottle, 263, 1.0); pose(boy, 261, armL=(0, 0, 0))

# ---------- 3. the girl thinks the real creeper is another prank ----------
emote(girl, "que", 2262, 2282); emote(girl, "laugh", 2286, 2310)
pose(girl, 2286, head=(0, 0, 0), hip=(12, 0, 0)); pose(girl, 2296, hip=(0, 0, 0))

# ---------- 4. anticipation before the race jumps, settle on landing ----------
pose(girl, 355, loc=(-8.4, 0.6, -0.10), hip=(34, 0, 0), armL=(-50, 0, -10), armR=(-50, 0, 10), legL=20, legR=20)
pose(girl, 375, loc=(-5.8, 0.6, -0.08), hip=(26, 0, 0), armL=(30, 0, -20), armR=(30, 0, 20), legL=15, legR=15)
pose(boy, 371, loc=(6.4, 1.15, -0.10), hip=(34, 0, 0), armL=(-50, 0, -10), armR=(-50, 0, 10), legL=20, legR=20)
pose(boy, 395, loc=(1.35, 0.67, -0.08), hip=(26, 0, 0), armL=(30, 0, -20), armR=(30, 0, 20), legL=15, legR=15)

# ---------- 5. brighter night (readable on a phone) ----------
NIGHT2 = ((0.030, 0.045, 0.100), 1.0, 0.8, (0.55, 0.65, 1.0), (35, -20, 200), 45, 2.0)
for f in (1120, 3420):
    BG.inputs["Color"].default_value = (*NIGHT2[0], 1); BG.inputs["Color"].keyframe_insert("default_value", frame=f)
    sun.data.energy = NIGHT2[2]; sun.data.keyframe_insert("energy", frame=f)
for f, e in ((1, 0.3), (1100, 0.3), (1125, 0.7), (3415, 0.7), (3421, 0.3), (4296, 0.3)):
    sc.view_settings.exposure = e; sc.keyframe_insert("view_settings.exposure", frame=f)
# keep explosions from blowing out at the higher exposure
for fr in (1386 + 1080, 1776 + 1080, 3071):
    sc.view_settings.exposure = 0.7; sc.keyframe_insert("view_settings.exposure", frame=fr - 1)
    sc.view_settings.exposure = 0.2; sc.keyframe_insert("view_settings.exposure", frame=fr + 1)
    sc.view_settings.exposure = 0.7; sc.keyframe_insert("view_settings.exposure", frame=fr + 24)

# ---------- 6. the ending: lower crane, close on the two laughing ----------
def clear_cam(f0, f1):
    for idb, path in ((cam, "location"), (tgt, "location"), (cd, "lens")):
        ad = idb.animation_data
        for fc in ad.action.fcurves:
            if fc.data_path != path: continue
            for kp in [kp for kp in fc.keyframe_points if f0 <= kp.co.x <= f1][::-1]:
                fc.keyframe_points.remove(kp)
clear_cam(4101, 4320)
shot(4101, 4230, (20.0, -62.0, 3.0), (12.0, -48.0, 1.0), (19.0, -50.0, 6.0), (11.5, -41.0, 1.0), 24, 26)
shot(4231, 4270, (14.6, -39.4, 1.5), (11.6, -37.6, 0.9), (14.4, -39.3, 1.45), (11.6, -37.6, 0.9), 30, 32)
shot(4271, 4320, (12.9, -36.0, 1.45), (11.0, -38.9, 1.25), (12.6, -36.4, 1.42), (11.0, -38.9, 1.25), 34, 38)

# ---------- 7. reframed shots after the test frames ----------
BF7 = fwd(heading((18, 6), (5.8, 0.9)))
clear_cam(216, 280)
shot(216, 280, (18 + BF7[0] * 3.6 + 0.6, 6 + BF7[1] * 3.6 - 0.9, 1.6), (18, 6, 1.25), (18 + BF7[0] * 3.3 + 0.6, 6 + BF7[1] * 3.3 - 0.9, 1.6), (18, 6, 1.3), 30, 32)
clear_cam(2221, 2310)
shot(2221, 2310, (1.6, 3.6, 1.7), (-1.05, 2.0, 1.15), (1.5, 3.4, 1.65), (-1.05, 2.1, 1.15), 28, 30)
clear_cam(3215, 3300)
shot(3215, 3300, (33.5, -23.0, 1.0), (30.0, -23.0, 2.4), (33.5, -24.0, 1.0), (30.0, -24.5, 2.2), 16, 16, shake=(3270, 3290, 0.12))
clear_cam(4271, 4320)
shot(4271, 4320, (8.6, -36.4, 1.45), (11.0, -38.7, 1.2), (8.8, -36.7, 1.42), (11.0, -38.7, 1.2), 32, 36)
