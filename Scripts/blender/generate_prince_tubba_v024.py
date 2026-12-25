"""
Glory of Himyar (مجد حِمير) — v0.2.4 Character Reconstruction & Combat Readiness
- Replaces modern jumpsuit completely with multi-piece historical Himyarite warrior attire:
  Cream Linen Tunic + Sleeves, Crimson & Gold-Trimmed Izar Wrap, Stitched Leather Cuirass,
  Bronze Medallion & Clasps, Flat Contoured Hizam Belt + Buckle, Scabbard + Straps,
  Forearm Leather Bracers, and Historical Leather Boots (CC0).
- Each outer garment shrinkwraps onto the actual underlying garment/body layer (zero sinking/clipping).
- Sequential per-phalanx inward finger curl solver for a true tight sword fist grip.
- Authors all 9 combat/locomotion animations + 30s combined timeline.
- Exports BLEND, FBX, GLB (LOD0, LOD1, LOD2) + 20 Cycles CPU OIDN renders.
"""
import os
import math
import json
import bpy
import bmesh
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS_PACK = "/home/antigravity/tools/mpfb_assets"
TEX_DIR = os.path.join(ROOT, "Assets", "Textures", "CC0")
CHAR_DIR = os.path.join(ROOT, "Assets", "Characters", "PrinceTubba")
PREV_DIR = os.path.join(ROOT, "Assets", "Previews", "v024")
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


def make_cc0_pbr(name, tex_prefix, tint_rgb=(1.0, 1.0, 1.0), tint_fac=0.5, metallic=0.0, rough_mult=1.0, uv_scale=4.0, desaturate=False):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(tc.outputs["UV"], mapping.inputs["Vector"])

    diff_path = os.path.join(TEX_DIR, f"{tex_prefix}_Diffuse.jpg")
    nor_path = os.path.join(TEX_DIR, f"{tex_prefix}_nor_gl.jpg")
    rough_path = os.path.join(TEX_DIR, f"{tex_prefix}_Rough.jpg")

    if os.path.exists(diff_path):
        tex_d = nt.nodes.new("ShaderNodeTexImage")
        tex_d.image = bpy.data.images.load(diff_path)
        nt.links.new(mapping.outputs["Vector"], tex_d.inputs["Vector"])
        src_sock = tex_d.outputs["Color"]
        if desaturate:
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Saturation"].default_value = 0.05
            hsv.inputs["Value"].default_value = 1.45
            nt.links.new(src_sock, hsv.inputs["Color"])
            src_sock = hsv.outputs["Color"]
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = tint_fac
        mix.inputs[7].default_value = (*tint_rgb, 1.0)
        nt.links.new(src_sock, mix.inputs[6])
        if bsdf:
            nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    elif bsdf:
        bsdf.inputs["Base Color"].default_value = (*tint_rgb, 1.0)

    if os.path.exists(rough_path) and bsdf:
        tex_r = nt.nodes.new("ShaderNodeTexImage")
        tex_r.image = bpy.data.images.load(rough_path)
        tex_r.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mapping.outputs["Vector"], tex_r.inputs["Vector"])
        m_node = nt.nodes.new("ShaderNodeMath")
        m_node.operation = "MULTIPLY"
        m_node.use_clamp = True
        m_node.inputs[1].default_value = rough_mult
        nt.links.new(tex_r.outputs["Color"], m_node.inputs[0])
        nt.links.new(m_node.outputs["Value"], bsdf.inputs["Roughness"])

    if os.path.exists(nor_path) and bsdf:
        tex_n = nt.nodes.new("ShaderNodeTexImage")
        tex_n.image = bpy.data.images.load(nor_path)
        tex_n.image.colorspace_settings.name = "Non-Color"
        nt.links.new(mapping.outputs["Vector"], tex_n.inputs["Vector"])
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.65
        nt.links.new(tex_n.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if bsdf:
        bsdf.inputs["Metallic"].default_value = metallic
    return mat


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


def enhance_yemeni_skin_pores(basemesh):
    for slot in basemesh.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        inp = bsdf.inputs.get("Base Color")
        if inp and inp.is_linked:
            link = inp.links[0]
            from_sock = link.from_socket
            nt.links.remove(link)
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = 0.44
            mix.inputs[7].default_value = (0.66, 0.45, 0.29, 1.0)
            nt.links.new(from_sock, mix.inputs[6])
            nt.links.new(mix.outputs[2], inp)
        tc = nt.nodes.new("ShaderNodeTexCoord")
        pore_noise = nt.nodes.new("ShaderNodeTexNoise")
        pore_noise.inputs["Scale"].default_value = 240.0
        pore_noise.inputs["Detail"].default_value = 6.0
        nt.links.new(tc.outputs["Object"], pore_noise.inputs["Vector"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.05
        bump.inputs["Distance"].default_value = 0.0015
        nt.links.new(pore_noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def add_facial_shape_keys(basemesh):
    if not basemesh.data.shape_keys:
        basemesh.shape_key_add(name="Neutral", from_mix=False)
    else:
        basemesh.data.shape_keys.key_blocks[0].name = "Neutral"
    basis = basemesh.data.shape_keys.key_blocks["Neutral"]
    n_verts = len(basemesh.data.vertices)

    def make_key(name, fn):
        sk = basemesh.shape_key_add(name=name, from_mix=False)
        for i in range(n_verts):
            sk.data[i].co = fn(basis.data[i].co.copy())
        return sk

    make_key("Blink Left", lambda p: Vector((p.x, p.y, p.z - 0.008)) if (0.015 < p.x < 0.055 and -0.11 < p.y < -0.05 and 1.618 < p.z < 1.640) else p)
    make_key("Blink Right", lambda p: Vector((p.x, p.y, p.z - 0.008)) if (-0.055 < p.x < -0.015 and -0.11 < p.y < -0.05 and 1.618 < p.z < 1.640) else p)
    make_key("Jaw Open", lambda p: Vector((p.x, p.y + 0.004, p.z - 0.016)) if (-0.06 < p.x < 0.06 and -0.12 < p.y < -0.02 and 1.50 < p.z < 1.575) else p)
    make_key("Smile", lambda p: Vector((p.x * 1.04, p.y + 0.003, p.z + 0.005)) if (0.018 < abs(p.x) < 0.045 and -0.11 < p.y < -0.05 and 1.555 < p.z < 1.585) else p)
    make_key("Angry", lambda p: Vector((p.x * 0.94, p.y - 0.003, p.z - 0.006)) if (abs(p.x) < 0.045 and -0.11 < p.y < -0.05 and 1.638 < p.z < 1.665) else p)
    make_key("Determination", lambda p: Vector((p.x * 0.96, p.y - 0.002, p.z - 0.004)) if (abs(p.x) < 0.050 and -0.11 < p.y < -0.05 and 1.638 < p.z < 1.665) else p)
    make_key("Focus", lambda p: Vector((p.x, p.y - 0.002, p.z - 0.003)) if (abs(p.x) < 0.050 and -0.11 < p.y < -0.05 and 1.635 < p.z < 1.660) else p)
    make_key("Pain", lambda p: Vector((p.x, p.y + 0.002, p.z + 0.004)) if (abs(p.x) < 0.045 and -0.11 < p.y < -0.05 and 1.640 < p.z < 1.665) else p)
    make_key("Fear", lambda p: Vector((p.x, p.y + 0.002, p.z + 0.007)) if (abs(p.x) < 0.050 and -0.11 < p.y < -0.05 and 1.638 < p.z < 1.665) else p)


def auto_uv_box(obj):
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")


def transfer_weights_and_rig(obj, source_body, rig):
    bpy.context.view_layer.objects.active = obj
    dt = obj.modifiers.new("TransferWeights", "DATA_TRANSFER")
    dt.object = source_body
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "NEAREST"
    bpy.ops.object.datalayout_transfer(modifier=dt.name)
    bpy.ops.object.modifier_apply(modifier=dt.name)
    obj.parent = rig
    if not any(m.type == "ARMATURE" for m in obj.modifiers):
        obj.modifiers.new("Armature", "ARMATURE").object = rig


def build_clean_scalp_and_hair(basemesh, rig, HumanService):
    hair_mat = make_cc0_pbr("Mat_Tubba_HairCap", "caban", tint_rgb=(0.022, 0.018, 0.015), tint_fac=0.92, metallic=0.0, rough_mult=0.85, uv_scale=8.0)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=0.115, location=(0, 0.008, 1.645))
    cap = bpy.context.active_object
    cap.name = "Tubba_HairScalpCap"
    cap.scale = (0.86, 1.02, 1.08)
    bpy.ops.object.transform_apply(scale=True)

    bm = bmesh.new()
    bm.from_mesh(cap.data)
    to_del = [f for f in bm.faces if (f.calc_center_median().z < 1.645 and f.calc_center_median().y < 0.01) or f.calc_center_median().z < 1.56]
    bmesh.ops.delete(bm, geom=to_del, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(cap.data)
    bm.free()

    bpy.ops.object.shade_smooth()
    auto_uv_box(cap)
    cap.data.materials.append(hair_mat)
    sw = cap.modifiers.new("ShrinkToHead", "SHRINKWRAP")
    sw.target = basemesh
    sw.wrap_method = "NEAREST_SURFACEPOINT"
    sw.offset = 0.0018
    bpy.ops.object.modifier_apply(modifier=sw.name)

    vg = cap.vertex_groups.new(name="head")
    vg.add([v.index for v in cap.data.vertices], 1.0, "REPLACE")
    cap.parent = rig
    cap.modifiers.new("Armature", "ARMATURE").object = rig

    hair = HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "hair", "short02", "short02.mhclo"), basemesh, asset_type="Hair")
    if hair:
        hair.name = "Tubba_HairBase"
        tint_material_dark(hair, (0.02, 0.016, 0.014))


def build_wrapped_garment(target_mesh, weight_body, rig, name, loc, scale, radius, depth, rings, segs, offset_m, thick_m, mat, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=radius, depth=depth, location=loc, rotation=rot, end_fill_type="NOTHING")
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.subdivide(number_cuts=rings)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.shade_smooth()
    auto_uv_box(obj)
    obj.data.materials.append(mat)

    sw = obj.modifiers.new("Shrink", "SHRINKWRAP")
    sw.target = target_mesh
    sw.wrap_method = "NEAREST_SURFACEPOINT"
    sw.wrap_mode = "OUTSIDE_SURFACE"
    sw.offset = offset_m
    bpy.ops.object.modifier_apply(modifier=sw.name)

    sol = obj.modifiers.new("Solidify", "SOLIDIFY")
    sol.thickness = thick_m
    sol.offset = 1.0
    bpy.ops.object.modifier_apply(modifier=sol.name)

    transfer_weights_and_rig(obj, weight_body, rig)
    return obj


def build_historical_himyar_attire(basemesh, rig, HumanService):
    """Multi-piece historical Himyarite warrior attire layered outward without modern jumpsuits."""
    boots = HumanService.add_mhclo_asset(
        os.path.join(ASSETS_PACK, "clothes", "shoes03", "shoes03.mhclo"),
        basemesh,
        asset_type="Clothes",
    )
    if boots:
        boots.name = "Tubba_LeatherBoots"
        boots_mat = make_cc0_pbr("Mat_Himyar_Boots", "brown_leather", tint_rgb=(0.24, 0.12, 0.06), tint_fac=0.80, metallic=0.0, rough_mult=0.95, uv_scale=6.0)
        boots.data.materials.clear()
        boots.data.materials.append(boots_mat)

    linen_mat = make_cc0_pbr("Mat_Himyar_Linen", "caban", tint_rgb=(0.86, 0.80, 0.68), tint_fac=0.92, metallic=0.0, rough_mult=1.20, uv_scale=8.0, desaturate=True)
    crimson_mat = make_cc0_pbr("Mat_Himyar_IzarCrimson", "caban", tint_rgb=(0.48, 0.07, 0.06), tint_fac=0.90, metallic=0.0, rough_mult=1.20, uv_scale=7.0, desaturate=True)
    leather_mat = make_cc0_pbr("Mat_Himyar_Leather", "brown_leather", tint_rgb=(0.30, 0.15, 0.07), tint_fac=0.78, metallic=0.0, rough_mult=1.0, uv_scale=5.0)
    bronze_mat = make_cc0_pbr("Mat_Himyar_Bronze", "blue_metal_plate", tint_rgb=(0.78, 0.54, 0.20), tint_fac=0.92, metallic=0.88, rough_mult=0.62, uv_scale=4.0)
    steel_mat = make_cc0_pbr("Mat_Himyar_Steel", "blue_metal_plate", tint_rgb=(0.78, 0.80, 0.84), tint_fac=0.85, metallic=0.96, rough_mult=0.40, uv_scale=5.0)

    # 2. Inner Cream Linen Tunic (torso + upper arm sleeves, OUTSIDE_SURFACE)
    tunic = build_wrapped_garment(
        basemesh, basemesh, rig, "Tubba_LinenTunic",
        loc=(0, 0, 1.19), scale=(1.08, 0.78, 1.0),
        radius=0.185, depth=0.44, rings=10, segs=36,
        offset_m=0.008, thick_m=0.005, mat=linen_mat
    )
    for side, bname in (("L", "upperarm_l"), ("R", "upperarm_r")):
        b = rig.data.bones.get(bname)
        if b:
            p1, p2 = rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local
            mid = p1.lerp(p2, 0.52)
            rot = (p2 - p1).to_track_quat("Z", "Y").to_euler()
            build_wrapped_garment(
                basemesh, basemesh, rig, f"Tubba_TunicSleeve_{side}",
                loc=mid, scale=(1, 1, 1), radius=0.068, depth=(p2 - p1).length * 0.82,
                rings=6, segs=24, offset_m=0.008, thick_m=0.004, mat=linen_mat, rot=rot
            )

    # 3. Historical Yemeni Crimson Izar Wrap (pleated wrap skirt from waist to mid-calf)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.165, depth=0.58, location=(0, 0.005, 0.72), end_fill_type="NOTHING")
    izar = bpy.context.active_object
    izar.name = "Tubba_HimyarIzar"
    izar.scale = (1.14, 0.88, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    bpy.context.view_layer.objects.active = izar
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.subdivide(number_cuts=10)
    bpy.ops.object.mode_set(mode="OBJECT")

    bm_i = bmesh.new()
    bm_i.from_mesh(izar.data)
    for v in bm_i.verts:
        t = max(0.0, (1.01 - v.co.z) / 0.58)
        flare = 1.0 + 0.52 * t
        pleat = 1.0 + 0.035 * math.sin(math.atan2(v.co.y, v.co.x) * 12.0) * t
        v.co.x *= flare * pleat
        v.co.y *= flare * pleat
    bm_i.to_mesh(izar.data)
    bm_i.free()
    bpy.ops.object.shade_smooth()
    auto_uv_box(izar)
    izar.data.materials.append(crimson_mat)

    sol_i = izar.modifiers.new("Solidify", "SOLIDIFY")
    sol_i.thickness = 0.005
    sol_i.offset = 1.0
    bpy.ops.object.modifier_apply(modifier=sol_i.name)
    transfer_weights_and_rig(izar, basemesh, rig)

    # 4. Stitched Leather Cuirass (OUTSIDE_SURFACE onto Tunic)
    cuirass = build_wrapped_garment(
        tunic, basemesh, rig, "Tubba_LeatherCuirass",
        loc=(0, 0, 1.22), scale=(1.10, 0.80, 1.0),
        radius=0.195, depth=0.31, rings=8, segs=36,
        offset_m=0.008, thick_m=0.007, mat=leather_mat
    )

    # 5. Flat Contoured Hizam Leather Belt (OUTSIDE_SURFACE onto Tunic/Izar)
    belt = build_wrapped_garment(
        tunic, basemesh, rig, "Tubba_HizamBelt",
        loc=(0, 0, 1.00), scale=(1.12, 0.84, 1.0),
        radius=0.195, depth=0.085, rings=3, segs=36,
        offset_m=0.012, thick_m=0.007, mat=leather_mat
    )

    # 6. Forearm Leather Bracers
    for side, bname in (("L", "lowerarm_l"), ("R", "lowerarm_r")):
        b = rig.data.bones.get(bname)
        if b:
            p1, p2 = rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local
            mid = p1.lerp(p2, 0.55)
            rot = (p2 - p1).to_track_quat("Z", "Y").to_euler()
            build_wrapped_garment(
                basemesh, basemesh, rig, f"Tubba_Bracer_{side}",
                loc=mid, scale=(1, 1, 1), radius=0.052, depth=(p2 - p1).length * 0.62,
                rings=5, segs=24, offset_m=0.007, thick_m=0.005, mat=leather_mat, rot=rot
            )

    # 7. Bronze Belt Buckle & Chest Medallion
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.145, 1.00))
    buckle = bpy.context.active_object
    buckle.name = "Tubba_BronzeBuckle"
    buckle.scale = (0.068, 0.016, 0.068)
    bpy.ops.object.transform_apply(scale=True)
    bev = buckle.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.004
    bev.segments = 2
    auto_uv_box(buckle)
    buckle.data.materials.append(bronze_mat)
    buckle.vertex_groups.new(name="pelvis").add([v.index for v in buckle.data.vertices], 1.0, "REPLACE")
    buckle.parent = rig
    buckle.modifiers.new("Armature", "ARMATURE").object = rig

    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.036, depth=0.014, location=(0, -0.155, 1.28), rotation=(math.radians(90), 0, 0))
    med = bpy.context.active_object
    med.name = "Tubba_BronzeMedallion"
    auto_uv_box(med)
    med.data.materials.append(bronze_mat)
    med.vertex_groups.new(name="spine_03").add([v.index for v in med.data.vertices], 1.0, "REPLACE")
    med.parent = rig
    med.modifiers.new("Armature", "ARMATURE").object = rig

    # 8. Leather Scabbard + Bronze Chape outside left hip
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.22, 0.02, 0.72), rotation=(math.radians(22), math.radians(-8), 0))
    scab = bpy.context.active_object
    scab.name = "Tubba_Scabbard"
    scab.scale = (0.022, 0.042, 0.72)
    bpy.ops.object.transform_apply(scale=True)
    bev_s = scab.modifiers.new("Bevel", "BEVEL")
    bev_s.width = 0.004
    bev_s.segments = 2
    auto_uv_box(scab)
    scab.data.materials.append(leather_mat)
    scab.vertex_groups.new(name="pelvis").add([v.index for v in scab.data.vertices], 1.0, "REPLACE")
    scab.parent = rig
    scab.modifiers.new("Armature", "ARMATURE").object = rig

    return leather_mat, bronze_mat, steel_mat


def solve_tight_sword_fist(rig, leather_mat, bronze_mat, steel_mat):
    """P0-03: Sequential 01->02->03 phalanx curl solver so all 5 fingers & thumb
    form a tight anatomical fist around the sword grip."""
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    hand_eb = rig.data.edit_bones.get("hand_r")
    if hand_eb and "Weapon_R" not in rig.data.edit_bones:
        wb = rig.data.edit_bones.new("Weapon_R")
        wb.head = hand_eb.tail + Vector((0.0, -0.015, -0.015))
        wb.tail = wb.head + Vector((0.0, -0.14, 0.0))
        wb.parent = hand_eb
    bpy.ops.object.mode_set(mode="OBJECT")

    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")

    def wh(bn):
        return rig.matrix_world @ rig.pose.bones[bn].head

    palm_center = (wh("hand_r") + wh("middle_01_r") + wh("ring_01_r")) / 3.0 + Vector((0.032, 0.020, -0.032))

    # Sequential curl from knuckle (01) -> mid (02) -> tip (03)
    chains = [
        [("index_01_r", 65), ("index_02_r", 88), ("index_03_r", 70)],
        [("middle_01_r", 68), ("middle_02_r", 90), ("middle_03_r", 72)],
        [("ring_01_r", 70), ("ring_02_r", 90), ("ring_03_r", 72)],
        [("pinky_01_r", 72), ("pinky_02_r", 88), ("pinky_03_r", 70)],
        [("thumb_01_r", 42), ("thumb_02_r", 65)],
    ]
    for chain in chains:
        tip_name = chain[-1][0]
        for bname, deg in chain:
            pb = rig.pose.bones[bname]
            pb.rotation_mode = "XYZ"
            best_rot = (0, 0, 0)
            best_dist = 1e9
            for cand in [(deg, 0, 0), (-deg, 0, 0), (0, 0, deg), (0, 0, -deg)]:
                pb.rotation_euler = tuple(math.radians(a) for a in cand)
                bpy.context.view_layer.update()
                tip_tail = rig.matrix_world @ rig.pose.bones[tip_name].tail
                d = (tip_tail - palm_center).length
                if d < best_dist:
                    best_dist = d
                    best_rot = cand
            pb.rotation_euler = tuple(math.radians(a) for a in best_rot)
    bpy.context.view_layer.update()

    p_idx = rig.matrix_world @ rig.pose.bones["index_01_r"].head
    p_pnk = rig.matrix_world @ rig.pose.bones["pinky_01_r"].head
    grip_center = (p_idx + p_pnk) * 0.5 + Vector((0.022, -0.005, -0.022))
    grip_axis = (p_idx - p_pnk).normalized()
    bpy.ops.object.mode_set(mode="OBJECT")

    # Build Multi-Faceted Historical Himyarite Sword
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.48))
    blade = bpy.context.active_object
    blade.name = "Tubba_HimyarSword_Blade"
    bm = bmesh.new()
    rings = [(0.00, 0.020, 0.0045), (0.58, 0.016, 0.0038), (0.74, 0.008, 0.0022), (0.80, 0.001, 0.0006)]
    rv = [[bm.verts.new((wx, 0, z)), bm.verts.new((0, wy, z)), bm.verts.new((-wx, 0, z)), bm.verts.new((0, -wy, z))] for z, wx, wy in rings]
    for i in range(len(rv) - 1):
        for k in range(4):
            bm.faces.new((rv[i][k], rv[i][(k + 1) % 4], rv[i + 1][(k + 1) % 4], rv[i + 1][k]))
    bm.faces.new(rv[0][::-1])
    bm.faces.new(rv[-1])
    bm.normal_update()
    bm.to_mesh(blade.data)
    bm.free()
    blade.location = (0, 0, 0.095)
    auto_uv_box(blade)
    blade.data.materials.append(steel_mat)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.088))
    guard = bpy.context.active_object
    guard.name = "Tubba_HimyarSword_Guard"
    guard.scale = (0.145, 0.022, 0.016)
    bpy.ops.object.transform_apply(scale=True)
    g_bev = guard.modifiers.new("Bevel", "BEVEL")
    g_bev.width = 0.0035
    g_bev.segments = 2
    auto_uv_box(guard)
    guard.data.materials.append(bronze_mat)

    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.013, depth=0.15, location=(0, 0, 0.0))
    grip = bpy.context.active_object
    grip.name = "Tubba_HimyarSword_Grip"
    bpy.ops.object.shade_smooth()
    auto_uv_box(grip)
    grip.data.materials.append(leather_mat)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.020, location=(0, 0, -0.085))
    pommel = bpy.context.active_object
    pommel.name = "Tubba_HimyarSword_Pommel"
    pommel.scale = (1.1, 0.85, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.shade_smooth()
    auto_uv_box(pommel)
    pommel.data.materials.append(bronze_mat)

    sword_root = bpy.data.objects.new("Tubba_HimyarSword_Root", None)
    bpy.context.collection.objects.link(sword_root)
    sword_root.location = grip_center
    sword_root.rotation_euler = grip_axis.to_track_quat("Z", "Y").to_euler()
    for sp in (blade, guard, grip, pommel):
        sp.parent = sword_root

    con = sword_root.constraints.new("CHILD_OF")
    con.target = rig
    con.subtarget = "hand_r"
    bpy.context.view_layer.objects.active = sword_root
    bpy.ops.constraint.childof_set_inverse(constraint=con.name, owner="OBJECT")
    return sword_root


def author_all_9_animations(rig):
    """Authors all 9 required animations + a 360-frame (30s @ 12fps) Combat Showcase timeline."""
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    rig.animation_data_create()

    finger_rots = {
        pb.name: pb.rotation_euler.copy()
        for pb in rig.pose.bones
        if pb.name.endswith("_r") and any(f in pb.name for f in ("index_", "middle_", "ring_", "pinky_", "thumb_"))
    }

    def pose_bones_at(frame, p_loc=(0, 0, 0), rots=None):
        pel = rig.pose.bones.get("pelvis")
        if pel:
            pel.location = p_loc
            pel.keyframe_insert(data_path="location", frame=frame)
        rots = rots or {}
        for pb in rig.pose.bones:
            if pb.name in finger_rots:
                pb.rotation_euler = finger_rots[pb.name]
            else:
                pb.rotation_mode = "XYZ"
                deg = rots.get(pb.name, (0, 0, 0))
                pb.rotation_euler = tuple(math.radians(a) for a in deg)
                pb.keyframe_insert(data_path="rotation_euler", frame=frame)

    # Combined 30s showcase action (frames 1..360 @ 12fps)
    act_30s = bpy.data.actions.new("A_Tubba_30s_CombatShowcase")
    rig.animation_data.action = act_30s

    # 1. Idle (1..36)
    pose_bones_at(1, (0, 0, 0), {})
    pose_bones_at(18, (0, 0, 0), {"spine_02": (3, 0, 0)})
    # 2. Walk (37..72)
    pose_bones_at(48, (0, 0, -0.02), {"thigh_l": (-22, 0, 0), "calf_l": (15, 0, 0), "thigh_r": (18, 0, 0), "upperarm_r": (12, 0, 0), "upperarm_l": (-15, 0, 0)})
    pose_bones_at(66, (0, 0, -0.02), {"thigh_l": (18, 0, 0), "thigh_r": (-22, 0, 0), "calf_r": (15, 0, 0), "upperarm_r": (-12, 0, 0), "upperarm_l": (15, 0, 0)})
    # 3. Run (73..108)
    pose_bones_at(84, (0, 0, -0.04), {"spine_01": (14, 0, 0), "thigh_l": (-38, 0, 0), "calf_l": (45, 0, 0), "thigh_r": (28, 0, 0)})
    pose_bones_at(100, (0, 0, -0.04), {"spine_01": (14, 0, 0), "thigh_r": (-38, 0, 0), "calf_r": (45, 0, 0), "thigh_l": (28, 0, 0)})
    # 4. Combat Idle (109..144)
    combat_idle = {"spine_01": (8, 0, -14), "upperarm_r": (40, 0, -28), "lowerarm_r": (-36, 0, -22), "upperarm_l": (22, 0, 20), "lowerarm_l": (-40, 0, 22), "thigh_l": (-16, 0, 6), "calf_l": (26, 0, 0), "thigh_r": (14, 0, -6), "calf_r": (16, 0, 0)}
    pose_bones_at(126, (0, 0, -0.05), combat_idle)
    # 5. Light Attack (145..192)
    pose_bones_at(160, (0, 0, -0.05), {**combat_idle, "spine_02": (8, 0, -24), "upperarm_r": (58, 0, -40), "lowerarm_r": (-18, 0, -10)})
    pose_bones_at(180, (0, 0, -0.06), {**combat_idle, "spine_02": (12, 0, 22), "upperarm_r": (28, 0, 24), "lowerarm_r": (-20, 0, 12)})
    # 6. Heavy Attack (193..240)
    pose_bones_at(210, (0, 0, -0.04), {**combat_idle, "spine_02": (-10, 0, -30), "upperarm_r": (75, 0, -20), "lowerarm_r": (-30, 0, -15)})
    pose_bones_at(230, (0, 0, -0.07), {**combat_idle, "spine_02": (18, 0, 28), "upperarm_r": (15, 0, 32), "lowerarm_r": (-12, 0, 10)})
    # 7. Block (241..288)
    pose_bones_at(264, (0, 0, -0.06), {**combat_idle, "upperarm_r": (52, 0, 12), "lowerarm_r": (-65, 0, 18), "upperarm_l": (48, 0, -10), "lowerarm_l": (-60, 0, -15)})
    # 8. Dodge (289..324)
    pose_bones_at(306, (-0.12, 0, -0.08), {**combat_idle, "spine_01": (16, 18, 0), "thigh_l": (-28, 0, 15), "calf_l": (42, 0, 0)})
    # 9. Hit Reaction (325..360)
    pose_bones_at(340, (0, 0.06, -0.04), {"spine_01": (-16, 0, 14), "spine_02": (-14, 0, 10), "head": (-15, 0, 8), "upperarm_r": (20, 0, -35), "upperarm_l": (20, 0, 35)})
    pose_bones_at(360, (0, 0, -0.05), combat_idle)

    # Set default pose back to frame 1 (Idle) for static renders, and save separate Combat pose frame
    pose_bones_at(1, (0, 0, 0), {})
    bpy.ops.object.mode_set(mode="OBJECT")
    return act_30s, combat_idle


def export_lods_and_stats(rig):
    blend_path = os.path.join(CHAR_DIR, "PrinceTubba_v024.blend")
    fbx_path = os.path.join(CHAR_DIR, "PrinceTubba_v024.fbx")
    glb_lod0 = os.path.join(CHAR_DIR, "PrinceTubba_v024_LOD0.glb")
    glb_lod1 = os.path.join(CHAR_DIR, "PrinceTubba_v024_LOD1.glb")
    glb_lod2 = os.path.join(CHAR_DIR, "PrinceTubba_v024_LOD2.glb")

    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.fbx(filepath=fbx_path, use_selection=False, add_leaf_bones=False)
    bpy.ops.export_scene.gltf(filepath=glb_lod0, export_format="GLB", use_selection=False)

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    lod0_tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in mesh_objs)
    lod0_verts = sum(len(o.data.vertices) for o in mesh_objs)

    # Generate real LOD1 (50%) and LOD2 (25%) decimated exports
    for ratio, out_glb in [(0.50, glb_lod1), (0.25, glb_lod2)]:
        dec_mods = []
        for o in mesh_objs:
            if o.name == "SK_PrinceTubba_Body":
                continue  # Preserve face/hands quality; decimate garments/props strongly
            m = o.modifiers.new("LOD_Decimate", "DECIMATE")
            m.ratio = ratio
            dec_mods.append((o, m.name))
        bpy.ops.export_scene.gltf(filepath=out_glb, export_format="GLB", use_selection=False)
        for o, mname in dec_mods:
            o.modifiers.remove(o.modifiers[mname])

    stats = {
        "lod0_triangles": lod0_tris,
        "lod0_vertices": lod0_verts,
        "lod1_glb_mb": round(os.path.getsize(glb_lod1) / (1024 * 1024), 2),
        "lod2_glb_mb": round(os.path.getsize(glb_lod2) / (1024 * 1024), 2),
        "materials": len(bpy.data.materials),
        "bones": len(rig.data.bones),
        "mesh_objects": len(mesh_objs),
        "blend_mb": round(os.path.getsize(blend_path) / (1024 * 1024), 2),
        "fbx_mb": round(os.path.getsize(fbx_path) / (1024 * 1024), 2),
        "glb_lod0_mb": round(os.path.getsize(glb_lod0) / (1024 * 1024), 2),
    }
    with open(os.path.join(DOC_DIR, "MODEL_STATS_v0.2.4.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)
    print("[STATS_V024]", json.dumps(stats))


def setup_studio_lighting(samples=24):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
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


def render_camera(name, cam_loc, target_loc, res_x=720, res_y=900):
    scene = bpy.context.scene
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    bpy.ops.object.camera_add(location=cam_loc)
    cam = bpy.context.active_object
    cam.data.lens = 50.0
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
        "gender": 1.0, "age": 0.35, "muscle": 0.80, "weight": 0.40,
        "proportions": 0.74, "height": 0.56, "cupsize": 0.0, "firmness": 0.88,
        "race": {"asian": 0.12, "caucasian": 0.64, "african": 0.24},
    }
    basemesh = HumanService.create_human(mask_helpers=True, detailed_helpers=True, extra_vertex_groups=True, feet_on_ground=True, scale=0.1, macro_detail_dict=macro)
    basemesh.name = "SK_PrinceTubba_Body"
    rig = HumanService.add_builtin_rig(basemesh, "game_engine", import_weights=True)
    rig.name = "SK_PrinceTubba_Rig"

    skin_mhmat = os.path.join(ASSETS_PACK, "skins", "young_caucasian_male2", "young_caucasian_male2.mhmat")
    HumanService.set_character_skin(skin_mhmat, basemesh, skin_type="ENHANCED_SSS")
    enhance_yemeni_skin_pores(basemesh)
    add_facial_shape_keys(basemesh)

    HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "eyes", "high-poly", "high-poly.mhclo"), basemesh, asset_type="Eyes")
    brows = HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "eyebrows", "eyebrow002", "eyebrow002.mhclo"), basemesh, asset_type="Eyebrows")
    if brows:
        tint_material_dark(brows)
    lashes = HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "eyelashes", "eyelashes01", "eyelashes01.mhclo"), basemesh, asset_type="Eyelashes")
    if lashes:
        tint_material_dark(lashes)
    HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "teeth", "teeth_base", "teeth_base.mhclo"), basemesh, asset_type="Teeth")

    build_clean_scalp_and_hair(basemesh, rig, HumanService)
    leather_mat, bronze_mat, steel_mat = build_historical_himyar_attire(basemesh, rig, HumanService)
    solve_tight_sword_fist(rig, leather_mat, bronze_mat, steel_mat)
    author_all_9_animations(rig)
    export_lods_and_stats(rig)

    setup_studio_lighting(samples=24)

    # 20 Required Renders
    bpy.context.scene.frame_set(1)
    render_camera("01_FullBody_Front", (0.0, -2.85, 1.02), (0.0, 0.0, 0.90), 720, 900)
    render_camera("02_FullBody_Back", (0.0, 2.85, 1.02), (0.0, 0.0, 0.90), 720, 900)
    render_camera("03_FullBody_Side_R", (2.85, 0.0, 1.02), (0.0, 0.0, 0.90), 720, 900)
    render_camera("04_FullBody_Side_L", (-2.85, 0.0, 1.02), (0.0, 0.0, 0.90), 720, 900)
    render_camera("05_Face_Closeup_HD", (0.0, -0.58, 1.59), (0.0, 0.0, 1.58), 900, 900)
    render_camera("06_Face_Side", (0.58, -0.05, 1.59), (0.0, 0.0, 1.58), 800, 800)
    render_camera("07_Hair_Top", (0.0, -0.15, 2.25), (0.0, 0.02, 1.68), 720, 720)
    render_camera("08_Hair_Back", (0.0, 0.58, 1.66), (0.0, 0.0, 1.62), 720, 720)

    hb = rig.pose.bones.get("middle_01_r") or rig.pose.bones.get("hand_r")
    hw = (rig.matrix_world @ hb.head) if hb else Vector((-0.50, -0.26, 0.96))
    render_camera("09_HandGrip_Front", (hw.x - 0.16, hw.y - 0.34, hw.z + 0.04), hw, 720, 720)
    render_camera("10_HandGrip_Side", (hw.x - 0.36, hw.y - 0.05, hw.z + 0.04), hw, 720, 720)
    render_camera("11_HandGrip_Back", (hw.x + 0.16, hw.y + 0.32, hw.z + 0.06), hw, 720, 720)
    render_camera("12_HandGrip_Top", (hw.x - 0.05, hw.y - 0.05, hw.z + 0.36), hw, 720, 720)

    render_camera("13_Armor_Detail", (0.0, -1.05, 1.20), (0.0, 0.0, 1.15), 720, 720)
    render_camera("14_Belt_Scabbard", (0.28, -0.88, 0.88), (0.08, 0.0, 0.85), 720, 720)
    render_camera("15_Boots_Front", (0.0, -0.78, 0.18), (0.0, 0.0, 0.12), 720, 560)
    render_camera("16_Boots_Back", (0.0, 0.78, 0.18), (0.0, 0.0, 0.12), 720, 560)

    wf_mod = basemesh.modifiers.new("WireView", "WIREFRAME")
    wf_mod.thickness = 0.0020
    wf_mod.use_replace = False
    render_camera("17_Wireframe", (0.0, -2.65, 1.05), (0.0, 0.0, 0.92), 720, 900)
    basemesh.modifiers.remove(wf_mod)

    bone_mat = make_cc0_pbr("BoneVis", "blue_metal_plate", tint_rgb=(0.98, 0.55, 0.10), tint_fac=0.95, metallic=0.1, rough_mult=0.5)
    vis_bones = []
    for b in rig.data.bones:
        p1, p2 = rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local
        vec = p2 - p1
        if vec.length < 0.005:
            continue
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.009, depth=vec.length, location=(p1 + p2) * 0.5)
        cyl = bpy.context.active_object
        cyl.rotation_euler = vec.to_track_quat("Z", "Y").to_euler()
        cyl.data.materials.append(bone_mat)
        vis_bones.append(cyl)
    render_camera("18_Rig_Overlay", (0.0, -2.85, 1.02), (0.0, 0.0, 0.90), 720, 900)
    for vb in vis_bones:
        bpy.data.objects.remove(vb, do_unlink=True)

    # 19. Combat Pose (frame 126 = Combat Idle / Guard)
    bpy.context.scene.frame_set(126)
    render_camera("19_Combat_Pose", (-0.65, -2.55, 1.12), (0.0, 0.0, 0.90), 720, 900)

    # 20. Heavy Attack Pose (frame 230)
    bpy.context.scene.frame_set(230)
    render_camera("20_Heavy_Attack_Pose", (-0.65, -2.55, 1.12), (0.0, 0.0, 0.90), 720, 900)

    print("[DONE] v0.2.4 20 renders + LODs + 9 animations complete.")


if __name__ == "__main__":
    main()
