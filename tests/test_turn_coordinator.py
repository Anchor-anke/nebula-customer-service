from __future__ import annotations

import asyncio

import pytest

from nebula_cs.config import Settings
from nebula_cs.turn_coordinator import TurnCoordinator


@pytest.mark.asyncio
async def test_coordinator_restarts_when_new_input_during_think(settings: Settings) -> None:
    settings = settings.model_copy(
        update={
            "nebula_user_debounce_ms": 0,
            "nebula_think_min_ms": 200,
            "nebula_think_max_ms": 200,
        }
    )
    coord = TurnCoordinator(settings)
    sid = "s1"
    v1 = coord.register(sid, "第一条")

    async def wait_v1() -> bool:
        return await coord.wait_until_ready(sid, v1)

    task = asyncio.create_task(wait_v1())
    await asyncio.sleep(0.05)
    v2 = coord.register(sid, "第二条")
    assert await task is False
    assert await coord.wait_until_ready(sid, v2) is True
    pending = coord.take_pending(sid, v2)
    assert pending is not None
    assert len(pending) == 2
