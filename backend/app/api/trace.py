from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.embeddings.embedding_pipeline import index_repository_for_ai
from app.models.embedding_record import CodeChunk
from app.models.repository import Repository
from app.models.trace_investigation import TraceInvestigation
from app.tracing.trace_service import build_trace_investigation

router = APIRouter(prefix="/api/repositories/{repository_id}/trace", tags=["atlas-trace"])


class TraceRequest(BaseModel):
    query: str


def _get_repo_or_404(db: Session, repository_id: str) -> Repository:
    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")
    return repo


def _serialize_investigation(inv: TraceInvestigation) -> dict:
    return {
        "id": inv.id,
        "repository_id": inv.repository_id,
        "query": inv.query,
        "title": inv.title,
        "overview": inv.overview,
        "inference_mode": inv.inference_mode,
        "created_at": inv.created_at.isoformat(),
        "steps": [
            {
                "id": s.id,
                "step_number": s.step_number,
                "element_name": s.element_name,
                "element_type": s.element_type,
                "file_path": s.file_path,
                "start_line": s.start_line,
                "end_line": s.end_line,
                "relationship_to_prev": s.relationship_to_prev,
                "explanation": s.explanation,
                "resolution_status": s.resolution_status,
            }
            for s in inv.steps
        ],
    }


@router.post("/investigate")
async def investigate_trace(
    repository_id: str,
    payload: TraceRequest,
    db: Session = Depends(get_db),
):
    _get_repo_or_404(db, repository_id)
    if db.query(CodeChunk).filter(CodeChunk.repository_id == repository_id).count() == 0:
        await index_repository_for_ai(db, repository_id)

    inv = await build_trace_investigation(db, repository_id, payload.query)
    return _serialize_investigation(inv)


@router.get("/history")
def list_trace_history(repository_id: str, db: Session = Depends(get_db)):
    _get_repo_or_404(db, repository_id)
    invs = (
        db.query(TraceInvestigation)
        .filter(TraceInvestigation.repository_id == repository_id)
        .order_by(TraceInvestigation.created_at.desc())
        .limit(20)
        .all()
    )
    return {
        "investigations": [
            {
                "id": i.id,
                "title": i.title,
                "query": i.query,
                "created_at": i.created_at.isoformat(),
            }
            for i in invs
        ]
    }


@router.get("/{investigation_id}")
def get_trace_investigation(
    repository_id: str,
    investigation_id: str,
    db: Session = Depends(get_db),
):
    _get_repo_or_404(db, repository_id)
    inv = (
        db.query(TraceInvestigation)
        .filter(
            TraceInvestigation.id == investigation_id,
            TraceInvestigation.repository_id == repository_id,
        )
        .first()
    )
    if not inv:
        raise HTTPException(status_code=404, detail="Trace investigation not found.")
    return _serialize_investigation(inv)


@router.delete("/{investigation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_trace_investigation(
    repository_id: str,
    investigation_id: str,
    db: Session = Depends(get_db),
):
    _get_repo_or_404(db, repository_id)
    inv = (
        db.query(TraceInvestigation)
        .filter(
            TraceInvestigation.id == investigation_id,
            TraceInvestigation.repository_id == repository_id,
        )
        .first()
    )
    if not inv:
        raise HTTPException(status_code=404, detail="Trace investigation not found.")
    db.delete(inv)
    db.commit()
