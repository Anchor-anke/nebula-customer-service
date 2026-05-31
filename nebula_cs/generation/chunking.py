from __future__ import annotations

import re

from nebula_cs.types import DialogMode

_SENT_END = re.compile(r"(?<=[。！？!?…])\s*")
_SOFT_BREAK = re.compile(r"(?<=[；;])\s*")


def split_sentences(text: str, *, max_len: int = 180) -> list[str]:
    """按句末标点切分；单句过长时再按逗号软切。"""
    cleaned = text.strip()
    if not cleaned:
        return ["…"]
    parts = [p.strip() for p in _SENT_END.split(cleaned) if p.strip()]
    if len(parts) <= 1:
        parts = [p.strip() for p in _SOFT_BREAK.split(cleaned) if p.strip()]
    out: list[str] = []
    for p in parts:
        if len(p) <= max_len:
            out.append(p)
            continue
        for i in range(0, len(p), max_len):
            seg = p[i : i + max_len].strip()
            if seg:
                out.append(seg)
    return out or [cleaned]


def chunk_text(text: str, *, max_chunks: int, max_chars: int = 420) -> list[str]:
    """按空行分段；过长段再硬切。"""
    parts = [p.strip() for p in text.split("\n\n") if p.strip()]
    out: list[str] = []
    for p in parts:
        if len(p) <= max_chars:
            out.append(p)
        else:
            for i in range(0, len(p), max_chars):
                out.append(p[i : i + max_chars])
        if len(out) >= max_chunks:
            break
    if not out:
        return [text.strip() or "…"]
    return out[:max_chunks]


def chunk_for_dialog_mode(
    text: str,
    mode: DialogMode,
    *,
    max_chunks: int,
) -> list[str]:
    """按对话形态切分为多条气泡。"""
    cleaned = text.strip() or "…"
    if mode == DialogMode.MANY_ONE:
        return [cleaned.replace("\n\n", " ").strip()]

    if mode == DialogMode.ONE_ONE:
        if len(cleaned) <= 320:
            return [cleaned]
        parts = chunk_text(cleaned, max_chunks=min(2, max_chunks), max_chars=400)
        return parts if parts else [cleaned]

    if mode == DialogMode.ONE_MANY:
        para_parts = chunk_text(cleaned, max_chunks=max_chunks, max_chars=260)
        if len(para_parts) >= 2:
            return para_parts
        sents = split_sentences(cleaned)
        if len(sents) >= 2:
            return sents[:max_chunks]
        return [cleaned]

    if mode == DialogMode.MANY_MANY:
        blocks = chunk_text(cleaned, max_chunks=max_chunks, max_chars=320)
        if len(blocks) >= 2:
            return blocks
        sents = split_sentences(cleaned)
        if len(sents) >= 2:
            return sents[:max_chunks]
        return [cleaned]

    # AUTO（不应出现，编排层会推断）
    sents = split_sentences(cleaned)
    if len(sents) >= 2:
        return sents[:max_chunks]
    return [cleaned]
