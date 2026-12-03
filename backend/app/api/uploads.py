import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.repository import IngestionJob, Repository
from app.services.ingestion_service import process_zip_ingestion

router = APIRouter(prefix="/api/uploads", tags=["uploads"])


@router.post("/zip", status_code=status.HTTP_202_ACCEPTED)
async def upload_zip_repository(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".zip"):
        raise HTTPException(status_code=400, detail="Only .zip archives are supported.")

    temp_zip_path = settings.temp_dir / f"{uuid.uuid4()}.zip"
    total_written = 0

    try:
        with open(temp_zip_path, "wb") as out_file:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                total_written += len(chunk)
                if total_written > settings.max_zip_size_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail=f"ZIP archive exceeds maximum allowed size ({settings.max_zip_size_bytes // (1024 * 1024)} MB).",
                    )
                out_file.write(chunk)
    except HTTPException:
        temp_zip_path.unlink(missing_ok=True)
        raise

    base_name = file.filename[:-4] if file.filename.lower().endswith(".zip") else file.filename
    repo = Repository(
        name=base_name,
        owner="local",
        full_name=f"local/{file.filename}",
        source_type="zip",
        default_branch="archive",
        selected_branch="archive",
        status="indexing",
    )
    db.add(repo)
    db.flush()

    job = IngestionJob(
        repository_id=repo.id,
        status="Pending",
        progress=5,
        current_step="Queued for extraction",
        started_at=datetime.now(timezone.utc),
    )
    db.add(job)
    db.commit()

    background_tasks.add_task(process_zip_ingestion, repo.id, job.id, temp_zip_path)

    return {
        "repository_id": repo.id,
        "job_id": job.id,
        "full_name": repo.full_name,
        "status": "Pending",
    }
