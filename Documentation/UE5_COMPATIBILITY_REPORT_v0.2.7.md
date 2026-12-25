# Glory of Himyar — Unreal Engine 5 & Skeleton Unification Report (v0.2.7)

## 1. Unified Reference Skeleton (`SK_Himyar_UnifiedRig`)
All 3 ready-made characters (`PrinceTubba_v027`, `HimyarGuard_v027`, `EnemyWarrior_v027`) share the **exact same 54-bone `game_engine` hierarchy**:
- **Root / Pelvis / Spine:** `root` -> `pelvis` -> `spine_01` -> `spine_02` -> `spine_03` -> `neck_01` -> `head`
- **Arms & Hands (Left/Right):** `clavicle_{l,r}` -> `upperarm_{l,r}` -> `lowerarm_{l,r}` -> `hand_{l,r}` + 15 finger bones per hand (`thumb_01..03`, `index_01..03`, `middle_01..03`, `ring_01..03`, `pinky_01..03`)
- **Legs (Left/Right):** `thigh_{l,r}` -> `calf_{l,r}` -> `foot_{l,r}` -> `ball_{l,r}`
- **Weapon Socket:** `Weapon_R` parented to `hand_r`

Because all 3 characters share identical bone names and rest orientations, **any CMU Mocap clip retargeted to `SK_Himyar_UnifiedRig` plays across Hero, Guard, and Enemy with zero re-authoring**.

---

## 2. Character Geometry, Material & Animation Stats (`MODEL_STATS_v0.2.7.json`)
| Character | Role | Triangles | Materials | Bones | Retargeted Clips | Exports |
|---|---|---|---|---|---|---|
| **PrinceTubba** | Hero (18yo Prince) | 47,752 | 16 | 54 | 18 CMU BVH clips | `.blend`, `.fbx`, `.glb` |
| **HimyarGuard** | Palace Guard | 52,704 | 17 | 54 | 6 core CMU BVH clips (shared rig) | `.blend`, `.fbx`, `.glb` |
| **EnemyWarrior** | Desert Raider | 51,718 | 17 | 54 | 6 core CMU BVH clips (shared rig) | `.blend`, `.fbx`, `.glb` |

*(Exact per-character counts are recorded in `Documentation/MODEL_STATS_v0.2.7.json`.)*

---

## 3. Unreal Engine 5 Integration Blueprint (Ready for Local UE5 Editor)
When imported into Unreal Engine 5 on a workstation with UE5 installed:
1. **FBX Import:** Import `PrinceTubba_v027.fbx` first to generate `SK_Himyar_UnifiedRig_Skeleton`; import `HimyarGuard_v027.fbx` and `EnemyWarrior_v027.fbx` assigning the **same `SK_Himyar_UnifiedRig_Skeleton`**.
2. **IK Rig & IK Retargeter:** Map `pelvis`, `spine_01..03`, `clavicle/upperarm/lowerarm/hand`, `thigh/calf/foot/ball` chains for sharing animations with UE5 Mannequin (`SK_Mannequin`) or Mixamo/Fab packs.
3. **Foot IK & Hand IK:** Enable UE5 Control Rig two-bone IK on `foot_l/foot_r` (ground trace) and `hand_r` (`Weapon_R` socket) to eliminate foot sliding on uneven terrain.
4. **Locomotion & Combat State Machine:**
   - **1D/2D Blend Space (`BS_Himyar_Locomotion`):** Blends `A_Idle` (`137_28.bvh`), `A_Walk` (`07_01.bvh`), `A_Run` (`09_01.bvh`), and `A_Injured_Walk` (`139_19.bvh`).
   - **Combat Montages (Upper/Full Body):** `A_Swordplay_Light` (`02_07.bvh`), `A_Swordplay_Heavy` (`02_08.bvh`), `A_Swordplay_Combo` (`02_09.bvh`), `A_Block_Guard` (`13_17.bvh`), `A_Dodge_Side` (`139_14.bvh`), `A_Counter_Strike` (`141_14.bvh`), `A_Knockdown_Fall` (`90_16.bvh`), `A_GetUp` (`139_16.bvh`).
   - **Root Motion:** Enable `EnableRootMotion` on attack, dodge, roll, and knockdown montages.

> **Honest Environment Disclosure:** `UnrealEditor` and `Android NDK` are NOT installed in this cloud Linux VM, so UE5 runtime playback, Control Rig Foot/Hand IK, and APK packaging have **not** been executed here and remain ready for local UE5 verification.
