from __future__ import annotations

from datetime import datetime, timezone

import pytest

from nebula_cs.chat_service import ChatService
from nebula_cs.clock import FrozenClock
from nebula_cs.config import Settings
from nebula_cs.knowledge.demo_seed import ensure_demo_dataset
from nebula_cs.knowledge.engine import KnowledgeEngine
from nebula_cs.session.service import SessionService
from nebula_cs.session.store import JsonSessionStore
from nebula_cs.types import DialogMode


@pytest.fixture()
def chat_service(settings: Settings) -> ChatService:
    ensure_demo_dataset(settings.nebula_demo_data_dir)
    store = JsonSessionStore(settings.sessions_dir)
    sessions = SessionService(
        store=store,
        archive_dir=settings.archive_dir,
        clock=FrozenClock(datetime(2026, 5, 1, tzinfo=timezone.utc)),
    )
    knowledge = KnowledgeEngine(settings.nebula_demo_data_dir)
    return ChatService(settings=settings, sessions=sessions, knowledge=knowledge)


@pytest.mark.asyncio
async def test_dialog_one_one(chat_service: ChatService) -> None:
    sid = chat_service.create_session()
    res = await chat_service.handle_turn(
        sid,
        "几天内可以退货？",
        debug_dialog_mode=DialogMode.ONE_ONE,
    )
    assert len(res.chunks) >= 1
    assert any("天" in c for c in res.chunks)


@pytest.mark.asyncio
async def test_dialog_one_many(chat_service: ChatService) -> None:
    sid = chat_service.create_session()
    res = await chat_service.handle_turn(sid, "请说明", debug_dialog_mode=DialogMode.ONE_MANY)
    assert len(res.chunks) > 1


@pytest.mark.asyncio
async def test_dialog_many_many(chat_service: ChatService) -> None:
    sid = chat_service.create_session()
    res = await chat_service.handle_turn(
        sid,
        "任意",
        debug_dialog_mode=DialogMode.MANY_MANY,
    )
    blob = "\n".join(res.chunks)
    assert "退货" in blob and ("发货" in blob or "绑定" in blob)


@pytest.mark.asyncio
async def test_dialog_many_one(chat_service: ChatService) -> None:
    sid = chat_service.create_session()
    res = await chat_service.handle_turn(
        sid,
        "任意",
        debug_dialog_mode=DialogMode.MANY_ONE,
    )
    assert len(res.chunks) == 1


@pytest.mark.asyncio
async def test_stream_turn_done_marker(chat_service: ChatService) -> None:
    sid = chat_service.create_session()
    events: list[dict[str, object]] = []
    async for ev in chat_service.stream_turn(
        sid,
        "几天内可以退货？",
        debug_dialog_mode=DialogMode.ONE_ONE,
    ):
        events.append(ev)
    assert events[-1]["done"] is True
    assert any(ev.get("phase") == "thinking" for ev in events)
