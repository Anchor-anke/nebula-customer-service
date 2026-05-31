from nebula_cs.generation.prompts import humanize_reply
from nebula_cs.orchestration.models import Understanding
from nebula_cs.types import DialogMode


def test_humanize_strips_demo_phrases() -> None:
    raw = "根据政策片段：自签收日起 7 天内可退。这是一个 Demo 回复，请知悉。"
    out = humanize_reply(raw)
    assert "政策片段" not in out
    assert "Demo" not in out
    assert "7" in out or "退" in out


def test_build_system_prompt_no_robot_words() -> None:
    from nebula_cs.generation.prompts import build_system_prompt

    u = Understanding(
        needs_clarification=False,
        clarification_question=None,
        sub_queries=["退货"],
        normalized_text="退货",
        dialog_mode=DialogMode.ONE_ONE,
    )
    p = build_system_prompt(u)
    assert "AI" not in p or "禁止" in p
    assert "一问一答" in p or "一段" in p
