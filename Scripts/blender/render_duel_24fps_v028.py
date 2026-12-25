"""
Glory of Himyar — v0.2.8 Real 24fps Combat & Two-Character Duel Video Renderer
Uses the verified post-GLB-reimport retargeted CMU Mocap animations in UnifiedRig_Mocap_v028.blend.
Renders 48 distinct frames @ 24fps for Combat_24fps_v028.mp4
and 72 distinct frames @ 24fps for Duel_24fps_v028.mp4 (Attack, Block & Hit Reaction).
"""
import os
import math
import subprocess
import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MOCAP_BLEND = os.path.join(ROOT, "Assets", "ReadyMade", "Animations", "Retargeted_v028", "UnifiedRig_Mocap_v028.blend")
ENEMY_BLEND = os.path.join(ROOT, "Assets", "ReadyMade", "Characters", "EnemyWarrior_v027.blend")
VID_DIR = os.path.join(ROOT, "Assets", "Previews", "v028", "videos")
os.makedirs(VID_DIR, exist_ok=True)


def encode_24fps(fdir, out_mp4):
    subprocess.run([
        "ffmpeg", "-y", "-framerate", "24", "-i", os.path.join(fdir, "f_%04d.png"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", out_mp4
    ], check=True)
    print(f"[VIDEO_24FPS] {out_mp4}")


def ensure_studio(res_x=480, res_y=480):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 6
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.fps = 24
    scene.render.image_settings.file_format = "PNG"
    if not scene.world:
        scene.world = bpy.data.worlds.new("VidWorld24")
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.14, 0.12, 0.10, 1.0)
        bg.inputs["Strength"].default_value = 0.65
    if not any(o.type == "LIGHT" for o in bpy.data.objects):
        for lname, loc, energy, size, color in [
            ("VKey", (2.4, -2.6, 2.5), 320.0, 1.5, (1.0, 0.90, 0.76)),
            ("VFill", (-2.5, -2.1, 1.6), 130.0, 2.2, (0.76, 0.84, 1.0)),
            ("VRim", (0.2, 2.6, 2.2), 210.0, 1.3, (1.0, 0.82, 0.60)),
        ]:
            bpy.ops.object.light_add(type="AREA", location=loc)
            lgt = bpy.context.active_object
            lgt.name = lname
            lgt.data.energy = energy
            lgt.data.size = size
            lgt.data.color = color
            lgt.rotation_euler = (Vector((0, 0, 1.15)) - lgt.location).to_track_quat("-Z", "Y").to_euler()
    bpy.ops.object.camera_add(location=(0, -3.2, 1.20))
    cam = bpy.context.active_object
    cam.data.lens = 50.0
    scene.camera = cam
    return scene, cam


def main():
    # 1. Combat_24fps_v028.mp4 (48 distinct frames @ 24fps)
    bpy.ops.wm.open_mainfile(filepath=MOCAP_BLEND)
    scene, cam = ensure_studio(400, 480)
    rig = bpy.data.objects.get("SK_PrinceTubba_Rig")
    if rig and rig.animation_data:
        for tr in list(rig.animation_data.nla_tracks):
            rig.animation_data.nla_tracks.remove(tr)
        act = bpy.data.actions.get("A_Swordplay_Combo") or bpy.data.actions.get("A_Swordplay_Light")
        if act:
            rig.animation_data.action = act

    loc = (-0.85, -2.85, 1.15)
    cam.location = loc
    cam.rotation_euler = (Vector((0, 0, 0.90)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    fdir_c = os.path.join(VID_DIR, "_tmp_combat24")
    os.makedirs(fdir_c, exist_ok=True)
    for fr in range(1, 49):
        scene.frame_set(fr)
        bpy.context.view_layer.update()
        scene.render.filepath = os.path.join(fdir_c, f"f_{fr:04d}.png")
        bpy.ops.render.render(write_still=True)
    encode_24fps(fdir_c, os.path.join(VID_DIR, "Combat_24fps_v028.mp4"))

    # 2. Duel_24fps_v028.mp4 (72 distinct frames @ 24fps: Attack -> Block -> Counter -> Knockdown)
    with bpy.data.libraries.load(ENEMY_BLEND, link=False) as (df, dt):
        dt.objects = [n for n in df.objects if not n.startswith("Camera") and not n.startswith("Light")]
    for obj in dt.objects:
        if obj is not None:
            bpy.context.collection.objects.link(obj)

    rig_enemy = bpy.data.objects.get("SK_EnemyWarrior_Rig")
    if rig:
        rig.location = Vector((-0.65, 0.0, 0.0))
        rig.rotation_euler = (0, 0, math.radians(-90))
        # Build NLA sequence on Hero: Swordplay_Combo (1..48) + Counter_Strike (49..72)
        rig.animation_data.action = None
        tr_h = rig.animation_data.nla_tracks.new()
        tr_h.name = "HeroDuel"
        a_combo = bpy.data.actions.get("A_Swordplay_Combo")
        a_cnt = bpy.data.actions.get("A_Counter_Strike")
        if a_combo:
            s1 = tr_h.strips.new("Combo", 1, a_combo)
            s1.frame_end = 48
        if a_cnt:
            s2 = tr_h.strips.new("Counter", 49, a_cnt)
            s2.frame_end = 72

    if rig_enemy:
        rig_enemy.location = Vector((0.65, 0.0, 0.0))
        rig_enemy.rotation_euler = (0, 0, math.radians(90))
        rig_enemy.animation_data_create()
        rig_enemy.animation_data.action = None
        for tr in list(rig_enemy.animation_data.nla_tracks):
            rig_enemy.animation_data.nla_tracks.remove(tr)
        for pb in rig_enemy.pose.bones:
            pb.rotation_mode = "QUATERNION"
        tr_e = rig_enemy.animation_data.nla_tracks.new()
        tr_e.name = "EnemyDuel"
        a_blk = bpy.data.actions.get("A_Block_Guard")
        a_fall = bpy.data.actions.get("A_Knockdown_Fall")
        if a_blk:
            s1 = tr_e.strips.new("Block", 1, a_blk)
            s1.frame_end = 44
        if a_fall:
            s2 = tr_e.strips.new("Fall", 45, a_fall)
            s2.frame_end = 72

    scene.render.resolution_x = 560
    scene.render.resolution_y = 420
    loc_d = (0.0, -3.55, 1.30)
    cam.location = loc_d
    cam.rotation_euler = (Vector((0, 0, 0.90)) - Vector(loc_d)).to_track_quat("-Z", "Y").to_euler()
    fdir_d = os.path.join(VID_DIR, "_tmp_duel24")
    os.makedirs(fdir_d, exist_ok=True)
    for fr in range(1, 73):
        scene.frame_set(fr)
        bpy.context.view_layer.update()
        scene.render.filepath = os.path.join(fdir_d, f"f_{fr:04d}.png")
        bpy.ops.render.render(write_still=True)
    encode_24fps(fdir_d, os.path.join(VID_DIR, "Duel_24fps_v028.mp4"))

    print("[DONE] Real 24fps Combat & Duel videos complete.")


if __name__ == "__main__":
    main()
