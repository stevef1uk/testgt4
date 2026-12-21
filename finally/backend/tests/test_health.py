from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import create_app

FINALLY_ROOT = Path(__file__).resolve().parents[2]
BACKEND_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_ROOT = FINALLY_ROOT / "frontend"


def _route_paths(app: FastAPI) -> list[str]:
    return [getattr(route, "path", "") for route in app.routes]


# R1: route wiring via the APIRouter in app/api/__init__.py
def test_create_app_is_fastapi_and_registers_health_router() -> None:
    app = create_app()
    assert isinstance(app, FastAPI)
    assert "/api/health" in _route_paths(app)

    # The router module must define the route (not inline in main.py).
    import app.api as api_module

    api_paths = [getattr(route, "path", "") for route in api_module.router.routes]
    assert "/api/health" in api_paths


def test_health_returns_ok() -> None:
    client = TestClient(create_app())
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


# R2: root route serves index.html or returns 503 diagnostic
def test_root_serves_index_html(tmp_path: Path, monkeypatch) -> None:
    fixture = "<html><body>fin-ally-fixture-content</body></html>"
    (tmp_path / "index.html").write_text(fixture, encoding="utf-8")
    monkeypatch.setenv("FRONTEND_OUT_DIR", str(tmp_path))
    client = TestClient(create_app())
    resp = client.get("/")
    assert resp.status_code == 200
    assert "fin-ally-fixture-content" in resp.text
    lowered = resp.text.lower()
    assert "coming soon" not in lowered
    assert "placeholder" not in lowered


def test_root_returns_503_when_index_missing(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setenv("FRONTEND_OUT_DIR", str(tmp_path))
    client = TestClient(create_app())
    resp = client.get("/")
    assert resp.status_code == 503
    assert resp.text.strip()  # non-empty diagnostic
    lowered = resp.text.lower()
    assert "coming soon" not in lowered


# R3: frontend static-export contract
def test_next_config_declares_static_export() -> None:
    next_config = FRONTEND_ROOT / "next.config.js"
    content = next_config.read_text(encoding="utf-8")
    assert ("output: 'export'" in content) or ('output: "export"' in content)


def test_page_tsx_contract() -> None:
    page = FRONTEND_ROOT / "app" / "page.tsx"
    content = page.read_text(encoding="utf-8")
    assert "FinAlly" in content
    assert "10,000" in content
    # connection-status marker
    assert "connecting" in content.lower() or "connection" in content.lower()
    lowered = content.lower()
    assert "coming soon" not in lowered
    assert "lorem" not in lowered
    assert "placeholder" not in lowered


def test_layout_tsx_metadata_title() -> None:
    layout = FRONTEND_ROOT / "app" / "layout.tsx"
    content = layout.read_text(encoding="utf-8")
    assert "FinAlly" in content
    assert "title" in content


# R4: no-auth / no-CORS
def test_health_requires_no_credentials() -> None:
    client = TestClient(create_app())
    resp = client.get("/api/health")
    assert resp.status_code == 200


def test_root_requires_no_credentials(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "index.html").write_text("<html><body>fin</body></html>")
    monkeypatch.setenv("FRONTEND_OUT_DIR", str(tmp_path))
    client = TestClient(create_app())
    resp = client.get("/")
    assert resp.status_code in (200, 503)
    assert resp.status_code not in (401, 403)


def test_no_cors_headers_or_middleware(tmp_path: Path, monkeypatch) -> None:
    (tmp_path / "index.html").write_text("<html><body>fin</body></html>")
    monkeypatch.setenv("FRONTEND_OUT_DIR", str(tmp_path))
    app = create_app()
    client = TestClient(app)

    for path in ("/api/health", "/"):
        resp = client.get(path, headers={"Origin": "http://evil.example"})
        assert "access-control-allow-origin" not in {
            k.lower() for k in resp.headers.keys()
        }

    # user_middleware must not register any CORS middleware.
    for mw in app.user_middleware:
        cls_name = getattr(getattr(mw, "cls", mw), "__name__", str(mw))
        assert "cors" not in str(mw).lower()
        assert "cors" not in cls_name.lower()


# R5: module-level app instance
def test_module_level_app_exists() -> None:
    import app.main as main_module

    assert hasattr(main_module, "app")
    assert isinstance(main_module.app, FastAPI)
    client = TestClient(main_module.app)
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_health_route_registered_exactly_once() -> None:
    import app.main as main_module

    for app in (main_module.app, create_app()):
        paths = _route_paths(app)
        assert paths.count("/api/health") == 1


# R6: lazy imports and no required env vars at import time
def test_import_main_is_lazy() -> None:
    code = (
        "import sys\n"
        "import app.main\n"
        "bad = [m for m in ("
        "'app.db', 'app.db.connection', 'app.market', "
        "'app.market.stream', 'app.portfolio', 'app.llm'"
        ") if m in sys.modules]\n"
        "assert not bad, bad\n"
    )
    env = os.environ.copy()
    for var in ("MASSIVE_API_KEY", "OPENROUTER_API_KEY", "LLM_MOCK"):
        env.pop(var, None)
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(BACKEND_ROOT),
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_import_main_without_optional_env_vars() -> None:
    code = (
        "import os\n"
        "for v in ('MASSIVE_API_KEY','OPENROUTER_API_KEY','LLM_MOCK'):\n"
        "    os.environ.pop(v, None)\n"
        "from app.main import create_app\n"
        "from fastapi import FastAPI\n"
        "a = create_app()\n"
        "assert isinstance(a, FastAPI)\n"
    )
    env = os.environ.copy()
    for var in ("MASSIVE_API_KEY", "OPENROUTER_API_KEY", "LLM_MOCK"):
        env.pop(var, None)
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(BACKEND_ROOT),
        env=env,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr