"""
Glory of Himyar — v0.2.8 BVH Retargeting Fix & Post-GLB-Reimport Quaternion Verification
1. Retargets CMU BVH clips (120fps -> 24fps active motion ranges) onto unified 54-bone rig.
2. Keeps ALL pose bones in QUATERNION mode, sets fake_user=True, and pushes NLA tracks.
3. Rejects any clip where limb/spine joint rotation delta < 5 degrees (pelvis-only translation).
4. Exports TestRig_v028.blend & TestRig_v028.glb, then RE-IMPORTS TestRig_v028.glb into a fresh scene
   and verifies actual quaternion rotation deltas (in degrees) on arms, legs, and spine.
"""
import os
import math
import json
import bpy
from mathutils import Vector, Quaternion

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BVH_DIR = os.path.join(ROOT, "Assets", "ReadyMade", "Animations", "CMU_BVH")
OUT_DIR = os.path.join(ROOT, "Assets", "ReadyMade", "Animations", "Retargeted_v028")
DOC_DIR = os.path.join(ROOT, "Documentation")
os.makedirs(OUT_DIR, exist_ok=True)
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

# Active motion windows from 120fps CMU BVH sampled at step=5 (24fps!)
CLIPS = [
    ("A_Walk", "07_01.bvh", 1, 240, 5),
    ("A_Run", "09_01.bvh", 1, 140, 3),
    ("A_Jump", "02_04.bvh", 60, 260, 4),
    ("A_Swordplay_Light", "02_07.bvh", 220, 520, 5),
    ("A_Swordplay_Heavy", "02_08.bvh", 240, 540, 5),
    ("A_Swordplay_Combo", "02_09.bvh", 200, 500, 5),
    ("A_Block_Guard", "13_17.bvh", 80, 320, 5),
    ("A_Counter_Strike", "141_14.bvh", 80, 340, 5),
    ("A_Dodge_Side", "139_14.bvh", 40, 280, 5),
    ("A_Roll", "128_11.bvh", 40, 260, 4),
    ("A_Crouch_Walk", "136_09.bvh", 40, 280, 5),
    ("A_Injured_Walk", "139_19.bvh", 40, 280, 5),
    ("A_Knockdown_Fall", "90_16.bvh", 1, 180, 4),
    ("A_GetUp", "139_16.bvh", 40, 280, 5),
    ("A_Climb", "01_02.bvh", 60, 300, 5),
    ("A_Sit_Stand", "13_01.bvh", 40, 280, 5),
    ("A_Talk_Gestures", "18_08.bvh", 40, 280, 5),
]

CHECK_BONES = [
    "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r",
    "thigh_l", "thigh_r", "calf_l", "calf_r",
    "spine_01", "spine_02", "spine_03",
]


def retarget_bvh(target_rig, bvh_path, action_name, f_start, f_end, step):
    before = set(bpy.data.objects)
    bpy.ops.import_anim.bvh(filepath=bvh_path, global_scale=0.056, frame_start=1, use_fps_scale=False)
    src_rigs = [o for o in bpy.data.objects if o not in before and o.type == "ARMATURE"]
    if not src_rigs:
        return None
    src_rig = src_rigs[0]
    src_act = src_rig.animation_data.action if src_rig.animation_data else None
    max_f = int(src_act.frame_range[1]) if src_act else f_end
    f_end = min(f_end, max_f)
    if f_start >= f_end:
        f_start = 1

    src_rest = {sb: src_rig.data.bones[sb].matrix_local.to_3x3().normalized() for sb in CMU_TO_UE5 if sb in src_rig.data.bones}
    tgt_rest = {tb: target_rig.data.bones[tb].matrix_local.to_3x3().normalized() for tb in CMU_TO_UE5.values() if tb in target_rig.data.bones}

    target_rig.animation_data_create()
    act = bpy.data.actions.new(action_name)
    act.use_fake_user = True
    target_rig.animation_data.action = act

    for pb in target_rig.pose.bones:
        pb.rotation_mode = "QUATERNION"

    pelvis_pb = target_rig.pose.bones.get("pelvis")
    hips_f0 = None
    out_f = 1
    for sf in range(f_start, f_end + 1, step):
        bpy.context.scene.frame_set(sf)
        bpy.context.view_layer.update()
        if hips_f0 is None and "Hips" in src_rig.pose.bones:
            hips_f0 = (src_rig.matrix_world @ src_rig.pose.bones["Hips"].head).copy()
        if pelvis_pb and "Hips" in src_rig.pose.bones and hips_f0 is not None:
            cur_h = src_rig.matrix_world @ src_rig.pose.bones["Hips"].head
            d = cur_h - hips_f0
            pelvis_pb.location = Vector((d.x, d.y, d.z * 0.5))
            pelvis_pb.keyframe_insert(data_path="location", frame=out_f)

        for sb, tb in CMU_TO_UE5.items():
            spb = src_rig.pose.bones.get(sb)
            tpb = target_rig.pose.bones.get(tb)
            if not spb or not tpb:
                continue
            s_cur = (src_rig.matrix_world.to_3x3() @ spb.matrix.to_3x3()).normalized()
            s_rst = (src_rig.matrix_world.to_3x3() @ src_rest[sb]).normalized()
            delta_w = s_cur @ s_rst.inverted()
            t_rst_w = (target_rig.matrix_world.to_3x3() @ tgt_rest[tb]).normalized()
            des_w = delta_w @ t_rst_w

            if tpb.parent:
                p_w = (target_rig.matrix_world.to_3x3() @ tpb.parent.matrix.to_3x3()).normalized()
                p_r = target_rig.data.bones[tpb.parent.name].matrix_local.to_3x3()
                b_r = target_rig.data.bones[tb].matrix_local.to_3x3()
                local_m = (p_w @ (p_r.inverted() @ b_r)).inverted() @ des_w
            else:
                b_r = target_rig.data.bones[tb].matrix_local.to_3x3()
                local_m = (target_rig.matrix_world.to_3x3() @ b_r).inverted() @ des_w

            tpb.rotation_mode = "QUATERNION"
            tpb.rotation_quaternion = local_m.to_quaternion()
            tpb.keyframe_insert(data_path="rotation_quaternion", frame=out_f)
        out_f += 1

    if src_act:
        bpy.data.actions.remove(src_act)
    bpy.data.objects.remove(src_rig, do_unlink=True)
    return act


def max_quat_angle_deg(fcurves_by_bone, bname):
    quats = []
    fc_map = fcurves_by_bone.get(bname, {})
    if len(fc_map) < 4:
        return 0.0
    n_k = len(fc_map[0].keyframe_points)
    for i in range(n_k):
        q = Quaternion((
            fc_map[0].keyframe_points[i].co[1],
            fc_map[1].keyframe_points[i].co[1],
            fc_map[2].keyframe_points[i].co[1],
            fc_map[3].keyframe_points[i].co[1],
        )).normalized()
        quats.append(q)
    if not quats:
        return 0.0
    q0 = quats[0]
    return max(math.degrees(q0.rotation_difference(q).angle) for q in quats)


def main():
    # Open existing PrinceTubba_v027.blend to reuse the 54-bone unified UE5 rig
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "Assets", "ReadyMade", "Characters", "PrinceTubba_v027.blend"))
    rig = bpy.data.objects.get("SK_PrinceTubba_Rig")
    for a in list(bpy.data.actions):
        bpy.data.actions.remove(a)
    if rig.animation_data:
        for tr in list(rig.animation_data.nla_tracks):
            rig.animation_data.nla_tracks.remove(tr)

    accepted = []
    rejected = []
    for name, bvh, f0, f1, st in CLIPS:
        act = retarget_bvh(rig, os.path.join(BVH_DIR, bvh), name, f0, f1, st)
        if not act:
            rejected.append({"name": name, "reason": "import_failed"})
            continue
        # Verify pre-export bone rotation delta
        fc_by_bone = {}
        for fc in act.fcurves:
            if fc.data_path.startswith('pose.bones["') and fc.data_path.endswith('"].rotation_quaternion'):
                bn = fc.data_path.split('"')[1]
                fc_by_bone.setdefault(bn, {})[fc.array_index] = fc
        deltas = {bn: round(max_quat_angle_deg(fc_by_bone, bn), 2) for bn in CHECK_BONES}
        max_limb = max(deltas.values())
        if max_limb < 5.0:
            rejected.append({"name": name, "reason": f"max_limb_rot={max_limb}deg < 5deg", "deltas": deltas})
            bpy.data.actions.remove(act)
            continue
        # Push to NLA track so glTF exports ALL actions cleanly!
        tr = rig.animation_data.nla_tracks.new()
        tr.name = name
        tr.strips.new(name, 1, act)
        accepted.append(name)

    rig.animation_data.action = None
    bpy.context.scene.render.fps = 24
    blend_out = os.path.join(OUT_DIR, "UnifiedRig_Mocap_v028.blend")
    glb_out = os.path.join(OUT_DIR, "UnifiedRig_Mocap_v028.glb")
    bpy.ops.wm.save_as_mainfile(filepath=blend_out)
    bpy.ops.export_scene.gltf(
        filepath=glb_out,
        export_format="GLB",
        use_selection=False,
        export_animations=True,
        export_nla_strips=True,
        export_force_sampling=True,
    )

    # CRITICAL TEST: Re-import GLB into fresh empty scene & verify quaternion rotations!
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=glb_out)
    reimport_report = {"accepted_count": 0, "rejected": rejected, "glb_reimport_verified": {}}
    for act in bpy.data.actions:
        fc_by_bone = {}
        for fc in act.fcurves:
            if fc.data_path.startswith('pose.bones["') and fc.data_path.endswith('"].rotation_quaternion'):
                bn = fc.data_path.split('"')[1]
                fc_by_bone.setdefault(bn, {})[fc.array_index] = fc
        deltas = {bn: round(max_quat_angle_deg(fc_by_bone, bn), 2) for bn in CHECK_BONES}
        max_rot = max(deltas.values()) if deltas else 0.0
        reimport_report["glb_reimport_verified"][act.name] = {
            "frames": int(act.frame_range[1] - act.frame_range[0] + 1),
            "max_joint_rot_deg": max_rot,
            "joint_deltas_deg": deltas,
            "passed": max_rot >= 5.0,
        }
        if max_rot >= 5.0:
            reimport_report["accepted_count"] += 1

    with open(os.path.join(DOC_DIR, "RETARGET_VALIDATION_v0.2.8.json"), "w", encoding="utf-8") as f:
        json.dump(reimport_report, f, indent=2)
    print("[V028_GLB_REIMPORT_CHECK]", json.dumps({"accepted": reimport_report["accepted_count"], "rejected": len(rejected), "sample": {k: v["max_joint_rot_deg"] for k, v in list(reimport_report["glb_reimport_verified"].items())[:8]}}))


if __name__ == "__main__":
    main()
