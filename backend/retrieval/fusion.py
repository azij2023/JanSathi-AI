from collections import defaultdict
from .schemas import Hit


def fuse(*rankings: list[Hit], k: int = 60) -> dict[str, float]:
    if k < 0:
        raise ValueError("RRF k must be nonnegative")
    totals = defaultdict(float)
    for ranking in rankings:
        seen = set()
        for hit in ranking:
            if hit.passage_id not in seen:
                seen.add(hit.passage_id)
                totals[hit.passage_id] += 1 / (k + len(seen))
    return dict(sorted(totals.items(), key=lambda item: (-item[1], item[0])))
