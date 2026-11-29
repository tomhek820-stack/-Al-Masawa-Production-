# Al-Masawa Production — Arabic Video Factory

مصنع إنتاج فيديوهات تقنية وذكاء اصطناعي لقناة **أبو محمد تك**. يعمل البناء والاختبار وإنتاج الفيديو عبر GitHub Actions؛ لا يحتاج Termux إلى تنزيل النماذج.

## الحالة الحالية

- [x] خط إنتاج أولي يعمل على CPU في GitHub Actions.
- [x] تعليق عربي عبر Microsoft Edge TTS (لا يحتاج API key؛ يحتاج اتصالاً بالإنترنت).
- [x] لقطات فيديو حقيقية من Wikimedia Commons مع التحقق من الترخيص وتسجيل الإسناد.
- [x] مونتاج عمودي 1080×1920 / 30 FPS بواسطة FFmpeg.
- [x] ترجمة عربية RTL متزامنة كلمة بكلمة اعتماداً على WordBoundary من Edge TTS.
- [x] حفظ MP4 كـ Actions Artifact بدلاً من رفع ملفات الفيديو إلى Git.
- [x] وضع Wan2.2 اختياري عند إعداد GPU متوافق.
- [ ] اختبار Wan2.2 فعلياً على مشغل GPU مهيأ؛ لا ندّعي نجاحه قبل ذلك.

## التشغيل من GitHub مباشرة

1. افتح تبويب **Actions** ثم **Build and Produce Video**.
2. اختر **Run workflow**.
3. أدخل الموضوع، ثم نص التعليق الصوتي. افصل المشاهد بأسطر جديدة؛ كل سطر يصبح مشهداً.
4. اختر `auto` أو `commons` أو `wan`.
5. اترك `github-cpu` إذا لم تكن قد أعددت مشغل GPU خاصاً بك.
6. بعد انتهاء التشغيل افتح Artifacts ونزّل `al-masawa-video`.

لا تضع مفاتيح أو كلمات مرور داخل نص السيناريو أو المستودع.

## محركات المشاهد

### المسار الافتراضي: لقطات فيديو حقيقية

يبحث النظام في Wikimedia Commons باستخدام API العام دون مفتاح. يقبل فقط ملفات الفيديو ذات الترخيص الذي يسمح بالاستخدام التجاري والتعديل (مثل CC0 وCC BY وCC BY-SA والملكية العامة)، ويتجنب الملفات ذات شروط NC أو ND. يحفظ أسماء المؤلفين والتراخيص وروابط المصدر في `ATTRIBUTION.txt`. إذا لم يعثر على لقطات مناسبة، يفشل بوضوح ولا يستبدلها بصور ثابتة.

تنبيه: نتائج البحث وتوافر الفيديوهات تتغير؛ يجب مراجعة ملف الإسناد قبل النشر التجاري.

### Wan2.2: مسار GPU اختياري

يُشغّل Wan2.2 TI2V-5B محلياً على المشغل إذا توفرت:
- NVIDIA GPU بذاكرة VRAM لا تقل عن 24GB.
- CUDA وبيئة Wan2.2 مثبتة مسبقاً.
- أوزان النموذج مخزنة مسبقاً على المشغل.

الإعداد الافتراضي المتوقع على مشغل GPU:
- `WAN2_2_REPO=/opt/Wan2.2`
- `WAN2_2_CKPT=/opt/models/Wan2.2-TI2V-5B`
- `WAN2_2_PYTHON=/opt/Wan2.2/.venv/bin/python` (بيئة Python التي تحتوي PyTorch وWan2.2)

لا ينزّل النظام أوزان Wan تلقائياً، ولا يحاول تنزيلها إلى هاتفك. عند اختيار `auto` وعدم توفر GPU أو الأوزان، ينتقل إلى فيديوهات Commons. عند اختيار `wan` صراحةً، يظهر خطأ واضح بدلاً من الرجوع الصامت.

**مهم:** مشغلات GitHub القياسية لا توفر GPU. مشغل GitHub الأكبر المزود بـ Tesla T4 يملك 16GB VRAM فقط، وهو أقل من متطلب Wan2.2 TI2V-5B المعلن (24GB). لذلك لا يكفي وحده لهذا النموذج. مشغلات GPU الأكبر تتطلب خطة مؤهلة وتكلفة؛ البديل هو self-hosted runner متصل بـ GitHub Actions مع GPU مناسب.

## المتطلبات المحلية للتطوير

Python 3.11+ وFFmpeg وملفات الخطوط العربية. على Ubuntu:
```bash
sudo apt-get install ffmpeg fonts-noto-core
python -m pip install -r requirements.txt
python -m pytest -q
```

## إعداد Termux

يمكنك إدارة التشغيل من متصفح GitHub على الهاتف أو استخدام GitHub CLI. لا تحتاج إلى تنزيل مستودع Wan أو ملفات النموذج إلى Android.

## الترخيص والمصادر

- كود هذا المستودع: MIT.
- Wan2.2: Apache-2.0 وفق مستودع Wan الرسمي؛ راجع شروط الأوزان والنموذج قبل الاستخدام.
- مقاطع Commons: لكل مقطع ترخيصه وإسناده الخاص؛ ملف الإسناد الناتج جزء من التسليم.
- Edge TTS خدمة Microsoft؛ راجع شروطها الحالية قبل الاستخدام التجاري واسع النطاق.

## الجودة والقيود

هذا الإصدار الأولي ينتج فيديو فعلياً من لقطات فيديو متحركة، وليس عرض شرائح. جودة وتطابق اللقطات مع المعنى يعتمد على نتائج البحث في Commons. لا يُعتبر مسار Wan مثبتاً عملياً حتى ينجح اختبار على مشغل GPU حقيقي.


## Production smoke test

The complete GitHub Actions pipeline is triggered with the `[produce]` commit marker. It must pass unit tests, render `output/abu-mohammed-tech.mp4`, validate the MP4 with `ffprobe`, and upload the video plus attribution and production report as the `al-masawa-video` artifact.


Production search now asks Wikimedia Commons for `filetype:video` results and retries with English fallbacks for data centers, computers, technology, and server rooms. All selected clips still pass the commercial-license filter before download.


Commons video MIME handling accepts OGV files reported as `application/ogg`, and oversized media is filtered using the API-reported file size before download.


## Professional modular engine

The production entry point is now `python -m engine`. The legacy `python -m factory` command remains compatible and delegates to the same engine.

The engine is organized into independently testable layers:

- `engine/contracts.py`: typed scene, configuration, quality-check and result contracts.
- `engine/planning.py`: deterministic scene segmentation and a structured scene plan before rendering.
- `factory.py`: media acquisition, license filtering, Arabic voice generation, subtitle timing and FFmpeg assembly.
- `engine/quality.py`: strict ffprobe checks for portrait resolution, frame rate, H.264 video, AAC audio and valid duration.
- `engine/pipeline.py`: orchestration, quality gate and versioned production reports.

Each successful production now emits `scene-plan.json`, `production-report.json` and `QUALITY_REPORT.json` alongside the MP4 and attribution. The pipeline fails rather than publishing a video that does not pass the media quality gate. Scene timing estimates are planning metadata only; final subtitle timing continues to come from the actual TTS word-boundary events.
