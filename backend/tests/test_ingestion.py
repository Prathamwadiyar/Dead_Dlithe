import io
import zipfile
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.security.archive_security import ArchiveSecurityError, validate_and_extract_zip
from app.security.repository_validation import (
    RepositoryValidationError,
    validate_and_parse_github_url,
    validate_branch_name,
)
from app.ingestion.scanner import scan_repository
from app.ingestion.framework_detector import detect_frameworks_and_tools


client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_github_url_validation_and_ssrf():
    owner, repo, canonical = validate_and_parse_github_url("https://github.com/tiangolo/fastapi")
    assert owner == "tiangolo"
    assert repo == "fastapi"
    assert canonical == "https://github.com/tiangolo/fastapi"

    with pytest.raises(RepositoryValidationError):
        validate_and_parse_github_url("http://github.com/tiangolo/fastapi")

    with pytest.raises(RepositoryValidationError):
        validate_and_parse_github_url("https://127.0.0.1/tiangolo/fastapi")

    with pytest.raises(RepositoryValidationError):
        validate_branch_name("--exec=evil")


def test_zip_path_traversal_and_malformed_rejection(tmp_path: Path):
    malicious_zip = tmp_path / "evil.zip"
    with zipfile.ZipFile(malicious_zip, "w") as zf:
        zf.writestr("../../etc/passwd", "root:x:0:0:")

    with pytest.raises(ArchiveSecurityError):
        validate_and_extract_zip(malicious_zip, tmp_path / "out")

    corrupt_zip = tmp_path / "corrupt.zip"
    corrupt_zip.write_bytes(b"not a zip file")
    with pytest.raises(ArchiveSecurityError):
        validate_and_extract_zip(corrupt_zip, tmp_path / "out2")


def test_multi_language_scanner_and_framework_detection(tmp_path: Path):
    (tmp_path / ".gitignore").write_text("ignored_dir/\n*.log\n")
    (tmp_path / "ignored_dir").mkdir()
    (tmp_path / "ignored_dir" / "secret.py").write_text("API_KEY='123'")
    (tmp_path / "debug.log").write_text("log line")

    (tmp_path / "app.py").write_text("from fastapi import FastAPI\napp = FastAPI()\n")
    (tmp_path / "requirements.txt").write_text("fastapi==0.115.0\nsqlalchemy==2.0.0\n")
    (tmp_path / "src").mkdir()
    (tmp_path / "src" / "Main.java").write_text("public class Main {}\n")
    (tmp_path / "src" / "engine.cpp").write_text("#include <iostream>\nint main() { return 0; }\n")
    (tmp_path / "src" / "App.tsx").write_text("export function App() { return null; }\n")
    (tmp_path / "package.json").write_text('{"dependencies": {"react": "^19.0.0"}}')
    (tmp_path / "binary.bin").write_bytes(b"\x00\x01\x02\x03\xff\xfe")

    files, _ = scan_repository(tmp_path)
    paths = {f.normalized_path for f in files}

    assert "ignored_dir/secret.py" not in paths
    assert "debug.log" not in paths
    assert "app.py" in paths
    assert "src/Main.java" in paths
    assert "src/engine.cpp" in paths
    assert "src/App.tsx" in paths

    bin_file = next(f for f in files if f.normalized_path == "binary.bin")
    assert bin_file.is_binary is True
    assert bin_file.is_source_code is False

    frameworks, pkg_managers, manifests, entry_points = detect_frameworks_and_tools(tmp_path)
    assert "FastAPI" in frameworks
    assert "React" in frameworks
    assert "pip" in pkg_managers
    assert "npm" in pkg_managers
    assert "app.py" in entry_points


def test_zip_upload_endpoint_end_to_end():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("main.py", "print('hello atlas')\n")
        zf.writestr("README.md", "# Test Repo\n")
    buf.seek(0)

    resp = client.post(
        "/api/uploads/zip",
        files={"file": ("sample-repo.zip", buf, "application/zip")},
    )
    assert resp.status_code == 202
    data = resp.json()
    repo_id = data["repository_id"]

    overview = client.get(f"/api/repositories/{repo_id}/overview")
    assert overview.status_code == 200
    assert overview.json()["repository"]["total_files"] >= 2
