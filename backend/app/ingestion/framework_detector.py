import json
from pathlib import Path


def detect_frameworks_and_tools(root_dir: Path) -> tuple[list[str], list[str], list[str], list[str]]:
    """
    Inspects dependency manifests and config files.
    Returns (frameworks, package_managers, manifests, entry_points).
    """
    frameworks: set[str] = set()
    package_managers: set[str] = set()
    manifests: list[str] = []
    entry_points: list[str] = []

    # JavaScript / TypeScript
    pkg_json = root_dir / "package.json"
    if pkg_json.exists():
        manifests.append("package.json")
        package_managers.add("npm")
        if (root_dir / "pnpm-lock.yaml").exists():
            package_managers.add("pnpm")
        if (root_dir / "yarn.lock").exists():
            package_managers.add("yarn")
        try:
            data = json.loads(pkg_json.read_text(encoding="utf-8", errors="ignore"))
            deps = {**data.get("dependencies", {}), **data.get("devDependencies", {})}
            if "react" in deps:
                frameworks.add("React")
            if "next" in deps:
                frameworks.add("Next.js")
            if "vue" in deps:
                frameworks.add("Vue")
            if "express" in deps:
                frameworks.add("Express")
            if "vite" in deps:
                frameworks.add("Vite")
            if "tailwindcss" in deps:
                frameworks.add("Tailwind CSS")
            if isinstance(data.get("main"), str):
                entry_points.append(data["main"])
        except (json.JSONDecodeError, OSError):
            pass

    # Python
    if (root_dir / "pyproject.toml").exists():
        manifests.append("pyproject.toml")
        package_managers.add("poetry/pip")
        content = (root_dir / "pyproject.toml").read_text(encoding="utf-8", errors="ignore").lower()
        for fw, label in [("fastapi", "FastAPI"), ("django", "Django"), ("flask", "Flask"), ("sqlalchemy", "SQLAlchemy")]:
            if fw in content:
                frameworks.add(label)

    if (root_dir / "requirements.txt").exists():
        manifests.append("requirements.txt")
        package_managers.add("pip")
        content = (root_dir / "requirements.txt").read_text(encoding="utf-8", errors="ignore").lower()
        for fw, label in [("fastapi", "FastAPI"), ("django", "Django"), ("flask", "Flask"), ("sqlalchemy", "SQLAlchemy")]:
            if fw in content:
                frameworks.add(label)

    # Rust / Go / Java / C++
    if (root_dir / "Cargo.toml").exists():
        manifests.append("Cargo.toml")
        package_managers.add("cargo")
        frameworks.add("Rust Cargo")
    if (root_dir / "go.mod").exists():
        manifests.append("go.mod")
        package_managers.add("go modules")
    if (root_dir / "pom.xml").exists():
        manifests.append("pom.xml")
        package_managers.add("maven")
        frameworks.add("Java Maven")
    if (root_dir / "CMakeLists.txt").exists():
        manifests.append("CMakeLists.txt")
        package_managers.add("cmake")

    # Common entry points
    for candidate in [
        "main.py", "app.py", "manage.py", "src/main.py", "app/main.py",
        "src/index.ts", "src/index.tsx", "src/main.tsx", "index.ts", "index.js",
        "main.go", "cmd/main.go", "src/main.rs", "src/main.cpp",
    ]:
        if (root_dir / candidate).exists() and candidate not in entry_points:
            entry_points.append(candidate)

    return sorted(frameworks), sorted(package_managers), sorted(manifests), entry_points
