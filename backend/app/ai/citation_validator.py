import re
from sqlalchemy.orm import Session
from app.models.repository_file import RepositoryFile

CITATION_PATTERN = re.compile(r"`?([A-Za-z0-9_./\-]+?\.[A-Za-z0-9]+)`?\s*(?:\(|—|-|:)?\s*[Ll]ines?\s*(\d+)(?:\s*[–\-]\s*(\d+))?")


def validate_citations(
    db: Session,
    repository_id: str,
    answer_text: str,
) -> list[dict]:
    """
    Extracts file/line citations from the model's response and validates
    that every cited file belongs to the active repository and has valid line bounds.
    """
    repo_files = (
        db.query(RepositoryFile)
        .filter(RepositoryFile.repository_id == repository_id)
        .all()
    )
    file_map = {f.normalized_path: f for f in repo_files}

    validated: list[dict] = []
    seen: set[tuple[str, int, int]] = set()

    for match in CITATION_PATTERN.finditer(answer_text):
        path = match.group(1).strip()
        start_line = int(match.group(2))
        end_line = int(match.group(3)) if match.group(3) else start_line

        rf = file_map.get(path)
        if not rf:
            continue
        if start_line < 1 or end_line < start_line or start_line > max(1, rf.line_count):
            continue

        key = (path, start_line, end_line)
        if key in seen:
            continue
        seen.add(key)

        validated.append(
            {
                "file_path": path,
                "start_line": start_line,
                "end_line": min(end_line, max(1, rf.line_count)),
                "is_validated": True,
            }
        )

    return validated
