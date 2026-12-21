"""Tests for app.portfolio.repository (SQLite CRUD layer)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from app.db.connection import get_connection
from app.portfolio.repository import PortfolioRepository


@pytest.fixture()
def repo(tmp_path: Path) -> PortfolioRepository:
    r = PortfolioRepository(tmp_path / "repo_test.db")
    yield r
    r.close()


def test_fresh_db_has_seeded_cash_and_watchlist(repo: PortfolioRepository) -> None:
    assert repo.get_cash_balance() == pytest.approx(10000.0)
    tickers = {row["ticker"] for row in repo.list_watchlist()}
    assert len(tickers) == 10
    assert "AAPL" in tickers and "NFLX" in tickers
    assert repo.list_positions() == []
    assert repo.list_trades() == []
    assert repo.list_snapshots() == []


def test_cash_balance_round_trip(repo: PortfolioRepository) -> None:
    repo.set_cash_balance(1234.5)
    assert repo.get_cash_balance() == pytest.approx(1234.5)


def test_position_upsert_is_one_row_per_ticker(repo: PortfolioRepository) -> None:
    repo.upsert_position("AAPL", 2.5, 10.0)
    repo.upsert_position("AAPL", 4.5, 15.0)
    positions = repo.list_positions()
    assert len(positions) == 1
    assert positions[0]["ticker"] == "AAPL"
    assert positions[0]["quantity"] == pytest.approx(4.5)
    assert positions[0]["avg_cost"] == pytest.approx(15.0)


def test_fractional_quantities_supported(repo: PortfolioRepository) -> None:
    repo.upsert_position("MSFT", 0.125, 333.33)
    row = repo.get_position("MSFT")
    assert row is not None
    assert row["quantity"] == pytest.approx(0.125)


def test_delete_position_removes_row(repo: PortfolioRepository) -> None:
    repo.upsert_position("TSLA", 1.0, 200.0)
    assert repo.get_position("TSLA") is not None
    repo.delete_position("TSLA")
    assert repo.get_position("TSLA") is None
    assert repo.list_positions() == []


def test_delete_position_missing_is_noop(repo: PortfolioRepository) -> None:
    repo.delete_position("NOPE")  # must not raise
    assert repo.list_positions() == []


def test_trade_inserts_are_append_only(repo: PortfolioRepository) -> None:
    repo.insert_trade("AAPL", "buy", 1.0, 100.0)
    first = repo.list_trades()
    assert len(first) == 1
    first_id = first[0]["id"]

    repo.insert_trade("AAPL", "sell", 0.5, 110.0)
    trades = repo.list_trades()
    assert len(trades) == 2
    # The original row was not mutated.
    original = next(t for t in trades if t["id"] == first_id)
    assert original["side"] == "buy"
    assert original["price"] == pytest.approx(100.0)
    assert trades[0]["executed_at"] <= trades[1]["executed_at"]


def test_snapshots_chronological_order(repo: PortfolioRepository) -> None:
    repo.insert_snapshot(10000.0, recorded_at="2024-01-01T00:00:00.000Z")
    repo.insert_snapshot(10100.0, recorded_at="2024-01-01T00:00:30.000Z")
    repo.insert_snapshot(9999.0, recorded_at="2024-01-01T00:01:00.000Z")
    snaps = repo.list_snapshots()
    assert [s["total_value"] for s in snaps] == [10000.0, 10100.0, 9999.0]
    assert all(s["recorded_at"] for s in snaps)


def test_watchlist_add_and_remove(repo: PortfolioRepository) -> None:
    repo.add_watchlist("PYPL")
    assert "PYPL" in {r["ticker"] for r in repo.list_watchlist()}
    repo.remove_watchlist("PYPL")
    assert "PYPL" not in {r["ticker"] for r in repo.list_watchlist()}


def test_watchlist_add_duplicate_is_idempotent(repo: PortfolioRepository) -> None:
    repo.add_watchlist("AAPL")
    repo.add_watchlist("AAPL")
    tickers = [r["ticker"] for r in repo.list_watchlist()]
    assert tickers.count("AAPL") == 1


def test_chat_messages_insert_and_list(repo: PortfolioRepository) -> None:
    repo.insert_chat_message("user", "hello", None)
    repo.insert_chat_message("assistant", "hi there", '{"actions": []}')
    msgs = repo.list_chat_messages()
    assert [m["role"] for m in msgs] == ["user", "assistant"]
    assert msgs[0]["content"] == "hello"
    assert msgs[0]["actions"] is None
    assert msgs[1]["actions"] == '{"actions": []}'


def test_repository_persists_across_instances(tmp_path: Path) -> None:
    db = tmp_path / "persist.db"
    r1 = PortfolioRepository(db)
    r1.upsert_position("NVDA", 3.0, 50.0)
    r1.set_cash_balance(850.0)
    r1.close()

    r2 = PortfolioRepository(db)
    try:
        assert r2.get_cash_balance() == pytest.approx(850.0)
        pos = r2.get_position("NVDA")
        assert pos is not None and pos["quantity"] == pytest.approx(3.0)
    finally:
        r2.close()


def test_no_inline_sql_outside_db_and_repository() -> None:
    """Guard: portfolio modules must not embed SQL statements."""
    source_root = Path(__file__).resolve().parent
    allowed = {"repository.py", "__init__.py"}
    offenders = []
    for path in source_root.glob("*.py"):
        if path.name in allowed or path.name.startswith("test_"):
            continue
        text = path.read_text(encoding="utf-8")
        for keyword in ("SELECT ", "INSERT INTO", "UPDATE "):
            if keyword in text.upper():
                offenders.append((path.name, keyword))
    assert offenders == []


def test_invalid_side_rejected_by_schema(repo: PortfolioRepository) -> None:
    with pytest.raises(sqlite3.IntegrityError):
        repo.insert_trade("AAPL", "short", 1.0, 10.0)