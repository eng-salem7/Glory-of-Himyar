# التقرير الهندسي للإصدار v0.2.7 — التحول الاستراتيجي إلى الشخصيات وحركات Motion Capture الجاهزة (Glory of Himyar)

**الاستوديو:** Yemen Games Studio  
**الفرع:** `dev/v0.2.7`  
**الميزانية:** 0 دولار  
**المحرك المستهدف:** Unreal Engine 5 (لم يتغير)  
**المنصة المستهدفة:** Android

---

## 1. ملخص التحول الاستراتيجي المنفذ
تنفيذًا لقرار المهندس سالم:
- تم **إيقاف بناء الملابس والشخصيات والحركات من الصفر أو بالأشكال البدائية**.
- تم الاحتفاظ بـ `dev/v0.2.6` دون حذف.
- تم البحث الفعلي في المصادر المفتوحة والتجارية وتوثيق **10 مرشحين** مع التراخيص في [ASSET_LICENSES.md](ASSET_LICENSES.md).
- تم تنزيل ودمج **3 شخصيات جاهزة متباينة** و**43 ملف Motion Capture (CMU BVH)** عبر هيكل عظمي موحد (`SK_Himyar_UnifiedRig` — `54` عظمة متوافقة مع UE5).

---

## 2. الشخصيات الثلاث المنفذة وإحصائياتها (`MODEL_STATS_v0.2.7.json`)
| الشخصية | الدور | الأصول الجاهزة المستخدمة | المثلثات | الخامات | العظام | الحركات المعاد توجيهها |
|---|---|---|---|---|---|---|
| **PrinceTubba** | البطل الرئيسي (18 سنة) | MakeHuman CC0 + `drednicolson_asymmetric_tunic_and_sash` (CC-BY) + `shoes03` + `joepal_crude_sword` (CC0) | **47,752** | 16 | 54 | **18 حركة CMU** |
| **HimyarGuard** | جندي الحراسة الحميري | MakeHuman CC0 + Tunic برونزي صحراوي + `rehmanpolanski_beard_viking` + `shoes02` + `joepal_crude_sword` | **52,704** | 17 | 54 | **6 حركات أساسية** (هيكل موحد) |
| **EnemyWarrior** | العدو المحارب | MakeHuman CC0 + Tunic فحمي داكن + `ponytail01` + `grinsegold_beard_sigmund_wip` + `culturalibre_war_hammer` | **51,718** | 17 | 54 | **6 حركات أساسية** (هيكل موحد) |

> **ملاحظة أداء أندرويد:** جميع الشخصيات الثلاث تقع مباشرة ضمن نطاق `45,000–65,000` مثلثًا لـ `LOD0` دون الحاجة لتشويه الشبكة!

---

## 3. مكتبة حركات Motion Capture الجاهزة (43 ملف CMU BVH)
تم تنزيل **43 ملف BVH** من `CMU Graphics Lab Mocap` (`Assets/ReadyMade/Animations/CMU_BVH/`) تغطي:
- **Idle / Wait:** `137_28`, `137_41`, `140_06`, `140_07`, `141_20`
- **Walk / Run / Injured:** `07_01`, `07_12`, `08_05`, `09_01`, `09_02`, `02_03`, `139_19` (مشية المصاب)
- **Swordplay & Combat:** `02_07`, `02_08`, `02_09` (مبارزة سيوف)، `02_05`, `13_17` (صد)، `14_01`, `86_04`, `135_04`, `141_14`
- **Dodge / Roll / Crouch / Jump:** `02_04`, `128_11`, `131_05`, `134_01`, `136_09`, `136_11`, `139_09`, `139_11`, `139_14`, `69_48`, `69_49`
- **Knockdown / Get Up / Climb / Sit / Talk:** `90_16`, `90_18`, `139_16`, `139_18`, `140_01`, `01_02`, `86_13`, `13_01`, `143_18`, `18_08`, `18_10`

---

## 4. الأدلة البصرية والفيديوهات المنتجة
- **صور كل شخصية (5 زوايا لكل شخصية):** `Front`, `Back`, `Side`, `Face`, `Combat` داخل `Assets/Previews/v027/`.
- **لوحة التجميع والمقارنة:** `v027_Contact_Sheet.png` و`v027_Top3_Comparison.png`.
- **فيديوهات MP4 (`Assets/Previews/v027/videos/`):**
  - `PrinceTubba_Turntable.mp4`
  - `HimyarGuard_Turntable.mp4`
  - `EnemyWarrior_Turntable.mp4`
  - `Combat_30s_Showcase.mp4` (30 ثانية من حركات القتال والمشي والجري والصد والمراوغة)
  - `Duel_Tubba_vs_Enemy.mp4` (مبارزة حية بين الأمير تُبّع والعدو المحارب)

---

## 5. الأصول التي تحتاج تدخل المهندس سالم (تسجيل دخول / موافقة EULA)
موثقة بروابطها المباشرة في القسم 4 من [ASSET_LICENSES.md](ASSET_LICENSES.md):
- **Mixamo** (`https://www.mixamo.com`): تنزيل `Sword and Shield Pack` بصيغة `FBX for Unreal`.
- **Fab** (`https://www.fab.com`): قبول EULA وإضافة حزم UE5 المجانية محليًا.
- **Sketchfab** (حساب مجاني): `Kimber Desert Warrior` و`Armored King` (CC-BY).
- **ActorCore** (`https://actorcore.reallusion.com`): حزم الحركة المجانية.

---

## 6. القيود الصادقة
- لا يتوفر `UnrealEditor` أو `GPU` أو `Android NDK` في هذه البيئة السحابية، لذا فإن خطوات `IK Rig` و`Control Rig Foot/Hand IK` و`Animation Blueprint` موثقة جاهزة للتنفيذ في [UE5_COMPATIBILITY_REPORT_v0.2.7.md](UE5_COMPATIBILITY_REPORT_v0.2.7.md) ولم تُختبر تشغيليًا داخل المحرك بعد.
