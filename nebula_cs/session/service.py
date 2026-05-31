from __future__ import annotations

from dataclasses import replace
from datetime import timedelta
from pathlib import Path

from nebula_cs.clock import Clock
from nebula_cs.session.models import Message, Role, Session, SessionState
from nebula_cs.session.store import JsonSessionStore


class SessionService:
    """会话生命周期、最近消息窗口、关闭与归档。"""

    def __init__(
        self,
        *,
        store: JsonSessionStore,
        archive_dir: Path,
        clock: Clock,
        retention_days: int = 30,
        recent_message_limit: int = 30,
    ) -> None:
        self._store = store
        self._archive_dir = Path(archive_dir)
        self._archive_dir.mkdir(parents=True, exist_ok=True)
        self._clock = clock
        self._retention = retention_days
        self._recent_limit = recent_message_limit

    def create_session(self, session_id: str | None = None) -> Session:
        s = Session.new(self._clock.now(), session_id=session_id)
        self._store.save(s)
        return s

    def get(self, session_id: str) -> Session | None:
        return self._store.load(session_id)

    def append_message(self, session_id: str, role: Role, content: str, **meta: object) -> Session:
        s = self._require(session_id)
        md = {k: v for k, v in meta.items() if v is not None}
        msg = Message(role=role, content=content, ts=self._clock.now(), metadata=md)
        s.messages.append(msg)
        self._store.save(s)
        return s

    def recent_context(self, session_id: str) -> list[Message]:
        s = self._require(session_id)
        return s.messages[-self._recent_limit :]

    def close_session(self, session_id: str) -> Session:
        s = self._require(session_id)
        if s.state != SessionState.ACTIVE:
            return s
        s = replace(s, state=SessionState.CLOSED, closed_at=self._clock.now())
        self._store.save(s)
        return s

    def archive_due_sessions(self) -> list[str]:
        """将会话结束后超过保留期的会话写入归档目录（幂等：已归档则跳过）。"""
        archived: list[str] = []
        now = self._clock.now()
        for path in self._store.base_dir.glob("*.json"):
            sid = path.stem
            s = self._store.load(sid)
            if s is None or s.state != SessionState.CLOSED or s.closed_at is None:
                continue
            if now < s.closed_at + timedelta(days=self._retention):
                continue
            out = self._archive_dir / f"{s.session_id}.json"
            if not out.exists():
                out.write_text(path.read_text(encoding="utf-8"), encoding="utf-8")
            s2 = replace(s, state=SessionState.ARCHIVED)
            self._store.save(s2)
            archived.append(s.session_id)
        return archived

    def _require(self, session_id: str) -> Session:
        s = self._store.load(session_id)
        if s is None:
            raise KeyError(session_id)
        return s
