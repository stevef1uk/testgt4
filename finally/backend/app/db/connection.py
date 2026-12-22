"""SQLite connection helper and lazy initialisation for FinAlly.

Specced in `docs/specs/database-and-portfolio.md` §1–§3:

- ``finally/db/finally.db`` is the default database location.
- On first use the schema from ``app/db/schema.sql`` is applied and the default
  seed data (profile ``default`` with ``10000.0`` cash, ten watchlist tickers)
  is written via ``app/db/seed.py``.
- No manual migration step is required and the whole operation is idempotent.

This module owns connection/initialisation helpers only — no business or trade
rules live here.
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

from app.db.seed import seed_default_data

SCHEMA_PATH = Path(__file__).with_name("schema.sql")

#: Tables that must exist for the database to be considered initialised.
REQUIRED_TABLES: tuple[str, ...] = (
    "users_profile",
    "watchlist",
    "positions",
    "trades",
    "portfolio_snapshots",
    "chat_messages",
)


def default_db_path() -> Path:
    """Return the default database path ``finally/db/finally.db``.

    Resolved relative to the repository root (``finally/``) so the layout
    matches SPEC regardless of the current working directory.
    """
    env_value = os.environ.get("DATABASE_PATH")
    if env_value:
        return Path(env_value).expanduser()

    backend_dir = Path(__file__).resolve().parents[2]  # finally/backend
    finally_dir = backend_dir.parent  # finally
    return finally_dir / "db" / "finally.db"


def get_connection(path: str | Path) -> sqlite3.Connection:
    """Open (and if needed create) a SQLite connection for ``path``.

    Missing parent directories are created on demand and foreign-key
    enforcement is enabled on the returned connection.
    """
    db_path = Path(path)
    if db_path.parent and not db_path.parent.exists():
        db_path.parent.mkdir(parents=True, exist_ok=True)

    # FastAPI runs sync route handlers in a threadpool, so the connection must
    # be usable across threads (single-process app, serialized access).
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _existing_tables(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    return {row[0] for row in rows}


def init_db(path: str | Path) -> None:
    """Apply the schema and default seed data to the database at ``path``.

    Idempotent: safe to call on every startup. Creates the database file,
    parent directories, all six tables and the default seed rows when missing.
    """
    conn = get_connection(path)
    try:
        schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
        conn.executescript(schema_sql)

        tables = _existing_tables(conn)
        if not set(REQUIRED_TABLES).issubset(tables):
            missing = ", ".join(sorted(set(REQUIRED_TABLES) - tables))
            raise RuntimeError(f"Database schema incomplete; missing tables: {missing}")

        seed_default_data(conn)
    finally:
        conn.close()