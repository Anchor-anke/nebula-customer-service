from __future__ import annotations

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from nebula_cs.chat_service import ChatService
from nebula_cs.clock import SystemClock
from nebula_cs.config import Settings, get_settings, resolve_text_api
from nebula_cs.media import ImageValidationError
from nebula_cs.knowledge.demo_seed import ensure_demo_dataset
from nebula_cs.knowledge.engine import KnowledgeEngine
from nebula_cs.session.service import SessionService
from nebula_cs.session.store import JsonSessionStore
from nebula_cs.types import DialogMode


class MessageIn(BaseModel):
    content: str = Field(default="")
    image_base64: str | None = None
    image_mime: str | None = None
    debug_dialog_mode: DialogMode | None = None


@dataclass
class AppState:
    settings: Settings
    chat: ChatService
    sessions: SessionService


def _state(request: Request) -> AppState:
    return cast(AppState, request.app.state)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    ensure_demo_dataset(settings.nebula_demo_data_dir)
    settings.sessions_dir.mkdir(parents=True, exist_ok=True)
    settings.archive_dir.mkdir(parents=True, exist_ok=True)
    store = JsonSessionStore(settings.sessions_dir)
    sessions = SessionService(
        store=store,
        archive_dir=settings.archive_dir,
        clock=SystemClock(),
    )
    knowledge = KnowledgeEngine(settings.nebula_demo_data_dir)
    chat = ChatService(settings=settings, sessions=sessions, knowledge=knowledge)
    # Starlette 将 app.state 标为 State；运行时可直接挂自定义对象
    app.state = cast(Any, AppState(settings=settings, chat=chat, sessions=sessions))
    yield


app = FastAPI(title="星云市集智能客服 Demo", lifespan=lifespan)
_STATIC = Path(__file__).resolve().parent / "static"
app.mount("/static", StaticFiles(directory=str(_STATIC)), name="static")


@app.get("/", response_class=HTMLResponse)
async def index() -> str:
    return (_STATIC / "index.html").read_text(encoding="utf-8")


@app.get("/api/config")
async def public_config(request: Request) -> dict[str, Any]:
    s = _state(request).settings
    text_key, _, _ = resolve_text_api(s)
    return {
        "llm_configured": bool(text_key),
        "text_configured": bool(text_key),
        "vision_configured": bool(s.glm_vision_api_key),
        "think_min_ms": s.nebula_think_min_ms,
        "think_max_ms": s.nebula_think_max_ms,
        "user_debounce_ms": s.nebula_user_debounce_ms,
        "chunk_delay_min_ms": s.nebula_chunk_delay_min_ms,
        "chunk_delay_max_ms": s.nebula_chunk_delay_max_ms,
    }


@app.post("/api/sessions")
async def create_session(request: Request) -> dict[str, str]:
    s = _state(request).sessions.create_session()
    return {"session_id": s.session_id}


@app.post("/api/sessions/{session_id}/messages")
async def post_message(session_id: str, body: MessageIn, request: Request) -> dict[str, Any]:
    state = _state(request)
    if state.sessions.get(session_id) is None:
        raise HTTPException(status_code=404, detail="session not found")
    try:
        result = await state.chat.handle_turn(
            session_id,
            body.content,
            image_base64=body.image_base64,
            image_mime=body.image_mime,
            debug_dialog_mode=body.debug_dialog_mode,
        )
    except ImageValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {
        "chunks": result.chunks,
        "decision": result.decision.kind.value if result.decision else None,
    }


@app.post("/api/sessions/{session_id}/messages/stream")
async def post_message_stream(
    session_id: str,
    body: MessageIn,
    request: Request,
) -> StreamingResponse:
    state = _state(request)
    if state.sessions.get(session_id) is None:
        raise HTTPException(status_code=404, detail="session not found")

    async def gen() -> AsyncIterator[str]:
        async for chunk in state.chat.stream_turn(
            session_id,
            body.content,
            image_base64=body.image_base64,
            image_mime=body.image_mime,
            debug_dialog_mode=body.debug_dialog_mode,
        ):
            yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")
