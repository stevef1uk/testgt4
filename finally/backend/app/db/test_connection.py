"""Tests for app.db.connection lazy init / seeding."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from app.db import connection
from app.db.seed import DEFAULT_CASH_BALANCE, DEFAULT_WATCHLIST_TICKERS

EXPECTED_TABLES = {
    "users_profile",
    "watchlist",
    "positions",
    "trades",
    "portfolio_snapshots",
    "chat_messages",
}


def _tables(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()
    return {row[0] for row in rows}


def test_get_connection_returns_usable_connection(tmp_path: Path) -> None:
    conn = connection.get_connection(tmp_path / "fresh.db")
    try:
        assert isinstance(conn, sqlite3.Connection)
        assert conn.execute("SELECT 1").fetchone()[0] == 1
    finally:
        conn.close()


def test_get_connection_creates_missing_parent_directory(tmp_path: Path) -> None:
    target = tmp_path / "nested" / "dir" / "finally.db"
    conn = connection.get_connection(target)
    try:
        assert conn.execute("SELECT 1").fetchone()[0] == 1
    finally:
        conn.close()
    assert target.parent.is_dir()


def test_get_connection_on_existing_db(tmp_path: Path) -> None:
    target = tmp_path / "existing.db"
    first = connection.get_connection(target)
    first.execute("CREATE TABLE IF NOT EXISTS marker (id INTEGER)")
    first.commit()
    first.close()

    second = connection.get_connection(target)
    try:
        assert "marker" in _tables(second)
    finally:
        second.close()


def test_init_db_creates_all_six_tables(tmp_path: Path) -> None:
    target = tmp_path / "init.db"
    connection.init_db(target)
    conn = connection.get_connection(target)
    try:
        assert EXPECTED_TABLES.issubset(_tables(conn))
    finally:
        conn.close()


def test_init_db_seeds_default_profile_and_watchlist(tmp_path: Path) -> None:
    target = tmp_path / "seed.db"
    connection.init_db(target)
    conn = connection.get_connection(target)
    try:
        row = conn.execute(
            "SELECT cash_balance FROM users_profile WHERE id = 'default'"
        ).fetchone()
        assert row is not None
        assert float(row[0]) == pytest.approx(DEFAULT_CASH_BALANCE)

        tickers = [
            r[0]
            for r in conn.execute(
                "SELECT ticker FROM watchlist WHERE user_id = 'default' ORDER BY ticker"
            ).fetchall()
        ]
        assert set(tickers) == set(DEFAULT_WATCHLIST_TICKERS)
        assert len(tickers) == 10
    finally:
        conn.close()


def test_init_db_is_idempotent(tmp_path: Path) -> None:
    target = tmp_path / "idem.db"
    connection.init_db(target)
    connection.init_db(target)
    conn = connection.get_connection(target)
    try:
        profiles = conn.execute("SELECT COUNT(*) FROM users_profile").fetchone()[0]
        watch = conn.execute("SELECT COUNT(*) FROM watchlist").fetchone()[0]
        assert profiles == 1
        assert watch == 10
    finally:
        conn.close()


def test_schema_columns_match_spec(tmp_path: Path) -> None:
    target = tmp_path / "cols.db"
    connection.init_db(target)
    conn = connection.get_connection(target)
    try:
        def cols(table: str) -> set[str]:
            return {r[1] for r in conn.execute(f"PRAGMA table_info({table})").fetchall()}

        for table in ("watchlist", "positions", "trades", "portfolio_snapshots", "chat_messages"):
            assert "user_id" in cols(table)
        assert {"ticker", "quantity", "avg_cost"} <= cols("positions")
        assert {"ticker", "side", "quantity", "price", "executed_at"} <= cols("trades")
        assert {"total_value", "recorded_at"} <= cols("portfolio_snapshots")
    finally:
        conn.close()


def test_trades_side_check_constraint(tmp_path: Path) -> None:
    target = tmp_path / "check.db"
    connection.init_db(target)
    conn = connection.get_connection(target)
    try:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute(
                "INSERT INTO trades (user_id, ticker, side, quantity, price) "
                "VALUES ('default', 'AAPL', 'hold', 1, 10)"
            )
    finally:
        conn.close()


def test_default_db_path_points_into_finally_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The default DB path resolves to finally/db/finally.db."""
    path = connection.default_db_path()
    assert path.name == "finally.db"
    assert path.parent.name == "db"