"""Unit tests for the FinAlly SQLite schema and default seed.

Per SPEC `database-and-portfolio.md` §1–§3 and architecture.md: these tests
read `app/db/schema.sql` directly through the standard `sqlite3` module and
must not import `app.db.connection` (delivered later by the
database-portfolio-engine phase).
"""

from __future__ import annotations

import sqlite3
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