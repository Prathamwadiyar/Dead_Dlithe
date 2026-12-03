import sqlite3
from app.config import settings
from app.models.embedding_record import CodeChunk


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(str(settings.fts_db_path))
    conn.execute(
        """
        CREATE VIRTUAL TABLE IF NOT EXISTS code_chunks_fts USING fts5(
            chunk_id UNINDEXED,
            repository_id UNINDEXED,
            file_path,
            symbol_name,
            content
        )
        """
    )
    return conn


def sync_fts_index(repository_id: str, chunks: list[CodeChunk]) -> None:
    conn = _get_conn()
    try:
        conn.execute("DELETE FROM code_chunks_fts WHERE repository_id = ?", (repository_id,))
        rows = [
            (c.id, repository_id, c.file_path, c.symbol_name or "", c.content)
            for c in chunks
        ]
        conn.executemany(
            "INSERT INTO code_chunks_fts (chunk_id, repository_id, file_path, symbol_name, content) VALUES (?, ?, ?, ?, ?)",
            rows,
        )
        conn.commit()
    finally:
        conn.close()


def search_fts_keywords(repository_id: str, query: str, limit: int = 12) -> list[tuple[str, float]]:
    # Sanitize FTS5 query tokens
    tokens = [t.strip("\"'():*+-") for t in query.split() if len(t.strip("\"'():*+-")) >= 2]
    if not tokens:
        return []
    fts_query = " OR ".join(f'"{t}"' for t in tokens[:10])

    conn = _get_conn()
    try:
        cur = conn.execute(
            """
            SELECT chunk_id, bm25(code_chunks_fts) AS score
            FROM code_chunks_fts
            WHERE repository_id = ? AND code_chunks_fts MATCH ?
            ORDER BY score
            LIMIT ?
            """,
            (repository_id, fts_query, limit),
        )
        return [(row[0], float(row[1])) for row in cur.fetchall()]
    except sqlite3.OperationalError:
        return []
    finally:
        conn.close()
