from pathlib import Path
import faiss
import numpy as np
from app.config import settings


def _index_path(repository_id: str) -> Path:
    return settings.vector_dir / f"{repository_id}.faiss"


def _normalize(vectors: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return vectors / norms


def build_faiss_index(repository_id: str, embeddings: list[list[float]]) -> int:
    if not embeddings:
        return 0
    arr = np.array(embeddings, dtype=np.float32)
    arr = _normalize(arr)
    dim = arr.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(arr)
    faiss.write_index(index, str(_index_path(repository_id)))
    return index.ntotal


def search_faiss_index(
    repository_id: str,
    query_vector: list[float],
    top_k: int = 10,
) -> list[tuple[int, float]]:
    path = _index_path(repository_id)
    if not path.exists():
        return []
    index = faiss.read_index(str(path))
    if index.ntotal == 0:
        return []
    q = _normalize(np.array([query_vector], dtype=np.float32))
    k = min(top_k, index.ntotal)
    scores, indices = index.search(q, k)
    results: list[tuple[int, float]] = []
    for pos, score in zip(indices[0], scores[0]):
        if pos >= 0:
            results.append((int(pos), float(score)))
    return results


def delete_faiss_index(repository_id: str) -> None:
    path = _index_path(repository_id)
    if path.exists():
        path.unlink(missing_ok=True)
