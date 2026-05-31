from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class SourceType(str, Enum):
    COMPANY_DOCS = "company_docs"
    OFFICIAL_SITE = "official_site"
    TICKET_HISTORY = "ticket_history"
    DATABASE = "database"
    MODEL_COMMON_SENSE = "model_common_sense"


@dataclass
class KnowledgeHit:
    source: SourceType
    title: str
    snippet: str
    score: float
    metadata: dict[str, Any] = field(default_factory=dict)
    conflict: bool = False


@dataclass
class RetrievalResult:
    query: str
    hits: list[KnowledgeHit]
    notes: list[str] = field(default_factory=list)

    def best_score(self) -> float:
        return max((h.score for h in self.hits), default=0.0)

    def has_strong_hit(self, threshold: float = 0.35) -> bool:
        return self.best_score() >= threshold
