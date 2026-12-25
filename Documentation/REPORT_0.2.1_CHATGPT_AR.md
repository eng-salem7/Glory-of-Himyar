# تقرير هندسي — الإصدار v0.2.1 (تطوير شخصية الأمير تُبَّع)
**موجّه إلى:** ChatGPT (المراجع الهندسي)  
**المشروع:** مجد حِمير — Glory of Himyar  
**الاستوديو:** Yemen Games Studio  
**الفرع:** `dev/v0.2.1`  
**التاريخ:** 2026-12-25  

---

## 1. الأدوات والمصادر المرخصة المستخدمة ($0)
- **Blender `4.2.23 LTS`** (التنزيل الرسمي Linux x64 من `download.blender.org`) — يعمل في وضع `--background` مع **Cycles CPU + OpenImageDenoiser**.
- **MPFB2 `v2.0.18`** (الإضافة الرسمية من `extensions.blender.org` / `makehumancommunity/mpfb2`).
- **MakeHuman System Assets (`CC0`):** حزمة `makehuman_system_assets_cc0.zip` — مرخصة بالكامل تحت المشاع الإبداعي **`CC0`** المسموح بإعادة استخدامه تجاريًا وفي الألعاب دون قيود.

## 2. ما تم إنجازه فعليًا لشخصية الأمير تُبَّع (`v0.2.1`)
تم استبدال المجسم الهندسي السابق بالكامل بنموذج بشري تشريحي حقيقي عبر [`Scripts/blender/generate_prince_tubba_v021.py`](../Scripts/blender/generate_prince_tubba_v021.py):
- **تشريح بشري حقيقي (18 سنة، رياضي):** ملامح وجه منحوتة، أنف وشفاه وأذنان بتشريح صحيح، عيون عالية التفاصيل (`high-poly`) بقرنية شفافة وقزحية بنية، حواجب (`eyebrow002`)، رموش (`eyelashes01`)، أسنان (`teeth_base`)، وشعر أسود (`short04`).
- **بشرة PBR مع تشتت تحت السطح (`ENHANCED_SSS`)** وتدرج يمني دافئ.
- **اليدان والأصابع:** 5 أصابع مستقلة لكل يد بأظافر ومفاصل طبيعية، مع ثني أصابع اليد اليمنى للإمساك بمقبض السيف الملكي.
- **الهيكل العظمي (`SK_PrinceTubba_Rig`):** هيكل `game_engine` مكوّن من **53 عظمة** متوافقة التسمية والأوزان المبدئية مع محركات الألعاب (تشمل `root`, `pelvis`, `spine`, `neck`, `head`, `clavicle`, `upperarm`, `lowerarm`, `hand`, عظام الأصابع الخمسة لكل يد، `thigh`, `calf`, `foot`, `ball`).
- **الملفّات المُصدّرة والمختبرة:**
  - `Assets/Characters/PrinceTubba/PrinceTubba.blend` (`16 MB`)
  - `Assets/Characters/PrinceTubba/PrinceTubba.fbx` (`1.8 MB`)
  - `Assets/Characters/PrinceTubba/PrinceTubba.glb` (`31 MB`)

## 3. الصور السبعة المُنتجة فعليًا (Cycles CPU + OpenImageDenoiser)
1. `tubba_face_front.png` — الوجه من الأمام.
2. `tubba_face_side.png` — الوجه من الجانب.
3. `tubba_full_body.png` — الجسم كاملًا.
4. `tubba_hand_sword.png` — اليد وقبضة السيف.
5. `tubba_back.png` — الشخصية من الخلف.
6. `tubba_wireframe.png` — الشبكة الهندسية (`Wireframe`).
7. `tubba_skeleton.png` — الهيكل العظمي (`53` عظمة).

## 4. قيود صريحة (الشفافية الهندسية)
- **الملابس الحالية:** تم استخدام ملابس `male_worksuit01` + `shoes03` (`CC0`) كقاعدة مهيكلة مطابقة للجسم لمنع اختراق الجلد، وهي ملابس عمل حديثة وليست ثوبًا/درعًا حِميريًا تاريخيًا نهائيًا؛ تحتاج في الخطوة القادمة (`v0.2.2`) إلى استبدالها بملابس تاريخية يمنية مفصّلة (ثوب وإزار حِميري، درع جلدي وبرونزي، زخارف مسند) مطابقة لـ `.mhclo` أو منحوتة يدويًا.
- **التوافق مع Unreal Engine 5:** لم يُختبر استيراد `PrinceTubba.fbx` داخل محرر UE5 بعد لغياب المحرك وGPU في البيئة السحابية.
- **GitHub:** أمر `gh auth status` لا يزال يُظهر عدم تسجيل الدخول في الجلسة، لذا لم يُرفع المستودع عن بُعد بعد؛ المستودع المحلي جاهز ونظيف (`NO_SECRETS_FOUND`).
