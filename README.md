# Al-Masawa Production — AI Video Engine

مصنع إنتاج فيديوهات تقنية وذكاء اصطناعي لقناة **أبو محمد تك**.

## سياسة المشاهد المرئية — AI ONLY

- كل مشهد مرئي يُولّد بالذكاء الاصطناعي من وصف مستقل مرتبط بالسيناريو.
- ممنوع استخدام مقاطع من الإنترنت أو مكتبات Stock أو Wikimedia أو أي فيديو جاهز.
- ممنوع استبدال الفيديو المولّد بصور ثابتة أو شرائح أو تأثير تحريك صورة.
- إذا تعذّر توليد المشهد، تتوقف العملية بخطأ واضح ولا تستخدم أي مصدر بديل.
- يسجل تقرير الإنتاج أن مصدر المشاهد هو التوليد الاصطناعي فقط.

## محرك التوليد

الموصل الحالي هو **Wan2.2 TI2V-5B**. يُنشئ المحرك مقطعاً مستقلاً لكل مشهد من وصف بصري واقعي، ثم يضبطه على مدة التعليق الصوتي ويجمع المقاطع.

يتطلب ذلك:
- Linux self-hosted GitHub Actions runner.
- NVIDIA GPU بذاكرة VRAM لا تقل عن 24GB.
- CUDA وPyTorch وWan2.2 مثبتة مسبقاً.
- أوزان النموذج موجودة محلياً على المشغل؛ لا يقوم workflow بتنزيلها.
- FFmpeg والخطوط العربية مثبتة مسبقاً.
- المتغيرات: `WAN2_2_REPO`, `WAN2_2_CKPT`, `WAN2_2_PYTHON`.

**مهم:** مشغلات GitHub القياسية المجانية لا توفر GPU مناسباً لتشغيل Wan2.2 TI2V-5B. لا يمكن الادعاء بإنتاج فيديو واقعي مولّد على مشغل CPU العادي. يجب ربط مشغل GPU ذاتي الاستضافة قبل مرحلة الإنتاج. لا توجد عودة تلقائية إلى لقطات الإنترنت.

## خط الإنتاج

1. تخطيط السيناريو وتقسيمه إلى مشاهد.
2. إنشاء وصف بصري مستقل لكل مشهد.
3. توليد فيديو واقعي بالذكاء الاصطناعي لكل مشهد.
4. توليد التعليق العربي عبر Edge TTS.
5. استخراج توقيت الكلمات وتركيب ترجمة عربية متزامنة.
6. مونتاج عمودي 1080×1920 بمعدل 30 إطاراً.
7. فحص MP4 والتحقق من الفيديو والصوت والدقة والترميز والمدة.
8. رفع MP4 وتقارير المشاهد والجودة كـ GitHub Actions Artifact.

## التشغيل

1. افتح Actions ثم **Build and Produce Video**.
2. اختر Run workflow وأدخل الموضوع والسيناريو.
3. افصل المشاهد بأسطر جديدة.
4. شغّل على self-hosted runner الذي يحمل الوسوم `self-hosted, linux, x64, gpu, vram-24gb`.
5. نزّل Artifact باسم `al-masawa-video` بعد نجاح الفحوص.

## الاختبارات

Python 3.11+:
```bash
python -m pip install -r requirements.txt
python -m pytest -q
```

## ملفات التسليم

- `abu-mohammed-tech.mp4`
- `scene-plan.json`
- `production-report.json`
- `QUALITY_REPORT.json`
- `ATTRIBUTION.txt` لتوضيح أن المشاهد مولّدة بالذكاء الاصطناعي وليست مقاطع خارجية.



### Extended studio services

- \`engine/selftest.py\`: checks runtime prerequisites before any expensive render begins.
- \`engine/audio.py\`: masters narration loudness to a consistent delivery target before final muxing.
- \`engine/render.py\`: isolates the render backend behind a stable interface.
- \`engine/studio.py\`: exposes a reusable programmatic studio facade.
- \`engine/publish.py\`: creates a ready-to-review title, description, tags and attribution handoff; it never publishes automatically.
- Output now includes a runtime preflight record and a publishing package in addition to the video and quality reports.
