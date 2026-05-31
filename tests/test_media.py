import base64

import pytest

from nebula_cs.media import ImageValidationError, normalize_image_payload

# minimal 1x1 png
PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=="
)


def test_normalize_png() -> None:
    b64 = base64.b64encode(PNG_1X1).decode("ascii")
    out_b64, mime = normalize_image_payload(b64, declared_mime="image/png", max_bytes=100_000)
    assert mime == "image/png"
    assert out_b64 == b64


def test_reject_invalid() -> None:
    with pytest.raises(ImageValidationError):
        normalize_image_payload("not-valid", declared_mime=None, max_bytes=1000)
