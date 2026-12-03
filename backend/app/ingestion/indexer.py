from collections import Counter
from sqlalchemy.orm import Session
from app.ingestion.scanner import ScannedFile
from app.models.repository_file import RepositoryFile


def index_repository_files(
    db: Session,
    repository_id: str,
    scanned_files: list[ScannedFile],
) -> tuple[int, int, int, dict[str, int]]:
    """
    Stores normalized file records with duplicate detection.
    Supports incremental re-indexing by clearing stale records for the repo.
    Returns (total_files, source_files_count, total_size_bytes, language_distribution).
    """
    db.query(RepositoryFile).filter(RepositoryFile.repository_id == repository_id).delete()

    seen_hashes: set[str] = set()
    lang_counter: Counter[str] = Counter()
    total_size = 0
    source_count = 0

    records: list[RepositoryFile] = []
    for f in scanned_files:
        is_duplicate = f.sha256_hash in seen_hashes
        seen_hashes.add(f.sha256_hash)

        total_size += f.size_bytes
        if f.is_source_code:
            source_count += 1
            if f.language:
                lang_counter[f.language] += 1

        records.append(
            RepositoryFile(
                repository_id=repository_id,
                normalized_path=f.normalized_path,
                file_name=f.file_name,
                extension=f.extension,
                category=f.category,
                language=f.language,
                size_bytes=f.size_bytes,
                line_count=f.line_count,
                sha256_hash=f.sha256_hash,
                is_binary=f.is_binary,
                is_source_code=f.is_source_code,
                is_duplicate=is_duplicate,
            )
        )

    db.bulk_save_objects(records)
    db.commit()

    return len(scanned_files), source_count, total_size, dict(lang_counter)
