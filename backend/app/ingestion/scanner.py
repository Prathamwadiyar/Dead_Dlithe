import os
from dataclasses import dataclass
from pathlib import Path
from app.ingestion.file_classifier import (
    DEFAULT_EXCLUDED_DIRS,
    classify_file,
    load_gitignore_spec,
)
from app.ingestion.hashing import compute_file_metrics
from app.ingestion.language_detector import detect_language


@dataclass
class ScannedFile:
    normalized_path: str
    file_name: str
    extension: str
    category: str
    language: str | None
    size_bytes: int
    line_count: int
    sha256_hash: str
    is_binary: bool
    is_source_code: bool


def scan_repository(root_dir: Path) -> tuple[list[ScannedFile], dict]:
    """
    Walks root_dir, respects .gitignore and exclusion rules,
    computes hashes/metrics, and builds a directory tree.
    """
    gitignore_spec = load_gitignore_spec(root_dir)
    scanned_files: list[ScannedFile] = []
    directory_tree: dict = {"name": root_dir.name, "type": "directory", "children": []}

    for current_root, dirs, files in os.walk(root_dir):
        # Prune excluded directories in-place
        dirs[:] = sorted(
            d for d in dirs
            if d not in DEFAULT_EXCLUDED_DIRS and not d.startswith(".git")
        )

        rel_dir = Path(current_root).relative_to(root_dir)
        for file_name in sorted(files):
            file_path = Path(current_root) / file_name
            rel_path = (rel_dir / file_name).as_posix() if str(rel_dir) != "." else file_name

            if gitignore_spec and gitignore_spec.match_file(rel_path):
                continue

            try:
                sha256_hash, size_bytes, line_count, is_binary = compute_file_metrics(file_path)
            except OSError:
                continue

            category, is_source_code = classify_file(rel_path, is_binary)
            language = detect_language(file_path) if not is_binary else None

            scanned_files.append(
                ScannedFile(
                    normalized_path=rel_path,
                    file_name=file_name,
                    extension=file_path.suffix.lower(),
                    category=category,
                    language=language,
                    size_bytes=size_bytes,
                    line_count=line_count,
                    sha256_hash=sha256_hash,
                    is_binary=is_binary,
                    is_source_code=is_source_code,
                )
            )

    return scanned_files, directory_tree
