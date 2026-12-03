import json
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.embeddings.embedding_pipeline import index_repository_for_ai
from app.embeddings.ollama_client import check_ollama_health
from app.models.conversation import Conversation, EvidenceReference, Message
from app.models.embedding_record import CodeChunk, EmbeddingRecord
from app.models.repository import Repository
from app.rag.rag_pipeline import run_rag_query

router = APIRouter(tags=["ai-intelligence"])


class AskRequest(BaseModel):
    query: str
    mode: str = "auto"  # auto | lightning | ultra
    conversation_id: str | None = None


class CreateConversationRequest(BaseModel):
    title: str = "New Investigation"


def _get_repo_or_404(db: Session, repository_id: str) -> Repository:
    repo = db.query(Repository).filter(Repository.id == repository_id).first()
    if not repo:
        raise HTTPException(status_code=404, detail="Repository not found.")
    return repo


@router.post("/api/repositories/{repository_id}/embeddings/index")
async def build_ai_index(repository_id: str, db: Session = Depends(get_db)):
    _get_repo_or_404(db, repository_id)
    try:
        return await index_repository_for_ai(db, repository_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/api/repositories/{repository_id}/embeddings/status")
async def get_embeddings_status(repository_id: str, db: Session = Depends(get_db)):
    _get_repo_or_404(db, repository_id)
    chunks_count = db.query(CodeChunk).filter(CodeChunk.repository_id == repository_id).count()
    embeds_count = db.query(EmbeddingRecord).filter(EmbeddingRecord.repository_id == repository_id).count()
    ollama_online = await check_ollama_health()
    return {
        "repository_id": repository_id,
        "chunks_count": chunks_count,
        "embeddings_count": embeds_count,
        "ollama_online": ollama_online,
    }


@router.post("/api/repositories/{repository_id}/intelligence/ask")
async def ask_repository(
    repository_id: str,
    payload: AskRequest,
    db: Session = Depends(get_db),
):
    _get_repo_or_404(db, repository_id)

    # Ensure chunks exist
    if db.query(CodeChunk).filter(CodeChunk.repository_id == repository_id).count() == 0:
        await index_repository_for_ai(db, repository_id)

    history: list[dict[str, str]] = []
    conv_id = payload.conversation_id
    if conv_id:
        conv = (
            db.query(Conversation)
            .filter(Conversation.id == conv_id, Conversation.repository_id == repository_id)
            .first()
        )
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found for this repository.")
        history = [{"role": m.role, "content": m.content} for m in conv.messages]
    else:
        conv = Conversation(repository_id=repository_id, title=payload.query[:60])
        db.add(conv)
        db.commit()
        db.refresh(conv)
        conv_id = conv.id

    user_msg = Message(conversation_id=conv_id, role="user", content=payload.query)
    db.add(user_msg)
    db.commit()

    result = await run_rag_query(db, repository_id, payload.query, mode=payload.mode, history=history)

    assistant_msg = Message(
        conversation_id=conv_id,
        role="assistant",
        content=result["answer"],
        model_used=result["model_used"],
        token_usage=result["token_usage"],
    )
    db.add(assistant_msg)
    db.flush()

    for cit in result["citations"]:
        db.add(
            EvidenceReference(
                message_id=assistant_msg.id,
                file_path=cit["file_path"],
                start_line=cit["start_line"],
                end_line=cit["end_line"],
                is_validated=cit.get("is_validated", True),
            )
        )
    db.commit()

    return {
        "conversation_id": conv_id,
        "message_id": assistant_msg.id,
        **result,
    }


@router.post("/api/repositories/{repository_id}/intelligence/stream")
async def stream_repository_answer(
    repository_id: str,
    payload: AskRequest,
    db: Session = Depends(get_db),
):
    result = await ask_repository(repository_id, payload, db)

    async def event_gen():
        yield f"data: {json.dumps({'type': 'meta', 'model_used': result['model_used'], 'citations': result['citations'], 'conversation_id': result['conversation_id']})}\n\n"
        yield f"data: {json.dumps({'type': 'content', 'delta': result['answer']})}\n\n"
        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(event_gen(), media_type="text/event-stream")


@router.get("/api/repositories/{repository_id}/intelligence/suggestions")
def get_suggestions(repository_id: str, db: Session = Depends(get_db)):
    _get_repo_or_404(db, repository_id)
    return {
        "suggestions": [
            "Explain the overall architecture and entry points of this repository.",
            "How do the main modules interact with each other?",
            "Are there any circular dependencies or tightly coupled modules?",
            "Walk me through the core request or data flow.",
        ]
    }


@router.get("/api/repositories/{repository_id}/conversations")
def list_conversations(repository_id: str, db: Session = Depends(get_db)):
    _get_repo_or_404(db, repository_id)
    convs = (
        db.query(Conversation)
        .filter(Conversation.repository_id == repository_id)
        .order_by(Conversation.updated_at.desc())
        .all()
    )
    return {
        "conversations": [
            {"id": c.id, "title": c.title, "created_at": c.created_at.isoformat()}
            for c in convs
        ]
    }


@router.post("/api/repositories/{repository_id}/conversations", status_code=status.HTTP_201_CREATED)
def create_conversation(
    repository_id: str,
    payload: CreateConversationRequest,
    db: Session = Depends(get_db),
):
    _get_repo_or_404(db, repository_id)
    conv = Conversation(repository_id=repository_id, title=payload.title)
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return {"id": conv.id, "title": conv.title}


@router.get("/api/conversations/{conversation_id}")
def get_conversation(conversation_id: str, db: Session = Depends(get_db)):
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {
        "id": conv.id,
        "repository_id": conv.repository_id,
        "title": conv.title,
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "model_used": m.model_used,
                "citations": [
                    {
                        "file_path": c.file_path,
                        "start_line": c.start_line,
                        "end_line": c.end_line,
                    }
                    for c in m.citations
                ],
                "created_at": m.created_at.isoformat(),
            }
            for m in conv.messages
        ],
    }


@router.delete("/api/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(conversation_id: str, db: Session = Depends(get_db)):
    conv = db.query(Conversation).filter(Conversation.id == conversation_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    db.delete(conv)
    db.commit()
