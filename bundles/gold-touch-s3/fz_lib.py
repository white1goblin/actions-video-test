# Floor Zero (طبقه صفر) — shared Blender helpers. Same render + shading approach as pov2/pov_scene.py:
# Cycles CPU, adaptive 64 spp default, 4/1/1/1 bounces, OIDN, AgX Medium High Contrast,
# surf() = Toon diffuse mixed with Principled, camera-only inverted-hull outlines, SSS skin on the rigged pov2 hand.
import bpy, os, sys, math
import numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pov_motion as M
TEX = os.path.join(HERE, 'tex')

CFG = dict(SAMP=int(os.environ.get('SAMP', '64')), RX=int(os.environ.get('RX', '720')), RY=int(os.environ.get('RY', '1280')),
           EXPO=float(os.environ.get('EXPO', '0.35')), LOOK=os.environ.get('LOOK', 'AgX - Medium High Contrast'))
G = {}   # per-scene state: sc, OUTL, HULLS, ARMS, MATS
# v2 (gold touch realism pass): physically based surfaces. TOON_K scales every toon mix (0 = pure Principled); OUTLINE_ENV=0
# drops the inverted-hull outlines on the environment (the hands keep a faint warm contour); REAL adds surface variation.
TOON_K = float(os.environ.get('TOONK', '0.0')); OUTLINE_ENV = os.environ.get('OUTLINE_ENV', '0') == '1'; REAL = os.environ.get('REAL', '1') == '1'
SKIN_TOON = float(os.environ.get('SKIN_TOON', '0.06'))

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; G.clear(); G['sc'] = sc; G['HULLS'] = []; G['ARMS'] = []
    sc.render.engine = 'CYCLES'
    cy = sc.cycles; cy.device = 'CPU'; cy.samples = CFG['SAMP']; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
    cy.max_bounces = 5; cy.diffuse_bounces = 2; cy.glossy_bounces = 1; cy.transmission_bounces = 1; cy.volume_bounces = 0
    cy.transparent_max_bounces = 16; cy.use_denoising = True
    for k, v in (('denoiser', 'OPENIMAGEDENOISE'), ('denoising_input_passes', 'RGB_ALBEDO_NORMAL'), ('use_light_tree', True)):
        try: setattr(cy, k, v)
        except Exception: pass
    cy.sample_clamp_indirect = 4.0; cy.blur_glossy = 1.0; cy.seed = 7; cy.caustics_reflective = False; cy.caustics_refractive = False
    sc.render.resolution_x = CFG['RX']; sc.render.resolution_y = CFG['RY']; sc.render.resolution_percentage = 100
    sc.render.fps = 24; sc.render.use_motion_blur = False; sc.render.motion_blur_shutter = 0.5
    try: sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = CFG['LOOK']
    except Exception: sc.view_settings.view_transform = 'Filmic'
    sc.view_settings.exposure = CFG['EXPO']
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.color_depth = '8'
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.004, 0.004, 0.006, 1)
    _outline_mat()
    cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); sc.collection.objects.link(cam); sc.camera = cam
    cd.lens = 21; cd.sensor_width = 36; cd.sensor_fit = 'AUTO'; cd.clip_start = 0.01; cd.clip_end = 200
    cd.dof.use_dof = True; cd.dof.aperture_fstop = 2.8; cd.dof.aperture_blades = 7; cam.rotation_mode = 'QUATERNION'
    G['CAM'] = cam
    return sc

def compositor(fog=(0.02, 0.01, 0.012), fog_amt=0.0, mist=(1.0, 20.0)):
    """mist fog (cheap depth haze) + tiny lens distortion; bloom/grain/vignette are in fz_post.py"""
    sc = G['sc']; vl = sc.view_layers[0]; vl.use_pass_mist = True
    sc.world.mist_settings.start = mist[0]; sc.world.mist_settings.depth = mist[1]; sc.world.mist_settings.falloff = 'QUADRATIC'
    sc.use_nodes = True; ct = sc.node_tree; ct.nodes.clear()
    rl = ct.nodes.new('CompositorNodeRLayers')
    mx = ct.nodes.new('CompositorNodeMixRGB'); mx.blend_type = 'MIX'
    mm = ct.nodes.new('CompositorNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = fog_amt
    ct.links.new(rl.outputs['Mist'], mm.inputs[0]); ct.links.new(mm.outputs[0], mx.inputs[0])
    ct.links.new(rl.outputs['Image'], mx.inputs[1]); mx.inputs[2].default_value = (*fog, 1)
    ld = ct.nodes.new('CompositorNodeLensdist'); ld.use_fit = True; ld.inputs[1].default_value = -0.02; ld.inputs[2].default_value = 0.004
    ct.links.new(mx.outputs[0], ld.inputs['Image'])
    co = ct.nodes.new('CompositorNodeComposite'); ct.links.new(ld.outputs['Image'], co.inputs['Image'])

# ---------------------------------------------------------------- node helpers (as pov_scene.py)
def node(nt, t, **kw):
    n = nt.nodes.new(t)
    for k, v in kw.items(): setattr(n, k, v)
    return n
def link(nt, a, b): nt.links.new(a, b)
def _in(nt, n, i, v):
    if v is None: return
    if isinstance(v, (int, float)): n.inputs[i].default_value = v
    elif isinstance(v, tuple): n.inputs[i].default_value = v
    else: nt.links.new(v, n.inputs[i])
def mth(nt, op, a, b=None, c=None, clamp=False):
    n = node(nt, 'ShaderNodeMath', operation=op, use_clamp=clamp); _in(nt, n, 0, a); _in(nt, n, 1, b); _in(nt, n, 2, c); return n.outputs[0]
def vm(nt, op, a, b=None, out=0):
    n = node(nt, 'ShaderNodeVectorMath', operation=op); _in(nt, n, 0, a); _in(nt, n, 1, b); return n.outputs[out]
def vscale(nt, a, s):
    n = node(nt, 'ShaderNodeVectorMath', operation='SCALE'); _in(nt, n, 0, a); _in(nt, n, 3, s); return n.outputs[0]
def comb(nt, x, y, z):
    n = node(nt, 'ShaderNodeCombineXYZ'); _in(nt, n, 0, x); _in(nt, n, 1, y); _in(nt, n, 2, z); return n.outputs[0]
def sep(nt, v):
    n = node(nt, 'ShaderNodeSeparateXYZ'); link(nt, v, n.inputs[0]); return n.outputs[0], n.outputs[1], n.outputs[2]
def mixc(nt, fac, a, b):
    n = node(nt, 'ShaderNodeMixRGB'); _in(nt, n, 0, fac)
    for i, c in ((1, a), (2, b)):
        if isinstance(c, tuple): n.inputs[i].default_value = (*c, 1) if len(c) == 3 else c
        else: link(nt, c, n.inputs[i])
    return n.outputs[0]

def camera_only(o):
    for a in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter', 'visible_shadow'):
        try: setattr(o, a, False)
        except Exception: pass

# ---------------------------------------------------------------- materials
def real_detail(nt, pb, tb, rough, col):
    """roughness variation, micro bump and subtle albedo variation (breaks up the flat CG look); no-op when REAL is off"""
    if not REAL: return
    tc = node(nt, 'ShaderNodeTexCoord')
    n1 = node(nt, 'ShaderNodeTexNoise'); n1.inputs['Scale'].default_value = 7.0; n1.inputs['Detail'].default_value = 4; link(nt, tc.outputs['Object'], n1.inputs['Vector'])
    if not pb.inputs['Roughness'].is_linked:
        link(nt, mth(nt, 'MULTIPLY', rough, mth(nt, 'ADD', 0.82, mth(nt, 'MULTIPLY', n1.outputs['Fac'], 0.36)), clamp=True), pb.inputs['Roughness'])
    if not pb.inputs['Normal'].is_linked:
        n2 = node(nt, 'ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 260.0; n2.inputs['Detail'].default_value = 3; link(nt, tc.outputs['Object'], n2.inputs['Vector'])
        bp = node(nt, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.05 if rough > 0.6 else 0.025; bp.inputs['Distance'].default_value = 0.0008
        link(nt, n2.outputs['Fac'], bp.inputs['Height']); link(nt, bp.outputs['Normal'], pb.inputs['Normal']); link(nt, bp.outputs['Normal'], tb.inputs['Normal'])
    src = pb.inputs['Base Color']
    base = src.links[0].from_socket if src.is_linked else tuple(src.default_value[:3])
    n3 = node(nt, 'ShaderNodeTexNoise'); n3.inputs['Scale'].default_value = 2.2; n3.inputs['Detail'].default_value = 5; link(nt, tc.outputs['Object'], n3.inputs['Vector'])
    mm = node(nt, 'ShaderNodeMixRGB'); mm.blend_type = 'MULTIPLY'; link(nt, mth(nt, 'MULTIPLY', n3.outputs['Fac'], 0.16), mm.inputs[0])
    if isinstance(base, tuple): mm.inputs[1].default_value = (*base, 1)
    else: link(nt, base, mm.inputs[1])
    mm.inputs[2].default_value = (0.80, 0.78, 0.76, 1)
    link(nt, mm.outputs[0], pb.inputs['Base Color']); link(nt, mm.outputs[0], tb.inputs[0])

def surf(name, base=(0.5, 0.5, 0.5), base_fn=None, toon=0.55, rough=0.75, spec=0.25, metal=0.0, sheen=0.0, bump_fn=None, bump=0.25,
         emit_fn=None, emit=0.0, toon_size=0.55, toon_smooth=0.06, coat=0.0):
    """anime-lit surface: Toon diffuse (cel bands, real light + real shadow) mixed with a Principled BSDF (pov_scene.surf + metal/coat)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    col = base_fn(nt) if base_fn else None
    pb = node(nt, 'ShaderNodeBsdfPrincipled')
    pb.inputs['Roughness'].default_value = rough; pb.inputs['Metallic'].default_value = metal
    pb.inputs['Specular IOR Level'].default_value = spec
    if coat: pb.inputs['Coat Weight'].default_value = coat; pb.inputs['Coat Roughness'].default_value = 0.08
    if sheen > 0: pb.inputs['Sheen Weight'].default_value = sheen; pb.inputs['Sheen Roughness'].default_value = 0.6
    tb = node(nt, 'ShaderNodeBsdfToon', component='DIFFUSE'); tb.inputs['Size'].default_value = toon_size; tb.inputs['Smooth'].default_value = toon_smooth
    for n_ in (pb, tb):
        if col is not None: link(nt, col, n_.inputs[0])
        else: n_.inputs[0].default_value = (*base, 1)
    if bump_fn:
        bp_ = node(nt, 'ShaderNodeBump'); bp_.inputs['Strength'].default_value = bump; bp_.inputs['Distance'].default_value = 0.002
        link(nt, bump_fn(nt), bp_.inputs['Height'])
        link(nt, bp_.outputs['Normal'], pb.inputs['Normal']); link(nt, bp_.outputs['Normal'], tb.inputs['Normal'])
    real_detail(nt, pb, tb, rough, None)
    mx = node(nt, 'ShaderNodeMixShader'); mx.inputs[0].default_value = toon * TOON_K
    link(nt, pb.outputs[0], mx.inputs[1]); link(nt, tb.outputs[0], mx.inputs[2]); sh = mx.outputs[0]
    if emit_fn or emit:
        em = node(nt, 'ShaderNodeEmission'); em.inputs['Strength'].default_value = emit or 1.0
        if emit_fn: link(nt, emit_fn(nt), em.inputs['Color'])
        ad = node(nt, 'ShaderNodeAddShader'); link(nt, sh, ad.inputs[0]); link(nt, em.outputs[0], ad.inputs[1]); sh = ad.outputs[0]
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, sh, o.inputs['Surface'])
    return m

def flat_emit(name, col, strength=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    em = node(nt, 'ShaderNodeEmission'); em.inputs['Strength'].default_value = strength; em.inputs['Color'].default_value = (*col, 1)
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, em.outputs[0], o.inputs['Surface']); m.name = name
    return m

def tex_node(nt, fname, ext='CLIP'):
    img = bpy.data.images.get(fname) or bpy.data.images.load(os.path.join(TEX, fname))
    t = node(nt, 'ShaderNodeTexImage', extension=ext, interpolation='Cubic'); t.image = img
    uv = node(nt, 'ShaderNodeTexCoord'); link(nt, uv.outputs['UV'], t.inputs['Vector'])
    return t

def noise_tint(c1, c2, scale=4.0, lo=0.35, hi=0.65, coord='Object'):
    def f(nt):
        nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 5
        tc = node(nt, 'ShaderNodeTexCoord'); link(nt, tc.outputs[coord], nz.inputs['Vector'])
        r = node(nt, 'ShaderNodeValToRGB'); r.color_ramp.elements[0].position = lo; r.color_ramp.elements[0].color = (*c1, 1)
        r.color_ramp.elements[1].position = hi; r.color_ramp.elements[1].color = (*c2, 1)
        link(nt, nz.outputs['Fac'], r.inputs['Fac']); return r.outputs['Color']
    return f

def brushed_fn(c1, c2, axis='Z'):
    """brushed steel: noise stretched along one axis + faint panel seams"""
    def f(nt):
        tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping')
        mp.inputs['Scale'].default_value = (60, 60, 1.5) if axis == 'Z' else (1.5, 60, 60)
        link(nt, tc.outputs['Object'], mp.inputs['Vector'])
        nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 8
        link(nt, mp.outputs['Vector'], nz.inputs['Vector'])
        r = node(nt, 'ShaderNodeValToRGB'); r.color_ramp.elements[0].position = 0.3; r.color_ramp.elements[0].color = (*c1, 1)
        r.color_ramp.elements[1].position = 0.7; r.color_ramp.elements[1].color = (*c2, 1)
        link(nt, nz.outputs['Fac'], r.inputs['Fac']); return r.outputs['Color']
    return f

def label_mat(name, png, bg, ink, emit_ink=0.0, emit_bg=0.0, toon=0.5, rough=0.6, metal=0.0, alpha_bg=False):
    """sign / plate: Persian text texture (alpha = ink) mixed over a base colour. alpha_bg -> transparent background (stencil decal)."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    t = tex_node(nt, png); a = t.outputs['Alpha']
    col = mixc(nt, a, bg, ink)
    pb = node(nt, 'ShaderNodeBsdfPrincipled'); pb.inputs['Roughness'].default_value = rough; pb.inputs['Metallic'].default_value = metal
    tb = node(nt, 'ShaderNodeBsdfToon', component='DIFFUSE'); tb.inputs['Size'].default_value = 0.55; tb.inputs['Smooth'].default_value = 0.06
    link(nt, col, pb.inputs[0]); link(nt, col, tb.inputs[0])
    mx = node(nt, 'ShaderNodeMixShader'); mx.inputs[0].default_value = toon; link(nt, pb.outputs[0], mx.inputs[1]); link(nt, tb.outputs[0], mx.inputs[2])
    sh = mx.outputs[0]
    if emit_ink or emit_bg:
        ecol = mixc(nt, a, tuple(c * emit_bg for c in bg), tuple(c * emit_ink for c in ink))
        em = node(nt, 'ShaderNodeEmission'); link(nt, ecol, em.inputs['Color'])
        ad = node(nt, 'ShaderNodeAddShader'); link(nt, sh, ad.inputs[0]); link(nt, em.outputs[0], ad.inputs[1]); sh = ad.outputs[0]
    if alpha_bg:
        tr = node(nt, 'ShaderNodeBsdfTransparent'); m2 = node(nt, 'ShaderNodeMixShader')
        link(nt, a, m2.inputs[0]); link(nt, tr.outputs[0], m2.inputs[1]); link(nt, sh, m2.inputs[2]); sh = m2.outputs[0]
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, sh, o.inputs['Surface'])
    return m

def _outline_mat():
    m = bpy.data.materials.new('outline'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    geo = node(nt, 'ShaderNodeNewGeometry')
    em = node(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (0.012, 0.010, 0.016, 1) if OUTLINE_ENV else (0.055, 0.030, 0.024, 1)   # v2: hands only, warm soft contour
    tr = node(nt, 'ShaderNodeBsdfTransparent'); mx = node(nt, 'ShaderNodeMixShader'); o = node(nt, 'ShaderNodeOutputMaterial')
    link(nt, geo.outputs['Backfacing'], mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, em.outputs[0], mx.inputs[2])
    link(nt, mx.outputs[0], o.inputs['Surface']); G['OUTL'] = m

def add_outline(obj, thick, local_scale=1.0, keep=False):
    if not (keep or OUTLINE_ENV): return None
    sc = G['sc']; h = obj.copy(); sc.collection.objects.link(h)
    h.parent = obj; h.matrix_parent_inverse = Matrix.Identity(4); h.matrix_basis = Matrix.Identity(4)
    for md in list(h.modifiers):
        if md.type != 'ARMATURE': h.modifiers.remove(md)
    md = h.modifiers.new('hull', 'DISPLACE'); md.direction = 'NORMAL'; md.mid_level = 0.0; md.strength = thick / local_scale
    if len(h.material_slots) == 0: h.data.materials.append(G['OUTL'])
    for sl in h.material_slots: sl.link = 'OBJECT'; sl.material = G['OUTL']
    camera_only(h); G['HULLS'].append(h)
    return h

# ---------------------------------------------------------------- mesh helpers
def mesh_obj(name, V, F, mat=None, smooth=False, uv=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update()
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if uv is not None:
        ul = me.uv_layers.new()
        for poly in me.polygons:
            for li in poly.loop_indices: ul.data[li].uv = uv[me.loops[li].vertex_index]
    o = bpy.data.objects.new(name, me); G['sc'].collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o

def box(name, x0, x1, y0, y1, z0, z1, mat, outline=0.0, bevel=0.0):
    V = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh_obj(name, V, F, mat)
    if bevel > 0:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 2; b.limit_method = 'NONE'
    if outline > 0: add_outline(o, outline)
    return o

def quad(name, c, r, u, w, h, mat):
    """textured rectangle centred at c, 'r' = text right direction, 'u' = up; front side faces r x u"""
    c, r, u = Vector(c), Vector(r).normalized(), Vector(u).normalized()
    V = [c - r * w / 2 - u * h / 2, c + r * w / 2 - u * h / 2, c + r * w / 2 + u * h / 2, c - r * w / 2 + u * h / 2]
    return mesh_obj(name, V, [(0, 1, 2, 3)], mat, uv={0: (0, 0), 1: (1, 0), 2: (1, 1), 3: (0, 1)})

def lathe(name, prof, mat, n=40, smooth=True):
    """profile [(r, z)] revolved about Z"""
    V = []; F = []; m = len(prof)
    for j, (r, z) in enumerate(prof):
        for k in range(n): a = 2 * math.pi * k / n; V.append((r * math.cos(a), r * math.sin(a), z))
    for j in range(m - 1):
        for k in range(n): F.append((j * n + k, j * n + (k + 1) % n, (j + 1) * n + (k + 1) % n, (j + 1) * n + k))
    return mesh_obj(name, V, F, mat, smooth)

def cyl_between(name, a, b, r, mat, n=24, outline=0.0, caps=True):
    a = Vector(a); b = Vector(b); d = b - a; L = d.length
    prof = [(0.0, 0.0), (r, 0.0), (r, L), (0.0, L)] if caps else [(r, 0.0), (r, L)]
    o = lathe(name, prof, mat, n)
    o.matrix_world = Matrix.Translation(a) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    if outline: add_outline(o, outline)
    return o

def capsule_mesh(name, a, b, r0, r1, mat, n=40):
    """tapered capsule a->b (hemispherical ends)"""
    a = Vector(a); b = Vector(b); d = b - a; L = d.length; prof = []
    for k in range(9):
        th = -math.pi / 2 + k * (math.pi / 2) / 8; prof.append((r0 * math.cos(th), r0 * math.sin(th)))
    for k in range(9):
        th = k * (math.pi / 2) / 8; prof.append((r1 * math.cos(th), L + r1 * math.sin(th)))
    prof[0] = (0.0, -r0); prof[-1] = (0.0, L + r1)
    o = lathe(name, prof, mat, n)
    o.matrix_world = Matrix.Translation(a) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return o

def grid_obj(name, nx, ny, fn, mat, smooth=True):
    V = []; F = []; uv = {}
    for j in range(ny + 1):
        for i in range(nx + 1): uv[len(V)] = (i / nx, j / ny); V.append(fn(i / nx, j / ny))
    for j in range(ny):
        for i in range(nx): a = j * (nx + 1) + i; F.append((a, a + 1, a + nx + 2, a + nx + 1))
    return mesh_obj(name, V, F, mat, smooth, uv)

def light(name, kind, color, energy, size=0.0, loc=(0, 0, 0)):
    ld = bpy.data.lights.new(name, kind); ld.color = color; ld.energy = energy
    if kind in ('POINT', 'SPOT'): ld.shadow_soft_size = size
    if kind == 'AREA': ld.size = size if size else 0.5
    o = bpy.data.objects.new(name, ld); G['sc'].collection.objects.link(o); o.location = loc
    try: o.visible_camera = False
    except Exception: pass
    return o
def aim(o, direction):
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector(direction).to_track_quat('-Z', 'Y')

def set_cam(eye, target, roll=0.0, lens=21, focus=None, fstop=2.8):
    cam = G['CAM']; eye = Vector(eye); d = (Vector(target) - eye).normalized()
    q = d.to_track_quat('-Z', 'Y')
    if roll: q = q @ Matrix.Rotation(math.radians(roll), 4, 'Z').to_quaternion()
    cam.matrix_world = Matrix.Translation(eye) @ q.to_matrix().to_4x4()
    cam.data.lens = lens; cam.data.dof.focus_distance = focus or (Vector(target) - eye).length; cam.data.dof.aperture_fstop = fstop
    return cam.matrix_world.copy()

# ---------------------------------------------------------------- skin + arms (pov2 hand, sleeveless, fine-line tattoo)
HD = np.load(os.path.join(HERE, 'hand.npz'))
SKIN_A = lin('#e9b496'); SKIN_B = lin('#d99c84'); NAIL = lin('#e8b4ae')   # ONE fixed skin tone for every shot

def skin_material(tattoo=True, rest_attr=True):
    m = bpy.data.materials.new('skin_t%d_r%d' % (tattoo, rest_attr)); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    rest = node(nt, 'ShaderNodeAttribute', attribute_name='rest'); nail = node(nt, 'ShaderNodeAttribute', attribute_name='nail')
    oc = node(nt, 'ShaderNodeTexCoord')
    rc = rest.outputs['Vector'] if rest_attr else vscale(nt, oc.outputs['Object'], 100.0)   # cm
    nzs = node(nt, 'ShaderNodeTexNoise'); nzs.inputs['Scale'].default_value = 0.35; nzs.inputs['Detail'].default_value = 3; link(nt, rc, nzs.inputs['Vector'])
    col = mixc(nt, mth(nt, 'MULTIPLY', nzs.outputs['Fac'], 0.55), SKIN_A, SKIN_B)
    if rest_attr:
        col = mixc(nt, mth(nt, 'GREATER_THAN', nail.outputs['Fac'], 0.45), col, NAIL)
    if tattoo:
        # fine-line tattoo on the back of the hand just above the wrist, 2.0 cm wide, faint healed ink
        x, y, z = sep(nt, rest.outputs['Vector'])
        S = 2.5; CX, CY = 0.5, 2.6
        u = mth(nt, 'ADD', mth(nt, 'DIVIDE', mth(nt, 'SUBTRACT', x, CX), S), 0.5)
        v = mth(nt, 'ADD', mth(nt, 'DIVIDE', mth(nt, 'SUBTRACT', y, CY), S), 0.5)
        t = node(nt, 'ShaderNodeTexImage', extension='CLIP', interpolation='Cubic')
        t.image = bpy.data.images.get('tattoo.png') or bpy.data.images.load(os.path.join(TEX, 'tattoo.png'))
        link(nt, comb(nt, mth(nt, 'SUBTRACT', 1.0, u), v, 0.0), t.inputs['Vector'])   # mirrored so it reads on the right hand's back
        back = mth(nt, 'GREATER_THAN', z, 0.2)
        a = mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', t.outputs['Alpha'], back), float(os.environ.get('TAT', '0.55')))
        col = mixc(nt, a, col, lin('#3e4a57'))
    pb = node(nt, 'ShaderNodeBsdfPrincipled')
    pb.inputs['Roughness'].default_value = 0.5; pb.inputs['Specular IOR Level'].default_value = 0.35
    pb.subsurface_method = 'BURLEY'; pb.inputs['Subsurface Weight'].default_value = 0.18
    pb.inputs['Subsurface Radius'].default_value = (1.0, 0.38, 0.22); pb.inputs['Subsurface Scale'].default_value = 0.004
    tb = node(nt, 'ShaderNodeBsdfToon', component='DIFFUSE'); tb.inputs['Size'].default_value = 0.7; tb.inputs['Smooth'].default_value = 0.3
    link(nt, col, pb.inputs['Base Color']); link(nt, col, tb.inputs['Color'])
    if REAL:   # v2: fine pores / creases + roughness variation (rest-space cm coords -> stays on the skin when the hand moves)
        pz = node(nt, 'ShaderNodeTexNoise'); pz.inputs['Scale'].default_value = 9.0; pz.inputs['Detail'].default_value = 6; link(nt, rc, pz.inputs['Vector'])
        bp = node(nt, 'ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.06; bp.inputs['Distance'].default_value = 0.0004
        link(nt, pz.outputs['Fac'], bp.inputs['Height']); link(nt, bp.outputs['Normal'], pb.inputs['Normal'])
        link(nt, mth(nt, 'ADD', 0.40, mth(nt, 'MULTIPLY', nzs.outputs['Fac'], 0.18)), pb.inputs['Roughness'])
        pb.inputs['Subsurface Weight'].default_value = 0.25
    mx = node(nt, 'ShaderNodeMixShader'); mx.inputs[0].default_value = SKIN_TOON if REAL else 0.3
    link(nt, pb.outputs[0], mx.inputs[1]); link(nt, tb.outputs[0], mx.inputs[2])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, mx.outputs[0], o.inputs['Surface'])
    return m

def build_arm(name, skin):
    sc = G['sc']
    V = HD['V'].astype(float) * 0.01; F = HD['F']
    me = bpy.data.meshes.new(name + '_mesh'); me.from_pydata(V.tolist(), [], F.tolist()); me.update()
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    at = me.attributes.new('nail', 'FLOAT', 'POINT'); at.data.foreach_set('value', HD['nail'].astype(np.float32))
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
    ob.data.materials.append(skin)
    add_outline(ob, 0.0006, keep=True)
    G['ARMS'].append(ob)
    return arm, ob

def hand_params(**kw):
    p = dict(M.REL); p.update(tw=0.0, fl=0.0, dv=0.0, drag=0.0); p.update(kw); return p

def mat4(a): return Matrix([list(r) for r in a])

def pose_arm(side, Wc, dc, uc, p, cam_m, tip_target=None, tip_bone='index_3', shoulder=None):
    """wrist Wc, forearm direction dc, back-of-hand up uc, all in CAMERA space of a RIGHT arm (x right, y up, z back);
    side 'L' mirrors x. Builds (once) rig + bare upper arm capsule; optional tip_target (world) moves the rig so that bone tail lands there."""
    key = 'arm' + side
    if key not in G:
        if 'SKIN' not in G: G['SKIN'] = skin_material(True, True); G['SKIN_L'] = skin_material(False, True); G['SKIN_UP'] = skin_material(False, False)
        G[key] = build_arm(key, G['SKIN'] if side == 'R' else G['SKIN_L'])   # tattoo on the right hand only
    arm, ob = G[key]
    Wc = np.array(Wc, float); d = M.nrm(np.array(dc, float)); u = np.array(uc, float); u = M.nrm(u - d * np.dot(u, d)); x = np.cross(d, u)
    A = M.M4(np.stack([x, d, u], 1), Wc)
    Mx = np.diag([-1.0, 1, 1, 1]) if side == 'L' else np.eye(4)
    arm.matrix_world = cam_m @ mat4(Mx @ A) @ Matrix.Diagonal((0.88, 1.0, 0.86, 1.0))   # slimmer, more delicate forearm/hand
    q = M.bone_rotations(p)
    for pb in arm.pose.bones: pb.rotation_quaternion = q.get(pb.name, (1, 0, 0, 0))
    bpy.context.view_layer.update()
    if tip_target is not None:
        tip = arm.matrix_world @ arm.pose.bones[tip_bone].tail
        arm.matrix_world = Matrix.Translation(Vector(tip_target) - tip) @ arm.matrix_world
        bpy.context.view_layer.update()
    # bare upper arm: skin capsule from the elbow to the shoulder (no sleeve); built once, then placed (keyframable)
    elbow = arm.matrix_world @ (arm.pose.bones['fa_a'].head + Vector((0, 0.012, 0)))
    sh = np.array(shoulder if shoulder is not None else (0.17, -0.24, 0.10), float)
    if side == 'L': sh = sh * np.array([-1, 1, 1])
    shw = cam_m @ Vector(sh)
    if key + '_up' not in G:
        cap = capsule_mesh(key + '_upper', (0, 0, 0), (0, 0, 0.28), 0.025, 0.032, G['SKIN_UP'])
        add_outline(cap, 0.0007, keep=True); G['ARMS'].append(cap); G[key + '_up'] = cap
    cap = G[key + '_up']; dv = shw - elbow
    cap.matrix_world = Matrix.Translation(elbow) @ dv.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Matrix.Diagonal((1, 1, dv.length / 0.28, 1))
    return arm

SKIN_KEY = 1.5; SKIN_BOUNCE = 0.5
def skin_lights(cam_m, mid_world, key=None, bounce=None, rim_col=(0.6, 0.75, 1.0), rim=0.6):
    """Arms are lit ONLY by these camera-relative lights (warm key + bounce + a subtle scene-coloured rim); every other
    light in the scene excludes the arms via light linking -> identical skin tone in every shot (fixes the per-cut drift)."""
    camR = cam_m.to_3x3(); cpos = cam_m.translation; mid = Vector(mid_world)
    others = [o for o in G['sc'].objects if o.type == 'LIGHT']
    k = light('skinkey', 'AREA', (1.0, 0.80, 0.66), SKIN_KEY, 0.6)
    b = light('skinbounce', 'AREA', (1.0, 0.72, 0.58), SKIN_BOUNCE, 0.8)
    r = light('skinrim', 'AREA', rim_col, rim, 0.5)
    col = bpy.data.collections.new('rx_skin')
    for o in G['ARMS']: col.objects.link(o)
    for l_ in (k, b, r): l_.light_linking.receiver_collection = col
    ex = bpy.data.collections.new('rx_noskin')
    for o in G['ARMS']: ex.objects.link(o)
    for co in ex.collection_objects: co.light_linking.link_state = 'EXCLUDE'
    for l_ in others: l_.light_linking.receiver_collection = ex
    G['SKL'] = (k, b, r)
    move_skin_lights(cam_m, mid_world)

def move_skin_lights(cam_m, mid_world, scale=1.0):
    camR = cam_m.to_3x3(); cpos = cam_m.translation; mid = Vector(mid_world); k, b, r = G['SKL']
    k.location = cpos + camR @ Vector((-0.35, 0.28, 0.05)); aim(k, tuple(mid - k.location))
    b.location = cpos + camR @ Vector((0.1, -0.55, -0.3)); aim(b, tuple(mid - b.location))
    r.location = mid + camR @ Vector((0.45, 0.35, -0.45)); aim(r, tuple(mid - r.location))
    k.data.energy = SKIN_KEY * scale; b.data.energy = SKIN_BOUNCE * scale

def pose_w(side, W, d, u, p, cam_m, tip_target=None, tip_bone='index_3', shoulder=None):
    """same as pose_arm but wrist / directions in WORLD space"""
    Ci = cam_m.inverted(); R = Ci.to_3x3()
    Wc = np.array(Ci @ Vector(W)); dc = np.array(R @ Vector(d)); uc = np.array(R @ Vector(u))
    if side == 'L':
        mx = np.array([-1, 1, 1.0]); Wc, dc, uc = Wc * mx, dc * mx, uc * mx
    return pose_arm(side, Wc, dc, uc, p, cam_m, tip_target, tip_bone, shoulder)

def capsule_ball(mb, a, b, r):
    """metaball capsule element from a to b with radius r"""
    a = Vector(a); b = Vector(b); d = b - a
    e = mb.elements.new(); e.type = 'CAPSULE'; e.co = (a + b) / 2; e.radius = r; e.size_x = d.length / 2
    e.rotation = d.to_track_quat('X', 'Z'); e.stiffness = 2.0
    return e
