from pathlib import Path
from sqlalchemy.orm import Session

from app.config import settings
from app.embeddings.chunker import build_code_chunks
from app.embeddings.ollama_client import OllamaUnavailableError, embed_texts
from app.models.embedding_record import CodeChunk, EmbeddingRecord
from app.models.repository import Repository
from app.retrieval.keyword_search import sync_fts_index
from app.retrieval.vector_search import build_faiss_index


async def index_repository_for_ai(db: Session, repository_id: str) -> dict:
    """
    1. Builds code-aware chunks from Phase 4 symbols & files
    2. Syncs SQLite FTS5 keyword index
    3. Generates Ollama nomic-embed-text embeddings & builds FAISS index (if Ollama is available)
    """
    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repo or not repo.local_path:
        raise ValueError("Repository local path not found.")

    chunks = build_code_chunks(db, repository_id, Path(repo.local_path))
    sync_fts_index(repository_id, chunks)

    # Attempt Ollama embeddings
    db.query(EmbeddingRecord).filter(EmbeddingRecord.repository_id == repository_id).delete()
    db.commit()

    ollama_status = "ready"
    embedded_count = 0

    if chunks:
        try:
            batch_size = 32
            all_vectors: list[list[float]] = []
            for i in range(0, len(chunks), batch_size):
                batch = chunks[i : i + batch_size]
                texts = [f"{c.file_path}\n{c.symbol_name or ''}\n{c.content}" for c in batch]
                vecs = await embed_texts(texts)
                all_vectors.extend(vecs)

            build_faiss_index(repository_id, all_vectors)
            records = [
                EmbeddingRecord(
                    repository_id=repository_id,
                    chunk_id=ch.id,
                    faiss_index_pos=idx,
                    model_name=settings.ollama_embed_model,
                    embedding_version=settings.embedding_version,
                    content_hash=ch.content_hash,
                )
                for idx, ch in enumerate(chunks)
            ]
            db.bulk_save_objects(records)
            db.commit()
            embedded_count = len(records)
        except OllamaUnavailableError as exc:
            ollama_status = f"unavailable: {exc}"

    return {
        "repository_id": repository_id,
        "chunks_created": len(chunks),
        "embeddings_created": embedded_count,
        "ollama_status": ollama_status,
    }
