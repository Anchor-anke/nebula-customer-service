from __future__ import annotations

import asyncio
import random
from collections.abc import AsyncIterator
from dataclasses import dataclass

from nebula_cs.config import Settings
from nebula_cs.generation.chunking import chunk_for_dialog_mode
from nebula_cs.generation.llm import ChatMessage, build_llm_client
from nebula_cs.generation.prompts import build_reference_block, build_system_prompt, humanize_reply
from nebula_cs.generation.vision import VisionClient, build_vision_client
from nebula_cs.insufficient.decision import (
    InsufficientDecision,
    InsufficientKind,
    decide_insufficiency,
)
from nebula_cs.knowledge.engine import KnowledgeEngine
from nebula_cs.media import ImageValidationError, normalize_image_payload
from nebula_cs.orchestration.pipeline import Orchestrator
from nebula_cs.session.service import SessionService
from nebula_cs.turn_coordinator import TurnCoordinator
from nebula_cs.types import DialogMode


def _strip_over_apology(text: str) -> str:
    out = text
    for phrase in ("非常抱歉", "实在抱歉", "万分抱歉"):
        if out.count(phrase) > 1:
            idx = out.find(phrase)
            tail = out[idx + len(phrase) :]
            tail = tail.replace(phrase, "")
            out = out[: idx + len(phrase)] + tail
    return out


def _display_user_text(user_text: str, *, has_image: bool) -> str:
    t = user_text.strip()
    if has_image and t:
        return f"{t}\n[图片]"
    if has_image:
        return "[图片]"
    return t


@dataclass
class TurnResult:
    chunks: list[str]
    decision: InsufficientDecision | None
    dialog_mode: DialogMode
    used_vision: bool = False


class ChatService:
    def __init__(
        self,
        *,
        settings: Settings,
        sessions: SessionService,
        knowledge: KnowledgeEngine,
        orchestrator: Orchestrator | None = None,
        coordinator: TurnCoordinator | None = None,
    ) -> None:
        self._settings = settings
        self._sessions = sessions
        self._knowledge = knowledge
        self._orch = orchestrator or Orchestrator()
        self._coordinator = coordinator or TurnCoordinator(settings)
        self._llm = build_llm_client(settings)
        self._vision: VisionClient = build_vision_client(settings)

    def create_session(self, session_id: str | None = None) -> str:
        return self._sessions.create_session(session_id=session_id).session_id

    def _chunk_pause_seconds(self) -> float:
        lo = self._settings.nebula_chunk_delay_min_ms / 1000.0
        hi = self._settings.nebula_chunk_delay_max_ms / 1000.0
        if hi <= 0 and lo <= 0:
            return 0.0
        return random.uniform(lo, max(lo, hi))

    def _history_messages(self, session_id: str, *, limit: int = 12) -> list[ChatMessage]:
        msgs: list[ChatMessage] = []
        for m in self._sessions.recent_context(session_id)[-limit:]:
            if m.role in ("user", "assistant"):
                msgs.append({"role": m.role, "content": m.content})
        if msgs and msgs[-1]["role"] == "user":
            msgs.pop()
        return msgs

    async def _generate_reply(
        self,
        session_id: str,
        user_text: str,
        *,
        image_base64: str | None = None,
        image_mime: str | None = None,
        debug_dialog_mode: DialogMode | None = None,
    ) -> TurnResult:
        has_image = bool(image_base64)
        img_b64: str | None = None
        img_mime: str | None = None
        if has_image and image_base64 is not None:
            img_b64, img_mime = normalize_image_payload(
                image_base64,
                declared_mime=image_mime,
                max_bytes=self._settings.image_max_bytes,
            )

        effective_text = user_text.strip() or ("请帮我看看这张图片" if has_image else "")
        u = self._orch.understand(effective_text, debug_dialog_mode=debug_dialog_mode)

        if u.needs_clarification and u.clarification_question and not has_image:
            body = u.clarification_question
            self._sessions.append_message(session_id, "assistant", body, kind="clarify")
            return TurnResult(chunks=[body], decision=None, dialog_mode=u.dialog_mode)

        q = " | ".join(u.sub_queries) if u.sub_queries else u.normalized_text
        if has_image and not q.strip():
            q = "图片咨询"
        r = self._knowledge.retrieve(q)
        d = decide_insufficiency(self._settings, u, r) if not has_image else None

        if d is not None and d.kind == InsufficientKind.COLLECT_CONTACT:
            body = d.contact_prompt or "方便留一下您的手机号或邮箱吗？我们稍后给您回电（演示环境不会真实外呼）。"
            self._sessions.append_message(session_id, "assistant", body, kind="collect_contact")
            return TurnResult(chunks=[body], decision=d, dialog_mode=u.dialog_mode)

        if d is not None and d.kind == InsufficientKind.DEFERRED_HUMAN_PLACEHOLDER:
            body = "人工客服这边暂时走线下预约，我先帮您把问题记下来，您也可以先描述一下具体情况。"
            self._sessions.append_message(session_id, "assistant", body, kind="human_placeholder")
            return TurnResult(chunks=[body], decision=d, dialog_mode=u.dialog_mode)

        system = build_system_prompt(u)
        ref = build_reference_block(r)
        mode_tag = f"DIALOG_MODE={u.dialog_mode.value}"

        if has_image and img_b64 and img_mime:
            if not self._settings.glm_vision_api_key:
                body = "我这边暂时看不了图，您可以用文字说一下商品或订单情况吗？"
                self._sessions.append_message(session_id, "assistant", body, kind="answer")
                return TurnResult(chunks=[body], decision=None, dialog_mode=u.dialog_mode)

            vision_system = (
                system
                + "\n"
                + mode_tag
                + "\n"
                + ref
                + "\n请结合图片内容回答；看不清的地方要说明不确定。"
            )
            vision_user = effective_text or "请描述图片里与购物相关的问题，并给出建议。"
            raw = await self._vision.analyze_image(
                system=vision_system,
                user_text=vision_user,
                image_base64=img_b64,
                image_mime=img_mime,
            )
            text = humanize_reply(_strip_over_apology(raw))
            chunks = chunk_for_dialog_mode(
                text,
                u.dialog_mode,
                max_chunks=self._settings.nebula_max_chunks,
            )
            for i, c in enumerate(chunks):
                self._sessions.append_message(
                    session_id, "assistant", c, chunk_index=i, kind="answer"
                )
            return TurnResult(
                chunks=chunks,
                decision=None,
                dialog_mode=u.dialog_mode,
                used_vision=True,
            )

        messages: list[ChatMessage] = [
            {"role": "system", "content": system + "\n" + mode_tag},
            {"role": "system", "content": ref},
            *self._history_messages(session_id),
            {"role": "user", "content": effective_text},
        ]
        if d is not None and d.kind == InsufficientKind.EXPERIENCE_ANSWER:
            exp_note = "\n当前检索命中较弱：允许基于常识给建议，但不要编造具体 SKU 参数。"
            messages[0] = {
                "role": "system",
                "content": messages[0]["content"] + exp_note,
            }

        raw = await self._llm.complete(messages)
        text = humanize_reply(_strip_over_apology(raw))
        chunks = chunk_for_dialog_mode(
            text,
            u.dialog_mode,
            max_chunks=self._settings.nebula_max_chunks,
        )
        for i, c in enumerate(chunks):
            self._sessions.append_message(session_id, "assistant", c, chunk_index=i, kind="answer")
        return TurnResult(chunks=chunks, decision=d, dialog_mode=u.dialog_mode)

    async def _wait_and_flush_user(
        self,
        session_id: str,
        user_text: str,
        *,
        image_base64: str | None = None,
        image_mime: str | None = None,
    ) -> tuple[str, str | None, str | None] | None:
        """等待用户输入稳定 + 思考延迟，返回合并后的用户内容与图片。"""
        version = self._coordinator.register(
            session_id,
            user_text,
            image_base64=image_base64,
            image_mime=image_mime,
        )
        while True:
            ready = await self._coordinator.wait_until_ready(session_id, version)
            if ready:
                break
            version = self._coordinator.current_version(session_id)

        pending = self._coordinator.take_pending(session_id, version)
        if not pending:
            return None

        combined = self._coordinator.combine_text(pending)
        img_b64, img_mime = self._coordinator.latest_image(pending)
        has_image = bool(img_b64)
        if not combined.strip() and not has_image:
            raise ImageValidationError("请输入文字或上传图片")

        self._sessions.append_message(
            session_id,
            "user",
            _display_user_text(combined, has_image=has_image),
            has_image=has_image,
        )
        return combined, img_b64, img_mime

    async def handle_turn(
        self,
        session_id: str,
        user_text: str,
        *,
        image_base64: str | None = None,
        image_mime: str | None = None,
        debug_dialog_mode: DialogMode | None = None,
    ) -> TurnResult:
        flushed = await self._wait_and_flush_user(
            session_id,
            user_text,
            image_base64=image_base64,
            image_mime=image_mime,
        )
        if flushed is None:
            raise ImageValidationError("请输入文字或上传图片")
        combined, img_b64, img_mime = flushed
        return await self._generate_reply(
            session_id,
            combined,
            image_base64=img_b64,
            image_mime=img_mime,
            debug_dialog_mode=debug_dialog_mode,
        )

    async def stream_turn(
        self,
        session_id: str,
        user_text: str,
        *,
        image_base64: str | None = None,
        image_mime: str | None = None,
        debug_dialog_mode: DialogMode | None = None,
    ) -> AsyncIterator[dict[str, object]]:
        has_image = bool(image_base64)
        if not user_text.strip() and not has_image:
            yield {"error": "请输入文字或上传图片", "done": True}
            return

        version = self._coordinator.register(
            session_id,
            user_text,
            image_base64=image_base64,
            image_mime=image_mime,
        )
        yield {"phase": "thinking", "vision": has_image}

        while True:
            ready = await self._coordinator.wait_until_ready(session_id, version)
            if ready:
                break
            if self._coordinator.current_version(session_id) != version:
                return
            version = self._coordinator.current_version(session_id)
            yield {"phase": "thinking", "vision": has_image}

        try:
            pending = self._coordinator.take_pending(session_id, version)
            if not pending:
                return
            combined = self._coordinator.combine_text(pending)
            img_b64, img_mime = self._coordinator.latest_image(pending)
            has_image = bool(img_b64)
            if not combined.strip() and not has_image:
                yield {"error": "请输入文字或上传图片", "done": True}
                return

            self._sessions.append_message(
                session_id,
                "user",
                _display_user_text(combined, has_image=has_image),
                has_image=has_image,
            )

            result = await self._generate_reply(
                session_id,
                combined,
                image_base64=img_b64,
                image_mime=img_mime,
                debug_dialog_mode=debug_dialog_mode,
            )
        except ImageValidationError as exc:
            yield {"error": str(exc), "done": True}
            return

        pause = self._chunk_pause_seconds()
        for i, c in enumerate(result.chunks):
            if i > 0:
                yield {"phase": "typing", "vision": result.used_vision}
            yield {"index": i, "text": c, "done": False}
            if pause and i != len(result.chunks) - 1:
                await asyncio.sleep(pause)

        yield {
            "done": True,
            "dialog_mode": result.dialog_mode.value,
            "used_vision": result.used_vision,
        }
