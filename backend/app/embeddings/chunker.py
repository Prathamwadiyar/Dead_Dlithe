import hashlib
from pathlib import Path
from sqlalchemy.orm import Session

from app.models.code_symbol import CodeSymbol
from app.models.embedding_record import CodeChunk
from app.models.repository_file import RepositoryFile

MAX_CHUNK_LINES = 80
OVERLAP_LINES = 10


def _hash_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="ignore")).hexdigest()


def build_code_chunks(
    db: Session,
    repository_id: str,
    root_dir: Path,
) -> list[CodeChunk]:
    """
    Creates code-aware chunks using Phase 4 CodeSymbol boundaries,
    falling back to overlapping line blocks for files without symbols.
    """
    db.query(CodeChunk).filter(CodeChunk.repository_id == repository_id).delete()

    repo_files = (
        db.query(RepositoryFile)
        .filter(
            RepositoryFile.repository_id == repository_id,
            RepositoryFile.is_binary == False,  # noqa: E712
            RepositoryFile.category.in_(["source_code", "tests", "documentation", "configuration"]),
        )
        .all()
    )

    symbols_by_file: dict[str, list[CodeSymbol]] = {}
    for sym in db.query(CodeSymbol).filter(CodeSymbol.repository_id == repository_id).all():
        symbols_by_file.setdefault(sym.file_id, []).append(sym)

    chunks: list[CodeChunk] = []

    for rf in repo_files:
        full_path = root_dir / rf.normalized_path
        if not full_path.exists():
            continue
        try:
            lines = full_path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        if not lines:
            continue

        file_symbols = sorted(symbols_by_file.get(rf.id, []), key=lambda s: s.start_line)
        if file_symbols:
            for sym in file_symbols:
                start_idx = max(0, sym.start_line - 1)
                end_idx = min(len(lines), sym.end_line)
                if end_idx <= start_idx:
                    continue

                # Split oversized symbols into overlapping windows
                if end_idx - start_idx > MAX_CHUNK_LINES:
                    cur = start_idx
                    while cur < end_idx:
                        win_end = min(end_idx, cur + MAX_CHUNK_LINES)
                        snippet = "\n".join(lines[cur:win_end])
                        chunks.append(
                            CodeChunk(
                                repository_id=repository_id,
                                file_id=rf.id,
                                file_path=rf.normalized_path,
                                language=rf.language,
                                symbol_id=sym.id,
                                symbol_name=sym.qualified_name,
                                chunk_type=sym.symbol_type,
                                start_line=cur + 1,
                                end_line=win_end,
                                content=snippet,
                                content_hash=_hash_text(snippet),
                            )
                        )
                        if win_end == end_idx:
                            break
                        cur = win_end - OVERLAP_LINES
                else:
                    snippet = "\n".join(lines[start_idx:end_idx])
                    chunks.append(
                        CodeChunk(
                            repository_id=repository_id,
                            file_id=rf.id,
                            file_path=rf.normalized_path,
                            language=rf.language,
                            symbol_id=sym.id,
                            symbol_name=sym.qualified_name,
                            chunk_type=sym.symbol_type,
                            start_line=start_idx + 1,
                            end_line=end_idx,
                            content=snippet,
                            content_hash=_hash_text(snippet),
                        )
                    )
        else:
            # Fallback overlapping block chunker
            cur = 0
            while cur < len(lines):
                win_end = min(len(lines), cur + MAX_CHUNK_LINES)
                snippet = "\n".join(lines[cur:win_end])
                chunks.append(
                    CodeChunk(
                        repository_id=repository_id,
                        file_id=rf.id,
                        file_path=rf.normalized_path,
                        language=rf.language,
                        symbol_id=None,
                        symbol_name=None,
                        chunk_type="file_block",
                        start_line=cur + 1,
                        end_line=win_end,
                        content=snippet,
                        content_hash=_hash_text(snippet),
                    )
                )
                if win_end == len(lines):
                    break
                cur = win_end - OVERLAP_LINES

    if chunks:
        db.bulk_save_objects(chunks)
        db.commit()
    return db.query(CodeChunk).filter(CodeChunk.repository_id == repository_id).all()
