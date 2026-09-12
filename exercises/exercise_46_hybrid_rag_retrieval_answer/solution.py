"""题目 46 参考答案：纯标准库混合召回。"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass


class RetrievalError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Document:
    doc_id: str
    text: str
    metadata: Mapping[str, str]
    embedding: tuple[float, ...] | None = None


@dataclass(frozen=True, slots=True)
class SearchHit:
    document: Document
    score: float
    lexical_score: float
    vector_score: float


def tokenize(text: str) -> tuple[str, ...]:
    if not isinstance(text, str):
        raise RetrievalError("text must be string")
    return tuple(m.group(0).casefold() for m in re.finditer(r"\w+", text, re.UNICODE))


def cosine_similarity(left: Sequence[float], right: Sequence[float]) -> float:
    if len(left) != len(right):
        raise RetrievalError("embedding dimensions do not match")
    try:
        values = [(float(a), float(b)) for a, b in zip(left, right, strict=True)]
    except (TypeError, ValueError) as error:
        raise RetrievalError("embedding values must be numbers") from error
    if any(not math.isfinite(x) for pair in values for x in pair):
        raise RetrievalError("embedding values must be finite")
    norm_l = math.sqrt(sum(a * a for a, _ in values))
    norm_r = math.sqrt(sum(b * b for _, b in values))
    return 0.0 if not norm_l or not norm_r else sum(a * b for a, b in values) / norm_l / norm_r


class HybridRetriever:
    def __init__(self, documents: Sequence[Document], lexical_weight: float = 0.5, vector_weight: float = 0.5) -> None:
        if lexical_weight < 0 or vector_weight < 0 or lexical_weight + vector_weight == 0:
            raise ValueError("invalid weights")
        ids = [d.doc_id for d in documents]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate doc_id")
        self.documents = tuple(documents)
        self.lexical_weight = lexical_weight
        self.vector_weight = vector_weight

    def search(
        self,
        query: str,
        *,
        top_k: int = 5,
        metadata_filter: Mapping[str, str] | None = None,
        query_embedding: Sequence[float] | None = None,
    ) -> list[SearchHit]:
        if not tokenize(query):
            raise RetrievalError("query is empty")
        if top_k <= 0:
            raise ValueError("top_k must be positive")
        q = set(tokenize(query))
        hits: list[SearchHit] = []
        for document in self.documents:
            if metadata_filter and any(document.metadata.get(k) != v for k, v in metadata_filter.items()):
                continue
            lexical = len(q & set(tokenize(document.text))) / len(q)
            vector = (
                0.0
                if query_embedding is None or document.embedding is None
                else max(0.0, cosine_similarity(query_embedding, document.embedding))
            )
            score = (self.lexical_weight * lexical + self.vector_weight * vector) / (
                self.lexical_weight + self.vector_weight
            )
            if score > 0:
                hits.append(SearchHit(document, score, lexical, vector))
        return sorted(hits, key=lambda hit: (-hit.score, hit.document.doc_id))[:top_k]


def explain_hit(hit: SearchHit) -> dict[str, object]:
    """导出可解释的召回分数，便于离线评测。"""

    return {"doc_id": hit.document.doc_id, "score": hit.score, "lexical": hit.lexical_score, "vector": hit.vector_score}


if __name__ == "__main__":
    docs = [Document("a", "fast api", {})]
    assert HybridRetriever(docs).search("api")[0].document.doc_id == "a"
