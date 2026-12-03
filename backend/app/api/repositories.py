from datetime import datetime, timezone
from fastapi import APIRouter, BackgroundTasks, Cookie, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.ingestion.github import GitHubAPIError, fetch_github_metadata
from app.models.repository import IngestionJob, ProcessingResult, Repository, RepositoryBranch
from app.models.repository_file import RepositoryFile
from app.security.repository_validation import (
    RepositoryValidationError,
    validate_and_parse_github_url,
    validate_branch_name,
)
from app.services.ingestion_service import process_github_ingestion

router = APIRouter(prefix="/api/repositories", tags=["repositories"])


class ConnectGitHubRequest(BaseModel):
    url: str
    branch: str | None = None
    token: str | None = None


@router.get("")
def list_repositories(db: Session = Depends(get_db)):
    repos = db.query(Repository).order_by(Repository.created_at.desc()).all()
    results = []
    for r in repos:
        latest_job = (
            db.query(IngestionJob)
            .filter(IngestionJob.repository_id == r.id)
            .order_by(IngestionJob.created_at.desc())
            .first()
        )
        results.append(
            {
                "id": r.id,
                "name": r.name,
                "owner": r.owner,
                "full_name": r.full_name,
                "source_type": r.source_type,
                "url": r.url,
                "description": r.description,
                "default_branch": r.default_branch,
                "selected_branch": r.selected_branch,
                "latest_commit_hash": r.latest_commit_hash,
                "total_files": r.total_files,
                "source_files_count": r.source_files_count,
                "total_size_bytes": r.total_size_bytes,
                "languages": r.languages,
                "frameworks": r.frameworks,
                "status": r.status,
                "job": {
                    "id": latest_job.id,
                    "status": latest_job.status,
                    "progress": latest_job.progress,
                    "current_step": latest_job.current_step,
                    "error_message": latest_job.error_message,
                }
                if latest_job
                else None,
                "created_at": r.created_at.isoformat(),
            }
        )
    return {"repositories": results}


@router.post("/github", status_code=status.HTTP_202_ACCEPTED)
async def connect_github_repository(
    payload: ConnectGitHubRequest,
    background_tasks: BackgroundTasks,
    atlas_gh_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
):
    effective_token = payload.token or atlas_gh_token
    try:
        owner, repo_name, canonical_url = validate_and_parse_github_url(payload.url)
        branch = validate_branch_name(payload.branch)
    except RepositoryValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    try:
        meta = await fetch_github_metadata(owner, repo_name, token=effective_token)
    except GitHubAPIError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    selected_branch = branch or meta.default_branch
    repo = Repository(
        name=meta.name,
        owner=meta.owner,
        full_name=meta.full_name,
        source_type="github",
        url=canonical_url,
        description=meta.description,
        default_branch=meta.default_branch,
        selected_branch=selected_branch,
        status="indexing",
    )
    db.add(repo)
    db.flush()

    for b_name in meta.branches:
        db.add(
            RepositoryBranch(
                repository_id=repo.id,
                name=b_name,
                is_default=(b_name == meta.default_branch),
            )
        )

    job = IngestionJob(
        repository_id=repo.id,
        status="Pending",
        progress=5,
        current_step="Queued for cloning",
        started_at=datetime.now(timezone.utc),
    )
    db.add(job)
    db.commit()

    background_tasks.add_task(
        process_github_ingestion,
        repo.id,
        job.id,
        canonical_url,
        selected_branch,
        effective_token,
    )

    return {
        "repository_id": repo.id,
        "job_id": job.id,
        "full_name": repo.full_name,
        "selected_branch": selected_branch,
        "status": "Pending",
    }


@router.get("/{repository_id}/status")
def get_ingestion_status(repository_id: str, db: Session = Depends(get_db)):
    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")
    job = (
        db.query(IngestionJob)
        .filter(IngestionJob.repository_id == repository_id)
        .order_by(IngestionJob.created_at.desc())
        .first()
    )
    return {
        "repository_id": repo.id,
        "repository_status": repo.status,
        "job": {
            "id": job.id,
            "status": job.status,
            "progress": job.progress,
            "current_step": job.current_step,
            "error_message": job.error_message,
        }
        if job
        else None,
    }


@router.get("/{repository_id}/overview")
def get_repository_overview(repository_id: str, db: Session = Depends(get_db)):
    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")

    latest_result = (
        db.query(ProcessingResult)
        .filter(ProcessingResult.repository_id == repository_id)
        .order_by(ProcessingResult.created_at.desc())
        .first()
    )
    files = (
        db.query(RepositoryFile)
        .filter(RepositoryFile.repository_id == repository_id)
        .limit(200)
        .all()
    )

    return {
        "repository": {
            "id": repo.id,
            "full_name": repo.full_name,
            "source_type": repo.source_type,
            "selected_branch": repo.selected_branch,
            "latest_commit_hash": repo.latest_commit_hash,
            "total_files": repo.total_files,
            "source_files_count": repo.source_files_count,
            "total_size_bytes": repo.total_size_bytes,
            "languages": repo.languages,
            "frameworks": repo.frameworks,
            "status": repo.status,
        },
        "manifests": latest_result.manifests if latest_result else [],
        "package_managers": latest_result.package_managers if latest_result else [],
        "entry_points": latest_result.entry_points if latest_result else [],
        "files_sample": [
            {
                "path": f.normalized_path,
                "category": f.category,
                "language": f.language,
                "line_count": f.line_count,
                "size_bytes": f.size_bytes,
            }
            for f in files
        ],
    }


@router.delete("/{repository_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_repository(repository_id: str, db: Session = Depends(get_db)):
    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")
    db.delete(repo)
    db.commit()
