import uuid
from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Index, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CodeRelationship(Base):
    __tablename__ = "code_relationships"
    __table_args__ = (
        Index("ix_code_rel_repo_type", "repository_id", "relationship_type"),
        Index("ix_code_rel_source", "repository_id", "source_entity"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    repository_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False
    )
    source_entity: Mapped[str] = mapped_column(String(512), nullable=False)
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)  # file, function, class, component, route
    target_entity: Mapped[str] = mapped_column(String(512), nullable=False)
    target_type: Mapped[str] = mapped_column(String(64), nullable=False)
    relationship_type: Mapped[str] = mapped_column(String(64), nullable=False)  # imports, calls, inherits, implements, api_call, db_query

    evidence_file: Mapped[str] = mapped_column(String(1024), nullable=False)
    evidence_start_line: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    evidence_end_line: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    resolution_status: Mapped[str] = mapped_column(String(32), default="resolved", nullable=False)  # resolved, unresolved, inferred
    confidence: Mapped[str] = mapped_column(String(32), default="high", nullable=False)  # high, medium, low
    extra_metadata: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
