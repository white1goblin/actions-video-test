# zmocap.py — plays retargeted CMU mocap clips (mocap/*.npz, made by build/retarget.py) on the MPFB rigs.
# Mocap: CMU Graphics Lab Motion Capture Database (mocap.cs.cmu.edu, "free for use in research and commercial projects"),
# BVH conversion by B. Hahne / cgspeed (no added restrictions). Acknowledgement text: "The data used in this project was
# obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217."
import os, math
import numpy as np
from mathutils import Matrix, Vector, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__))
_cache = {}
def load(name):
    if name not in _cache:
        d = np.load(os.path.join(HERE, 'mocap', name + '.npz'))
        _cache[name] = dict(bones=[str(b) for b in d['bones']], q=d['q'], root=d['root'], fps=float(d['fps']), feet=d['feet'], hips=d['hips'], face0=float(d['face0']) if 'face0' in d else 0.0)
    return _cache[name]
def nframes(clip): return clip['q'].shape[0]
def _slerp(a, b, u):
    qa = Quaternion(a); qb = Quaternion(b)
    return qa.slerp(qb, u)
def pose(rig, clip, t, extra=None):
    """set matrix_basis of every bone from clip at time t (s, clamped). extra: zpose entries layered on top."""
    f = max(0.0, min(t * clip['fps'], nframes(clip) - 1.0001)); i = int(f); u = f - i
    q = clip['q']; r = clip['root']
    for j, n in enumerate(clip['bones']):
        pb = rig.pose.bones.get(n)
        if pb is None: continue
        pb.rotation_mode = 'QUATERNION'
        pb.rotation_quaternion = _slerp(q[i, j], q[i + 1, j], u)
        pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    rb = rig.pose.bones['root']; rb.location = Vector(r[i] * (1 - u) + r[i + 1] * u)
    if extra:
        import zpose as P
        for b, ax, d in extra: P.rot(rig, b, ax, d)
def heading(clip):
    d = clip['hips'][-1] - clip['hips'][0]
    return math.atan2(d[0], -d[1])     # 0 = clip walks along the character's facing (-Y)
def place(rig, clip, pos, face_dir, floor_z=0.0, align='travel', yaw_off=0.0):
    """rig at pos. align='travel': the clip's net travel is turned onto face_dir (walks/runs);
    align='face': the body's facing at the clip's first frame is turned onto face_dir (talk/idle).
    floor: the clip's lowest foot point over the whole clip lands on floor_z (one constant offset, no per-frame bob)."""
    a = math.atan2(face_dir[0], -face_dir[1]) + math.radians(yaw_off)
    if align in ('travel', True): a -= heading(clip)
    elif align == 'face': a -= clip['face0']
    lowest = float(clip['feet'][:, :, 2].min())
    rig.matrix_world = Matrix.Translation((pos[0], pos[1], floor_z - lowest + 0.004)) @ Matrix.Rotation(a, 4, 'Z')
    return a
