import uuid
from datetime import datetime, timezone
from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class CodeSymbol(Base):
    __tablename__ = "code_symbols"
    __table_args__ = (
        Index("ix_code_symbol_repo_type", "repository_id", "symbol_type"),
        Index("ix_code_symbol_repo_file", "repository_id", "file_id"),
        Index("ix_code_symbol_qname", "repository_id", "qualified_name"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    repository_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False
    )
    file_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("repository_files.id", ondelete="CASCADE"), nullable=False
    )
    file_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    file_hash: Mapped[str] = mapped_column(String(64), nullable=False)

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    symbol_type: Mapped[str] = mapped_column(String(64), nullable=False)  # function, method, class, interface, enum, struct, variable
    qualified_name: Mapped[str] = mapped_column(String(512), nullable=False)
    signature: Mapped[str | None] = mapped_column(Text, nullable=True)
    parameters: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    return_type: Mapped[str | None] = mapped_column(String(255), nullable=True)

    start_line: Mapped[int] = mapped_column(Integer, nullable=False)
    end_line: Mapped[int] = mapped_column(Integer, nullable=False)
    language: Mapped[str] = mapped_column(String(64), nullable=False)
    parent_symbol: Mapped[str | None] = mapped_column(String(255), nullable=True)
    docstring: Mapped[str | None] = mapped_column(Text, nullable=True)
    decorators: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    calls: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    extra_metadata: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    analysis_status: Mapped[str] = mapped_column(String(32), default="parsed", nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


class CodeImport(Base):
    __tablename__ = "code_imports"
    __table_args__ = (
        Index("ix_code_import_repo_file", "repository_id", "file_id"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    repository_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("repositories.id", ondelete="CASCADE"), nullable=False
    )
    file_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("repository_files.id", ondelete="CASCADE"), nullable=False
    )
    file_path: Mapped[str] = mapped_column(String(1024), nullable=False)
    source_module: Mapped[str] = mapped_column(String(512), nullable=False)
    imported_names: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    is_relative: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    line_number: Mapped[int] = mapped_column(Integer, nullable=False)
    resolved_file_path: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    resolution_status: Mapped[str] = mapped_column(String(32), default="unresolved", nullable=False)
