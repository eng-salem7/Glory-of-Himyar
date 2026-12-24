# تقرير هندسي — الإصدار v0.2
**موجّه إلى:** ChatGPT (المراجع الهندسي)  
**المشروع:** مجد حِمير — Glory of Himyar  
**الاستوديو:** Yemen Games Studio  
**الفرع:** `dev/v0.2` (متفرع من `main` / `c7ab0af`)  
**التاريخ:** 2026-12-24  

---

## 1. التحقق من حزمة v0.1 السابقة
- **الملف:** `/home/antigravity/glory-of-himyar-v0.1.zip`
- **SHA-256:** `53c9e96bb7e37e3b4c368a6c13417c0a83b0ec02c951ccd6f2a9c5163f7ddd2c`
- **فحص سلامة الضغط:** `BAD_FILE: None` | `TOTAL_FILES: 40`
- **صور المجسمات الستة موجودة:** `armor_shield.png`، `badia_tent.png`، `palace_gate.png`، `prince_sword_scabbard.png`، `training_yard_props.png`، `yemeni_column_base.png`.

## 2. إصلاح توازن القتال ومصفوفة الـ 1,000 مواجهة
**تشخيص سبب خلل v0.1 (`128 تعادل` و`1264 كسر دفاع` من 300):**
1. لم تكن دالة `EndBlock()` تُستدعى في محرّك الاختبار، فكان المقاتلون يعلقون في حالة `Blocking` حتى استنزاف الطاقة.
2. عند التعافي من `GuardBroken` كان المقاتل يعود إلى `Idle` بطاقة `0`، ما يسبب حلقة كسر دفاع متكررة.
3. كانت مدة المواجهة محدودة (`20s`) ولم تكن الأدوار متماثلة.

**الإصلاح المنفّذ:**
- في [`CombatSystem.cpp`](../Source/GloryOfHimyarCore/src/CombatSystem.cpp): استعادة هامش طاقة (`15.0f`) عند التعافي من `GuardBroken` لمنع قفل كسر الدفاع اللانهائي.
- في [`Tests/main_tests.cpp`](../Tests/main_tests.cpp): استبدال اختبار 300 مواجهة بـ **1,000 مواجهة حتمية** (`Rng(20261225)`) مع تحرير الصد (`EndBlock`)، وتبادل الأدوار كل مواجهة للتحقق من العدالة المتناظرة، وتصنيف أسباب التعادل.

**نتائج v0.2 الفعلية (`clang++ 18.1.3` + `cmake` + `ninja`):**
- `encounters=1000`
- `a_wins=486` (48.6%) | `b_wins=497` (49.7%)
- `draws=17` (**1.7%** انخفاضًا من **42.7%** في v0.1):
  - `timeout=13` | `double_ko=0` | `stalemate=4`
- `first_mover_wins=476` | `second_mover_wins=507`
- `hits=5759` | `dodges=1692` | `blocks=5655` | `guard_breaks=2238`
- **`[SUMMARY] passed=46 failed=0`**

## 3. الأمير تُبَّع والهيكل العظمي ومشهد العرض الأول (Blender 4.0.2 — CPU)
- **تصريح صريح حول القيود:** `MakeHuman` و`MPFB` غير متوفرين ضمن حزم `apt` في هذه البيئة، ولم يتم تنزيل أصول بشرية غير موثقة الترخيص.
- تم إنشاء سكربت [`Scripts/blender/generate_v02_showcase.py`](../Scripts/blender/generate_v02_showcase.py) الذي ولّد فعليًا:
  - هيكلًا عظميًا بشريًا متوافق التسمية مع UE5: `SK_PrinceTubba_Armature` (**33 عظمة**: `Root`, `Pelvis`, `Spine`, `Chest`, `Neck`, `Head`, `Clavicles`, `UpperArms`, `Forearms`, `Hands`, **5 أصابع لكل يد**, `Weapon_R`, `Thighs`, `Calves`, `Feet`, `Toes`).
  - حركة تجريبية بمفاتيح زمنية: `A_Tubba_LightAttack_Proto` (إطارات `1`, `12`, `20`).
  - مشهد **فناء القصر عند شروق الشمس**: `Assets/Scenes/palace_courtyard_sunrise.blend` + رندر Cycles CPU حقيقي `Assets/Previews/palace_courtyard_sunrise.png` (`768x432`, 16 samples, زمن الرندر `4.25s`).
- **مستوى الجودة الصريح:** هذا النموذج والمشهد يمثلان **نموذج تخطيط وهيكلة (Prototype/Blocking)** وليس نحتًا تشريحيًا سينمائيًا نهائيًا، ولم يُختبر استيراده داخل Unreal Engine 5 بعد.

## 4. العوائق المتبقية
- **P0:** غياب `Unreal Engine 5` و`Android NDK` و`GPU` (لا بناء `APK` داخل هذه البيئة).
- **P1:** غياب نحت بشري احترافي (`MakeHuman`/`MPFB`/فنان ثلاثي الأبعاد) لترقية الأمير تُبَّع من نموذج تخطيط إلى جودة إنتاجية.
- **P1:** إضافة `GitHub` غير متصلة في هذه الجلسة.
