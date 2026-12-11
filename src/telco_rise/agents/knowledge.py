"""Local & pgvector-ready knowledge index over TELCO RISE skills and docs."""

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

_TOKEN_RE = re.compile(r"[a-z0-9_]+")


@dataclass(frozen=True)
class KnowledgeHit:
    """Ranked knowledge match from skills, architecture docs, or migration packs."""

    source: str
    score: float
    excerpt: str


def _tokenize(text: str) -> Counter[str]:
    return Counter(_TOKEN_RE.findall(text.lower()))


def _cosine(a: Counter[str], b: Counter[str]) -> float:
    if not a or not b:
        return 0.0
    common = set(a).intersection(b)
    if not common:
        return 0.0
    dot = sum(a[k] * b[k] for k in common)
    norm_a = math.sqrt(sum(v * v for v in a.values()))
    norm_b = math.sqrt(sum(v * v for v in b.values()))
    return round(dot / (norm_a * norm_b), 4) if norm_a and norm_b else 0.0


class KnowledgeIndex:
    """Indexes repo skills, architecture docs, and migration packs for agent retrieval."""

    def __init__(self, root_dir: Path = Path(".")) -> None:
        self.root_dir = root_dir
        self._docs: list[tuple[str, str, Counter[str]]] = []
        self._load_corpus()

    def _load_corpus(self) -> None:
        patterns = [
            "skills/*/SKILL.md",
            "docs/ARCHITECTURE.md",
            "migration-packs/*/pack.json",
            "ontology/*.json",
            "assurance/*.json",
        ]
        for pattern in patterns:
            for file_path in sorted(self.root_dir.glob(pattern)):
                text = file_path.read_text(encoding="utf-8")
                rel = str(file_path.relative_to(self.root_dir))
                self._docs.append((rel, text, _tokenize(text)))

    def search(self, query: str, top_k: int = 3) -> list[KnowledgeHit]:
        """Return top-k matching skill/architecture excerpts for an agent query."""
        q_vec = _tokenize(query)
        scored: list[KnowledgeHit] = []
        for rel, text, doc_vec in self._docs:
            score = _cosine(q_vec, doc_vec)
            if score > 0:
                excerpt = " ".join(text.strip().splitlines()[:4])[:220]
                scored.append(KnowledgeHit(source=rel, score=score, excerpt=excerpt))
        scored.sort(key=lambda h: -h.score)
        return scored[:top_k]
