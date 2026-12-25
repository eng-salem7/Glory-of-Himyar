"""
Glory of Himyar — v0.2.5 Geometry, Rigging, UV & Combat Pose Validation Script
Checks PrinceTubba_v025.blend across Rest, Combat Idle, Heavy Attack, and Block poses.
"""
import os
import json
import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BLEND_PATH = os.path.join(ROOT, "Assets", "Characters", "PrinceTubba", "PrinceTubba_v025.blend")
OUT_JSON = os.path.join(ROOT, "Documentation", "VALIDATION_v0.2.5.json")


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    rig = bpy.data.objects.get("SK_PrinceTubba_Rig")
    body = bpy.data.objects.get("SK_PrinceTubba_Body")
    sword_root = bpy.data.objects.get("Tubba_HimyarSword_Root")

    report = {
        "blend_file": BLEND_PATH,
        "bones_count": len(rig.data.bones) if rig else 0,
        "shape_keys": [sk.name for sk in body.data.shape_keys.key_blocks] if (body and body.data.shape_keys) else [],
        "meshes": {},
        "sword_hand_distance_by_frame": {},
        "issues": [],
    }

    mesh_objs = [o for o in bpy.data.objects if o.type == "MESH"]
    for o in mesh_objs:
        has_uv = len(o.data.uv_layers) > 0
        unweighted = 0
        if any(m.type == "ARMATURE" for m in o.modifiers):
            for v in o.data.vertices:
                if sum(g.weight for g in v.groups) < 0.01:
                    unweighted += 1
        if not has_uv:
            report["issues"].append(f"Missing UV: {o.name}")
        if unweighted > 0:
            report["issues"].append(f"Unweighted verts ({unweighted}) in {o.name}")
        report["meshes"][o.name] = {
            "verts": len(o.data.vertices),
            "polys": len(o.data.polygons),
            "has_uv": has_uv,
            "unweighted_verts": unweighted,
            "materials": [s.material.name if s.material else None for s in o.material_slots],
        }

    # Check sword-to-hand distance across Idle (1), Combat Idle (126), Heavy Attack (230), Block (264)
    if rig and sword_root:
        for frame, label in [(1, "Idle"), (126, "Combat_Idle"), (230, "Heavy_Attack"), (264, "Block")]:
            bpy.context.scene.frame_set(frame)
            bpy.context.view_layer.update()
            p_idx = rig.matrix_world @ rig.pose.bones["index_01_r"].head
            p_pnk = rig.matrix_world @ rig.pose.bones["pinky_01_r"].head
            expected_grip = (p_idx + p_pnk) * 0.5
            actual_sword = sword_root.matrix_world.translation
            dist = (actual_sword - expected_grip).length
            report["sword_hand_distance_by_frame"][label] = round(dist, 4)
            if dist > 0.08:
                report["issues"].append(f"Sword drift at {label}: {dist:.4f}m")

    report["passed"] = len(report["issues"]) == 0
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("[VALIDATION_V025]", json.dumps({"passed": report["passed"], "issues": report["issues"], "sword_hand_distance_by_frame": report["sword_hand_distance_by_frame"]}))


if __name__ == "__main__":
    main()
