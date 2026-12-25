"""
Glory of Himyar — v0.2.6 Deformed-Mesh Geometry, Mantle & Sword Grip Validation
Uses evaluated_get(depsgraph) deformed meshes across animation frames.
"""
import os
import json
import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BLEND_PATH = os.path.join(ROOT, "Assets", "Characters", "PrinceTubba", "PrinceTubba_v026.blend")
OUT_JSON = os.path.join(ROOT, "Documentation", "VALIDATION_v0.2.6.json")


def eval_world_verts(obj, dg, vgroup_name=None, min_w=0.4):
    ev = obj.evaluated_get(dg).to_mesh()
    mw = obj.matrix_world
    vg_idx = obj.vertex_groups[vgroup_name].index if (vgroup_name and vgroup_name in obj.vertex_groups) else None
    pts = []
    for v in ev.vertices:
        if vg_idx is not None:
            w = next((g.weight for g in v.groups if g.group == vg_idx), 0.0)
            if w < min_w:
                continue
        pts.append(mw @ v.co)
    obj.evaluated_get(dg).to_mesh_clear()
    return pts


def min_dist_sets(pts_a, pts_b):
    best = 1e9
    for a in pts_a:
        for b in pts_b:
            d = (a - b).length
            if d < best:
                best = d
    return best


def surface_min_dist(obj, dg, world_pts):
    ev_obj = obj.evaluated_get(dg)
    inv_m = ev_obj.matrix_world.inverted()
    mw = ev_obj.matrix_world
    best = 1e9
    for wp in world_pts:
        lp = inv_m @ wp
        ok, loc, _, _ = ev_obj.closest_point_on_mesh(lp)
        if ok:
            d = ((mw @ loc) - wp).length
            if d < best:
                best = d
    return best


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    rig = bpy.data.objects.get("SK_PrinceTubba_Rig")
    body = bpy.data.objects.get("SK_PrinceTubba_Body")
    grip = bpy.data.objects.get("Tubba_HimyarSword_Grip")
    guard = bpy.data.objects.get("Tubba_HimyarSword_Guard")
    sword_root = bpy.data.objects.get("Tubba_HimyarSword_Root")
    mantle = bpy.data.objects.get("Tubba_RoyalMantle")
    tunic = bpy.data.objects.get("Tubba_LinenTunic")

    report = {
        "bones_count": len(rig.data.bones) if rig else 0,
        "materials_count": len(bpy.data.materials),
        "issues": [],
        "mantle_attachment": {},
        "sword_grip_deformed": {},
        "frame_by_frame_drift": {},
    }

    # 1. Check UVs & unweighted verts on all meshes
    for o in bpy.data.objects:
        if o.type != "MESH":
            continue
        if len(o.data.uv_layers) == 0:
            report["issues"].append(f"Missing UV: {o.name}")
        if any(m.type == "ARMATURE" for m in o.modifiers):
            unw = sum(1 for v in o.data.vertices if sum(g.weight for g in v.groups) < 0.01)
            if unw > 0:
                report["issues"].append(f"Unweighted verts ({unw}) in {o.name}")

    # 2. Check Mantle attachment on deformed mesh at frame 1
    dg = bpy.context.evaluated_depsgraph_get()
    if mantle and tunic:
        m_pts = [p for p in eval_world_verts(mantle, dg) if p.z >= 1.25]
        t_pts = [p for p in eval_world_verts(tunic, dg) if p.z >= 1.22]
        md = min_dist_sets(m_pts[::3], t_pts[::3]) if (m_pts and t_pts) else 999.0
        report["mantle_attachment"]["top_min_dist_m"] = round(md, 4)
        if md > 0.03:
            report["issues"].append(f"Floating mantle top distance: {md:.4f}m")

    # 3. Deformed-mesh Sword Grip surface contact tests across poses
    if rig and body and grip and guard and sword_root:
        for fr, label in [(1, "Idle"), (180, "Light_Attack"), (230, "Heavy_Attack"), (264, "Block")]:
            bpy.context.scene.frame_set(fr)
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            palm_pts = eval_world_verts(body, dg, "hand_r", 0.35)
            idx_pts = eval_world_verts(body, dg, "index_02_r", 0.35) + eval_world_verts(body, dg, "index_03_r", 0.35)
            mid_pts = eval_world_verts(body, dg, "middle_02_r", 0.35) + eval_world_verts(body, dg, "middle_03_r", 0.35)
            rng_pts = eval_world_verts(body, dg, "ring_02_r", 0.35) + eval_world_verts(body, dg, "ring_03_r", 0.35)
            pnk_pts = eval_world_verts(body, dg, "pinky_02_r", 0.35) + eval_world_verts(body, dg, "pinky_03_r", 0.35)
            thm_pts = eval_world_verts(body, dg, "thumb_02_r", 0.35)

            palm_d = surface_min_dist(grip, dg, palm_pts) if palm_pts else 999.0
            finger_d = max(
                surface_min_dist(grip, dg, idx_pts) if idx_pts else 999.0,
                surface_min_dist(grip, dg, mid_pts) if mid_pts else 999.0,
                surface_min_dist(grip, dg, rng_pts) if rng_pts else 999.0,
                surface_min_dist(grip, dg, pnk_pts) if pnk_pts else 999.0,
            )
            thumb_d = surface_min_dist(grip, dg, thm_pts) if thm_pts else 999.0
            guard_idx_d = surface_min_dist(guard, dg, idx_pts) if idx_pts else 999.0

            p_idx = rig.matrix_world @ rig.pose.bones["index_01_r"].head
            p_pnk = rig.matrix_world @ rig.pose.bones["pinky_01_r"].head
            grip_axis = (p_idx - p_pnk).normalized()
            sword_z = (sword_root.matrix_world.to_3x3() @ Vector((0, 0, 1))).normalized()
            axis_dot = round(abs(grip_axis.dot(sword_z)), 4)

            report["sword_grip_deformed"][label] = {
                "palm_contact_m": round(palm_d, 4),
                "max_finger_dist_m": round(finger_d, 4),
                "thumb_opposition_m": round(thumb_d, 4),
                "guard_index_clearance_m": round(guard_idx_d, 4),
                "grip_axis_alignment": axis_dot,
            }
            if palm_d > 0.025:
                report["issues"].append(f"Palm gap at {label}: {palm_d:.4f}m")
            if finger_d > 0.025:
                report["issues"].append(f"Finger gap at {label}: {finger_d:.4f}m")
            if axis_dot < 0.85:
                report["issues"].append(f"Grip axis misalignment at {label}: {axis_dot}")

        # 4. Frame-by-frame weapon relative transform drift across 1..360
        bpy.context.scene.frame_set(1)
        bpy.context.view_layer.update()
        hand_m0 = rig.matrix_world @ rig.pose.bones["hand_r"].matrix
        rel0 = hand_m0.inverted() @ sword_root.matrix_world
        max_drift = 0.0
        for f in range(1, 361, 3):
            bpy.context.scene.frame_set(f)
            bpy.context.view_layer.update()
            hm = rig.matrix_world @ rig.pose.bones["hand_r"].matrix
            rel = hm.inverted() @ sword_root.matrix_world
            d = (rel.translation - rel0.translation).length
            if d > max_drift:
                max_drift = d
        report["frame_by_frame_drift"] = {"frames_checked": 120, "max_drift_m": round(max_drift, 5)}
        if max_drift > 0.005:
            report["issues"].append(f"Frame-by-frame weapon drift: {max_drift:.5f}m")

    report["passed"] = len(report["issues"]) == 0
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("[VALIDATION_V026]", json.dumps(report))


if __name__ == "__main__":
    main()
