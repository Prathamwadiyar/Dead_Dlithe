import io
import zipfile
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_atlas_map_and_trace_end_to_end():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("src/components/LoginForm.tsx", "export function LoginForm() { return null; }\n")
        zf.writestr("backend/routes/auth.py", "from backend.services.auth_service import login\ndef route(): return login()\n")
        zf.writestr("backend/services/auth_service.py", "def login(): return True\n")
    buf.seek(0)

    up = client.post("/api/uploads/zip", files={"file": ("visual-test.zip", buf, "application/zip")})
    assert up.status_code == 202
    repo_id = up.json()["repository_id"]

    client.post(f"/api/repositories/{repo_id}/analyze")

    # 1. ATLAS Map graph
    map_resp = client.get(f"/api/repositories/{repo_id}/map/graph")
    assert map_resp.status_code == 200
    map_data = map_resp.json()
    assert len(map_data["nodes"]) >= 3
    assert "frontend" in map_data["zones"]

    # 2. Node details
    det_resp = client.get(f"/api/repositories/{repo_id}/map/nodes/backend/services/auth_service.py/details")
    assert det_resp.status_code == 200
    assert det_resp.json()["path"] == "backend/services/auth_service.py"

    # 3. ATLAS Trace investigation
    trace_resp = client.post(
        f"/api/repositories/{repo_id}/trace/investigate",
        json={"query": "Trace login authentication flow"},
    )
    assert trace_resp.status_code == 200
    trace_data = trace_resp.json()
    assert trace_data["inference_mode"] == "static_execution_flow_inference"
    assert len(trace_data["steps"]) >= 1
