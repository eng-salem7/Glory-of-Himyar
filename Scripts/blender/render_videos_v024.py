"""
Glory of Himyar (مجد حِمير) — v0.2.4 Video Renderer
1. Turntable_360.mp4: 36-frame Cycles CPU + OIDN 360-degree turntable.
2. Combat_30s.mp4: 360-frame @ 12fps (30.0s) Workbench showcase of all 9 animations.
"""
import os
import math
import subprocess
import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BLEND_PATH = os.path.join(ROOT, "Assets", "Characters", "PrinceTubba", "PrinceTubba_v024.blend")
VID_DIR = os.path.join(ROOT, "Assets", "Videos", "v024")
os.makedirs(VID_DIR, exist_ok=True)


def render_turntable():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 8
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.resolution_x = 512
    scene.render.resolution_y = 640
    scene.render.image_settings.file_format = "PNG"

    # Studio lights
    world = bpy.data.worlds.new("TTWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.12, 0.10, 0.09, 1.0)
        bg.inputs["Strength"].default_value = 0.55

    bpy.ops.object.light_add(type="AREA", location=(2.4, -2.6, 2.5))
    key = bpy.context.active_object
    key.data.energy = 320.0
    key.data.size = 1.6
    key.rotation_euler = (Vector((0, 0, 1.0)) - key.location).to_track_quat("-Z", "Y").to_euler()

    bpy.ops.object.light_add(type="AREA", location=(-2.4, 2.2, 2.0))
    rim = bpy.context.active_object
    rim.data.energy = 200.0
    rim.data.size = 1.8
    rim.rotation_euler = (Vector((0, 0, 1.0)) - rim.location).to_track_quat("-Z", "Y").to_euler()

    bpy.ops.object.camera_add(location=(0, -2.8, 1.05))
    cam = bpy.context.active_object
    cam.data.lens = 50.0
    scene.camera = cam

    tt_frames = os.path.join(VID_DIR, "tt_frames")
    os.makedirs(tt_frames, exist_ok=True)
    scene.frame_set(1)
    target = Vector((0, 0, 0.92))
    radius = 2.85
    for i in range(36):
        ang = math.radians(i * 10.0)
        cam.location = (radius * math.sin(ang), -radius * math.cos(ang), 1.05)
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(tt_frames, f"tt_{i:03d}.png")
        bpy.ops.render.render(write_still=True)

    out_mp4 = os.path.join(VID_DIR, "Turntable_360.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-framerate", "12",
        "-i", os.path.join(tt_frames, "tt_%03d.png"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", out_mp4
    ], check=True)
    print("[VIDEO] Saved", out_mp4)


def render_combat_30s():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.render.resolution_x = 512
    scene.render.resolution_y = 640
    scene.render.image_settings.file_format = "PNG"

    bpy.ops.object.camera_add(location=(-0.75, -2.65, 1.15))
    cam = bpy.context.active_object
    cam.data.lens = 48.0
    cam.rotation_euler = (Vector((0, 0, 0.92)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    cb_frames = os.path.join(VID_DIR, "cb_frames")
    os.makedirs(cb_frames, exist_ok=True)
    for f in range(1, 361):
        scene.frame_set(f)
        scene.render.filepath = os.path.join(cb_frames, f"cb_{f:04d}.png")
        bpy.ops.render.render(write_still=True)

    out_mp4 = os.path.join(VID_DIR, "Combat_30s.mp4")
    subprocess.run([
        "ffmpeg", "-y", "-framerate", "12",
        "-i", os.path.join(cb_frames, "cb_%04d.png"),
        "-c:v", "libx264", "-pix_fmt", "yuv420p", out_mp4
    ], check=True)
    print("[VIDEO] Saved", out_mp4)


if __name__ == "__main__":
    render_turntable()
    render_combat_30s()
