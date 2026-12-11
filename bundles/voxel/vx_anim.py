# Animation for the 30 s voxel clip (720 frames @ 24 fps), exec'd inside vx_scene.py.
# Shot A 1-240: wide, she tiptoes toward camera past the blind zombies.
# Shot B 241-480: close on her face; she stops, checks the phone, looks back over her shoulder.
# Shot C 481-720: from behind the zombies; she steps on the glass, every head snaps to her, they shuffle in, the lights die.
sc.render.fps = 24; sc.frame_start = 1; sc.frame_end = 720

def K(ob, path, f, val):
    setattr(ob, path, val); ob.keyframe_insert(data_path=path, frame=f)

def lin(ob):
    ad = ob.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = "LINEAR"

def rv(a, b, c): return (R(a), R(b), R(c))

# ----- camera (linear keys; a cut is a key on the last frame of one shot and the first of the next)
cam.constraints.clear()
tgtA = tgt
c = cam.constraints.new("TRACK_TO"); c.target = tgtA; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
CAMK = [(1, (0.55, 2.3, 1.0), (-0.55, -6.0, 1.5), 26), (240, (0.40, 1.55, 1.08), (-0.6, -6.0, 1.45), 26),
        (241, (0.55, -0.20, 1.70), (-0.85, -2.1, 1.62), 34), (480, (0.40, -0.55, 1.70), (-0.85, -2.1, 1.62), 38),
        (481, (-1.0, -11.0, 2.7), (-0.4, -1.6, 1.0), 30), (720, (-0.9, -10.2, 2.55), (-0.45, -1.6, 1.1), 34)]
for f, cl, tl, lens in CAMK:
    K(cam, "location", f, cl); K(tgtA, "location", f, tl)
    cd.lens = lens; cd.keyframe_insert("lens", frame=f)
lin(cam); lin(tgtA)
if cd.animation_data:
    for fc in cd.animation_data.action.fcurves:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"

# ----- girl
dirv = (math.sin(R(30)), math.cos(R(30)))          # her facing direction (rotz -30)
end = (-0.85, -2.0)
def gpos(d): return (end[0] - d * dirv[0], end[1] - d * dirv[1], 0)
legL, legR, armL, armR, head = gp["legL"], gp["legR"], gp["armL"], gp["armR"], gp["head"]
# shot A: slow tiptoe, 4 steps over 240 frames
for f in range(1, 241, 5):
    ph = 2 * math.pi * f / 60.0
    d = 1.3 * (1 - (f - 1) / 239.0)
    p = gpos(d); K(girl, "location", f, (p[0], p[1], 0.015 * abs(math.sin(ph))))
    K(legL, "rotation_euler", f, rv(22 * math.sin(ph), 0, 0)); K(legR, "rotation_euler", f, rv(-22 * math.sin(ph), 0, 0))
    K(armL, "rotation_euler", f, rv(-14 * math.sin(ph) - 8, 0, -8))
    K(armR, "rotation_euler", f, rv(62, 0, 12))
    look = 14 + 4 * math.sin(f / 37.0)
    K(head, "rotation_euler", f, rv(look, 0, -20 + 10 * math.sin(f / 53.0)))
# shot B: stopped, breathing; looks at phone, then back over her shoulder at them
for f in range(241, 481, 6):
    K(girl, "location", f, (end[0], end[1], 0.006 * math.sin(f / 9.0)))
    K(legL, "rotation_euler", f, rv(8, 0, 0)); K(legR, "rotation_euler", f, rv(-5, 0, 0))
    K(armL, "rotation_euler", f, rv(-6, 0, -6)); K(armR, "rotation_euler", f, rv(62, 0, 12))
HB = [(241, (16, 0, -18)), (300, (24, 0, -8)), (345, (24, 0, -8)), (372, (2, 0, 62)), (430, (0, 0, 66)), (462, (14, 0, -12)), (480, (14, 0, -12))]
for f, v in HB: K(head, "rotation_euler", f, rv(*v))
# shot C: two more steps, the second lands on the glass at 545 and she freezes
for f in range(481, 546, 4):
    t = (f - 481) / 64.0; ph = 2 * math.pi * t
    p = gpos(-0.55 * t); K(girl, "location", f, (p[0], p[1], 0.015 * abs(math.sin(ph))))
    K(legL, "rotation_euler", f, rv(22 * math.sin(ph), 0, 0)); K(legR, "rotation_euler", f, rv(-22 * math.sin(ph), 0, 0))
    K(head, "rotation_euler", f, rv(12, 0, -14))
K(armL, "rotation_euler", 545, rv(-8, 0, -6))
K(armL, "rotation_euler", 552, rv(-45, 0, -25)); K(head, "rotation_euler", 552, rv(30, 0, -10))
K(armL, "rotation_euler", 720, rv(-42, 0, -22)); K(head, "rotation_euler", 590, rv(-4, 0, 40))
K(head, "rotation_euler", 720, rv(-4, 0, 48)); K(legL, "rotation_euler", 720, rv(0, 0, 0)); K(legR, "rotation_euler", 720, rv(0, 0, 0))
K(legL, "rotation_euler", 548, rv(0, 0, 0)); K(legR, "rotation_euler", 548, rv(0, 0, 0))
p = gpos(-0.55); K(girl, "location", 548, (p[0], p[1], 0)); K(girl, "location", 720, (p[0], p[1], 0))
K(armR, "rotation_euler", 720, rv(62, 0, 12))
for ob in (girl, legL, legR, armL, armR, head): lin(ob)

# ----- zombies: idle sway, then heads snap to her at 560-570, arms up and a shuffle toward her
for i, (root, parts, pose) in enumerate(ZOMBS):
    hd = parts["head"]; base = pose.get("head", (0, 0, 0))
    for f in range(1, 561, 20):
        sw = 4 * math.sin(f / 31.0 + i * 1.7)
        K(hd, "rotation_euler", f, rv(base[0], base[1] + sw, base[2] + sw * 0.5))
    snap = 562 + i * 3
    K(hd, "rotation_euler", snap, rv(-6, 0, 0)); K(hd, "rotation_euler", 720, rv(-8, 0, 0))
    for arm in ("armL", "armR"):
        a = parts[arm]; a0 = pose.get(arm, (0, 0, 0))
        K(a, "rotation_euler", snap + 6, rv(*a0)); K(a, "rotation_euler", snap + 30, rv(92, 0, 0)); K(a, "rotation_euler", 720, rv(95, 0, 0))
    x0, y0, _ = root.location
    K(root, "location", 600, (x0, y0, 0)); K(root, "location", 720, (x0 + 0.12 * (-1 if x0 > 0 else 1), y0 + 0.75, 0))
    for f in range(600, 721, 6):
        ph = 2 * math.pi * (f - 600) / 48.0
        lg = parts["legL"]
        K(lg, "rotation_euler", f, rv(14 * math.sin(ph), 0, 0))
    for ob in (hd, root, parts["armL"], parts["armR"], parts["legL"]): lin(ob)

# ----- lights die at the end, phone screen flickers while she checks it
lamps = [o for o in sc.objects if o.name.startswith("lamp")]
lb = M["lantern"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
for lo in lamps:
    e0 = lo.data.energy
    for f, k in ((1, 1), (650, 1), (662, 0.3), (668, 1), (680, 0.15), (686, 0.8), (696, 0.08), (700, 0.06), (720, 0.06)):
        lo.data.energy = e0 * k; lo.data.keyframe_insert("energy", frame=f)
for f, k in ((1, 0.9), (650, 0.9), (662, 0.3), (668, 0.9), (680, 0.1), (686, 0.7), (696, 0.08), (700, 0.06), (720, 0.06)):
    lb.default_value = k; lb.keyframe_insert("default_value", frame=f)
pb = M["phone"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
for f, k in ((1, 0.35), (300, 0.35), (304, 0.1), (308, 0.35), (318, 0.12), (322, 0.35), (720, 0.35)):
    pb.default_value = k; pb.keyframe_insert("default_value", frame=f)
