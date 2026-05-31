from __future__ import annotations

import re

from nebula_cs.knowledge.types import RetrievalResult
from nebula_cs.orchestration.models import Understanding
from nebula_cs.types import DialogMode

_MODE_HINTS: dict[DialogMode, str] = {
    DialogMode.ONE_ONE: (
        "回复形态：一问一答。用一段自然口语回答即可，长短随问题而定，不要刻意拆成多条。"
    ),
    DialogMode.ONE_MANY: (
        "回复形态：一问多答。用 2～6 个短句分条说明，每句单独一行（句末用。！？）；"
        "每句只讲一个点，像客服连发几条微信，不要写成一整段长文。"
    ),
    DialogMode.MANY_MANY: (
        "回复形态：多问多答。用户一次问了多个问题，必须逐条都答到，"
        "可用「关于xxx：」小标题或分段，不要漏项。"
    ),
    DialogMode.MANY_ONE: (
        "回复形态：多问一答。用户问了多个点，请合并成一条简洁概括回复，"
        "不要分点罗列，不要拆成多条消息。"
    ),
}


def build_system_prompt(u: Understanding) -> str:
    mode_hint = _MODE_HINTS.get(u.dialog_mode, _MODE_HINTS[DialogMode.ONE_ONE])
    lines = [
        "你是「星云市集」网店的在线客服小林，用中文和用户聊天。",
        "语气：像真人同事——简短、自然、有温度；可以适度用「嗯」「好的」开头，但不要油腻。",
        "禁止：自称 AI/机器人/大模型/Demo；禁止说「根据政策片段」「检索命中」「资料库」等技术用语。",
        "禁止：过度道歉、过度承诺、玩笑、方言。",
        "事实：只能依据下方「内部参考」里的信息回答具体价格、库存、SKU、退换天数；"
        "没有依据时坦诚说不确定，并给出可操作的下一步（如发订单号、看商品页）。",
        "不要编造未出现的商品型号或数字。",
        mode_hint,
    ]
    if u.banned_hits:
        lines.append("用户用语偏口语，你用标准中文回复即可。")
    if len(u.sub_queries) > 1:
        lines.append(f"用户问题拆分为：{'；'.join(u.sub_queries)}")
    return "\n".join(lines)


def build_reference_block(r: RetrievalResult) -> str:
    if not r.hits:
        return "（内部参考：暂无匹配，可结合常识谨慎回答，勿编造具体参数。）"
    lines = ["内部参考（勿向用户提及此标题）："]
    for h in r.hits[:12]:
        flag = " [待核实]" if h.conflict else ""
        lines.append(f"- {h.title}{flag}：{h.snippet}")
    return "\n".join(lines)


_AI_MARKERS = (
    r"这是一个\s*Demo\s*回复[：:，]?",
    r"根据政策片段[：:，]?",
    r"检索命中[^。]*[。]?",
    r"资料库中[^。]*[。]?",
    r"请以检索片段[^。]*[。]?",
    r"我收到了您的消息[^。]*[。]?",
    r"作为\s*AI[^。]*[。]?",
    r"作为人工智能[^。]*[。]?",
)


def humanize_reply(text: str) -> str:
    out = text.strip()
    for pat in _AI_MARKERS:
        out = re.sub(pat, "", out, flags=re.IGNORECASE)
    out = re.sub(r"\n{3,}", "\n\n", out)
    return out.strip() or "这边帮您看了一下，暂时没查到更具体的信息，您方便说下商品名称或订单号吗？"
