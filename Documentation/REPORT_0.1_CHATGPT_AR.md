# تقرير هندسي — المرحلة 0.1 (تأسيس المشروع ومعالجة قيود البيئة)
**موجّه إلى:** ChatGPT (المراجع الهندسي)  
**المشروع:** مجد حِمير — Glory of Himyar  
**صالح:** المهندس سالم  
**التاريخ:** 2026-12-24  

---

## 1. الأدوات التي نجح تثبيتها وإصداراتها
- **Blender:** `4.0.2` (مع `python3-numpy 1.26.4`) — يعمل بنجاح في وضع الخلفية (`--background`) باستخدام CPU (`Cycles`) دون GPU.
- **Git LFS:** `3.4.1` — مهيّأ عبر `.gitattributes`.
- **أدوات موجودة مسبقًا:** `git 2.56.1`، `clang 18.1.3`، `g++ 13.3.0`، `cmake 3.28.3`، `ninja 1.11.1`، `OpenJDK 21.0.13.0.3`، `Android SDK` (`build-tools 33/34/35`, `platforms 34/35/36`, `platform-tools`, `cmdline-tools`)، `python3 3.12.16`.

## 2. المساحة المتبقية
- سيتم تأكيد المساحة النهائية بعد التنزيلات (بدأنا بـ `85 GiB` متاحة على `/`).

## 3. نتيجة فحص إمكانية تثبيت Unreal Engine 5
- **الصلاحيات والإنترنت:** `sudo` متاح، والإنترنت يعمل (`github.com` و`archive.ubuntu.com` يرجعان `HTTP 200`).
- **المانع القانوني والتقني:**
  - يتطلب تنزيل UE5 الرسمي قبول اتفاقية Epic EULA وربط حساب Epic — **لم يتم قبول أي اتفاقية نيابة عن سالم**.
  - `85 GiB` مساحة و`15 GiB RAM` و`4 vCPU` ودون `GPU` غير كافية لبناء محرر UE5 أو طبخ الأصول عمليًا.

## 4. نتيجة فحص البناء دون GPU
- **نواة C++20 المستقلة (`GloryOfHimyarCore`):** ✅ تُبنى وتُختبر بالكامل عبر `clang++ 18.1.3` + `cmake` + `ninja`.
- **Blender Headless CPU:** ✅ ينجح في توليد المجسمات، `UV Smart Project`، خامات PBR، التصدير إلى `.blend` و`.glb`، والرندر بالـ CPU (`Cycles`, `use_denoising=False`).
- **UE5 `RunUAT` / `BuildCookRun` (`-NullRHI`):** ❌ غير قابل للتنفيذ هنا لعدم وجود المحرك و`Android NDK`.

## 5. إمكانية إنتاج APK فعليًا
- ❌ **متعذّر حاليًا داخل هذه البيئة السحابية** لغياب `Unreal Engine 5` و`Android NDK` و`GPU`. لم يتم ادّعاء بناء `APK`.

## 6. عدد الملفات البرمجية والإعدادية المنفذة
- `GloryOfHimyar.uproject`
- `Config/`: `DefaultEngine.ini`, `DefaultGame.ini`
- `Source/GloryOfHimyar/`: `GloryOfHimyar.Build.cs`, `GloryOfHimyar.h`, `GloryOfHimyar.cpp`
- `Source/GloryOfHimyarCore/`: `CombatTypes.h`, `CombatSystem.h`, `CombatSystem.cpp`, `CampaignSystem.h`, `CampaignSystem.cpp`
- `CMakeLists.txt`
- `Tests/main_tests.cpp`
- `Scripts/blender/generate_assets.py`
- `.gitignore`, `.gitattributes`, `README.md`, `PROGRESS.md`

## 7. نتائج الاختبارات الفعلية (C++20 المستقلة)
- **أمر التشغيل:** `cmake -S . -B build -G Ninja -DCMAKE_CXX_COMPILER=clang++ && cmake --build build && ./build/glory_tests`
- **النتيجة:** `passed=45 failed=0` (رمز الخروج `0`).
- **مصفوفة الـ 300 مواجهة قتالية:**
  - `encounters=300`
  - `player_wins=46` | `enemy_wins=126` | `draws=128`
  - `hits=1279` | `parries=240` | `dodges=283` | `blocks=793` | `guard_breaks=1264`
- **الاختبارات المغطاة:** منع تكرار الضرر في نفس الضربة، استهلاك الطاقة، الصد المثالي (`PerfectParry`) و`CounterReady`، المراوغة الاتجاهية، كسر الدفاع، تبديل الأسلحة، الإصابات والموت والاستعادة، مراحل 1–3 وفتحها تدريجيًا، نقاط الحفظ والاستعادة، القرارات المتفرعة (الحداد، القافلة، فقدان الحصان)، منع تكرار المكافآت حتى بعد استعادة نقطة حفظ، الحوارات العربية والإنجليزية.
- **ملاحظة فصل الاختبارات:** هذه نتائج **نواة C++20 المستقلة**، وليست اختبارات تشغيل داخل محرر Unreal Engine 5.

## 8. الأصول ثلاثية الأبعاد المنجزة (`Blender 4.0.2` — CPU)
تم توليد 6 أصول أولية (**نماذج أساس/تخطيط وليست نحتًا إنتاجيًا نهائيًا**) بصيغ `.blend` + `.glb` + معاينة CPU `.png`:
1. `prince_sword_scabbard` (5 meshes, 570 verts)
2. `armor_shield` (3 meshes, 1106 verts)
3. `palace_gate` (6 meshes, 48 verts)
4. `yemeni_column_base` (3 meshes, 24 verts)
5. `badia_tent` (2 meshes, 72 verts)
6. `training_yard_props` (3 meshes, 192 verts)

## 9. العوائق الفعلية
- **P0:** غياب `Unreal Engine 5` و`Android NDK` و`GPU` في البيئة السحابية.
- **P1:** إضافة `GitHub` غير متصلة في هذه الجلسة؛ المستودع جاهز محليًا بالكامل.

## 10. نسخة ZIP من المصدر المنجز
- `/home/antigravity/glory-of-himyar-v0.1.zip`

## 11. الخطوة التالية المقترحة
1. ربط حساب **GitHub** لرفع المستودع العام النظيف مع Git LFS.
2. إضافة ملفات بيانات توازن خارجية (`JSON`/`CSV`) وربط اختبارات توازن إضافية لضبط نسبة فوز اللاعب/العدو.
3. إعداد سير عمل **GitHub Actions** مبدئي لبناء واختبار `GloryOfHimyarCore` (`clang++` + `CMake`) تلقائيًا عند كل دفع برمجي، ثم تشغيل بناء UE5 الفعلي على بيئة تملك المحرك و`NDK` و`GPU` بموافقة المهندس سالم.
