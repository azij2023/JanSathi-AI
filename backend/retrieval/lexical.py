from collections import namedtuple
from functools import lru_cache

from rank_bm25 import BM25Plus

from .normalization import STOP, terms
from .schemas import Hit

Lexical = namedtuple("Lexical", "rows model")


@lru_cache(maxsize=4)
def build_lexical_index(rows):
    unique = tuple({r.passage_id: r for r in rows}.values())
    tokens = [[t for t in r.searchable_text.split() if t not in STOP] for r in unique]
    return Lexical(unique, BM25Plus(tokens, delta=0) if any(tokens) else None)


def refresh_lexical_index(rows):
    build_lexical_index.cache_clear()
    return build_lexical_index(rows)


def ranked(pairs, top_k):
    ordered = sorted(pairs, key=lambda x: (-x[1], x[0]))
    return [Hit(pid, float(score), i) for i, (pid, score) in enumerate(ordered[:max(top_k, 0)], 1)]


def search_lexical(index, normalized_query: str, top_k=3) -> list[Hit]:
    words = sorted(terms(normalized_query))
    if not words or index.model is None:
        return []
    scores = index.model.get_scores(words)
    return ranked(((r.passage_id, s) for r, s in zip(index.rows, scores) if s > 0), top_k)
