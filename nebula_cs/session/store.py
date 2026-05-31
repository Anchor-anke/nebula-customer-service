from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from nebula_cs.session.models import Message, Session, SessionState


def _msg_to_json(m: Message) -> dict[str, Any]:
    return {
        "role": m.role,
        "content": m.content,
        "ts": m.ts.isoformat(),
        "metadata": m.metadata,
    }


def _msg_from_json(d: dict[str, Any]) -> Message:
    return Message(
        role=d["role"],
        content=d["content"],
        ts=datetime.fromisoformat(d["ts"]),
        metadata=dict(d.get("metadata") or {}),
    )


def _session_to_json(s: Session) -> dict[str, Any]:
    return {
        "session_id": s.session_id,
        "created_at": s.created_at.isoformat(),
        "closed_at": s.closed_at.isoformat() if s.closed_at else None,
        "state": s.state.value,
        "messages": [_msg_to_json(m) for m in s.messages],
    }


def _session_from_json(d: dict[str, Any]) -> Session:
    return Session(
        session_id=d["session_id"],
        created_at=datetime.fromisoformat(d["created_at"]),
        closed_at=datetime.fromisoformat(d["closed_at"]) if d.get("closed_at") else None,
        state=SessionState(d["state"]),
        messages=[_msg_from_json(m) for m in d.get("messages", [])],
    )


class JsonSessionStore:
    """按会话 JSON 文件持久化（Demo 级）。"""

    def __init__(self, base_dir: Path) -> None:
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def path_for(self, session_id: str) -> Path:
        safe = "".join(c for c in session_id if c.isalnum() or c in "-_")
        return self.base_dir / f"{safe}.json"

    def save(self, session: Session) -> None:
        p = self.path_for(session.session_id)
        payload = json.dumps(_session_to_json(session), ensure_ascii=False, indent=2)
        p.write_text(payload, encoding="utf-8")

    def load(self, session_id: str) -> Session | None:
        p = self.path_for(session_id)
        if not p.is_file():
            return None
        data = json.loads(p.read_text(encoding="utf-8"))
        return _session_from_json(data)

    def delete(self, session_id: str) -> None:
        p = self.path_for(session_id)
        if p.is_file():
            p.unlink()
