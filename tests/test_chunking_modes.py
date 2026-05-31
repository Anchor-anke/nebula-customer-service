from __future__ import annotations

from nebula_cs.generation.chunking import chunk_for_dialog_mode, split_sentences
from nebula_cs.types import DialogMode


def test_split_sentences() -> None:
    parts = split_sentences("您好！我们有货。需要帮您下单吗？")
    assert len(parts) == 3


def test_one_one_stays_single_bubble() -> None:
    text = "您好！我们有货。需要帮您下单吗？"
    chunks = chunk_for_dialog_mode(text, DialogMode.ONE_ONE, max_chunks=12)
    assert len(chunks) == 1


def test_one_many_splits_by_sentence() -> None:
    text = "您好！我们有货。需要帮您下单吗？"
    chunks = chunk_for_dialog_mode(text, DialogMode.ONE_MANY, max_chunks=12)
    assert len(chunks) >= 2


def test_many_one_merges() -> None:
    text = "退货 7 天。\n\n发货看订单页。"
    chunks = chunk_for_dialog_mode(text, DialogMode.MANY_ONE, max_chunks=12)
    assert len(chunks) == 1
