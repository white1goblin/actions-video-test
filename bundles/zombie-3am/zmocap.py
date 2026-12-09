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

# ---------------------------------------------------------------- seamless loops (full film): best cycle + crossfaded seam + accumulated root
_loops = {}
def loopinfo(clip, key):
    if key in _loops: return _loops[key]
    q = clip['q']; n = q.shape[0]; best = (1e9, 6, n - 8)
    for a in range(6, max(7, n // 3)):
        for P in range(int(n * 0.45), n - a):
            d = np.abs(np.sum(q[a] * q[a + P], axis=1)).clip(0, 1)
            c = float(np.mean(np.arccos(d)))
            if c < best[0]: best = (c, a, P)
    _loops[key] = best[1:]; print('LOOP', key, 'a', best[1], 'P', best[2], 'err', round(best[0], 3), flush=True)
    return _loops[key]
def _qset(clip, fi):
    q = clip['q']; n = q.shape[0]; fi = max(0.0, min(fi, n - 1.0001)); i = int(fi); u = fi - i
    out = []
    for j in range(q.shape[1]):
        a = q[i, j]; b = q[i + 1, j]
        if np.dot(a, b) < 0: b = -b
        v = a * (1 - u) + b * u; out.append(v / np.linalg.norm(v))
    r = clip['root']; root = r[i] * (1 - u) + r[i + 1] * u
    return np.array(out), root
def loop_sample(clip, key, t):
    """(quats, root) at time t (s) of a seamless loop of clip"""
    a, P = loopinfo(clip, key); u = t * clip['fps']
    if u < a + P:
        q, r = _qset(clip, u)
        k = 0; loc = u
    else:
        k = int((u - a) // P); loc = a + (u - a) - k * P
        q, r = _qset(clip, loc)
    BL = 6.0
    if loc > a + P - BL and loc - P >= 0:      # crossfade the seam toward the loop start
        w = (loc - (a + P - BL)) / BL; w = w * w * (3 - 2 * w)
        q2, r2 = _qset(clip, loc - P)
        d = np.sum(q * q2, axis=1, keepdims=True); q2 = np.where(d < 0, -q2, q2)
        q = q * (1 - w) + q2 * w; q /= np.linalg.norm(q, axis=1, keepdims=True)
        r2 = r2 + (clip['root'][a + P] - clip['root'][a])
        r = r * (1 - w) + r2 * w
    dr = clip['root'][a + P] - clip['root'][a]; dr = np.array([dr[0], dr[1], 0.0])
    return q, r + k * dr
def apply_q(rig, clip, q, root, extra=None):
    for j, n in enumerate(clip['bones']):
        pb = rig.pose.bones.get(n)
        if pb is None: continue
        pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = Quaternion(q[j]); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    rig.pose.bones['root'].location = Vector(root)
    if extra:
        import zpose as P
        for b, ax, d in extra: P.rot(rig, b, ax, d)
def pose_loop(rig, clip, key, t, extra=None):
    q, r = loop_sample(clip, key, t); apply_q(rig, clip, q, r, extra)
def blend(rig, clip, qa, ra, qb, rb, w, extra=None):
    d = np.sum(qa * qb, axis=1, keepdims=True); qb = np.where(d < 0, -qb, qb)
    q = qa * (1 - w) + qb * w; q /= np.linalg.norm(q, axis=1, keepdims=True)
    apply_q(rig, clip, q, ra * (1 - w) + rb * w, extra)
