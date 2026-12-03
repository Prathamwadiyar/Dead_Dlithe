import io
import zipfile
from fastapi.testclient import TestClient

from app.main import app
from app.ai.model_router import select_model
from app.retrieval.vector_search import build_faiss_index, search_faiss_index, delete_faiss_index

client = TestClient(app)


def test_model_routing_lightning_vs_ultra():
    m1, r1 = select_model("What does login() do?")
    assert "lightning" in m1
    assert r1 == "auto_lightning_fast"

    m2, r2 = select_model("Explain the end-to-end authentication architecture across frontend and database")
    assert "ultra" in m2
    assert r2 == "auto_ultra_complex_reasoning"


def test_faiss_vector_index_roundtrip():
    repo_id = "test-faiss-repo"
    vecs = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]
    count = build_faiss_index(repo_id, vecs)
    assert count == 2

    hits = search_faiss_index(repo_id, [0.9, 0.1, 0.0], top_k=1)
    assert len(hits) == 1
    assert hits[0][0] == 0
    delete_faiss_index(repo_id)


def test_end_to_end_intelligence_and_conversations():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("auth/routes.py", "def login_route(user):\n    return authenticate(user)\n")
        zf.writestr("auth/service.py", "def authenticate(user):\n    return True\n")
    buf.seek(0)

    up = client.post("/api/uploads/zip", files={"file": ("rag-test.zip", buf, "application/zip")})
    assert up.status_code == 202
    repo_id = up.json()["repository_id"]

    client.post(f"/api/repositories/{repo_id}/analyze")

    ask_resp = client.post(
        f"/api/repositories/{repo_id}/intelligence/ask",
        json={"query": "How does login_route work?", "mode": "auto"},
    )
    assert ask_resp.status_code == 200
    data = ask_resp.json()
    assert data["conversation_id"]
    assert len(data["retrieved_chunks"]) >= 1

    conv_resp = client.get(f"/api/repositories/{repo_id}/conversations")
    assert conv_resp.status_code == 200
    assert len(conv_resp.json()["conversations"]) >= 1

    emb_resp = client.get(f"/api/repositories/{repo_id}/embeddings/status")
    assert emb_resp.status_code == 200
    assert emb_resp.json()["chunks_count"] >= 2
