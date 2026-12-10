# sbase.py — "Only Sound" (sin-only-sound): realistic base scene for Blender 4.3 Cycles.
# Render settings, PBR material library, mesh helpers, camera, POV hands (hand.npz rig) with real skin + knit sleeves,
# phone prop, braid strands, text. No toon shading anywhere.
import bpy, os, sys, math
import numpy as np
from mathutils import Matrix, Vector, Quaternion, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pov_motion as M

CFG = dict(SAMP=int(os.environ.get('SAMP', '64')), RX=int(os.environ.get('RX', '1280')), RY=int(os.environ.get('RY', '720')),
           EXPO=float(os.environ.get('EXPO', '0.0')), LOOK=os.environ.get('LOOK', 'AgX - Medium High Contrast'))

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)

# ------------------------------------------------------------------ render settings
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
cy = sc.cycles; cy.device = 'CPU'; cy.samples = CFG['SAMP']; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.015
cy.max_bounces = 6; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 4; cy.volume_bounces = 0
cy.transparent_max_bounces = 24; cy.use_denoising = os.environ.get('DENOISE', '1') == '1'
try: cy.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
try: cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
except Exception: pass
try: cy.denoising_prefilter = 'ACCURATE'
except Exception: pass
cy.sample_clamp_indirect = 6.0; cy.blur_glossy = 0.5
cy.seed = 11; cy.caustics_reflective = False; cy.caustics_refractive = False
try: cy.use_light_tree = True
except Exception: pass
sc.render.resolution_x = CFG['RX']; sc.render.resolution_y = CFG['RY']; sc.render.resolution_percentage = 100
sc.render.fps = 24
sc.render.use_motion_blur = os.environ.get('MBLUR', '0') == '1'; sc.render.motion_blur_shutter = 0.5
sc.view_settings.view_transform = 'AgX'
try: sc.view_settings.look = CFG['LOOK']
except Exception: pass
sc.view_settings.exposure = CFG['EXPO']
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.color_depth = '8'
sc.render.film_transparent = False
WORLD = bpy.data.worlds.new('W'); sc.world = WORLD; WORLD.use_nodes = True
WBG = WORLD.node_tree.nodes['Background']; WBG.inputs[0].default_value = (0.002, 0.0025, 0.004, 1); WBG.inputs[1].default_value = 1.0

# ------------------------------------------------------------------ node helpers
def node(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items():
        if k in n.inputs: n.inputs[k].default_value = v
        else: setattr(n, k, v)
    return n
def link(nt, a, b): nt.links.new(a, b)
def _in(nt, n, i, v):
    if hasattr(v, 'is_output') or hasattr(v, 'links'): link(nt, v, n.inputs[i])
    else: n.inputs[i].default_value = v
def mth(nt, op, a, b=None, c=None, clamp=False):
    n = nt.nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
    _in(nt, n, 0, a)
    if b is not None: _in(nt, n, 1, b)
    if c is not None: _in(nt, n, 2, c)
    return n.outputs[0]
def mixc(nt, fac, a, b, blend='MIX'):
    n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = blend
    _in(nt, n, 0, fac); _in(nt, n, 6, a if not isinstance(a, tuple) or len(a) == 4 else (*a, 1)); _in(nt, n, 7, b if not isinstance(b, tuple) or len(b) == 4 else (*b, 1))
    return n.outputs[2]
def ramp(nt, fac, stops):
    r = nt.nodes.new('ShaderNodeValToRGB'); el = r.color_ramp.elements
    while len(el) < len(stops): el.new(0.5)
    for e, (p, c) in zip(el, stops):
        e.position = p; e.color = (*c, 1) if len(c) == 3 else c
    link(nt, fac, r.inputs[0]); return r.outputs[0]
def noise(nt, vec, scale, detail=4.0, rough=0.55, dist=0.0, out='Fac'):
    n = node(nt, 'ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale; n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = rough; n.inputs['Distortion'].default_value = dist
    if vec is not None: link(nt, vec, n.inputs['Vector'])
    return n.outputs[out]
def texco(nt, kind='Object'):
    return node(nt, 'ShaderNodeTexCoord').outputs[kind]
def val(nt, name, v=0.0):
    n = node(nt, 'ShaderNodeValue'); n.name = name; n.label = name; n.outputs[0].default_value = v; return n.outputs[0]
def set_value(name, v):
    for m in bpy.data.materials:
        if m.node_tree and name in m.node_tree.nodes: m.node_tree.nodes[name].outputs[0].default_value = v

MAT = {}
def pbr(name, base=(0.5, 0.5, 0.5), base_fn=None, rough=0.6, rough_fn=None, spec=0.5, metal=0.0, bump_fn=None, bump=0.3, bump_dist=0.003,
        sheen=0.0, sss=0.0, sss_rad=(1.0, 0.4, 0.25), sss_scale=0.005, emit=None, emit_fn=None, emit_strength=1.0, alpha_fn=None, coat=0.0, trans=0.0, ior=1.45):
    """physically based surface. *_fn(nt) -> socket"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    pb = node(nt, 'ShaderNodeBsdfPrincipled')
    if base_fn: link(nt, base_fn(nt), pb.inputs['Base Color'])
    else: pb.inputs['Base Color'].default_value = (*base, 1)
    if rough_fn: link(nt, rough_fn(nt), pb.inputs['Roughness'])
    else: pb.inputs['Roughness'].default_value = rough
    pb.inputs['Specular IOR Level'].default_value = spec; pb.inputs['Metallic'].default_value = metal; pb.inputs['IOR'].default_value = ior
    if sheen: pb.inputs['Sheen Weight'].default_value = sheen; pb.inputs['Sheen Roughness'].default_value = 0.5
    if sss:
        pb.inputs['Subsurface Weight'].default_value = sss; pb.inputs['Subsurface Radius'].default_value = sss_rad; pb.inputs['Subsurface Scale'].default_value = sss_scale
        try: pb.subsurface_method = 'RANDOM_WALK_SKIN'
        except Exception: pass
    if coat: pb.inputs['Coat Weight'].default_value = coat; pb.inputs['Coat Roughness'].default_value = 0.05
    if trans: pb.inputs['Transmission Weight'].default_value = trans
    if bump_fn:
        bp = node(nt, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = bump_dist
        link(nt, bump_fn(nt), bp.inputs['Height']); link(nt, bp.outputs['Normal'], pb.inputs['Normal'])
    if emit_fn: link(nt, emit_fn(nt), pb.inputs['Emission Color']); pb.inputs['Emission Strength'].default_value = emit_strength
    elif emit: pb.inputs['Emission Color'].default_value = (*emit, 1); pb.inputs['Emission Strength'].default_value = emit_strength
    if alpha_fn: link(nt, alpha_fn(nt), pb.inputs['Alpha'])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, pb.outputs[0], o.inputs['Surface'])
    MAT[name] = m
    return m
def emit_mat(name, col, strength=1.0, col_fn=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    em = node(nt, 'ShaderNodeEmission'); em.name = 'Emission'; em.inputs['Strength'].default_value = strength
    if col_fn: link(nt, col_fn(nt), em.inputs['Color'])
    else: em.inputs['Color'].default_value = (*col, 1)
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, em.outputs[0], o.inputs['Surface']); MAT[name] = m; return m

# procedural looks -------------------------------------------------------------
def grime(c1, c2, scale=1.5, lo=0.35, hi=0.75, kind='Object', streak=0.0):
    def f(nt):
        v = texco(nt, kind)
        if streak:   # vertical run-down streaks (stretch noise along z)
            mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 1.0, 1.0 / (1 + streak * 6)); link(nt, v, mp.inputs['Vector']); v = mp.outputs['Vector']
        n = noise(nt, v, scale, 8, 0.6)
        n2 = noise(nt, v, scale * 9, 4, 0.5)
        x = mth(nt, 'ADD', mth(nt, 'MULTIPLY', n, 0.8), mth(nt, 'MULTIPLY', n2, 0.2))
        return ramp(nt, x, [(lo, c1), (hi, c2)])
    return f
def rough_var(lo, hi, scale=4.0):
    def f(nt):
        r = node(nt, 'ShaderNodeMapRange'); link(nt, noise(nt, texco(nt), scale, 6), r.inputs[0])
        r.inputs[3].default_value = lo; r.inputs[4].default_value = hi; return r.outputs[0]
    return f
def tiles(c_tile, c_grout, scale=4.0, var=0.12, kind='Object', dirt=0.25, axes='xy', mortar=0.012):
    """square ceramic tiles (per-tile tone variation, grout lines, grime in the grout)"""
    def f(nt):
        v = texco(nt, kind)
        if axes != 'xy':
            sp = node(nt, 'ShaderNodeSeparateXYZ'); link(nt, v, sp.inputs[0]); cm = node(nt, 'ShaderNodeCombineXYZ')
            a, b = axes; link(nt, sp.outputs[a.upper()], cm.inputs[0]); link(nt, sp.outputs[b.upper()], cm.inputs[1]); v = cm.outputs[0]
        br = node(nt, 'ShaderNodeTexBrick'); br.offset = 0.0; br.squash = 1.0
        br.inputs['Scale'].default_value = scale; br.inputs['Mortar Size'].default_value = mortar; br.inputs['Brick Width'].default_value = 1.0; br.inputs['Row Height'].default_value = 1.0
        br.inputs['Color1'].default_value = (*c_tile, 1); br.inputs['Color2'].default_value = (*[c * (1 - var) for c in c_tile], 1)
        br.inputs['Mortar'].default_value = (*c_grout, 1); br.inputs['Mortar Smooth'].default_value = 0.2
        link(nt, v, br.inputs['Vector'])
        g = noise(nt, v, 2.0, 6); gm = ramp(nt, g, [(0.3, (1, 1, 1)), (0.8, (1 - dirt, 1 - dirt * 1.05, 1 - dirt * 1.15))])
        return mixc(nt, 1.0, br.outputs['Color'], gm, 'MULTIPLY')
    return f
def tiles_bump(scale=4.0, kind='Object', mortar=0.012):
    def f(nt):
        br = node(nt, 'ShaderNodeTexBrick'); br.offset = 0.0; br.inputs['Scale'].default_value = scale; br.inputs['Mortar Size'].default_value = mortar
        br.inputs['Brick Width'].default_value = 1.0; br.inputs['Row Height'].default_value = 1.0; br.inputs['Mortar Smooth'].default_value = 0.3
        link(nt, texco(nt, kind), br.inputs['Vector']); return mth(nt, 'SUBTRACT', 1.0, br.outputs['Fac'])
    return f
def wood(c1, c2, scale=3.0, stretch=(1, 1, 8)):
    def f(nt):
        mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = stretch; link(nt, texco(nt), mp.inputs['Vector'])
        w = node(nt, 'ShaderNodeTexWave'); w.wave_type = 'RINGS'; w.inputs['Scale'].default_value = scale; w.inputs['Distortion'].default_value = 6.0; w.inputs['Detail'].default_value = 3
        link(nt, mp.outputs['Vector'], w.inputs['Vector'])
        return ramp(nt, mth(nt, 'ADD', mth(nt, 'MULTIPLY', w.outputs['Fac'], 0.7), mth(nt, 'MULTIPLY', noise(nt, mp.outputs['Vector'], 12, 4), 0.3)), [(0.2, c1), (0.85, c2)])
    return f
def knit_bump(scale=180.0):
    """stockinette knit: interlocking V columns (object space)"""
    def f(nt):
        v = texco(nt); sp = node(nt, 'ShaderNodeSeparateXYZ'); link(nt, v, sp.inputs[0])
        a = mth(nt, 'ARCTAN2', sp.outputs['Y'], sp.outputs['X'])
        col = mth(nt, 'MULTIPLY', a, scale / 12.0)                       # stitch columns around the tube
        row = mth(nt, 'MULTIPLY', sp.outputs['Z'], scale * 0.6)
        vs = mth(nt, 'ADD', row, mth(nt, 'ABSOLUTE', mth(nt, 'SUBTRACT', mth(nt, 'FRACT', col), 0.5)))
        s = mth(nt, 'SINE', mth(nt, 'MULTIPLY', vs, 6.283))
        c = mth(nt, 'SINE', mth(nt, 'MULTIPLY', col, 6.283))
        return mth(nt, 'ADD', mth(nt, 'MULTIPLY', mth(nt, 'ABSOLUTE', s), 0.6), mth(nt, 'MULTIPLY', mth(nt, 'ABSOLUTE', c), 0.4))
    return f
def knit_flat_bump(scale=300.0, kind='Object'):
    def f(nt):
        v = texco(nt, kind); sp = node(nt, 'ShaderNodeSeparateXYZ'); link(nt, v, sp.inputs[0])
        col = mth(nt, 'MULTIPLY', sp.outputs['X'], scale); row = mth(nt, 'MULTIPLY', sp.outputs['Z'], scale * 0.75)
        vs = mth(nt, 'ADD', row, mth(nt, 'ABSOLUTE', mth(nt, 'SUBTRACT', mth(nt, 'FRACT', col), 0.5)))
        return mth(nt, 'ABSOLUTE', mth(nt, 'SINE', mth(nt, 'MULTIPLY', vs, 6.283)))
    return f

# ------------------------------------------------------------------ mesh helpers
def mesh_obj(name, V, F, mat=None, smooth=False, coll=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update()
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    o = bpy.data.objects.new(name, me); (coll or sc.collection).objects.link(o)
    if mat: me.materials.append(mat)
    return o
def box(name, x0, x1, y0, y1, z0, z1, mat, bevel=0.004, coll=None):
    V = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = mesh_obj(name, V, F, mat, coll=coll)
    if bevel:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'ANGLE'; b.harden_normals = False
        o.data.polygons.foreach_set('use_smooth', [True] * 6)
    return o
def boxc(name, c, s, mat, bevel=0.004, rot=0.0, coll=None):
    o = box(name, -s[0] / 2, s[0] / 2, -s[1] / 2, s[1] / 2, -s[2] / 2, s[2] / 2, mat, bevel, coll)
    o.location = c; o.rotation_euler = (0, 0, math.radians(rot)); return o
def cyl(name, r, h, mat, n=32, center=(0, 0, 0), axis='Z', r1=None, cap=True, smooth=True, coll=None):
    r1 = r if r1 is None else r1
    V = []; F = []
    for j, (rr, z) in enumerate(((r, -h / 2), (r1, h / 2))):
        for k in range(n): a = 2 * math.pi * k / n; V.append((rr * math.cos(a), rr * math.sin(a), z))
    for k in range(n): F.append((k, (k + 1) % n, n + (k + 1) % n, n + k))
    if cap: F.append(tuple(range(n - 1, -1, -1))); F.append(tuple(range(n, 2 * n)))
    o = mesh_obj(name, V, F, mat, smooth, coll)
    if axis == 'X': o.rotation_euler = (0, math.radians(90), 0)
    elif axis == 'Y': o.rotation_euler = (math.radians(90), 0, 0)
    o.location = center
    if smooth and cap:
        e = o.modifiers.new('ws', 'WEIGHTED_NORMAL') if False else None
        for p in o.data.polygons:
            if len(p.vertices) > 4: p.use_smooth = False
    return o
def tube(name, pts, radii, mat, n=12, coll=None, smooth=True):
    """sweep a circle along a polyline"""
    pts = [Vector(p) for p in pts]; V = []; F = []
    up = Vector((0, 0, 1))
    for i, p in enumerate(pts):
        d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
        a = d.cross(up if abs(d.dot(up)) < 0.95 else Vector((1, 0, 0))).normalized(); b = d.cross(a)
        r = radii[i] if hasattr(radii, '__len__') else radii
        for k in range(n):
            t = 2 * math.pi * k / n; V.append(p + (a * math.cos(t) + b * math.sin(t)) * r)
    for i in range(len(pts) - 1):
        for k in range(n): F.append((i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k))
    return mesh_obj(name, V, F, mat, smooth, coll)
def plane(name, corners, mat, coll=None):
    return mesh_obj(name, corners, [(0, 1, 2, 3)], mat, coll=coll)
def uvplane(name, w, h, mat, coll=None):
    me = bpy.data.meshes.new(name); me.from_pydata([(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new(); 
    for i, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[i].uv = c
    o = bpy.data.objects.new(name, me); (coll or sc.collection).objects.link(o); me.materials.append(mat); return o
def text(name, s, size, mat, loc, rot=(90, 0, 0), extrude=0.0, align='CENTER', font=None, coll=None):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = s; cu.size = size; cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = extrude
    if font and os.path.exists(font): cu.font = bpy.data.fonts.load(font)
    o = bpy.data.objects.new(name, cu); (coll or sc.collection).objects.link(o); cu.materials.append(mat)
    o.location = loc; o.rotation_euler = [math.radians(a) for a in rot]; return o
def displace(o, strength=0.01, scale=0.3, sub=2):
    s = o.modifiers.new('sub', 'SUBSURF'); s.levels = sub; s.render_levels = sub; s.subdivision_type = 'SIMPLE'
    t = bpy.data.textures.new(o.name + '_dt', 'CLOUDS'); t.noise_scale = scale
    d = o.modifiers.new('disp', 'DISPLACE'); d.texture = t; d.strength = strength; d.texture_coords = 'GLOBAL'; return o
def vis(o, camera=True, diffuse=True, glossy=True, transmission=True, shadow=True):
    for a, v in (('visible_camera', camera), ('visible_diffuse', diffuse), ('visible_glossy', glossy), ('visible_transmission', transmission), ('visible_shadow', shadow)):
        try: setattr(o, a, v)
        except Exception: pass

# ------------------------------------------------------------------ lights
def light(name, kind, color, energy, size=0.0, loc=(0, 0, 0), spot=None, shadow=True):
    ld = bpy.data.lights.new(name, kind); ld.color = color; ld.energy = energy
    if kind in ('POINT', 'SPOT'): ld.shadow_soft_size = size
    if kind == 'AREA': ld.size = size if size else 0.5
    if kind == 'SUN': ld.angle = math.radians(size or 1.0)
    if kind == 'SPOT' and spot: ld.spot_size = math.radians(spot[0]); ld.spot_blend = spot[1]
    try: ld.use_shadow = shadow
    except Exception: pass
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    try: o.visible_camera = False
    except Exception: pass
    return o
def aim(o, direction):
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector(direction).to_track_quat('-Z', 'Y')
def aim_at(o, target):
    aim(o, Vector(target) - o.location)

# ------------------------------------------------------------------ camera
CAM_D = bpy.data.cameras.new('cam'); CAM = bpy.data.objects.new('cam', CAM_D); sc.collection.objects.link(CAM); sc.camera = CAM
CAM_D.lens = 24; CAM_D.sensor_width = 36; CAM_D.clip_start = 0.012; CAM_D.clip_end = 400
CAM_D.dof.use_dof = True; CAM_D.dof.aperture_fstop = 2.8; CAM_D.dof.focus_distance = 1.0
try: CAM_D.dof.aperture_blades = 7
except Exception: pass
def focus(d, fstop=2.8):
    CAM_D.dof.focus_distance = max(0.03, float(d)); CAM_D.dof.aperture_fstop = fstop
def yaw_pitch_matrix(pos, yaw, pitch, roll=0.0):
    """Blender camera world matrix. yaw 0 looks +Y, positive yaw turns left (CCW from above); pitch up positive."""
    R = Matrix.Rotation(math.radians(yaw), 4, 'Z') @ Matrix.Rotation(math.radians(90 + pitch), 4, 'X') @ Matrix.Rotation(math.radians(roll), 4, 'Z')
    return Matrix.Translation(Vector(pos)) @ R
def look_dir(yaw, pitch):
    y, p = math.radians(yaw), math.radians(pitch)
    return Vector((-math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)))
def yaw_of(d):
    return math.degrees(math.atan2(-d[0], d[1]))
def pitch_of(d):
    d = Vector(d); return math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))

# ------------------------------------------------------------------ human head motion (camera = her eyes)
_hn = [M.Noise(301 + k) for k in range(12)]
def micro(T, amp):
    """handheld/standing micro motion: slow drift + physiological tremor. returns (dyaw, dpitch, droll, dpos)"""
    dy = amp * (0.55 * M.fbm(_hn[0], T, 0.25) + 0.12 * M.fbm(_hn[1], T, 1.6) + 0.04 * _hn[8](T, 9.0))
    dp = amp * (0.45 * M.fbm(_hn[2], T, 0.22) + 0.10 * M.fbm(_hn[3], T, 1.4) + 0.04 * _hn[9](T, 8.0))
    dr = amp * (0.35 * M.fbm(_hn[4], T, 0.18) + 0.06 * M.fbm(_hn[5], T, 1.0))
    dpos = Vector((0.003 * amp * M.fbm(_hn[6], T, 0.3), 0.003 * amp * M.fbm(_hn[7], T, 0.3), 0.003 * amp * M.fbm(_hn[10], T, 0.25)))
    return dy, dp, dr, dpos
def breath(T, rate=0.28, amp=1.0):
    return amp * math.sin(2 * math.pi * rate * T)
def run_shake(T, k):
    """real running shake on top of the mocap bob: impacts at foot strikes + high-frequency jitter"""
    if k <= 0: return 0.0, 0.0, 0.0, Vector()
    ph = T * 2.7 * 2 * math.pi
    imp = max(0.0, math.sin(ph)) ** 8
    dy = k * (1.6 * _hn[11](T, 7.0) + 0.8 * math.sin(ph / 2))
    dp = k * (-2.2 * imp + 1.0 * _hn[8](T + 4, 11.0))
    dr = k * (1.8 * math.sin(ph / 2 + 0.4) + 0.8 * _hn[9](T + 2, 9.0))
    return dy, dp, dr, Vector((0.0, 0.0, -0.025 * k * imp))
class Look:
    """eyes lead, head follows. keys: list of (t0, yaw, pitch[, head_dur]) — at t0 the gaze target jumps;
    a fast saccade covers ~40 % within 70 ms, the head brings the rest in over head_dur (starting 90 ms later)."""
    def __init__(self, keys):
        self.keys = sorted(keys, key=lambda k: k[0])
    def __call__(self, T):
        k0 = self.keys[0]; y, p = k0[1], k0[2]
        for k in self.keys[1:]:
            t0, yy, pp = k[0], k[1], k[2]; hd = k[3] if len(k) > 3 else 0.45
            if T <= t0: break
            dy = (yy - y + 180) % 360 - 180; dp = pp - p
            w = 0.4 * M.ss(t0, t0 + 0.07, T) + 0.6 * M.ss(t0 + 0.09, t0 + 0.09 + hd, T)
            # tiny overshoot + settle of the head
            w += 0.04 * math.sin(math.pi * min(1.0, max(0.0, (T - t0 - 0.09 - hd) / 0.25))) if T > t0 + 0.09 + hd else 0.0
            y += dy * w; p += dp * w
        return y, p
class Track1:
    def __init__(self, keys): self.tr = M.Track(keys)
    def __call__(self, T): return float(self.tr(T))
def lerpv(a, b, w): return Vector(a) * (1 - w) + Vector(b) * w

# ------------------------------------------------------------------ POV hands (hand.npz rig) — realistic pale skin + knit sleeves
HD = np.load(os.path.join(HERE, 'hand.npz'))
def hand_skin():
    m = bpy.data.materials.new('handskin'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    rest = node(nt, 'ShaderNodeAttribute', attribute_name='rest').outputs['Vector']          # cm, hand rest space
    nail = node(nt, 'ShaderNodeAttribute', attribute_name='nail').outputs['Fac']
    oi = node(nt, 'ShaderNodeObjectInfo')
    rc = node(nt, 'ShaderNodeVectorMath'); rc.operation = 'ADD'; link(nt, rest, rc.inputs[0])
    cm_ = node(nt, 'ShaderNodeCombineXYZ'); link(nt, mth(nt, 'MULTIPLY', oi.outputs['Random'], 37.0), cm_.inputs[0]); link(nt, cm_.outputs[0], rc.inputs[1]); rc = rc.outputs[0]
    pale = lin('#efcfc0'); warm = lin('#e2ab98'); blue = lin('#d8c4c6')
    blot = noise(nt, rc, 0.45, 5, 0.55)
    base = ramp(nt, blot, [(0.32, pale), (0.55, (pale[0] * 0.97, pale[1] * 0.95, pale[2] * 0.95)), (0.78, warm)])
    # faint bluish veins on the back of the hand / wrist (pale skin)
    vo = node(nt, 'ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 0.42
    mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 0.3, 1.0); link(nt, rc, mp.inputs['Vector'])
    dn = node(nt, 'ShaderNodeVectorMath'); dn.operation = 'ADD'; link(nt, mp.outputs['Vector'], dn.inputs[0]); link(nt, noise(nt, rc, 0.5, 3, out='Color'), dn.inputs[1])
    link(nt, dn.outputs[0], vo.inputs['Vector'])
    vein = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MULTIPLY', vo.outputs['Distance'], 30.0), clamp=True), 0.22)
    base = mixc(nt, vein, base, blue)
    # moles: sparse small dark-brown dots
    mv = node(nt, 'ShaderNodeTexVoronoi'); mv.inputs['Scale'].default_value = 0.55; link(nt, rc, mv.inputs['Vector'])
    pick = mth(nt, 'GREATER_THAN', node_sep_r(nt, mv.outputs['Color']), 0.86)
    mole = mth(nt, 'MULTIPLY', pick, mth(nt, 'LESS_THAN', mv.outputs['Distance'], 0.045))
    base = mixc(nt, mth(nt, 'MULTIPLY', mole, 0.85), base, lin('#5a3428'))
    # knuckle / fingertip redness
    kr = mth(nt, 'MULTIPLY', noise(nt, rc, 1.6, 3), 0.25)
    base = mixc(nt, kr, base, lin('#d99482'))
    base = mixc(nt, mth(nt, 'GREATER_THAN', nail, 0.45), base, lin('#e8bcb2'))
    pb = node(nt, 'ShaderNodeBsdfPrincipled')
    link(nt, base, pb.inputs['Base Color'])
    link(nt, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', 1.0, mth(nt, 'GREATER_THAN', nail, 0.3)), 0.32), pb.inputs['Subsurface Weight']); pb.inputs['Subsurface Radius'].default_value = (1.0, 0.36, 0.2); pb.inputs['Subsurface Scale'].default_value = 0.0045
    try: pb.subsurface_method = 'RANDOM_WALK_SKIN'
    except Exception: pass
    rr = node(nt, 'ShaderNodeMapRange'); link(nt, noise(nt, rc, 2.5, 4), rr.inputs[0]); rr.inputs[3].default_value = 0.42; rr.inputs[4].default_value = 0.6
    nr = node(nt, 'ShaderNodeMapRange'); link(nt, nail, nr.inputs[0]); nr.inputs[1].default_value = 0.45; nr.inputs[2].default_value = 0.55
    nr.inputs[3].default_value = 0.0; nr.inputs[4].default_value = 1.0
    rough = mixc(nt, nr.outputs[0], rr.outputs[0], (0.5, 0.5, 0.5))   # nails: satin, not mirror (screen glare blew them out)
    link(nt, node_sep_r(nt, rough), pb.inputs['Roughness'])
    pb.inputs['Specular IOR Level'].default_value = 0.4
    # pores + fine wrinkles
    pz = noise(nt, rc, 60.0, 2); wz = node(nt, 'ShaderNodeTexWave'); wz.inputs['Scale'].default_value = 3.0; wz.inputs['Distortion'].default_value = 4.0
    link(nt, rc, wz.inputs['Vector'])
    h = mth(nt, 'ADD', mth(nt, 'MULTIPLY', pz, 0.6), mth(nt, 'MULTIPLY', wz.outputs['Fac'], 0.4))
    bp = node(nt, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.12; bp.inputs['Distance'].default_value = 0.0004
    link(nt, h, bp.inputs['Height']); link(nt, bp.outputs['Normal'], pb.inputs['Normal'])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, pb.outputs[0], o.inputs['Surface'])
    MAT['handskin'] = m; return m
def node_sep_r(nt, col):
    s = node(nt, 'ShaderNodeSeparateColor'); link(nt, col, s.inputs[0]); return s.outputs[0]
SKIN = hand_skin()
KNIT = pbr('knit', base_fn=grime(lin('#2f2f32'), lin('#28282b'), 3.0, 0.3, 0.8), rough=0.95, spec=0.15, sheen=0.22, bump_fn=knit_bump(160), bump=0.55, bump_dist=0.002)
def build_arm(name):
    V = HD['V'].astype(float) * 0.01; F = HD['F']
    me = bpy.data.meshes.new(name + '_mesh'); me.from_pydata(V.tolist(), [], F.tolist()); me.update()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    for an in ('nail', 'vmask', 'grow'):
        at = me.attributes.new(an, 'FLOAT', 'POINT'); at.data.foreach_set('value', HD[an].astype(np.float32))
    at = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', HD['V'].astype(np.float32).ravel())
    ad = bpy.data.armatures.new(name + '_arm'); arm = bpy.data.objects.new(name + '_rig', ad); sc.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm; arm.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
    names = [str(x) for x in HD['bnames']]; pars = [str(x) for x in HD['bpar']]
    for n, h, t, u in zip(names, HD['bhead'], HD['btail'], HD['bup']):
        eb = ad.edit_bones.new(n); eb.head = Vector(h * 0.01); eb.tail = Vector(t * 0.01); eb.align_roll(Vector(u))
    for n, p in zip(names, pars):
        if p: ad.edit_bones[n].parent = ad.edit_bones[p]
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in arm.pose.bones: pb.rotation_mode = 'QUATERNION'
    arm.rotation_mode = 'QUATERNION'
    ob = bpy.data.objects.new(name, me); sc.collection.objects.link(ob); ob.parent = arm
    idx = HD['Widx'].astype(int); wv = HD['Wval']
    vgs = {n: ob.vertex_groups.new(name=n) for n in names}
    q = np.round(wv * 50) / 50
    for k in range(4):
        for bi in np.unique(idx[:, k]):
            sel = idx[:, k] == bi
            for wq in np.unique(q[sel, k]):
                if wq <= 0: continue
                ids = np.nonzero(sel & (q[:, k] == wq))[0].tolist()
                vgs[names[bi]].add(ids, float(wq), 'ADD')
    md = ob.modifiers.new('arm', 'ARMATURE'); md.object = arm; md.use_deform_preserve_volume = True
    ss_ = ob.modifiers.new('sub', 'SUBSURF'); ss_.levels = 0; ss_.render_levels = 1
    ob.data.materials.append(SKIN)
    return arm, ob
ARM = {}; HMESH = {}
for s in 'RL':
    ARM[s], HMESH[s] = build_arm('arm' + s)
def sleeve_mesh(name, n=28, m=10):
    """unit sleeve tube along +Z (0..1), radius 1 at z=0 tapering, with soft folds baked in; ribbed cuff at z>0.9"""
    V = []; F = []
    rng = np.random.RandomState(len(name))
    ph = rng.uniform(0, 6.28, 4)
    for j in range(m + 1):
        z = j / m
        for k in range(n):
            a = 2 * math.pi * k / n
            fold = 0.06 * math.sin(3 * a + ph[0] + 5 * z) * math.sin(math.pi * z) + 0.04 * math.sin(5 * a + ph[1] + 9 * z)
            r = 1.0 + fold
            V.append((r * math.cos(a), r * math.sin(a), z))
    for j in range(m):
        for k in range(n): F.append((j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k))
    # dome closing the z=0 end (reads as the shoulder / elbow, never as an open tube)
    base = len(V)
    for j, (rr, zz) in enumerate(((0.85, -0.06), (0.55, -0.11), (0.0, -0.13))):
        for k in range(n):
            a = 2 * math.pi * k / n; V.append((rr * math.cos(a), rr * math.sin(a), zz))
    rings = [0, base, base + n, base + 2 * n]
    for r0, r1 in zip(rings[:-1], rings[1:]):
        for k in range(n): F.append((r1 + k, r1 + (k + 1) % n, r0 + (k + 1) % n, r0 + k))
    o = mesh_obj(name, V, F, KNIT, True); o.rotation_mode = 'QUATERNION'
    s_ = o.modifiers.new('sub', 'SUBSURF'); s_.levels = 0; s_.render_levels = 1
    return o
SLV = {s: (sleeve_mesh('slv_up' + s), sleeve_mesh('slv_fa' + s)) for s in 'RL'}
for _s in 'RL':   # the upper arm is (almost) never in her field of view: keep its shadow, hide it from the eye
    vis(SLV[_s][0], camera=False)
def place_cyl(o, a, b, r0, r1=None):
    a = Vector(a); b = Vector(b); d = b - a; L = d.length; z = d.normalized()
    x = z.cross(Vector((0, 0, 1)) if abs(z.z) < 0.9 else Vector((1, 0, 0))).normalized(); y = z.cross(x)
    o.matrix_world = Matrix(((x.x * r0, y.x * r0, z.x * L, a.x), (x.y * r0, y.y * r0, z.y * L, a.y), (x.z * r0, y.z * r0, z.z * L, a.z), (0, 0, 0, 1)))
    if r1 is not None and 'taper' not in o:
        o['taper'] = 1
def mat4(a): return Matrix([list(r) for r in a])

# body frame: eyes sit 0.12 m forward and 0.21 m above the chest origin used by pov_motion's arm IK
EYE_OFF = Vector((0.0, 0.12, 0.21))
def body_matrix(cam_pos, body_yaw, body_pitch=0.0, body_roll=0.0):
    R = Matrix.Rotation(math.radians(body_yaw), 4, 'Z') @ Matrix.Rotation(math.radians(body_pitch), 4, 'X') @ Matrix.Rotation(math.radians(body_roll), 4, 'Y')
    o = Vector(cam_pos) - R.to_3x3() @ EYE_OFF
    return Matrix.Translation(o) @ R
DEF_P = dict(wx=0.2, wy=0.25, wz=-0.3, tw=40, fl=0, dv=0, ci=0.3, cm=0.32, cr=0.35, cp=0.4, sp=0.2, th=0.3, tha=0.4, cl=0.0, drag=0.0)
class ArmTrack:
    """keyframed arm params (pov_motion parametrisation, body frame) + physiological tremor"""
    def __init__(self, keys, side='R', tremor=1.0, seed=0):
        full = []
        for t, d in keys:
            dd = dict(d); full.append((t, dd))
        # every param needs a value at the first key
        first = dict(DEF_P); first.update(full[0][1]); full[0] = (full[0][0], first)
        self.tr = M.tracks_from(full); self.side = side; self.trem = tremor
        self.nz = [M.Noise(700 + 13 * i + seed + (0 if side == 'R' else 400)) for i in range(12)]
    def __call__(self, T, tremor=None):
        A = self.trem if tremor is None else tremor
        p = dict(DEF_P); p.update({k: float(v(T)) for k, v in self.tr.items()})
        nz = self.nz
        p['fl'] += 1.2 * A * nz[0](T, 8.5) + 1.2 * M.fbm(nz[1], T, 0.6)
        p['dv'] += 0.8 * A * nz[2](T, 9.3)
        p['tw'] += 1.6 * A * nz[3](T, 7.1) + 1.5 * M.fbm(nz[4], T, 0.4)
        for i, k in enumerate(('ci', 'cm', 'cr', 'cp')): p[k] += 0.02 * A * nz[5 + i](T, 10 + i) + 0.02 * M.fbm(nz[9], T + i, 0.5)
        p['wx'] += 0.0015 * A * nz[10](T, 7.5) + 0.003 * M.fbm(nz[1], T + 7, 0.35)
        p['wy'] += 0.0015 * A * nz[11](T, 6.9) + 0.003 * M.fbm(nz[2], T + 9, 0.3)
        p['wz'] += 0.0015 * A * nz[0](T + 3, 7.9) + 0.003 * M.fbm(nz[3], T + 5, 0.3)
        return p
def hide_arm(s, h=True):
    for o in (ARM[s], HMESH[s]) + SLV[s]: o.hide_render = h
def pose_arm(s, p, Bm):
    """Bm: body world matrix. returns hand bone world matrix"""
    hide_arm(s, False)
    A, El, Sh, Wr = M.arm_object_matrix(s, 0.0, p)
    ARM[s].matrix_world = Bm @ mat4(A)
    q = M.bone_rotations(p)
    for pb in ARM[s].pose.bones: pb.rotation_quaternion = q.get(pb.name, (1, 0, 0, 0))
    Bn = np.array(Bm)
    Ew = Vector((Bn @ np.r_[El, 1])[:3]); Sw = Vector((Bn @ np.r_[Sh, 1])[:3]); Ww = Vector((Bn @ np.r_[Wr, 1])[:3])
    dvec = (Ww - Ew).normalized(); dsh = (Ew - Sw).normalized()
    up, fa = SLV[s]
    place_cyl(up, Sw - dsh * 0.03, Ew + dvec * 0.02, 0.052)
    place_cyl(fa, Ew - dsh * 0.03, Ww - dvec * 0.035, 0.047)
    bpy.context.view_layer.update()
    return ARM[s].matrix_world @ ARM[s].pose.bones['hand'].matrix
def hand_m(s):
    return ARM[s].matrix_world @ ARM[s].pose.bones['hand'].matrix
def palm_point(s, off=(0.0, 0.05, -0.022)):
    return hand_m(s) @ Vector(off)
def solve_hand(s, p, Bm, local_axis, world_dir, keys=('tw', 'fl', 'dv'), rng=((-90, 100), (-50, 60), (-25, 25)), steps=(13, 9, 5)):
    """grid search tw/fl/dv so the hand-bone local axis points along world_dir. returns updated p"""
    best = None; wd = Vector(world_dir).normalized(); la = Vector(local_axis)
    grids = [np.linspace(a, b, n) for (a, b), n in zip(rng, steps)]
    def score(pp):
        pose_arm(s, pp, Bm); return (hand_m(s).to_3x3() @ la).normalized().dot(wd)
    import itertools
    for vals in itertools.product(*grids):
        pp = dict(p); pp.update(dict(zip(keys, vals))); sc_ = score(pp)
        if best is None or sc_ > best[0]: best = (sc_, pp)
    # refine
    pp = best[1]
    for it in range(2):
        for i, k in enumerate(keys):
            span = (rng[i][1] - rng[i][0]) / (steps[i] - 1) / (2 ** (it + 1))
            for dv in (-span, span):
                q = dict(pp); q[k] = pp[k] + dv; sq = score(q)
                if sq > best[0]: best = (sq, q); pp = q
    pose_arm(s, best[1], Bm)
    return best[1], best[0]

# ------------------------------------------------------------------ phone (rounded slab, glass screen with image + dark reflection)
PH_W, PH_H, PH_D = 0.0715, 0.150, 0.0082
def phone_screen_mat():
    m = bpy.data.materials.new('phonescreen'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    ON = val(nt, 'SCREEN_ON', 0.0)
    tx = node(nt, 'ShaderNodeTexImage'); tx.name = 'SCREEN_IMG'; link(nt, texco(nt, 'UV'), tx.inputs[0])
    em = node(nt, 'ShaderNodeEmission'); link(nt, tx.outputs['Color'], em.inputs['Color']); link(nt, mth(nt, 'MULTIPLY', ON, 0.42), em.inputs['Strength'])
    gl = node(nt, 'ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.03; gl.inputs['Color'].default_value = (0.3, 0.3, 0.32, 1)
    df = node(nt, 'ShaderNodeBsdfDiffuse'); df.inputs['Color'].default_value = (0.004, 0.004, 0.005, 1)
    fr = node(nt, 'ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.52
    f = mth(nt, 'ADD', mth(nt, 'MULTIPLY', fr.outputs[0], 0.85), 0.11, clamp=True)
    mx = node(nt, 'ShaderNodeMixShader'); link(nt, f, mx.inputs[0]); link(nt, df.outputs[0], mx.inputs[1]); link(nt, gl.outputs[0], mx.inputs[2])
    ad = node(nt, 'ShaderNodeAddShader'); link(nt, mx.outputs[0], ad.inputs[0]); link(nt, em.outputs[0], ad.inputs[1])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, ad.outputs[0], o.inputs['Surface'])
    MAT['phonescreen'] = m; return m
PHONE_SCREEN = phone_screen_mat()
PHONE_BODY = pbr('phonebody', base=lin('#1d1f22'), rough=0.32, metal=0.6, spec=0.5)
PHONE = None
def build_phone():
    global PHONE
    piv = bpy.data.objects.new('phone', None); sc.collection.objects.link(piv); piv.rotation_mode = 'QUATERNION'
    b = box('phone_body', -PH_W / 2, PH_W / 2, -PH_H / 2, PH_H / 2, -PH_D / 2, PH_D / 2, PHONE_BODY, bevel=0.0035); b.parent = piv
    b.modifiers['bev'].segments = 4
    s = uvplane('phone_screen', PH_W - 0.004, PH_H - 0.004, PHONE_SCREEN); s.parent = piv; s.location = (0, 0, PH_D / 2 + 0.0004)
    cam = cyl('phone_lens', 0.0045, 0.002, pbr('lens', base=(0.01, 0.01, 0.012), rough=0.05, spec=1.0), 20, (-0.022, 0.06, -PH_D / 2 - 0.0008)); cam.parent = piv
    PHONE = piv; return piv
def phone_image(path):
    img = bpy.data.images.load(os.path.join(HERE, path), check_existing=True)
    PHONE_SCREEN.node_tree.nodes['SCREEN_IMG'].image = img
def phone_on(v):
    PHONE_SCREEN.node_tree.nodes['SCREEN_ON'].outputs[0].default_value = v
PHONE_LIGHT = None
def phone_light(energy):
    global PHONE_LIGHT
    if PHONE_LIGHT is None:
        PHONE_LIGHT = light('phone_glow', 'AREA', (0.62, 0.72, 1.0), 0.0); PHONE_LIGHT.data.size = 0.09; PHONE_LIGHT.data.size_y = 0.15; PHONE_LIGHT.data.shape = 'RECTANGLE'
        # her own hand/fingers are lit by the screen emission only: a 1 cm-away area light blew the nails out to white
        ex = bpy.data.collections.new('phone_glow_excl')
        for s_ in 'RL':
            ex.objects.link(HMESH[s_])
        PHONE_LIGHT.light_linking.receiver_collection = ex
        for s_ in 'RL':
            try: ex.collection_objects[HMESH[s_].name].light_linking.link_state = 'EXCLUDE'
            except Exception as e_: print('Error: light link', e_, flush=True)
    if PHONE is not None:   # faces away from the screen (lights her hand / face / the room, not the phone itself)
        PHONE_LIGHT.matrix_world = PHONE.matrix_world @ Matrix.Translation((0, 0, 0.03)) @ Matrix.Rotation(math.pi, 4, 'X')
    PHONE_LIGHT.data.energy = energy

# ------------------------------------------------------------------ braids (two thick 3-strand braids; strand hair curves)
HAIRMAT = None
def hair_material(melanin=0.97):
    global HAIRMAT
    if HAIRMAT: return HAIRMAT
    m = bpy.data.materials.new('blackhair'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    h = node(nt, 'ShaderNodeBsdfHairPrincipled'); h.parametrization = 'MELANIN'
    try: h.model = 'CHIANG'
    except Exception: pass
    h.inputs['Melanin'].default_value = melanin; h.inputs['Melanin Redness'].default_value = 0.18
    h.inputs['Roughness'].default_value = 0.28; h.inputs['Radial Roughness'].default_value = 0.35; h.inputs['Coat'].default_value = 0.12
    h.inputs['Random Color'].default_value = 0.08; h.inputs['Random Roughness'].default_value = 0.1
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, h.outputs[0], o.inputs['Surface'])
    HAIRMAT = m; MAT['blackhair'] = m; return m
def braid_curves(path, width=0.026, nlobe=3, strands=120, twists_per_m=15.0, seed=1, taper_end=0.18, loose=0.0):
    """path: (N,3) centreline (root->tip). returns array (S, P, 3) of strand points and radius array (P,)"""
    path = np.asarray(path, float); N = len(path)
    seg = np.linalg.norm(np.diff(path, axis=0), axis=1); s = np.r_[0, np.cumsum(seg)]; L = s[-1]
    P = max(24, int(L * 220)); u = np.linspace(0, L, P)
    C = np.stack([np.interp(u, s, path[:, k]) for k in range(3)], 1)
    T = np.gradient(C, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
    ref = np.array([0.0, 0.0, 1.0]); Nn = np.cross(T, ref); bad = np.linalg.norm(Nn, axis=1) < 1e-3
    Nn[bad] = np.cross(T[bad], [1.0, 0, 0]); Nn /= np.linalg.norm(Nn, axis=1, keepdims=True); Bn = np.cross(T, Nn)
    rng = np.random.RandomState(seed); out = []
    w = width * (1 - (1 - 0.45) * np.clip((u / L - (1 - taper_end)) / taper_end, 0, 1))
    end_tuft = u / L > 0.94
    for k in range(strands):
        lobe = k % nlobe; ph0 = 2 * np.pi * lobe / nlobe
        ang = ph0 + 2 * np.pi * twists_per_m * u
        # 3-strand plait: each lobe moves on a figure path (side-to-side + over/under)
        side = np.sin(ang); depth = 0.5 * np.sin(2 * ang)
        lobe_r = 0.38 * w
        rr = np.sqrt(rng.uniform(0, 1)) * 0.2 * w; th = rng.uniform(0, 2 * np.pi) + 0.15 * np.sin(u * 40 + k)
        off = (side * 0.62 * w + rr * np.cos(th))[:, None] * Nn + (depth * 0.45 * w + rr * np.sin(th))[:, None] * Bn
        fz = rng.normal(0, 0.00015, (P, 3)) * (1 + 3 * loose)
        X = C + off + fz
        # loose tuft past the tie
        X[end_tuft] += (rng.normal(0, 1, 3) * 0.006)[None, :] * ((u[end_tuft] / L - 0.94) / 0.06)[:, None]
        out.append(X)
    rad = np.full(P, 0.00045)
    return np.array(out, np.float32), rad
def hair_obj(name, curves, rad, coll=None, mat=None):
    S, P, _ = curves.shape
    hc = bpy.data.hair_curves.new(name); hc.add_curves([P] * S)
    hc.position_data.foreach_set('vector', curves.reshape(-1).astype(np.float32))
    ra = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT')
    ra.data.foreach_set('value', np.tile(rad, S).astype(np.float32))
    ob = bpy.data.objects.new(name, hc); (coll or sc.collection).objects.link(ob)
    hc.materials.append(mat or hair_material())
    core = curves.mean(0); w = np.linalg.norm(curves - core[None], axis=2).mean(0) * 0.75
    if 'braidcore' not in MAT: pbr('braidcore', base=(0.006, 0.005, 0.005), rough=0.45, spec=0.4)
    co = tube(name + '_core', [tuple(p) for p in core[::3]], list(np.maximum(w[::3], 0.003)), MAT['braidcore'], 10, coll)
    co.parent = ob
    return ob
def tie_obj(name, pos, axis, r=0.011):
    o = cyl(name, r, 0.012, pbr('hairtie', base=(0.02, 0.02, 0.02), rough=0.5), 16, pos)
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector(axis).to_track_quat('Z', 'Y'); return o

print('SBASE built', flush=True)
