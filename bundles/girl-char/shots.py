# shots.py — lighting + cameras for the girl character (concept-sheet look: charcoal bg, cool key, red rims)
import bpy, os, math
import numpy as np
from mathutils import Vector
import gl as L
from gl import light, aim, set_cam

def world_bg():
    sc = L.G['sc']; w = sc.world.node_tree; bg = w.nodes['Background']; lp = w.nodes.new('ShaderNodeLightPath')
    mx = w.nodes.new('ShaderNodeMixRGB'); mx.inputs[1].default_value = (0.012, 0.012, 0.014, 1); mx.inputs[2].default_value = (0.030, 0.030, 0.033, 1)
    w.links.new(lp.outputs['Is Camera Ray'], mx.inputs[0]); w.links.new(mx.outputs[0], bg.inputs[0])
    # backdrop: soft radial red glow behind the shoulders, like the concept sheet
    bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0.45, 0.45), rotation=(math.radians(90), 0, 0))
    p = bpy.context.object; p.name = 'backdrop'
    m = bpy.data.materials.new('backdrop'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    tc = L.node(nt, 'ShaderNodeTexCoord'); x, y, z = L.sep(nt, tc.outputs['Object'])
    r = L.mth(nt, 'SQRT', L.mth(nt, 'ADD', L.mth(nt, 'MULTIPLY', x, x), L.mth(nt, 'MULTIPLY', L.mth(nt, 'SUBTRACT', y, -0.02), L.mth(nt, 'SUBTRACT', y, -0.02))))
    g = L.mth(nt, 'SUBTRACT', 1.0, L.mth(nt, 'DIVIDE', r, 0.5), clamp=True); g = L.mth(nt, 'POWER', g, 2.0)
    col = L.mixc(nt, L.mth(nt, 'MULTIPLY', g, float(os.environ.get('BGGLOW', '0.55'))), L.lin('#1b1b1e'), L.lin('#4a1210'))
    em = L.node(nt, 'ShaderNodeEmission'); L.link(nt, col, em.inputs['Color']); em.inputs['Strength'].default_value = 1.0
    o = L.node(nt, 'ShaderNodeOutputMaterial'); L.link(nt, em.outputs[0], o.inputs['Surface']); p.data.materials.append(m)
    L.camera_only(p)
    return p

def lights(head_c, key=None, rim=None):
    tgt = Vector(head_c)
    key = key if key is not None else float(os.environ.get('KEY', '4.5'))
    rim = rim if rim is not None else float(os.environ.get('RIM', '9'))
    k = light('key', 'AREA', (1.0, 0.96, 0.93), key, 0.4, tuple(tgt + Vector((-0.6, -0.9, 0.45)))); aim(k, tuple(tgt - k.location))
    f = light('fill', 'AREA', (0.85, 0.88, 1.0), key * 0.12, 1.2, tuple(tgt + Vector((0.8, -0.7, 0.05)))); aim(f, tuple(tgt - f.location))
    t = light('top', 'AREA', (0.9, 0.92, 1.0), key * 0.15, 0.6, tuple(tgt + Vector((0.0, -0.1, 0.7)))); aim(t, tuple(tgt - t.location))
    r1 = light('rimR', 'AREA', (1.0, 0.10, 0.06), rim, 0.4, tuple(tgt + Vector((0.5, 0.6, 0.05)))); aim(r1, tuple(tgt - r1.location + Vector((0, 0, -0.1))))
    r2 = light('rimL', 'AREA', (1.0, 0.10, 0.06), rim * 0.35, 0.4, tuple(tgt + Vector((-0.5, 0.65, 0.0)))); aim(r2, tuple(tgt - r2.location + Vector((0, 0, -0.1))))
    return k, f, t, r1, r2

def cam_orbit(target, yaw_deg, dist, lens, pitch_deg=0.0, fstop=8.0):
    yaw = math.radians(yaw_deg); pt = math.radians(pitch_deg); t = Vector(target)
    eye = t + Vector((math.sin(yaw) * math.cos(pt), -math.cos(yaw) * math.cos(pt), math.sin(pt))) * dist
    return set_cam(eye, t, lens=lens, fstop=fstop)
