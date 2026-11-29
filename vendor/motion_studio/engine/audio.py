import re, subprocess, statistics

def probe_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        raise RuntimeError(f"تعذّر قراءة مدة الصوت: {path}\n{r.stderr[:300]}")

def detect_silences(path, noise_db, d, duration):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", f"silencedetect=noise={noise_db}dB:d={d}", "-f", "null", "-"], capture_output=True, text=True)
    out, res, cur = r.stderr, [], None
    for m in re.finditer(r"silence_(start|end): ([\d.\-]+)", out):
        if m.group(1) == "start":
            cur = max(0.0, float(m.group(2)))
        elif cur is not None:
            res.append((cur, float(m.group(2))))
            cur = None
    if cur is not None:
        res.append((cur, duration))
    return res

def _plain(s):
    return re.sub(r"[\u064B-\u065F\u0670\u0640\s.\u2026:,\u060C]", "", s)

def _proportional(lines, a, b, gap=0.5):
    w = [max(1, len(_plain(l))) for l in lines]
    avail = (b - a) - gap * (len(lines) - 1)
    segs, t = [], a
    for x in w:
        d = avail * x / sum(w)
        segs.append([round(t, 3), round(t + d, 3)])
        t += d + gap
    return segs

def synthesize(lines, cps=13.0, gap=0.7):
    segs, t = [], 0.3
    for l in lines:
        d = max(1.0, len(_plain(l)) / cps)
        segs.append([round(t, 3), round(t + d, 3)])
        t += d + gap
    return {"duration": round(t, 3), "segments": segs, "method": "synthetic(no audio)", "confidence": "n/a", "warnings": ["لا يوجد ملف صوت: التوقيت تقديري من طول النص."]}

def analyze(audio, lines):
    n, dur, warns = len(lines), probe_duration(audio), []
    if n == 1:
        sil = detect_silences(audio, -38, 0.3, dur)
        a = sil[0][1] if sil and sil[0][0] < 0.05 else 0.0
        b = sil[-1][0] if sil and sil[-1][1] >= dur - 0.05 else dur
        return {"duration": dur, "segments": [[round(a, 3), round(b, 3)]], "method": "silence", "confidence": "high", "warnings": []}
    best = None
    for noise, d in [(-38, .28), (-35, .22), (-32, .18), (-42, .30), (-30, .15), (-28, .12)]:
        sil = detect_silences(audio, noise, d, dur)
        lead = sil[0] if sil and sil[0][0] < 0.05 else None
        trail = sil[-1] if sil and sil[-1][1] >= dur - 0.05 and sil[-1] is not lead else None
        inner = [s for s in sil if s is not lead and s is not trail]
        best = (lead, trail, inner, noise, d)
        if len(inner) >= n - 1:
            break
    lead, trail, inner, noise, d = best
    a0 = lead[1] if lead else 0.0
    b0 = trail[0] if trail else dur
    if len(inner) < n - 1:
        warns.append(f"وجدت {len(inner)} وقفة فقط والمطلوب {n-1}: التوقيت تقديري حسب طول الأسطر. أنشئ timing.json يدويًا لدقة أعلى.")
        return {"duration": dur, "segments": _proportional(lines, a0, b0), "method": "proportional(fallback)", "confidence": "low", "warnings": warns}
    pick = sorted(sorted(inner, key=lambda s: s[1] - s[0], reverse=True)[:n - 1])
    conf = "high"
    if len(inner) > n - 1:
        ds = sorted((s[1] - s[0] for s in inner), reverse=True)
        ratio = ds[n - 1] / ds[n - 2] if ds[n - 2] else 1
        conf = "high" if ratio < 0.6 else "medium"
        if conf == "medium":
            warns.append("وقفات داخل الجمل قريبة في الطول من الوقفات بين الأسطر؛ راجع التوقيت (preview) أو اكتب timing.json.")
    segs, start = [], a0
    for s in pick:
        segs.append([round(start, 3), round(s[0], 3)])
        start = s[1]
    segs.append([round(start, 3), round(b0, 3)])
    rates = [len(_plain(l)) / max(0.2, e - s) for l, (s, e) in zip(lines, segs)]
    med = statistics.median(rates)
    bad = [i + 1 for i, r in enumerate(rates) if r > med * 2.2 or r < med / 2.5]
    if bad:
        warns.append(f"سرعة النطق شاذة في الأسطر {bad}: قد يكون التقسيم غير مطابق للنص. راجعها.")
        conf = "medium" if conf == "high" else conf
    return {"duration": dur, "segments": segs, "method": f"silence({noise}dB,{d}s)", "confidence": conf, "warnings": warns}
