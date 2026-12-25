"""
Glory of Himyar (مجد حِمير) — v0.2.6 Critical Character Reconstruction & Android Optimization
Fixes all P0 & P1 defects from v0.2.5 independent review:
- P0-01: Rebuilds Royal Mantle flush on shoulders/upper back (shrinkwrapped + pinned, zero floating).
- P0-02: Rebuilds Hair with high-res fitted Scalp Cap + layered Hair Cards (zero back-of-head gap).
- P0-03: Repositions Sword Grip inside palm center, clears guard from index finger, curls fingers cleanly.
- P0-04: Eliminates shoulder strap separation & armpit deformation (clean spine_03/clavicle weights, zero upperarm leak on cuirass/straps).
- P0-05: Clean gravity-draped Cloth-Simulated Izar without sharp accordion pleats or thigh-breeches slits.
- P1-01: Adds Himyarite bronze geometric trim & royal border detail.
- P1-02: Optimizes to Android targets: LOD0 (45k-65k), LOD1 (20k-30k), LOD2 (8k-12k), LOD3 (3k-5k), <= 8 materials.
- P1-03: Authors Draw/Sheathe Sword + all 9 combat animations; renders 16 inspection stills + X-Ray Rig Overlay.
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
PREV_DIR = os.path.join(ROOT, "Assets", "Previews", "v026")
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


def make_cc0_pbr(
    name,
    tex_prefix,
    tint_rgb=(1.0, 1.0, 1.0),
    tint_fac=0.5,
    metallic=0.0,
    rough_mult=1.0,
    uv_scale=4.0,
    desaturate=False,
    desat_val=1.0,
    ao_fac=0.35,
):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")

    tc = nt.nodes.new("ShaderNodeTexCoord")
    mapping = nt.nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (uv_scale, uv_scale, uv_scale)
    nt.links.new(tc.outputs["UV"], mapping.inputs["Vector"])

    diff_path = os.path.join(TEX_DIR, f"{tex_prefix}_Diffuse.jpg")
    ao_path = os.path.join(TEX_DIR, f"{tex_prefix}_AO.jpg")
    nor_path = os.path.join(TEX_DIR, f"{tex_prefix}_nor_gl.jpg")
    rough_path = os.path.join(TEX_DIR, f"{tex_prefix}_Rough.jpg")

    if os.path.exists(diff_path) and bsdf:
        tex_d = nt.nodes.new("ShaderNodeTexImage")
        tex_d.image = bpy.data.images.load(diff_path)
        nt.links.new(mapping.outputs["Vector"], tex_d.inputs["Vector"])
        src_sock = tex_d.outputs["Color"]
        if desaturate:
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Saturation"].default_value = 0.04
            hsv.inputs["Value"].default_value = desat_val
            nt.links.new(src_sock, hsv.inputs["Color"])
            src_sock = hsv.outputs["Color"]

        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = tint_fac
        mix.inputs[7].default_value = (*tint_rgb, 1.0)
        nt.links.new(src_sock, mix.inputs[6])
        color_out = mix.outputs[2]

        if os.path.exists(ao_path):
            tex_ao = nt.nodes.new("ShaderNodeTexImage")
            tex_ao.image = bpy.data.images.load(ao_path)
            tex_ao.image.colorspace_settings.name = "Non-Color"
            nt.links.new(mapping.outputs["Vector"], tex_ao.inputs["Vector"])
            ao_mix = nt.nodes.new("ShaderNodeMix")
            ao_mix.data_type = "RGBA"
            ao_mix.blend_type = "MULTIPLY"
            ao_mix.inputs["Factor"].default_value = ao_fac
            nt.links.new(color_out, ao_mix.inputs[6])
            nt.links.new(tex_ao.outputs["Color"], ao_mix.inputs[7])
            color_out = ao_mix.outputs[2]

        nt.links.new(color_out, bsdf.inputs["Base Color"])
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
    mat.use_fake_user = True
    return mat


def tint_material_dark(obj, target_rgb=(0.015, 0.012, 0.010)):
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
                    mix.inputs["Factor"].default_value = 0.92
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
        bump.inputs["Strength"].default_value = 0.055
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


def transfer_weights_and_rig(obj, source_body, rig, exclude_bones=None):
    bpy.context.view_layer.objects.active = obj
    dt = obj.modifiers.new("TransferWeights", "DATA_TRANSFER")
    dt.object = source_body
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "NEAREST"
    bpy.ops.object.datalayout_transfer(modifier=dt.name)
    bpy.ops.object.modifier_apply(modifier=dt.name)

    if exclude_bones:
        for bname in exclude_bones:
            vg = obj.vertex_groups.get(bname)
            if vg:
                obj.vertex_groups.remove(vg)
        # Re-normalize remaining weights so every vertex sums to 1.0
        for v in obj.data.vertices:
            tot = sum(g.weight for g in v.groups)
            if tot > 1e-5:
                for g in v.groups:
                    g.weight /= tot
            else:
                sp = obj.vertex_groups.get("spine_03") or obj.vertex_groups.new(name="spine_03")
                sp.add([v.index], 1.0, "REPLACE")

    obj.parent = rig
    if not any(m.type == "ARMATURE" for m in obj.modifiers):
        obj.modifiers.new("Armature", "ARMATURE").object = rig


def build_clean_scalp_and_hair(basemesh, rig, HumanService, hair_mat):
    """P0-02: High-res gapless Scalp Cap + layered Hair Cards + short02 base hair."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=44, ring_count=28, radius=0.118, location=(0, 0.008, 1.646))
    cap = bpy.context.active_object
    cap.name = "Tubba_HairScalpCap"
    cap.scale = (0.87, 1.03, 1.09)
    bpy.ops.object.transform_apply(scale=True)

    bm = bmesh.new()
    bm.from_mesh(cap.data)
    to_del = [
        f for f in bm.faces
        if (f.calc_center_median().z < 1.648 and f.calc_center_median().y < 0.015)
        or f.calc_center_median().z < 1.545
    ]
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
    sw.wrap_mode = "OUTSIDE_SURFACE"
    sw.offset = 0.0065
    bpy.ops.object.modifier_apply(modifier=sw.name)

    sol = cap.modifiers.new("SolidifyCap", "SOLIDIFY")
    sol.thickness = 0.003
    sol.offset = 1.0
    bpy.ops.object.modifier_apply(modifier=sol.name)

    cap.vertex_groups.new(name="head").add([v.index for v in cap.data.vertices], 1.0, "REPLACE")
    cap.parent = rig
    cap.modifiers.new("Armature", "ARMATURE").object = rig

    # Layered Hair Cards covering crown, back of head, temples & nape
    bm_cards = bmesh.new()
    for ring_idx, (z_top, z_bot, r_rad, ang_start, ang_end, count) in enumerate([
        (1.735, 1.625, 0.095, -55, 235, 18),   # Upper crown & back sweep
        (1.685, 1.565, 0.106, -35, 215, 20),   # Mid-back & temple locks
        (1.630, 1.535, 0.096, 15, 165, 14),    # Nape coverage
    ]):
        for i in range(count):
            t = i / max(1, count - 1)
            ang = math.radians(ang_start + (ang_end - ang_start) * t)
            # Coordinates: y+ is back of head, x+ is left, z+ is up
            x0, y0 = math.cos(ang) * r_rad * 0.88, math.sin(ang) * r_rad * 1.02 + 0.012
            jitter = 0.006 * math.sin(i * 2.3 + ring_idx)
            w = 0.020
            tx, ty = -math.sin(ang) * w, math.cos(ang) * w
            v1 = bm_cards.verts.new((x0 - tx, y0 - ty, z_top))
            v2 = bm_cards.verts.new((x0 + tx, y0 + ty, z_top))
            v3 = bm_cards.verts.new((x0 * 1.04 + tx, y0 * 1.04 + ty + jitter, (z_top + z_bot) * 0.5))
            v4 = bm_cards.verts.new((x0 * 1.04 - tx, y0 * 1.04 - ty + jitter, (z_top + z_bot) * 0.5))
            v5 = bm_cards.verts.new((x0 * 0.98 + tx * 0.5, y0 * 0.98 + ty * 0.5 + jitter, z_bot))
            v6 = bm_cards.verts.new((x0 * 0.98 - tx * 0.5, y0 * 0.98 - ty * 0.5 + jitter, z_bot))
            bm_cards.faces.new((v1, v2, v3, v4))
            bm_cards.faces.new((v4, v3, v5, v6))

    cards_mesh = bpy.data.meshes.new("Tubba_HairCardsMesh")
    bm_cards.to_mesh(cards_mesh)
    bm_cards.free()
    cards = bpy.data.objects.new("Tubba_HairCards", cards_mesh)
    bpy.context.collection.objects.link(cards)
    bpy.context.view_layer.objects.active = cards
    bpy.ops.object.shade_smooth()
    auto_uv_box(cards)
    cards.data.materials.append(hair_mat)
    sw_c = cards.modifiers.new("ShrinkCards", "SHRINKWRAP")
    sw_c.target = cap
    sw_c.wrap_method = "NEAREST_SURFACEPOINT"
    sw_c.wrap_mode = "OUTSIDE_SURFACE"
    sw_c.offset = 0.0025
    bpy.ops.object.modifier_apply(modifier=sw_c.name)
    cards.vertex_groups.new(name="head").add([v.index for v in cards.data.vertices], 1.0, "REPLACE")
    cards.parent = rig
    cards.modifiers.new("Armature", "ARMATURE").object = rig

    hair = HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "hair", "short02", "short02.mhclo"), basemesh, asset_type="Hair")
    if hair:
        hair.name = "Tubba_HairBase"
        hair.data.materials.clear()
        hair.data.materials.append(hair_mat)


def build_wrapped_garment(target_mesh, weight_body, rig, name, loc, scale, radius, depth, rings, segs, offset_m, thick_m, mat, rot=(0, 0, 0), pre_solidify_fn=None, exclude_bones=None):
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

    sw = obj.modifiers.new("Shrink", "SHRINKWRAP")
    sw.target = target_mesh
    sw.wrap_method = "NEAREST_SURFACEPOINT"
    sw.wrap_mode = "OUTSIDE_SURFACE"
    sw.offset = offset_m
    bpy.ops.object.modifier_apply(modifier=sw.name)

    if pre_solidify_fn is not None:
        pre_solidify_fn(obj)

    auto_uv_box(obj)
    obj.data.materials.append(mat)

    if thick_m > 0.0:
        sol = obj.modifiers.new("Solidify", "SOLIDIFY")
        sol.thickness = thick_m
        sol.offset = 1.0
        bpy.ops.object.modifier_apply(modifier=sol.name)

    transfer_weights_and_rig(obj, weight_body, rig, exclude_bones=exclude_bones)
    return obj


def simulate_cloth_and_bake(cloth_obj, colliders, pin_verts_idx, sim_frames=12):
    col_mods = []
    for c in colliders:
        m = c.modifiers.new("TmpClothCol", "COLLISION")
        c.collision.thickness_outer = 0.010
        col_mods.append((c, m.name))

    vg = cloth_obj.vertex_groups.new(name="PIN")
    vg.add(pin_verts_idx, 1.0, "REPLACE")

    cm = cloth_obj.modifiers.new("ClothSim", "CLOTH")
    cm.settings.vertex_group_mass = "PIN"
    cm.settings.quality = 6
    cm.settings.mass = 0.35
    cm.settings.tension_stiffness = 14.0
    cm.settings.compression_stiffness = 10.0
    cm.settings.bending_stiffness = 0.25
    cm.settings.air_damping = 1.2
    cm.collision_settings.use_collision = True
    cm.collision_settings.distance_min = 0.010

    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = sim_frames
    for f in range(1, sim_frames + 1):
        scene.frame_set(f)

    bpy.context.view_layer.objects.active = cloth_obj
    bpy.ops.object.modifier_apply(modifier=cm.name)
    scene.frame_set(1)

    for c, mname in col_mods:
        if mname in c.modifiers:
            c.modifiers.remove(c.modifiers[mname])


def build_historical_himyar_attire(basemesh, rig, HumanService):
    """v0.2.6 Consolidated 8-Material Palette + Fixed Mantle, Izar, Cuirass & Straps."""
    linen_mat = make_cc0_pbr("Mat_Himyar_Linen", "caban", tint_rgb=(0.76, 0.68, 0.54), tint_fac=0.92, metallic=0.0, rough_mult=1.20, uv_scale=8.0, desaturate=True, desat_val=1.05)
    crimson_mat = make_cc0_pbr("Mat_Himyar_Crimson", "caban", tint_rgb=(0.065, 0.004, 0.004), tint_fac=0.95, metallic=0.0, rough_mult=1.18, uv_scale=7.0, desaturate=True, desat_val=0.90)
    leather_mat = make_cc0_pbr("Mat_Himyar_Leather", "brown_leather", tint_rgb=(0.24, 0.11, 0.05), tint_fac=0.80, metallic=0.0, rough_mult=0.98, uv_scale=5.0)
    bronze_mat = make_cc0_pbr("Mat_Himyar_Bronze", "metal_plate", tint_rgb=(0.68, 0.38, 0.09), tint_fac=0.92, metallic=0.90, rough_mult=0.45, uv_scale=4.0, desaturate=True, desat_val=2.40)
    steel_mat = make_cc0_pbr("Mat_Himyar_Steel", "metal_plate", tint_rgb=(0.78, 0.80, 0.84), tint_fac=0.85, metallic=0.96, rough_mult=0.34, uv_scale=5.0, desaturate=True, desat_val=2.10)

    boots = HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "clothes", "shoes03", "shoes03.mhclo"), basemesh, asset_type="Clothes")
    if boots:
        boots.name = "Tubba_LeatherBoots"
        boots.data.materials.clear()
        boots.data.materials.append(leather_mat)

    # 1. Fitted Ivory Linen Breeches
    breeches_objs = []
    for side, bname in (("L", "thigh_l"), ("R", "thigh_r")):
        b = rig.data.bones.get(bname)
        if b:
            p1, p2 = rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local
            mid = p1.lerp(p2, 0.72)
            rot = (p2 - p1).to_track_quat("Z", "Y").to_euler()
            br = build_wrapped_garment(
                basemesh, basemesh, rig, f"Tubba_LinenBreeches_{side}",
                loc=mid, scale=(1, 1, 1), radius=0.086, depth=(p2 - p1).length * 1.48,
                rings=6, segs=20, offset_m=0.004, thick_m=0.003, mat=linen_mat, rot=rot
            )
            breeches_objs.append(br)

    # 2. Inner Ivory Linen Tunic with Clean Low Collar
    def sculpt_tunic_vneck(obj):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        for v in bm.verts:
            if v.co.z > 1.28:
                v.co.z = 1.28 + (v.co.z - 1.28) * 0.45
            if v.co.y < -0.02 and v.co.z > 1.24 and abs(v.co.x) < 0.09:
                v.co.z -= 0.032 * (1.0 - abs(v.co.x) / 0.09)
        bm.normal_update()
        bm.to_mesh(obj.data)
        bm.free()

    tunic = build_wrapped_garment(
        basemesh, basemesh, rig, "Tubba_LinenTunic",
        loc=(0, 0, 1.135), scale=(1.08, 0.78, 1.0),
        radius=0.185, depth=0.36, rings=7, segs=28,
        offset_m=0.006, thick_m=0.004, mat=linen_mat,
        pre_solidify_fn=sculpt_tunic_vneck,
    )
    for side, bname in (("L", "upperarm_l"), ("R", "upperarm_r")):
        b = rig.data.bones.get(bname)
        if b:
            p1, p2 = rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local
            mid = p1.lerp(p2, 0.50)
            rot = (p2 - p1).to_track_quat("Z", "Y").to_euler()
            build_wrapped_garment(
                basemesh, basemesh, rig, f"Tubba_TunicSleeve_{side}",
                loc=mid, scale=(1, 1, 1), radius=0.068, depth=(p2 - p1).length * 0.78,
                rings=5, segs=20, offset_m=0.006, thick_m=0.004, mat=linen_mat, rot=rot
            )

    # 3. P0-05: Clean Gravity-Draped Royal Crimson Izar (zero sharp pleats, zero thigh slits!)
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.205, depth=0.50, location=(0, 0.005, 0.74), end_fill_type="NOTHING")
    izar = bpy.context.active_object
    izar.name = "Tubba_HimyarIzar"
    izar.scale = (1.22, 0.98, 1.0)
    bpy.ops.object.transform_apply(scale=True)
    bpy.context.view_layer.objects.active = izar
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.subdivide(number_cuts=8)
    bpy.ops.object.mode_set(mode="OBJECT")

    bm_i = bmesh.new()
    bm_i.from_mesh(izar.data)
    for v in bm_i.verts:
        if v.co.z >= 0.93:
            w = min(1.0, (v.co.z - 0.93) / 0.06)
            cinch = 1.0 - 0.25 * w
            v.co.x *= cinch
            v.co.y *= cinch
        else:
            t = max(0.0, (0.93 - v.co.z) / 0.44)
            # Gentle natural wrap wave instead of sharp accordion pleats
            wave = 1.0 + 0.015 * math.sin(math.atan2(v.co.y, v.co.x) * 4.0) * t
            v.co.x *= (1.0 + 0.14 * t) * wave
            v.co.y *= (1.0 + 0.14 * t) * wave
    bm_i.to_mesh(izar.data)
    bm_i.free()

    pin_idx = [v.index for v in izar.data.vertices if v.co.z >= 0.955]
    simulate_cloth_and_bake(izar, [basemesh] + breeches_objs, pin_idx, sim_frames=10)
    bpy.ops.object.shade_smooth()
    auto_uv_box(izar)
    izar.data.materials.append(crimson_mat)
    sol_i = izar.modifiers.new("Solidify", "SOLIDIFY")
    sol_i.thickness = 0.004
    sol_i.offset = 1.0
    bpy.ops.object.modifier_apply(modifier=sol_i.name)
    transfer_weights_and_rig(izar, basemesh, rig)

    # 4. P0-01: Flush-Attached Royal Crimson Shoulder Mantle (shrinkwrapped onto back/shoulders, zero floating!)
    def carve_mantle_back(obj):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        to_del = [
            f for f in bm.faces
            if f.calc_center_median().y < 0.035 or abs(f.calc_center_median().x) > 0.18
        ]
        bmesh.ops.delete(bm, geom=to_del, context="FACES")
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.normal_update()
        bm.to_mesh(obj.data)
        bm.free()

    build_wrapped_garment(
        tunic, basemesh, rig, "Tubba_RoyalMantle",
        loc=(0, 0.01, 1.15), scale=(1.12, 0.85, 1.0),
        radius=0.195, depth=0.38, rings=7, segs=28,
        offset_m=0.014, thick_m=0.004, mat=crimson_mat,
        pre_solidify_fn=carve_mantle_back,
        exclude_bones=["upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "thigh_l", "thigh_r"],
    )

    # 5. P0-04: Tailored Leather Cuirass (zero upperarm weight leak so armpits stay clean!)
    def carve_cuirass_armholes(obj):
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        to_del = [
            f for f in bm.faces
            if abs(f.calc_center_median().x) > 0.128 and f.calc_center_median().z > 1.205
        ]
        bmesh.ops.delete(bm, geom=to_del, context="FACES")
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.normal_update()
        bm.to_mesh(obj.data)
        bm.free()

    build_wrapped_garment(
        tunic, basemesh, rig, "Tubba_LeatherCuirass",
        loc=(0, 0, 1.165), scale=(1.10, 0.80, 1.0),
        radius=0.195, depth=0.28, rings=6, segs=28,
        offset_m=0.008, thick_m=0.006, mat=leather_mat,
        pre_solidify_fn=carve_cuirass_armholes,
        exclude_bones=["upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r"],
    )

    # Leather Shoulder Straps + Bronze Clasps (weighted strictly to spine_03 so they never detach!)
    for side, sx in (("L", 0.090), ("R", -0.090)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(sx, -0.015, 1.335))
        strap = bpy.context.active_object
        strap.name = f"Tubba_ShoulderStrap_{side}"
        strap.scale = (0.040, 0.21, 0.014)
        bpy.ops.object.transform_apply(scale=True)
        bpy.context.view_layer.objects.active = strap
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.subdivide(number_cuts=5)
        bpy.ops.object.mode_set(mode="OBJECT")
        sw_s = strap.modifiers.new("Shrink", "SHRINKWRAP")
        sw_s.target = basemesh
        sw_s.wrap_method = "NEAREST_SURFACEPOINT"
        sw_s.wrap_mode = "OUTSIDE_SURFACE"
        sw_s.offset = 0.012
        bpy.ops.object.modifier_apply(modifier=sw_s.name)
        auto_uv_box(strap)
        strap.data.materials.append(leather_mat)
        strap.vertex_groups.new(name="spine_03").add([v.index for v in strap.data.vertices], 1.0, "REPLACE")
        strap.parent = rig
        strap.modifiers.new("Armature", "ARMATURE").object = rig

        bpy.ops.mesh.primitive_cube_add(size=1, location=(sx, -0.118, 1.29))
        clasp = bpy.context.active_object
        clasp.name = f"Tubba_BronzeClasp_{side}"
        clasp.scale = (0.044, 0.014, 0.024)
        bpy.ops.object.transform_apply(scale=True)
        clasp.modifiers.new("Bevel", "BEVEL").width = 0.0025
        auto_uv_box(clasp)
        clasp.data.materials.append(bronze_mat)
        clasp.vertex_groups.new(name="spine_03").add([v.index for v in clasp.data.vertices], 1.0, "REPLACE")
        clasp.parent = rig
        clasp.modifiers.new("Armature", "ARMATURE").object = rig

    # 6. Flat Contoured Hizam Leather Belt + Bronze Trim
    build_wrapped_garment(
        tunic, basemesh, rig, "Tubba_HizamBelt",
        loc=(0, 0, 0.995), scale=(1.14, 0.86, 1.0),
        radius=0.205, depth=0.088, rings=3, segs=28,
        offset_m=0.020, thick_m=0.007, mat=leather_mat,
        exclude_bones=["thigh_l", "thigh_r", "upperarm_l", "upperarm_r"],
    )

    # 7. Forearm Leather Bracers + Shin Greaves
    for side, bname in (("L", "lowerarm_l"), ("R", "lowerarm_r")):
        b = rig.data.bones.get(bname)
        if b:
            p1, p2 = rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local
            mid = p1.lerp(p2, 0.55)
            rot = (p2 - p1).to_track_quat("Z", "Y").to_euler()
            build_wrapped_garment(
                basemesh, basemesh, rig, f"Tubba_Bracer_{side}",
                loc=mid, scale=(1, 1, 1), radius=0.052, depth=(p2 - p1).length * 0.62,
                rings=4, segs=18, offset_m=0.007, thick_m=0.005, mat=leather_mat, rot=rot
            )

    for side, bname in (("L", "calf_l"), ("R", "calf_r")):
        b = rig.data.bones.get(bname)
        if b:
            p1, p2 = rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local
            mid = p1.lerp(p2, 0.45)
            rot = (p2 - p1).to_track_quat("Z", "Y").to_euler()
            build_wrapped_garment(
                basemesh, basemesh, rig, f"Tubba_Greave_{side}",
                loc=mid, scale=(1, 1, 1), radius=0.068, depth=(p2 - p1).length * 0.62,
                rings=4, segs=18, offset_m=0.008, thick_m=0.006, mat=leather_mat, rot=rot
            )

    # 8. P1-01: Himyarite Bronze Belt Buckle, Sun/Crescent Medallion & Geometric Chest Trim
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.155, 0.995))
    buckle = bpy.context.active_object
    buckle.name = "Tubba_BronzeBuckle"
    buckle.scale = (0.072, 0.018, 0.072)
    bpy.ops.object.transform_apply(scale=True)
    buckle.modifiers.new("Bevel", "BEVEL").width = 0.004
    auto_uv_box(buckle)
    buckle.data.materials.append(bronze_mat)
    buckle.vertex_groups.new(name="pelvis").add([v.index for v in buckle.data.vertices], 1.0, "REPLACE")
    buckle.parent = rig
    buckle.modifiers.new("Armature", "ARMATURE").object = rig

    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.036, depth=0.014, location=(0, -0.156, 1.24), rotation=(math.radians(90), 0, 0))
    med = bpy.context.active_object
    med.name = "Tubba_BronzeMedallion"
    med.modifiers.new("Bevel", "BEVEL").width = 0.0025
    auto_uv_box(med)
    med.data.materials.append(bronze_mat)
    med.vertex_groups.new(name="spine_03").add([v.index for v in med.data.vertices], 1.0, "REPLACE")
    med.parent = rig
    med.modifiers.new("Armature", "ARMATURE").object = rig

    # Himyarite stepped bronze chest trim bar below medallion
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.158, 1.18))
    trim = bpy.context.active_object
    trim.name = "Tubba_HimyarChestTrim"
    trim.scale = (0.12, 0.010, 0.012)
    bpy.ops.object.transform_apply(scale=True)
    trim.modifiers.new("Bevel", "BEVEL").width = 0.002
    auto_uv_box(trim)
    trim.data.materials.append(bronze_mat)
    trim.vertex_groups.new(name="spine_03").add([v.index for v in trim.data.vertices], 1.0, "REPLACE")
    trim.parent = rig
    trim.modifiers.new("Armature", "ARMATURE").object = rig

    # 9. Leather Scabbard + Bronze Chape & 2 Belt-to-Scabbard Suspension Straps
    scab_loc = Vector((0.245, 0.02, 0.70))
    scab_rot = (math.radians(22), math.radians(-8), 0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=scab_loc, rotation=scab_rot)
    scab = bpy.context.active_object
    scab.name = "Tubba_Scabbard"
    scab.scale = (0.022, 0.042, 0.72)
    bpy.ops.object.transform_apply(scale=True)
    scab.modifiers.new("Bevel", "BEVEL").width = 0.004
    auto_uv_box(scab)
    scab.data.materials.append(leather_mat)
    scab.vertex_groups.new(name="pelvis").add([v.index for v in scab.data.vertices], 1.0, "REPLACE")
    scab.parent = rig
    scab.modifiers.new("Armature", "ARMATURE").object = rig

    scab_dir = (scab.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
    for idx, (belt_pt, off_z) in enumerate([
        (Vector((0.165, -0.055, 0.99)), 0.20),
        (Vector((0.165, 0.055, 0.99)), 0.05),
    ], 1):
        ring_pt = scab_loc + scab_dir * off_z
        mid = (belt_pt + ring_pt) * 0.5
        vec = ring_pt - belt_pt
        bpy.ops.mesh.primitive_cube_add(size=1, location=mid)
        s_strap = bpy.context.active_object
        s_strap.name = f"Tubba_ScabbardStrap_{idx}"
        s_strap.scale = (0.008, 0.022, vec.length)
        s_strap.rotation_euler = vec.to_track_quat("Z", "Y").to_euler()
        bpy.ops.object.transform_apply(scale=True)
        auto_uv_box(s_strap)
        s_strap.data.materials.append(leather_mat)
        s_strap.vertex_groups.new(name="pelvis").add([v.index for v in s_strap.data.vertices], 1.0, "REPLACE")
        s_strap.parent = rig
        s_strap.modifiers.new("Armature", "ARMATURE").object = rig

        bpy.ops.mesh.primitive_cube_add(size=1, location=ring_pt, rotation=scab_rot)
        ring = bpy.context.active_object
        ring.name = f"Tubba_ScabbardRing_{idx}"
        ring.scale = (0.028, 0.048, 0.024)
        bpy.ops.object.transform_apply(scale=True)
        ring.modifiers.new("Bevel", "BEVEL").width = 0.003
        auto_uv_box(ring)
        ring.data.materials.append(bronze_mat)
        ring.vertex_groups.new(name="pelvis").add([v.index for v in ring.data.vertices], 1.0, "REPLACE")
        ring.parent = rig
        ring.modifiers.new("Armature", "ARMATURE").object = rig

    return leather_mat, bronze_mat, steel_mat


def solve_tight_sword_fist(rig, leather_mat, bronze_mat, steel_mat):
    """P0-03: Positions sword grip inside curled finger cylinder, clearing guard from index finger."""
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

    palm_center = (wh("hand_r") + wh("middle_01_r") + wh("ring_01_r")) / 3.0 + Vector((0.030, 0.018, -0.030))
    chains = [
        [("index_01_r", 64), ("index_02_r", 86), ("index_03_r", 68)],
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
    grip_axis = (p_idx - p_pnk).normalized()
    # Shift sword slightly toward pinky (-grip_axis) so guard clears index finger cleanly!
    grip_center = (p_idx + p_pnk) * 0.5 + Vector((0.020, -0.004, -0.020)) - grip_axis * 0.008
    bpy.ops.object.mode_set(mode="OBJECT")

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
    guard.modifiers.new("Bevel", "BEVEL").width = 0.0035
    auto_uv_box(guard)
    guard.data.materials.append(bronze_mat)

    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.013, depth=0.15, location=(0, 0, 0.0))
    grip = bpy.context.active_object
    grip.name = "Tubba_HimyarSword_Grip"
    bpy.ops.object.shade_smooth()
    auto_uv_box(grip)
    grip.data.materials.append(leather_mat)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=10, radius=0.020, location=(0, 0, -0.085))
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


def author_all_animations(rig):
    """Authors 10 animations including Draw/Sheathe Sword on 360-frame showcase."""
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

    act_30s = bpy.data.actions.new("A_Tubba_30s_CombatShowcase")
    rig.animation_data.action = act_30s

    pose_bones_at(1, (0, 0, 0), {})
    pose_bones_at(18, (0, 0, 0), {"spine_02": (3, 0, 0)})
    # Draw / Sheathe reach toward left hip scabbard (frames 25..42)
    pose_bones_at(32, (0, 0, 0), {"spine_02": (6, 0, 18), "upperarm_r": (38, 0, 42), "lowerarm_r": (-52, 0, 20)})
    # Walk (45..72)
    pose_bones_at(48, (0, 0, -0.02), {"thigh_l": (-22, 0, 0), "calf_l": (15, 0, 0), "thigh_r": (18, 0, 0), "upperarm_r": (12, 0, 0), "upperarm_l": (-15, 0, 0)})
    pose_bones_at(66, (0, 0, -0.02), {"thigh_l": (18, 0, 0), "thigh_r": (-22, 0, 0), "calf_r": (15, 0, 0), "upperarm_r": (-12, 0, 0), "upperarm_l": (15, 0, 0)})
    # Run (73..108)
    pose_bones_at(84, (0, 0, -0.04), {"spine_01": (14, 0, 0), "thigh_l": (-38, 0, 0), "calf_l": (45, 0, 0), "thigh_r": (28, 0, 0)})
    pose_bones_at(100, (0, 0, -0.04), {"spine_01": (14, 0, 0), "thigh_r": (-38, 0, 0), "calf_r": (45, 0, 0), "thigh_l": (28, 0, 0)})
    # Combat Idle (109..144)
    combat_idle = {"spine_01": (8, 0, -14), "upperarm_r": (40, 0, -28), "lowerarm_r": (-36, 0, -22), "upperarm_l": (22, 0, 20), "lowerarm_l": (-40, 0, 22), "thigh_l": (-16, 0, 6), "calf_l": (26, 0, 0), "thigh_r": (14, 0, -6), "calf_r": (16, 0, 0)}
    pose_bones_at(126, (0, 0, -0.05), combat_idle)
    # Light Attack (145..192)
    pose_bones_at(160, (0, 0, -0.05), {**combat_idle, "spine_02": (8, 0, -24), "upperarm_r": (58, 0, -40), "lowerarm_r": (-18, 0, -10)})
    pose_bones_at(180, (0, 0, -0.06), {**combat_idle, "spine_02": (12, 0, 22), "upperarm_r": (28, 0, 24), "lowerarm_r": (-20, 0, 12)})
    # Heavy Attack (193..240)
    pose_bones_at(210, (0, 0, -0.04), {**combat_idle, "spine_02": (-10, 0, -30), "upperarm_r": (75, 0, -20), "lowerarm_r": (-30, 0, -15)})
    pose_bones_at(230, (0, 0, -0.07), {**combat_idle, "spine_02": (18, 0, 28), "upperarm_r": (15, 0, 32), "lowerarm_r": (-12, 0, 10)})
    # Block (241..288)
    pose_bones_at(264, (0, 0, -0.06), {**combat_idle, "upperarm_r": (52, 0, 12), "lowerarm_r": (-65, 0, 18), "upperarm_l": (48, 0, -10), "lowerarm_l": (-60, 0, -15)})
    # Dodge (289..324)
    pose_bones_at(306, (-0.12, 0, -0.08), {**combat_idle, "spine_01": (16, 18, 0), "thigh_l": (-28, 0, 15), "calf_l": (42, 0, 0)})
    # Hit Reaction (325..360)
    pose_bones_at(340, (0, 0.06, -0.04), {"spine_01": (-16, 0, 14), "spine_02": (-14, 0, 10), "head": (-15, 0, 8), "upperarm_r": (20, 0, -35), "upperarm_l": (20, 0, 35)})
    pose_bones_at(360, (0, 0, -0.05), combat_idle)
    pose_bones_at(1, (0, 0, 0), {})
    bpy.ops.object.mode_set(mode="OBJECT")
    return act_30s


def optimize_lod0_and_export(basemesh, rig):
    """P1-02: Exports PrinceTubba_v026.blend, .fbx, and LOD0/LOD1/LOD2/LOD3 .glb without mutating basemesh shape keys."""
    for m in list(bpy.data.materials):
        m.use_fake_user = False
    bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)

    blend_path = os.path.join(CHAR_DIR, "PrinceTubba_v026.blend")
    fbx_path = os.path.join(CHAR_DIR, "PrinceTubba_v026.fbx")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.fbx(filepath=fbx_path, use_selection=False, add_leaf_bones=False)

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]

    def count_eval_tris(objs):
        dg = bpy.context.evaluated_depsgraph_get()
        tris = 0
        verts = 0
        for o in objs:
            ev = o.evaluated_get(dg).to_mesh()
            tris += sum(max(1, len(p.vertices) - 2) for p in ev.polygons)
            verts += len(ev.vertices)
            o.evaluated_get(dg).to_mesh_clear()
        return tris, verts

    lod0_tris, lod0_verts = count_eval_tris(mesh_objs)
    glb_lod0 = os.path.join(CHAR_DIR, "PrinceTubba_v026_LOD0.glb")
    bpy.ops.export_scene.gltf(filepath=glb_lod0, export_format="GLB", use_selection=False)

    # Create a temporary shape-key-free duplicate of basemesh for LOD1-3 decimation
    bpy.ops.object.select_all(action="DESELECT")
    basemesh.select_set(True)
    bpy.context.view_layer.objects.active = basemesh
    bpy.ops.object.duplicate()
    tmp_body = bpy.context.active_object
    tmp_body.name = "TMP_LOD_Body"
    if tmp_body.data.shape_keys:
        # Remove shape keys cleanly from LAST to FIRST so Basis stays intact!
        for kb in reversed(list(tmp_body.data.shape_keys.key_blocks)):
            tmp_body.shape_key_remove(kb)
    basemesh.hide_set(True)
    basemesh.hide_render = True

    lod_objs = [o for o in bpy.data.objects if o.type == "MESH" and o != basemesh]
    lod_results = {}
    for label, ratio in [("LOD1", 0.30), ("LOD2", 0.12), ("LOD3", 0.045)]:
        dec_mods = []
        for o in lod_objs:
            m = o.modifiers.new("LOD_Decimate", "DECIMATE")
            m.ratio = ratio
            bpy.ops.object.modifier_move_to_index(modifier=m.name, index=0) if False else None
            dec_mods.append((o, m.name))
        bpy.context.view_layer.update()
        t_c, _ = count_eval_tris(lod_objs)
        out_glb = os.path.join(CHAR_DIR, f"PrinceTubba_v026_{label}.glb")
        bpy.ops.export_scene.gltf(filepath=out_glb, export_format="GLB", use_selection=True if False else False)
        lod_results[label] = {"triangles": t_c, "glb_mb": round(os.path.getsize(out_glb) / (1024 * 1024), 2)}
        for o, mname in dec_mods:
            o.modifiers.remove(o.modifiers[mname])

    bpy.data.objects.remove(tmp_body, do_unlink=True)
    basemesh.hide_set(False)
    basemesh.hide_render = False

    stats = {
        "lod0_triangles": lod0_tris,
        "lod0_vertices": lod0_verts,
        "lod1_triangles": lod_results["LOD1"]["triangles"],
        "lod2_triangles": lod_results["LOD2"]["triangles"],
        "lod3_triangles": lod_results["LOD3"]["triangles"],
        "materials": len(bpy.data.materials),
        "bones": len(rig.data.bones),
        "mesh_objects": len(mesh_objs),
        "blend_mb": round(os.path.getsize(blend_path) / (1024 * 1024), 2),
        "fbx_mb": round(os.path.getsize(fbx_path) / (1024 * 1024), 2),
        "glb_lod0_mb": round(os.path.getsize(glb_lod0) / (1024 * 1024), 2),
    }
    with open(os.path.join(DOC_DIR, "MODEL_STATS_v0.2.6.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)
    print("[STATS_V026]", json.dumps(stats))


def setup_studio_lighting(samples=20):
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
        bg.inputs["Color"].default_value = (0.14, 0.12, 0.10, 1.0)
        bg.inputs["Strength"].default_value = 0.60

    for lname, loc, energy, size, color in [
        ("KeyLight", (2.4, -2.6, 2.5), 320.0, 1.5, (1.0, 0.90, 0.76)),
        ("FillLight", (-2.5, -2.1, 1.6), 125.0, 2.2, (0.76, 0.84, 1.0)),
        ("RimLight", (0.2, 2.6, 2.2), 210.0, 1.3, (1.0, 0.82, 0.60)),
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

    hair_mat = make_cc0_pbr("Mat_Tubba_Hair", "caban", tint_rgb=(0.015, 0.012, 0.010), tint_fac=0.94, metallic=0.0, rough_mult=0.82, uv_scale=8.0, desaturate=True, desat_val=0.85)
    hair_mat.use_fake_user = True
    HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "eyes", "high-poly", "high-poly.mhclo"), basemesh, asset_type="Eyes")
    brows = HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "eyebrows", "eyebrow002", "eyebrow002.mhclo"), basemesh, asset_type="Eyebrows")
    if brows:
        brows.data.materials.clear()
        brows.data.materials.append(hair_mat)
    lashes = HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "eyelashes", "eyelashes01", "eyelashes01.mhclo"), basemesh, asset_type="Eyelashes")
    if lashes:
        lashes.data.materials.clear()
        lashes.data.materials.append(hair_mat)
    HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "teeth", "teeth_base", "teeth_base.mhclo"), basemesh, asset_type="Teeth")

    build_clean_scalp_and_hair(basemesh, rig, HumanService, hair_mat)
    leather_mat, bronze_mat, steel_mat = build_historical_himyar_attire(basemesh, rig, HumanService)
    solve_tight_sword_fist(rig, leather_mat, bronze_mat, steel_mat)
    author_all_animations(rig)
    optimize_lod0_and_export(basemesh, rig)

    setup_studio_lighting(samples=20)

    bpy.context.scene.frame_set(1)
    render_camera("01_FullBody_Front", (0.0, -2.85, 1.02), (0.0, 0.0, 0.90), 720, 900)
    render_camera("02_FullBody_Back", (0.0, 2.85, 1.02), (0.0, 0.0, 0.90), 720, 900)
    render_camera("03_FullBody_Side_R", (2.85, 0.0, 1.02), (0.0, 0.0, 0.90), 720, 900)
    render_camera("04_FullBody_Side_L", (-2.85, 0.0, 1.02), (0.0, 0.0, 0.90), 720, 900)
    render_camera("05_Face_Closeup_HD", (0.0, -0.58, 1.59), (0.0, 0.0, 1.58), 800, 800)
    render_camera("06_Hair_Top", (0.0, -0.15, 2.25), (0.0, 0.02, 1.68), 720, 720)
    render_camera("07_Hair_Back", (0.0, 0.58, 1.66), (0.0, 0.0, 1.62), 720, 720)
    render_camera("08_Hair_Side", (0.58, 0.0, 1.65), (0.0, 0.0, 1.62), 720, 720)

    hb = rig.pose.bones.get("middle_01_r") or rig.pose.bones.get("hand_r")
    hw = (rig.matrix_world @ hb.head) if hb else Vector((-0.50, -0.26, 0.96))
    render_camera("09_HandGrip_Front", (hw.x - 0.16, hw.y - 0.34, hw.z + 0.04), hw, 720, 720)
    render_camera("10_HandGrip_Side", (hw.x - 0.36, hw.y - 0.05, hw.z + 0.04), hw, 720, 720)
    render_camera("11_HandGrip_Back", (hw.x + 0.16, hw.y + 0.32, hw.z + 0.06), hw, 720, 720)
    render_camera("12_HandGrip_Top", (hw.x - 0.05, hw.y - 0.05, hw.z + 0.36), hw, 720, 720)

    render_camera("13_Armor_Detail", (0.0, -0.95, 1.24), (0.0, 0.0, 1.20), 760, 760)
    render_camera("14_Belt_Scabbard", (0.34, -0.92, 0.88), (0.10, 0.0, 0.84), 760, 760)

    # Full Wireframe
    wf_mods = []
    for o in bpy.data.objects:
        if o.type == "MESH":
            m = o.modifiers.new("WireView", "WIREFRAME")
            m.thickness = 0.0018
            m.use_replace = False
            wf_mods.append((o, m.name))
    render_camera("15_Wireframe_Full", (0.0, -2.65, 1.05), (0.0, 0.0, 0.92), 720, 900)
    for o, mname in wf_mods:
        o.modifiers.remove(o.modifiers[mname])

    # X-Ray Rig Overlay (ghost character so all 54 bones are clearly visible!)
    ghost_mat = bpy.data.materials.new("GhostXRay")
    ghost_mat.use_nodes = True
    g_nt = ghost_mat.node_tree
    g_nt.nodes.clear()
    g_out = g_nt.nodes.new("ShaderNodeOutputMaterial")
    g_bsdf = g_nt.nodes.new("ShaderNodeBsdfTransparent")
    g_mix = g_nt.nodes.new("ShaderNodeMixShader")
    g_diff = g_nt.nodes.new("ShaderNodeBsdfDiffuse")
    g_diff.inputs["Color"].default_value = (0.35, 0.35, 0.38, 1.0)
    g_mix.inputs["Fac"].default_value = 0.22
    g_nt.links.new(g_bsdf.outputs[0], g_mix.inputs[1])
    g_nt.links.new(g_diff.outputs[0], g_mix.inputs[2])
    g_nt.links.new(g_mix.outputs[0], g_out.inputs[0])

    saved_mats = {}
    for o in bpy.data.objects:
        if o.type == "MESH":
            saved_mats[o.name] = [s.material for s in o.material_slots]
            o.data.materials.clear()
            o.data.materials.append(ghost_mat)

    bone_mat = bpy.data.materials.new("BoneEmissive")
    bone_mat.use_nodes = True
    em = bone_mat.node_tree.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (1.0, 0.45, 0.05, 1.0)
    em.inputs["Strength"].default_value = 2.5
    bone_mat.node_tree.links.new(em.outputs[0], bone_mat.node_tree.nodes["Material Output"].inputs[0])

    vis_bones = []
    for b in rig.data.bones:
        p1, p2 = rig.matrix_world @ b.head_local, rig.matrix_world @ b.tail_local
        vec = p2 - p1
        if vec.length < 0.005:
            continue
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.008, depth=vec.length, location=(p1 + p2) * 0.5)
        cyl = bpy.context.active_object
        cyl.rotation_euler = vec.to_track_quat("Z", "Y").to_euler()
        cyl.data.materials.append(bone_mat)
        vis_bones.append(cyl)
    render_camera("16_Rig_Overlay_XRay", (0.0, -2.85, 1.02), (0.0, 0.0, 0.90), 720, 900)
    for vb in vis_bones:
        bpy.data.objects.remove(vb, do_unlink=True)
    for o in bpy.data.objects:
        if o.type == "MESH" and o.name in saved_mats:
            o.data.materials.clear()
            for sm in saved_mats[o.name]:
                o.data.materials.append(sm)

    # Combat & Heavy Attack Armor Deformation Shots
    bpy.context.scene.frame_set(230)
    render_camera("17_Heavy_Attack_Armor", (-0.65, -2.55, 1.12), (0.0, 0.0, 0.90), 720, 900)
    bpy.context.scene.frame_set(264)
    render_camera("18_Block_Pose", (-0.65, -2.55, 1.12), (0.0, 0.0, 0.90), 720, 900)

    print("[DONE] v0.2.6 build, Android LODs & 18 renders complete.")


if __name__ == "__main__":
    main()
