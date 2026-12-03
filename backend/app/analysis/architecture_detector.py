from app.models.analysis_job import ArchitectureComponent


def detect_architecture(
    repository_id: str,
    file_paths: list[str],
    frameworks: list[str],
) -> list[ArchitectureComponent]:
    components: list[ArchitectureComponent] = []
    lower_paths = [(p, p.lower()) for p in file_paths]

    # Frontend / Component-based UI
    fe_files = [
        p for p, lp in lower_paths
        if any(k in lp for k in ("components/", "pages/", "src/app", ".tsx", ".jsx", ".vue"))
    ]
    if fe_files or any(fw in frameworks for fw in ("React", "Next.js", "Vue")):
        components.append(
            ArchitectureComponent(
                repository_id=repository_id,
                pattern_name="Component-Based Frontend",
                layer="frontend",
                confidence="high" if fe_files else "medium",
                explanation="Detected UI components and frontend page modules.",
                evidence_files=fe_files[:10],
            )
        )

    # API / Routes / Controllers
    api_files = [
        p for p, lp in lower_paths
        if any(k in lp for k in ("api/", "routes/", "routers/", "controllers/", "endpoints/"))
    ]
    if api_files or any(fw in frameworks for fw in ("FastAPI", "Express", "Django", "Flask")):
        components.append(
            ArchitectureComponent(
                repository_id=repository_id,
                pattern_name="REST API Layer",
                layer="api",
                confidence="high" if api_files else "medium",
                explanation="Detected HTTP route handlers, controllers, or API framework usage.",
                evidence_files=api_files[:10],
            )
        )

    # Service / Business Logic Layer
    service_files = [p for p, lp in lower_paths if "services/" in lp or "service." in lp or "_service." in lp]
    if service_files:
        components.append(
            ArchitectureComponent(
                repository_id=repository_id,
                pattern_name="Service Layer Pattern",
                layer="service",
                confidence="high",
                explanation="Detected dedicated service modules encapsulating business logic.",
                evidence_files=service_files[:10],
            )
        )

    # Database / Models / ORM Layer
    db_files = [
        p for p, lp in lower_paths
        if any(k in lp for k in ("models/", "schemas/", "migrations/", "database.py", "prisma/"))
    ]
    if db_files or "SQLAlchemy" in frameworks:
        components.append(
            ArchitectureComponent(
                repository_id=repository_id,
                pattern_name="Data & Persistence Layer",
                layer="database",
                confidence="high" if db_files else "medium",
                explanation="Detected database models, schemas, or ORM configuration.",
                evidence_files=db_files[:10],
            )
        )

    # Test Suite
    test_files = [
        p for p, lp in lower_paths
        if any(k in lp for k in ("tests/", "test_", ".test.", ".spec.", "__tests__/"))
    ]
    if test_files:
        components.append(
            ArchitectureComponent(
                repository_id=repository_id,
                pattern_name="Automated Test Suite",
                layer="tests",
                confidence="high",
                explanation="Detected unit or integration test files.",
                evidence_files=test_files[:10],
            )
        )

    if not components:
        components.append(
            ArchitectureComponent(
                repository_id=repository_id,
                pattern_name="General / Mixed Structure",
                layer="core",
                confidence="low",
                explanation="No dominant framework-specific architectural pattern detected.",
                evidence_files=file_paths[:10],
            )
        )

    return components
