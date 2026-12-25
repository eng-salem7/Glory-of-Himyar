"""
Glory of Himyar — v0.2.7 Ready-Made Characters & CMU Mocap Video Evidence
Renders:
1. PrinceTubba_Turntable.mp4
2. HimyarGuard_Turntable.mp4
3. EnemyWarrior_Turntable.mp4
4. Combat_30s_Showcase.mp4 (CMU Mocap clips on Prince Tubba)
5. Duel_Tubba_vs_Enemy.mp4 (2-character duel: Prince Tubba vs Enemy Warrior)
"""
import os
import math
import subprocess
import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CHAR_OUT = os.path.join(ROOT, "Assets", "ReadyMade", "Characters")
VID_DIR = os.path.join(ROOT, "Assets", "Previews", "v027", "videos")
os.makedirs(VID_DIR, exist_ok=True)


def encode_mp4(fdir, out_mp4, fps=8, loop_to_sec=None):
    if loop_to_sec:
        cmd = ["ffmpeg", "-y", "-stream_loop", "-1", "-framerate", str(fps), "-i", os.path.join(fdir, "f_%04d.png"), "-t", str(loop_to_sec)]
    else:
        cmd = ["ffmpeg", "-y", "-framerate", str(fps), "-i", os.path.join(fdir, "f_%04d.png")]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", out_mp4]
    subprocess.run(cmd, check=True)
    print(f"[VIDEO] {out_mp4}")


def ensure_studio():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.resolution_x = 400
    scene.render.resolution_y = 500
    scene.render.image_settings.file_format = "PNG"
    if not scene.world:
        scene.world = bpy.data.worlds.new("VidWorld")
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
    bpy.ops.object.camera_add(location=(0, -2.85, 1.02))
    cam = bpy.context.active_object
    cam.data.lens = 50.0
    scene.camera = cam
    return scene, cam


def render_turntable(char_id):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(CHAR_OUT, f"{char_id}_v027.blend"))
    scene, cam = ensure_studio()
    rig = bpy.data.objects.get(f"SK_{char_id}_Rig")
    if rig and rig.animation_data and "A_Idle" in bpy.data.actions:
        rig.animation_data.action = bpy.data.actions["A_Idle"]
        scene.frame_set(1)
    fdir = os.path.join(VID_DIR, f"_tmp_turn_{char_id}")
    os.makedirs(fdir, exist_ok=True)
    for idx, a in enumerate(range(0, 360, 20), 1):
        loc = (2.85 * math.sin(math.radians(a)), -2.85 * math.cos(math.radians(a)), 1.02)
        cam.location = loc
        cam.rotation_euler = (Vector((0, 0, 0.90)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(fdir, f"f_{idx:04d}.png")
        bpy.ops.render.render(write_still=True)
    encode_mp4(fdir, os.path.join(VID_DIR, f"{char_id}_Turntable.mp4"), fps=8)


def render_combat_30s():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(CHAR_OUT, "PrinceTubba_v027.blend"))
    scene, cam = ensure_studio()
    rig = bpy.data.objects.get("SK_PrinceTubba_Rig")
    fdir = os.path.join(VID_DIR, "_tmp_combat30")
    os.makedirs(fdir, exist_ok=True)
    clip_list = ["A_Idle", "A_Walk", "A_Run", "A_Swordplay_Light", "A_Swordplay_Heavy", "A_Swordplay_Combo", "A_Block_Guard", "A_Dodge_Side", "A_Counter_Strike"]
    idx = 1
    loc = (-0.85, -2.75, 1.12)
    cam.location = loc
    cam.rotation_euler = (Vector((0, 0, 0.90)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    for cname in clip_list:
        act = bpy.data.actions.get(cname)
        if not act:
            continue
        rig.animation_data.action = act
        f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
        for fr in range(f0, min(f1 + 1, f0 + 28), 4):
            scene.frame_set(fr)
            bpy.context.view_layer.update()
            scene.render.filepath = os.path.join(fdir, f"f_{idx:04d}.png")
            bpy.ops.render.render(write_still=True)
            idx += 1
    encode_mp4(fdir, os.path.join(VID_DIR, "Combat_30s_Showcase.mp4"), fps=3, loop_to_sec=30)


def render_duel():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(CHAR_OUT, "PrinceTubba_v027.blend"))
    # Append EnemyWarrior collection/objects into the same duel scene
    enemy_blend = os.path.join(CHAR_OUT, "EnemyWarrior_v027.blend")
    with bpy.data.libraries.load(enemy_blend, link=False) as (data_from, data_to):
        data_to.objects = [n for n in data_from.objects if not n.startswith("Camera") and not n.startswith("Light")]
    for obj in data_to.objects:
        if obj is not None:
            bpy.context.collection.objects.link(obj)

    rig_hero = bpy.data.objects.get("SK_PrinceTubba_Rig")
    rig_enemy = bpy.data.objects.get("SK_EnemyWarrior_Rig")
    if rig_hero:
        rig_hero.location = Vector((-0.75, 0.0, 0.0))
        rig_hero.rotation_euler = (0, 0, math.radians(-90))
        if "A_Swordplay_Combo" in bpy.data.actions:
            rig_hero.animation_data.action = bpy.data.actions["A_Swordplay_Combo"]
    if rig_enemy:
        rig_enemy.location = Vector((0.75, 0.0, 0.0))
        rig_enemy.rotation_euler = (0, 0, math.radians(90))
        if "A_Swordplay_Heavy" in bpy.data.actions:
            rig_enemy.animation_data_create()
            rig_enemy.animation_data.action = bpy.data.actions["A_Swordplay_Heavy"]

    scene, cam = ensure_studio()
    scene.render.resolution_x = 640
    scene.render.resolution_y = 480
    loc = (0.0, -3.45, 1.25)
    cam.location = loc
    cam.rotation_euler = (Vector((0, 0, 0.92)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()

    fdir = os.path.join(VID_DIR, "_tmp_duel")
    os.makedirs(fdir, exist_ok=True)
    for idx, fr in enumerate(range(1, 42, 2), 1):
        scene.frame_set(fr)
        bpy.context.view_layer.update()
        scene.render.filepath = os.path.join(fdir, f"f_{idx:04d}.png")
        bpy.ops.render.render(write_still=True)
    encode_mp4(fdir, os.path.join(VID_DIR, "Duel_Tubba_vs_Enemy.mp4"), fps=8, loop_to_sec=6)


def main():
    for cid in ("PrinceTubba", "HimyarGuard", "EnemyWarrior"):
        render_turntable(cid)
    render_combat_30s()
    render_duel()
    print("[DONE] All 5 v0.2.7 MP4 videos rendered.")


if __name__ == "__main__":
    main()
