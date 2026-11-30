"""Optional Cloudflare Workers AI image generation adapter.

No model weights are downloaded locally. Credentials are read only from environment.
"""
from __future__ import annotations

import base64
import json
import os
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


DEFAULT_MODEL = "@cf/black-forest-labs/flux-1-schnell"


class ImageProviderUnavailable(RuntimeError):
    pass


def credentials_available(env: dict | None = None) -> bool:
    values = os.environ if env is None else env
    return bool(values.get("CLOUDFLARE_ACCOUNT_ID") and values.get("CLOUDFLARE_API_TOKEN"))


def generate_image(
    prompt: str,
    output_path: Path,
    *,
    env: dict | None = None,
    timeout: int = 90,
) -> dict:
    """Generate one image; return skipped when not explicitly configured."""
    values = os.environ if env is None else env
    account_id = values.get("CLOUDFLARE_ACCOUNT_ID", "").strip()
    token = values.get("CLOUDFLARE_API_TOKEN", "").strip()
    if not account_id or not token:
        return {"status": "skipped", "reason": "cloudflare_credentials_missing"}
    if not prompt or len(prompt) > 2048:
        raise ValueError("Image prompt must contain 1–2048 characters")

    model = values.get("CLOUDFLARE_IMAGE_MODEL", DEFAULT_MODEL).strip()
    endpoint = (
        "https://api.cloudflare.com/client/v4/accounts/"
        + quote(account_id, safe="")
        + "/ai/run/"
        + quote(model, safe="@/-")
    )
    payload = json.dumps({"prompt": prompt, "steps": 4}).encode("utf-8")
    request = Request(
        endpoint,
        data=payload,
        headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        # Never include request headers or credentials in diagnostics.
        detail = exc.read(500).decode("utf-8", "replace")
        raise ImageProviderUnavailable(
            f"Cloudflare image request failed (HTTP {exc.code}): {detail[:300]}"
        ) from None
    except (URLError, TimeoutError) as exc:
        raise ImageProviderUnavailable(f"Cloudflare image request unavailable: {type(exc).__name__}") from None

    encoded = (result.get("result") or {}).get("image")
    if not encoded:
        raise ImageProviderUnavailable("Cloudflare response did not contain result.image")
    try:
        image_bytes = base64.b64decode(encoded, validate=True)
    except (ValueError, TypeError) as exc:
        raise ImageProviderUnavailable("Cloudflare returned invalid base64 image data") from exc
    if not (image_bytes.startswith(b"\xff\xd8\xff") or image_bytes.startswith(b"\x89PNG\r\n\x1a\n")):
        raise ImageProviderUnavailable("Cloudflare returned an unsupported image format")

    output_path = Path(output_path)
    if image_bytes.startswith(b"\\x89PNG\\r\\n\\x1a\\n"):
        output_path = output_path.with_suffix(".png")
    else:
        output_path = output_path.with_suffix(".jpg")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = output_path.with_suffix(output_path.suffix + ".tmp")
    temporary.write_bytes(image_bytes)
    temporary.replace(output_path)
    return {
        "status": "generated",
        "provider": "cloudflare-workers-ai",
        "model": model,
        "license": "Apache-2.0 (FLUX.1 schnell model)",
        "file": output_path.name,
        "bytes": len(image_bytes),
    }
