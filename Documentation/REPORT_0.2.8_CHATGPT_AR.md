# التقرير الهندسي للإصدار v0.2.8 — إصلاح BVH Retargeting والتحقق بعد إعادة استيراد GLB وترشيح المحاربين الجاهزين (Glory of Himyar)

**الاستوديو:** Yemen Games Studio  
**الفرع:** `dev/v0.2.8`  
**المرجع السابق:** `dev/v0.2.7` (تقييم ChatGPT السابق: `43/100 — مرفوض` بسبب تجمد دوران العظام داخل `GLB`)  
**الميزانية:** 0 دولار  
**المحرك المستهدف:** Unreal Engine 5 (لم يتغير)

---

## 1. سبب تجمد المفاصل في `v0.2.7` وكيف تم إصلاحه جذريًا في `v0.2.8`
- **السبب الجذري المكتشف:**
  1. تم تحويل وضع دوران العظام إلى `"XYZ"` قبل التصدير، بينما كانت مفاتيح الحركة مخزنة كـ `rotation_quaternion` دون ربطها بـ `NLA Tracks`؛ فصدّر `glTF` قيمًا ثابتة لأغلب المفاصل.
  2. أخذ عينات من الإطارات الأولى فقط من ملفات CMU `120fps` كان يلتقط بداية الوقوف الساكن قبل بدء حركة السيف.
- **الإصلاح المنفذ في [`fix_retarget_and_validate_v028.py`](../Scripts/blender/fix_retarget_and_validate_v028.py):**
  1. إبقاء جميع العظام في وضع **`QUATERNION`** ودفع كل حركة إلى **NLA Track** مستقل مع `use_fake_user = True` وتفعيل `export_nla_strips=True` و`export_force_sampling=True`.
  2. أخذ عينات من النوافذ النشطة الفعلية لملفات CMU `120fps` بمعدل `24fps` (`step=5`).
  3. رفض أي حركة يقل تغيّر دوران مفاصلها عن `5°` (لمنع الحركات التي تحتوي انتقال الحوض فقط).

---

## 2. نتائج التحقق من Quaternions بعد التصدير وإعادة الاستيراد من `UnifiedRig_Mocap_v028.glb`
تم تصدير [`UnifiedRig_Mocap_v028.glb`](../Assets/ReadyMade/Animations/Retargeted_v028/UnifiedRig_Mocap_v028.glb) ثم إعادة استيراده داخل مشهد Blender فارغ وفحص تغيّر زوايا `Quaternion` عبر الإطارات في [`RETARGET_VALIDATION_v0.2.8.json`](RETARGET_VALIDATION_v0.2.8.json):
- **الحركات المقبولة:** **`17 / 17`** | **المرفوضة:** **`0`**
- **أمثلة من الفحص الفعلي بعد إعادة الاستيراد:**
  - `A_Block_Guard` (`49` إطارًا): `upperarm_l: 176.72°`، `lowerarm_r: 278.22°`، `thigh_l: 160.07°`، `calf_r: 243.63°`، `spine_02: 218.06°` (`passed: true`)
  - `A_Counter_Strike` (`53` إطارًا): `upperarm_l: 165.12°`، `lowerarm_r: 182.99°`، `calf_l: 235.51°`، `spine_03: 145.7°` (`passed: true`)
  - `A_Crouch_Walk` (`49` إطارًا): `upperarm_l: 195.92°`، `lowerarm_l: 337.68°`، `thigh_l: 188.21°`، `spine_02: 193.06°` (`passed: true`)
  - `A_Climb`, `A_Dodge_Side`, `A_GetUp`, `A_Injured_Walk`, `A_Jump`, `A_Knockdown_Fall`, `A_Roll`, `A_Run`, `A_Sit_Stand`, `A_Swordplay_Combo`, `A_Swordplay_Heavy`, `A_Swordplay_Light`, `A_Talk_Gestures`, `A_Walk`: **جميعها `passed: true`**.

---

## 3. فيديوهات القتال والمبارزة الحقيقية بمعدل `24fps` فعلي
تم رندر الفيديوهات التالية بمعدل **24 إطارًا مختلفًا في الثانية** عبر [`render_duel_24fps_v028.py`](../Scripts/blender/render_duel_24fps_v028.py):
- `Assets/Previews/v028/videos/Combat_24fps_v028.mp4` (**48 إطارًا فريدًا** @ `24fps` لـ `A_Swordplay_Combo`)
- `Assets/Previews/v028/videos/Duel_24fps_v028.mp4` (**72 إطارًا فريدًا** @ `24fps` لمبارزة حية: البطل ينفذ `A_Swordplay_Combo` + `A_Counter_Strike` والعدو ينفذ `A_Block_Guard` + `A_Knockdown_Fall`)

---

## 4. أفضل 10 شخصيات محاربين جاهزة + موقف `Armored King`
- تم تجميع صور وروابط وتراخيص **أفضل 10 شخصيات محاربين جاهزة (`CC-BY 4.0`)** في:
  - لوحة المعاينة: `Assets/Previews/v028/v028_Top10_Warriors_Gallery.png`
  - الجدول والتراخيص والترشيح التلقائي للأدوار: [`TOP10_WARRIOR_CANDIDATES_v0.2.8.md`](TOP10_WARRIOR_CANDIDATES_v0.2.8.md)
- **موقف تنزيل `Armored King` المختار من ChatGPT:**
  - الرابط المباشر: https://sketchfab.com/3d-models/armored-king-e3978fb660cf47278485d44eeba488ef
  - تم فحص نقطة التنزيل البرمجية وأعادت **`HTTP 401`** لأن Sketchfab يشترط تسجيل الدخول لتنزيل ملفات `.glb/.fbx`.
  - **المطلوب من المهندس سالم:** فتح الرابط أعلاه من الهاتف بحساب Sketchfab مجاني وتنزيل الملف الأصلي (أو تنزيل `Arabic warrior` / `Sable Knight` / `FREE Desert Warrior`) وإرفاقه لنقوم بدمجه فورًا وتخصيصه بالهوية الحميرية دون استخدام MakeHuman.
