import io
import zipfile
from pathlib import Path
from fastapi.testclient import TestClient

from app.main import app
from app.analysis.tree_sitter_engine import parse_source_file
from app.analysis.graph_builder import build_repository_graph_metrics
from app.models.code_relationship import CodeRelationship

client = TestClient(app)


def test_tree_sitter_python_typescript_java_cpp(tmp_path: Path):
    py_file = tmp_path / "service.py"
    py_file.write_text(
        "class AuthService:\n"
        "    def login(self, user: str) -> bool:\n"
        "        return verify_user(user)\n\n"
        "def verify_user(u: str) -> bool:\n"
        "    return True\n"
    )
    py_res = parse_source_file(py_file, "service.py", "Python")
    assert py_res.status == "parsed"
    names = {s.name for s in py_res.symbols}
    assert {"AuthService", "login", "verify_user"}.issubset(names)
    login_sym = next(s for s in py_res.symbols if s.name == "login")
    assert "verify_user" in login_sym.calls

    ts_file = tmp_path / "App.tsx"
    ts_file.write_text(
        "import { useState } from 'react';\n"
        "export interface User { id: string; }\n"
        "export function LoginForm() { return <form />; }\n"
    )
    ts_res = parse_source_file(ts_file, "App.tsx", "TypeScript")
    assert ts_res.status == "parsed"
    ts_names = {s.name for s in ts_res.symbols}
    assert "User" in ts_names
    assert "LoginForm" in ts_names

    java_file = tmp_path / "Main.java"
    java_file.write_text("public class Main { public static void main(String[] args) {} }\n")
    java_res = parse_source_file(java_file, "Main.java", "Java")
    assert java_res.status == "parsed"
    assert any(s.name == "Main" for s in java_res.symbols)

    cpp_file = tmp_path / "calc.cpp"
    cpp_file.write_text("int add(int a, int b) { return a + b; }\n")
    cpp_res = parse_source_file(cpp_file, "calc.cpp", "C++")
    assert cpp_res.status == "parsed"
    assert any(s.name == "add" for s in cpp_res.symbols)


def test_syntax_error_and_unsupported_language(tmp_path: Path):
    bad_py = tmp_path / "broken.py"
    bad_py.write_text("def broken(:\n    pass\n")
    res = parse_source_file(bad_py, "broken.py", "Python")
    assert res.status == "partial_error"
    assert res.has_syntax_error is True

    unknown = tmp_path / "notes.xyz"
    unknown.write_text("hello")
    res_u = parse_source_file(unknown, "notes.xyz", None)
    assert res_u.status == "unsupported"


def test_networkx_circular_dependency_detection():
    rels = [
        CodeRelationship(
            repository_id="r1",
            source_entity="a.py",
            source_type="file",
            target_entity="b.py",
            target_type="file",
            relationship_type="imports",
            evidence_file="a.py",
            resolution_status="resolved",
        ),
        CodeRelationship(
            repository_id="r1",
            source_entity="b.py",
            source_type="file",
            target_entity="a.py",
            target_type="file",
            relationship_type="imports",
            evidence_file="b.py",
            resolution_status="resolved",
        ),
    ]
    metrics, cycles = build_repository_graph_metrics(["a.py", "b.py"], rels)
    assert metrics["circular_dependencies_count"] >= 1
    assert len(cycles) >= 1


def test_end_to_end_analysis_endpoints():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("app/main.py", "from app.service import run_task\ndef handler():\n    return run_task()\n")
        zf.writestr("app/service.py", "def run_task():\n    return {'ok': True}\n")
    buf.seek(0)

    up = client.post("/api/uploads/zip", files={"file": ("intel-test.zip", buf, "application/zip")})
    assert up.status_code == 202
    repo_id = up.json()["repository_id"]

    an = client.post(f"/api/repositories/{repo_id}/analyze")
    assert an.status_code == 202

    summary = client.get(f"/api/repositories/{repo_id}/analysis/summary")
    assert summary.status_code == 200
    assert summary.json()["functions_count"] >= 2

    syms = client.get(f"/api/repositories/{repo_id}/symbols")
    assert syms.status_code == 200
    assert syms.json()["total"] >= 2

    cg = client.get(f"/api/repositories/{repo_id}/call-graph")
    assert cg.status_code == 200
    assert cg.json()["label"] == "statically_inferred_call_graph"
