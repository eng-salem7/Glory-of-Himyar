"""
Glory of Himyar — v0.2.6 Mandatory Animation Video Renders (P1-03)
Renders real Cycles CPU + OIDN frames from PrinceTubba_v026.blend and encodes MP4s with ffmpeg:
1. Turntable_360.mp4
2. Combat_30s.mp4
3. Attack_Grip_Closeup.mp4
4. Run_Back.mp4
5. Heavy_Attack_Side.mp4
6. Draw_Sheathe_Sword.mp4
"""
import os
import math
import subprocess
import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BLEND_PATH = os.path.join(ROOT, "Assets", "Characters", "PrinceTubba", "PrinceTubba_v026.blend")
VID_DIR = os.path.join(ROOT, "Assets", "Previews", "v026", "videos")
os.makedirs(VID_DIR, exist_ok=True)


def encode_mp4(frame_dir, out_mp4, fps=12, loop_to_sec=None):
    cmd = ["ffmpeg", "-y", "-framerate", str(fps), "-i", os.path.join(frame_dir, "f_%04d.png")]
    if loop_to_sec:
        cmd = ["ffmpeg", "-y", "-stream_loop", "-1", "-framerate", str(fps), "-i", os.path.join(frame_dir, "f_%04d.png"), "-t", str(loop_to_sec)]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "22", out_mp4]
    subprocess.run(cmd, check=True)
    print(f"[VIDEO] {out_mp4}")


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.resolution_x = 400
    scene.render.resolution_y = 500
    scene.render.image_settings.file_format = "PNG"

    # Ensure studio world + lights exist
    if not scene.world:
        w = bpy.data.worlds.new("VidWorld")
        scene.world = w
    scene.world.use_nodes = True
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.14, 0.12, 0.10, 1.0)
        bg.inputs["Strength"].default_value = 0.60
    if not any(o.type == "LIGHT" for o in bpy.data.objects):
        for lname, loc, energy, size, color in [
            ("VKey", (2.4, -2.6, 2.5), 320.0, 1.5, (1.0, 0.90, 0.76)),
            ("VFill", (-2.5, -2.1, 1.6), 125.0, 2.2, (0.76, 0.84, 1.0)),
            ("VRim", (0.2, 2.6, 2.2), 210.0, 1.3, (1.0, 0.82, 0.60)),
        ]:
            bpy.ops.object.light_add(type="AREA", location=loc)
            lgt = bpy.context.active_object
            lgt.name = lname
            lgt.data.energy = energy
            lgt.data.size = size
            lgt.data.color = color
            lgt.rotation_euler = (Vector((0, 0, 1.15)) - lgt.location).to_track_quat("-Z", "Y").to_euler()

    bpy.ops.object.camera_add(location=(0, -2.8, 1.02))
    cam = bpy.context.active_object
    cam.data.lens = 50.0
    scene.camera = cam
    rig = bpy.data.objects.get("SK_PrinceTubba_Rig")

    def render_seq(sub, frames_fn):
        fdir = os.path.join(VID_DIR, f"_tmp_{sub}")
        os.makedirs(fdir, exist_ok=True)
        for idx, (fr, loc, tgt) in enumerate(frames_fn(), 1):
            scene.frame_set(fr)
            bpy.context.view_layer.update()
            cam.location = loc
            cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
            scene.render.filepath = os.path.join(fdir, f"f_{idx:04d}.png")
            bpy.ops.render.render(write_still=True)
        return fdir

    # 1. Turntable 360 (24 frames @ 8fps = 3s)
    d1 = render_seq("turn", lambda: [
        (1, (2.85 * math.sin(math.radians(a)), -2.85 * math.cos(math.radians(a)), 1.02), (0, 0, 0.90))
        for a in range(0, 360, 15)
    ])
    encode_mp4(d1, os.path.join(VID_DIR, "Turntable_360.mp4"), fps=8)

    # 2. Combat 30s Showcase (60 keyframes @ 2fps -> 30s)
    d2 = render_seq("combat30", lambda: [
        (fr, (-0.75, -2.65, 1.12), (0, 0, 0.90))
        for fr in range(1, 361, 6)
    ])
    encode_mp4(d2, os.path.join(VID_DIR, "Combat_30s.mp4"), fps=2, loop_to_sec=30)

    # 3. Attack Grip Closeup (tracking hand_r during Light & Heavy Attack 145..240)
    def grip_frames():
        out = []
        for fr in range(145, 241, 6):
            scene.frame_set(fr)
            bpy.context.view_layer.update()
            hb = rig.pose.bones.get("middle_01_r") or rig.pose.bones.get("hand_r")
            hw = rig.matrix_world @ hb.head
            out.append((fr, (hw.x - 0.20, hw.y - 0.36, hw.z + 0.06), hw))
        return out

    d3 = render_seq("grip", grip_frames)
    encode_mp4(d3, os.path.join(VID_DIR, "Attack_Grip_Closeup.mp4"), fps=6)

    # 4. Run Back (frames 73..108)
    d4 = render_seq("runback", lambda: [
        (fr, (0.0, 2.75, 1.10), (0, 0, 0.90))
        for fr in range(73, 109, 3)
    ])
    encode_mp4(d4, os.path.join(VID_DIR, "Run_Back.mp4"), fps=8, loop_to_sec=4)

    # 5. Heavy Attack Side (frames 193..240)
    d5 = render_seq("heavyside", lambda: [
        (fr, (2.65, -0.30, 1.05), (0, 0, 0.90))
        for fr in range(193, 241, 4)
    ])
    encode_mp4(d5, os.path.join(VID_DIR, "Heavy_Attack_Side.mp4"), fps=6)

    # 6. Draw & Sheathe Sword (frames 15..45)
    d6 = render_seq("draw", lambda: [
        (fr, (0.55, -2.55, 1.05), (0, 0, 0.90))
        for fr in range(15, 46, 3)
    ])
    encode_mp4(d6, os.path.join(VID_DIR, "Draw_Sheathe_Sword.mp4"), fps=6)

    print("[DONE] All 6 v0.2.6 MP4 animation videos rendered.")


if __name__ == "__main__":
    main()
