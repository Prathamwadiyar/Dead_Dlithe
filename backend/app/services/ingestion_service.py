import shutil
from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy.orm import Session

from app.config import settings
from app.database import SessionLocal
from app.ingestion.clone import clone_github_repository
from app.ingestion.framework_detector import detect_frameworks_and_tools
from app.ingestion.indexer import index_repository_files
from app.ingestion.scanner import scan_repository
from app.models.repository import (
    IngestionJob,
    ProcessingResult,
    Repository,
    RepositoryCommit,
)
from app.security.archive_security import validate_and_extract_zip


def _update_job(
    db: Session,
    job_id: str,
    status: str,
    progress: int,
    step: str,
    error: str | None = None,
) -> None:
    job = db.query(IngestionJob).filter(IngestionJob.id == job_id).first()
    if not job:
        return
    job.status = status
    job.progress = progress
    job.current_step = step
    if error is not None:
        job.error_message = error
    if status in ("Completed", "Failed"):
        job.completed_at = datetime.now(timezone.utc)
    db.commit()


def process_github_ingestion(
    repository_id: str,
    job_id: str,
    canonical_url: str,
    branch: str,
    token: str | None = None,
) -> None:
    db = SessionLocal()
    dest_dir = settings.storage_dir / repository_id
    try:
        _update_job(db, job_id, "Validating", 10, "Validating repository & branch")
        if dest_dir.exists():
            shutil.rmtree(dest_dir, ignore_errors=True)
        dest_dir.mkdir(parents=True, exist_ok=True)

        _update_job(db, job_id, "Cloning / Extracting", 25, f"Cloning branch '{branch}'")
        commit_hash, author, message = clone_github_repository(
            canonical_url=canonical_url,
            dest_dir=dest_dir,
            branch=branch,
            token=token,
        )

        _finalize_ingestion(db, repository_id, job_id, dest_dir, commit_hash, author, message)
    except Exception as exc:
        repo = db.query(Repository).filter(Repository.id == repository_id).first()
        if repo:
            repo.status = "failed"
            db.commit()
        _update_job(db, job_id, "Failed", 100, "Ingestion failed", error=str(exc))
    finally:
        db.close()


def process_zip_ingestion(
    repository_id: str,
    job_id: str,
    zip_path: Path,
) -> None:
    db = SessionLocal()
    dest_dir = settings.storage_dir / repository_id
    try:
        _update_job(db, job_id, "Validating", 10, "Validating ZIP archive")
        if dest_dir.exists():
            shutil.rmtree(dest_dir, ignore_errors=True)
        dest_dir.mkdir(parents=True, exist_ok=True)

        _update_job(db, job_id, "Cloning / Extracting", 30, "Extracting archive securely")
        validate_and_extract_zip(zip_path, dest_dir)

        _finalize_ingestion(db, repository_id, job_id, dest_dir, None, None, None)
    except Exception as exc:
        repo = db.query(Repository).filter(Repository.id == repository_id).first()
        if repo:
            repo.status = "failed"
            db.commit()
        _update_job(db, job_id, "Failed", 100, "Ingestion failed", error=str(exc))
    finally:
        if zip_path.exists():
            zip_path.unlink(missing_ok=True)
        db.close()


def _finalize_ingestion(
    db: Session,
    repository_id: str,
    job_id: str,
    dest_dir: Path,
    commit_hash: str | None,
    author: str | None,
    message: str | None,
) -> None:
    _update_job(db, job_id, "Scanning", 55, "Scanning files and directory structure")
    scanned_files, directory_tree = scan_repository(dest_dir)

    _update_job(db, job_id, "Classifying", 75, "Detecting languages and frameworks")
    frameworks, package_managers, manifests, entry_points = detect_frameworks_and_tools(dest_dir)

    _update_job(db, job_id, "Indexing", 90, "Indexing file metadata and hashes")
    total_files, source_count, total_size, lang_dist = index_repository_files(
        db, repository_id, scanned_files
    )

    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if repo:
        repo.local_path = str(dest_dir)
        repo.latest_commit_hash = commit_hash
        repo.total_files = total_files
        repo.source_files_count = source_count
        repo.total_size_bytes = total_size
        repo.languages = lang_dist
        repo.frameworks = frameworks
        repo.status = "ready"

    if commit_hash:
        existing_commit = (
            db.query(RepositoryCommit)
            .filter(
                RepositoryCommit.repository_id == repository_id,
                RepositoryCommit.commit_hash == commit_hash,
            )
            .first()
        )
        if not existing_commit:
            db.add(
                RepositoryCommit(
                    repository_id=repository_id,
                    commit_hash=commit_hash,
                    author_name=author,
                    message=message,
                )
            )

    db.add(
        ProcessingResult(
            repository_id=repository_id,
            commit_hash=commit_hash,
            summary={
                "total_files": total_files,
                "source_files": source_count,
                "total_size_bytes": total_size,
                "languages": lang_dist,
            },
            directory_tree=directory_tree,
            manifests=manifests,
            package_managers=package_managers,
            entry_points=entry_points,
        )
    )
    db.commit()

    _update_job(db, job_id, "Completed", 100, "Repository ready for Phase 4 analysis")
