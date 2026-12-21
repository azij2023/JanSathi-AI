"""Local-only E5 inference. Only pack vectors are cached, never query vectors."""
from functools import lru_cache
from pathlib import Path
from threading import RLock

import numpy as np

from .corpus import fingerprint
from .lexical import ranked
from .schemas import Hit

MODEL = "intfloat/multilingual-e5-small"
DIRECTORY = Path(__file__).resolve().parents[1] / "models" / MODEL.split("/")[-1]
_lock = RLock()


class SemanticUnavailable(RuntimeError):
    pass


@lru_cache(maxsize=1)
def _load():
    if not (DIRECTORY / "model.safetensors").is_file():
        return None
    try:
        import torch
        from sentence_transformers import SentenceTransformer
        torch.set_num_threads(min(4, torch.get_num_threads()))
        return SentenceTransformer(str(DIRECTORY), device="cpu", local_files_only=True,
                                   trust_remote_code=False, model_kwargs={"use_safetensors": True})
    except (ImportError, OSError, RuntimeError, ValueError, TypeError):
        return None


def load_embedding_model():
    with _lock:
        model = _load()
        if model is None:
            raise SemanticUnavailable("Local CPU embedding model unavailable")
        return model


def _encode(texts):
    vectors = np.asarray(load_embedding_model().encode(
        texts, batch_size=16, normalize_embeddings=True, show_progress_bar=False,
        convert_to_numpy=True), dtype=np.float32)
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    if not np.isfinite(norms).all() or not norms.all():
        raise SemanticUnavailable("Invalid embedding")
    return vectors / norms


@lru_cache(maxsize=2)
def _matrix(model_id, digest, rows):
    vectors = _encode(["passage: " + r.searchable_text for r in rows])
    return np.frombuffer(vectors.tobytes(), dtype=np.float32).reshape(vectors.shape)


def build_semantic_index(rows):
    with _lock:
        return _matrix(MODEL, fingerprint(rows), rows) if rows else np.empty((0, 0))


def refresh_semantic_index(rows):
    with _lock:
        _matrix.cache_clear()
        if _load() is None:
            _load.cache_clear()
        return build_semantic_index(rows)


def embed_query(normalized_query: str):
    return _encode(["query: " + normalized_query])[0]


def search_semantic(rows, normalized_query: str, top_k=3, allowed=None) -> list[Hit]:
    if not rows or not normalized_query.strip() or top_k <= 0:
        return []
    matrix = build_semantic_index(rows)
    indices = [i for i, r in enumerate(rows) if allowed is None or r.passage_id in allowed]
    scores = matrix[indices] @ embed_query(normalized_query)
    return ranked(zip((rows[i].passage_id for i in indices), scores), top_k)
