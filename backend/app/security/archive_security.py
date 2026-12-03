import os
import zipfile
from pathlib import Path
from app.config import settings


class ArchiveSecurityError(ValueError):
    pass


def validate_and_extract_zip(zip_path: Path, dest_dir: Path) -> int:
    """
    Safely extracts a ZIP archive to dest_dir.
    Prevents:
    - Corrupted/invalid ZIP files
    - Zip Slip / path traversal attacks
    - Symlink escapes
    - Zip bombs (file count & total uncompressed size limits)
    Returns total extracted bytes.
    """
    if not zip_path.exists() or not zipfile.is_zipfile(zip_path):
        raise ArchiveSecurityError("Uploaded file is not a valid ZIP archive.")

    dest_resolved = dest_dir.resolve()
    total_extracted_bytes = 0
    file_count = 0

    try:
        with zipfile.ZipFile(zip_path, "r") as zf:
            members = zf.infolist()
            if len(members) > settings.max_extracted_files:
                raise ArchiveSecurityError(
                    f"Archive exceeds maximum file limit ({settings.max_extracted_files})."
                )

            for info in members:
                # Reject symlinks (Unix mode 0120000)
                if (info.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ArchiveSecurityError(f"Symbolic links are not permitted: {info.filename}")

                # Normalize and check for path traversal
                member_name = info.filename.replace("\\", "/")
                if member_name.startswith("/") or ".." in Path(member_name).parts:
                    raise ArchiveSecurityError(f"Unsafe path in archive: {info.filename}")

                target_path = (dest_resolved / member_name).resolve()
                if not str(target_path).startswith(str(dest_resolved) + os.sep) and target_path != dest_resolved:
                    raise ArchiveSecurityError(f"Path traversal detected: {info.filename}")

                if info.is_dir():
                    target_path.mkdir(parents=True, exist_ok=True)
                    continue

                file_count += 1
                total_extracted_bytes += info.file_size
                if total_extracted_bytes > settings.max_extracted_size_bytes:
                    raise ArchiveSecurityError("Archive exceeds maximum uncompressed size limit.")

                target_path.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, "r") as src, open(target_path, "wb") as dst:
                    while True:
                        chunk = src.read(65536)
                        if not chunk:
                            break
                        dst.write(chunk)
    except zipfile.BadZipFile as exc:
        raise ArchiveSecurityError("Corrupted or malformed ZIP archive.") from exc

    return total_extracted_bytes
