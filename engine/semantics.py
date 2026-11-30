"""Meaning-first Arabic/English scene classification with auditable evidence."""
from __future__ import annotations
import re
import unicodedata

_RULES = {
 "app_ui": ("app-ui", ("واجهة المستخدم","واجهة التطبيق","شاشة التطبيق","تطبيق","زر","قائمة","نموذج تسجيل","dashboard","user interface","app screen","button","mobile app","settings")),
 "terminal": ("terminal", ("سطر الأوامر","الطرفية","طرفية","كود","شفرة","برمجة","سكريبت","أمر","تنفيذ الأمر","مستودع","terminal","command line","shell","code","script","python","javascript","git ")),
 "device": ("device", ("هاتف","جوال","حاسوب","كمبيوتر","جهاز","لابتوب","كاميرا","معالج","بطارية","phone","laptop","computer","device","processor","camera")),
 "data": ("data", ("البيانات","بيانات","رسم بياني","مخطط","إحصاء","نسبة","معدل","قياس","مؤشر","أرقام","تحليل","data","chart","graph","statistics","metric","percentage","analytics")),
 "data_flow": ("network-flow", ("تدفق البيانات","انتقال البيانات","نقل البيانات","يرسل البيانات","ينقل البيانات","من الجهاز إلى الخادم","طلب api","data flow","data transfer","transmit data","send data","api request")),
 "network": ("network-flow", ("شبكة","اتصال","إنترنت","انترنت","خادم","سيرفر","سحابة","نطاق","dns","network","internet","server","cloud","connection","wifi")),
 "security": ("steps", ("حماية","أمان","خصوصية","كلمة مرور","تشفير","اختراق","هجوم","تهديد","ثغرة","security","privacy","password","encryption","attack","vulnerability","malware")),
 "bias": ("steps", ("منحاز","انحياز","خاطئة","تحيز","bias","biased")),
 "error": ("compare", ("عندما يخطئ","يخطئ نظام","يخطئ النظام","فشل النظام","حدث خطأ","خطأ في النظام","تعطل النظام","system failure","error occurred")),

 "comparison": ("pipeline", ("مقارنة","يقارن","الفرق بين","بدلا من","بدلاً من","على عكس","النتيجة الحقيقية","قبل وبعد","compare","versus","vs.","difference")),
 "workflow": ("steps", ("خطوات","الخطوة","أولا","أولاً","ثانيا","ثانياً","بعدها","ثم","عملية","مرحلة","workflow","process","step by step")),
 "ai_model": ("chips", ("الذكاء الاصطناعي","تعلم الآلة","تعلم النموذج","النموذج","تدريب","خوارزمية","شبكة عصبية","ذكاء اصطناعي","artificial intelligence","machine learning","model","training","algorithm","neural")),
}

def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    text = re.sub(r"[\u064B-\u065F\u0670\u0640]", "", text)
    text = re.sub(r"[^\w\s.+#-]", " ", text, flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip()

def classify_scene(text: str, index: int = 0, previous: str | set[str] | None = None) -> dict:
    """Return category, macro, weighted score and exact matched evidence."""
    value = normalize(text)
    scored = []
    for category, (macro, terms) in _RULES.items():
        raw_matches = [term for term in terms if normalize(term) in value]
        # Avoid counting a generic substring twice when a longer phrase already matched.
        matches = [term for term in raw_matches if not any(
            term != other and normalize(term) in normalize(other) for other in raw_matches
        )]
        score = sum(3 if len(term.split()) > 1 else 1 for term in matches)
        if score:
            scored.append((score, category, macro, matches))
    if not scored:
        return {"category":"concept","macro":"orbit","score":0,"evidence":[],"reason":"no_dictionary_evidence"}
    top = max(item[0] for item in scored)
    finalists = [item for item in scored if item[0] == top]
    if previous:
        used = {previous} if isinstance(previous, str) else set(previous)
        alternatives = [item for item in finalists if item[1] not in used and item[2] not in used]
        if alternatives:
            finalists = alternatives
    score, category, macro, evidence = finalists[index % len(finalists)]
    return {"category":category,"macro":macro,"score":score,"evidence":evidence,"reason":"weighted_phrase_match"}
