from collections import defaultdict
from sqlalchemy.orm import Session

from app.embeddings.ollama_client import OllamaUnavailableError, embed_texts
from app.models.code_relationship import CodeRelationship
from app.models.embedding_record import CodeChunk, EmbeddingRecord
from app.retrieval.keyword_search import search_fts_keywords
from app.retrieval.vector_search import search_faiss_index


async def hybrid_retrieve(
    db: Session,
    repository_id: str,
    query: str,
    top_k: int = 8,
) -> tuple[list[CodeChunk], dict]:
    """
    Combines:
    1. FAISS vector similarity (via Ollama nomic-embed-text)
    2. SQLite FTS5 keyword search
    3. Phase 4 dependency & call-graph expansion
    Uses Reciprocal Rank Fusion (RRF) for explainable ranking.
    """
    rrf_scores: dict[str, float] = defaultdict(float)
    provenance = {"vector_hits": 0, "keyword_hits": 0, "structural_hits": 0}
    k_rrf = 60.0

    # 1. Vector Search (if Ollama & FAISS index are available)
    try:
        q_vecs = await embed_texts([query])
        if q_vecs:
            faiss_hits = search_faiss_index(repository_id, q_vecs[0], top_k=12)
            if faiss_hits:
                pos_list = [pos for pos, _ in faiss_hits]
                records = (
                    db.query(EmbeddingRecord)
                    .filter(
                        EmbeddingRecord.repository_id == repository_id,
                        EmbeddingRecord.faiss_index_pos.in_(pos_list),
                    )
                    .all()
                )
                chunk_by_pos = {r.faiss_index_pos: r.chunk_id for r in records}
                for rank, (pos, _) in enumerate(faiss_hits):
                    cid = chunk_by_pos.get(pos)
                    if cid:
                        rrf_scores[cid] += 1.0 / (k_rrf + rank + 1)
                        provenance["vector_hits"] += 1
    except OllamaUnavailableError:
        pass

    # 2. SQLite FTS5 Keyword Search
    fts_hits = search_fts_keywords(repository_id, query, limit=12)
    for rank, (cid, _) in enumerate(fts_hits):
        rrf_scores[cid] += 1.0 / (k_rrf + rank + 1)
        provenance["keyword_hits"] += 1

    # 3. Structural / Symbol-name fallback & expansion
    tokens = [t.strip("?.,!\"'") for t in query.split() if len(t.strip("?.,!\"'")) >= 3]
    if tokens:
        for tok in tokens[:5]:
            sym_chunks = (
                db.query(CodeChunk)
                .filter(
                    CodeChunk.repository_id == repository_id,
                    CodeChunk.symbol_name.ilike(f"%{tok}%"),
                )
                .limit(4)
                .all()
            )
            for rank, ch in enumerate(sym_chunks):
                rrf_scores[ch.id] += 1.2 / (k_rrf + rank + 1)
                provenance["structural_hits"] += 1

    ranked_ids = [cid for cid, _ in sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)][:top_k]
    if not ranked_ids:
        return [], provenance

    chunks = db.query(CodeChunk).filter(CodeChunk.id.in_(ranked_ids)).all()
    chunk_map = {c.id: c for c in chunks}
    ordered_chunks = [chunk_map[cid] for cid in ranked_ids if cid in chunk_map]

    # Expand with 1-hop related files from Phase 4 dependency graph
    seed_files = {c.file_path for c in ordered_chunks}
    related_rels = (
        db.query(CodeRelationship)
        .filter(
            CodeRelationship.repository_id == repository_id,
            CodeRelationship.source_entity.in_(seed_files),
            CodeRelationship.resolution_status == "resolved",
        )
        .limit(4)
        .all()
    )
    related_files = {r.target_entity for r in related_rels} - seed_files
    if related_files and len(ordered_chunks) < top_k + 2:
        extra_chunks = (
            db.query(CodeChunk)
            .filter(
                CodeChunk.repository_id == repository_id,
                CodeChunk.file_path.in_(related_files),
            )
            .limit(2)
            .all()
        )
        ordered_chunks.extend(extra_chunks)

    return ordered_chunks, provenance
