from __future__ import annotations

from pathlib import Path

from nebula_cs.knowledge.adapters import (
    CompanyDocsAdapter,
    DatabaseCatalogAdapter,
    ModelCommonSenseAdapter,
    OfficialSiteAdapter,
    SourceAdapter,
    TicketHistoryAdapter,
    fuse_hits,
)
from nebula_cs.knowledge.types import KnowledgeHit, RetrievalResult


class KnowledgeEngine:
    """统一检索入口 + 融合（来源可见、冲突打标）。"""

    def __init__(self, demo_dir: Path, extra_adapters: list[SourceAdapter] | None = None) -> None:
        demo_dir = Path(demo_dir)
        self._adapters: list[SourceAdapter] = [
            CompanyDocsAdapter(demo_dir / "docs"),
            OfficialSiteAdapter(demo_dir / "site"),
            TicketHistoryAdapter(demo_dir / "tickets.jsonl"),
            DatabaseCatalogAdapter(demo_dir / "catalog.sqlite"),
            ModelCommonSenseAdapter(),
        ]
        if extra_adapters:
            self._adapters.extend(extra_adapters)

    def retrieve(self, query: str) -> RetrievalResult:
        hits: list[KnowledgeHit] = []
        for ad in self._adapters:
            hits.extend(ad.search(query))
        fused = fuse_hits(hits)
        notes = [
            "多源命中将并列展示来源；若出现 conflict 标记，表示同一 SKU 在不同来源存在字段不一致。"
        ]
        if not fused:
            notes.append("无检索命中：后续可走「经验/常识」生成路径（不得捏造库内字段）。")
        return RetrievalResult(query=query, hits=fused, notes=notes)

    @staticmethod
    def render_context_block(result: RetrievalResult, max_chars: int = 6000) -> str:
        lines: list[str] = []
        for h in result.hits[:20]:
            flag = " [冲突待核实]" if h.conflict else ""
            lines.append(f"- [{h.source.value}] {h.title}{flag}: {h.snippet}")
        text = "\n".join(lines)
        return text[:max_chars]
