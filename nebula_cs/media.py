from __future__ import annotations

import base64


class ImageValidationError(ValueError):
    pass


def detect_image_mime(raw: bytes) -> str | None:
    if raw.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if raw.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if raw.startswith(b"GIF87a") or raw.startswith(b"GIF89a"):
        return "image/gif"
    if len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "image/webp"
    return None


def normalize_image_payload(
    image_base64: str,
    *,
    declared_mime: str | None,
    max_bytes: int,
) -> tuple[str, str]:
    """校验并返回 (base64, mime)。"""
    try:
        raw = base64.b64decode(image_base64, validate=True)
    except Exception as exc:
        raise ImageValidationError("图片数据无效") from exc
    if not raw:
        raise ImageValidationError("图片为空")
    if len(raw) > max_bytes:
        mb = max(1, max_bytes // (1024 * 1024))
        raise ImageValidationError(f"图片不能超过 {mb}MB")
    detected = detect_image_mime(raw)
    if detected is None:
        raise ImageValidationError("仅支持 JPG / PNG / WebP / GIF")
    if declared_mime and declared_mime not in (detected, declared_mime.replace("jpg", "jpeg")):
        # 声明与魔数不一致时以检测结果为准
        _ = declared_mime
    return image_base64, detected
