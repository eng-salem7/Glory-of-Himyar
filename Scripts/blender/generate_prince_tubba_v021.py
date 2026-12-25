"""
Glory of Himyar (مجد حِمير) — v0.2.1 Character Production Pipeline
Uses Blender 4.2.23 LTS + MPFB2 v2.0.18 + MakeHuman System Assets (CC0)
to generate Prince Tubba (18-year-old athletic Yemeni Arab male),
rigged with the UE-compatible 'game_engine' skeleton (with 5 fingers/hand),
dressed in historical Yemeni royal tunic, leather belt, scabbard, and beveled sword,
exported to BLEND / FBX / GLB, and rendered from 7 inspection angles via Cycles CPU + OIDN.
"""
import os
import math
import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS_PACK = "/home/antigravity/tools/mpfb_assets"
CHAR_DIR = os.path.join(ROOT, "Assets", "Characters", "PrinceTubba")
PREV_DIR = os.path.join(ROOT, "Assets", "Previews", "v021")
os.makedirs(CHAR_DIR, exist_ok=True)
os.makedirs(PREV_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def enable_mpfb():
    bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    from bl_ext.user_default.mpfb.services.rigservice import RigService
    from bl_ext.user_default.mpfb.services.materialservice import MaterialService
    return HumanService, RigService, MaterialService


def make_pbr_mat(name, color, metallic=0.0, roughness=0.5, normal_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def tint_material_dark(obj, target_rgb=(0.03, 0.025, 0.022)):
    for slot in obj.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                # Darken hair/eyebrows/eyelashes to natural black-brown
                inp = node.inputs.get("Base Color")
                if inp and not inp.is_linked:
                    inp.default_value = (*target_rgb, 1.0)
                elif inp and inp.is_linked:
                    # Insert RGB multiply to darken texture cleanly
                    link = inp.links[0]
                    from_sock = link.from_socket
                    mat.node_tree.links.remove(link)
                    mix = mat.node_tree.nodes.new("ShaderNodeMix")
                    mix.data_type = "RGBA"
                    mix.blend_type = "MULTIPLY"
                    mix.inputs["Factor"].default_value = 0.88
                    mix.inputs[7].default_value = (*target_rgb, 1.0)
                    mat.node_tree.links.new(from_sock, mix.inputs[6])
                    mat.node_tree.links.new(mix.outputs[2], inp)


def warm_yemeni_skin(basemesh):
    for slot in basemesh.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        for node in mat.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                inp = node.inputs.get("Base Color")
                if inp and inp.is_linked:
                    link = inp.links[0]
                    from_sock = link.from_socket
                    mat.node_tree.links.remove(link)
                    mix = mat.node_tree.nodes.new("ShaderNodeMix")
                    mix.data_type = "RGBA"
                    mix.blend_type = "MULTIPLY"
                    mix.inputs["Factor"].default_value = 0.35
                    # Warm Yemeni olive-bronze skin tint
                    mix.inputs[7].default_value = (0.72, 0.52, 0.36, 1.0)
                    mat.node_tree.links.new(from_sock, mix.inputs[6])
                    mat.node_tree.links.new(mix.outputs[2], inp)


def build_fitted_yemeni_attire(basemesh, rig, HumanService):
    """Loads CC0 rigged garments fitted vertex-for-vertex to the MPFB2 body (zero clipping),
    tints them to historical Himyar crimson & dark leather, and adds leather belt,
    gold buckle, scabbard, and beveled royal sword in the right hand."""
    # 1. Load CC0 rigged tunic/trousers & leather boots
    suit = HumanService.add_mhclo_asset(
        os.path.join(ASSETS_PACK, "clothes", "male_worksuit01", "male_worksuit01.mhclo"),
        basemesh,
        asset_type="Clothes",
    )
    if suit:
        suit.name = "Tubba_RoyalAttire"
        tint_material_dark(suit, (0.45, 0.14, 0.11))

    boots = HumanService.add_mhclo_asset(
        os.path.join(ASSETS_PACK, "clothes", "shoes03", "shoes03.mhclo"),
        basemesh,
        asset_type="Clothes",
    )
    if boots:
        boots.name = "Tubba_LeatherBoots"
        tint_material_dark(boots, (0.18, 0.10, 0.05))

    leather_mat = make_pbr_mat("Mat_Himyar_Leather", (0.16, 0.08, 0.04), metallic=0.0, roughness=0.58)
    gold_mat = make_pbr_mat("Mat_Himyar_BronzeGold", (0.78, 0.58, 0.22), metallic=0.90, roughness=0.28)
    steel_mat = make_pbr_mat("Mat_Himyar_DamascusSteel", (0.75, 0.77, 0.81), metallic=0.96, roughness=0.20)

    # 2. Leather Belt + Gold Buckle
    bpy.ops.mesh.primitive_torus_add(major_radius=0.175, minor_radius=0.022, major_segments=36, minor_segments=12, location=(0, 0.01, 0.99))
    belt = bpy.context.active_object
    belt.name = "Tubba_LeatherBelt"
    belt.scale = (1.06, 0.84, 1.35)
    bpy.ops.object.transform_apply(scale=True)
    bpy.ops.object.shade_smooth()
    belt.data.materials.append(leather_mat)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.145, 0.99))
    buckle = bpy.context.active_object
    buckle.name = "Tubba_GoldBuckle"
    buckle.scale = (0.070, 0.020, 0.055)
    bev = buckle.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.004
    bev.segments = 2
    buckle.data.materials.append(gold_mat)

    # 3. Scabbard on left hip
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.20, 0.04, 0.72), rotation=(math.radians(22), math.radians(-8), 0))
    scab = bpy.context.active_object
    scab.name = "Tubba_Scabbard"
    scab.scale = (0.026, 0.045, 0.72)
    bev_s = scab.modifiers.new("Bevel", "BEVEL")
    bev_s.width = 0.005
    bev_s.segments = 2
    scab.data.materials.append(leather_mat)

    # 4. Curl right hand fingers into a natural sword grip
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    for bname in rig.pose.bones.keys():
        if bname.endswith("_r") and any(f in bname for f in ("index_", "middle_", "ring_", "pinky_")):
            pb = rig.pose.bones[bname]
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (math.radians(42), 0, 0)
        elif bname.startswith("thumb_") and bname.endswith("_r"):
            pb = rig.pose.bones[bname]
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (math.radians(20), 0, math.radians(-28))
    bpy.ops.object.mode_set(mode="OBJECT")

    # 5. Beveled Royal Himyar Sword positioned cleanly in right palm
    hand_bone = rig.pose.bones.get("middle_01_r") or rig.pose.bones.get("hand_r")
    if hand_bone:
        hand_world = rig.matrix_world @ hand_bone.head
    else:
        hand_world = Vector((-0.68, -0.02, 0.88))

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.46))
    blade = bpy.context.active_object
    blade.name = "Tubba_RoyalSword_Blade"
    blade.scale = (0.030, 0.006, 0.76)
    b_mod = blade.modifiers.new("Bevel", "BEVEL")
    b_mod.width = 0.0025
    b_mod.segments = 2
    blade.data.materials.append(steel_mat)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.08))
    guard = bpy.context.active_object
    guard.name = "Tubba_RoyalSword_Guard"
    guard.scale = (0.14, 0.020, 0.020)
    g_mod = guard.modifiers.new("Bevel", "BEVEL")
    g_mod.width = 0.003
    guard.data.materials.append(gold_mat)

    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.013, depth=0.14, location=(0, 0, 0.0))
    grip = bpy.context.active_object
    grip.name = "Tubba_RoyalSword_Grip"
    grip.data.materials.append(leather_mat)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.020, location=(0, 0, -0.08))
    pommel = bpy.context.active_object
    pommel.name = "Tubba_RoyalSword_Pommel"
    pommel.data.materials.append(gold_mat)

    sword_parts = [blade, guard, grip, pommel]
    for sp in sword_parts:
        bpy.context.view_layer.objects.active = sp
        bpy.ops.object.transform_apply(scale=True)

    sword_root = bpy.data.objects.new("Tubba_RoyalSword_Root", None)
    bpy.context.collection.objects.link(sword_root)
    sword_root.location = hand_world + Vector((0.01, -0.02, -0.01))
    sword_root.rotation_euler = (math.radians(82), math.radians(15), math.radians(-12))
    for sp in sword_parts:
        sp.parent = sword_root

    for obj in (belt, buckle, scab):
        obj.parent = rig

    return sword_root


def setup_studio_lighting():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.resolution_x = 800
    scene.render.resolution_y = 900
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("TubbaInspectionWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.14, 0.12, 0.11, 1.0)
        bg.inputs["Strength"].default_value = 0.6

    # Key light (warm sunrise)
    bpy.ops.object.light_add(type="AREA", location=(2.2, -2.5, 2.4))
    key = bpy.context.active_object
    key.data.energy = 280.0
    key.data.size = 1.6
    key.data.color = (1.0, 0.88, 0.74)
    key.rotation_euler = (Vector((0, 0, 1.2)) - key.location).to_track_quat("-Z", "Y").to_euler()

    # Fill light (cool sky)
    bpy.ops.object.light_add(type="AREA", location=(-2.4, -2.0, 1.6))
    fill = bpy.context.active_object
    fill.data.energy = 110.0
    fill.data.size = 2.0
    fill.data.color = (0.72, 0.82, 1.0)
    fill.rotation_euler = (Vector((0, 0, 1.1)) - fill.location).to_track_quat("-Z", "Y").to_euler()

    # Rim light
    bpy.ops.object.light_add(type="AREA", location=(0.0, 2.4, 2.2))
    rim = bpy.context.active_object
    rim.data.energy = 180.0
    rim.data.size = 1.4
    rim.data.color = (1.0, 0.82, 0.62)
    rim.rotation_euler = (Vector((0, 0, 1.3)) - rim.location).to_track_quat("-Z", "Y").to_euler()


def render_camera(name, cam_loc, target_loc, res_x=800, res_y=900):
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
    HumanService, RigService, MaterialService = enable_mpfb()

    # 18-year-old athletic Yemeni Arab male macro parameters
    macro = {
        "gender": 1.0,
        "age": 0.36,
        "muscle": 0.78,
        "weight": 0.42,
        "proportions": 0.72,
        "height": 0.56,
        "cupsize": 0.0,
        "firmness": 0.85,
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

    # Add UE-compatible game_engine rig (Root, Pelvis, Spine, 5 fingers/hand, toes)
    rig = HumanService.add_builtin_rig(basemesh, "game_engine", import_weights=True)
    rig.name = "SK_PrinceTubba_Rig"
    print(f"[RIG] Bones count: {len(rig.data.bones)}")

    # Apply realistic PBR SSS skin + warm Yemeni olive-bronze tone
    skin_mhmat = os.path.join(ASSETS_PACK, "skins", "young_caucasian_male2", "young_caucasian_male2.mhmat")
    HumanService.set_character_skin(skin_mhmat, basemesh, skin_type="ENHANCED_SSS")
    warm_yemeni_skin(basemesh)

    # Add realistic Eyes (keep MPFB2 native cornea transparency + iris shader), Eyebrows, Eyelashes, Hair, Teeth
    HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "eyes", "high-poly", "high-poly.mhclo"), basemesh, asset_type="Eyes")

    brows = HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "eyebrows", "eyebrow002", "eyebrow002.mhclo"), basemesh, asset_type="Eyebrows")
    if brows:
        tint_material_dark(brows, (0.02, 0.015, 0.012))

    lashes = HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "eyelashes", "eyelashes01", "eyelashes01.mhclo"), basemesh, asset_type="Eyelashes")
    if lashes:
        tint_material_dark(lashes, (0.02, 0.015, 0.012))

    hair = HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "hair", "short04", "short04.mhclo"), basemesh, asset_type="Hair")
    if hair:
        tint_material_dark(hair, (0.025, 0.02, 0.018))

    HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "teeth", "teeth_base", "teeth_base.mhclo"), basemesh, asset_type="Teeth")

    # Add historical Yemeni royal attire, leather belt, scabbard, and sword
    build_fitted_yemeni_attire(basemesh, rig, HumanService)

    # Save BLEND & Export FBX + GLB
    blend_path = os.path.join(CHAR_DIR, "PrinceTubba.blend")
    fbx_path = os.path.join(CHAR_DIR, "PrinceTubba.fbx")
    glb_path = os.path.join(CHAR_DIR, "PrinceTubba.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.fbx(filepath=fbx_path, use_selection=False, add_leaf_bones=False)
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB", use_selection=False)
    print(f"[EXPORT] Saved BLEND={blend_path}, FBX={fbx_path}, GLB={glb_path}")

    # Setup lighting & render all 7 required views
    setup_studio_lighting()

    # 1. Face Front
    render_camera("tubba_face_front", (0.0, -0.62, 1.59), (0.0, 0.0, 1.58), 800, 800)
    # 2. Face Side
    render_camera("tubba_face_side", (0.62, -0.05, 1.59), (0.0, 0.0, 1.58), 800, 800)
    # 3. Full Body Front
    render_camera("tubba_full_body", (0.0, -2.85, 1.05), (0.0, 0.0, 0.90), 800, 1000)
    # 4. Hand & Sword Grip
    hand_b = rig.pose.bones.get("middle_01_r") or rig.pose.bones.get("hand_r")
    hw = (rig.matrix_world @ hand_b.head) if hand_b else Vector((-0.68, -0.02, 0.88))
    render_camera("tubba_hand_sword", (hw.x - 0.35, hw.y - 0.55, hw.z + 0.10), (hw.x, hw.y - 0.05, hw.z), 800, 800)
    # 5. Back View
    render_camera("tubba_back", (0.0, 2.85, 1.05), (0.0, 0.0, 0.90), 800, 1000)

    # 6. Wireframe render
    wf_mod = basemesh.modifiers.new("WireView", "WIREFRAME")
    wf_mod.thickness = 0.0022
    wf_mod.use_replace = False
    render_camera("tubba_wireframe", (0.0, -2.65, 1.08), (0.0, 0.0, 0.95), 800, 1000)
    basemesh.modifiers.remove(wf_mod)

    # 7. Skeleton visibility render (hide ALL character/cloth meshes cleanly)
    for o in bpy.data.objects:
        if o.type == "MESH":
            o.hide_render = True
    bone_mat = make_pbr_mat("BoneHighlight", (0.95, 0.65, 0.15), metallic=0.2, roughness=0.35)
    for b in rig.data.bones:
        p1 = rig.matrix_world @ b.head_local
        p2 = rig.matrix_world @ b.tail_local
        vec = p2 - p1
        length = vec.length
        if length < 0.005:
            continue
        mid = (p1 + p2) * 0.5
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.011, depth=length, location=mid)
        cyl = bpy.context.active_object
        cyl.name = f"VisBone_{b.name}"
        cyl.rotation_euler = vec.to_track_quat("Z", "Y").to_euler()
        cyl.data.materials.append(bone_mat)
    render_camera("tubba_skeleton", (0.0, -2.85, 1.05), (0.0, 0.0, 0.90), 800, 1000)

    print("[DONE] All 7 inspection renders and BLEND/FBX/GLB exports completed.")


if __name__ == "__main__":
    main()
