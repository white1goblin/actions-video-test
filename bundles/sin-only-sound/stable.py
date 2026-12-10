# stable.py — shot table for 'Only Sound' (pure python, no bpy)
# ------------------------------------------------------------------ shot table: (id, scene, frames, set)
SHOTS = [
    ('s01', 1, 144, 'L'), ('s02', 1, 168, 'L'), ('s03', 1, 96, 'L'), ('card1', 1, 72, None),
    ('s04', 2, 120, 'B'), ('s05', 2, 192, 'B'), ('s06', 2, 144, 'B'),
    ('s07', 3, 144, 'E'), ('s08', 3, 120, 'E'), ('s09', 3, 168, 'E'),
    ('s10', 4, 120, 'E'), ('s11', 4, 96, 'E'), ('s12', 4, 96, 'E'), ('s13', 4, 144, 'E'),
    ('s14', 5, 144, 'S'), ('s15', 5, 168, 'S'), ('s16', 5, 144, 'S'),
    ('s17', 6, 120, 'S'), ('s18', 6, 96, 'S'), ('s19', 6, 144, 'S'),
    ('s20', 7, 120, 'L'), ('s21', 7, 144, 'L'), ('s22', 7, 168, 'L'), ('s23', 7, 120, 'L'),
    ('s24', 8, 120, 'V'), ('s25', 8, 120, 'V'), ('s26', 8, 144, 'V'),
    ('s27', 9, 120, 'R'), ('s28', 9, 120, 'R'), ('s29', 9, 120, 'R'),
    ('s30', 10, 144, 'R'), ('s31', 10, 96, 'R'), ('card2', 10, 144, None),
]
START = {}; _acc = 0
for _id, _sc, _n, _st in SHOTS: START[_id] = _acc; _acc += _n
TOTAL = _acc
CLOCK = {7: '3:22', 8: '3:28', 9: '3:31', 10: '3:32'}
def shot_of(f):
    for sid, scn, n, st in SHOTS:
        if START[sid] <= f < START[sid] + n: return sid
    return None
def shot_info(sid):
    for s in SHOTS:
        if s[0] == sid: return s
