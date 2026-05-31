from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from nebula_cs.config import Settings
from nebula_cs.knowledge.types import RetrievalResult
from nebula_cs.orchestration.models import Understanding


class InsufficientKind(str, Enum):
    CLARIFY = "clarify"
    EXPERIENCE_ANSWER = "experience_answer"
    COLLECT_CONTACT = "collect_contact"
    DEFERRED_HUMAN_PLACEHOLDER = "deferred_human_placeholder"


@dataclass(frozen=True)
class InsufficientDecision:
    kind: InsufficientKind
    rationale: str
    contact_prompt: str | None = None


def decide_insufficiency(
    settings: Settings,
    u: Understanding,
    r: RetrievalResult,
) -> InsufficientDecision | None:
    """资料不足决策：若检索足够则返回 None。"""
    if u.needs_clarification:
        return InsufficientDecision(
            kind=InsufficientKind.CLARIFY,
            rationale="理解模块认为信息不足，需要追问澄清。",
        )

    if r.has_strong_hit(threshold=0.34):
        return None

    text = u.normalized_text
    if any(k in text for k in ("联系方式", "电话", "微信", "邮箱")) and any(
        k in text for k in ("给", "留", "发我")
    ):
        return InsufficientDecision(
            kind=InsufficientKind.COLLECT_CONTACT,
            rationale="用户显式请求联系方式（Demo 占位）。",
            contact_prompt="请留下您的手机号或邮箱（Demo 不会真实外呼，仅用于流程占位）。",
        )

    handoff_keys = ("人工", "转人工", "客服电话")
    if settings.nebula_human_handoff_enabled and any(k in text for k in handoff_keys):
        return InsufficientDecision(
            kind=InsufficientKind.DEFERRED_HUMAN_PLACEHOLDER,
            rationale="转人工能力占位（当前 feature flag 关闭时不应展示为可执行）",
        )

    return InsufficientDecision(
        kind=InsufficientKind.EXPERIENCE_ANSWER,
        rationale="检索命中弱或无命中：Demo 走经验/常识补答（不得捏造库内字段）。",
    )
