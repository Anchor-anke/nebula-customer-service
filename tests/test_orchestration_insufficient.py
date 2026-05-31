from __future__ import annotations

from nebula_cs.insufficient.decision import InsufficientKind, decide_insufficiency
from nebula_cs.knowledge.types import KnowledgeHit, RetrievalResult, SourceType
from nebula_cs.orchestration.models import Understanding
from nebula_cs.orchestration.pipeline import Orchestrator
from nebula_cs.types import DialogMode


def test_orchestrator_splits_and_typos() -> None:
    orch = Orchestrator()
    u = orch.understand("俺想退货和换货流程？另外几天内能退？", debug_dialog_mode=DialogMode.AUTO)
    assert "退货" in u.normalized_text
    assert len(u.sub_queries) >= 1


def test_orchestrator_clarify_branch() -> None:
    orch = Orchestrator()
    u = orch.understand("它")
    assert u.needs_clarification is True


def test_orchestrator_forced_modes() -> None:
    orch = Orchestrator()
    u = orch.understand("任意", debug_dialog_mode=DialogMode.ONE_MANY)
    assert u.dialog_mode == DialogMode.ONE_MANY


def test_insufficient_experience_when_weak(settings) -> None:
    u = Understanding(
        needs_clarification=False,
        clarification_question=None,
        sub_queries=["缺货神器X999"],
        normalized_text="缺货神器X999",
        dialog_mode=DialogMode.ONE_ONE,
    )
    r = RetrievalResult(query="x", hits=[])
    d = decide_insufficiency(settings, u, r)
    assert d is not None
    assert d.kind == InsufficientKind.EXPERIENCE_ANSWER


def test_insufficient_none_when_strong(settings) -> None:
    u = Understanding(
        needs_clarification=False,
        clarification_question=None,
        sub_queries=["SKU-XY-001"],
        normalized_text="SKU-XY-001",
        dialog_mode=DialogMode.ONE_ONE,
    )
    hit = KnowledgeHit(
        source=SourceType.DATABASE,
        title="t",
        snippet="SKU-XY-001 库存 10",
        score=0.9,
        metadata={"sku": "SKU-XY-001"},
    )
    r = RetrievalResult(query="q", hits=[hit])
    assert decide_insufficiency(settings, u, r) is None
