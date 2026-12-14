# Rig test: dump the structure of the R-G Simple MC Rig (Rig by Ra-gu, MIT) and render a front + 3/4 preview with its default skin.
# usage: blender -b R-G_Rig_v1.0.blend -P rig_inspect.py -- OUTDIR
import bpy, sys, os, json, math, time
from mathutils import Vector
OUT = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/out"
os.makedirs(OUT, exist_ok=True)
L = []
def p(*a):
    s = " ".join(str(x) for x in a); print(s); L.append(s)

def fcurves_of(act):
    out = []
    try:
        for lay in act.layers:
            for st in lay.strips:
                for cb in st.channelbags:
                    out += list(cb.fcurves)
    except Exception:
        pass
    if not out:
        try: out = list(act.fcurves)
        except Exception: pass
    return out

p("BLENDER", bpy.app.version_string)
p("=== SCENES", [(s.name, s.render.engine, s.frame_start, s.frame_end) for s in bpy.data.scenes])
p("=== COLLECTIONS")
for c in bpy.data.collections:
    p(" ", c.name, "objs=", [o.name for o in c.objects], "children=", [x.name for x in c.children], "hide_render=", c.hide_render)
p("=== OBJECTS")
for o in bpy.data.objects:
    p(" ", repr(o.name), o.type, "parent=", o.parent.name if o.parent else None, "pbone=", o.parent_bone, "loc=", tuple(round(v, 3) for v in o.matrix_world.translation),
      "dims=", tuple(round(v, 3) for v in o.dimensions), "hide_render=", o.hide_render, "hide_vp=", o.hide_viewport,
      "mats=", [s.material.name if s.material else None for s in o.material_slots], "mods=", [(m.type, m.name) for m in o.modifiers])
    if o.keys():
        d = {}
        for k in o.keys():
            try: v = o[k]; d[k] = v if isinstance(v, (int, float, str, bool)) else str(type(v))
            except Exception: pass
        p("    props:", d)
p("=== IMAGES")
for im in bpy.data.images:
    p(" ", repr(im.name), im.filepath, tuple(im.size), "packed=", bool(im.packed_file), "users=", im.users, "cs=", im.colorspace_settings.name)
p("=== MATERIALS")
for m in bpy.data.materials:
    if m.node_tree:
        p(" ", repr(m.name), [(n.type, n.name, getattr(n, "interpolation", None), n.image.name if getattr(n, "image", None) else None,
                             n.node_tree.name if getattr(n, "node_tree", None) else None) for n in m.node_tree.nodes])
p("=== NODEGROUPS", [(g.name, g.bl_idname) for g in bpy.data.node_groups])
for a in [o for o in bpy.data.objects if o.type == "ARMATURE"]:
    p("=== ARMATURE", a.name, "bones=", len(a.pose.bones), "bcolls=", [(bc.name, bc.is_visible) for bc in a.data.collections_all])
    for pb in a.pose.bones:
        props = {}
        for k in pb.keys():
            try:
                v = pb[k]; props[k] = v if isinstance(v, (int, float, str, bool)) else str(v)
            except Exception: pass
        p("  BONE", repr(pb.name), "parent=", pb.parent.name if pb.parent else None, "head=", tuple(round(v, 3) for v in pb.bone.head_local),
          "tail=", tuple(round(v, 3) for v in pb.bone.tail_local), "deform=", pb.bone.use_deform, "rot=", pb.rotation_mode,
          "lockloc=", tuple(pb.lock_location), "props=", props, "cons=", [(c.type, c.name, getattr(c, "subtarget", "")) for c in pb.constraints],
          "colls=", [bc.name for bc in pb.bone.collections], "shape=", pb.custom_shape.name if pb.custom_shape else None)
    if a.animation_data:
        p("  armature drivers:", len(a.animation_data.drivers))
        for d in list(a.animation_data.drivers)[:80]:
            p("   DRV", d.data_path, d.array_index, d.driver.expression, [(v.name, [(t.id.name if t.id else None, t.bone_target, t.data_path, t.transform_type) for t in v.targets]) for v in d.driver.variables])
p("=== OTHER DRIVERS")
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.shape_keys, bpy.data.node_groups):
    for idb in coll:
        ad = getattr(idb, "animation_data", None)
        if ad and ad.drivers and not (idb.__class__.__name__ == "Object" and idb.type == "ARMATURE"):
            p(" ", idb.__class__.__name__, idb.name, len(ad.drivers))
            for d in list(ad.drivers)[:40]:
                p("   DRV", d.data_path, d.array_index, d.driver.expression, [(v.name, [(t.id.name if t.id else None, t.bone_target, t.data_path) for t in v.targets]) for v in d.driver.variables])
for m in bpy.data.meshes:
    if m.shape_keys:
        p("SHAPEKEYS", m.name, [k.name for k in m.shape_keys.key_blocks])
p("=== ACTIONS")
for act in bpy.data.actions:
    fcs = fcurves_of(act)
    p(" ", repr(act.name), "asset=", bool(act.asset_data), "catalog=", act.asset_data.catalog_simple_name if act.asset_data else None,
      "frames=", tuple(act.frame_range), "fcurves=", len(fcs))
    for fc in fcs[:60]:
        kp = fc.keyframe_points
        p("     FC", fc.data_path, fc.array_index, [round(k.co[1], 3) for k in kp][:4])
p("=== TEXTS", [t.name for t in bpy.data.texts])
for t in bpy.data.texts:
    p("--- TEXT", t.name); p(t.as_string()[:4000])

open(os.path.join(OUT, "rig_inspect.txt"), "w").write("\n".join(L))

# ---------- preview renders ----------
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.device = "CPU"
try: sc.cycles.use_denoising = True
except Exception: pass
sc.render.resolution_x = 960; sc.render.resolution_y = 960; sc.render.resolution_percentage = 100
sc.render.film_transparent = False
w = sc.world or bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background")
if bg: bg.inputs[0].default_value = (0.6, 0.75, 0.95, 1); bg.inputs[1].default_value = 1.0
mins = Vector((1e9,) * 3); maxs = Vector((-1e9,) * 3)
for o in bpy.data.objects:
    if o.type == "MESH" and not o.hide_render and o.visible_get():
        for c in o.bound_box:
            v = o.matrix_world @ Vector(c); mins = Vector(map(min, mins, v)); maxs = Vector(map(max, maxs, v))
p("MESH BBOX", tuple(mins), tuple(maxs))
ctr = (mins + maxs) / 2; hgt = max(maxs.z - mins.z, 0.5)
sun = bpy.data.objects.new("insp_sun", bpy.data.lights.new("insp_sun", "SUN")); sc.collection.objects.link(sun)
sun.data.energy = 3.0; sun.rotation_euler = (math.radians(50), 0, math.radians(30))
cam = bpy.data.objects.new("insp_cam", bpy.data.cameras.new("insp_cam")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.lens = 50
def shoot(name, az, el, dist, target, lens=50):
    cam.data.lens = lens
    d = Vector((math.sin(math.radians(az)) * math.cos(math.radians(el)), -math.cos(math.radians(az)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
    cam.location = target + d * dist
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, name)
    t = time.time(); bpy.ops.render.render(write_still=True); p("RENDER_SECONDS", name, round(time.time() - t, 1))
# MC players face -Y in most rigs; render both sides so we learn the front
shoot("insp_front_negY.png", 0, 8, hgt * 2.6, ctr)
shoot("insp_front_posY.png", 180, 8, hgt * 2.6, ctr)
shoot("insp_34.png", 35, 15, hgt * 2.8, ctr)
head_c = Vector((ctr.x, ctr.y, maxs.z - hgt * 0.13))
shoot("insp_face_negY.png", 0, 2, hgt * 0.9, head_c, 60)
shoot("insp_face_posY.png", 180, 2, hgt * 0.9, head_c, 60)
open(os.path.join(OUT, "rig_inspect.txt"), "w").write("\n".join(L))
