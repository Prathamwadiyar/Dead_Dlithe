from pathlib import Path
import pathspec

DEFAULT_EXCLUDED_DIRS = {
    ".git",
    "node_modules",
    "__pycache__",
    ".venv",
    "venv",
    "env",
    "dist",
    "build",
    "target",
    ".next",
    ".nuxt",
    ".pytest_cache",
    ".mypy_cache",
    "coverage",
    ".idea",
    ".vscode",
}

LOCKFILES = {
    "package-lock.json",
    "yarn.lock",
    "pnpm-lock.yaml",
    "poetry.lock",
    "Pipfile.lock",
    "Cargo.lock",
    "go.sum",
    "composer.lock",
    "Gemfile.lock",
}

DEPENDENCY_MANIFESTS = {
    "package.json",
    "pyproject.toml",
    "requirements.txt",
    "Pipfile",
    "setup.py",
    "setup.cfg",
    "Cargo.toml",
    "go.mod",
    "pom.xml",
    "build.gradle",
    "build.gradle.kts",
    "CMakeLists.txt",
    "Gemfile",
    "composer.json",
}

BUILD_DEPLOYMENT_FILES = {
    "Dockerfile",
    "docker-compose.yml",
    "docker-compose.yaml",
    "Makefile",
    "Jenkinsfile",
    "Procfile",
    "vercel.json",
    "netlify.toml",
    "fly.toml",
}

CONFIG_EXTENSIONS = {".json", ".yaml", ".yml", ".toml", ".ini", ".cfg", ".conf", ".env"}
DOC_EXTENSIONS = {".md", ".mdx", ".rst", ".txt", ".adoc"}
ASSET_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".svg", ".webp", ".ico",
    ".mp4", ".webm", ".mov", ".mp3", ".wav",
    ".woff", ".woff2", ".ttf", ".eot", ".otf", ".pdf",
}
SOURCE_EXTENSIONS = {
    ".py", ".pyi", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs",
    ".java", ".kt", ".kts", ".go", ".rs", ".cpp", ".cc", ".cxx",
    ".hpp", ".hh", ".c", ".h", ".cs", ".rb", ".php", ".swift",
    ".scala", ".sql", ".sh", ".bash", ".ps1", ".html", ".css", ".scss",
}


def load_gitignore_spec(root_dir: Path) -> pathspec.PathSpec | None:
    gitignore_path = root_dir / ".gitignore"
    if not gitignore_path.exists():
        return None
    try:
        lines = gitignore_path.read_text(encoding="utf-8", errors="ignore").splitlines()
        return pathspec.PathSpec.from_lines("gitwildmatch", lines)
    except OSError:
        return None


def classify_file(rel_path: str, is_binary: bool) -> tuple[str, bool]:
    """
    Returns (category, is_source_code).
    Categories: source_code, configuration, dependencies, documentation,
                tests, assets, build_deployment, generated, lockfiles, ignored.
    """
    p = Path(rel_path)
    name = p.name
    lower_parts = [part.lower() for part in p.parts]
    ext = p.suffix.lower()

    if name in LOCKFILES:
        return "lockfiles", False

    if name in DEPENDENCY_MANIFESTS:
        return "dependencies", False

    if name in BUILD_DEPLOYMENT_FILES or ".github" in lower_parts:
        return "build_deployment", False

    if is_binary or ext in ASSET_EXTENSIONS:
        return "assets", False

    if any(part in {"test", "tests", "__tests__", "spec", "specs"} for part in lower_parts) or (
        name.startswith("test_") or ".test." in name or ".spec." in name
    ):
        if ext in SOURCE_EXTENSIONS:
            return "tests", True

    if ext in DOC_EXTENSIONS or name.upper().startswith("README") or name.upper().startswith("LICENSE"):
        return "documentation", False

    if ext in CONFIG_EXTENSIONS or name.startswith(".env") or name.endswith(".config.js") or name.endswith(".config.ts"):
        return "configuration", False

    if ext in SOURCE_EXTENSIONS:
        return "source_code", True

    return "ignored", False
