from dataclasses import dataclass, field
from pathlib import Path
from tree_sitter_language_pack import get_parser


LANGUAGE_TO_TS_KEY: dict[str, str] = {
    "Python": "python",
    "JavaScript": "javascript",
    "TypeScript": "typescript",
    "Java": "java",
    "C": "c",
    "C++": "cpp",
    "C/C++": "cpp",
    "Go": "go",
    "Rust": "rust",
    "PHP": "php",
    "C#": "c_sharp",
}


@dataclass
class ExtractedSymbol:
    name: str
    symbol_type: str  # function, method, class, interface, enum, struct
    qualified_name: str
    start_line: int
    end_line: int
    signature: str | None = None
    parameters: list[str] = field(default_factory=list)
    return_type: str | None = None
    parent_symbol: str | None = None
    docstring: str | None = None
    decorators: list[str] = field(default_factory=list)
    calls: list[str] = field(default_factory=list)
    extra_metadata: dict = field(default_factory=dict)


@dataclass
class ExtractedImport:
    source_module: str
    imported_names: list[str]
    is_relative: bool
    line_number: int


@dataclass
class FileParseResult:
    file_path: str
    language: str
    status: str  # parsed, partial_error, unsupported, failed
    has_syntax_error: bool = False
    error_message: str | None = None
    symbols: list[ExtractedSymbol] = field(default_factory=list)
    imports: list[ExtractedImport] = field(default_factory=list)


def _node_text(node, source_bytes: bytes) -> str:
    return source_bytes[node.start_byte : node.end_byte].decode("utf-8", errors="replace")


def _collect_calls(node, source_bytes: bytes, call_node_types: set[str]) -> list[str]:
    calls: list[str] = []
    stack = [node]
    while stack:
        curr = stack.pop()
        if curr.type in call_node_types:
            func_node = curr.child_by_field_name("function") or curr.child_by_field_name("name")
            if func_node is not None:
                name = _node_text(func_node, source_bytes).strip()
                if name and name not in calls:
                    calls.append(name)
        stack.extend(reversed(curr.children))
    return calls


def parse_source_file(file_path: Path, rel_path: str, language: str | None) -> FileParseResult:
    if not language or language not in LANGUAGE_TO_TS_KEY:
        return FileParseResult(
            file_path=rel_path,
            language=language or "Unknown",
            status="unsupported",
        )

    ts_key = LANGUAGE_TO_TS_KEY[language]
    if language == "TypeScript" and rel_path.endswith(".tsx"):
        ts_key = "tsx"

    try:
        source_bytes = file_path.read_bytes()
    except OSError as exc:
        return FileParseResult(
            file_path=rel_path,
            language=language,
            status="failed",
            error_message=str(exc),
        )

    try:
        parser = get_parser(ts_key)  # type: ignore[arg-type]
        tree = parser.parse(source_bytes)
    except Exception as exc:
        return FileParseResult(
            file_path=rel_path,
            language=language,
            status="failed",
            error_message=f"Parser error: {exc}",
        )

    root = tree.root_node
    has_error = root.has_error
    symbols: list[ExtractedSymbol] = []
    imports: list[ExtractedImport] = []

    module_prefix = rel_path.rsplit(".", 1)[0].replace("/", ".")

    # Language-agnostic AST walk using Tree-sitter node types
    class_types = {
        "class_definition",
        "class_declaration",
        "struct_item",
        "struct_specifier",
        "interface_declaration",
        "enum_declaration",
        "enum_item",
        "trait_item",
    }
    func_types = {
        "function_definition",
        "function_declaration",
        "method_declaration",
        "method_definition",
        "function_item",
        "arrow_function",
    }
    import_types = {
        "import_statement",
        "import_from_statement",
        "import_declaration",
        "use_declaration",
        "preproc_include",
    }
    call_types = {"call", "call_expression", "method_invocation", "macro_invocation"}

    def walk(node, current_class: str | None = None):
        ntype = node.type

        if ntype in import_types:
            text = _node_text(node, source_bytes).strip()
            line_num = node.start_point[0] + 1
            is_rel = text.startswith("from .") or "./" in text or "../" in text
            # Extract module name cleanly
            module_node = (
                node.child_by_field_name("module_name")
                or node.child_by_field_name("source")
                or node.child_by_field_name("path")
            )
            mod_name = _node_text(module_node, source_bytes).strip("'\"<> ") if module_node else text[:120]
            imports.append(
                ExtractedImport(
                    source_module=mod_name,
                    imported_names=[],
                    is_relative=is_rel,
                    line_number=line_num,
                )
            )

        if ntype in class_types:
            name_node = node.child_by_field_name("name")
            if name_node is not None:
                cname = _node_text(name_node, source_bytes).strip()
                sym_type = (
                    "interface"
                    if "interface" in ntype
                    else "enum"
                    if "enum" in ntype
                    else "struct"
                    if "struct" in ntype
                    else "trait"
                    if "trait" in ntype
                    else "class"
                )
                symbols.append(
                    ExtractedSymbol(
                        name=cname,
                        symbol_type=sym_type,
                        qualified_name=f"{module_prefix}.{cname}",
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        parent_symbol=current_class,
                    )
                )
                for child in node.children:
                    walk(child, current_class=cname)
                return

        if ntype in func_types:
            name_node = node.child_by_field_name("name")
            if name_node is None:
                decl = node.child_by_field_name("declarator")
                if decl is not None:
                    name_node = decl.child_by_field_name("declarator") or decl.child_by_field_name("name")
            if name_node is not None:
                fname = _node_text(name_node, source_bytes).strip()
                sym_type = "method" if current_class else "function"
                qname = f"{module_prefix}.{current_class}.{fname}" if current_class else f"{module_prefix}.{fname}"
                params_node = node.child_by_field_name("parameters")
                sig = f"{fname}{_node_text(params_node, source_bytes)}" if params_node else fname
                calls = _collect_calls(node, source_bytes, call_types)
                symbols.append(
                    ExtractedSymbol(
                        name=fname,
                        symbol_type=sym_type,
                        qualified_name=qname,
                        start_line=node.start_point[0] + 1,
                        end_line=node.end_point[0] + 1,
                        signature=sig[:300],
                        parent_symbol=current_class,
                        calls=calls,
                    )
                )

        for child in node.children:
            walk(child, current_class=current_class)

    walk(root)

    return FileParseResult(
        file_path=rel_path,
        language=language,
        status="partial_error" if has_error else "parsed",
        has_syntax_error=has_error,
        error_message="Syntax error detected in file" if has_error else None,
        symbols=symbols,
        imports=imports,
    )
