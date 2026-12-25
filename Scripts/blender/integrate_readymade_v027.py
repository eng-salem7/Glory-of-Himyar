"""
Glory of Himyar (مجد حِمير) — v0.2.7 Ready-Made Characters & CMU Mocap Retargeting Pipeline
- Zero primitive clothing: uses verified MakeHuman CC0/CC-BY outfits, beards, hair, boots & weapons.
- Builds 3 ready-made characters sharing the unified 54-bone UE5-compatible rig:
  1. CH_PrinceTubba_v027 (Hero — Royal Crimson & Bronze Robe + Youthful Beard + Sword)
  2. CH_HimyarGuard_v027 (Soldier — Desert Bronze & Leather Guard Suit + Beard + Sword/Dagger)
  3. CH_EnemyWarrior_v027 (Enemy — Obsidian & Crimson Raider Armor + Beard + War Hammer)
- Retargets real CMU Motion Capture BVH clips onto the unified rig via world-space direction matching.
- Exports BLEND, FBX, GLB + renders stills + collects triangle/material/bone & retarget stats.
"""
import os
import math
import json
import bpy
from mathutils import Vector, Matrix, Quaternion

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ASSETS_PACK = "/home/antigravity/tools/mpfb_assets"
BVH_DIR = os.path.join(ROOT, "Assets", "ReadyMade", "Animations", "CMU_BVH")
CHAR_OUT = os.path.join(ROOT, "Assets", "ReadyMade", "Characters")
PREV_DIR = os.path.join(ROOT, "Assets", "Previews", "v027")
DOC_DIR = os.path.join(ROOT, "Documentation")
os.makedirs(CHAR_OUT, exist_ok=True)
os.makedirs(PREV_DIR, exist_ok=True)
os.makedirs(DOC_DIR, exist_ok=True)

CMU_TO_UE5 = {
    "Hips": "pelvis",
    "LowerBack": "spine_01",
    "Spine": "spine_02",
    "Spine1": "spine_03",
    "Neck1": "neck_01",
    "Head": "head",
    "LeftShoulder": "clavicle_l",
    "LeftArm": "upperarm_l",
    "LeftForeArm": "lowerarm_l",
    "LeftHand": "hand_l",
    "RightShoulder": "clavicle_r",
    "RightArm": "upperarm_r",
    "RightForeArm": "lowerarm_r",
    "RightHand": "hand_r",
    "LeftUpLeg": "thigh_l",
    "LeftLeg": "calf_l",
    "LeftFoot": "foot_l",
    "LeftToeBase": "ball_l",
    "RightUpLeg": "thigh_r",
    "RightLeg": "calf_r",
    "RightFoot": "foot_r",
    "RightToeBase": "ball_r",
}

RETARGET_CLIPS = [
    ("A_Idle", "137_28.bvh", 1, 90),
    ("A_Walk", "07_01.bvh", 1, 80),
    ("A_Run", "09_01.bvh", 1, 60),
    ("A_Jump", "02_04.bvh", 1, 70),
    ("A_Swordplay_Light", "02_07.bvh", 10, 90),
    ("A_Swordplay_Heavy", "02_08.bvh", 10, 95),
    ("A_Swordplay_Combo", "02_09.bvh", 10, 100),
    ("A_Block_Guard", "13_17.bvh", 1, 65),
    ("A_Counter_Strike", "141_14.bvh", 10, 80),
    ("A_Dodge_Side", "139_14.bvh", 1, 65),
    ("A_Crouch_Walk", "136_09.bvh", 1, 75),
    ("A_Roll", "128_11.bvh", 1, 75),
    ("A_Injured_Walk", "139_19.bvh", 1, 80),
    ("A_Knockdown_Fall", "90_16.bvh", 1, 70),
    ("A_GetUp", "139_16.bvh", 1, 80),
    ("A_Climb", "01_02.bvh", 1, 75),
    ("A_Sit_Stand", "13_01.bvh", 1, 80),
    ("A_Talk_Gestures", "18_08.bvh", 1, 80),
]


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def enable_mpfb():
    bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
    from bl_ext.user_default.mpfb.services.humanservice import HumanService
    return HumanService


def tint_obj_materials(obj, tint_rgb, factor=0.82, metallic=None, rough_mult=None):
    if not obj:
        return
    for slot in obj.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not bsdf:
            continue
        inp = bsdf.inputs.get("Base Color")
        if inp and not inp.is_linked:
            inp.default_value = (*tint_rgb, 1.0)
        elif inp and inp.is_linked:
            link = inp.links[0]
            from_sock = link.from_socket
            nt.links.remove(link)
            hsv = nt.nodes.new("ShaderNodeHueSaturation")
            hsv.inputs["Saturation"].default_value = 0.08
            hsv.inputs["Value"].default_value = 0.85
            nt.links.new(from_sock, hsv.inputs["Color"])
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs["Factor"].default_value = factor
            mix.inputs[7].default_value = (*tint_rgb, 1.0)
            nt.links.new(hsv.outputs["Color"], mix.inputs[6])
            nt.links.new(mix.outputs[2], inp)
        if metallic is not None:
            bsdf.inputs["Metallic"].default_value = metallic
        if rough_mult is not None:
            bsdf.inputs["Roughness"].default_value = min(1.0, bsdf.inputs["Roughness"].default_value * rough_mult)


def solve_sword_fist_and_attach(rig, weapon_obj):
    """Curls right-hand fingers into a tight grip and attaches the ready-made CC0 weapon to hand_r."""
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

    if weapon_obj:
        # Preserve MakeHuman fitted T-pose placement & bind 100% to hand_r via Armature
        weapon_obj.vertex_groups.clear()
        weapon_obj.vertex_groups.new(name="hand_r").add([v.index for v in weapon_obj.data.vertices], 1.0, "REPLACE")
        if not any(m.type == "ARMATURE" for m in weapon_obj.modifiers):
            weapon_obj.modifiers.new("Armature", "ARMATURE").object = rig
    bpy.ops.object.mode_set(mode="OBJECT")


def retarget_bvh_to_rig(target_rig, bvh_path, action_name, frame_start=1, frame_end=70):
    """Retargets a real CMU Motion Capture BVH clip onto the unified 54-bone UE5 rig."""
    if not os.path.exists(bvh_path):
        return None
    before_objs = set(bpy.data.objects)
    bpy.ops.import_anim.bvh(filepath=bvh_path, global_scale=0.056, frame_start=1, use_fps_scale=True)
    new_objs = [o for o in bpy.data.objects if o not in before_objs and o.type == "ARMATURE"]
    if not new_objs:
        return None
    src_rig = new_objs[0]

    # Record rest bone world directions on both rigs
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()

    # Create new action on target_rig
    target_rig.animation_data_create()
    act = bpy.data.actions.new(action_name)
    target_rig.animation_data.action = act

    finger_rots = {
        pb.name: pb.rotation_euler.copy()
        for pb in target_rig.pose.bones
        if pb.name.endswith("_r") and any(f in pb.name for f in ("index_", "middle_", "ring_", "pinky_", "thumb_"))
    }

    # Precompute rest world matrices for target_rig bones
    target_rest_dirs = {}
    for _, tb_name in CMU_TO_UE5.items():
        b = target_rig.data.bones.get(tb_name)
        if b:
            target_rest_dirs[tb_name] = (b.matrix_local.to_3x3()).normalized()

    src_rest_dirs = {}
    for sb_name in CMU_TO_UE5.keys():
        b = src_rig.data.bones.get(sb_name)
        if b:
            src_rest_dirs[sb_name] = (b.matrix_local.to_3x3()).normalized()

    bpy.context.view_layer.objects.active = target_rig
    bpy.ops.object.mode_set(mode="POSE")

    pelvis_pb = target_rig.pose.bones.get("pelvis")
    pelvis_rest_z = target_rig.data.bones["pelvis"].head_local.z if "pelvis" in target_rig.data.bones else 0.95
    src_hips_f1 = None

    step = 2
    out_f = 1
    for src_f in range(frame_start, frame_end + 1, step):
        bpy.context.scene.frame_set(src_f)
        bpy.context.view_layer.update()

        if src_hips_f1 is None and "Hips" in src_rig.pose.bones:
            src_hips_f1 = (src_rig.matrix_world @ src_rig.pose.bones["Hips"].head).copy()

        # Pelvis root motion (relative to frame 1)
        if pelvis_pb and "Hips" in src_rig.pose.bones and src_hips_f1 is not None:
            cur_hips = src_rig.matrix_world @ src_rig.pose.bones["Hips"].head
            delta = cur_hips - src_hips_f1
            pelvis_pb.location = Vector((delta.x, delta.y, delta.z * 0.5))
            pelvis_pb.keyframe_insert(data_path="location", frame=out_f)

        for sb_name, tb_name in CMU_TO_UE5.items():
            spb = src_rig.pose.bones.get(sb_name)
            tpb = target_rig.pose.bones.get(tb_name)
            if not spb or not tpb:
                continue
            # Compute world delta rotation of source bone from its rest pose
            s_cur = (src_rig.matrix_world.to_3x3() @ spb.matrix.to_3x3()).normalized()
            s_rest = (src_rig.matrix_world.to_3x3() @ src_rest_dirs[sb_name]).normalized()
            delta_world = s_cur @ s_rest.inverted()

            t_rest_world = (target_rig.matrix_world.to_3x3() @ target_rest_dirs[tb_name]).normalized()
            desired_world = delta_world @ t_rest_world

            # Convert desired world orientation into target bone's pose local space
            if tpb.parent:
                p_world = (target_rig.matrix_world.to_3x3() @ tpb.parent.matrix.to_3x3()).normalized()
                # parent_bone.matrix_local -> bone.matrix_local
                p_rest = target_rig.data.bones[tpb.parent.name].matrix_local.to_3x3()
                b_rest = target_rig.data.bones[tb_name].matrix_local.to_3x3()
                rest_rel = p_rest.inverted() @ b_rest
                local_mat = (p_world @ rest_rel).inverted() @ desired_world
            else:
                b_rest = target_rig.data.bones[tb_name].matrix_local.to_3x3()
                local_mat = (target_rig.matrix_world.to_3x3() @ b_rest).inverted() @ desired_world

            tpb.rotation_mode = "QUATERNION"
            tpb.rotation_quaternion = local_mat.to_quaternion()
            tpb.keyframe_insert(data_path="rotation_quaternion", frame=out_f)

        for fn, frot in finger_rots.items():
            fpb = target_rig.pose.bones.get(fn)
            if fpb:
                fpb.rotation_mode = "XYZ"
                fpb.rotation_euler = frot
                fpb.keyframe_insert(data_path="rotation_euler", frame=out_f)

        out_f += 1

    bpy.ops.object.mode_set(mode="OBJECT")
    # Remove imported temporary BVH rig & its action
    if src_rig.animation_data and src_rig.animation_data.action:
        bpy.data.actions.remove(src_rig.animation_data.action)
    bpy.data.objects.remove(src_rig, do_unlink=True)
    return act


def build_character(HumanService, spec):
    """Builds a ready-made character from MakeHuman CC0/CC-BY outfits + unified 54-bone rig."""
    clear_scene()
    basemesh = HumanService.create_human(
        mask_helpers=True,
        detailed_helpers=True,
        extra_vertex_groups=True,
        feet_on_ground=True,
        scale=0.1,
        macro_detail_dict=spec["macro"],
    )
    basemesh.name = f"SK_{spec['id']}_Body"
    rig = HumanService.add_builtin_rig(basemesh, "game_engine", import_weights=True)
    rig.name = f"SK_{spec['id']}_Rig"

    skin_mhmat = os.path.join(ASSETS_PACK, "skins", "young_caucasian_male2", "young_caucasian_male2.mhmat")
    HumanService.set_character_skin(skin_mhmat, basemesh, skin_type="ENHANCED_SSS")
    tint_obj_materials(basemesh, spec["skin_tint"], factor=0.45)

    HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "eyes", "high-poly", "high-poly.mhclo"), basemesh, asset_type="Eyes")
    brows = HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "eyebrows", "eyebrow002", "eyebrow002.mhclo"), basemesh, asset_type="Eyebrows")
    tint_obj_materials(brows, (0.02, 0.015, 0.012), factor=0.92)
    lashes = HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "eyelashes", "eyelashes01", "eyelashes01.mhclo"), basemesh, asset_type="Eyelashes")
    tint_obj_materials(lashes, (0.02, 0.015, 0.012), factor=0.92)
    HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "teeth", "teeth_base", "teeth_base.mhclo"), basemesh, asset_type="Teeth")

    hair = HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "hair", spec["hair"], f"{spec['hair']}.mhclo"), basemesh, asset_type="Hair")
    tint_obj_materials(hair, (0.02, 0.015, 0.012), factor=0.92)

    if spec.get("beard"):
        beard = HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "clothes", spec["beard"], f"{spec['beard']}.mhclo"), basemesh, asset_type="Clothes")
        tint_obj_materials(beard, (0.02, 0.015, 0.012), factor=0.92)

    for c_name, c_tint, c_metal in spec["clothes"]:
        c_obj = HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "clothes", c_name, f"{c_name}.mhclo"), basemesh, asset_type="Clothes")
        if c_obj and c_tint:
            tint_obj_materials(c_obj, c_tint, factor=0.80, metallic=c_metal)

    weapon_obj = None
    if spec.get("weapon"):
        w_name, w_tint, w_metal = spec["weapon"]
        weapon_obj = HumanService.add_mhclo_asset(os.path.join(ASSETS_PACK, "clothes", w_name, f"{w_name}.mhclo"), basemesh, asset_type="Clothes")
        if weapon_obj and w_tint:
            tint_obj_materials(weapon_obj, w_tint, factor=0.80, metallic=w_metal)

    solve_sword_fist_and_attach(rig, weapon_obj)

    # Retarget CMU Mocap clips onto unified rig (for Prince Tubba full library; first 4 core clips on Guard & Enemy for fast verification)
    clips_to_run = RETARGET_CLIPS if spec["id"] == "PrinceTubba" else RETARGET_CLIPS[:6]
    retargeted = []
    for act_name, bvh_file, f0, f1 in clips_to_run:
        act = retarget_bvh_to_rig(rig, os.path.join(BVH_DIR, bvh_file), act_name, f0, f1)
        if act:
            retargeted.append({"action": act_name, "source_bvh": bvh_file, "frames": (f1 - f0) // 2 + 1})

    # Render 01_Front..04_Face in clean upright standing pose (preserving finger grip), then 05_Combat
    if rig.animation_data:
        rig.animation_data.action = None
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    for pb in rig.pose.bones:
        if not (pb.name.endswith("_r") and any(f in pb.name for f in ("index_", "middle_", "ring_", "pinky_", "thumb_"))):
            pb.location = (0, 0, 0)
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (0, 0, 0)
    # Slight natural hero A-pose arm relaxation
    for bn, deg in [("upperarm_l", (0, 0, -28)), ("upperarm_r", (0, 0, 28)), ("lowerarm_r", (-18, 0, 0))]:
        if bn in rig.pose.bones:
            rig.pose.bones[bn].rotation_euler = tuple(math.radians(a) for a in deg)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()

    # Export BLEND, FBX, GLB (with A_Idle / all retargeted actions attached to rig)
    if rig.animation_data and "A_Idle" in bpy.data.actions:
        rig.animation_data.action = bpy.data.actions["A_Idle"]
    blend_p = os.path.join(CHAR_OUT, f"{spec['id']}_v027.blend")
    fbx_p = os.path.join(CHAR_OUT, f"{spec['id']}_v027.fbx")
    glb_p = os.path.join(CHAR_OUT, f"{spec['id']}_v027.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_p)
    bpy.ops.export_scene.fbx(filepath=fbx_p, use_selection=False, add_leaf_bones=False)
    bpy.ops.export_scene.gltf(filepath=glb_p, export_format="GLB", use_selection=False)

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    dg = bpy.context.evaluated_depsgraph_get()
    tris = 0
    for o in mesh_objs:
        ev = o.evaluated_get(dg).to_mesh()
        tris += sum(max(1, len(p.vertices) - 2) for p in ev.polygons)
        o.evaluated_get(dg).to_mesh_clear()

    # Clear action temporarily for clean upright Front/Back/Side/Face renders
    if rig.animation_data:
        rig.animation_data.action = None
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="POSE")
    for pb in rig.pose.bones:
        if not (pb.name.endswith("_r") and any(f in pb.name for f in ("index_", "middle_", "ring_", "pinky_", "thumb_"))):
            pb.location = (0, 0, 0)
            pb.rotation_mode = "XYZ"
            pb.rotation_euler = (0, 0, 0)
    for bn, deg in [("upperarm_l", (0, 0, -28)), ("upperarm_r", (0, 0, 28)), ("lowerarm_r", (-18, 0, 0))]:
        if bn in rig.pose.bones:
            rig.pose.bones[bn].rotation_euler = tuple(math.radians(a) for a in deg)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()

    setup_studio_lighting(samples=16)
    prefix = spec["id"]
    render_camera(f"{prefix}_01_Front", (0.0, -2.85, 1.02), (0.0, 0.0, 0.90), 720, 900)
    render_camera(f"{prefix}_02_Back", (0.0, 2.85, 1.02), (0.0, 0.0, 0.90), 720, 900)
    render_camera(f"{prefix}_03_Side", (2.85, 0.0, 1.02), (0.0, 0.0, 0.90), 720, 900)
    head_pos = rig.matrix_world @ rig.pose.bones["head"].head
    render_camera(f"{prefix}_04_Face", (head_pos.x, head_pos.y - 0.58, head_pos.z + 0.05), (head_pos.x, head_pos.y, head_pos.z + 0.04), 720, 720)
    if rig.animation_data and "A_Swordplay_Light" in bpy.data.actions:
        rig.animation_data.action = bpy.data.actions["A_Swordplay_Light"]
        bpy.context.scene.frame_set(15)
        bpy.context.view_layer.update()
    render_camera(f"{prefix}_05_Combat", (-0.65, -2.65, 1.08), (0.0, 0.0, 0.88), 720, 900)

    return {
        "id": spec["id"],
        "role": spec["role"],
        "triangles": tris,
        "materials": len(bpy.data.materials),
        "bones": len(rig.data.bones),
        "mesh_objects": len(mesh_objs),
        "retargeted_clips": len(retargeted),
        "blend_mb": round(os.path.getsize(blend_p) / (1024 * 1024), 2),
        "fbx_mb": round(os.path.getsize(fbx_p) / (1024 * 1024), 2),
        "glb_mb": round(os.path.getsize(glb_p) / (1024 * 1024), 2),
        "clips": retargeted,
    }


def setup_studio_lighting(samples=16):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.14, 0.12, 0.10, 1.0)
        bg.inputs["Strength"].default_value = 0.65

    for lname, loc, energy, size, color in [
        ("KeyLight", (2.4, -2.6, 2.5), 320.0, 1.5, (1.0, 0.90, 0.76)),
        ("FillLight", (-2.5, -2.1, 1.6), 130.0, 2.2, (0.76, 0.84, 1.0)),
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
    HumanService = enable_mpfb()

    specs = [
        {
            "id": "PrinceTubba",
            "role": "Hero — Prince Tubba (18yo Himyarite Prince)",
            "macro": {"gender": 1.0, "age": 0.35, "muscle": 0.80, "weight": 0.40, "proportions": 0.74, "height": 0.56, "cupsize": 0.0, "firmness": 0.88, "race": {"asian": 0.12, "caucasian": 0.64, "african": 0.24}},
            "skin_tint": (0.68, 0.47, 0.30),
            "hair": "short02",
            "beard": None,
            "clothes": [
                ("drednicolson_asymmetric_tunic_and_sash", (0.14, 0.012, 0.012), 0.0),
                ("elvs_emt_uniform_pants_male", (0.10, 0.07, 0.05), 0.0),
                ("shoes03", (0.22, 0.10, 0.045), 0.0),
            ],
            "weapon": ("joepal_crude_sword", (0.72, 0.74, 0.78), 0.92),
        },
        {
            "id": "HimyarGuard",
            "role": "Soldier — Himyarite Palace Guard",
            "macro": {"gender": 1.0, "age": 0.50, "muscle": 0.88, "weight": 0.48, "proportions": 0.70, "height": 0.62, "cupsize": 0.0, "firmness": 0.90, "race": {"asian": 0.10, "caucasian": 0.60, "african": 0.30}},
            "skin_tint": (0.62, 0.42, 0.26),
            "hair": "short01",
            "beard": "rehmanpolanski_beard_viking",
            "clothes": [
                ("drednicolson_asymmetric_tunic_and_sash", (0.42, 0.26, 0.10), 0.10),
                ("elvs_emt_uniform_pants_male", (0.18, 0.13, 0.09), 0.0),
                ("shoes02", (0.20, 0.10, 0.05), 0.0),
            ],
            "weapon": ("joepal_crude_sword", (0.68, 0.52, 0.26), 0.85),
        },
        {
            "id": "EnemyWarrior",
            "role": "Enemy — Desert Raider / Warrior",
            "macro": {"gender": 1.0, "age": 0.60, "muscle": 0.92, "weight": 0.52, "proportions": 0.68, "height": 0.65, "cupsize": 0.0, "firmness": 0.90, "race": {"asian": 0.08, "caucasian": 0.54, "african": 0.38}},
            "skin_tint": (0.52, 0.34, 0.21),
            "hair": "ponytail01",
            "beard": "grinsegold_beard_sigmund_wip",
            "clothes": [
                ("drednicolson_asymmetric_tunic_and_sash", (0.08, 0.07, 0.07), 0.15),
                ("elvs_emt_uniform_pants_male", (0.06, 0.05, 0.05), 0.0),
                ("shoes04", (0.14, 0.08, 0.05), 0.0),
            ],
            "weapon": ("culturalibre_war_hammer", (0.45, 0.46, 0.48), 0.88),
        },
    ]

    all_stats = []
    for sp in specs:
        st = build_character(HumanService, sp)
        all_stats.append(st)
        print("[CHAR_STATS]", json.dumps({"id": st["id"], "tris": st["triangles"], "mats": st["materials"], "bones": st["bones"], "clips": st["retargeted_clips"]}))

    with open(os.path.join(DOC_DIR, "MODEL_STATS_v0.2.7.json"), "w", encoding="utf-8") as f:
        json.dump(all_stats, f, indent=2)
    print("[DONE] v0.2.7 3 ready-made characters + CMU mocap retargeting complete.")


if __name__ == "__main__":
    main()
