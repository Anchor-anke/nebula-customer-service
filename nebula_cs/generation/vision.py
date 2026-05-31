from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Protocol

from nebula_cs.config import Settings


class VisionClient(Protocol):
    async def analyze_image(
        self,
        *,
        system: str,
        user_text: str,
        image_base64: str,
        image_mime: str,
    ) -> str: ...


class _BaseVision(ABC):
    @abstractmethod
    async def analyze_image(
        self,
        *,
        system: str,
        user_text: str,
        image_base64: str,
        image_mime: str,
    ) -> str: ...


class FakeVisionClient(_BaseVision):
    async def analyze_image(
        self,
        *,
        system: str,
        user_text: str,
        image_base64: str,
        image_mime: str,
    ) -> str:
        _ = (system, user_text, image_base64, image_mime)
        return "我这边暂时看不了图，您可以用文字描述一下商品或订单情况吗？"


class GlmVisionClient(_BaseVision):
    """智谱 GLM-4V 系列（OpenAI 兼容多模态）。"""

    def __init__(self, *, api_base: str, api_key: str, model: str, timeout_s: float = 120.0) -> None:
        self._api_base = api_base.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._timeout_s = timeout_s

    async def analyze_image(
        self,
        *,
        system: str,
        user_text: str,
        image_base64: str,
        image_mime: str,
    ) -> str:
        import httpx

        mime = image_mime if image_mime.startswith("image/") else f"image/{image_mime}"
        data_url = f"data:{mime};base64,{image_base64}"
        url = f"{self._api_base}/chat/completions"
        headers = {"Authorization": f"Bearer {self._api_key}"}
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": [
                {"role": "system", "content": system},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_text},
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ],
                },
            ],
            "temperature": 0.6,
        }
        async with httpx.AsyncClient(timeout=self._timeout_s) as client:
            r = await client.post(url, headers=headers, json=payload)
            r.raise_for_status()
            data = r.json()
        return str(data["choices"][0]["message"]["content"])


def build_vision_client(settings: Settings) -> VisionClient:
    key = settings.glm_vision_api_key
    if not key:
        return FakeVisionClient()
    return GlmVisionClient(
        api_base=settings.glm_vision_api_base,
        api_key=key,
        model=settings.glm_vision_model,
    )
