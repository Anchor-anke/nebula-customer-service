from __future__ import annotations

from dataclasses import dataclass, field

from nebula_cs.types import DialogMode


@dataclass
class Understanding:
    needs_clarification: bool
    clarification_question: str | None
    sub_queries: list[str]
    normalized_text: str
    dialog_mode: DialogMode
    banned_hits: list[str] = field(default_factory=list)
    """检测到的禁止项触发（如方言词），用于生成层降权。"""
