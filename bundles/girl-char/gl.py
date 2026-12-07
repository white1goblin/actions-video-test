# gl.py — minimal Blender helpers for the girl character, derived from Floor Zero fz_lib.py (same look: Cycles, AgX MHC,
# Toon+Principled surf(), camera-only inverted-hull outlines). Self-contained (no pov_motion / hand.npz).
import bpy, os, sys, math
import numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(HERE, 'tex')
CFG = dict(SAMP=int(os.environ.get('SAMP', '64')), RX=int(os.environ.get('RX', '720')), RY=int(os.environ.get('RY', '1280')),
           EXPO=float(os.environ.get('EXPO', '0.35')), LOOK=os.environ.get('LOOK', 'AgX - Medium High Contrast'))
G = {}   # per-scene state: sc, OUTL, HULLS, ARMS, MATS

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene; G.clear(); G['sc'] = sc; G['HULLS'] = []; G['ARMS'] = []
    sc.render.engine = 'CYCLES'
    cy = sc.cycles; cy.device = 'CPU'; cy.samples = CFG['SAMP']; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
    cy.max_bounces = 4; cy.diffuse_bounces = 1; cy.glossy_bounces = 1; cy.transmission_bounces = 1; cy.volume_bounces = 0
    cy.transparent_max_bounces = 16; cy.use_denoising = os.environ.get('DENOISE', '1') == '1'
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
    mx = node(nt, 'ShaderNodeMixShader'); mx.inputs[0].default_value = toon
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
    em = node(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (0.012, 0.010, 0.016, 1)
    tr = node(nt, 'ShaderNodeBsdfTransparent'); mx = node(nt, 'ShaderNodeMixShader'); o = node(nt, 'ShaderNodeOutputMaterial')
    link(nt, geo.outputs['Backfacing'], mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, em.outputs[0], mx.inputs[2])
    link(nt, mx.outputs[0], o.inputs['Surface']); G['OUTL'] = m

def add_outline(obj, thick, local_scale=1.0):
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

