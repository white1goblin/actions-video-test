# v2 scene builder for the POV "glowing hands" clip (Blender 4.3, Cycles).
# Real lights + real shadows, anime look from Toon BSDF + inverted-hull outlines.
# Everything that is scene structure lives here; per-frame animation is in pov_render.py,
# pure-numpy motion in pov_motion.py, compositing in pov_post.py.
import bpy, os, sys, math
import numpy as np
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pov_motion as M

CFG = dict(
    SAMP=int(os.environ.get('SAMP', '96')),
    RX=int(os.environ.get('RX', '1920')), RY=int(os.environ.get('RY', '1080')),
    EXPO=float(os.environ.get('EXPO', '0.0')),
    MBLUR=os.environ.get('MBLUR', '1') == '1',
    LOOK=os.environ.get('LOOK', 'AgX - Medium High Contrast'),
)

def lin(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c)

# ------------------------------------------------------------------ render settings
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'
cy = sc.cycles; cy.device = 'CPU'; cy.samples = CFG['SAMP']; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
cy.max_bounces = 5; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transmission_bounces = 2; cy.volume_bounces = 0
cy.transparent_max_bounces = 16; cy.use_denoising = True
try: cy.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
try: cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
except Exception: pass
cy.sample_clamp_indirect = 4.0; cy.blur_glossy = 1.0
cy.seed = 7; cy.caustics_reflective = False; cy.caustics_refractive = False
try: cy.use_light_tree = True
except Exception: pass
sc.render.resolution_x = CFG['RX']; sc.render.resolution_y = CFG['RY']; sc.render.resolution_percentage = 100
sc.render.fps = M.FPS
sc.render.use_motion_blur = CFG['MBLUR']; sc.render.motion_blur_shutter = 0.5
try: sc.render.motion_blur_position = 'CENTER'
except Exception: pass
try:
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = CFG['LOOK']
except Exception:
    sc.view_settings.view_transform = 'Filmic'
sc.view_settings.exposure = CFG['EXPO']
sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.render.image_settings.color_depth = '8'
sc.render.film_transparent = False
world = bpy.data.worlds.new('W'); sc.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0.022, 0.028, 0.05, 1)
world.node_tree.nodes['Background'].inputs[1].default_value = 1.0

# ------------------------------------------------------------------ node helpers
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
    n = node(nt, 'ShaderNodeMath', operation=op, use_clamp=clamp)
    _in(nt, n, 0, a); _in(nt, n, 1, b); _in(nt, n, 2, c); return n.outputs[0]
def vm(nt, op, a, b=None, out=0):
    n = node(nt, 'ShaderNodeVectorMath', operation=op); _in(nt, n, 0, a); _in(nt, n, 1, b); return n.outputs[out]
def vscale(nt, a, s):
    n = node(nt, 'ShaderNodeVectorMath', operation='SCALE'); _in(nt, n, 0, a); _in(nt, n, 3, s); return n.outputs[0]
def comb(nt, x, y, z):
    n = node(nt, 'ShaderNodeCombineXYZ'); _in(nt, n, 0, x); _in(nt, n, 1, y); _in(nt, n, 2, z); return n.outputs[0]
def sep(nt, v):
    n = node(nt, 'ShaderNodeSeparateXYZ'); link(nt, v, n.inputs[0]); return n.outputs[0], n.outputs[1], n.outputs[2]
def val(nt, name, v=0.0):
    n = node(nt, 'ShaderNodeValue', name=name, label=name); n.outputs[0].default_value = v; return n.outputs[0]

def camera_only(o):
    """FX / backdrops: seen by camera, never lights or shadows the room (light comes from real lamps)"""
    for a in ('visible_diffuse', 'visible_glossy', 'visible_transmission', 'visible_volume_scatter', 'visible_shadow'):
        try: setattr(o, a, False)
        except Exception: pass

# ------------------------------------------------------------------ materials
def surf(name, base=(0.5, 0.5, 0.5), base_fn=None, toon=0.55, rough=0.75, spec=0.25, sheen=0.0, sss=0.0, sss_rad=(1.0, 0.4, 0.25),
         bump_fn=None, bump=0.25, emit_fn=None, toon_size=0.55, toon_smooth=0.06):
    """anime-lit surface: Toon diffuse (cel bands, real light + real shadow) mixed with a Principled BSDF."""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    col = base_fn(nt) if base_fn else None
    pb = node(nt, 'ShaderNodeBsdfPrincipled')
    pb.inputs['Roughness'].default_value = rough
    try: pb.inputs['Specular IOR Level'].default_value = spec
    except Exception: pass
    if sheen > 0:
        pb.inputs['Sheen Weight'].default_value = sheen; pb.inputs['Sheen Roughness'].default_value = 0.6
    if sss > 0:
        pb.inputs['Subsurface Weight'].default_value = sss; pb.inputs['Subsurface Radius'].default_value = sss_rad
        pb.inputs['Subsurface Scale'].default_value = 0.006
    tb = node(nt, 'ShaderNodeBsdfToon', component='DIFFUSE'); tb.inputs['Size'].default_value = toon_size; tb.inputs['Smooth'].default_value = toon_smooth
    for n_ in (pb, tb):
        if col is not None: link(nt, col, n_.inputs[0])
        else: n_.inputs[0].default_value = (*base, 1)
    if bump_fn:
        bp_ = node(nt, 'ShaderNodeBump'); bp_.inputs['Strength'].default_value = bump; bp_.inputs['Distance'].default_value = 0.002
        link(nt, bump_fn(nt), bp_.inputs['Height'])
        link(nt, bp_.outputs['Normal'], pb.inputs['Normal']); link(nt, bp_.outputs['Normal'], tb.inputs['Normal'])
    mx = node(nt, 'ShaderNodeMixShader'); mx.inputs[0].default_value = toon
    link(nt, pb.outputs[0], mx.inputs[1]); link(nt, tb.outputs[0], mx.inputs[2])
    sh = mx.outputs[0]
    if emit_fn:
        em = node(nt, 'ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0; link(nt, emit_fn(nt), em.inputs['Color'])
        ad = node(nt, 'ShaderNodeAddShader'); link(nt, sh, ad.inputs[0]); link(nt, em.outputs[0], ad.inputs[1]); sh = ad.outputs[0]
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, sh, o.inputs['Surface'])
    return m

def flat_emit(name, col, strength=1.0, alpha_fn=None, col_fn=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    em = node(nt, 'ShaderNodeEmission'); em.inputs['Strength'].default_value = strength
    if col_fn: link(nt, col_fn(nt), em.inputs['Color'])
    else: em.inputs['Color'].default_value = (*col, 1)
    o = node(nt, 'ShaderNodeOutputMaterial')
    if alpha_fn:
        tr = node(nt, 'ShaderNodeBsdfTransparent'); mx = node(nt, 'ShaderNodeMixShader')
        link(nt, alpha_fn(nt), mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, em.outputs[0], mx.inputs[2])
        link(nt, mx.outputs[0], o.inputs['Surface'])
    else: link(nt, em.outputs[0], o.inputs['Surface'])
    return m

def wood_fn(c1, c2, scale=6.0, vec_scale=(1, 1, 1)):
    def f(nt):
        tc = node(nt, 'ShaderNodeTexCoord')
        mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = vec_scale; link(nt, tc.outputs['Object'], mp.inputs['Vector'])
        w = node(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='X'); w.inputs['Scale'].default_value = scale
        w.inputs['Distortion'].default_value = 6.0; w.inputs['Detail'].default_value = 3
        link(nt, mp.outputs['Vector'], w.inputs['Vector'])
        r = node(nt, 'ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'
        r.color_ramp.elements[0].color = (*c1, 1); r.color_ramp.elements[1].position = 0.6; r.color_ramp.elements[1].color = (*c2, 1)
        link(nt, w.outputs['Fac'], r.inputs['Fac']); return r.outputs['Color']
    return f

def noise_tint(c1, c2, scale=4.0):
    def f(nt):
        nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 4
        tc = node(nt, 'ShaderNodeTexCoord'); link(nt, tc.outputs['Object'], nz.inputs['Vector'])
        r = node(nt, 'ShaderNodeValToRGB'); r.color_ramp.elements[0].position = 0.35; r.color_ramp.elements[0].color = (*c1, 1)
        r.color_ramp.elements[1].position = 0.65; r.color_ramp.elements[1].color = (*c2, 1)
        link(nt, nz.outputs['Fac'], r.inputs['Fac']); return r.outputs['Color']
    return f

def weave_bump(scale=900.0):
    """fine fabric weave + quilting seams, in object space (m)"""
    def f(nt):
        tc = node(nt, 'ShaderNodeTexCoord')
        w1 = node(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='X'); w1.inputs['Scale'].default_value = scale
        w2 = node(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='Y'); w2.inputs['Scale'].default_value = scale
        for w in (w1, w2): w.inputs['Distortion'].default_value = 0.6; link(nt, tc.outputs['Object'], w.inputs['Vector'])
        nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 40; nz.inputs['Detail'].default_value = 6
        link(nt, tc.outputs['Object'], nz.inputs['Vector'])
        a = mth(nt, 'MULTIPLY', mth(nt, 'ADD', w1.outputs['Fac'], w2.outputs['Fac']), 0.35)
        return mth(nt, 'ADD', a, mth(nt, 'MULTIPLY', nz.outputs['Fac'], 0.6))
    return f

# outline (inverted hull), camera rays only so it never darkens shadows
OUTL = bpy.data.materials.new('outline'); OUTL.use_nodes = True
def _outline():
    nt = OUTL.node_tree; nt.nodes.clear()
    geo = node(nt, 'ShaderNodeNewGeometry'); lp = node(nt, 'ShaderNodeLightPath')
    em = node(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (0.012, 0.010, 0.016, 1)
    tr = node(nt, 'ShaderNodeBsdfTransparent'); mx = node(nt, 'ShaderNodeMixShader'); o = node(nt, 'ShaderNodeOutputMaterial')
    # hull faces whose flipped normal faces the camera are the visible rim -> dark; everything else transparent
    fac = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', 1.0, geo.outputs['Backfacing']), lp.outputs['Is Camera Ray'])
    link(nt, fac, mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, em.outputs[0], mx.inputs[2])
    link(nt, mx.outputs[0], o.inputs['Surface'])
_outline()
def add_outline(obj, thick):
    obj.data.materials.append(OUTL)
    md = obj.modifiers.new('outline', 'SOLIDIFY'); md.thickness = thick; md.offset = 1.0; md.use_flip_normals = True
    md.use_rim = False; md.material_offset = len(obj.data.materials) - 1; md.use_even_offset = False

# ------------------------------------------------------------------ mesh helpers
def mesh_obj(name, V, F, mat=None, smooth=False):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F]); me.update()
    if smooth: me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o)
    if mat: me.materials.append(mat)
    return o
def box(name, x0, x1, y0, y1, z0, z1, mat, outline=0.0, bevel=0.0):
    V = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    o = mesh_obj(name, V, F, mat)
    if bevel > 0:
        b = o.modifiers.new('bev', 'BEVEL'); b.width = bevel; b.segments = 3
    if outline > 0: add_outline(o, outline)
    return o
def lathe(name, prof, mat, n=40, smooth=True):
    V = []; F = []
    for (r, z) in prof:
        for k in range(n):
            a = 2 * math.pi * k / n; V.append((r * math.cos(a), r * math.sin(a), z))
    for i in range(len(prof) - 1):
        for k in range(n):
            a = i * n + k; b = i * n + (k + 1) % n; F.append((a, b, b + n, a + n))
    return mesh_obj(name, V, F, mat, smooth)
def grid_obj(name, nx, ny, fn, mat, smooth=True):
    V = []; F = []
    for j in range(ny + 1):
        for i in range(nx + 1): V.append(fn(i / nx, j / ny))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i; F.append((a, a + 1, a + nx + 2, a + nx + 1))
    return mesh_obj(name, V, F, mat, smooth)
def plane(name, w0, w1, h0, h1, mat, uv=True):
    me = bpy.data.meshes.new(name); me.from_pydata([(w0, 0, h0), (w1, 0, h0), (w1, 0, h1), (w0, 0, h1)], [], [(0, 1, 2, 3)])
    if uv:
        me.uv_layers.new(); d = me.uv_layers[0].data
        for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): d[i].uv = c
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(mat); return o

# ------------------------------------------------------------------ palette / materials
MAT = {}
MAT['wall'] = surf('wall', base_fn=noise_tint(lin('#56656c'), lin('#4b5961'), 2.5), toon=0.6, rough=0.9, spec=0.1)
MAT['ceil'] = surf('ceil', base=lin('#4a5258'), toon=0.6, rough=0.95, spec=0.05)
MAT['floor'] = surf('floor', base_fn=wood_fn(lin('#5a4030'), lin('#4a3326'), 3.0, (1, 0.15, 1)), toon=0.45, rough=0.45, spec=0.4)
MAT['wood'] = surf('wood', base_fn=wood_fn(lin('#8a6646'), lin('#74563b'), 4.0, (1, 0.2, 1)), toon=0.5, rough=0.4, spec=0.45)
MAT['wood_d'] = surf('wood_d', base_fn=wood_fn(lin('#5f4330'), lin('#513827'), 4.0, (0.2, 1, 1)), toon=0.5, rough=0.45, spec=0.4)
MAT['sheet'] = surf('sheet', base=lin('#d6d8e2'), toon=0.55, rough=0.9, sheen=0.4, bump_fn=weave_bump(1400), bump=0.08)
MAT['blanket'] = surf('blanket', base_fn=noise_tint(lin('#9a5d48'), lin('#86503e'), 6.0), toon=0.45, rough=0.95, spec=0.08, sheen=0.9,
                      bump_fn=weave_bump(700), bump=0.18)
MAT['pillow'] = surf('pillow', base=lin('#dcdde6'), toon=0.55, rough=0.9, sheen=0.5, bump_fn=weave_bump(1400), bump=0.08)
MAT['sleeve'] = surf('sleeve', base=lin('#2f3a58'), toon=0.55, rough=0.9, sheen=0.6, bump_fn=weave_bump(900), bump=0.12)
MAT['cup'] = surf('cup', base=lin('#e6e8ee'), toon=0.45, rough=0.18, spec=0.6)
MAT['tea'] = surf('tea', base=lin('#4a2a18'), toon=0.2, rough=0.05, spec=0.7)
MAT['paper'] = surf('paper', base=lin('#ddd7c6'), toon=0.6, rough=0.9, spec=0.1)
MAT['lampm'] = surf('lampm', base=lin('#2f3a44'), toon=0.4, rough=0.35, spec=0.5)
MAT['phone'] = surf('phone', base=lin('#101218'), toon=0.2, rough=0.15, spec=0.8)
MAT['metal'] = surf('metal', base=lin('#8a919c'), toon=0.3, rough=0.25, spec=0.8)
BOOKC = [lin('#3d7a78'), lin('#7a3d48'), lin('#3e5a8a'), lin('#8a7a3e'), lin('#4f7a3d'), lin('#6a4a8a')]
MAT['books'] = [surf('book%d' % i, base=c, toon=0.55, rough=0.6) for i, c in enumerate(BOOKC)]

# ------------------------------------------------------------------ room (big window: x -1.3..1.3, z 0.55..2.42)
B = M.BED; D = M.DESK; WY = M.WIN_Y
WX0, WX1, WZ0, WZ1 = -1.30, 1.30, 0.55, 2.42
box('floor', -1.55, 1.45, -1.35, WY + 0.1, -0.05, 0.0, MAT['floor'])
box('ceil', -1.55, 1.45, -1.35, WY + 0.1, 2.6, 2.65, MAT['ceil'])
box('wallL', -1.6, -1.55, -1.35, WY, 0, 2.6, MAT['wall'])
box('wallR', 1.45, 1.5, -1.35, WY, 0, 2.6, MAT['wall'])
box('wallB', -1.55, 1.45, -1.4, -1.35, 0, 2.6, MAT['wall'])
for nm, a in (('wwL', (-1.6, WX0, 0, 2.65)), ('wwR', (WX1, 1.5, 0, 2.65)), ('wwB', (WX0, WX1, 0, WZ0)), ('wwT', (WX0, WX1, WZ1, 2.65))):
    box(nm, a[0], a[1], WY, WY + 0.14, a[2], a[3], MAT['wall'])
box('skirt', -1.55, 1.45, WY - 0.015, WY, 0, 0.09, MAT['wood_d'])
fw = 0.045
FRAME = []
for nm, a in (('fL', (WX0, WX0 + fw, WZ0, WZ1)), ('fR', (WX1 - fw, WX1, WZ0, WZ1)), ('fB', (WX0, WX1, WZ0, WZ0 + fw)), ('fT', (WX0, WX1, WZ1 - fw, WZ1)),
              ('fM1', (-0.45, -0.41, WZ0, WZ1)), ('fM2', (0.41, 0.45, WZ0, WZ1))):
    FRAME.append(box(nm, a[0], a[1], WY + 0.02, WY + 0.08, a[2], a[3], MAT['wood_d'], outline=0.004))
box('sill', WX0 - 0.08, WX1 + 0.08, WY - 0.10, WY + 0.02, WZ0 - 0.04, WZ0, MAT['wood_d'], outline=0.004)
box('handle', -0.39, -0.37, WY, WY + 0.02, 1.35, 1.5, MAT['metal'])
# curtains bunched at the sides (soft folds)
def curtain_fn(x0, x1, side):
    def f(u, v):
        x = x0 + u * (x1 - x0); z = 0.05 + v * 2.5
        y = WY - 0.13 + 0.035 * math.sin(u * 2 * math.pi * 7 + 0.4 * side) + 0.012 * math.sin(u * 2 * math.pi * 17)
        return (x, y, z)
    return f
MAT['curtain'] = surf('curtain', base=lin('#33465a'), toon=0.5, rough=0.95, sheen=0.7, bump_fn=weave_bump(900), bump=0.1)
for side, (x0, x1) in ((-1, (-1.52, -1.12)), (1, (1.12, 1.42))):
    c = grid_obj('curtain%d' % side, 60, 6, curtain_fn(x0, x1, side), MAT['curtain'])
    c.modifiers.new('sol', 'SOLIDIFY').thickness = 0.006
box('rod', -1.55, 1.45, WY - 0.15, WY - 0.12, 2.52, 2.54, MAT['metal'])

# glass: rain + cracks + hole when it shatters
def glass_material():
    m = bpy.data.materials.new('glass'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = node(nt, 'ShaderNodeTexCoord'); T = val(nt, 'T', 0.0); CR = val(nt, 'CRACK', 0.0); LF = val(nt, 'LFLASH', 0.0); HOLE = val(nt, 'HOLE', 0.0)
    x, y, z = sep(nt, tc.outputs['Object'])
    v1 = node(nt, 'ShaderNodeTexVoronoi', voronoi_dimensions='2D'); v1.inputs['Scale'].default_value = 55
    link(nt, comb(nt, x, z, 0), v1.inputs['Vector'])
    drop = mth(nt, 'LESS_THAN', v1.outputs['Distance'], 0.16)
    v2 = node(nt, 'ShaderNodeTexVoronoi', voronoi_dimensions='2D'); v2.inputs['Scale'].default_value = 9
    link(nt, comb(nt, mth(nt, 'MULTIPLY', x, 3.0), mth(nt, 'ADD', mth(nt, 'MULTIPLY', z, 0.35), mth(nt, 'MULTIPLY', T, 0.25)), 0), v2.inputs['Vector'])
    streak = mth(nt, 'LESS_THAN', v2.outputs['Distance'], 0.07)
    rain = mth(nt, 'ADD', mth(nt, 'MULTIPLY', drop, 0.16), mth(nt, 'MULTIPLY', streak, 0.26))
    v3 = node(nt, 'ShaderNodeTexVoronoi', voronoi_dimensions='2D', feature='DISTANCE_TO_EDGE'); v3.inputs['Scale'].default_value = 7
    nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 6
    link(nt, tc.outputs['Object'], nz.inputs['Vector'])
    dv = vm(nt, 'ADD', comb(nt, x, z, 0), vscale(nt, nz.outputs['Color'], 0.08))
    link(nt, dv, v3.inputs['Vector'])
    dx = mth(nt, 'SUBTRACT', x, 0.05); dz = mth(nt, 'SUBTRACT', z, 1.35)
    rr = mth(nt, 'SQRT', mth(nt, 'ADD', mth(nt, 'MULTIPLY', dx, dx), mth(nt, 'MULTIPLY', dz, dz)))
    reveal = mth(nt, 'LESS_THAN', rr, mth(nt, 'MULTIPLY', CR, 1.6))
    line = mth(nt, 'LESS_THAN', v3.outputs['Distance'], mth(nt, 'ADD', 0.006, mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MINIMUM', mth(nt, 'MULTIPLY', rr, 1.2), 1.0)), 0.02)))
    ang = mth(nt, 'ARCTAN2', dz, dx)
    rad = mth(nt, 'LESS_THAN', mth(nt, 'ABSOLUTE', mth(nt, 'SINE', mth(nt, 'MULTIPLY', ang, 7.0))), mth(nt, 'MULTIPLY', 0.05, mth(nt, 'SUBTRACT', 1.6, rr)))
    crack = mth(nt, 'MULTIPLY', reveal, mth(nt, 'MAXIMUM', line, rad))
    # jagged hole (the window is blown out)
    hole_r = mth(nt, 'ADD', mth(nt, 'MULTIPLY', HOLE, 1.9), mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', v3.outputs['Distance'], 0.2), 0.6))
    keep = mth(nt, 'GREATER_THAN', rr, hole_r)
    a = mth(nt, 'ADD', mth(nt, 'ADD', 0.05, rain), mth(nt, 'MULTIPLY', crack, 0.9), clamp=True)
    a = mth(nt, 'MULTIPLY', a, keep)
    col = vm(nt, 'ADD', vscale(nt, (0.25, 0.36, 0.52), mth(nt, 'ADD', 1.0, mth(nt, 'MULTIPLY', LF, 3.0))), vscale(nt, (0.55, 0.85, 1.0), mth(nt, 'MULTIPLY', crack, 1.4)))
    em = node(nt, 'ShaderNodeEmission'); link(nt, col, em.inputs['Color'])
    tr = node(nt, 'ShaderNodeBsdfTransparent'); mx = node(nt, 'ShaderNodeMixShader'); o = node(nt, 'ShaderNodeOutputMaterial')
    link(nt, a, mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, em.outputs[0], mx.inputs[2]); link(nt, mx.outputs[0], o.inputs['Surface'])
    return m
MAT['glass'] = glass_material()
glass = box('glass', WX0 + 0.02, WX1 - 0.02, WY + 0.045, WY + 0.05, WZ0 + 0.02, WZ1 - 0.02, MAT['glass'])

# ------------------------------------------------------------------ city: three parallax layers (high floor, rainy night)
def city_layer(W, H, seed, horizon, hmin, hmax, body, dens, street=False, sky=False, haze=0.0):
    """float RGBA image, row 0 = bottom. horizon/h* are fractions of H."""
    r = np.random.RandomState(seed)
    img = np.zeros((H, W, 4), np.float32)
    yy = (np.arange(H) / H)[:, None]
    if sky:
        g = np.clip((yy - horizon) / (1 - horizon), 0, 1)
        img[..., :3] = (np.array([0.05, 0.055, 0.085]) * (1 - g[..., None]) + np.array([0.008, 0.012, 0.03]) * g[..., None])
        img[..., 3] = 1
        # moon behind thin cloud
        cx, cy_, rad = int(W * 0.72), int(H * 0.86), int(H * 0.035)
        Y, X = np.mgrid[0:H, 0:W]; d = np.sqrt((X - cx) ** 2 + (Y - cy_) ** 2)
        img[..., :3] += (np.clip(1 - d / rad, 0, 1) > 0)[..., None] * np.array([0.9, 0.95, 1.1])
        img[..., :3] += np.exp(-(d / (rad * 5)) ** 2)[..., None] * np.array([0.05, 0.07, 0.12])
        # city glow near the horizon
        img[..., :3] += np.exp(-((yy - horizon - 0.04) / 0.10) ** 2)[..., None] * np.array([0.16, 0.10, 0.08])
    x = 0
    while x < W:
        w = r.randint(W // 60, W // 12); top = horizon + r.uniform(hmin, hmax)
        h = int(H * min(top, 0.98))
        c = np.array(body) * r.uniform(0.75, 1.25)
        img[:h, x:x + w, :3] = c; img[:h, x:x + w, 3] = 1
        if r.rand() < 0.25 and w > 30:   # antenna + red aviation light
            ax = x + w // 2; ah = int(H * 0.04)
            img[h:h + ah, ax:ax + 2, :3] = c; img[h:h + ah, ax:ax + 2, 3] = 1
            img[h + ah - 3:h + ah + 2, ax - 2:ax + 4, :3] = (4.0, 0.3, 0.2); img[h + ah - 3:h + ah + 2, ax - 2:ax + 4, 3] = 1
        cw = max(3, W // 420); chh = max(4, W // 300); gx = cw * 2 + 1; gy = chh * 2
        p_on = dens * r.uniform(0.5, 1.5)
        for wy in range(int(H * 0.01), h - chh * 2, gy):
            for wx in range(x + cw, x + w - cw * 2, gx):
                if r.rand() < p_on:
                    k = r.randint(0, 4)
                    cc = [(2.4, 1.5, 0.65), (2.0, 1.7, 1.15), (0.9, 1.5, 2.2), (2.6, 1.2, 0.45)][k]
                    img[wy:wy + chh, wx:wx + cw, :3] = np.array(cc) * r.uniform(0.35, 1.1)
        x += w + r.randint(-W // 200, W // 150)
    if street:   # sodium street lights and car streaks at the bottom
        for i in range(260):
            cx = r.randint(0, W); cy_ = r.randint(2, int(H * 0.09)); rad = r.randint(1, 3)
            img[cy_:cy_ + rad, cx:cx + rad * 2, :3] = np.array([3.2, 1.9, 0.7]) * r.uniform(0.5, 1.3); img[cy_:cy_ + rad, cx:cx + rad * 2, 3] = 1
        for i in range(30):
            cy_ = r.randint(2, int(H * 0.07)); cx = r.randint(0, W - 80); L = r.randint(20, 80)
            col = (3.0, 0.4, 0.3) if r.rand() < 0.5 else (2.6, 2.4, 2.0)
            img[cy_:cy_ + 1, cx:cx + L, :3] = np.array(col) * 0.7; img[cy_:cy_ + 1, cx:cx + L, 3] = 1
    if haze > 0:
        img[..., :3] = img[..., :3] * (1 - haze) + haze * np.array([0.05, 0.06, 0.09]) * img[..., 3:4]
    for _ in range(2):
        img = (img * 2 + np.roll(img, 1, 0) + np.roll(img, -1, 0) + np.roll(img, 1, 1) + np.roll(img, -1, 1)) / 6
    return img

def city_mat(name, img_arr, alpha=True):
    H, W = img_arr.shape[:2]
    im = bpy.data.images.new(name, W, H, alpha=True, float_buffer=True); im.pixels.foreach_set(img_arr.ravel())
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = node(nt, 'ShaderNodeTexCoord'); ti = node(nt, 'ShaderNodeTexImage'); ti.image = im; ti.extension = 'CLIP'; ti.interpolation = 'Cubic'
    link(nt, tc.outputs['UV'], ti.inputs['Vector'])
    LF = val(nt, 'LFLASH', 0.0); T = val(nt, 'T', 0.0)
    em = node(nt, 'ShaderNodeEmission'); link(nt, vm(nt, 'ADD', ti.outputs['Color'], vscale(nt, (0.12, 0.16, 0.28), LF)), em.inputs['Color'])
    o = node(nt, 'ShaderNodeOutputMaterial')
    if alpha:
        tr = node(nt, 'ShaderNodeBsdfTransparent'); mx = node(nt, 'ShaderNodeMixShader')
        link(nt, ti.outputs['Alpha'], mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, em.outputs[0], mx.inputs[2]); link(nt, mx.outputs[0], o.inputs['Surface'])
    else: link(nt, em.outputs[0], o.inputs['Surface'])
    return m
# far skyline (with sky), mid towers, near buildings. Eye height ~1.25 m on a high floor: streets far below.
CITY = []
for nm, dist, w, z0, z1, kw in (
        ('city_far', 60.0, 160.0, -70.0, 40.0, dict(W=2048, H=1408, seed=4, horizon=0.60, hmin=-0.12, hmax=0.15, body=(0.012, 0.015, 0.028), dens=0.16, street=True, sky=True, haze=0.12)),
        ('city_mid', 26.0, 76.0, -34.0, 16.0, dict(W=2048, H=1344, seed=9, horizon=0.58, hmin=-0.12, hmax=0.18, body=(0.014, 0.018, 0.032), dens=0.13, haze=0.15)),
        ('city_near', 11.0, 34.0, -16.0, 4.0, dict(W=1536, H=904, seed=21, horizon=0.55, hmin=-0.25, hmax=0.12, body=(0.010, 0.012, 0.022), dens=0.10))):
    arr = city_layer(**kw)
    o = plane(nm, -w / 2, w / 2, z0, z1, city_mat(nm, arr, alpha=not kw.get('sky', False)))
    o.location = (0.0, WY + dist, 0.0); camera_only(o); CITY.append(o)
def rain_mat():
    m = bpy.data.materials.new('rainout'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = node(nt, 'ShaderNodeTexCoord'); T = val(nt, 'T', 0.0); x, y, z = sep(nt, tc.outputs['Object'])
    v = node(nt, 'ShaderNodeTexVoronoi', voronoi_dimensions='2D'); v.inputs['Scale'].default_value = 14
    link(nt, comb(nt, mth(nt, 'MULTIPLY', x, 6.0), mth(nt, 'ADD', mth(nt, 'MULTIPLY', z, 0.25), mth(nt, 'MULTIPLY', T, 2.2)), 0), v.inputs['Vector'])
    a = mth(nt, 'MULTIPLY', mth(nt, 'LESS_THAN', v.outputs['Distance'], 0.05), 0.3)
    em = node(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (0.30, 0.38, 0.5, 1)
    tr = node(nt, 'ShaderNodeBsdfTransparent'); mx = node(nt, 'ShaderNodeMixShader'); o = node(nt, 'ShaderNodeOutputMaterial')
    link(nt, a, mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, em.outputs[0], mx.inputs[2]); link(nt, mx.outputs[0], o.inputs['Surface'])
    return m
MAT['rainout'] = rain_mat()
for k, dy in enumerate((0.6,)):
    ro = plane('rain%d' % k, -3, 3, -1.5, 3.5, MAT['rainout'], uv=False); ro.location = (0.3 * k, WY + dy, 0); camera_only(ro)

# ------------------------------------------------------------------ bed + blanket (draped cloth with real folds)
box('bedframe', B['x0'] - 0.04, B['x1'] + 0.04, B['y0'] - 0.04, B['y1'] + 0.04, 0.12, 0.32, MAT['wood_d'], outline=0.004, bevel=0.01)
box('mattress', B['x0'], B['x1'], B['y0'], B['y1'], 0.32, B['top'], MAT['sheet'], bevel=0.04)
box('headboard', B['x0'] - 0.05, B['x1'] + 0.05, B['y0'] - 0.07, B['y0'] - 0.03, 0.12, 1.0, MAT['wood_d'], outline=0.004, bevel=0.01)
box('footboard', B['x0'] - 0.05, B['x1'] + 0.05, B['y1'] + 0.03, B['y1'] + 0.07, 0.12, 0.66, MAT['wood_d'], outline=0.004, bevel=0.01)
pl = box('pillow', -0.18, 0.56, B['y0'] + 0.02, B['y0'] + 0.38, B['top'], B['top'] + 0.14, MAT['pillow'])
sub = pl.modifiers.new('s', 'SUBSURF'); sub.levels = 3; sub.render_levels = 3

_brng = np.random.RandomState(5)
_FOLDS = [(_brng.uniform(0, 2 * np.pi), _brng.uniform(6, 22), _brng.uniform(0, 6.28), _brng.uniform(0.004, 0.012)) for _ in range(14)]
def ridge(x): return 1 - abs(math.sin(x))   # sharp crease ridges
def blanket_fn(u, v):
    """duvet from chest (y=-0.36, folded-back hem) to past the footboard, hanging over the sides."""
    X0 = B['x0'] - 0.30; X1 = B['x1'] + 0.30
    x = X0 + u * (X1 - X0); y = -0.36 + v * (B['y1'] + 0.36 + 0.10)
    top = B['top'] + 0.035
    # body under the cover: thighs/knees/feet
    legs = 0.0
    for lx in (0.10, 0.30):
        legs += 0.085 * math.exp(-((x - lx) / 0.10) ** 2) * (1 - 0.35 * min(1, max(0, (y - 0.3) / 0.5)))
    knee = 0.05 * math.exp(-((y - 0.15) / 0.16) ** 2) * math.exp(-((x - 0.2) / 0.22) ** 2)
    hip = 0.07 * math.exp(-((y + 0.25) / 0.12) ** 2) * math.exp(-((x - 0.2) / 0.28) ** 2)
    feet = 0.06 * math.exp(-((y - 0.72) / 0.07) ** 2) * (math.exp(-((x - 0.1) / 0.06) ** 2) + math.exp(-((x - 0.32) / 0.06) ** 2))
    z = top + legs + knee + hip + feet
    # big soft drape folds + sharp creases
    for (th, fr, ph, amp) in _FOLDS:
        d = x * math.cos(th) + y * math.sin(th)
        z += amp * (0.6 * math.sin(d * fr + ph) + 0.8 * ridge(d * fr * 0.5 + ph) - 0.5)
    # creases radiating from the knees (tension folds)
    a = math.atan2(y - 0.15, x - 0.2); rr = math.hypot(x - 0.2, y - 0.15)
    z += 0.010 * ridge(a * 9) * math.exp(-rr / 0.25)
    # hanging over the bed sides: drop + vertical curtain folds
    over = 0.0; side_d = 0.0
    if x < B['x0']: side_d = B['x0'] - x
    if x > B['x1']: side_d = x - B['x1']
    if side_d > 0:
        k = min(side_d / 0.05, 1.0)
        z = z * (1 - k) + (top - side_d * 1.6) * k + 0.0
        hx = 0.02 * math.sin(y * 38 + x * 3) + 0.012 * ridge(y * 23 + 1.3)
        x += (hx * min(side_d / 0.08, 1)) * (1 if x > B['x1'] else -1)
        x = min(max(x, B['x0'] - 0.075), B['x1'] + 0.075) if side_d > 0.06 else x
        z = max(z, 0.20)
    # end over the footboard
    if y > B['y1'] - 0.02:
        e = (y - B['y1'] + 0.02)
        z -= e * 2.4; y = min(y, B['y1'] + 0.02 + 0.01 * math.sin(x * 40))
    # folded-back hem at the chest (a thick roll)
    if v < 0.06:
        hv = (0.06 - v) / 0.06
        z += 0.035 * math.sin(hv * math.pi) + 0.01
        y += -0.015 * hv
    return (x, y, z)
bl = grid_obj('blanket', 220, 190, blanket_fn, MAT['blanket'])
bl.modifiers.new('sol', 'SOLIDIFY').thickness = 0.022
sb = bl.modifiers.new('sub', 'SUBSURF'); sb.levels = 1; sb.render_levels = 1
add_outline(bl, 0.003)

# nightstand + desk
NS = M.NIGHT
box('nightstand', NS['x0'], NS['x1'], NS['y0'], NS['y1'], 0.0, NS['top'], MAT['wood'], outline=0.004, bevel=0.006)
box('desktop', D['x0'], D['x1'], D['y0'], D['y1'], D['top'] - 0.035, D['top'], MAT['wood'], outline=0.004, bevel=0.004)
for lx, ly in ((D['x0'] + 0.04, D['y0'] + 0.04), (D['x1'] - 0.04, D['y0'] + 0.04), (D['x0'] + 0.04, D['y1'] - 0.04), (D['x1'] - 0.04, D['y1'] - 0.04)):
    box('leg', lx - 0.025, lx + 0.025, ly - 0.025, ly + 0.025, 0, D['top'] - 0.035, MAT['wood_d'], outline=0.003)
box('drawer', D['x1'] - 0.42, D['x1'] - 0.02, D['y0'] + 0.02, D['y0'] + 0.5, D['top'] - 0.2, D['top'] - 0.035, MAT['wood_d'], outline=0.003)
box('stack1', -1.2, -1.02, 0.80, 1.0, D['top'], D['top'] + 0.035, MAT['books'][3], outline=0.003)
box('stack2', -1.19, -1.03, 0.81, 0.99, D['top'] + 0.035, D['top'] + 0.065, MAT['books'][4], outline=0.003)
box('paper1', -0.95, -0.72, -0.12, 0.10, D['top'], D['top'] + 0.002, MAT['paper'])
pc = lathe('pencup', [(0.0, 0), (0.035, 0), (0.035, 0.1), (0.031, 0.1), (0.031, 0.005)], MAT['metal'], 24); pc.location = (-1.18, -0.05, D['top'])
for k in range(4):
    pen = box('pen%d' % k, -0.004, 0.004, -0.004, 0.004, 0, 0.16, MAT['books'][k])
    pen.location = (-1.18 + 0.01 * math.cos(k * 1.7), -0.05 + 0.01 * math.sin(k * 1.7), D['top'] + 0.01); pen.rotation_euler = (0.15 * math.cos(k * 2.1), 0.15 * math.sin(k * 2.1), 0)
box('shelf', -1.55, -1.33, 0.1, 1.0, 1.35, 1.38, MAT['wood_d'], outline=0.004)
x0 = 0.12
for k in range(9):
    w = 0.025 + 0.015 * ((k * 7) % 3); h = 0.18 + 0.04 * ((k * 5) % 3)
    box('sb%d' % k, -1.53, -1.36, x0, x0 + w, 1.38, 1.38 + h, MAT['books'][k % 6], outline=0.003); x0 += w + 0.004
for k, (yy, zz, w, h) in enumerate(((0.0, 1.65, 0.25, 0.33), (0.4, 1.75, 0.2, 0.26), (-0.5, 1.5, 0.3, 0.22))):
    box('poster%d' % k, -1.55, -1.545, yy, yy + w, zz, zz + h, MAT['paper'])
lb = lathe('lampbase', [(0, 0), (0.07, 0), (0.07, 0.015), (0.02, 0.025), (0, 0.025)], MAT['lampm'], 24); lb.location = M.LAMP0
la = box('lamparm', -0.008, 0.008, -0.008, 0.008, 0, 0.36, MAT['lampm']); la.location = Vector(M.LAMP0) + Vector((0, 0, 0.02)); la.rotation_euler = (0.25, 0.25, 0)
shade = lathe('lampshade', [(0.02, 0.0), (0.05, -0.02), (0.085, -0.1), (0.082, -0.1), (0.047, -0.02), (0.018, 0.0)], MAT['lampm'], 32)
shade.location = Vector(M.LAMP0) + Vector((0.09, -0.09, 0.39)); shade.rotation_euler = (0.35, -0.35, 0)
MAT['bulb'] = flat_emit('bulb', (1.0, 0.75, 0.45), 0.05)
bulb = lathe('bulb', [(0.0, -0.06), (0.03, -0.055), (0.035, -0.03), (0.02, -0.01), (0, -0.005)], MAT['bulb'], 16)
bulb.location = shade.location; bulb.rotation_euler = shade.rotation_euler; camera_only(bulb)

# ------------------------------------------------------------------ phone: lock screen with a readable "03:00" (diegetic, only text)
PHONE_POS = Vector((0.93, -0.97, M.NIGHT['top'] + 0.005))
phone = bpy.data.objects.new('phone', None); sc.collection.objects.link(phone)
pbody = box('phonebody', -0.037, 0.037, -0.077, 0.077, -0.008, 0.0, MAT['phone'], outline=0.0012, bevel=0.004); pbody.parent = phone
def screen_col(nt):
    tc = node(nt, 'ShaderNodeTexCoord'); x, y, z = sep(nt, tc.outputs['Object'])
    g = mth(nt, 'ADD', 0.5, mth(nt, 'MULTIPLY', y, 6.0), clamp=True)
    return vm(nt, 'ADD', vscale(nt, (0.035, 0.05, 0.12), g), vscale(nt, (0.06, 0.03, 0.09), mth(nt, 'SUBTRACT', 1.0, g)))
MAT['screen'] = flat_emit('screen', (0.05, 0.08, 0.16), 1.0, col_fn=screen_col)
scr = box('screen', -0.0335, 0.0335, -0.0725, 0.0725, 0.0, 0.0004, MAT['screen']); scr.parent = phone; camera_only(scr)
MAT['digits'] = flat_emit('digits', (0.92, 0.95, 1.0), 3.0)
tcu = bpy.data.curves.new('clock', 'FONT'); tcu.body = '03:00'; tcu.align_x = 'CENTER'; tcu.align_y = 'CENTER'
tcu.size = 0.024; tcu.space_character = 0.95; tcu.offset_y = 0.0
clock = bpy.data.objects.new('clock', tcu); sc.collection.objects.link(clock); tcu.materials.append(MAT['digits'])
clock.parent = phone; clock.location = (0, 0.03, 0.0008); camera_only(clock)
# stand the phone against a small dock, screen facing the pillow (where the head rests)
cam_rest = Vector((0.28, -1.0, 0.74))
nz_ = (cam_rest - PHONE_POS).normalized(); nz_ = (nz_ + Vector((0, 0, 0.25))).normalized()
up_ = Vector((0, 0, 1)); ny_ = (up_ - nz_ * up_.dot(nz_)).normalized(); nx_ = ny_.cross(nz_)
PHONE_ROT = Matrix((nx_, ny_, nz_)).transposed()
dock = box('dock', -0.04, 0.04, -0.03, 0.03, 0.0, 0.025, MAT['lampm'], outline=0.0015)
dock.location = PHONE_POS + Vector((0.03, 0.0, 0)) - nz_ * 0.02 * 0
phone.matrix_world = Matrix.Translation(PHONE_POS + Vector((0, 0, 0.075))) @ PHONE_ROT.to_4x4()

# ------------------------------------------------------------------ cup + books (levitate)
cup = lathe('cup', [(0.0, 0.0), (0.036, 0.0), (0.04, 0.005), (0.043, 0.095), (0.039, 0.095), (0.036, 0.01), (0.0, 0.01)], MAT['cup'], 40)
add_outline(cup, 0.0025)
tea = lathe('tea', [(0.0, 0.075), (0.038, 0.075), (0.0, 0.0751)], MAT['tea'], 30); tea.parent = cup
hV = []; hF = []
for i in range(13):
    a = math.pi * (i / 12) - math.pi / 2
    c = Vector((0.043 + 0.022 * math.cos(a), 0, 0.05 + 0.026 * math.sin(a)))
    for k in range(8):
        b = 2 * math.pi * k / 8; hV.append(tuple(c + Vector((0.006 * math.cos(b) * math.cos(a), 0.006 * math.sin(b), 0.006 * math.cos(b) * math.sin(a)))))
for i in range(12):
    for k in range(8): hF.append((i * 8 + k, i * 8 + (k + 1) % 8, (i + 1) * 8 + (k + 1) % 8, (i + 1) * 8 + k))
hdl = mesh_obj('cuphandle', hV, hF, MAT['cup'], True); hdl.parent = cup
BOOKS = []
for i in range(3):
    piv = bpy.data.objects.new('book%d' % i, None); sc.collection.objects.link(piv)
    W_, Lb, Tk = 0.15, 0.22, 0.03
    halves = []
    for side in (-1, 1):
        h = bpy.data.objects.new('bh%d%d' % (i, side), None); sc.collection.objects.link(h); h.parent = piv
        cov = box('cov%d%d' % (i, side), 0, W_, -Lb / 2, Lb / 2, 0, 0.004, MAT['books'][i], outline=0.002)
        pg = box('pg%d%d' % (i, side), 0.004, W_ - 0.006, -Lb / 2 + 0.005, Lb / 2 - 0.005, 0.004, Tk / 2, MAT['paper'], outline=0.0015)
        for o in (cov, pg):
            o.parent = h
            if side < 0: o.scale = (-1, 1, 1)
        halves.append(h)
    pages = []
    for k in range(3):
        pgo = box('pf%d%d' % (i, k), 0.0, W_ - 0.01, -Lb / 2 + 0.008, Lb / 2 - 0.008, 0, 0.001, MAT['paper'], outline=0.001)
        pgo.parent = piv; pages.append(pgo)
    BOOKS.append((piv, halves, pages))

# ------------------------------------------------------------------ glass shards (window blows out)
MAT['shard'] = None
def shard_mat():
    m = bpy.data.materials.new('shard'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    gl = node(nt, 'ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0.04
    tr = node(nt, 'ShaderNodeBsdfTransparent'); em = node(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (0.45, 0.8, 1.0, 1)
    E_ = val(nt, 'E', 0.0); link(nt, E_, em.inputs['Strength'])
    lw = node(nt, 'ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.3
    mx = node(nt, 'ShaderNodeMixShader'); link(nt, lw.outputs['Fresnel'], mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, gl.outputs[0], mx.inputs[2])
    ad = node(nt, 'ShaderNodeAddShader'); link(nt, mx.outputs[0], ad.inputs[0]); link(nt, em.outputs[0], ad.inputs[1])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, ad.outputs[0], o.inputs['Surface']); return m
MAT['shard'] = shard_mat()
SHARDS = []
_sr = np.random.RandomState(77)
for k in range(48):
    n_ = _sr.randint(3, 5); r_ = _sr.uniform(0.03, 0.12)
    angs = np.sort(_sr.uniform(0, 2 * np.pi, n_)); pts = [(r_ * _sr.uniform(0.5, 1.0) * math.cos(a), 0, r_ * _sr.uniform(0.5, 1.0) * math.sin(a)) for a in angs]
    o = mesh_obj('shard%d' % k, pts, [tuple(range(n_))], MAT['shard'])
    o.rotation_mode = 'XYZ'; o.hide_render = True
    ang = _sr.uniform(0, 2 * np.pi); rad0 = math.sqrt(_sr.uniform(0, 1)) * 1.05
    p0 = np.array([0.05 + rad0 * math.cos(ang), WY + 0.05, 1.35 + rad0 * math.sin(ang) * 0.75])
    v0 = np.array([_sr.normal(0, 0.8) + 0.6 * math.cos(ang), _sr.uniform(2.5, 6.0), _sr.normal(0.6, 0.9) + 0.6 * math.sin(ang)])
    w0 = _sr.uniform(-25, 25, 3)
    SHARDS.append((o, p0, v0, w0))
def shard_state(k, t):
    o, p0, v0, w0 = SHARDS[k]
    u = t - (M.TB + 0.08)
    if u < 0: return None
    p = p0 + v0 * u + np.array([0, 0, -4.9 * u * u]); r = w0 * u
    return p, r

# ------------------------------------------------------------------ arms (slim rigged hands)
HD = np.load(os.path.join(HERE, 'hand.npz'))
def skin_material():
    """warm natural skin: Principled (light SSS) + Toon bands; veins are thin emissive lines only (no cyan tint of the skin)."""
    m = bpy.data.materials.new('skin'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    VEIN = val(nt, 'VEIN', 0.0); GROW = val(nt, 'GROW', 0.0); T = val(nt, 'T', 0.0); GLOW = val(nt, 'GLOWSKIN', 0.0); RIM = val(nt, 'RIM', 0.0)
    nail = node(nt, 'ShaderNodeAttribute', attribute_name='nail'); rest = node(nt, 'ShaderNodeAttribute', attribute_name='rest')
    vmask = node(nt, 'ShaderNodeAttribute', attribute_name='vmask'); grow = node(nt, 'ShaderNodeAttribute', attribute_name='grow')
    oi = node(nt, 'ShaderNodeObjectInfo')
    rc = vm(nt, 'ADD', rest.outputs['Vector'], vscale(nt, (1, 1, 1), mth(nt, 'MULTIPLY', oi.outputs['Random'], 30.0)))
    skin = lin('#eab08e'); skin2 = lin('#d9927a'); nailc = lin('#eab3ad')
    # subtle skin tone variation (warmer knuckles / palm)
    nzs = node(nt, 'ShaderNodeTexNoise'); nzs.inputs['Scale'].default_value = 0.35; nzs.inputs['Detail'].default_value = 3; link(nt, rc, nzs.inputs['Vector'])
    mxs = node(nt, 'ShaderNodeMixRGB'); link(nt, mth(nt, 'MULTIPLY', nzs.outputs['Fac'], 0.6), mxs.inputs['Fac'])
    mxs.inputs['Color1'].default_value = (*skin, 1); mxs.inputs['Color2'].default_value = (*skin2, 1)
    nm = mth(nt, 'GREATER_THAN', nail.outputs['Fac'], 0.45)
    mx = node(nt, 'ShaderNodeMixRGB'); link(nt, nm, mx.inputs['Fac']); link(nt, mxs.outputs['Color'], mx.inputs['Color1']); mx.inputs['Color2'].default_value = (*nailc, 1)
    # veins
    mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.0, 0.28, 1.0); link(nt, rc, mp.inputs['Vector'])
    nz = node(nt, 'ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 0.6; nz.inputs['Detail'].default_value = 4; link(nt, rc, nz.inputs['Vector'])
    dv = vm(nt, 'ADD', mp.outputs['Vector'], vscale(nt, vm(nt, 'SUBTRACT', nz.outputs['Color'], (0.5, 0.5, 0.5)), 1.1))
    vo = node(nt, 'ShaderNodeTexVoronoi', voronoi_dimensions='3D', feature='DISTANCE_TO_EDGE'); vo.inputs['Scale'].default_value = 0.5; link(nt, dv, vo.inputs['Vector'])
    vo2 = node(nt, 'ShaderNodeTexVoronoi', voronoi_dimensions='3D', feature='DISTANCE_TO_EDGE'); vo2.inputs['Scale'].default_value = 2.1; link(nt, dv, vo2.inputs['Vector'])
    d = vo.outputs['Distance']; d2 = vo2.outputs['Distance']
    line = mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MULTIPLY', d, 70.0), clamp=True)           # soft-edged main veins
    line2 = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MULTIPLY', d2, 80.0), clamp=True), mth(nt, 'MULTIPLY', 0.6, mth(nt, 'SUBTRACT', VEIN, 1.0, clamp=True)))
    halo = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MULTIPLY', d, 22.0), clamp=True), 0.25)
    gm = mth(nt, 'LESS_THAN', grow.outputs['Fac'], mth(nt, 'ADD', GROW, mth(nt, 'MULTIPLY', nz.outputs['Fac'], 0.08)))
    pulse = mth(nt, 'ADD', 0.6, mth(nt, 'MULTIPLY', mth(nt, 'SINE', mth(nt, 'SUBTRACT', mth(nt, 'MULTIPLY', grow.outputs['Fac'], 18.0), mth(nt, 'MULTIPLY', T, 7.0))), 0.4))
    msk = mth(nt, 'MULTIPLY', mth(nt, 'MULTIPLY', vmask.outputs['Fac'], gm), mth(nt, 'MULTIPLY', pulse, VEIN))
    vl = mth(nt, 'MULTIPLY', mth(nt, 'MAXIMUM', line, line2), msk)
    vh = mth(nt, 'MULTIPLY', halo, msk)
    emit = vm(nt, 'ADD', vscale(nt, (0.35, 1.9, 3.0), vl), vscale(nt, (0.02, 0.12, 0.2), vh))
    # rim light from the energy (thin, only at grazing angles; does not wash the skin)
    lw = node(nt, 'ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.15
    rim = mth(nt, 'MULTIPLY', mth(nt, 'POWER', lw.outputs['Facing'], 6.0), RIM)
    emit = vm(nt, 'ADD', emit, vscale(nt, (0.25, 0.75, 1.0), rim))
    em_fn = lambda nt_: emit
    # build BSDFs directly here (need the vein-dependent base)
    pb = node(nt, 'ShaderNodeBsdfPrincipled')
    pb.inputs['Roughness'].default_value = 0.5; pb.inputs['Specular IOR Level'].default_value = 0.35
    pb.subsurface_method = 'BURLEY'; pb.inputs['Subsurface Weight'].default_value = 0.18; pb.inputs['Subsurface Radius'].default_value = (1.0, 0.38, 0.22); pb.inputs['Subsurface Scale'].default_value = 0.004
    tb = node(nt, 'ShaderNodeBsdfToon', component='DIFFUSE'); tb.inputs['Size'].default_value = 0.62; tb.inputs['Smooth'].default_value = 0.12
    link(nt, mx.outputs['Color'], pb.inputs['Base Color']); link(nt, mx.outputs['Color'], tb.inputs['Color'])
    mxs_ = node(nt, 'ShaderNodeMixShader'); mxs_.inputs[0].default_value = 0.42
    link(nt, pb.outputs[0], mxs_.inputs[1]); link(nt, tb.outputs[0], mxs_.inputs[2])
    em = node(nt, 'ShaderNodeEmission'); link(nt, emit, em.inputs['Color'])
    ad = node(nt, 'ShaderNodeAddShader'); link(nt, mxs_.outputs[0], ad.inputs[0]); link(nt, em.outputs[0], ad.inputs[1])
    o = node(nt, 'ShaderNodeOutputMaterial'); link(nt, ad.outputs[0], o.inputs['Surface'])
    return m
SKIN = skin_material()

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
    ob.data.materials.append(SKIN)
    add_outline(ob, 0.0009)
    return arm, ob
ARM_R, MESH_R = build_arm('armR')
ARM_L, MESH_L = build_arm('armL')
def cyl(name, mat, n=32, r0=1.0, r1=1.0):
    V = []; F = []
    for j, (rr, z) in enumerate(((r0, 0.0), (r1, 1.0))):
        for k in range(n): a = 2 * math.pi * k / n; V.append((rr * math.cos(a), rr * math.sin(a), z))
    for k in range(n): F.append((k, (k + 1) % n, n + (k + 1) % n, n + k))
    return mesh_obj(name, V, F, mat, True)
SLV = {}
for s in 'RL':
    up = cyl('slv_up' + s, MAT['sleeve'], r0=1.0, r1=0.85); cuff = cyl('slv_cuff' + s, MAT['sleeve'], r0=1.0, r1=0.95)
    for o in (up, cuff): add_outline(o, 0.002); o.rotation_mode = 'QUATERNION'
    SLV[s] = (up, cuff)
def place_cyl(o, a, b, r):
    a = Vector(a); b = Vector(b); d = b - a; L = d.length; z = d.normalized()
    x = z.cross(Vector((0, 0, 1)) if abs(z.z) < 0.9 else Vector((1, 0, 0))).normalized(); y = z.cross(x)
    o.matrix_world = Matrix(((x.x * r, y.x * r, z.x * L, a.x), (x.y * r, y.y * r, z.y * L, a.y), (x.z * r, y.z * r, z.z * L, a.z), (0, 0, 0, 1)))

# ------------------------------------------------------------------ lights (real, shadow casting)
def light(name, kind, color, energy, size=0.0, loc=(0, 0, 0)):
    ld = bpy.data.lights.new(name, kind); ld.color = color; ld.energy = energy
    if kind in ('POINT', 'SPOT'): ld.shadow_soft_size = size
    if kind == 'AREA': ld.size = size if size else 0.5
    if kind == 'SUN': ld.angle = math.radians(size or 1.0)
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o); o.location = loc
    return o
def aim(o, direction):
    o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Vector(direction).to_track_quat('-Z', 'Y')
LT = {}
LT['moon'] = light('moon', 'SUN', (0.62, 0.74, 1.0), 1.6, 0.8); aim(LT['moon'], (-0.15, -1.0, -0.62))
LT['window'] = light('window', 'AREA', (0.45, 0.58, 0.9), 45.0, loc=(0.0, WY - 0.05, 1.5))
LT['window'].data.shape = 'RECTANGLE'; LT['window'].data.size = WX1 - WX0; LT['window'].data.size_y = WZ1 - WZ0
aim(LT['window'], (0, -1, -0.15))
LT['city'] = light('citybounce', 'AREA', (1.0, 0.62, 0.38), 12.0, loc=(0.0, WY - 0.05, 0.75)); LT['city'].data.size = 2.4  # warm sodium glow from below
aim(LT['city'], (0, -1, 0.35))
LT['phone'] = light('phonel', 'AREA', (0.55, 0.68, 1.0), 0.6, loc=tuple(PHONE_POS + Vector((0, 0, 0.08)) + nz_ * 0.01)); LT['phone'].data.size = 0.08
aim(LT['phone'], tuple(nz_))
LT['lamp'] = light('lampl', 'POINT', (1.0, 0.64, 0.34), 0.0, 0.03, loc=tuple(shade.location + Vector((0, 0, -0.07))))
LT['glowR'] = light('glowR', 'POINT', (0.30, 0.82, 1.0), 0.0, 0.025)
LT['glowL'] = light('glowL', 'POINT', (0.30, 0.82, 1.0), 0.0, 0.025)
LT['glowRs'] = light('glowRs', 'POINT', (0.45, 0.85, 1.0), 0.0, 0.03)   # weaker copy that only touches the skin
LT['glowLs'] = light('glowLs', 'POINT', (0.45, 0.85, 1.0), 0.0, 0.03)
LT['burst'] = light('burst', 'POINT', (0.55, 0.88, 1.0), 0.0, 0.15)
LT['skinfill'] = light('skinfill', 'AREA', (1.0, 0.74, 0.56), 1.6); LT['skinfill'].data.size = 0.6   # warm key that follows the camera, skin only
LT['skinbounce'] = light('skinbounce', 'AREA', (1.0, 0.66, 0.48), 0.8); LT['skinbounce'].data.size = 0.8  # warm bounce from the blanket, skin only
for k in ('skinfill', 'skinbounce', 'glowRs', 'glowLs'):
    try: LT[k].data.use_shadow = True
    except Exception: pass

# light linking: skin-only lights touch the arms only; palm glow on the room does not tint the skin
ARMS = [MESH_R, MESH_L]
try:
    rx_skin = bpy.data.collections.new('rx_skin')
    for o in ARMS: rx_skin.objects.link(o)
    for k in ('skinfill', 'skinbounce', 'glowRs', 'glowLs'): LT[k].light_linking.receiver_collection = rx_skin
    rx_room = bpy.data.collections.new('rx_room')
    for o in list(sc.collection.objects):
        if o.type in ('MESH', 'CURVE', 'FONT') and o not in ARMS: rx_room.objects.link(o)
    for k in ('glowR', 'glowL'): LT[k].light_linking.receiver_collection = rx_room
    LIGHT_LINKING = True
except Exception as ex:
    print('light linking unavailable', ex); LIGHT_LINKING = False

# ------------------------------------------------------------------ FX materials + objects
def tube_glow_mat(name, col, core_strength, halo=False):
    """lightning core (hot white-cyan) or halo (soft cyan, fades toward silhouette)"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    S = val(nt, 'S', core_strength); A = val(nt, 'A', 1.0)
    em = node(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (*col, 1); link(nt, S, em.inputs['Strength'])
    o = node(nt, 'ShaderNodeOutputMaterial')
    if halo:
        lw = node(nt, 'ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
        a = mth(nt, 'MULTIPLY', mth(nt, 'POWER', lw.outputs['Facing'], 0.0001), 1.0)
        geo = node(nt, 'ShaderNodeNewGeometry'); ii = vm(nt, 'DOT_PRODUCT', geo.outputs['Normal'], geo.outputs['Incoming'], out=1)
        a = mth(nt, 'MULTIPLY', mth(nt, 'POWER', mth(nt, 'ABSOLUTE', ii), 2.0), A, clamp=True)
        tr = node(nt, 'ShaderNodeBsdfTransparent'); mx = node(nt, 'ShaderNodeMixShader')
        link(nt, a, mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, em.outputs[0], mx.inputs[2]); link(nt, mx.outputs[0], o.inputs['Surface'])
    else:
        link(nt, em.outputs[0], o.inputs['Surface'])
    return m
MAT['bolt'] = tube_glow_mat('bolt', (0.80, 0.95, 1.0), 9.0)
MAT['bolt_halo'] = tube_glow_mat('bolt_halo', (0.25, 0.7, 1.0), 2.2, halo=True)
MAT['spark'] = flat_emit('spark', (0.6, 0.95, 1.0), 6.0)
def glowcard_mat(name, col, ring=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = node(nt, 'ShaderNodeTexCoord'); A = val(nt, 'A', 1.0); S = val(nt, 'S', 1.0)
    r = vm(nt, 'LENGTH', tc.outputs['Object'], out=1)
    if ring:
        band = mth(nt, 'SUBTRACT', 1.0, mth(nt, 'MULTIPLY', mth(nt, 'ABSOLUTE', mth(nt, 'SUBTRACT', r, 0.85)), 9.0), clamp=True)
        inner = mth(nt, 'MULTIPLY', mth(nt, 'SUBTRACT', 1.0, mth(nt, 'DIVIDE', r, 0.85), clamp=True), 0.03)
        a = mth(nt, 'MULTIPLY', mth(nt, 'ADD', mth(nt, 'POWER', band, 2.0), inner), A, clamp=True)
    else:
        f = mth(nt, 'SUBTRACT', 1.0, r, clamp=True); a = mth(nt, 'MULTIPLY', mth(nt, 'POWER', f, 2.5), A, clamp=True)
    em = node(nt, 'ShaderNodeEmission'); em.inputs['Color'].default_value = (*col, 1); link(nt, S, em.inputs['Strength'])
    tr = node(nt, 'ShaderNodeBsdfTransparent'); mx = node(nt, 'ShaderNodeMixShader'); o = node(nt, 'ShaderNodeOutputMaterial')
    link(nt, a, mx.inputs[0]); link(nt, tr.outputs[0], mx.inputs[1]); link(nt, em.outputs[0], mx.inputs[2]); link(nt, mx.outputs[0], o.inputs['Surface'])
    return m
def card(name, mat):
    me = bpy.data.meshes.new(name); me.from_pydata([(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new(name, me); sc.collection.objects.link(o); me.materials.append(mat); camera_only(o); return o
MAT['orb'] = glowcard_mat('orb', (0.4, 0.88, 1.0))
MAT['ring'] = glowcard_mat('ring', (0.55, 0.9, 1.0), ring=True)
ORB = {s: card('orb' + s, MAT['orb']) for s in 'RL'}
RING = [card('ring%d' % k, MAT['ring']) for k in range(2)]
FXOBJ = []
CAM_D = bpy.data.cameras.new('cam'); CAM = bpy.data.objects.new('cam', CAM_D); sc.collection.objects.link(CAM); sc.camera = CAM
CAM_D.lens = 24; CAM_D.sensor_width = 36; CAM_D.clip_start = 0.01; CAM_D.clip_end = 200
CAM_D.dof.use_dof = True; CAM.rotation_mode = 'QUATERNION'
try: CAM_D.dof.aperture_blades = 7
except Exception: pass

def billboard(o, pos, size, cam_m):
    o.matrix_world = Matrix.Translation(Vector(pos)) @ (cam_m.to_3x3().to_4x4()) @ Matrix.Diagonal((size, size, size, 1))
def curve_obj(name, polylines, mat, bevel):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = bevel; cu.bevel_resolution = 2; cu.fill_mode = 'FULL'
    for pts, rad in polylines:
        if len(pts) < 2: continue
        sp = cu.splines.new('POLY'); sp.points.add(len(pts) - 1)
        arr = np.c_[np.asarray(pts, float), np.ones(len(pts))]
        sp.points.foreach_set('co', arr.ravel().tolist()); sp.points.foreach_set('radius', np.asarray(rad, float).tolist())
    o = bpy.data.objects.new(name, cu); sc.collection.objects.link(o); cu.materials.append(mat); camera_only(o); FXOBJ.append(o)
    return o
def bolt(a, b, rng, disp=0.22, levels=6, branch=0.0, r0=1.0):
    a = np.asarray(a, float); b = np.asarray(b, float)
    pts = [a, b]
    for l in range(levels):
        new = [pts[0]]
        for p, q in zip(pts[:-1], pts[1:]):
            d = q - p; L = np.linalg.norm(d) + 1e-9
            off = rng.normal(0, 1, 3); off -= d * np.dot(off, d) / (L * L)
            new += [(p + q) / 2 + off * disp * L / (1 + 0.35 * l), q]
        pts = new
    pts = np.array(pts); n = len(pts)
    rad = r0 * (1.0 - 0.75 * np.linspace(0, 1, n) ** 1.5) * (0.85 + 0.15 * rng.rand(n))
    out = [(pts, rad)]
    if branch > 0:
        for k in range(int(branch)):
            i = rng.randint(n // 5, n - 3); dirv = (pts[min(i + 3, n - 1)] - pts[i]); L = np.linalg.norm(b - a)
            tgt = pts[i] + (dirv / (np.linalg.norm(dirv) + 1e-9)) * L * rng.uniform(0.15, 0.35) + rng.normal(0, 1, 3) * L * 0.12
            out += bolt(pts[i], tgt, rng, disp, max(levels - 2, 2), 0, rad[i] * 0.5)
    return out

# compositor: lens distortion only (bloom, flash, blur, lids, fade in pov_post.py)
sc.use_nodes = True
ct = sc.node_tree; ct.nodes.clear()
rl = ct.nodes.new('CompositorNodeRLayers')
LD = ct.nodes.new('CompositorNodeLensdist'); LD.use_fit = True
ct.links.new(rl.outputs['Image'], LD.inputs['Image'])
co = ct.nodes.new('CompositorNodeComposite'); ct.links.new(LD.outputs['Image'], co.inputs['Image'])

def set_all_value(name, v):
    for m in bpy.data.materials:
        if m.node_tree and name in m.node_tree.nodes: m.node_tree.nodes[name].outputs[0].default_value = v
print('SCENE BUILT', 'light_linking' if LIGHT_LINKING else 'no-linking', flush=True)
