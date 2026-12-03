from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.learning.learning_service import (
    evaluate_quiz_attempt,
    generate_learning_path,
    generate_quiz,
    generate_walkthrough,
)
from app.models.learning import (
    LearningModule,
    LearningPath,
    LearningProfile,
    Quiz,
    QuizAttempt,
)
from app.models.repository import Repository

router = APIRouter(tags=["atlas-learn"])


class GeneratePathRequest(BaseModel):
    objective: str = "Understand this repository"
    difficulty: str = "intermediate"


class WalkthroughRequest(BaseModel):
    file_path: str
    level: str = "intermediate"


class GenerateQuizRequest(BaseModel):
    difficulty: str = "intermediate"


class QuizAttemptRequest(BaseModel):
    answers: dict[str, int]


class UpdateProfileRequest(BaseModel):
    experience_level: str | None = None
    preferred_depth: str | None = None
    learning_objective: str | None = None


def _get_repo_or_404(db: Session, repository_id: str) -> Repository:
    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")
    return repo


def _serialize_path(p: LearningPath) -> dict:
    return {
        "id": p.id,
        "repository_id": p.repository_id,
        "title": p.title,
        "objective": p.objective,
        "difficulty": p.difficulty,
        "modules": [
            {
                "id": m.id,
                "order_index": m.order_index,
                "title": m.title,
                "description": m.description,
                "relevant_files": m.relevant_files,
                "estimated_minutes": m.estimated_minutes,
                "is_completed": m.is_completed,
            }
            for m in p.modules
        ],
    }


@router.post("/api/repositories/{repository_id}/learn/paths/generate", status_code=status.HTTP_201_CREATED)
def create_learning_path(
    repository_id: str,
    payload: GeneratePathRequest,
    db: Session = Depends(get_db),
):
    _get_repo_or_404(db, repository_id)
    path = generate_learning_path(db, repository_id, payload.objective, payload.difficulty)
    return _serialize_path(path)


@router.get("/api/repositories/{repository_id}/learn/paths")
def list_learning_paths(repository_id: str, db: Session = Depends(get_db)):
    _get_repo_or_404(db, repository_id)
    paths = (
        db.query(LearningPath)
        .filter(LearningPath.repository_id == repository_id)
        .order_by(LearningPath.created_at.desc())
        .all()
    )
    return {"paths": [_serialize_path(p) for p in paths]}


@router.post("/api/learn/paths/{path_id}/modules/{module_id}/complete")
def complete_learning_module(path_id: str, module_id: str, db: Session = Depends(get_db)):
    mod = (
        db.query(LearningModule)
        .filter(LearningModule.path_id == path_id, LearningModule.id == module_id)
        .first()
    )
    if not mod:
        raise HTTPException(status_code=404, detail="Learning module not found.")
    mod.is_completed = True
    mod.completed_at = datetime.now(timezone.utc)
    db.commit()
    return {"id": mod.id, "is_completed": True}


@router.post("/api/repositories/{repository_id}/learn/walkthrough")
def create_walkthrough(
    repository_id: str,
    payload: WalkthroughRequest,
    db: Session = Depends(get_db),
):
    _get_repo_or_404(db, repository_id)
    try:
        return generate_walkthrough(db, repository_id, payload.file_path, payload.level)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/api/repositories/{repository_id}/learn/quizzes/generate", status_code=status.HTTP_201_CREATED)
def create_quiz(
    repository_id: str,
    payload: GenerateQuizRequest,
    db: Session = Depends(get_db),
):
    _get_repo_or_404(db, repository_id)
    try:
        quiz = generate_quiz(db, repository_id, payload.difficulty)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {
        "id": quiz.id,
        "title": quiz.title,
        "difficulty": quiz.difficulty,
        "questions": [
            {
                "id": q.id,
                "question_text": q.question_text,
                "options": q.options,
                "file_path": q.file_path,
                "start_line": q.start_line,
                "end_line": q.end_line,
            }
            for q in quiz.questions
        ],
    }


@router.post("/api/learn/quizzes/{quiz_id}/attempts")
def submit_quiz_attempt(
    quiz_id: str,
    payload: QuizAttemptRequest,
    db: Session = Depends(get_db),
):
    try:
        return evaluate_quiz_attempt(db, quiz_id, payload.answers)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/repositories/{repository_id}/learn/progress")
def get_learning_progress(repository_id: str, db: Session = Depends(get_db)):
    _get_repo_or_404(db, repository_id)
    paths = db.query(LearningPath).filter(LearningPath.repository_id == repository_id).all()
    total_modules = sum(len(p.modules) for p in paths)
    completed_modules = sum(1 for p in paths for m in p.modules if m.is_completed)
    attempts = db.query(QuizAttempt).filter(QuizAttempt.repository_id == repository_id).all()

    return {
        "repository_id": repository_id,
        "paths_count": len(paths),
        "total_modules": total_modules,
        "completed_modules": completed_modules,
        "quiz_attempts": len(attempts),
        "latest_quiz_score": f"{attempts[-1].score}/{attempts[-1].total_questions}" if attempts else None,
    }


@router.get("/api/repositories/{repository_id}/learn/recommendations")
def get_learning_recommendations(repository_id: str, db: Session = Depends(get_db)):
    _get_repo_or_404(db, repository_id)
    paths = db.query(LearningPath).filter(LearningPath.repository_id == repository_id).all()
    recs: list[str] = []

    if not paths:
        recs.append("Generate a structured Learning Path to map out the repository architecture.")
    else:
        incomplete = [m for p in paths for m in p.modules if not m.is_completed]
        if incomplete:
            recs.append(f"Continue with module: {incomplete[0].title}.")
        else:
            recs.append("All learning path modules completed. Test your understanding with a code quiz.")

    attempts = db.query(QuizAttempt).filter(QuizAttempt.repository_id == repository_id).all()
    if not attempts:
        recs.append("Take a repository-grounded quiz to verify your comprehension.")

    return {"recommendations": recs}


@router.get("/api/learn/profile")
def get_learning_profile(db: Session = Depends(get_db)):
    profile = db.query(LearningProfile).first()
    if not profile:
        profile = LearningProfile()
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return {
        "experience_level": profile.experience_level,
        "preferred_depth": profile.preferred_depth,
        "learning_objective": profile.learning_objective,
    }


@router.patch("/api/learn/profile")
def update_learning_profile(payload: UpdateProfileRequest, db: Session = Depends(get_db)):
    profile = db.query(LearningProfile).first()
    if not profile:
        profile = LearningProfile()
        db.add(profile)
    if payload.experience_level is not None:
        profile.experience_level = payload.experience_level
    if payload.preferred_depth is not None:
        profile.preferred_depth = payload.preferred_depth
    if payload.learning_objective is not None:
        profile.learning_objective = payload.learning_objective
    db.commit()
    db.refresh(profile)
    return {
        "experience_level": profile.experience_level,
        "preferred_depth": profile.preferred_depth,
        "learning_objective": profile.learning_objective,
    }
