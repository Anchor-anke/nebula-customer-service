from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Protocol, TypedDict

from nebula_cs.config import Settings, resolve_text_api


class ChatMessage(TypedDict):
    role: str
    content: str


class LLMClient(Protocol):
    async def complete(self, messages: list[ChatMessage], **kwargs: Any) -> str: ...


class _BaseLLM(ABC):
    @abstractmethod
    async def complete(self, messages: list[ChatMessage], **kwargs: Any) -> str: ...


def _blob(messages: list[ChatMessage]) -> str:
    return "\n".join(f"{m['role']}: {m['content']}" for m in messages)


class FakeLLMClient(_BaseLLM):
    """无密钥时的确定性回复（口吻贴近真人客服）。"""

    async def complete(self, messages: list[ChatMessage], **kwargs: Any) -> str:
        _ = kwargs
        blob = _blob(messages)
        user = ""
        for m in reversed(messages):
            if m["role"] == "user":
                user = m["content"]
                break

        if "DIALOG_MODE=one_many" in blob or "一问多答" in blob:
            return (
                "好的，给您分几条说清楚哈。\n\n"
                "签收后 7 天内、商品完好一般可以走无理由退货，数码类激活后规则会不一样。\n\n"
                "您要是已经下单了，把订单号发我，我帮您对着仓库状态看一眼。"
            )
        if "DIALOG_MODE=many_one" in blob or "多问一答" in blob:
            return (
                "简单说：退货一般签收 7 天内可申请，衣服这类现货通常 48 小时内会发货，"
                "您把想买的款式或 SKU 发我，我帮您查库存。"
            )
        if "DIALOG_MODE=many_many" in blob or "多问多答" in blob:
            return (
                "关于退货：签收 7 天内、东西完好基本都能申请。\n\n"
                "关于发货：现货一般两天内出仓。\n\n"
                "关于绑定失败：可以先退出账号清一下缓存，再看短信权限是否打开。"
            )
        if "缺货神器X999" in user or "缺货神器X999" in blob:
            return (
                "这款我这边暂时没查到记录，可能是下架或名称不一致。"
                "您方便发个链接或截图吗？我帮您再核对一下。"
            )
        if "SKU-XY-001" in blob or "001" in user:
            return "001 这款目前仓库还有货，具体库存以页面为准，您要的话我可以帮您留一下注意事项。"
        if "几天" in user and ("退" in user or "换" in user):
            return "一般是签收后 7 天内可以申请无理由退货，记得商品和附件要齐全哈。"
        if "绑定" in user:
            return "绑定失败的话，先试试退出重新登录，再检查一下短信权限；还不行您把手机号后四位发我看看。"
        if "衣服" in user or "橱窗" in user or "买" in user:
            return (
                "可以的～您看中的是哪一款？发个商品名或链接给我，"
                "我帮您看下库存和尺码，顺便说下大概多久能到。"
            )
        return "好的，我这边帮您查一下，您方便再具体说下是哪件商品或哪笔订单吗？"


class OpenAICompatibleClient(_BaseLLM):
    def __init__(self, *, api_base: str, api_key: str, model: str, timeout_s: float = 90.0) -> None:
        self._api_base = api_base.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._timeout_s = timeout_s

    async def complete(self, messages: list[ChatMessage], **kwargs: Any) -> str:
        import httpx

        url = f"{self._api_base}/chat/completions"
        headers = {"Authorization": f"Bearer {self._api_key}"}
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "temperature": float(kwargs.get("temperature", 0.65)),
        }
        async with httpx.AsyncClient(timeout=self._timeout_s) as client:
            r = await client.post(url, headers=headers, json=payload)
            r.raise_for_status()
            data = r.json()
        return str(data["choices"][0]["message"]["content"])


def build_llm_client(settings: Settings) -> LLMClient:
    key, api_base, model = resolve_text_api(settings)
    if not key:
        return FakeLLMClient()
    return OpenAICompatibleClient(
        api_base=api_base,
        api_key=key,
        model=model,
    )
