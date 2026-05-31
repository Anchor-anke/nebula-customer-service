from __future__ import annotations

import json
import re
import sqlite3
from abc import ABC, abstractmethod
from html import unescape
from pathlib import Path

from nebula_cs.knowledge.types import KnowledgeHit, SourceType


def _tokenize(q: str) -> list[str]:
    q = q.lower()
    parts = re.split(r"[\s,，。；;？?！!]+", q)
    return [p for p in parts if len(p) >= 2]


def _score_text(tokens: list[str], text: str) -> float:
    if not tokens:
        return 0.0
    t = text.lower()
    hits = sum(1 for tok in tokens if tok in t)
    return min(1.0, hits / max(1, len(tokens)) * 0.9)


class SourceAdapter(ABC):
    source: SourceType

    @abstractmethod
    def search(self, query: str) -> list[KnowledgeHit]: ...


class CompanyDocsAdapter(SourceAdapter):
    source = SourceType.COMPANY_DOCS

    def __init__(self, docs_dir: Path) -> None:
        self._dir = docs_dir

    def search(self, query: str) -> list[KnowledgeHit]:
        tokens = _tokenize(query)
        out: list[KnowledgeHit] = []
        if not self._dir.is_dir():
            return out
        for p in sorted(self._dir.glob("*.md")):
            text = p.read_text(encoding="utf-8")
            sc = _score_text(tokens, text)
            if sc <= 0:
                continue
            snippet = text.strip().splitlines()[0][:200]
            out.append(
                KnowledgeHit(
                    source=self.source,
                    title=p.stem,
                    snippet=snippet,
                    score=sc,
                    metadata={"path": str(p)},
                )
            )
        return sorted(out, key=lambda h: h.score, reverse=True)[:5]


class OfficialSiteAdapter(SourceAdapter):
    source = SourceType.OFFICIAL_SITE

    def __init__(self, site_dir: Path) -> None:
        self._dir = site_dir

    def search(self, query: str) -> list[KnowledgeHit]:
        tokens = _tokenize(query)
        out: list[KnowledgeHit] = []
        if not self._dir.is_dir():
            return out
        for p in sorted(self._dir.glob("*.html")):
            raw = p.read_text(encoding="utf-8")
            text = re.sub(r"<[^>]+>", " ", raw)
            text = unescape(re.sub(r"\s+", " ", text))
            sc = _score_text(tokens, text)
            if sc <= 0:
                continue
            out.append(
                KnowledgeHit(
                    source=self.source,
                    title=p.stem,
                    snippet=text[:240],
                    score=sc * 0.95,
                    metadata={"path": str(p)},
                )
            )
        return sorted(out, key=lambda h: h.score, reverse=True)[:5]


class TicketHistoryAdapter(SourceAdapter):
    source = SourceType.TICKET_HISTORY

    def __init__(self, jsonl_path: Path) -> None:
        self._path = jsonl_path

    def search(self, query: str) -> list[KnowledgeHit]:
        tokens = _tokenize(query)
        out: list[KnowledgeHit] = []
        if not self._path.is_file():
            return out
        for line in self._path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            blob = f"{row.get('title','')} {row.get('summary','')}"
            sc = _score_text(tokens, blob)
            if sc <= 0:
                continue
            out.append(
                KnowledgeHit(
                    source=self.source,
                    title=str(row.get("title", "工单")),
                    snippet=str(row.get("summary", ""))[:240],
                    score=sc * 0.92,
                    metadata={"ticket_id": row.get("id")},
                )
            )
        return sorted(out, key=lambda h: h.score, reverse=True)[:8]


class DatabaseCatalogAdapter(SourceAdapter):
    source = SourceType.DATABASE

    def __init__(self, sqlite_path: Path) -> None:
        self._sqlite_path = sqlite_path

    def search(self, query: str) -> list[KnowledgeHit]:
        tokens = _tokenize(query)
        out: list[KnowledgeHit] = []
        if not self._sqlite_path.is_file():
            return out
        conn = sqlite3.connect(self._sqlite_path)
        try:
            cur = conn.execute(
                "SELECT sku, name, price_yuan, stock, category, description FROM products"
            )
            rows = cur.fetchall()
        finally:
            conn.close()
        for sku, name, price, stock, category, desc in rows:
            blob = f"{sku} {name} {category} {desc}"
            sc = _score_text(tokens, blob)
            if sc <= 0:
                continue
            snippet = f"{name}（SKU {sku}）价格约 {price} 元，库存 {stock}，类目 {category}。"
            out.append(
                KnowledgeHit(
                    source=self.source,
                    title=name,
                    snippet=snippet,
                    score=min(1.0, sc + 0.05),
                    metadata={
                        "sku": sku,
                        "price_yuan": price,
                        "stock": stock,
                        "category": category,
                    },
                )
            )
        return sorted(out, key=lambda h: h.score, reverse=True)[:6]


class ModelCommonSenseAdapter(SourceAdapter):
    """占位：不在此层伪造事实；由 M4 在无命中时补全。"""

    source = SourceType.MODEL_COMMON_SENSE

    def search(self, query: str) -> list[KnowledgeHit]:
        _ = query
        return []


def fuse_hits(hits: list[KnowledgeHit]) -> list[KnowledgeHit]:
    """按 SKU 检测价格冲突并打标；保持来源可见性。"""
    by_sku: dict[str, list[KnowledgeHit]] = {}
    for h in hits:
        sku = str(h.metadata.get("sku") or "")
        if not sku:
            continue
        by_sku.setdefault(sku, []).append(h)
    for _sku, group in by_sku.items():
        prices = {float(h.metadata["price_yuan"]) for h in group if "price_yuan" in h.metadata}
        if len(prices) > 1:
            for h in group:
                if "price_yuan" in h.metadata:
                    h.conflict = True
    return sorted(hits, key=lambda x: (x.conflict, -x.score))
