from datetime import datetime, timezone
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.analysis_job import AnalysisJob, ArchitectureComponent
from app.models.code_relationship import CodeRelationship
from app.models.code_symbol import CodeSymbol
from app.models.repository import Repository
from app.services.code_analysis_service import run_code_analysis

router = APIRouter(prefix="/api/repositories/{repository_id}", tags=["code-intelligence"])


def _get_repo_or_404(db: Session, repository_id: str) -> Repository:
    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")
    return repo


@router.post("/analyze", status_code=status.HTTP_202_ACCEPTED)
def trigger_code_analysis(
    repository_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    _get_repo_or_404(db, repository_id)
    job = AnalysisJob(
        repository_id=repository_id,
        status="Pending",
        progress=0,
        current_step="Queued for static analysis",
        started_at=datetime.now(timezone.utc),
    )
    db.add(job)
    db.commit()
    db.refresh(job)

    background_tasks.add_task(run_code_analysis, repository_id, job.id)
    return {"repository_id": repository_id, "job_id": job.id, "status": job.status}


@router.get("/analysis/status")
def get_analysis_status(repository_id: str, db: Session = Depends(get_db)):
    _get_repo_or_404(db, repository_id)
    job = (
        db.query(AnalysisJob)
        .filter(AnalysisJob.repository_id == repository_id)
        .order_by(AnalysisJob.created_at.desc())
        .first()
    )
    if not job:
        return {"repository_id": repository_id, "status": "NotStarted", "progress": 0}
    return {
        "repository_id": repository_id,
        "job_id": job.id,
        "status": job.status,
        "progress": job.progress,
        "current_step": job.current_step,
        "files_parsed": job.files_parsed,
        "files_skipped": job.files_skipped,
        "files_failed": job.files_failed,
        "symbols_extracted": job.symbols_extracted,
        "relationships_extracted": job.relationships_extracted,
        "error_message": job.error_message,
    }


@router.get("/analysis/summary")
def get_analysis_summary(repository_id: str, db: Session = Depends(get_db)):
    repo = _get_repo_or_404(db, repository_id)
    job = (
        db.query(AnalysisJob)
        .filter(AnalysisJob.repository_id == repository_id)
        .order_by(AnalysisJob.created_at.desc())
        .first()
    )
    symbols_count = db.query(CodeSymbol).filter(CodeSymbol.repository_id == repository_id).count()
    functions_count = (
        db.query(CodeSymbol)
        .filter(CodeSymbol.repository_id == repository_id, CodeSymbol.symbol_type.in_(["function", "method"]))
        .count()
    )
    classes_count = (
        db.query(CodeSymbol)
        .filter(CodeSymbol.repository_id == repository_id, CodeSymbol.symbol_type.in_(["class", "interface", "struct"]))
        .count()
    )
    internal_deps = (
        db.query(CodeRelationship)
        .filter(
            CodeRelationship.repository_id == repository_id,
            CodeRelationship.relationship_type == "imports",
            CodeRelationship.resolution_status == "resolved",
        )
        .count()
    )
    external_deps = (
        db.query(CodeRelationship)
        .filter(
            CodeRelationship.repository_id == repository_id,
            CodeRelationship.relationship_type == "imports",
            CodeRelationship.resolution_status == "unresolved",
        )
        .count()
    )
    return {
        "repository_id": repository_id,
        "full_name": repo.full_name,
        "languages": repo.languages,
        "frameworks": repo.frameworks,
        "total_source_files": repo.source_files_count,
        "symbols_count": symbols_count,
        "functions_count": functions_count,
        "classes_count": classes_count,
        "internal_dependencies": internal_deps,
        "external_dependencies": external_deps,
        "circular_dependencies": job.circular_dependencies if job else [],
        "graph_metrics": job.graph_metrics if job else {},
        "status": job.status if job else "NotStarted",
    }


@router.get("/symbols")
def list_symbols(
    repository_id: str,
    symbol_type: str | None = None,
    search: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    _get_repo_or_404(db, repository_id)
    q = db.query(CodeSymbol).filter(CodeSymbol.repository_id == repository_id)
    if symbol_type:
        q = q.filter(CodeSymbol.symbol_type == symbol_type)
    if search:
        q = q.filter(CodeSymbol.name.ilike(f"%{search}%"))
    total = q.count()
    items = q.order_by(CodeSymbol.file_path, CodeSymbol.start_line).offset(offset).limit(limit).all()
    return {
        "total": total,
        "symbols": [
            {
                "id": s.id,
                "name": s.name,
                "symbol_type": s.symbol_type,
                "qualified_name": s.qualified_name,
                "signature": s.signature,
                "file_path": s.file_path,
                "start_line": s.start_line,
                "end_line": s.end_line,
                "language": s.language,
                "parent_symbol": s.parent_symbol,
            }
            for s in items
        ],
    }


@router.get("/symbols/{symbol_id}")
def get_symbol_detail(repository_id: str, symbol_id: str, db: Session = Depends(get_db)):
    _get_repo_or_404(db, repository_id)
    s = (
        db.query(CodeSymbol)
        .filter(CodeSymbol.repository_id == repository_id, CodeSymbol.id == symbol_id)
        .first()
    )
    if not s:
        raise HTTPException(status_code=404, detail="Symbol not found.")
    return {
        "id": s.id,
        "name": s.name,
        "symbol_type": s.symbol_type,
        "qualified_name": s.qualified_name,
        "signature": s.signature,
        "file_path": s.file_path,
        "start_line": s.start_line,
        "end_line": s.end_line,
        "language": s.language,
        "parent_symbol": s.parent_symbol,
        "calls": s.calls,
        "analysis_status": s.analysis_status,
    }


@router.get("/dependencies")
def list_dependencies(
    repository_id: str,
    resolution_status: str | None = None,
    limit: int = Query(100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    _get_repo_or_404(db, repository_id)
    q = db.query(CodeRelationship).filter(
        CodeRelationship.repository_id == repository_id,
        CodeRelationship.relationship_type == "imports",
    )
    if resolution_status:
        q = q.filter(CodeRelationship.resolution_status == resolution_status)
    items = q.limit(limit).all()
    return {
        "dependencies": [
            {
                "source": r.source_entity,
                "target": r.target_entity,
                "resolution_status": r.resolution_status,
                "evidence_file": r.evidence_file,
                "line": r.evidence_start_line,
            }
            for r in items
        ]
    }


@router.get("/call-graph")
def get_call_graph(repository_id: str, limit: int = Query(150, ge=1, le=500), db: Session = Depends(get_db)):
    _get_repo_or_404(db, repository_id)
    edges = (
        db.query(CodeRelationship)
        .filter(
            CodeRelationship.repository_id == repository_id,
            CodeRelationship.relationship_type == "calls",
        )
        .limit(limit)
        .all()
    )
    return {
        "label": "statically_inferred_call_graph",
        "edges": [
            {
                "source": e.source_entity,
                "target": e.target_entity,
                "evidence_file": e.evidence_file,
                "start_line": e.evidence_start_line,
                "end_line": e.evidence_end_line,
                "confidence": e.confidence,
            }
            for e in edges
        ],
    }


@router.get("/architecture")
def get_architecture(repository_id: str, db: Session = Depends(get_db)):
    _get_repo_or_404(db, repository_id)
    comps = db.query(ArchitectureComponent).filter(ArchitectureComponent.repository_id == repository_id).all()
    return {
        "components": [
            {
                "pattern_name": c.pattern_name,
                "layer": c.layer,
                "confidence": c.confidence,
                "explanation": c.explanation,
                "evidence_files": c.evidence_files,
            }
            for c in comps
        ]
    }


@router.get("/graph")
def get_repository_graph(
    repository_id: str,
    relationship_type: str | None = None,
    limit: int = Query(200, ge=1, le=1000),
    db: Session = Depends(get_db),
):
    _get_repo_or_404(db, repository_id)
    q = db.query(CodeRelationship).filter(CodeRelationship.repository_id == repository_id)
    if relationship_type:
        q = q.filter(CodeRelationship.relationship_type == relationship_type)
    rels = q.limit(limit).all()
    nodes = {}
    edges = []
    for r in rels:
        nodes[r.source_entity] = {"id": r.source_entity, "type": r.source_type}
        nodes[r.target_entity] = {"id": r.target_entity, "type": r.target_type}
        edges.append(
            {
                "source": r.source_entity,
                "target": r.target_entity,
                "type": r.relationship_type,
                "status": r.resolution_status,
            }
        )
    return {"nodes": list(nodes.values()), "edges": edges}


@router.get("/files/{file_id}/symbols")
def get_file_symbols(repository_id: str, file_id: str, db: Session = Depends(get_db)):
    _get_repo_or_404(db, repository_id)
    items = (
        db.query(CodeSymbol)
        .filter(CodeSymbol.repository_id == repository_id, CodeSymbol.file_id == file_id)
        .order_by(CodeSymbol.start_line)
        .all()
    )
    return {
        "file_id": file_id,
        "symbols": [
            {
                "id": s.id,
                "name": s.name,
                "symbol_type": s.symbol_type,
                "start_line": s.start_line,
                "end_line": s.end_line,
                "signature": s.signature,
            }
            for s in items
        ],
    }
