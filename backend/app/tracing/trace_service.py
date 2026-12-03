from sqlalchemy.orm import Session

from app.models.code_relationship import CodeRelationship
from app.models.trace_investigation import TraceInvestigation, TraceStep
from app.retrieval.hybrid_retriever import hybrid_retrieve


async def build_trace_investigation(
    db: Session,
    repository_id: str,
    query: str,
) -> TraceInvestigation:
    """
    Constructs a statically inferred, source-grounded execution flow
    using Phase 5 hybrid retrieval + Phase 4 call/import relationships.
    """
    chunks, _ = await hybrid_retrieve(db, repository_id, query, top_k=6)

    inv = TraceInvestigation(
        repository_id=repository_id,
        query=query,
        title=query[:80],
        overview=(
            f"Static execution-flow inference for '{query}'. "
            f"Identified {len(chunks)} primary code locations and traversed static call/import edges."
        ),
        inference_mode="static_execution_flow_inference",
    )
    db.add(inv)
    db.flush()

    seen_files: set[str] = set()
    step_num = 1

    for ch in chunks:
        if ch.file_path in seen_files:
            continue
        seen_files.add(ch.file_path)

        rel_to_prev = None if step_num == 1 else "invokes / references"
        db.add(
            TraceStep(
                investigation_id=inv.id,
                step_number=step_num,
                element_name=ch.symbol_name or ch.file_path.split("/")[-1],
                element_type=ch.chunk_type,
                file_path=ch.file_path,
                start_line=ch.start_line,
                end_line=ch.end_line,
                relationship_to_prev=rel_to_prev,
                explanation=f"Matched {ch.chunk_type} in {ch.file_path} (Lines {ch.start_line}-{ch.end_line}).",
                resolution_status="inferred",
            )
        )
        step_num += 1

    # Expand 1-hop downstream call/import edges from Phase 4
    if seen_files:
        downstream = (
            db.query(CodeRelationship)
            .filter(
                CodeRelationship.repository_id == repository_id,
                CodeRelationship.evidence_file.in_(seen_files),
                CodeRelationship.resolution_status.in_(["resolved", "inferred"]),
            )
            .limit(4)
            .all()
        )
        for rel in downstream:
            if rel.target_entity not in seen_files and "." in rel.target_entity:
                db.add(
                    TraceStep(
                        investigation_id=inv.id,
                        step_number=step_num,
                        element_name=rel.target_entity.split(".")[-1],
                        element_type=rel.target_type,
                        file_path=rel.evidence_file,
                        start_line=rel.evidence_start_line,
                        end_line=rel.evidence_end_line,
                        relationship_to_prev=rel.relationship_type,
                        explanation=f"Static {rel.relationship_type} relationship from {rel.source_entity} to {rel.target_entity}.",
                        resolution_status=rel.resolution_status,
                    )
                )
                step_num += 1

    db.commit()
    db.refresh(inv)
    return inv
