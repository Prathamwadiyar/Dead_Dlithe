from pathlib import Path
from app.models.code_relationship import CodeRelationship
from app.models.code_symbol import CodeImport, CodeSymbol


def resolve_import_path(
    source_file_path: str,
    source_module: str,
    is_relative: bool,
    all_file_paths: set[str],
) -> str | None:
    """
    Attempts to resolve an import module string to an internal repository file path.
    Returns None if external or unresolvable.
    """
    if not source_module:
        return None

    clean_mod = source_module.strip().strip("'\"")
    if is_relative or clean_mod.startswith("."):
        base_dir = Path(source_file_path).parent
        rel_clean = clean_mod.lstrip("./")
        candidate_base = (base_dir / rel_clean).as_posix()
        for ext in ("", ".py", ".ts", ".tsx", ".js", ".jsx", "/index.ts", "/index.tsx", "/index.js", "/__init__.py"):
            cand = f"{candidate_base}{ext}"
            if cand in all_file_paths:
                return cand
        return None

    # Dotted Python-style or slash-style internal module
    slash_mod = clean_mod.replace(".", "/")
    for ext in (".py", ".ts", ".tsx", ".js", ".jsx", ".go", ".rs", "/__init__.py"):
        for prefix in ("", "src/", "backend/", "app/"):
            cand = f"{prefix}{slash_mod}{ext}"
            if cand in all_file_paths:
                return cand

    return None


def build_relationships(
    repository_id: str,
    symbols: list[CodeSymbol],
    imports: list[CodeImport],
    all_file_paths: set[str],
) -> list[CodeRelationship]:
    relationships: list[CodeRelationship] = []

    # 1. File -> File import relationships
    for imp in imports:
        resolved = resolve_import_path(
            imp.file_path, imp.source_module, imp.is_relative, all_file_paths
        )
        if resolved:
            imp.resolved_file_path = resolved
            imp.resolution_status = "resolved"
            relationships.append(
                CodeRelationship(
                    repository_id=repository_id,
                    source_entity=imp.file_path,
                    source_type="file",
                    target_entity=resolved,
                    target_type="file",
                    relationship_type="imports",
                    evidence_file=imp.file_path,
                    evidence_start_line=imp.line_number,
                    evidence_end_line=imp.line_number,
                    resolution_status="resolved",
                    confidence="high",
                )
            )
        else:
            imp.resolution_status = "unresolved"
            relationships.append(
                CodeRelationship(
                    repository_id=repository_id,
                    source_entity=imp.file_path,
                    source_type="file",
                    target_entity=imp.source_module,
                    target_type="external_module",
                    relationship_type="imports",
                    evidence_file=imp.file_path,
                    evidence_start_line=imp.line_number,
                    evidence_end_line=imp.line_number,
                    resolution_status="unresolved",
                    confidence="medium",
                )
            )

    # 2. Static Call Graph relationships (function/method -> function/method)
    symbol_by_name: dict[str, CodeSymbol] = {}
    for sym in symbols:
        if sym.symbol_type in ("function", "method"):
            symbol_by_name[sym.name] = sym

    for sym in symbols:
        if sym.symbol_type not in ("function", "method") or not sym.calls:
            continue
        for called_name in sym.calls:
            short_name = called_name.split(".")[-1]
            target_sym = symbol_by_name.get(short_name)
            if target_sym:
                relationships.append(
                    CodeRelationship(
                        repository_id=repository_id,
                        source_entity=sym.qualified_name,
                        source_type=sym.symbol_type,
                        target_entity=target_sym.qualified_name,
                        target_type=target_sym.symbol_type,
                        relationship_type="calls",
                        evidence_file=sym.file_path,
                        evidence_start_line=sym.start_line,
                        evidence_end_line=sym.end_line,
                        resolution_status="inferred",
                        confidence="medium",
                    )
                )

    return relationships
