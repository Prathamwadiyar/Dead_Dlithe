from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.code_relationship import CodeRelationship
from app.models.code_symbol import CodeSymbol
from app.models.repository import Repository
from app.models.repository_file import RepositoryFile
from app.visualization.graph_layout import build_spatial_graph

router = APIRouter(prefix="/api/repositories/{repository_id}/map", tags=["atlas-map"])


def _get_repo_or_404(db: Session, repository_id: str) -> Repository:
    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")
    return repo


@router.get("/graph")
def get_map_graph(
    repository_id: str,
    zone: str | None = None,
    limit: int = Query(180, ge=1, le=500),
    db: Session = Depends(get_db),
):
    _get_repo_or_404(db, repository_id)
    return build_spatial_graph(db, repository_id, zone_filter=zone, limit=limit)


@router.get("/nodes/{node_path:path}/details")
def get_map_node_details(
    repository_id: str,
    node_path: str,
    db: Session = Depends(get_db),
):
    _get_repo_or_404(db, repository_id)
    rf = (
        db.query(RepositoryFile)
        .filter(
            RepositoryFile.repository_id == repository_id,
            RepositoryFile.normalized_path == node_path,
        )
        .first()
    )
    if not rf:
        raise HTTPException(status_code=404, detail="Node not found.")

    symbols = (
        db.query(CodeSymbol)
        .filter(
            CodeSymbol.repository_id == repository_id,
            CodeSymbol.file_path == node_path,
        )
        .order_by(CodeSymbol.start_line)
        .all()
    )
    outgoing = (
        db.query(CodeRelationship)
        .filter(
            CodeRelationship.repository_id == repository_id,
            CodeRelationship.source_entity == node_path,
        )
        .all()
    )
    incoming = (
        db.query(CodeRelationship)
        .filter(
            CodeRelationship.repository_id == repository_id,
            CodeRelationship.target_entity == node_path,
        )
        .all()
    )

    return {
        "path": rf.normalized_path,
        "language": rf.language,
        "line_count": rf.line_count,
        "symbols": [
            {
                "name": s.name,
                "symbol_type": s.symbol_type,
                "start_line": s.start_line,
                "end_line": s.end_line,
                "signature": s.signature,
            }
            for s in symbols
        ],
        "outgoing": [
            {"target": r.target_entity, "type": r.relationship_type, "status": r.resolution_status}
            for r in outgoing
        ],
        "incoming": [
            {"source": r.source_entity, "type": r.relationship_type, "status": r.resolution_status}
            for r in incoming
        ],
    }
