"""
Glory of Himyar (مجد حِمير) — Procedural Blender Python Asset Pipeline
Generates clean base meshes with PBR materials, UVs, real-world dimensions,
exports GLB + BLEND files, and renders lightweight CPU preview PNGs.

NOTE: These are pipeline-generated base assets for validation and blocking.
They are NOT final sculpted production art.
"""
import os
import math
import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MODELS_DIR = os.path.join(ROOT, "Assets", "Models")
PREVIEWS_DIR = os.path.join(ROOT, "Assets", "Previews")
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(PREVIEWS_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_pbr_mat(name, base_color, metallic=0.0, roughness=0.5):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def auto_uv(obj):
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66.0), island_margin=0.02)
    bpy.ops.object.mode_set(mode="OBJECT")
    obj.select_set(False)


def setup_preview_scene(target_loc=(0, 0, 0.8), cam_loc=(3.2, -3.2, 2.2)):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 512
    scene.render.resolution_y = 384
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("HimyarPreviewWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.18, 0.14, 0.11, 1.0)
        bg.inputs["Strength"].default_value = 0.8

    bpy.ops.object.light_add(type="SUN", location=(5, -5, 8))
    sun = bpy.context.active_object
    sun.data.energy = 3.0
    sun.rotation_euler = (math.radians(50), 0, math.radians(35))

    bpy.ops.object.camera_add(location=cam_loc)
    cam = bpy.context.active_object
    direction = (
        target_loc[0] - cam_loc[0],
        target_loc[1] - cam_loc[1],
        target_loc[2] - cam_loc[2],
    )
    rot_quat = bpy.data.objects[cam.name].location.to_track_quat("-Z", "Y")
    # Point camera directly at target_loc
    from mathutils import Vector
    cam.rotation_euler = (Vector(target_loc) - Vector(cam_loc)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam


def export_and_preview(asset_name, target_loc=(0, 0, 0.6), cam_loc=(2.8, -2.8, 1.8)):
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            auto_uv(obj)

    blend_path = os.path.join(MODELS_DIR, f"{asset_name}.blend")
    glb_path = os.path.join(MODELS_DIR, f"{asset_name}.glb")
    png_path = os.path.join(PREVIEWS_DIR, f"{asset_name}.png")

    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB", use_selection=False)

    setup_preview_scene(target_loc=target_loc, cam_loc=cam_loc)
    bpy.context.scene.render.filepath = png_path
    bpy.ops.render.render(write_still=True)

    mesh_count = sum(1 for o in bpy.context.scene.objects if o.type == "MESH")
    vert_count = sum(len(o.data.vertices) for o in bpy.context.scene.objects if o.type == "MESH")
    print(f"[ASSET] {asset_name}: meshes={mesh_count}, verts={vert_count}, glb={glb_path}, png={png_path}")


def build_prince_sword_scabbard():
    clear_scene()
    steel = make_pbr_mat("Steel_Damascus", (0.72, 0.74, 0.78), metallic=0.95, roughness=0.22)
    bronze = make_pbr_mat("Bronze_Himyar", (0.74, 0.54, 0.24), metallic=0.88, roughness=0.30)
    leather = make_pbr_mat("Leather_Dark", (0.16, 0.08, 0.04), metallic=0.0, roughness=0.72)

    # Blade (0.90m long)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.58))
    blade = bpy.context.active_object
    blade.name = "SM_PrinceSword_Blade"
    blade.scale = (0.025, 0.006, 0.45)
    blade.data.materials.append(steel)

    # Crossguard
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.13))
    guard = bpy.context.active_object
    guard.name = "SM_PrinceSword_Guard"
    guard.scale = (0.12, 0.018, 0.018)
    guard.data.materials.append(bronze)

    # Hilt
    bpy.ops.mesh.primitive_cylinder_add(radius=0.018, depth=0.18, location=(0, 0, 0.04))
    hilt = bpy.context.active_object
    hilt.name = "SM_PrinceSword_Hilt"
    hilt.data.materials.append(leather)

    # Pommel
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.026, location=(0, 0, -0.06))
    pommel = bpy.context.active_object
    pommel.name = "SM_PrinceSword_Pommel"
    pommel.data.materials.append(bronze)

    # Scabbard beside sword
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.18, 0, 0.46))
    scab = bpy.context.active_object
    scab.name = "SM_PrinceSword_Scabbard"
    scab.scale = (0.032, 0.014, 0.47)
    scab.data.materials.append(leather)

    export_and_preview("prince_sword_scabbard", target_loc=(0.06, 0, 0.45), cam_loc=(1.6, -1.6, 0.8))


def build_armor_shield():
    clear_scene()
    bronze = make_pbr_mat("Bronze_Shield", (0.68, 0.48, 0.22), metallic=0.85, roughness=0.35)
    wood = make_pbr_mat("Wood_Cedar", (0.28, 0.16, 0.08), metallic=0.0, roughness=0.75)

    bpy.ops.mesh.primitive_cylinder_add(radius=0.36, depth=0.035, vertices=24, location=(0, 0, 0.45))
    disc = bpy.context.active_object
    disc.name = "SM_HimyarShield_Body"
    disc.rotation_euler = (math.radians(90), 0, 0)
    disc.data.materials.append(wood)

    bpy.ops.mesh.primitive_torus_add(major_radius=0.36, minor_radius=0.022, location=(0, 0, 0.45))
    rim = bpy.context.active_object
    rim.name = "SM_HimyarShield_Rim"
    rim.rotation_euler = (math.radians(90), 0, 0)
    rim.data.materials.append(bronze)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=(0, -0.02, 0.45))
    boss = bpy.context.active_object
    boss.name = "SM_HimyarShield_Boss"
    boss.scale = (1.0, 0.45, 1.0)
    boss.data.materials.append(bronze)

    export_and_preview("armor_shield", target_loc=(0, 0, 0.45), cam_loc=(1.4, -1.8, 0.8))


def build_palace_gate():
    clear_scene()
    stone = make_pbr_mat("Yemeni_Sandstone", (0.62, 0.49, 0.34), metallic=0.0, roughness=0.88)
    wood = make_pbr_mat("Gate_Hardwood", (0.24, 0.13, 0.06), metallic=0.0, roughness=0.70)
    bronze = make_pbr_mat("Bronze_Band", (0.58, 0.42, 0.18), metallic=0.85, roughness=0.38)

    for x in (-1.8, 1.8):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, 0, 2.2))
        p = bpy.context.active_object
        p.name = f"SM_PalaceGate_Pillar_{'L' if x < 0 else 'R'}"
        p.scale = (0.55, 0.65, 2.2)
        p.data.materials.append(stone)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 4.4))
    lintel = bpy.context.active_object
    lintel.name = "SM_PalaceGate_Lintel"
    lintel.scale = (2.6, 0.72, 0.45)
    lintel.data.materials.append(stone)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.05, 1.95))
    door = bpy.context.active_object
    door.name = "SM_PalaceGate_Door"
    door.scale = (1.3, 0.12, 1.95)
    door.data.materials.append(wood)

    for z in (1.0, 2.8):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.09, z))
        band = bpy.context.active_object
        band.name = f"SM_PalaceGate_Band_{int(z)}"
        band.scale = (1.28, 0.03, 0.10)
        band.data.materials.append(bronze)

    export_and_preview("palace_gate", target_loc=(0, 0, 2.2), cam_loc=(6.5, -8.5, 4.2))


def build_yemeni_column_base():
    clear_scene()
    stone = make_pbr_mat("Yemeni_Limestone", (0.72, 0.62, 0.48), metallic=0.0, roughness=0.82)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.2))
    base = bpy.context.active_object
    base.name = "SM_YemeniColumn_Base"
    base.scale = (0.52, 0.52, 0.2)
    base.data.materials.append(stone)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 1.85))
    shaft = bpy.context.active_object
    shaft.name = "SM_YemeniColumn_Shaft"
    shaft.scale = (0.30, 0.30, 1.50)
    shaft.data.materials.append(stone)

    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 3.5))
    cap = bpy.context.active_object
    cap.name = "SM_YemeniColumn_Capital"
    cap.scale = (0.48, 0.48, 0.22)
    cap.data.materials.append(stone)

    export_and_preview("yemeni_column_base", target_loc=(0, 0, 1.8), cam_loc=(4.5, -5.0, 2.8))


def build_badia_tent():
    clear_scene()
    fabric = make_pbr_mat("Badia_Tent_Fabric", (0.20, 0.15, 0.11), metallic=0.0, roughness=0.95)
    wood = make_pbr_mat("Tent_Pole_Wood", (0.34, 0.21, 0.10), metallic=0.0, roughness=0.80)

    bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=2.6, radius2=0.25, depth=2.1, location=(0, 0, 1.05))
    canopy = bpy.context.active_object
    canopy.name = "SM_BadiaTent_Canopy"
    canopy.rotation_euler = (0, 0, math.radians(45))
    canopy.scale = (1.35, 1.0, 1.0)
    canopy.data.materials.append(fabric)

    bpy.ops.mesh.primitive_cylinder_add(radius=0.07, depth=2.3, location=(0, 0, 1.15))
    pole = bpy.context.active_object
    pole.name = "SM_BadiaTent_CenterPole"
    pole.data.materials.append(wood)

    export_and_preview("badia_tent", target_loc=(0, 0, 1.0), cam_loc=(6.2, -6.2, 3.4))


def build_training_yard_props():
    clear_scene()
    wood = make_pbr_mat("Training_Wood", (0.40, 0.26, 0.13), metallic=0.0, roughness=0.80)
    straw = make_pbr_mat("Training_Straw", (0.68, 0.56, 0.28), metallic=0.0, roughness=0.95)

    # Training dummy post
    bpy.ops.mesh.primitive_cylinder_add(radius=0.09, depth=1.8, location=(0, 0, 0.9))
    post = bpy.context.active_object
    post.name = "SM_TrainingDummy_Post"
    post.data.materials.append(wood)

    # Crossbar arms
    bpy.ops.mesh.primitive_cylinder_add(radius=0.055, depth=1.1, location=(0, 0, 1.35))
    arms = bpy.context.active_object
    arms.name = "SM_TrainingDummy_Arms"
    arms.rotation_euler = (0, math.radians(90), 0)
    arms.data.materials.append(wood)

    # Torso wrap
    bpy.ops.mesh.primitive_cylinder_add(radius=0.22, depth=0.65, location=(0, 0, 1.25))
    torso = bpy.context.active_object
    torso.name = "SM_TrainingDummy_Torso"
    torso.data.materials.append(straw)

    export_and_preview("training_yard_props", target_loc=(0, 0, 1.0), cam_loc=(3.2, -3.5, 2.0))


if __name__ == "__main__":
    build_prince_sword_scabbard()
    build_armor_shield()
    build_palace_gate()
    build_yemeni_column_base()
    build_badia_tent()
    build_training_yard_props()
    print("[PIPELINE] All 6 base assets generated successfully.")
