"""Create a platform-ready publishing handoff without auto-posting."""
from __future__ import annotations

import json
import re
from pathlib import Path


def create_publish_package(topic: str, output_dir: Path, video: Path) -> tuple[Path, Path]:
    attribution = output_dir / "ATTRIBUTION.txt"
    attribution_text = attribution.read_text(encoding="utf-8") if attribution.exists() else ""
    words = re.findall(r"[\w\u0600-\u06FF]+", topic, flags=re.UNICODE)
    tags = list(dict.fromkeys([word for word in words if len(word) > 2]))[:8]
    hashtags = " ".join("#" + re.sub(r"\s+", "", tag) for tag in tags)
    title = topic.strip().rstrip("؟.! ")
    description = (
        f"{title}\n\n"
        "شرح تقني مبسط من قناة أبو محمد تك.\n"
        "تابع القناة للمزيد من محتوى التقنية والذكاء الاصطناعي.\n\n"
        f"{hashtags}\n\n"
        "مراجعة مصادر وترخيص المقاطع: راجع ملف ATTRIBUTION.txt قبل النشر."
    )
    package = {
        "schema_version": 1,
        "channel": "أبو محمد تك",
        "title": title,
        "description": description,
        "tags": tags,
        "video_file": video.name,
        "video_exists": video.is_file(),
        "attribution_file": attribution.name if attribution.exists() else None,
        "attribution_review_required": bool(attribution_text),
        "auto_published": False,
    }
    json_path = output_dir / "publish-package.json"
    text_path = output_dir / "publish-description.txt"
    json_path.write_text(json.dumps(package, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    text_path.write_text(description + "\n", encoding="utf-8")
    return json_path, text_path
