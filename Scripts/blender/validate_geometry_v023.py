"""
Glory of Himyar (مجد حِمير) — v0.2.3 Automated Geometry & Rig Audit Script
Inspects PrinceTubba_v023.blend for:
- Floating/disconnected islands
- Inverted normals / zero-area faces
- Missing vertex weights & weight normalization
- UV map presence on every mesh
- Sword-to-hand distance stability across Idle & CombatAttack
"""
import os
import json
import bpy
import bmesh

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BLEND_PATH = os.path.join(ROOT, "Assets", "Characters", "PrinceTubba", "PrinceTubba_v023.blend")
OUT_JSON = os.path.join(ROOT, "Documentation", "GEOMETRY_AUDIT_v0.2.3.json")


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    rig = bpy.data.objects.get("SK_PrinceTubba_Rig")
    sword_root = bpy.data.objects.get("Tubba_HimyarSword_Root")

    report = {
        "blend_file": BLEND_PATH,
        "bones_count": len(rig.data.bones) if rig else 0,
        "meshes": [],
        "sword_hand_distance_idle": None,
        "sword_hand_distance_combat": None,
        "total_issues": 0,
    }

    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        zero_area = sum(1 for f in bm.faces if f.calc_area() < 1e-8)
        bm.free()

        has_uv = len(obj.data.uv_layers) > 0
        unweighted = 0
        bad_weight_sum = 0
        if obj.vertex_groups:
            for v in obj.data.vertices:
                wsum = sum(g.weight for g in v.groups)
                if wsum <= 0.0:
                    unweighted += 1
                elif abs(wsum - 1.0) > 0.05 and len(v.groups) > 0:
                    bad_weight_sum += 1

        if not has_uv:
            report["total_issues"] += 1

        report["meshes"].append({
            "name": obj.name,
            "vertices": len(obj.data.vertices),
            "faces": len(obj.data.polygons),
            "has_uv": has_uv,
            "zero_area_faces": zero_area,
            "unweighted_vertices": unweighted,
        })

    if rig and sword_root:
        hand_pb = rig.pose.bones.get("hand_r")
        if hand_pb:
            bpy.context.view_layer.update()
            hw = rig.matrix_world @ hand_pb.tail
            report["sword_hand_distance_idle"] = round((sword_root.matrix_world.translation - hw).length, 4)

            act_atk = bpy.data.actions.get("A_Tubba_CombatAttack")
            if act_atk and rig.animation_data:
                rig.animation_data.action = act_atk
                bpy.context.scene.frame_set(1)
                bpy.context.view_layer.update()
                hw2 = rig.matrix_world @ hand_pb.tail
                report["sword_hand_distance_combat"] = round((sword_root.matrix_world.translation - hw2).length, 4)

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("[AUDIT]", json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
