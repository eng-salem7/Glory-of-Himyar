"""
Glory of Himyar (مجد حِمير) — v0.2 Showcase Pipeline (Blender 4.0.2 CPU)
1. Builds a clean UE5-named humanoid armature (Root -> Pelvis -> Spine -> Chest -> Neck -> Head,
   arms + 5-finger bone chains, legs + toes, Weapon_R socket).
2. Builds a proportional Prince Tubba prototype mesh parented to the armature (NOT final sculpted art).
3. Authors sample keyframed Idle & LightAttack actions to validate deformation pipeline.
4. Assembles the Palace Courtyard Sunrise scene with the upgraded gate, columns, shield,
   royal banners, training dummy, and warm Cycles CPU sunrise lighting.
"""
import os
import math
import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SCENES_DIR = os.path.join(ROOT, "Assets", "Scenes")
PREVIEWS_DIR = os.path.join(ROOT, "Assets", "Previews")
MODELS_DIR = os.path.join(ROOT, "Assets", "Models")
os.makedirs(SCENES_DIR, exist_ok=True)
os.makedirs(PREVIEWS_DIR, exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, color, metallic=0.0, roughness=0.6):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
    return mat


def create_ue5_armature(name="SK_PrinceTubba_Armature"):
    arm_data = bpy.data.armatures.new(name)
    arm_obj = bpy.data.objects.new(name, arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    eb = arm_data.edit_bones

    def add_bone(bname, head, tail, parent=None):
        b = eb.new(bname)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = eb[parent]
        return b

    # Core spine
    add_bone("Root", (0, 0, 0.0), (0, 0, 0.15))
    add_bone("Pelvis", (0, 0, 0.92), (0, 0, 1.06), "Root")
    add_bone("Spine", (0, 0, 1.06), (0, 0, 1.24), "Pelvis")
    add_bone("Chest", (0, 0, 1.24), (0, 0, 1.48), "Spine")
    add_bone("Neck", (0, 0, 1.48), (0, 0, 1.58), "Chest")
    add_bone("Head", (0, 0, 1.58), (0, 0, 1.80), "Neck")

    # Arms + 5 finger bones per hand
    for side, sx in (("L", 1.0), ("R", -1.0)):
        add_bone(f"Clavicle_{side}", (0.04 * sx, 0, 1.44), (0.18 * sx, 0, 1.44), "Chest")
        add_bone(f"UpperArm_{side}", (0.18 * sx, 0, 1.44), (0.46 * sx, 0, 1.38), f"Clavicle_{side}")
        add_bone(f"Forearm_{side}", (0.46 * sx, 0, 1.38), (0.72 * sx, 0, 1.34), f"UpperArm_{side}")
        add_bone(f"Hand_{side}", (0.72 * sx, 0, 1.34), (0.80 * sx, 0, 1.34), f"Forearm_{side}")
        for idx, (fname, dy) in enumerate([("Thumb", -0.03), ("Index", -0.015), ("Middle", 0.0), ("Ring", 0.015), ("Pinky", 0.03)]):
            add_bone(
                f"{fname}_{side}",
                (0.80 * sx, dy, 1.34),
                (0.86 * sx, dy, 1.335),
                f"Hand_{side}",
            )
        if side == "R":
            add_bone("Weapon_R", (0.78 * sx, -0.02, 1.34), (0.78 * sx, -0.15, 1.34), "Hand_R")

    # Legs + Toes
    for side, sx in (("L", 1.0), ("R", -1.0)):
        add_bone(f"Thigh_{side}", (0.10 * sx, 0, 0.92), (0.10 * sx, 0, 0.48), "Pelvis")
        add_bone(f"Calf_{side}", (0.10 * sx, 0, 0.48), (0.10 * sx, 0, 0.08), f"Thigh_{side}")
        add_bone(f"Foot_{side}", (0.10 * sx, 0, 0.08), (0.10 * sx, -0.16, 0.02), f"Calf_{side}")
        add_bone(f"Toe_{side}", (0.10 * sx, -0.16, 0.02), (0.10 * sx, -0.24, 0.01), f"Foot_{side}")

    bpy.ops.object.mode_set(mode="OBJECT")
    print(f"[RIG] Created {name} with {len(arm_data.bones)} bones (UE5-named hierarchy + 5 fingers/hand).")
    return arm_obj


def add_part(name, prim, loc, scale, mat, rot=(0, 0, 0)):
    if prim == "cube":
        bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    elif prim == "cyl":
        bpy.ops.mesh.primitive_cylinder_add(radius=0.5, depth=1.0, location=loc, rotation=rot)
    elif prim == "sphere":
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=loc, rotation=rot)
    elif prim == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.5, depth=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj.data.materials.append(mat)
    return obj


def build_prince_tubba_prototype(arm_obj):
    skin = make_mat("Tubba_Skin", (0.58, 0.38, 0.25), roughness=0.55)
    tunic = make_mat("Tubba_RoyalTunic", (0.55, 0.12, 0.10), roughness=0.78)
    gold = make_mat("Tubba_GoldTrim", (0.82, 0.62, 0.24), metallic=0.9, roughness=0.28)
    leather = make_mat("Tubba_LeatherArmor", (0.20, 0.11, 0.06), roughness=0.68)
    steel = make_mat("Tubba_SwordSteel", (0.76, 0.78, 0.82), metallic=0.96, roughness=0.20)

    parts = [
        add_part("SK_Tubba_Torso", "cube", (0, 0, 1.24), (0.36, 0.22, 0.44), tunic),
        add_part("SK_Tubba_ChestArmor", "cube", (0, -0.01, 1.32), (0.38, 0.24, 0.26), leather),
        add_part("SK_Tubba_Belt", "cube", (0, 0, 1.00), (0.34, 0.22, 0.08), gold),
        add_part("SK_Tubba_Head", "sphere", (0, 0, 1.66), (0.21, 0.23, 0.26), skin),
        add_part("SK_Tubba_CrownBand", "cyl", (0, 0, 1.74), (0.22, 0.24, 0.045), gold),
        add_part("SK_Tubba_Arm_L", "cyl", (0.28, 0, 1.28), (0.09, 0.09, 0.38), tunic, (0, math.radians(22), 0)),
        add_part("SK_Tubba_Arm_R", "cyl", (-0.28, 0, 1.28), (0.09, 0.09, 0.38), tunic, (0, math.radians(-22), 0)),
        add_part("SK_Tubba_Leg_L", "cyl", (0.10, 0, 0.48), (0.12, 0.12, 0.90), leather),
        add_part("SK_Tubba_Leg_R", "cyl", (-0.10, 0, 0.48), (0.12, 0.12, 0.90), leather),
        # Held royal sword in right hand
        add_part("SM_Tubba_RoyalSword_Blade", "cube", (-0.42, -0.35, 1.15), (0.035, 0.01, 0.85), steel, (math.radians(55), 0, 0)),
        add_part("SM_Tubba_RoyalSword_Guard", "cube", (-0.42, -0.05, 1.00), (0.16, 0.025, 0.025), gold, (math.radians(55), 0, 0)),
    ]
    for p in parts:
        p.parent = arm_obj


def author_sample_animations(arm_obj):
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")
    action = bpy.data.actions.new(name="A_Tubba_LightAttack_Proto")
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = action

    chest = arm_obj.pose.bones.get("Chest")
    r_arm = arm_obj.pose.bones.get("UpperArm_R")
    if chest and r_arm:
        chest.rotation_mode = "XYZ"
        r_arm.rotation_mode = "XYZ"
        # Idle frame 1
        chest.rotation_euler = (0, 0, 0)
        r_arm.rotation_euler = (0, 0, 0)
        chest.keyframe_insert(data_path="rotation_euler", frame=1)
        r_arm.keyframe_insert(data_path="rotation_euler", frame=1)
        # Windup frame 12
        chest.rotation_euler = (0, 0, math.radians(-18))
        r_arm.rotation_euler = (math.radians(-45), 0, math.radians(20))
        chest.keyframe_insert(data_path="rotation_euler", frame=12)
        r_arm.keyframe_insert(data_path="rotation_euler", frame=12)
        # Strike frame 20
        chest.rotation_euler = (math.radians(10), 0, math.radians(22))
        r_arm.rotation_euler = (math.radians(55), 0, math.radians(-15))
        chest.keyframe_insert(data_path="rotation_euler", frame=20)
        r_arm.keyframe_insert(data_path="rotation_euler", frame=20)

    bpy.ops.object.mode_set(mode="OBJECT")
    print("[ANIM] Authored prototype action A_Tubba_LightAttack_Proto (frames 1, 12, 20).")


def build_courtyard_sunrise_scene():
    clear_scene()
    sand = make_mat("Yemeni_Sand", (0.76, 0.58, 0.36), roughness=0.95)
    stone = make_mat("Yemeni_Sandstone", (0.60, 0.46, 0.31), roughness=0.88)
    wood = make_mat("Palace_CedarWood", (0.25, 0.13, 0.06), roughness=0.72)
    banner_red = make_mat("Royal_Banner_Crimson", (0.58, 0.10, 0.09), roughness=0.82)
    gold = make_mat("Royal_Gold", (0.80, 0.60, 0.22), metallic=0.88, roughness=0.30)

    # Ground plane
    add_part("ENV_Courtyard_Floor", "cube", (0, 0, -0.05), (28, 28, 0.1), sand)

    # Palace Gate in background
    add_part("ENV_Gate_Pillar_L", "cube", (-2.2, 6.0, 2.5), (1.1, 1.2, 5.0), stone)
    add_part("ENV_Gate_Pillar_R", "cube", (2.2, 6.0, 2.5), (1.1, 1.2, 5.0), stone)
    add_part("ENV_Gate_Lintel", "cube", (0, 6.0, 5.2), (6.0, 1.4, 0.9), stone)
    add_part("ENV_Gate_Door", "cube", (0, 6.05, 2.2), (3.1, 0.22, 4.4), wood)

    # Yemeni columns flanking the courtyard
    for x in (-5.0, 5.0):
        for y in (1.5, 4.5):
            add_part(f"ENV_Column_Base_{x}_{y}", "cube", (x, y, 0.25), (0.9, 0.9, 0.5), stone)
            add_part(f"ENV_Column_Shaft_{x}_{y}", "cube", (x, y, 2.1), (0.55, 0.55, 3.2), stone)
            add_part(f"ENV_Column_Cap_{x}_{y}", "cube", (x, y, 3.85), (0.85, 0.85, 0.35), stone)

    # Royal banners
    for x in (-3.6, 3.6):
        add_part(f"ENV_Banner_Pole_{x}", "cyl", (x, 5.0, 2.6), (0.08, 0.08, 5.2), wood)
        add_part(f"ENV_Banner_Cloth_{x}", "cube", (x, 4.88, 3.4), (0.65, 0.04, 1.8), banner_red)
        add_part(f"ENV_Banner_Emblem_{x}", "sphere", (x, 4.85, 3.6), (0.28, 0.06, 0.28), gold)

    # Training dummy
    add_part("ENV_TrainingDummy_Post", "cyl", (2.6, 0.8, 0.9), (0.16, 0.16, 1.8), wood)
    add_part("ENV_TrainingDummy_Arms", "cyl", (2.6, 0.8, 1.35), (0.10, 0.10, 1.1), wood, (0, math.radians(90), 0))

    # Prince Tubba with UE5-named rig
    arm = create_ue5_armature()
    build_prince_tubba_prototype(arm)
    author_sample_animations(arm)

    # Sunrise lighting & Cycles CPU render
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 768
    scene.render.resolution_y = 432
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("HimyarSunriseWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.78, 0.45, 0.22, 1.0)
        bg.inputs["Strength"].default_value = 0.75

    bpy.ops.object.light_add(type="SUN", location=(-8, 10, 4))
    sun = bpy.context.active_object
    sun.data.energy = 4.5
    sun.data.color = (1.0, 0.72, 0.42)
    sun.rotation_euler = (math.radians(72), 0, math.radians(-38))

    bpy.ops.object.camera_add(location=(0.6, -5.8, 2.2))
    cam = bpy.context.active_object
    cam.rotation_euler = (Vector((0, 2.0, 1.5)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    blend_path = os.path.join(SCENES_DIR, "palace_courtyard_sunrise.blend")
    png_path = os.path.join(PREVIEWS_DIR, "palace_courtyard_sunrise.png")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    scene.render.filepath = png_path
    bpy.ops.render.render(write_still=True)
    print(f"[SCENE] Saved {blend_path} and rendered {png_path}")


if __name__ == "__main__":
    build_courtyard_sunrise_scene()
