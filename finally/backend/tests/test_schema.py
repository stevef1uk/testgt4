"""Unit tests for the FinAlly SQLite schema and default seed.

Per SPEC `database-and-portfolio.md` §1–§3 and architecture.md: these tests
read `app/db/schema.sql` directly through the standard `sqlite3` module and
must not import `app.db.connection` (delivered later by the
database-portfolio-engine phase).

The second half of this module covers the remaining Project Foundation
Support artifacts (`Dockerfile`, `docker-compose.yml`, `.env.example`,
the macOS start/stop scripts, `next-env.d.ts`, `next.config.js`) via
source-inspection assertions.
"""

from __future__ import annotations

import os
import re
import shutil
import sqlite3
import subprocess
from pathlib import Path

from app.db import seed as seed_module

BACKEND_ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = BACKEND_ROOT / "app" / "db" / "schema.sql"

EXPECTED_TABLES = {
    "users_profile",
    "watchlist",
    "positions",
    "trades",
    "portfolio_snapshots",
    "chat_messages",
}

EXPECTED_WATCHLIST = {
    "AAPL",
    "GOOGL",
    "MSFT",
    "AMZN",
    "TSLA",
    "NVDA",
    "META",
    "JPM",
    "V",
    "NFLX",
}


def _connect_initialised() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    return conn


def _table_names(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table'"
    ).fetchall()
    return {row[0] for row in rows}


def _columns(conn: sqlite3.Connection, table: str) -> dict[str, dict]:
    rows = conn.execute(f"PRAGMA table_info({table})").fetchall()
    # cid, name, type, notnull, dflt_value, pk
    return {
        row[1]: {
            "type": row[2],
            "notnull": row[3],
            "default": row[4],
            "pk": row[5],
        }
        for row in rows
    }


# SPEC §2 — schema creates all six tables.
def test_schema_creates_all_six_tables() -> None:
    conn = _connect_initialised()
    try:
        assert EXPECTED_TABLES.issubset(_table_names(conn))
    finally:
        conn.close()


# SPEC §2 — schema is idempotent (safe on every startup).
def test_schema_is_idempotent() -> None:
    conn = _connect_initialised()
    try:
        # Running the DDL a second time must not raise or alter the schema.
        conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        assert EXPECTED_TABLES.issubset(_table_names(conn))
    finally:
        conn.close()


# SPEC §2 — users_profile defaults.
def test_users_profile_column_defaults() -> None:
    conn = _connect_initialised()
    try:
        cols = _columns(conn, "users_profile")
        assert cols["id"]["default"] in ("'default'", "default")
        assert float(cols["cash_balance"]["default"]) == 10000.0
    finally:
        conn.close()


# SPEC §2 — every per-user table carries a user_id column defaulting to
# 'default'; users_profile itself uses `id` as the user identifier.
def test_every_table_has_user_id_defaulting_to_default() -> None:
    conn = _connect_initialised()
    try:
        for table in EXPECTED_TABLES:
            cols = _columns(conn, table)
            if table == "users_profile":
                assert "id" in cols
                assert cols["id"]["default"] in ("'default'", "default")
                continue
            assert "user_id" in cols, f"{table} missing user_id column"
            assert cols["user_id"]["default"] in ("'default'", "default"), (
                f"{table}.user_id default must be 'default'"
            )
    finally:
        conn.close()


# SPEC §2 — watchlist and positions enforce UNIQUE(user_id, ticker).
def test_unique_constraint_on_watchlist() -> None:
    conn = _connect_initialised()
    try:
        conn.execute(
            "INSERT INTO users_profile (id) VALUES ('u1')"
        )
        conn.execute(
            "INSERT INTO watchlist (user_id, ticker) VALUES ('u1', 'AAPL')"
        )
        # Duplicate (user_id, ticker) is rejected.
        rejected = False
        try:
            conn.execute(
                "INSERT INTO watchlist (user_id, ticker) VALUES ('u1', 'AAPL')"
            )
        except sqlite3.IntegrityError:
            rejected = True
        assert rejected, "duplicate (user_id, ticker) must be rejected"

        # Same ticker for a different user_id is allowed.
        conn.execute(
            "INSERT INTO users_profile (id) VALUES ('u2')"
        )
        conn.execute(
            "INSERT INTO watchlist (user_id, ticker) VALUES ('u2', 'AAPL')"
        )
        count = conn.execute(
            "SELECT COUNT(*) FROM watchlist WHERE ticker = 'AAPL'"
        ).fetchone()[0]
        assert count == 2
    finally:
        conn.close()


def test_unique_constraint_on_positions() -> None:
    conn = _connect_initialised()
    try:
        conn.execute("INSERT INTO users_profile (id) VALUES ('u1')")
        conn.execute(
            "INSERT INTO positions (user_id, ticker) "
            "VALUES ('u1', 'MSFT')"
        )
        rejected = False
        try:
            conn.execute(
                "INSERT INTO positions (user_id, ticker) "
                "VALUES ('u1', 'MSFT')"
            )
        except sqlite3.IntegrityError:
            rejected = True
        assert rejected, "duplicate positions (user_id, ticker) must be rejected"
    finally:
        conn.close()


# SPEC §2 — trades.side and chat_messages.role/content/actions columns exist.
def test_trades_and_chat_columns() -> None:
    conn = _connect_initialised()
    try:
        trade_cols = _columns(conn, "trades")
        for col in ("user_id", "ticker", "side", "quantity", "price", "executed_at"):
            assert col in trade_cols, f"trades missing {col}"

        chat_cols = _columns(conn, "chat_messages")
        for col in ("user_id", "role", "content", "actions", "created_at"):
            assert col in chat_cols, f"chat_messages missing {col}"
    finally:
        conn.close()


# SPEC §3 — default seed data.
def test_default_seed_populates_profile_and_watchlist() -> None:
    conn = _connect_initialised()
    try:
        seed_module.seed_default_data(conn)

        profiles = conn.execute(
            "SELECT id, cash_balance FROM users_profile"
        ).fetchall()
        assert len(profiles) == 1
        assert profiles[0][0] == "default"
        assert profiles[0][1] == 10000.0

        tickers = {
            row[0]
            for row in conn.execute(
                "SELECT ticker FROM watchlist WHERE user_id = 'default'"
            ).fetchall()
        }
        assert tickers == EXPECTED_WATCHLIST
        assert len(tickers) == 10
    finally:
        conn.close()


# SPEC §1 — lazy seed is idempotent on re-run.
def test_default_seed_is_idempotent() -> None:
    conn = _connect_initialised()
    try:
        seed_module.seed_default_data(conn)
        seed_module.seed_default_data(conn)

        profile_count = conn.execute(
            "SELECT COUNT(*) FROM users_profile WHERE id = 'default'"
        ).fetchone()[0]
        watchlist_count = conn.execute(
            "SELECT COUNT(*) FROM watchlist WHERE user_id = 'default'"
        ).fetchone()[0]
        balance = conn.execute(
            "SELECT cash_balance FROM users_profile WHERE id = 'default'"
        ).fetchone()[0]

        assert profile_count == 1
        assert watchlist_count == 10
        assert balance == 10000.0
    finally:
        conn.close()


# ---------------------------------------------------------------------------
# Project Foundation Support — packaging artifacts (source inspection)
# ---------------------------------------------------------------------------

FINALLY_ROOT = Path(__file__).resolve().parents[2]
DOCKERFILE_PATH = FINALLY_ROOT / "Dockerfile"
COMPOSE_PATH = FINALLY_ROOT / "docker-compose.yml"
ENV_EXAMPLE_PATH = FINALLY_ROOT / ".env.example"
START_SCRIPT_PATH = FINALLY_ROOT / "scripts" / "start_mac.sh"
STOP_SCRIPT_PATH = FINALLY_ROOT / "scripts" / "stop_mac.sh"
FRONTEND_ROOT = FINALLY_ROOT / "frontend"
NEXT_ENV_PATH = FRONTEND_ROOT / "next-env.d.ts"
NEXT_CONFIG_PATH = FRONTEND_ROOT / "next.config.js"

# The Dockerfile is only allowed to COPY these inputs (no later-phase component
# paths are named as COPY sources).
ALLOWED_COPY_SOURCES = {
    "finally/frontend/",
    "finally/backend/pyproject.toml",
    "finally/backend/uv.lock",
    "finally/backend/app",
    "/build/finally/frontend/out",
}


def _docker_instructions() -> list[str]:
    instructions = []
    for raw in DOCKERFILE_PATH.read_text(encoding="utf-8").splitlines():
        stripped = raw.strip()
        if stripped and not stripped.startswith("#"):
            instructions.append(stripped)
    return instructions


def test_dockerfile_two_stages_with_expected_bases() -> None:
    froms = [
        line
        for line in _docker_instructions()
        if line.upper().startswith("FROM ")
    ]
    assert len(froms) == 2, f"expected exactly two FROM stages, got {froms}"
    assert "node:20-slim" in froms[0]
    assert "frontend-builder" in froms[0]
    assert "python:3.12-slim" in froms[1]


def test_dockerfile_ordered_instruction_sequence() -> None:
    instructions = _docker_instructions()
    joined = "\n".join(instructions)

    stage1_from = joined.find("FROM node:20-slim")
    stage1_copy = joined.find("COPY finally/frontend/ ./")
    stage1_run = joined.find("npm install --ignore-scripts && npm run build")
    stage2_from = joined.find("FROM python:3.12-slim")
    export_copy = joined.find(
        "COPY --from=frontend-builder /build/finally/frontend/out "
        "/app/frontend/out"
    )

    for label, pos in (
        ("stage1 FROM", stage1_from),
        ("stage1 COPY frontend", stage1_copy),
        ("stage1 npm build", stage1_run),
        ("stage2 FROM", stage2_from),
        ("export COPY", export_copy),
    ):
        assert pos != -1, f"Dockerfile missing {label}"

    assert stage1_from < stage1_copy < stage1_run < stage2_from < export_copy
    assert "EXPOSE 8010" in instructions
    assert any("uv sync --no-dev" in line for line in instructions)
    assert any(
        line.startswith("ENTRYPOINT ") and "app.main:app" in line
        for line in instructions
    )


def test_dockerfile_has_no_cmd_and_no_db_mkdir() -> None:
    instructions = _docker_instructions()
    for line in instructions:
        assert not line.upper().startswith("CMD "), line
        assert line.upper() != "CMD", line
    text = DOCKERFILE_PATH.read_text(encoding="utf-8")
    assert "mkdir -p /app/db" not in text
    # Port 8010 is bound either in exec form ("--port", "8010") or shell form.
    assert re.search(r"--port[\"',\s]+8010", text), text


def test_dockerfile_copy_inputs_reference_no_later_phase_paths() -> None:
    copy_lines = [
        line
        for line in _docker_instructions()
        if line.upper().startswith("COPY ")
    ]
    assert copy_lines, "Dockerfile must contain COPY instructions"

    sources: set[str] = set()
    for line in copy_lines:
        args = line.split()[1:]
        if args[0].startswith("--from="):
            args = args[1:]
        # last token is the destination; everything before it is a source
        for src in args[:-1]:
            sources.add(src)
        assert "components/" not in line, line

    assert sources == ALLOWED_COPY_SOURCES, sorted(sources)


def _compose_text() -> str:
    return COMPOSE_PATH.read_text(encoding="utf-8")


def _compose_top_level_keys() -> list[str]:
    keys = []
    for raw in _compose_text().splitlines():
        if not raw or raw[0].isspace() or raw.lstrip().startswith("#"):
            continue
        if raw.strip().endswith(":"):
            keys.append(raw.strip()[:-1])
    return keys


def _compose_service_names() -> list[str]:
    names = []
    in_services = False
    for raw in _compose_text().splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if not raw[0].isspace():
            in_services = stripped == "services:"
            continue
        if (
            in_services
            and raw.startswith("  ")
            and not raw.startswith("   ")
            and stripped.endswith(":")
        ):
            names.append(stripped[:-1])
    return names


def test_compose_builds_dockerfile_with_app_port_and_volume() -> None:
    text = _compose_text()
    assert "dockerfile: finally/Dockerfile" in text
    # Build context is the repo root (parent of `finally/`).
    assert "context: .." in text
    assert "8010:8010" in text
    assert "finally-data:/app/db" in text
    assert "env_file" in text
    assert ".env" in text
    assert "services" in _compose_top_level_keys()
    assert "volumes" in _compose_top_level_keys()
    assert re.search(r"^  finally-data:\s*$", text, re.MULTILINE)
    assert _compose_service_names() == ["finally"]


def test_compose_has_no_test_service_or_command_override() -> None:
    text = _compose_text()
    lowered = text.lower()
    assert "playwright" not in lowered
    for raw in text.splitlines():
        stripped = raw.strip()
        assert not stripped.startswith("command:"), stripped
    assert _compose_service_names() == ["finally"]


def _parse_env_example() -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in ENV_EXAMPLE_PATH.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        assert "=" in line, f"malformed .env.example line: {raw!r}"
        key, value = line.split("=", 1)
        key = key.strip()
        assert key not in values, f"duplicate .env.example key: {key}"
        values[key] = value.strip()
    return values


def test_env_example_has_exact_expected_keys() -> None:
    assert set(_parse_env_example()) == {
        "OPENROUTER_API_KEY",
        "LLM_MOCK",
        "MASSIVE_API_KEY",
    }


def test_env_example_values_are_safe_placeholders() -> None:
    env = _parse_env_example()
    # Not a real secret: placeholder text (or empty) only.
    assert env["OPENROUTER_API_KEY"]
    lowered = env["OPENROUTER_API_KEY"].lower()
    assert any(
        marker in lowered
        for marker in ("your", "placeholder", "replace", "key-here")
    ), env["OPENROUTER_API_KEY"]
    # Empty by default so the mock market-data path is used.
    assert env["MASSIVE_API_KEY"] == ""
    assert env["LLM_MOCK"].lower() in {"true", "false"}


def _require_script(path: Path) -> str:
    assert path.is_file(), f"missing script {path}"
    text = path.read_text(encoding="utf-8")
    assert text.startswith("#!/usr/bin/env bash")
    assert path.stat().st_mode & 0o111, f"{path.name} must be executable"
    return text


def _assert_bash_syntax_ok(path: Path) -> None:
    bash = shutil.which("bash")
    assert bash is not None, "bash is required to validate shell scripts"
    result = subprocess.run(
        [bash, "-n", str(path)], capture_output=True, text=True
    )
    assert result.returncode == 0, f"bash -n failed for {path.name}: {result.stderr}"


def test_start_script_is_valid_executable_bash() -> None:
    text = _require_script(START_SCRIPT_PATH)
    _assert_bash_syntax_ok(START_SCRIPT_PATH)
    assert "set -euo pipefail" in text
    assert "docker run" in text
    assert "finally-data:/app/db" in text
    assert "8010:8010" in text
    assert "--env-file .env" in text
    # Static export build fallback when the frontend has not been built yet.
    assert 'if [[ ! -f "frontend/out/index.html" ]]' in text
    assert "npm run build" in text
    # Image-build guard.
    assert "docker image inspect finally" in text
    # Caller-exported env preserved and forwarded as -e overrides.
    for var in ("OPENROUTER_API_KEY", "MASSIVE_API_KEY", "LLM_MOCK"):
        assert f"${{{var}:-}}" in text, var
        assert f'-e "{var}=' in text, var
    assert "http://localhost:8010" in text


def test_stop_script_is_valid_executable_bash() -> None:
    text = _require_script(STOP_SCRIPT_PATH)
    _assert_bash_syntax_ok(STOP_SCRIPT_PATH)
    assert "docker stop finally" in text
    assert "docker rm finally" in text
    assert "|| true" in text
    # Never destroys persisted portfolio data.
    assert "docker volume rm" not in text
    assert "--volumes" not in text
    assert "finally-data" not in text


def test_stop_script_is_idempotent_and_leaves_data_volume(tmp_path: Path) -> None:
    stub_bin = tmp_path / "bin"
    stub_bin.mkdir()
    docker_log = tmp_path / "docker.log"

    docker_stub = stub_bin / "docker"
    docker_stub.write_text(
        "#!/usr/bin/env bash\n"
        f'echo "$@" >> "{docker_log}"\n'
        "exit 0\n",
        encoding="utf-8",
    )
    docker_stub.chmod(0o755)

    lsof_stub = stub_bin / "lsof"
    lsof_stub.write_text("#!/usr/bin/env bash\nexit 1\n", encoding="utf-8")
    lsof_stub.chmod(0o755)

    bash = shutil.which("bash")
    assert bash is not None

    env = dict(os.environ)
    env["PATH"] = f"{stub_bin}{os.pathsep}{env.get('PATH', '')}"

    # Running twice models "nothing left to stop" — both runs exit 0.
    for _ in range(2):
        result = subprocess.run(
            [bash, str(STOP_SCRIPT_PATH)],
            capture_output=True,
            text=True,
            env=env,
            cwd=str(FINALLY_ROOT),
        )
        assert result.returncode == 0, result.stderr

    invoked = docker_log.read_text(encoding="utf-8")
    assert "stop finally" in invoked
    assert "rm finally" in invoked
    assert "volume" not in invoked


def test_next_env_dts_has_standard_references_only() -> None:
    text = NEXT_ENV_PATH.read_text(encoding="utf-8")
    assert '/// <reference types="next" />' in text
    assert '/// <reference types="next/image-types/global" />' in text

    code_lines = []
    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped:
            continue
        if stripped.startswith("//") and not stripped.startswith("/// <reference"):
            continue
        code_lines.append(stripped)

    assert code_lines == [
        '/// <reference types="next" />',
        '/// <reference types="next/image-types/global" />',
    ]
    for forbidden in ("export ", "function ", "const ", "fetch(", "declare "):
        assert forbidden not in text, forbidden


def test_next_config_enables_static_export() -> None:
    text = NEXT_CONFIG_PATH.read_text(encoding="utf-8")
    assert re.search(r"output\s*:\s*['\"]export['\"]", text)