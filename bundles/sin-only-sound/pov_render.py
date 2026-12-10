# discovery run for sin-only-sound: list character contents + lineup renders
import bpy, os, sys, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
OUT = os.environ.get('OUTDIR', 'frames'); os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 16; sc.cycles.use_denoising = True
sc.render.resolution_x = 960; sc.render.resolution_y = 540
sc.view_settings.view_transform = 'AgX'
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; w.node_tree.nodes['Background'].inputs[0].default_value = (0.3, 0.3, 0.3, 1)
from mathutils import Vector
def load_char(name):
    path = '/tmp/%s.blend' % name
    parts = sorted(p for p in os.listdir(os.path.join(HERE, 'chars')) if p.startswith(name + '.blend.part'))
    with open(path, 'wb') as fo:
        for p in parts: fo.write(open(os.path.join(HERE, 'chars', p), 'rb').read())
    with bpy.data.libraries.load(path) as (src, dst):
        print('SCENE DISC', name, 'collections', list(src.collections), 'objects', len(src.objects), 'images', list(src.images)[:40], flush=True)
        dst.collections = [name]
    col = bpy.data.collections[name]; sc.collection.children.link(col)
    return col
xs = {'girl': -1.6, 'zA': -0.8, 'zB': 0.0, 'zC': 0.8, 'boy': 1.6}
for n in ('girl', 'zA', 'zB', 'zC', 'boy'):
    col = load_char(n)
    for o in col.objects:
        info = dict(name=o.name, type=o.type)
        if o.type == 'MESH':
            V = [o.matrix_world @ v.co for v in o.data.vertices]
            info.update(nv=len(V), zmin=round(min(v.z for v in V), 3), zmax=round(max(v.z for v in V), 3),
                        mats=[(s.material.name if s.material else None) for s in o.material_slots], mods=[(m.type, m.name) for m in o.modifiers],
                        vgroups=len(o.vertex_groups))
            if o.data.shape_keys: info['skeys'] = [k.name for k in o.data.shape_keys.key_blocks][:60]
            # foot check: verts below 0.1 m
            info['nfoot'] = sum(1 for v in V if v.z < 0.08)
        if o.type == 'ARMATURE': info['bones'] = [b.name for b in o.data.bones]
        print('SCENE DISC', n, json.dumps(info), flush=True)
    rig = bpy.data.objects[n + '_Rig']; rig.location.x = xs[n]
    # material node dump for clothes
    for o in col.objects:
        if o.type == 'MESH':
            for s in o.material_slots:
                m = s.material
                if m and m.node_tree:
                    print('SCENE DISCMAT', n, o.name, m.name, [(nd.type, getattr(getattr(nd, 'image', None), 'name', '')) for nd in m.node_tree.nodes], flush=True)
cam_d = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cam_d); sc.collection.objects.link(cam); sc.camera = cam
L = bpy.data.lights.new('k', 'AREA'); L.energy = 600; L.size = 3; lo = bpy.data.objects.new('k', L); sc.collection.objects.link(lo); lo.location = (0, -4, 3)
lo.rotation_euler = (math.radians(55), 0, 0)
def shoot(fn, loc, rot, lens):
    cam.location = loc; cam.rotation_euler = [math.radians(a) for a in rot]; cam_d.lens = lens
    sc.render.filepath = os.path.join(OUT, fn); bpy.ops.render.render(write_still=True); print('FRAME', fn, flush=True)
shoot('0001.png', (0, -6.5, 1.0), (88, 0, 0), 35)
shoot('0002.png', (0, -3.2, 1.62), (90, 0, 0), 50)   # faces
shoot('0003.png', (0, -3.0, 0.35), (85, 0, 0), 40)   # feet
print('DONE')
