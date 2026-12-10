# zpose.py — FK posing for MPFB 'default' rigs (character faces -Y, +X = character's left, +Z up).
# Each entry: (bone, axis in armature space, degrees). Rotations are applied in the bone's rest frame,
# so axes are 'anatomical' relative to the parent (good enough for FK posing).
import math
from mathutils import Quaternion, Vector

def reset(rig):
    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)

def rot(rig, bone, axis, deg, acc=True):
    pb = rig.pose.bones.get(bone)
    if pb is None: return
    pb.rotation_mode = 'QUATERNION'
    a = pb.bone.matrix_local.to_3x3().inverted() @ Vector(axis)
    q = Quaternion(a.normalized(), math.radians(deg))
    pb.rotation_quaternion = (pb.rotation_quaternion @ q) if acc else q

def apply(rig, entries):
    for b, ax, d in entries: rot(rig, b, ax, d)

X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
def both(bone, ax, d, mirror_axes=(1, 2)):
    """L gets (ax,d); R gets mirrored (rotations about Y and Z flip sign across the X mirror)"""
    axR = ax
    dR = d
    if ax in (Y, Z): dR = -d
    return [(bone + '.L', ax, d), (bone + '.R', axR, dR)]

def fingers(side, curl, spread=0.0):
    out = []
    for f in range(1, 6):
        for s in (1, 2, 3):
            c = curl * (0.6 if f == 1 else 1.0) * (0.8 if s == 1 else 1.0)
            out.append(('finger%d-%d.%s' % (f, s, side), X, c))
    return out

def arms_down(d=36):
    return [('upperarm01.L', Y, d), ('upperarm01.R', Y, -d)]

def idle(t=0.0, breath=1.0):
    b = math.sin(t * 2 * math.pi * 0.26) * breath
    e = arms_down(36) + [('lowerarm01.L', X, -8), ('lowerarm01.R', X, -8)]
    e += [('spine03', X, 0.6 * b), ('spine02', X, 0.4 * b), ('neck01', X, -0.5 * b)]
    e += fingers('L', 12) + fingers('R', 12)
    return e

def hunch(k=1.0):
    """zombie base posture"""
    e = [('spine05', X, 4 * k), ('spine04', X, 5 * k), ('spine03', X, 6 * k), ('spine02', X, 4 * k), ('spine01', X, 2 * k),
         ('neck01', X, 4 * k), ('neck02', X, 2 * k), ('head', X, -16 * k), ('head', Y, 10 * k), ('head', Z, 5 * k)]
    e += [('upperarm01.L', Y, 30), ('upperarm01.R', Y, -26), ('upperarm01.L', X, 18 * k), ('upperarm01.R', X, 26 * k),
          ('lowerarm01.L', X, -28 * k), ('lowerarm01.R', X, -16 * k), ('clavicle.L', Z, 6), ('clavicle.R', Z, -8)]
    e += fingers('L', 30 * k) + fingers('R', 20 * k)
    e += [('upperleg01.L', X, -8 * k), ('upperleg01.R', X, -4 * k), ('lowerleg01.L', X, 14 * k), ('lowerleg01.R', X, 8 * k)]
    return e

def shamble(t, k=1.0, speed=0.55):
    """walk cycle (no root motion here; caller moves the root at ~stride*speed). t in seconds."""
    ph = t * speed * 2 * math.pi
    s = math.sin(ph); c = math.cos(ph)
    e = hunch(k)
    e += [('upperleg01.L', X, -24 * s), ('upperleg01.R', X, 24 * s),
          ('lowerleg01.L', X, 22 * max(0, c) + 6), ('lowerleg01.R', X, 22 * max(0, -c) + 6),
          ('foot.L', X, 8 * s), ('foot.R', X, -8 * s),
          ('spine03', Z, 5 * s), ('spine01', Y, 3 * c), ('head', Z, -4 * s), ('head', Y, 3 * math.sin(ph * 0.5 + 1)),
          ('upperarm01.L', X, 10 * s), ('upperarm01.R', X, -8 * s)]
    return e, abs(c)   # second value ~ vertical bob phase

def foot_drop(rig):
    """lowest point of the feet in world space (to plant the character)"""
    zs = []
    for n in ('foot.L', 'foot.R', 'toe1-1.L', 'toe1-1.R'):
        pb = rig.pose.bones.get(n)
        if pb: zs += [(rig.matrix_world @ pb.head).z, (rig.matrix_world @ pb.tail).z]
    return min(zs) if zs else 0.0
