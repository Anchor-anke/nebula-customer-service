from __future__ import annotations

from enum import Enum


class DialogMode(str, Enum):
    """对话形态（测试可强制；生产可省略由启发式推断）。"""

    AUTO = "auto"
    ONE_ONE = "one_one"
    ONE_MANY = "one_many"
    MANY_MANY = "many_many"
    MANY_ONE = "many_one"
