import io
import zipfile
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_atlas_learn_end_to_end():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("app/main.py", "def start_app():\n    return 'running'\n")
        zf.writestr("app/auth.py", "def verify_token(tok: str):\n    return True\n")
    buf.seek(0)

    up = client.post("/api/uploads/zip", files={"file": ("learn-test.zip", buf, "application/zip")})
    assert up.status_code == 202
    repo_id = up.json()["repository_id"]

    client.post(f"/api/repositories/{repo_id}/analyze")

    # 1. Generate Learning Path & complete module
    path_resp = client.post(
        f"/api/repositories/{repo_id}/learn/paths/generate",
        json={"objective": "Understand backend", "difficulty": "beginner"},
    )
    assert path_resp.status_code == 201
    path_data = path_resp.json()
    assert len(path_data["modules"]) >= 1
    mod_id = path_data["modules"][0]["id"]

    comp_resp = client.post(f"/api/learn/paths/{path_data['id']}/modules/{mod_id}/complete")
    assert comp_resp.status_code == 200
    assert comp_resp.json()["is_completed"] is True

    # 2. Walkthrough
    walk_resp = client.post(
        f"/api/repositories/{repo_id}/learn/walkthrough",
        json={"file_path": "app/main.py", "level": "beginner"},
    )
    assert walk_resp.status_code == 200
    assert "start_app" in walk_resp.json()["code"]

    # 3. Quiz generation & evaluation
    quiz_resp = client.post(
        f"/api/repositories/{repo_id}/learn/quizzes/generate",
        json={"difficulty": "intermediate"},
    )
    assert quiz_resp.status_code == 201
    quiz_data = quiz_resp.json()
    assert len(quiz_data["questions"]) >= 1

    answers = {q["id"]: 0 for q in quiz_data["questions"]}
    att_resp = client.post(f"/api/learn/quizzes/{quiz_data['id']}/attempts", json={"answers": answers})
    assert att_resp.status_code == 200
    assert att_resp.json()["score"] == len(quiz_data["questions"])

    # 4. Progress & Recommendations
    prog = client.get(f"/api/repositories/{repo_id}/learn/progress")
    assert prog.status_code == 200
    assert prog.json()["completed_modules"] >= 1
