from __future__ import annotations

import asyncio
import random
from dataclasses import dataclass, field

from nebula_cs.config import Settings


@dataclass
class PendingInput:
    text: str
    image_base64: str | None = None
    image_mime: str | None = None


@dataclass
class _SessionQueue:
    version: int = 0
    pending: list[PendingInput] = field(default_factory=list)
    lock: asyncio.Lock = field(default_factory=asyncio.Lock)


class TurnCoordinator:
    """合并短时间内的连续用户输入；在随机思考延迟内若再有输入则重新等待。"""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._sessions: dict[str, _SessionQueue] = {}

    def _queue(self, session_id: str) -> _SessionQueue:
        if session_id not in self._sessions:
            self._sessions[session_id] = _SessionQueue()
        return self._sessions[session_id]

    def register(
        self,
        session_id: str,
        text: str,
        *,
        image_base64: str | None = None,
        image_mime: str | None = None,
    ) -> int:
        q = self._queue(session_id)
        q.version += 1
        q.pending.append(
            PendingInput(
                text=text,
                image_base64=image_base64,
                image_mime=image_mime,
            )
        )
        return q.version

    def current_version(self, session_id: str) -> int:
        return self._queue(session_id).version

    @staticmethod
    def combine_text(parts: list[PendingInput]) -> str:
        lines = [p.text.strip() for p in parts if p.text.strip()]
        return "\n".join(lines)

    @staticmethod
    def latest_image(parts: list[PendingInput]) -> tuple[str | None, str | None]:
        for p in reversed(parts):
            if p.image_base64:
                return p.image_base64, p.image_mime
        return None, None

    def _think_seconds(self) -> float:
        lo = self._settings.nebula_think_min_ms / 1000.0
        hi = self._settings.nebula_think_max_ms / 1000.0
        if hi <= 0 and lo <= 0:
            return 0.0
        return random.uniform(lo, max(lo, hi))

    async def wait_until_ready(self, session_id: str, version: int) -> bool:
        """防抖 + 随机思考时长；若期间有新输入（version 变化）返回 False。"""
        debounce_s = max(0.0, self._settings.nebula_user_debounce_ms / 1000.0)
        poll = 0.15
        q = self._queue(session_id)

        while True:
            stable = 0.0
            while stable < debounce_s:
                if q.version != version:
                    return False
                await asyncio.sleep(poll)
                stable += poll

            think_total = self._think_seconds()
            elapsed = 0.0
            while elapsed < think_total:
                if q.version != version:
                    return False
                step = min(poll, think_total - elapsed)
                await asyncio.sleep(step)
                elapsed += step
            return True

    def take_pending(self, session_id: str, version: int) -> list[PendingInput] | None:
        q = self._queue(session_id)
        if q.version != version or not q.pending:
            return None
        items = list(q.pending)
        q.pending.clear()
        return items
