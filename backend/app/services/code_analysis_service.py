from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy.orm import Session

from app.analysis.architecture_detector import detect_architecture
from app.analysis.dependency_analyzer import build_relationships
from app.analysis.graph_builder import build_repository_graph_metrics
from app.analysis.tree_sitter_engine import parse_source_file
from app.database import SessionLocal
from app.models.analysis_job import AnalysisJob, ArchitectureComponent
from app.models.code_relationship import CodeRelationship
from app.models.code_symbol import CodeImport, CodeSymbol
from app.models.repository import Repository
from app.models.repository_file import RepositoryFile


def _update_analysis_job(
    db: Session,
    job_id: str,
    status: str,
    progress: int,
    step: str,
    error: str | None = None,
) -> None:
    job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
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


def run_code_analysis(repository_id: str, job_id: str) -> None:
    db = SessionLocal()
    try:
        repo = db.query(Repository).filter(Repository.id == repository_id).first()
        if not repo or not repo.local_path:
            _update_analysis_job(db, job_id, "Failed", 100, "Failed", "Repository local path not found.")
            return

        root_dir = Path(repo.local_path)
        _update_analysis_job(db, job_id, "Parsing", 15, "Loading indexed source files")

        repo_files = (
            db.query(RepositoryFile)
            .filter(
                RepositoryFile.repository_id == repository_id,
                RepositoryFile.is_source_code == True,  # noqa: E712
            )
            .all()
        )
        all_file_paths = {
            f.normalized_path
            for f in db.query(RepositoryFile).filter(RepositoryFile.repository_id == repository_id).all()
        }

        # Incremental check: map existing parsed symbols by file_id -> file_hash
        existing_symbols = db.query(CodeSymbol).filter(CodeSymbol.repository_id == repository_id).all()
        existing_hash_by_file: dict[str, str] = {}
        for s in existing_symbols:
            existing_hash_by_file[s.file_id] = s.file_hash

        files_parsed = 0
        files_skipped = 0
        files_failed = 0

        new_symbols: list[CodeSymbol] = []
        new_imports: list[CodeImport] = []
        changed_file_ids: set[str] = set()

        for idx, rf in enumerate(repo_files):
            if existing_hash_by_file.get(rf.id) == rf.sha256_hash:
                files_skipped += 1
                continue

            changed_file_ids.add(rf.id)
            full_path = root_dir / rf.normalized_path
            result = parse_source_file(full_path, rf.normalized_path, rf.language)

            if result.status == "failed":
                files_failed += 1
            elif result.status == "unsupported":
                files_skipped += 1
            else:
                files_parsed += 1
                for sym in result.symbols:
                    new_symbols.append(
                        CodeSymbol(
                            repository_id=repository_id,
                            file_id=rf.id,
                            file_path=rf.normalized_path,
                            file_hash=rf.sha256_hash,
                            name=sym.name,
                            symbol_type=sym.symbol_type,
                            qualified_name=sym.qualified_name,
                            signature=sym.signature,
                            parameters=sym.parameters,
                            return_type=sym.return_type,
                            start_line=sym.start_line,
                            end_line=sym.end_line,
                            language=result.language,
                            parent_symbol=sym.parent_symbol,
                            docstring=sym.docstring,
                            decorators=sym.decorators,
                            calls=sym.calls,
                            extra_metadata=sym.extra_metadata,
                            analysis_status=result.status,
                        )
                    )
                for imp in result.imports:
                    new_imports.append(
                        CodeImport(
                            repository_id=repository_id,
                            file_id=rf.id,
                            file_path=rf.normalized_path,
                            source_module=imp.source_module,
                            imported_names=imp.imported_names,
                            is_relative=imp.is_relative,
                            line_number=imp.line_number,
                        )
                    )

            if idx % 25 == 0 and repo_files:
                pct = 15 + int((idx / len(repo_files)) * 45)
                _update_analysis_job(db, job_id, "Parsing", pct, f"Parsed {idx + 1}/{len(repo_files)} files")

        # Remove stale symbols/imports for changed files
        if changed_file_ids:
            db.query(CodeSymbol).filter(
                CodeSymbol.repository_id == repository_id,
                CodeSymbol.file_id.in_(changed_file_ids),
            ).delete(synchronize_session=False)
            db.query(CodeImport).filter(
                CodeImport.repository_id == repository_id,
                CodeImport.file_id.in_(changed_file_ids),
            ).delete(synchronize_session=False)

        if new_symbols:
            db.bulk_save_objects(new_symbols)
        if new_imports:
            db.bulk_save_objects(new_imports)
        db.commit()

        _update_analysis_job(db, job_id, "Resolving", 70, "Building dependency & call graph")
        all_symbols = db.query(CodeSymbol).filter(CodeSymbol.repository_id == repository_id).all()
        all_imports = db.query(CodeImport).filter(CodeImport.repository_id == repository_id).all()

        db.query(CodeRelationship).filter(CodeRelationship.repository_id == repository_id).delete()
        relationships = build_relationships(repository_id, all_symbols, all_imports, all_file_paths)
        if relationships:
            db.bulk_save_objects(relationships)
        db.commit()

        _update_analysis_job(db, job_id, "Architecture", 85, "Detecting architectural patterns")
        db.query(ArchitectureComponent).filter(ArchitectureComponent.repository_id == repository_id).delete()
        arch_components = detect_architecture(repository_id, sorted(all_file_paths), repo.frameworks or [])
        if arch_components:
            db.bulk_save_objects(arch_components)
        db.commit()

        _update_analysis_job(db, job_id, "Graphing", 95, "Computing NetworkX graph metrics")
        graph_metrics, circular_deps = build_repository_graph_metrics(sorted(all_file_paths), relationships)

        job = db.query(AnalysisJob).filter(AnalysisJob.id == job_id).first()
        if job:
            job.files_parsed = files_parsed
            job.files_skipped = files_skipped
            job.files_failed = files_failed
            job.symbols_extracted = len(all_symbols)
            job.relationships_extracted = len(relationships)
            job.circular_dependencies = circular_deps
            job.graph_metrics = graph_metrics
            db.commit()

        _update_analysis_job(db, job_id, "Completed", 100, "Code intelligence ready")
    except Exception as exc:
        _update_analysis_job(db, job_id, "Failed", 100, "Analysis failed", error=str(exc))
    finally:
        db.close()
