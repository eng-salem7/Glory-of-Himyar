# Glory of Himyar — Asset Sources, Licenses & Historical Reference Audit (v0.2.5)

## 1. Software & Human Rigging Tools Audited
| Tool / Extension | Version | License | Source | Status in v0.2.5 |
|---|---|---|---|---|
| **Blender LTS** | 4.2.23 | GNU GPL v3 | https://download.blender.org/release/Blender4.2/ | Installed & active (Cycles CPU + OIDN) |
| **MPFB2 (MakeHuman Plugin for Blender)** | 2.0.18 | GNU AGPL v3 (output assets CC0) | https://github.com/makehumancommunity/mpfb2 | Installed & active (`bl_ext.user_default.mpfb`) |
| **MakeHuman System Assets** | 2023-05-20 | **CC0 1.0** | https://static.makehumancommunity.org/assets/assetpacks/index.html | Installed locally (`/home/antigravity/tools/mpfb_assets/`) |
| **MB-Lab / CharMorph** | Audited | AGPL v3 | GitHub (`animate1978/MB-Lab`, `Upliner/CharMorph`) | Audited: MB-Lab unmaintained; MPFB2 + MakeHuman CC0 chosen for UE5 game-engine rig compatibility & CC0 output |
| **Poly Haven Textures** | 1K PBR | **CC0 1.0** | https://polyhaven.com/textures | Downloaded & verified (`brown_leather`, `caban`, `metal_plate`, `blue_metal_plate`) |

---

## 2. Verified Assets Used in `PrinceTubba_v025`
| Asset / Component | Source | License | Usage in v0.2.5 |
|---|---|---|---|
| Base Human Body (`SK_PrinceTubba_Body`) | MakeHuman / MPFB2 (`HumanService.create_human`) | **CC0 1.0** | 18-year-old athletic Yemeni male mesh + `game_engine` UE5-compatible armature |
| Eyes (`high-poly`), Eyebrows (`eyebrow002`), Eyelashes (`eyelashes01`), Teeth (`teeth_base`) | MakeHuman System Assets | **CC0 1.0** | Realistic facial anatomy + 10 facial Shape Keys |
| Hair (`short02`) + Custom Scalp Cap | MakeHuman System Assets (`short02`) + procedural fitted scalp | **CC0 1.0** | Dark Yemeni warrior hair with zero scalp gaps |
| Skin Material (`young_caucasian_male2` adapted to Yemeni warm olive-bronze) | MakeHuman System Assets + procedural pore bump & roughness variation | **CC0 1.0** | Non-plastic multi-tone skin with pore normal micro-detail |
| Leather Armor, Belt, Bracers, Greaves, Boots, Scabbard Straps | Poly Haven `brown_leather` (`Diffuse`, `nor_gl`, `Rough`, `AO`) | **CC0 1.0** | Dark brown stitched & weathered leather PBR |
| Linen Tunic & Royal Crimson Mantle/Izar | Poly Haven `caban` (`Diffuse`, `nor_gl`, `Rough`, `AO`) | **CC0 1.0** | Woven fabric PBR (ivory linen + deep royal crimson) |
| Aged Bronze Buckles, Medallion, Trim & Sword Guard/Pommel | Poly Haven `metal_plate` (`Diffuse`, `nor_gl`, `Rough`, `AO`) | **CC0 1.0** | Desaturated & tinted warm aged bronze PBR (`Metallic=0.92`) |
| Steel Sword Blade | Poly Haven `metal_plate` (`Diffuse`, `nor_gl`, `Rough`, `AO`) | **CC0 1.0** | Forged steel blade (`Metallic=0.96`, bevelled edges & fuller) |

> **Redistribution Safety:** Zero paid, proprietary, or non-redistributable assets are included. All textures, meshes, and rigs are **CC0 1.0** or original procedural/Blender-simulated geometry authored for *Glory of Himyar*, safe for a public GitHub repository.

---

## 3. Historical & Archaeological Grounding (Himyarite Kingdom, 1st–6th Century CE)
### Documented Archaeological Elements
1. **Izar / Draped Lower Wrap (`Tubba_HimyarIzar`) & Sleeved Tunic:** South Arabian bronze and alabaster statues (e.g., Dhamar Ali Yahbur II, Qataban/Himyar reliefs) depict warriors and rulers wearing wrapped lower garments (*izar*/kilt) paired with a short- or mid-length tunic and broad waist belt.
2. **Broad Leather Waist Belt (`Tubba_HizamBelt`) & Side-Slung Sword:** Epigraphic reliefs from Zafar and Marib show broad waist belts supporting a straight double-edged blade or dagger at the hip.
3. **Bronze Sun/Crescent Medallion & Geometric Trim:** Sabaean and Himyarite royal iconography frequently features stylized solar/crescent discs and stepped architectural motifs cast in bronze.

### Artistic Interpretation for Combat Readability (Unreal Engine 5 / Mobile)
1. **Segmented Leather Cuirass (`Tubba_LeatherCuirass`) & Shoulder Straps:** Designed for clear third-person combat silhouette and clean arm articulation while preserving South Arabian bronze fastening aesthetics.
2. **Forearm Bracers (`Tubba_Bracer_L/R`) & Leg Greaves (`Tubba_Greave_L/R`):** Added for warrior protection and visual balance in mobile gameplay.
3. **Royal Crimson Mantle/Izar:** Deep crimson (`#4D0808` linear equivalent) chosen as the royal Himyarite accent color against ivory linen and dark brown leather.
