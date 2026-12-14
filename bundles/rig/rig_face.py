# Custom face piece for the R-G Simple MC Rig (Rig by Ra-gu, MIT): thin voxel slabs just in front of the head's front face,
# parented to the rig's 'head' bone (so they follow every head/body motion) and driven by plain custom properties on the
# armature object through drivers (keyframeable, no Python needed at render time: simple driver expressions only).
#
# Face space (one unit = one skin pixel): u = column from the viewer's left edge of the face (0..8), v = row from the top (0..8).
# The face root empty sits at the face's top-left corner: local X = +u, local Z = -v, local -Y = out of the face.
#
# build_face(arm, tag, style, mats) with style "mikey" (dot eyes, brows, derp mouth) or "jj" (open-mouth piece only).
# Properties (all floats, on the armature object):
#   face_blink        0 open .. 1 closed (squashes the eyes vertically)
#   face_eye_size     1 = official 1 px dot; 2 = wide (grows up/down and inward from the face edge)
#   face_eye_y        px, + = up
#   face_brow_y       px, + = up (both brows)          face_brow_L_y / face_brow_R_y : extra per side (L = character's left)
#   face_brow_tilt    degrees, + = inner ends up (worried/scared), - = inner ends down (angry)
#   face_mouth_open   0 closed (Mikey: 1 px black line; JJ: thin dark line) .. 1 (Mikey: official derp grin) .. 2 big
#   face_mouth_width  px (Mikey official 4; JJ 0 = no mouth)
#   face_mouth_smile  -1..1 px: corners up (+) / down (-)
#   face_mouth_notch  Mikey only: px of the official lower-left notch (1 official, 0 = plain box)
#   face_mouth_x / face_mouth_y   px shift (+x = viewer right, +y = up)
#   face_tongue       0..1 tongue size
import bpy, math
from mathutils import Matrix

DEFAULTS = {
    "mikey": dict(face_blink=0.0, face_eye_size=1.0, face_eye_y=0.0, face_brow_y=0.0, face_brow_tilt=0.0, face_brow_L_y=0.0,
                  face_brow_R_y=0.0, face_mouth_open=1.0, face_mouth_width=4.0, face_mouth_smile=0.0, face_mouth_notch=1.0,
                  face_mouth_x=0.0, face_mouth_y=0.0, face_tongue=1.0),
    "jj": dict(face_mouth_open=0.0, face_mouth_width=0.0, face_mouth_smile=0.0, face_mouth_x=0.0, face_mouth_y=0.0, face_tongue=1.0),
}
VARS = {"b": "face_blink", "s": "face_eye_size", "ey": "face_eye_y", "by": "face_brow_y", "bt": "face_brow_tilt",
        "bl": "face_brow_L_y", "br": "face_brow_R_y", "mo": "face_mouth_open", "mw": "face_mouth_width", "ms": "face_mouth_smile",
        "nt": "face_mouth_notch", "mx": "face_mouth_x", "my": "face_mouth_y", "tg": "face_tongue"}

def flat_mat(name, rgb, rough=0.85, emit=0.0):
    m = bpy.data.materials.new(name)
    try: m.use_nodes = True
    except Exception: pass
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = tuple(rgb) + (1.0,)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.2
    if emit:
        b.inputs["Emission Color"].default_value = tuple(rgb) + (1.0,); b.inputs["Emission Strength"].default_value = emit
    return m

def s2l(h):      # sRGB hex -> linear rgb
    def c(v):
        v = int(v, 16) / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    h = h.lstrip("#"); return (c(h[0:2]), c(h[2:4]), c(h[4:6]))

def slab(name, x0, x1, z0, z1, y0, y1, mat, parent, col):
    """box mesh in face space; the object's origin is the face-space origin of its anchor (set by location drivers)"""
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7), (3, 2, 1, 0)]
    me = bpy.data.meshes.new(name); me.from_pydata(v, [], f); me.update()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); col.objects.link(ob)
    ob.parent = parent
    ob.visible_shadow = False        # pieces are 0.1 px proud of the face: no self-shadow speckle
    return ob

def drive(ob, path, idx, expr, arm, names):
    fc = ob.driver_add(path, idx)
    for m in list(fc.modifiers): fc.modifiers.remove(m)
    d = fc.driver; d.type = "SCRIPTED"
    for n in names:
        var = d.variables.new(); var.name = n; var.type = "SINGLE_PROP"
        var.targets[0].id_type = "OBJECT"; var.targets[0].id = arm; var.targets[0].data_path = '["%s"]' % VARS[n]
    d.expression = expr
    return fc

def build_face(arm, tag, style, col):
    for k, v in DEFAULTS[style].items(): arm[k] = float(v)
    bpy.context.view_layer.update()
    root = bpy.data.objects.new("face_" + tag, None); col.objects.link(root)
    root.empty_display_size = 2
    root.parent = arm; root.parent_type = "BONE"; root.parent_bone = "head"
    bpy.context.view_layer.update()
    # armature space: X forward (face at x = +4), Y = character's left (= viewer's right), Z up; head cube z 12..20
    M = Matrix(((0, -1, 0, 4.0), (1, 0, 0, -4.0), (0, 0, 1, 20.0), (0, 0, 0, 1)))
    root.matrix_world = arm.matrix_world @ M
    bpy.context.view_layer.update()
    P = {}
    Y0, Y1 = -0.12, -0.03        # slab depth: 0.03..0.12 px in front of the face
    if style == "mikey":
        blk = flat_mat("faceblk_" + tag, s2l("070707"), 0.7)
        brow = flat_mat("facebrow_" + tag, s2l("099f13"), 0.85)
        red = flat_mat("facetongue_" + tag, s2l("eb0900"), 0.6)
        # dot eyes in the outermost columns, row 4 (official). Origin at the face edge, mid-row; grow inward + up/down.
        for side, x0, x1, u in (("R", 0.0, 1.0, 0.0), ("L", -1.0, 0.0, 8.0)):
            e = slab("eye%s_%s" % (side, tag), x0, x1, -0.5, 0.5, Y0, Y1, blk, root, col); P["eye" + side] = e
            e.location = (u, 0, -4.5)
            drive(e, "location", 2, "-4.5 + ey", arm, ["ey"])
            drive(e, "scale", 0, "1 + (s - 1) * 0.6", arm, ["s"])
            drive(e, "scale", 2, "max(0.12, s * (1 - 0.88 * b))", arm, ["s", "b"])
        # brows: official bright-green pixel at row 2, cols 1 and 6 -> 1.6 x 0.9 px slab centred there, tiltable
        for side, u, sg, extra in (("R", 1.5, -1, "br"), ("L", 6.5, 1, "bl")):
            w = slab("brow%s_%s" % (side, tag), -0.8, 0.8, -0.45, 0.45, Y0, Y1, brow, root, col); P["brow" + side] = w
            w.location = (u, 0, -2.5)
            drive(w, "location", 2, "-2.5 + by + %s" % extra, arm, ["by", extra])
            drive(w, "rotation_euler", 1, "%s * radians(bt)" % ("-1" if sg < 0 else "1"), arm, ["bt"])
        # derp mouth (official: row 5 black cols 2..5; row 6 black col 3, red tongue cols 4..5, col 2 = skin notch)
        bar = slab("mouthbar_" + tag, 0, 1, -1, 0, Y0, Y1, blk, root, col)
        drive(bar, "location", 0, "2 + mx", arm, ["mx"]); drive(bar, "location", 2, "-5 + my", arm, ["my"])
        drive(bar, "scale", 0, "max(0.0001, mw)", arm, ["mw"])
        low = slab("mouthlow_" + tag, 0, 1, -1, 0, Y0, Y1, blk, root, col)
        drive(low, "location", 0, "2 + mx + nt", arm, ["mx", "nt"]); drive(low, "location", 2, "-6 + my", arm, ["my"])
        drive(low, "scale", 0, "max(0.0001, mw - nt)", arm, ["mw", "nt"])
        drive(low, "scale", 2, "max(0.0001, mo)", arm, ["mo"])
        tng = slab("tongue_" + tag, 0, 1, 0, 1, Y0 - 0.04, Y1 - 0.02, red, root, col)      # anchored at its bottom
        drive(tng, "location", 0, "2 + mx + mw - min(2, mw - nt)", arm, ["mx", "mw", "nt"])
        drive(tng, "location", 2, "-6 + my - mo", arm, ["my", "mo"])
        drive(tng, "scale", 0, "max(0.0001, min(2, mw - nt) * (0.5 + 0.5 * tg)) if tg * mo > 0.02 else 0.0001", arm, ["mw", "nt", "tg", "mo"])
        drive(tng, "scale", 2, "max(0.0001, min(1.0, mo) * tg)", arm, ["mo", "tg"])
        for side, ux in (("R", "1.3 + mx"), ("L", "2 + mx + mw")):    # corners: 0.7 px column above (smile) / below (frown) each end
            c = slab("mouthcorner%s_%s" % (side, tag), 0, 0.7, 0, 1, Y0, Y1, blk, root, col)
            drive(c, "location", 0, ux, arm, ["mx", "mw"] if side == "L" else ["mx"])
            drive(c, "location", 2, "(-5 + my) if ms >= 0 else (-6 + my - abs(ms))", arm, ["my", "ms"])
            drive(c, "scale", 2, "max(0.0001, abs(ms))", arm, ["ms"])
            drive(c, "scale", 0, "1 if abs(ms) > 0.02 else 0.0001", arm, ["ms"])
            P["corner" + side] = c
        P.update(bar=bar, low=low, tongue=tng)
    else:  # jj: dark interior, white teeth row on top, pink tongue at the bottom; centred at col 4, top at row 6
        dark = flat_mat("mouthdark_" + tag, s2l("2a0806"), 0.8)
        teeth = flat_mat("teeth_" + tag, s2l("f2f0ea"), 0.5)
        pink = flat_mat("jjtongue_" + tag, s2l("e0505a"), 0.55)
        H = "max(0.0001, 0.45 + 1.35 * min(1, mo))"      # max 1.8 px: keeps a skin row under the mouth
        mdark = slab("mouth_" + tag, -0.5, 0.5, -1, 0, Y0, Y1, dark, root, col)
        drive(mdark, "location", 0, "4 + mx", arm, ["mx"]); drive(mdark, "location", 2, "-6 + my", arm, ["my"])
        drive(mdark, "scale", 0, "max(0.0001, mw)", arm, ["mw"]); drive(mdark, "scale", 2, H, arm, ["mo"])
        tt = slab("teeth_" + tag, -0.5, 0.5, -1, 0, Y0 - 0.04, Y1 - 0.02, teeth, root, col)
        drive(tt, "location", 0, "4 + mx", arm, ["mx"]); drive(tt, "location", 2, "-6 + my", arm, ["my"])
        drive(tt, "scale", 0, "max(0.0001, mw - 0.3) if mo > 0.27 else 0.0001", arm, ["mw", "mo"])
        drive(tt, "scale", 2, "max(0.0001, min(0.45, (mo - 0.25) * 0.9))", arm, ["mo"])
        tn = slab("jjtongue_" + tag, -0.5, 0.5, 0, 1, Y0 - 0.04, Y1 - 0.02, pink, root, col)
        drive(tn, "location", 0, "4 + mx + 0.25", arm, ["mx"])
        drive(tn, "location", 2, "-6 + my - (%s)" % H.split("#")[0].strip().replace("max(0.0001, ", "(", 1), arm, ["my", "mo"])
        drive(tn, "scale", 0, "max(0.0001, (mw - 1.2) * tg) if tg * mo > 0.02 else 0.0001", arm, ["mw", "tg", "mo"])
        drive(tn, "scale", 2, "max(0.0001, min(0.7, mo * 0.75) * tg)", arm, ["mo", "tg"])
        P.update(mouth=mdark, teeth=tt, tongue=tn)
    P["root"] = root
    return P

def set_face(arm, **kw):
    for k, v in kw.items():
        key = k if k.startswith("face_") else "face_" + k
        if key not in arm.keys(): raise KeyError(key)
        arm[key] = float(v)
    # an ID-property write from Python does not always re-run the drivers that read it: tag the driven pieces and re-evaluate
    arm.update_tag()
    for o in bpy.data.objects:
        ad = o.animation_data
        if ad and ad.drivers and o.parent is not None and o.name.split("_")[-1] == arm.name.split("_")[-1]:
            for fc in ad.drivers: fc.driver.expression = fc.driver.expression      # touching the expression flags the driver dirty
            o.update_tag()
    sc = bpy.context.scene; sc.frame_set(sc.frame_current); bpy.context.view_layer.update()
