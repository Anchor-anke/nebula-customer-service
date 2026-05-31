from __future__ import annotations

import re

from nebula_cs.orchestration.models import Understanding
from nebula_cs.types import DialogMode


_TYPO_MAP = {
    "退或": "退货",
    "换或": "换货",
}

_DIALECT_HINTS = ("俺", "咱", "嘎哈", "咋整")


class Orchestrator:
    """轻量规则编排：多问题拆分、追问、禁止项粗检、对话形态推断。"""

    def __init__(self, *, default_dialog_mode: DialogMode = DialogMode.AUTO) -> None:
        self._default_mode = default_dialog_mode

    def understand(
        self,
        user_text: str,
        *,
        debug_dialog_mode: DialogMode | None = None,
    ) -> Understanding:
        text = user_text.strip()
        for a, b in _TYPO_MAP.items():
            text = text.replace(a, b)

        banned: list[str] = []
        for w in _DIALECT_HINTS:
            if w in text:
                banned.append(f"dialect_hint:{w}")

        mode = debug_dialog_mode or self._default_mode
        if mode == DialogMode.AUTO:
            mode = self._infer_mode(text)

        subqs = self._split_questions(text)
        needs_clar = False
        cq: str | None = None
        if len(text) < 2:
            needs_clar = True
            cq = "嗯，方便再具体说一下吗？"
        elif text in {"它", "这个", "那个"}:
            needs_clar = True
            cq = "您说的是哪一件商品或哪一笔订单呀？"

        return Understanding(
            needs_clarification=needs_clar,
            clarification_question=cq,
            sub_queries=subqs if not needs_clar else [text],
            normalized_text=text,
            dialog_mode=mode,
            banned_hits=banned,
        )

    def polish_generator_constraints(self, u: Understanding) -> str:
        """兼容旧调用；实际提示词见 generation.prompts。"""
        _ = u
        return ""

    def _infer_mode(self, text: str) -> DialogMode:
        q_marks = text.count("？") + text.count("?")
        if any(k in text for k in ("详细说说", "分别", "逐条", "展开讲讲", "分几条")):
            return DialogMode.ONE_MANY
        if any(k in text for k in ("一句话", "概括", "总结成一句", "简单说")):
            return DialogMode.MANY_ONE
        if q_marks >= 2:
            return DialogMode.MANY_MANY
        if "和" in text and len(text) > 14 and text.count("和") >= 1:
            parts = self._split_questions(text)
            if len(parts) >= 2:
                return DialogMode.MANY_MANY
        if "；" in text and len(text) > 12:
            return DialogMode.MANY_MANY
        if len(text) <= 12 and q_marks <= 1:
            return DialogMode.ONE_ONE
        return DialogMode.ONE_MANY

    def _split_questions(self, text: str) -> list[str]:
        chunks = re.split(r"[？?；;]+", text)
        parts = [c.strip() for c in chunks if c.strip()]
        if (
            len(parts) <= 1
            and "和" in text
            and len(text) > 10
            and text.count("和") == 1
        ):
            a, _, rest = text.partition("和")
            if len(a) > 2 and len(rest) > 2:
                return [a.strip(), rest.strip()]
        return parts or [text]
