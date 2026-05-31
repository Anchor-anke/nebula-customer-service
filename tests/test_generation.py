from __future__ import annotations

import pytest

from nebula_cs.generation.chunking import chunk_text
from nebula_cs.generation.llm import ChatMessage, FakeLLMClient


@pytest.mark.asyncio
async def test_fake_llm_one_many() -> None:
    llm = FakeLLMClient()
    msgs: list[ChatMessage] = [
        {"role": "system", "content": "DIALOG_MODE=one_many"},
        {"role": "user", "content": "请详细说明"},
    ]
    out = await llm.complete(msgs)
    assert out.count("\n\n") >= 2


def test_chunking_splits_paragraphs() -> None:
    text = "A\n\nB\n\nC"
    chunks = chunk_text(text, max_chunks=10, max_chars=10)
    assert len(chunks) == 3
