from __future__ import annotations

from datetime import datetime, timezone

import pytest

from nebula_cs.clock import FrozenClock
from nebula_cs.knowledge.adapters import fuse_hits
from nebula_cs.knowledge.demo_seed import ensure_demo_dataset
from nebula_cs.knowledge.engine import KnowledgeEngine
from nebula_cs.knowledge.types import KnowledgeHit, SourceType
from nebula_cs.session.service import SessionService
from nebula_cs.session.store import JsonSessionStore


def test_dataset_scenarios(settings) -> None:
    ensure_demo_dataset(settings.nebula_demo_data_dir)
    eng = KnowledgeEngine(settings.nebula_demo_data_dir)

    r1 = eng.retrieve("SKU-XY-001 库存")
    assert r1.hits
    assert any("SKU-XY-001" in (h.metadata.get("sku") or "") for h in r1.hits)

    r2 = eng.retrieve("几天内可以退货")
    assert r2.hits
    assert any("退" in h.snippet for h in r2.hits)

    r3 = eng.retrieve("App 绑定失败")
    assert r3.hits

    r4 = eng.retrieve("缺货神器X999")
    assert r4.best_score() < 0.34


def test_session_archive(settings) -> None:
    ensure_demo_dataset(settings.nebula_demo_data_dir)
    clock = FrozenClock(datetime(2026, 1, 1, tzinfo=timezone.utc))
    store = JsonSessionStore(settings.sessions_dir)
    svc = SessionService(
        store=store,
        archive_dir=settings.archive_dir,
        clock=clock,
        retention_days=30,
    )
    s = svc.create_session()
    svc.append_message(s.session_id, "user", "你好")
    svc.close_session(s.session_id)
    assert svc.archive_due_sessions() == []
    clock.advance(31)
    archived = svc.archive_due_sessions()
    assert s.session_id in archived
    assert (settings.archive_dir / f"{s.session_id}.json").is_file()


def test_session_missing_raises(settings) -> None:
    store = JsonSessionStore(settings.sessions_dir)
    clock = FrozenClock(datetime.now(timezone.utc))
    svc = SessionService(store=store, archive_dir=settings.archive_dir, clock=clock)
    with pytest.raises(KeyError):
        svc.append_message("nope", "user", "x")


def test_fuse_marks_price_conflict() -> None:
    hits = [
        KnowledgeHit(
            source=SourceType.DATABASE,
            title="a",
            snippet="s",
            score=0.5,
            metadata={"sku": "S1", "price_yuan": 10.0},
        ),
        KnowledgeHit(
            source=SourceType.DATABASE,
            title="b",
            snippet="t",
            score=0.6,
            metadata={"sku": "S1", "price_yuan": 20.0},
        ),
    ]
    fused = fuse_hits(hits)
    assert any(h.conflict for h in fused)
