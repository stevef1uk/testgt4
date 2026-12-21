"""Tests for the portfolio data layer, trade engine and snapshot recorder.

Covers ``docs/specs/database-and-portfolio.md`` §1–§4 and plan.md acceptance
for ``app/portfolio/repository.py``, ``app/portfolio/engine.py`` and
``app/portfolio/snapshots.py``.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from app.db.connection import default_db_path
from app.market.cache import PriceCache
from app.portfolio.engine import execute_trade
from app.portfolio.repository import PortfolioRepository
from app.portfolio.snapshots import compute_total_value, record_snapshot


# ----------------------------------------------------------------------
# fixtures
# ----------------------------------------------------------------------
@pytest.fixture()
def repo(tmp_path: Path) -> PortfolioRepository:
    r = PortfolioRepository(tmp_path / "portfolio-test.db")
    try:
        yield r
    finally:
        r.close()


@pytest.fixture()
def cache() -> PriceCache:
    c = PriceCache()
    c.update("AAPL", 100.0)
    c.update("MSFT", 200.0)
    return c


# ----------------------------------------------------------------------
# database initialisation / repository
# ----------------------------------------------------------------------
def test_default_db_path_points_at_finally_db() -> None:
    path = default_db_path()
    assert path.name == "finally.db"
    assert path.parent.name == "db"
    assert path.parent.parent.name == "finally"


def test_fresh_db_seeds_default_profile_and_watchlist(
    repo: PortfolioRepository,
) -> None:
    assert repo.get_cash_balance() == pytest.approx(10000.0)
    watch = {row["ticker"] for row in repo.list_watchlist()}
    assert len(watch) == 10
    assert "AAPL" in watch
    assert repo.list_positions() == []
    assert repo.list_trades() == []


def test_init_db_is_idempotent(tmp_path: Path) -> None:
    db = tmp_path / "idem.db"
    first = PortfolioRepository(db)
    first.set_cash_balance(500.0)
    first.close()

    second = PortfolioRepository(db)
    try:
        # Re-initialising must not reset existing state.
        assert second.get_cash_balance() == pytest.approx(500.0)
    finally:
        second.close()


def test_connection_is_usable_across_threads(repo: PortfolioRepository) -> None:
    import threading

    errors: list[BaseException] = []

    def _worker() -> None:
        try:
            repo.get_cash_balance()
        except BaseException as exc:  # pragma: no cover - failure path
            errors.append(exc)

    t = threading.Thread(target=_worker)
    t.start()
    t.join()
    assert errors == []


def test_position_upsert_and_delete(repo: PortfolioRepository) -> None:
    repo.upsert_position("aapl", 3, 101.5)
    pos = repo.get_position("AAPL")
    assert pos is not None
    assert pos["ticker"] == "AAPL"
    assert pos["quantity"] == pytest.approx(3)
    assert pos["avg_cost"] == pytest.approx(101.5)

    repo.upsert_position("AAPL", 5, 99.0)
    assert repo.get_position("AAPL")["quantity"] == pytest.approx(5)

    repo.delete_position("AAPL")
    assert repo.get_position("AAPL") is None


def test_trade_rows_are_append_only(repo: PortfolioRepository) -> None:
    repo.insert_trade("AAPL", "buy", 2, 100.0)
    repo.insert_trade("AAPL", "sell", 1, 110.0)
    trades = repo.list_trades()
    assert [t["side"] for t in trades] == ["buy", "sell"]
    assert trades[0]["id"] < trades[1]["id"]


def test_snapshots_are_ordered_chronologically(repo: PortfolioRepository) -> None:
    repo.insert_snapshot(1000.0, recorded_at="2026-01-02T00:00:00.000Z")
    repo.insert_snapshot(900.0, recorded_at="2026-01-01T00:00:00.000Z")
    snaps = repo.list_snapshots()
    assert [s["total_value"] for s in snaps] == [900.0, 1000.0]


def test_watchlist_add_is_idempotent_and_remove_works(
    repo: PortfolioRepository,
) -> None:
    repo.add_watchlist("nvda")
    repo.add_watchlist("NVDA")
    tickers = [row["ticker"] for row in repo.list_watchlist()]
    assert tickers.count("NVDA") == 1

    repo.remove_watchlist("NVDA")
    assert "NVDA" not in [row["ticker"] for row in repo.list_watchlist()]


# ----------------------------------------------------------------------
# trade engine
# ----------------------------------------------------------------------
def test_buy_deducts_cash_creates_position_and_trade(
    repo: PortfolioRepository, cache: PriceCache
) -> None:
    result = execute_trade(repo, cache, "aapl", 10, "buy")
    assert result.ok is True
    assert result.ticker == "AAPL"
    assert result.side == "buy"
    assert result.price == pytest.approx(100.0)
    assert result.cash_balance == pytest.approx(9000.0)
    assert result.position_quantity == pytest.approx(10)
    assert result.position_avg_cost == pytest.approx(100.0)
    assert result.trade_id is not None

    assert repo.get_cash_balance() == pytest.approx(9000.0)
    pos = repo.get_position("AAPL")
    assert pos["quantity"] == pytest.approx(10)
    assert len(repo.list_trades()) == 1


def test_buy_uses_weighted_average_cost(
    repo: PortfolioRepository, cache: PriceCache
) -> None:
    execute_trade(repo, cache, "AAPL", 10, "buy")   # @100
    cache.update("AAPL", 130.0)
    result = execute_trade(repo, cache, "AAPL", 10, "buy")  # @130
    assert result.ok is True
    # weighted avg = (10*100 + 10*130) / 20 = 115
    assert result.position_avg_cost == pytest.approx(115.0)
    assert result.position_quantity == pytest.approx(20)
    pos = repo.get_position("AAPL")
    assert pos["avg_cost"] == pytest.approx(115.0)
    assert repo.get_cash_balance() == pytest.approx(10000.0 - 1000.0 - 1300.0)


def test_zero_fee_on_trade(repo: PortfolioRepository, cache: PriceCache) -> None:
    result = execute_trade(repo, cache, "MSFT", 1, "buy")
    assert result.ok is True
    assert result.cash_balance == pytest.approx(10000.0 - 200.0)


def test_buy_rejects_when_cash_insufficient_without_mutating(
    repo: PortfolioRepository, cache: PriceCache
) -> None:
    result = execute_trade(repo, cache, "AAPL", 1000, "buy")
    assert result.ok is False
    assert result.error and "cash" in result.error.lower()
    assert repo.get_cash_balance() == pytest.approx(10000.0)
    assert repo.get_position("AAPL") is None
    assert repo.list_trades() == []


def test_buy_rejects_negative_or_zero_quantity(
    repo: PortfolioRepository, cache: PriceCache
) -> None:
    for qty in (0, -5):
        result = execute_trade(repo, cache, "AAPL", qty, "buy")
        assert result.ok is False
        assert result.error
    assert repo.get_cash_balance() == pytest.approx(10000.0)


def test_trade_rejects_unknown_ticker(repo: PortfolioRepository, cache: PriceCache) -> None:
    result = execute_trade(repo, cache, "ZZZZ", 1, "buy")
    assert result.ok is False
    assert result.error and "ZZZZ" in result.error
    assert repo.get_cash_balance() == pytest.approx(10000.0)


def test_trade_rejects_invalid_side(repo: PortfolioRepository, cache: PriceCache) -> None:
    result = execute_trade(repo, cache, "AAPL", 1, "hold")
    assert result.ok is False
    assert result.error and "side" in result.error.lower()


def test_sell_credits_cash_and_removes_position_at_zero(
    repo: PortfolioRepository, cache: PriceCache
) -> None:
    execute_trade(repo, cache, "AAPL", 5, "buy")  # cash 9500
    cache.update("AAPL", 120.0)
    result = execute_trade(repo, cache, "AAPL", 5, "sell")
    assert result.ok is True
    assert result.side == "sell"
    assert result.price == pytest.approx(120.0)
    assert result.cash_balance == pytest.approx(9500.0 + 600.0)
    assert result.position_quantity == pytest.approx(0)
    assert repo.get_position("AAPL") is None
    assert len(repo.list_trades()) == 2


def test_partial_sell_keeps_avg_cost_and_reduces_quantity(
    repo: PortfolioRepository, cache: PriceCache
) -> None:
    execute_trade(repo, cache, "AAPL", 10, "buy")  # avg 100
    result = execute_trade(repo, cache, "AAPL", 4, "sell")
    assert result.ok is True
    assert result.position_quantity == pytest.approx(6)
    pos = repo.get_position("AAPL")
    assert pos["quantity"] == pytest.approx(6)
    assert pos["avg_cost"] == pytest.approx(100.0)


def test_sell_rejects_short_selling_without_mutating(
    repo: PortfolioRepository, cache: PriceCache
) -> None:
    result = execute_trade(repo, cache, "AAPL", 1, "sell")
    assert result.ok is False
    assert result.error and "position" in result.error.lower()
    assert repo.get_cash_balance() == pytest.approx(10000.0)
    assert repo.list_trades() == []

    execute_trade(repo, cache, "AAPL", 2, "buy")
    over = execute_trade(repo, cache, "AAPL", 3, "sell")
    assert over.ok is False
    assert repo.get_position("AAPL")["quantity"] == pytest.approx(2)


# ----------------------------------------------------------------------
# snapshots / valuation
# ----------------------------------------------------------------------
def test_compute_total_value_includes_cash_and_marked_positions(
    repo: PortfolioRepository, cache: PriceCache
) -> None:
    execute_trade(repo, cache, "AAPL", 10, "buy")   # cash 9000, 10 @ 100
    execute_trade(repo, cache, "MSFT", 2, "buy")    # cash 8600, 2 @ 200
    # mark-to-market (no trades)
    cache.update("AAPL", 110.0)
    cache.update("MSFT", 210.0)

    total = compute_total_value(repo, cache)
    assert total == pytest.approx(8600.0 + 10 * 110.0 + 2 * 210.0)


def test_compute_total_value_ignores_positions_without_price(
    repo: PortfolioRepository, cache: PriceCache
) -> None:
    repo.set_cash_balance(1000.0)
    repo.upsert_position("NOPRICE", 5, 50.0)
    assert compute_total_value(repo, cache) == pytest.approx(1000.0)


def test_record_snapshot_persists_value(
    repo: PortfolioRepository, cache: PriceCache
) -> None:
    execute_trade(repo, cache, "AAPL", 10, "buy")  # cash 9000 + 10*100 = 10000
    total = record_snapshot(repo, cache)
    assert total == pytest.approx(10000.0)

    snaps = repo.list_snapshots()
    assert len(snaps) == 1
    assert snaps[0]["total_value"] == pytest.approx(10000.0)


# ----------------------------------------------------------------------
# chat message CRUD
# ----------------------------------------------------------------------
def test_chat_messages_insert_and_list(repo: PortfolioRepository) -> None:
    assert repo.list_chat_messages() == []

    first_id = repo.insert_chat_message("user", "buy 10 AAPL")
    second_id = repo.insert_chat_message(
        "assistant", "Bought 10 AAPL", actions='[{"type":"TRADE"}]'
    )
    assert second_id > first_id

    messages = repo.list_chat_messages()
    assert [m["role"] for m in messages] == ["user", "assistant"]
    assert messages[0]["content"] == "buy 10 AAPL"
    assert messages[0]["actions"] is None
    assert messages[1]["content"] == "Bought 10 AAPL"
    assert messages[1]["actions"] == '[{"type":"TRADE"}]'
    assert all("created_at" in m and "id" in m for m in messages)
