from pathlib import Path

from fastapi.testclient import TestClient

from app.main import create_app


def test_health_route() -> None:
    app = create_app()
    client = TestClient(app)
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_root_serves_index_html(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "index.html").write_text("<html><body>fin</body></html>")
    monkeypatch.setenv("FRONTEND_OUT_DIR", str(tmp_path))
    app = create_app()
    client = TestClient(app)
    resp = client.get("/")
    assert resp.status_code == 200
    assert "fin" in resp.text


def test_root_returns_503_when_index_missing(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("FRONTEND_OUT_DIR", str(tmp_path))
    app = create_app()
    client = TestClient(app)
    resp = client.get("/")
    assert resp.status_code == 503


def test_module_level_app_exists() -> None:
    import app.main as main_module

    assert main_module.app is not None