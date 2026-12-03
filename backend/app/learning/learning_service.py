from pathlib import Path
from sqlalchemy.orm import Session

from app.models.analysis_job import ArchitectureComponent
from app.models.code_symbol import CodeSymbol
from app.models.learning import (
    LearningModule,
    LearningPath,
    Quiz,
    QuizAttempt,
    QuizQuestion,
)
from app.models.repository import Repository
from app.models.repository_file import RepositoryFile


def generate_learning_path(
    db: Session,
    repository_id: str,
    objective: str = "Understand this repository",
    difficulty: str = "intermediate",
) -> LearningPath:
    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repo:
        raise ValueError("Repository not found.")

    arch = (
        db.query(ArchitectureComponent)
        .filter(ArchitectureComponent.repository_id == repository_id)
        .all()
    )
    files = (
        db.query(RepositoryFile)
        .filter(RepositoryFile.repository_id == repository_id, RepositoryFile.is_source_code == True)  # noqa: E712
        .limit(50)
        .all()
    )

    path = LearningPath(
        repository_id=repository_id,
        title=f"{repo.name} — {objective}",
        objective=objective,
        difficulty=difficulty,
    )
    db.add(path)
    db.flush()

    modules_data: list[tuple[str, str, list[str], int]] = []
    if arch:
        for comp in arch:
            modules_data.append(
                (
                    f"{comp.pattern_name} ({comp.layer.title()})",
                    comp.explanation,
                    comp.evidence_files[:5],
                    15,
                )
            )
    else:
        sample_paths = [f.normalized_path for f in files[:5]]
        modules_data.append(
            (
                "Core Repository Structure",
                f"Explore the primary source files and entry points of {repo.full_name}.",
                sample_paths,
                20,
            )
        )

    for idx, (title, desc, rel_files, mins) in enumerate(modules_data, start=1):
        db.add(
            LearningModule(
                path_id=path.id,
                order_index=idx,
                title=title,
                description=desc,
                relevant_files=rel_files,
                estimated_minutes=mins,
            )
        )

    db.commit()
    db.refresh(path)
    return path


def generate_walkthrough(
    db: Session,
    repository_id: str,
    file_path: str,
    level: str = "intermediate",
) -> dict:
    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repo or not repo.local_path:
        raise ValueError("Repository not found.")

    full_path = Path(repo.local_path) / file_path
    if not full_path.exists():
        raise ValueError(f"File '{file_path}' not found in repository.")

    lines = full_path.read_text(encoding="utf-8", errors="replace").splitlines()
    symbols = (
        db.query(CodeSymbol)
        .filter(CodeSymbol.repository_id == repository_id, CodeSymbol.file_path == file_path)
        .order_by(CodeSymbol.start_line)
        .all()
    )

    annotations = []
    for sym in symbols:
        if level == "beginner":
            note = f"Defines {sym.symbol_type} `{sym.name}` (lines {sym.start_line}-{sym.end_line})."
        elif level == "advanced":
            calls_str = ", ".join(sym.calls[:5]) if sym.calls else "no direct internal calls"
            note = f"`{sym.qualified_name}` ({sym.symbol_type}): invokes {calls_str}."
        else:
            note = f"{sym.symbol_type.title()} `{sym.name}` — {sym.signature or sym.name}."

        annotations.append(
            {
                "start_line": sym.start_line,
                "end_line": sym.end_line,
                "symbol_name": sym.name,
                "symbol_type": sym.symbol_type,
                "explanation": note,
            }
        )

    return {
        "file_path": file_path,
        "level": level,
        "total_lines": len(lines),
        "code": "\n".join(lines[:300]),
        "annotations": annotations,
    }


def generate_quiz(
    db: Session,
    repository_id: str,
    difficulty: str = "intermediate",
) -> Quiz:
    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repo:
        raise ValueError("Repository not found.")

    symbols = (
        db.query(CodeSymbol)
        .filter(CodeSymbol.repository_id == repository_id)
        .limit(15)
        .all()
    )
    if not symbols:
        raise ValueError("Run Code Analysis (Phase 4) before generating a quiz.")

    quiz = Quiz(
        repository_id=repository_id,
        title=f"{repo.name} Code Comprehension Quiz",
        difficulty=difficulty,
    )
    db.add(quiz)
    db.flush()

    for sym in symbols[:5]:
        other_files = list({s.file_path for s in symbols if s.file_path != sym.file_path})[:3]
        while len(other_files) < 3:
            other_files.append(f"module_{len(other_files) + 1}.py")

        options = [sym.file_path] + other_files[:3]
        db.add(
            QuizQuestion(
                quiz_id=quiz.id,
                question_text=f"Where is the {sym.symbol_type} `{sym.name}` defined in {repo.name}?",
                options=options,
                correct_index=0,
                explanation=f"`{sym.name}` is defined in `{sym.file_path}` at lines {sym.start_line}-{sym.end_line}.",
                file_path=sym.file_path,
                start_line=sym.start_line,
                end_line=sym.end_line,
            )
        )

    db.commit()
    db.refresh(quiz)
    return quiz


def evaluate_quiz_attempt(
    db: Session,
    quiz_id: str,
    answers: dict[str, int],
) -> dict:
    quiz = db.query(Quiz).filter(Quiz.id == quiz_id).first()
    if not quiz:
        raise ValueError("Quiz not found.")

    correct = 0
    results = []
    for q in quiz.questions:
        chosen = answers.get(q.id, -1)
        is_correct = chosen == q.correct_index
        if is_correct:
            correct += 1
        results.append(
            {
                "question_id": q.id,
                "is_correct": is_correct,
                "correct_index": q.correct_index,
                "explanation": q.explanation,
                "file_path": q.file_path,
                "start_line": q.start_line,
                "end_line": q.end_line,
            }
        )

    attempt = QuizAttempt(
        quiz_id=quiz.id,
        repository_id=quiz.repository_id,
        score=correct,
        total_questions=len(quiz.questions),
        answers=answers,
    )
    db.add(attempt)
    db.commit()

    return {
        "attempt_id": attempt.id,
        "score": correct,
        "total_questions": len(quiz.questions),
        "results": results,
    }
