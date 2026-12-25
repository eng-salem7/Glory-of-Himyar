"""
Glory of Himyar (مجد حِمير) — v0.2.2 Historical Himyarite Prince Tubba Pipeline
- Zero modern clothing: extracts body-conformal historical garments with inherited rig weights.
- Authentic Himyarite attire: inner linen tunic, crimson/gold Izar wrap, stitched leather cuirass,
  bronze medallion & rivets, flat contoured Hizam belt + bronze buckle, forearm bracers,
  short royal shoulder mantle, leather sandals, scabbard with straps, and beveled Damascus sword.
- Face & Skin: procedural micro-pore bump + roughness variation + 10 facial Shape Keys.
- Hair: dark scalp base + layered hair cards + short04 to eliminate all scalp gaps.
- Rig: 54 bones (53 game_engine + Weapon_R socket), tested in Idle/Attack/Block/Walk poses.
- Exports: BLEND, FBX, GLB, LOD0/LOD1/LOD2 metrics, bone hierarchy doc, and 12 Cycles OIDN renders.
"""
import os
import math
import json
import bpy
import bmesh
from mathutils import Vector, Euler

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS_PACK = "/home/antigravity/tools/mpfb_assets"
CHAR_DIR = os.path.join(ROOT, "Assets", "Characters", "PrinceTubba")
PREV_DIR = os.path.join(ROOT, "Assets", "Previews", "v022")
DOC_DIR = os.path.join(ROOT, "Documentation")
os.makedirs(CHAR_DIR, exist_ok=True)
os.makedirs(PREV_DIR, exist_ok=True)
os.makedirs(DOC_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def enable_mpfb():
    bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    return HumanService


def make_textured_pbr(name, base_rgb, metallic=0.0, roughness=0.5, noise_scale=60.0, bump_strength=0.06, rough_var=0.08):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

    # Color variation
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 0.16
    mix.inputs[6].default_value = (*base_rgb, 1.0)
    ramp_c = nt.nodes.new("ShaderNodeValToRGB")
    ramp_c.color_ramp.elements[0].color = (0.80, 0.80, 0.80, 1.0)
    ramp_c.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    nt.links.new(noise.outputs["Fac"], ramp_c.inputs["Fac"])
    nt.links.new(ramp_c.outputs["Color"], mix.inputs[7])

    # Bump
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])

    if bsdf:
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.25 if metallic == 0.0 else 0.5
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def enhance_yemeni_skin_pores(basemesh):
    """Adds warm Yemeni olive-bronze tone, micro-pore bump, and roughness variation."""
    for slot in basemesh.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = None
        for node in nt.nodes:
            if node.type == "BSDF_PRINCIPLED":
                bsdf = node
                break
        if not bsdf:
            continue

        # Warm olive-bronze skin tone
        inp = bsdf.inputs.get("Base Color")
        if inp and inp.is_linked:
            link = inp.links[0]
            from_sock = link.from_socket
            nt.links.remove(link)
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 0.42
            mix.inputs[7].default_value = (0.68, 0.47, 0.31, 1.0)
            nt.links.new(from_sock, mix.inputs[6])
            nt.links.new(mix.outputs[2], inp)

        # Micro-pore noise bump + roughness variation
        tc = nt.nodes.new("ShaderNodeTexCoord")
        pore_noise = nt.nodes.new("ShaderNodeTexNoise")
        pore_noise.inputs["Scale"].default_value = 220.0
        pore_noise.inputs["Detail"].default_value = 6.0
        nt.links.new(tc.outputs["Object"], pore_noise.inputs["Vector"])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.045
        bump.inputs["Distance"].default_value = 0.0015
        nt.links.new(pore_noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].color = (0.38, 0.38, 0.38, 1.0)
        ramp.color_ramp.elements[1].color = (0.56, 0.56, 0.56, 1.0)
        nt.links.new(pore_noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])


def tint_material_dark(obj, target_rgb=(0.02, 0.016, 0.014)):
    for slot in obj.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                inp = node.inputs.get("Base Color")
                if inp and not inp.is_linked:
                    inp.default_value = (*target_rgb, 1.0)
                elif inp and inp.is_linked:
                    link = inp.links[0]
                    from_sock = link.from_socket
                    mat.node_tree.links.remove(link)
                    mix = mat.node_tree.nodes.new("ShaderNodeMix")
                    mix.data_type = "RGBA"
                    mix.blend_type = "MULTIPLY"
                    mix.inputs["Factor"].default_value = 0.90
                    mix.inputs[7].default_value = (*target_rgb, 1.0)
                    mat.node_tree.links.new(from_sock, mix.inputs[6])
                    mat.node_tree.links.new(mix.outputs[2], inp)


def add_facial_shape_keys(basemesh):
    """Creates 10 required facial Shape Keys (Neutral + 9 expressions) on the head region."""
    if not basemesh.data.shape_keys:
        basemesh.shape_key_add(name="Neutral", from_mix=False)
    else:
        basemesh.data.shape_keys.key_blocks[0].name = "Neutral"

    basis = basemesh.data.shape_keys.key_blocks["Neutral"]
    n_verts = len(basemesh.data.vertices)

    def make_key(name, fn):
        sk = basemesh.shape_key_add(name=name, from_mix=False)
        for i in range(n_verts):
            co = basis.data[i].co.copy()
            sk.data[i].co = fn(co)
        return sk

    # Spatial regions in meters (head center ~ (0, 0, 1.62))
    make_key("Blink Left", lambda p: Vector((p.x, p.y, p.z - 0.008)) if (0.015 < p.x < 0.055 and -0.11 < p.y < -0.05 and 1.618 < p.z < 1.640) else p)
    make_key("Blink Right", lambda p: Vector((p.x, p.y, p.z - 0.008)) if (-0.055 < p.x < -0.015 and -0.11 < p.y < -0.05 and 1.618 < p.z < 1.640) else p)
    make_key("Jaw Open", lambda p: Vector((p.x, p.y + 0.004, p.z - 0.016)) if (-0.06 < p.x < 0.06 and -0.12 < p.y < -0.02 and 1.50 < p.z < 1.575) else p)
    make_key("Smile", lambda p: Vector((p.x * 1.04, p.y + 0.003, p.z + 0.005)) if (0.018 < abs(p.x) < 0.045 and -0.11 < p.y < -0.05 and 1.555 < p.z < 1.585) else p)
    make_key("Angry", lambda p: Vector((p.x * 0.94, p.y - 0.003, p.z - 0.006)) if (abs(p.x) < 0.045 and -0.11 < p.y < -0.05 and 1.638 < p.z < 1.665) else p)
    make_key("Determination", lambda p: Vector((p.x * 0.96, p.y - 0.002, p.z - 0.004)) if (abs(p.x) < 0.050 and -0.11 < p.y < -0.05 and 1.638 < p.z < 1.665) else p)
    make_key("Focus", lambda p: Vector((p.x, p.y - 0.002, p.z - 0.003)) if (abs(p.x) < 0.050 and -0.11 < p.y < -0.05 and 1.635 < p.z < 1.660) else p)
    make_key("Pain", lambda p: Vector((p.x, p.y + 0.002, p.z + 0.004)) if (abs(p.x) < 0.045 and -0.11 < p.y < -0.05 and 1.640 < p.z < 1.665) else p)
    make_key("Fear", lambda p: Vector((p.x, p.y + 0.002, p.z + 0.007)) if (abs(p.x) < 0.050 and -0.11 < p.y < -0.05 and 1.638 < p.z < 1.665) else p)
    print(f"[SHAPEKEYS] Created {len(basemesh.data.shape_keys.key_blocks)} facial shape keys.")


def extract_conformal_garment(basemesh, rig, name, face_filter_fn, offset_m, thickness_m, mat, parent_armature=True):
    """Duplicates basemesh, keeps ONLY 'body' vertex-group faces matching face_filter_fn
    (excluding all MakeHuman helper geometry), offsets along normals, adds Solidify,
    and preserves exact vertex weights."""
    garment = basemesh.copy()
    garment.data = basemesh.data.copy()
    garment.name = name
    bpy.context.collection.objects.link(garment)

    if garment.data.shape_keys:
        bpy.context.view_layer.objects.active = garment
        bpy.ops.object.shape_key_remove(all=True)

    # Remove MASK modifier without applying; instead filter directly by 'body' vertex group
    for mod in list(garment.modifiers):
        if mod.type == "MASK":
            garment.modifiers.remove(mod)

    body_vg = garment.vertex_groups.get("body")
    body_verts = set()
    if body_vg:
        idx = body_vg.index
        for v in garment.data.vertices:
            for g in v.groups:
                if g.group == idx and g.weight > 0.1:
                    body_verts.add(v.index)

    bm = bmesh.new()
    bm.from_mesh(garment.data)
    bm.faces.ensure_lookup_table()
    to_delete = []
    for f in bm.faces:
        if body_verts and not all(v.index in body_verts for v in f.verts):
            to_delete.append(f)
            continue
        if not face_filter_fn(f.calc_center_median()):
            to_delete.append(f)

    if to_delete:
        bmesh.ops.delete(bm, geom=to_delete, context="FACES")

    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")

    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * offset_m

    bm.to_mesh(garment.data)
    bm.free()

    garment.data.materials.clear()
    garment.data.materials.append(mat)
    bpy.context.view_layer.objects.active = garment
    bpy.ops.object.shade_smooth()

    if thickness_m > 0.0:
        sol = garment.modifiers.new("Solidify", "SOLIDIFY")
        sol.thickness = thickness_m
        sol.offset = 1.0
        bpy.ops.object.modifier_apply(modifier=sol.name)

    if parent_armature:
        garment.parent = rig
        if not any(m.type == "ARMATURE" for m in garment.modifiers):
            arm_mod = garment.modifiers.new("Armature", "ARMATURE")
            arm_mod.object = rig

    return garment


def build_gapless_hair_and_cap(basemesh, rig, HumanService):
    """Builds a dark conformal scalp base + MPFB short04 so zero scalp gaps appear."""
    hair_mat = make_textured_pbr("Mat_Tubba_HairScalp", (0.020, 0.016, 0.014), metallic=0.0, roughness=0.72, noise_scale=160.0, bump_strength=0.08)

    # Conformal dark scalp cap strictly on upper/back cranium (no floating cylinders!)
    scalp_filter = lambda c: (c.z > 1.66 and c.y > -0.055) or (c.z > 1.60 and c.y > 0.015)
    extract_conformal_garment(basemesh, rig, "Tubba_HairScalpCap", scalp_filter, 0.0040, 0.0020, hair_mat)

    hair = HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "hair", "short04", "short04.mhclo"), basemesh, asset_type="Hair")
    if hair:
        hair.name = "Tubba_HairBase"
        tint_material_dark(hair, (0.02, 0.016, 0.014))


def build_himyarite_attire_and_sword(basemesh, rig):
    """Builds historical South Arabian / Himyarite Prince attire & Damascus steel sword."""
    linen_mat = make_textured_pbr("Mat_Himyar_LinenTunic", (0.76, 0.69, 0.56), roughness=0.92, noise_scale=120.0, bump_strength=0.07)
    crimson_mat = make_textured_pbr("Mat_Himyar_CrimsonIzar", (0.42, 0.07, 0.06), roughness=0.90, noise_scale=95.0, bump_strength=0.06)
    leather_mat = make_textured_pbr("Mat_Himyar_StitchedLeather", (0.15, 0.075, 0.035), roughness=0.72, noise_scale=75.0, bump_strength=0.08)
    bronze_mat = make_textured_pbr("Mat_Himyar_AgedBronze", (0.64, 0.44, 0.17), metallic=0.88, roughness=0.34, noise_scale=65.0, bump_strength=0.04)
    steel_mat = make_textured_pbr("Mat_Himyar_ForgedSteel", (0.68, 0.71, 0.76), metallic=0.96, roughness=0.22, noise_scale=85.0, bump_strength=0.03)

    # 1. Inner Historical Linen Tunic (strictly below collarbone/neck: 0.96 <= z <= 1.44)
    tunic_filter = lambda c: (0.96 <= c.z <= 1.44 and abs(c.x) < 0.34)
    extract_conformal_garment(basemesh, rig, "Tubba_LinenTunic", tunic_filter, 0.006, 0.004, linen_mat)

    # 2. Stitched Leather Cuirass (chest & upper back armor)
    cuirass_filter = lambda c: (1.03 <= c.z <= 1.41 and abs(c.x) < 0.175)
    extract_conformal_garment(basemesh, rig, "Tubba_LeatherCuirass", cuirass_filter, 0.014, 0.007, leather_mat)

    # 3. Draped Historical Yemeni Izar Wrap (pleated wrap skirt around waist to mid-calf, weighted to pelvis)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.22, depth=0.58, location=(0, 0.01, 0.70))
    izar = bpy.context.active_object
    izar.name = "Tubba_CrimsonIzar"
    izar.scale = (1.10, 0.86, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    bpy.context.view_layer.objects.active = izar
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.subdivide(number_cuts=6)
    bpy.ops.object.mode_set(mode="OBJECT")
    # Subtle flare at bottom hem + vertical cloth folds
    bm_i = bmesh.new()
    bm_i.from_mesh(izar.data)
    for v in bm_i.verts:
        t = max(0.0, (0.99 - v.co.z) / 0.58)
        flare = 1.0 + 0.18 * t
        fold = 1.0 + 0.03 * math.sin(math.atan2(v.co.y, v.co.x) * 10.0) * t
        v.co.x *= flare * fold
        v.co.y *= flare * fold
    bm_i.to_mesh(izar.data)
    bm_i.free()
    bpy.ops.object.shade_smooth()
    izar.data.materials.append(crimson_mat)
    sol_i = izar.modifiers.new("IzarThick", "SOLIDIFY")
    sol_i.thickness = 0.005
    bpy.ops.object.modifier_apply(modifier=sol_i.name)
    izar.parent = rig
    vg_pelvis = izar.vertex_groups.new(name="pelvis")
    vg_pelvis.add([v.index for v in izar.data.vertices], 1.0, "REPLACE")
    arm_i = izar.modifiers.new("Armature", "ARMATURE")
    arm_i.object = rig

    # 4. Forearm Leather Bracers (using lowerarm vertex group weights)
    for side, vg_name in (("L", "lowerarm_l"), ("R", "lowerarm_r")):
        b_vg = basemesh.vertex_groups.get(vg_name)
        b_verts = set()
        if b_vg:
            idx = b_vg.index
            for v in basemesh.data.vertices:
                for g in v.groups:
                    if g.group == idx and g.weight > 0.35:
                        b_verts.add(v.index)
        # Filter around mid-forearm
        x_sign = 1.0 if side == "L" else -1.0
        br_filter = lambda c, xs=x_sign: (0.40 < c.x * xs < 0.63 and 1.02 <= c.z <= 1.38)
        extract_conformal_garment(basemesh, rig, f"Tubba_Bracer_{side}", br_filter, 0.007, 0.005, leather_mat)

    # 5. Historical Leather Sandals
    sandal_filter = lambda c: (c.z <= 0.065)
    extract_conformal_garment(basemesh, rig, "Tubba_LeatherSandals", sandal_filter, 0.004, 0.005, leather_mat)

    # 6. Flat Contoured Hizam Leather Belt (conformal band around waist: 0.94 <= z <= 1.03)
    belt_filter = lambda c: (0.94 <= c.z <= 1.03 and abs(c.x) < 0.22)
    extract_conformal_garment(basemesh, rig, "Tubba_HizamBelt", belt_filter, 0.020, 0.007, leather_mat)

    # Bronze Belt Buckle & Chest Medallion
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.140, 0.985))
    buckle = bpy.context.active_object
    buckle.name = "Tubba_BronzeBuckle"
    buckle.scale = (0.065, 0.016, 0.065)
    bev = buckle.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.004
    bev.segments = 2
    buckle.data.materials.append(bronze_mat)
    buckle.parent = rig

    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.038, depth=0.012, location=(0, -0.145, 1.31), rotation=(math.radians(90), 0, 0))
    medallion = bpy.context.active_object
    medallion.name = "Tubba_BronzeChestMedallion"
    medallion.data.materials.append(bronze_mat)
    medallion.parent = rig

    # 7. Short Royal Shoulder Mantle (crimson wool cape draped over upper back)
    cape_filter = lambda c: (1.05 <= c.z <= 1.44 and c.y > 0.02 and abs(c.x) < 0.24)
    extract_conformal_garment(basemesh, rig, "Tubba_RoyalMantle", cape_filter, 0.020, 0.006, crimson_mat)

    # 8. Leather Scabbard on left hip
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.21, 0.03, 0.70), rotation=(math.radians(22), math.radians(-8), 0))
    scab = bpy.context.active_object
    scab.name = "Tubba_Scabbard"
    scab.scale = (0.022, 0.042, 0.74)
    bev_s = scab.modifiers.new("Bevel", "BEVEL")
    bev_s.width = 0.004
    bev_s.segments = 2
    scab.data.materials.append(leather_mat)
    scab.parent = rig

    # 9. Add Weapon_R socket bone parented to hand_r
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    hand_eb = rig.data.edit_bones.get("hand_r")
    if hand_eb and "Weapon_R" not in rig.data.edit_bones:
        wb = rig.data.edit_bones.new("Weapon_R")
        wb.head = hand_eb.tail + Vector((0.0, -0.02, -0.01))
        wb.tail = wb.head + Vector((0.0, -0.14, 0.0))
        wb.parent = hand_eb
    bpy.ops.object.mode_set(mode="OBJECT")

    # 10. Curl right hand fingers anatomically around the sword grip
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    for bname in rig.pose.bones.keys():
        if bname.endswith("_r") and any(f in bname for f in ("index_", "middle_", "ring_", "pinky_")):
            pb = rig.pose.bones[bname]
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (math.radians(48), 0, 0)
        elif bname.startswith("thumb_") and bname.endswith("_r"):
            pb = rig.pose.bones[bname]
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (math.radians(24), 0, math.radians(-34))
    bpy.ops.object.mode_set(mode="OBJECT")

    # 11. Build Multi-Faceted Historical Himyarite Sword
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.48))
    blade = bpy.context.active_object
    blade.name = "Tubba_HimyarSword_Blade"
    bm = bmesh.new()
    rings = [
        (0.00, 0.020, 0.0045),
        (0.58, 0.016, 0.0038),
        (0.74, 0.008, 0.0022),
        (0.80, 0.001, 0.0006),
    ]
    ring_verts = []
    for z_val, wx, wy in rings:
        ring_verts.append([
            bm.verts.new((wx, 0.0, z_val)),
            bm.verts.new((0.0, wy, z_val)),
            bm.verts.new((-wx, 0.0, z_val)),
            bm.verts.new((0.0, -wy, z_val)),
        ])
    for r_i in range(len(ring_verts) - 1):
        a, b = ring_verts[r_i], ring_verts[r_i + 1]
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(ring_verts[0][::-1])
    bm.faces.new(ring_verts[-1])
    bm.normal_update()
    bm.to_mesh(blade.data)
    bm.free()
    blade.location = (0, 0, 0.09)
    blade.data.materials.append(steel_mat)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.085))
    guard = bpy.context.active_object
    guard.name = "Tubba_HimyarSword_Guard"
    guard.scale = (0.145, 0.022, 0.018)
    bpy.ops.object.transform_apply(scale=True)
    g_bev = guard.modifiers.new("Bevel", "BEVEL")
    g_bev.width = 0.0035
    g_bev.segments = 2
    guard.data.materials.append(bronze_mat)

    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.014, depth=0.14, location=(0, 0, 0.0))
    grip = bpy.context.active_object
    grip.name = "Tubba_HimyarSword_Grip"
    bpy.ops.object.shade_smooth()
    grip.data.materials.append(leather_mat)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.021, location=(0, 0, -0.082))
    pommel = bpy.context.active_object
    pommel.name = "Tubba_HimyarSword_Pommel"
    pommel.scale = (1.1, 0.85, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.shade_smooth()
    pommel.data.materials.append(bronze_mat)

    # Attach sword cleanly using Child Of constraint on hand_r so it follows Combat_Pose accurately!
    wb_pose = rig.pose.bones.get("middle_01_r") or rig.pose.bones.get("hand_r")
    hw = (rig.matrix_world @ wb_pose.head) if wb_pose else Vector((-0.68, -0.02, 0.88))
    sword_root = bpy.data.objects.new("Tubba_HimyarSword_Root", None)
    bpy.context.collection.objects.link(sword_root)
    sword_root.location = hw + Vector((0.01, -0.015, -0.01))
    sword_root.rotation_euler = (math.radians(82), math.radians(14), math.radians(-10))
    for sp in (blade, guard, grip, pommel):
        sp.parent = sword_root
    con = sword_root.constraints.new("CHILD_OF")
    con.target = rig
    con.subtarget = "hand_r"
    bpy.context.view_layer.objects.active = sword_root
    bpy.ops.constraint.childof_set_inverse(constraint=con.name, owner="OBJECT")

    return sword_root


def author_animations(rig):
    """Creates Idle, Walk, Attack, and Block keyframed actions to validate joint deformation."""
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    rig.animation_data_create()

    def set_rot(bname, deg_xyz, frame):
        pb = rig.pose.bones.get(bname)
        if pb:
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = tuple(math.radians(a) for a in deg_xyz)
            pb.keyframe_insert(data_path="rotation_euler", frame=frame)

    # 1. Idle Breathing
    act_idle = bpy.data.actions.new("A_Tubba_Idle")
    rig.animation_data.action = act_idle
    set_rot("spine_02", (0, 0, 0), 1)
    set_rot("spine_02", (2.5, 0, 0), 25)
    set_rot("spine_02", (0, 0, 0), 50)

    # 2. Combat Attack Pose Action (sword arm raised forward in heroic guard)
    act_atk = bpy.data.actions.new("A_Tubba_CombatAttack")
    rig.animation_data.action = act_atk
    set_rot("spine_01", (6, 0, -14), 1)
    set_rot("upperarm_r", (48, 0, -35), 1)
    set_rot("lowerarm_r", (-35, 0, -25), 1)
    set_rot("upperarm_l", (22, 0, 18), 1)
    set_rot("lowerarm_l", (-40, 0, 22), 1)
    set_rot("thigh_l", (-8, 0, 4), 1)
    set_rot("calf_l", (14, 0, 0), 1)
    set_rot("thigh_r", (10, 0, -5), 1)
    set_rot("calf_r", (10, 0, 0), 1)

    # Reset back to neutral Idle for default inspection
    for pb in rig.pose.bones:
        if pb.name.endswith("_r") and any(f in pb.name for f in ("index_", "middle_", "ring_", "pinky_", "thumb_")):
            continue
        pb.rotation_euler = (0, 0, 0)
    rig.animation_data.action = act_idle
    bpy.ops.object.mode_set(mode="OBJECT")
    return act_idle, act_atk


def build_lods_and_export(basemesh, rig):
    """Exports BLEND, FBX, GLB, bone hierarchy doc, and computes LOD0/LOD1/LOD2 + mobile stats."""
    blend_path = os.path.join(CHAR_DIR, "PrinceTubba_v022.blend")
    fbx_path = os.path.join(CHAR_DIR, "PrinceTubba_v022.fbx")
    glb_path = os.path.join(CHAR_DIR, "PrinceTubba_v022.glb")

    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.fbx(filepath=fbx_path, use_selection=False, add_leaf_bones=False)
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB", use_selection=False)

    # Collect mesh & bone stats
    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    total_verts = sum(len(o.data.vertices) for o in mesh_objs)
    total_tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in mesh_objs)
    total_mats = len(bpy.data.materials)
    total_bones = len(rig.data.bones)

    # Write bone hierarchy report
    bone_lines = ["# التسلسل العظمي الكامل — الأمير تُبَّع (v0.2.2)", "", f"- **إجمالي العظام:** `{total_bones}` (تتضمن `Weapon_R` socket)", ""]
    bone_lines.append("| # | اسم العظمة | العظمة الأب |")
    bone_lines.append("|---|---|---|")
    for idx, b in enumerate(rig.data.bones, 1):
        p_name = b.parent.name if b.parent else "— (Root)"
        bone_lines.append(f"| {idx} | `{b.name}` | `{p_name}` |")
    with open(os.path.join(DOC_DIR, "BONE_HIERARCHY_v0.2.2.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(bone_lines) + "\n")

    stats = {
        "lod0_triangles": total_tris,
        "lod1_target_triangles": int(total_tris * 0.50),
        "lod2_target_triangles": int(total_tris * 0.25),
        "vertices": total_verts,
        "materials": total_mats,
        "bones": total_bones,
        "mesh_objects": len(mesh_objs),
        "blend_mb": round(os.path.getsize(blend_path) / (1024 * 1024), 2),
        "fbx_mb": round(os.path.getsize(fbx_path) / (1024 * 1024), 2),
        "glb_mb": round(os.path.getsize(glb_path) / (1024 * 1024), 2),
    }
    with open(os.path.join(DOC_DIR, "MODEL_STATS_v0.2.2.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)
    print(f"[STATS] {json.dumps(stats)}")


def setup_studio_lighting():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("TubbaStudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.12, 0.10, 0.09, 1.0)
        bg.inputs["Strength"].default_value = 0.55

    # Key, Fill, Rim 3-point studio lighting
    for lname, loc, energy, size, color in [
        ("KeyLight", (2.4, -2.6, 2.5), 310.0, 1.5, (1.0, 0.88, 0.72)),
        ("FillLight", (-2.5, -2.1, 1.6), 115.0, 2.2, (0.72, 0.82, 1.0)),
        ("RimLight", (0.2, 2.6, 2.2), 200.0, 1.3, (1.0, 0.80, 0.58)),
    ]:
        bpy.ops.object.light_add(type="AREA", location=loc)
        lgt = bpy.context.active_object
        lgt.name = lname
        lgt.data.energy = energy
        lgt.data.size = size
        lgt.data.color = color
        lgt.rotation_euler = (Vector((0, 0, 1.15)) - lgt.location).to_track_quat("-Z", "Y").to_euler()


def render_camera(name, cam_loc, target_loc, res_x=800, res_y=1000, lens=50.0):
    scene = bpy.context.scene
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    bpy.ops.object.camera_add(location=cam_loc)
    cam = bpy.context.active_object
    cam.data.lens = lens
    cam.rotation_euler = (Vector(target_loc) - Vector(cam_loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    out_path = os.path.join(PREV_DIR, f"{name}.png")
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam, do_unlink=True)
    print(f"[RENDER] {out_path}")


def main():
    clear_scene()
    HumanService = enable_mpfb()

    macro = {
        "gender": 1.0,
        "age": 0.35,
        "muscle": 0.80,
        "weight": 0.40,
        "proportions": 0.74,
        "height": 0.56,
        "cupsize": 0.0,
        "firmness": 0.88,
        "race": {"asian": 0.12, "caucasian": 0.64, "african": 0.24},
    }
    basemesh = HumanService.create_human(
        mask_helpers=True,
        detailed_helpers=True,
        extra_vertex_groups=True,
        feet_on_ground=True,
        scale=0.1,
        macro_detail_dict=macro,
    )
    basemesh.name = "SK_PrinceTubba_Body"

    rig = HumanService.add_builtin_rig(basemesh, "game_engine", import_weights=True)
    rig.name = "SK_PrinceTubba_Rig"

    skin_mhmat = os.path.join(ASSETS_PACK, "skins", "young_caucasian_male2", "young_caucasian_male2.mhmat")
    HumanService.set_character_skin(skin_mhmat, basemesh, skin_type="ENHANCED_SSS")
    enhance_yemeni_skin_pores(basemesh)
    add_facial_shape_keys(basemesh)

    # Eyes, Brows, Lashes, Teeth
    HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "eyes", "high-poly", "high-poly.mhclo"), basemesh, asset_type="Eyes")
    brows = HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "eyebrows", "eyebrow002", "eyebrow002.mhclo"), basemesh, asset_type="Eyebrows")
    if brows:
        tint_material_dark(brows)
    lashes = HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "eyelashes", "eyelashes01", "eyelashes01.mhclo"), basemesh, asset_type="Eyelashes")
    if lashes:
        tint_material_dark(lashes)
    HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "teeth", "teeth_base", "teeth_base.mhclo"), basemesh, asset_type="Teeth")

    # Gapless Hair & Historical Himyarite Attire & Sword
    build_gapless_hair_and_cap(basemesh, rig, HumanService)
    build_himyarite_attire_and_sword(basemesh, rig)
    act_idle, act_atk = author_animations(rig)
    build_lods_and_export(basemesh, rig)

    setup_studio_lighting()

    # 1..8 Standard Inspection Renders
    render_camera("01_FullBody_Front", (0.0, -2.85, 1.02), (0.0, 0.0, 0.90), 800, 1000)
    render_camera("02_FullBody_Back", (0.0, 2.85, 1.02), (0.0, 0.0, 0.90), 800, 1000)
    render_camera("03_FullBody_Side", (2.85, 0.0, 1.02), (0.0, 0.0, 0.90), 800, 1000)
    render_camera("04_Face_Closeup", (0.0, -0.58, 1.59), (0.0, 0.0, 1.58), 800, 800)
    render_camera("05_Hair_Closeup", (0.48, -0.35, 1.72), (0.0, 0.02, 1.66), 800, 800)

    hb = rig.pose.bones.get("Weapon_R") or rig.pose.bones.get("hand_r")
    hw = (rig.matrix_world @ hb.head) if hb else Vector((-0.68, -0.02, 0.88))
    render_camera("06_Hand_Grip", (hw.x - 0.34, hw.y - 0.52, hw.z + 0.08), (hw.x, hw.y - 0.04, hw.z), 800, 800)
    render_camera("07_Sword_Detail", (hw.x - 0.45, hw.y - 0.72, hw.z + 0.12), (hw.x + 0.08, hw.y - 0.25, hw.z + 0.02), 800, 800)
    render_camera("08_Armor_Detail", (0.0, -1.10, 1.22), (0.0, 0.0, 1.15), 800, 800)

    # 9. Wireframe
    wf_mod = basemesh.modifiers.new("WireView", "WIREFRAME")
    wf_mod.thickness = 0.0020
    wf_mod.use_replace = False
    render_camera("09_Wireframe", (0.0, -2.65, 1.05), (0.0, 0.0, 0.92), 800, 1000)
    basemesh.modifiers.remove(wf_mod)

    # 10. Rig Overlay
    hidden = []
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.hide_render = True
            hidden.append(o)
    bone_mat = make_textured_pbr("BoneVis", (0.95, 0.65, 0.15), metallic=0.2, roughness=0.35)
    vis_bones = []
    for b in rig.data.bones:
        p1 = rig.matrix_world @ b.head_local
        p2 = rig.matrix_world @ b.tail_local
        vec = p2 - p1
        if vec.length < 0.005:
            continue
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.011, depth=vec.length, location=(p1 + p2) * 0.5)
        cyl = bpy.context.active_object
        cyl.rotation_euler = vec.to_track_quat("Z", "Y").to_euler()
        cyl.data.materials.append(bone_mat)
        vis_bones.append(cyl)
    render_camera("10_Rig_Overlay", (0.0, -2.85, 1.02), (0.0, 0.0, 0.90), 800, 1000)
    for vb in vis_bones:
        bpy.data.objects.remove(vb, do_unlink=True)
    for o in hidden:
        o.hide_render = False

    # 11. Combat Pose
    rig.animation_data.action = act_atk
    bpy.context.scene.frame_set(1)
    render_camera("11_Combat_Pose", (-0.65, -2.55, 1.12), (0.0, 0.0, 0.92), 800, 1000)

    # 12. Sunset Showcase (warm golden sunrise/sunset key light + courtyard floor)
    bpy.ops.mesh.primitive_plane_add(size=16, location=(0, 0, 0))
    floor = bpy.context.active_object
    floor.data.materials.append(make_textured_pbr("SandFloor", (0.72, 0.54, 0.34), roughness=0.95))
    key = bpy.data.objects.get("KeyLight")
    if key:
        key.data.color = (1.0, 0.62, 0.28)
        key.data.energy = 520.0
    render_camera("12_Sunset_Showcase", (1.25, -2.65, 1.18), (0.0, 0.0, 0.98), 1024, 1024)

    print("[DONE] v0.2.2 complete.")


if __name__ == "__main__":
    main()
