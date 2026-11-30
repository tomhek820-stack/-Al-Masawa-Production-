import json, re, subprocess, hashlib
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
FORMATS = {"9:16": (1080, 1920), "16:9": (1920, 1080), "1:1": (1080, 1080)}
IMG_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}
FONT_EXT = {".ttf", ".otf", ".woff", ".woff2"}

class ProjectError(Exception):
    pass

def read_json(p):
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise ProjectError(f"{p}: JSON غير صالح — السطر {e.lineno} العمود {e.colno}: {e.msg}")

def script_lines(pdir: Path, sb: dict):
    s = sb.get("script")
    if isinstance(s, list):
        lines = s
    else:
        f = pdir / (s if isinstance(s, str) else "script.txt")
        if not f.exists():
            raise ProjectError(f"لم أجد نص التعليق: {f}")
        lines = f.read_text(encoding="utf-8").splitlines()
    return [l.strip() for l in lines if l.strip()]

def img_size(p: Path):
    if p.suffix.lower() == ".svg":
        t = p.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r'viewBox="[\d.\-]+\s+[\d.\-]+\s+([\d.]+)\s+([\d.]+)"', t)
        return (float(m.group(1)), float(m.group(2))) if m else (512, 512)
    from PIL import Image
    with Image.open(p) as im:
        return im.size

def scan_assets(pdir: Path):
    assets, fams, css = {}, [], []
    base = pdir / "assets"
    if base.exists():
        for f in sorted(base.rglob("*")):
            rel = f.relative_to(pdir).as_posix()
            if f.suffix.lower() in IMG_EXT:
                w, h = img_size(f)
                assets[rel] = {"url": f.resolve().as_uri(), "w": w, "h": h}
            elif f.suffix.lower() in FONT_EXT:
                fam = f.stem
                fams.append(fam)
                css.append(f'@font-face{{font-family:"{fam}";src:url("{f.resolve().as_uri()}");font-weight:100 900;}}')
    return assets, fams, "\n".join(css)

def load_theme(sb):
    name = sb.get("meta", {}).get("theme", "midnight")
    f = ROOT / "themes" / f"{name}.json"
    if not f.exists():
        raise ProjectError(f"الثيم غير موجود: {name} (المتاح: {', '.join(p.stem for p in (ROOT/'themes').glob('*.json'))})")
    th = read_json(f)
    th["colors"].update(sb.get("meta", {}).get("colors", {}))
    if sb.get("meta", {}).get("font"):
        th["font"] = sb["meta"]["font"]
    return th

class Project:
    def __init__(self, path, need_audio=True):
        self.dir = Path(path).resolve()
        if not (self.dir / "storyboard.json").exists():
            raise ProjectError(f"لا يوجد storyboard.json في {self.dir}")
        self.sb = read_json(self.dir / "storyboard.json")
        self.meta = self.sb.setdefault("meta", {})
        self.lines = script_lines(self.dir, self.sb)
        self.build = self.dir / "build"
        a = self.sb.get("audio") or ("voice.wav" if self.meta.get("tts") else None)
        self.audio = (self.dir / a) if a else None
        self.audio_name = a
        self.tts_cfg = self.meta.get("tts")
        self.audio_pending = False
        if self.audio and not self.audio.exists():
            if self.tts_cfg or not need_audio:
                self.audio, self.audio_pending = None, True   # سيُولَّد بأمر tts
            else:
                raise ProjectError(f"ملف الصوت غير موجود: {self.audio}")
        self.format = self.meta.get("format", "9:16")
        self.fps = int(self.meta.get("fps", 30))

    def timing(self, force=False):
        from . import audio as A
        if isinstance(self.sb.get("timing"), list):
            return {"segments": self.sb["timing"], "duration": float(self.sb.get("duration") or (self.sb["timing"][-1][1] + 0.5)), "method": "storyboard", "warnings": []}
        tf = self.dir / "timing.json"
        if tf.exists() and (self.audio is None or "audio_size" not in read_json(tf) or read_json(tf)["audio_size"] == self.audio.stat().st_size):
            d = read_json(tf)
            return {"segments": d["segments"] if isinstance(d, dict) else d, "duration": (d.get("duration") if isinstance(d, dict) else None) or (self.audio and A.probe_duration(self.audio)) or 0, "method": (d.get("method") if isinstance(d, dict) else None) or "timing.json", "warnings": []}
        self.build.mkdir(exist_ok=True)
        cache = self.build / "timing.json"
        key = hashlib.md5((str(self.audio.stat().st_mtime_ns if self.audio else 0) + str(self.audio.stat().st_size if self.audio else 0) + "|".join(self.lines)).encode()).hexdigest() if self.audio else "noaudio"
        if cache.exists() and not force:
            d = read_json(cache)
            if d.get("key") == key:
                return d
        d = A.analyze(self.audio, self.lines) if self.audio else A.synthesize(self.lines)
        if self.audio_pending:
            d["warnings"] = ["الصوت سيُولَّد بـ Supertonic (أمر tts): التوقيت الحالي تقديري، ويصبح دقيقًا بعد التوليد."]
        d["key"] = key
        cache.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
        return d

    def runtime_input(self):
        t = self.timing()
        assets, fams, css = scan_assets(self.dir)
        lang = self.meta.get("lang", "ar")
        return {"storyboard": self.sb, "lines": self.lines, "timing": t["segments"], "duration": float(t["duration"]),
                "assets": assets, "fontCss": css, "fontFamilies": fams, "theme": load_theme(self.sb),
                "dir": self.meta.get("dir", "rtl" if lang in ("ar", "fa", "he", "ur") else "ltr"),
                "captions": self.sb.get("captions", {})}
