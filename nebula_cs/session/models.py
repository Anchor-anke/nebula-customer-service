from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Literal
from uuid import uuid4


class SessionState(str, Enum):
    ACTIVE = "active"
    CLOSED = "closed"
    ARCHIVED = "archived"


Role = Literal["user", "assistant", "system"]


@dataclass
class Message:
    role: Role
    content: str
    ts: datetime
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class Session:
    session_id: str
    created_at: datetime
    state: SessionState
    messages: list[Message] = field(default_factory=list)
    closed_at: datetime | None = None

    @staticmethod
    def new(now: datetime, session_id: str | None = None) -> Session:
        return Session(
            session_id=session_id or str(uuid4()),
            created_at=now,
            state=SessionState.ACTIVE,
        )
