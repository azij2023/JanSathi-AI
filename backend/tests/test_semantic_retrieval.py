from dataclasses import replace
import os

import numpy as np
import pytest

from backend.knowledge.graph_builder import build_knowledge_graph
from backend.knowledge.loader import load_knowledge_pack
from backend.retrieval import semantic as s
from backend.retrieval.corpus import corpus


@pytest.fixture
def rows():
    return corpus(build_knowledge_graph(load_knowledge_pack("demo").pack))[0]


def test_embedding_contract(monkeypatch, rows):
    calls = []

    class Encoder:
        def encode(self, texts, **kwargs):
            calls.append(texts)
            return [[3, 4]] + [[0, -1]] * (len(texts)-1)

    monkeypatch.setattr(s, "load_embedding_model", Encoder)
    s._matrix.cache_clear()
    try:
        matrix = s.build_semantic_index(rows)
        assert np.allclose(np.linalg.norm(matrix, axis=1), 1)
        assert not matrix.flags.writeable
        assert s.build_semantic_index(rows) is matrix
        assert len(calls) == 1 and all(t.startswith("passage: ") for t in calls[0])
        hit = s.search_semantic(rows, "income", 1)[0]
        assert calls[1] == ["query: income"] and hit.score == pytest.approx(1)
        assert hit.passage_id == rows[0].passage_id
        for changes in ({"knowledge_version": "2"}, {"searchable_text": "replacement"},
                        {"knowledge_mode": "approved", "fictional": False}):
            assert s.build_semantic_index((replace(rows[0], **changes), *rows[1:])) is not matrix
    finally:
        s._matrix.cache_clear()


@pytest.mark.skipif(os.getenv("RUN_E5_INTEGRATION") != "1", reason="explicit local CPU integration only")
def test_real_e5(rows):
    matrix = s.build_semantic_index(rows)
    assert matrix.shape == (8, 384)
    assert np.allclose(np.linalg.norm(matrix, axis=1), 1)
    assert s.search_semantic(rows, "आय प्रमाण पत्र", 1)[0].score > 0
