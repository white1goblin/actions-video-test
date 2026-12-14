# Rig test step 2: render every face preset (pose assets Eye_* / Mouth_*) of the R-G rig (Rig by Ra-gu, MIT) as face close-ups,
# dump their non-default channels and the eye/mouth colour props, so expressions can be picked by look.
# usage: blender -b $RIG_BLEND -P rig_presets.py -- OUTDIR
import bpy, sys, os, math, time, json
from mathutils import Vector
OUT = sys.argv[sys.argv.index("--") + 1]
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
try: sc.render.image_settings.media_type = "IMAGE"
except Exception: pass
sc.render.image_settings.file_format = "PNG"
sc.render.engine = "CYCLES"; sc.cycles.samples = 8; sc.cycles.device = "CPU"
sc.cycles.use_denoising = False
sc.render.resolution_x = 240; sc.render.resolution_y = 240
arm = bpy.data.objects["R-G MC Rig v1.0"]
if arm.animation_data: arm.animation_data.action = None
sc.frame_set(1)
w = sc.world or bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
bg = w.node_tree.nodes.get("Background") or w.node_tree.nodes.new("ShaderNodeBackground")
bg.inputs[0].default_value = (0.55, 0.7, 0.95, 1); bg.inputs[1].default_value = 1.2
sun = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); sc.collection.objects.link(sun); sun.data.energy = 3
sun.rotation_euler = (math.radians(40), 0, math.radians(20))
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = 0.62
cam.location = (0, -3, 1.70); cam.rotation_euler = (math.radians(90), 0, 0)
LOG = []
def fcurves_of(act):
    out = []
    for lay in act.layers:
        for st in lay.strips:
            for cb in st.channelbags: out += list(cb.fcurves)
    return out
DEF = {"location": 0.0, "rotation_quaternion": None, "scale": 1.0, "rotation_euler": 0.0}
base = {}
def snapshot():
    d = {}
    for pb in arm.pose.bones:
        d[pb.name] = (tuple(pb.location), tuple(pb.rotation_quaternion), tuple(pb.rotation_euler), tuple(pb.scale))
    return d
base = snapshot()
def restore():
    for pb in arm.pose.bones:
        l, q, e, s = base[pb.name]; pb.location = l; pb.rotation_quaternion = q; pb.rotation_euler = e; pb.scale = s
def apply(act):
    ch = []
    for fc in fcurves_of(act):
        v = fc.evaluate(1.0)
        try:
            prop = arm.path_resolve(fc.data_path)
            if hasattr(prop, "__len__") and not isinstance(prop, str):
                old = prop[fc.array_index]; prop[fc.array_index] = v
            else:
                old = prop
                # scalar: set via owner
                owner_path, attr = fc.data_path.rsplit(".", 1) if "." in fc.data_path.split("]")[-1] else (None, None)
                if owner_path: setattr(arm.path_resolve(owner_path), attr, v)
                else: exec("arm.%s = v" % fc.data_path) if not fc.data_path.startswith("[") else None
            if "bbone" not in fc.data_path and abs(v - (1.0 if ("scale" in fc.data_path or (fc.data_path.endswith("rotation_quaternion") and fc.array_index == 0)) else 0.0)) > 1e-4:
                ch.append("%s[%d]=%.3f" % (fc.data_path, fc.array_index, v))
        except Exception as e:
            ch.append("ERR %s %s" % (fc.data_path, e))
    return ch
acts = sorted([a for a in bpy.data.actions if a.asset_data], key=lambda a: a.name)
for a in acts:
    restore()
    ch = apply(a)
    if a.name.startswith("Mouth"):      # keep default eyes for mouth sheets
        pass
    bpy.context.view_layer.update()
    sc.render.filepath = os.path.join(OUT, "preset_%s.png" % a.name)
    t = time.time(); bpy.ops.render.render(write_still=True)
    LOG.append("%s (%.1fs): %s" % (a.name, time.time() - t, "; ".join(ch)))
    print(LOG[-1])
restore()
# colour props on the face-edit bones + eye material nodes
for bn in ("R_eye_edit", "R_eye_edit.001", "L_eye_edit", "L_eye_edit.001", "Mouse_edit"):
    pb = arm.pose.bones[bn]
    LOG.append("PROPS %s %s" % (bn, {k: (list(pb[k]) if hasattr(pb[k], "__len__") and not isinstance(pb[k], str) else pb[k]) for k in pb.keys() if k != "mmd_bone"}))
for mn in ("R_eye_color", "L_eye_color", "Mouse", "Pupils(右目)", "Pupils(左目)", "L_Eye_Reflection"):
    m = bpy.data.materials[mn]
    for n in m.node_tree.nodes:
        ins = []
        for i in n.inputs:
            if i.is_linked: ins.append("%s<-link" % i.name)
            elif hasattr(i, "default_value"):
                try: dv = list(i.default_value)
                except TypeError: dv = i.default_value
                ins.append("%s=%s" % (i.name, dv))
        LOG.append("MAT %s | %s %s | %s" % (mn, n.type, n.name, ins))
    if m.animation_data and m.animation_data.drivers:
        for d in m.animation_data.drivers:
            LOG.append("MATDRV %s %s %s %s" % (mn, d.data_path, d.driver.expression, [(v.name, [(t.id.name if t.id else None, t.data_path) for t in v.targets]) for v in d.driver.variables]))
g = bpy.data.node_groups["Iris_Color"]
for n in g.nodes:
    LOG.append("IRISGRP %s %s %s" % (n.type, n.name, [(i.name, i.is_linked) for i in n.inputs]))
for lk in g.links: LOG.append("IRISLINK %s.%s -> %s.%s" % (lk.from_node.name, lk.from_socket.name, lk.to_node.name, lk.to_socket.name))
# limits of the face bones (to know the useful ranges)
for bn in ("Eye_Open", "R_Upper_Eyelid", "R_Lower_Eyelid", "L_Upper_Eyelid", "L_Lower_Eyelid", "Lip", "Pupils_Position", "R_Eye", "L_Eye", "Eye", "Pupils", "R_Pupils", "R_Pupils.001"):
    pb = arm.pose.bones[bn]
    for c in pb.constraints:
        dd = {k: round(getattr(c, k), 3) for k in dir(c) if (k.startswith("min_") or k.startswith("max_")) and isinstance(getattr(c, k), float)}
        uu = {k: getattr(c, k) for k in dir(c) if k.startswith("use_") and isinstance(getattr(c, k), bool) and getattr(c, k)}
        LOG.append("LIMIT %s %s %s %s %s owner_space=%s" % (bn, c.type, c.name, dd, uu, getattr(c, "owner_space", "")))
LOG.append("ARM matrix %s scale %s rot %s" % (tuple(arm.location), tuple(arm.scale), tuple(arm.rotation_euler)))
# the Face mesh: materials / uv layers
fm = bpy.data.objects["Face"]
LOG.append("FACE uv=%s mats=%s" % ([u.name for u in fm.data.uv_layers], [s.material.name for s in fm.material_slots]))
eo = bpy.data.objects["Eye.001"]
LOG.append("EYE.001 uv=%s mats=%s polys=%d" % ([u.name for u in eo.data.uv_layers], [s.material.name for s in eo.material_slots], len(eo.data.polygons)))
open(os.path.join(OUT, "presets.txt"), "w").write("\n".join(LOG))
# a front full-body render with defaults (skin check)
sc.render.resolution_x = 480; sc.render.resolution_y = 720
cam.data.ortho_scale = 2.3; cam.location = (0, -4, 1.0)
sc.render.filepath = os.path.join(OUT, "full_front.png"); bpy.ops.render.render(write_still=True)
cam.location = (0, 4, 1.0); cam.rotation_euler = (math.radians(90), 0, math.radians(180))
sc.render.filepath = os.path.join(OUT, "full_back.png"); bpy.ops.render.render(write_still=True)
