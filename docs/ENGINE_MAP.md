# خريطة هندسة المحرك

## تدفق الإنتاج
1. engine.pipeline.produce ينشئ مجلد الإخراج ويشغل preflight.
2. engine.planning يقسم النص إلى مشاهد ويكتب scene-plan.json.
3. engine.semantics.classify_scene يحسب درجات الفئات العربية والإنجليزية ويعيد أدلة الاختيار.
4. engine.render يولد صوت Edge TTS سطراً بسطر ويحسب التوقيت الفعلي ثم ينشئ Storyboard.
5. vendor/motion_studio/engine/project.py يقرأ المشروع والثيم والأصول والتوقيت.
6. runtime/main.js يوزع المشاهد على الخط الزمني والعناوين والترجمة، ويختار ملف حركة كاميرا وانتقالاً موجهاً دلالياً لكل مشهد، ويطبق parallax على طبقات عمق عناصر المشهد، ويرسم خلفية Canvas بثلاث طبقات جسيمات حتمية.
7. runtime/macros.js يحول أنواع المشاهد إلى عناصر، وruntime/elements.js يرسم العناصر ويحركها. ماكرو network-flow يربط مراحل النظام بمسارات بيانات وحزم متحركة متزامنة مع cues.
8. Playwright يلتقط الإطارات، وFFmpeg يجمعها مع الصوت إلى H.264/AAC.
9. runtime/main.js::__lint يفحص عينات المشاهد، ويكتب محرك الرندر visual-lint.json. التداخلات الحرجة توقف الإنتاج.
10. عند تفعيل ALMASAWA_AI_IMAGES=1، يستخدم engine/media/cloudflare_images.py وengine/media/prompts.py لتوليد صور اختيارية، ثم يضيفها إلى assets ويحرّكها runtime/macros.js؛ media-manifest.json يسجل المزود والنموذج والترخيص والنتيجة.
11. engine.quality يفحص بنية MP4، ثم engine.publish ينشئ حزمة وصف ونشر دون نشر تلقائي.

## ملكية الملفات
| المسار | المسؤولية |
|---|---|
| engine/semantics.py | تصنيف معنى الجملة وأدلة الاختيار |
| engine/media/cloudflare_images.py | موصل صور اختياري مع Cloudflare Workers AI |
| engine/media/prompts.py | قوالب صور سينمائية لكل فئة دلالية |
| engine/planning.py | تقسيم النص والتقدير الأولي |
| engine/render.py | الصوت وبناء Storyboard وتجميع المخرجات |
| engine/quality.py | ffprobe وفحوص MP4 |
| engine/pipeline.py | orchestration والتقارير |
| vendor/.../runtime/macros.js | قوالب المشاهد عالية المستوى |
| vendor/.../runtime/elements.js | عناصر الواجهة والرسم والحركة |
| vendor/.../runtime/main.js | timeline والترجمة والفحص البصري |
| vendor/.../engine/render.py | Playwright frames وFFmpeg |

## عقدة الإضافة
- كل مشهد جديد يحتاج فئة موثقة في SCENE_CATALOG.md.
- أضف اختبار تصنيف واختبار اختيار macro.
- استخدم عناصر مسجلة فقط.
- لا تستخدم وسيطاً خارجياً دون مصدر وسجل ترخيص.
- مرر المشهد عبر visual lint ورندر فعلي قبل الدمج.