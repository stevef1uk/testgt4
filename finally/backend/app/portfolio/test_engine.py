"""Tests for app.portfolio.engine — market-order trade engine."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.market.cache import PriceCache
from app.portfolio.engine import execute_trade
from app.portfolio.repository import PortfolioRepository


@pytest.fixture()
def cache() -> PriceCache:
    c = PriceCache()
    c.update("AAPL", 10.0)
    c.update("MSFT", 20.0)
    c.update("TSLA", 100.0)
    return c


@pytest.fixture()
def repo(tmp_path: Path) -> PortfolioRepository:
    r = PortfolioRepository(tmp_path / "engine_test.db")
    yield r
    r.close()


def test_buy_decrements_cash_with_zero_fees(repo: PortfolioRepository, cache: PriceCache) -> None:
    result = execute_trade(repo, cache, "AAPL", 10, "buy")
    assert result.ok is True
    assert result.ticker == "AAPL"
    assert result.side == "buy"
    assert result.quantity == pytest.approx(10.0)
    assert result.price == pytest.approx(10.0)
    assert result.error is None

    # cash: 10000 - 10*10 = 9900, zero fees
    assert repo.get_cash_balance() == pytest.approx(9900.0)
    pos = repo.get_position("AAPL")
    assert pos is not None
    assert pos["quantity"] == pytest.approx(10.0)
    assert pos["avg_cost"] == pytest.approx(10.0)


def test_buy_records_trade_history(repo: PortfolioRepository, cache: PriceCache) -> None:
    execute_trade(repo, cache, "AAPL", 5, "buy")
    trades = repo.list_trades()
    assert len(trades) == 1
    assert trades[0]["side"] == "buy"
    assert trades[0]["ticker"] == "AAPL"
    assert trades[0]["quantity"] == pytest.approx(5.0)
    assert trades[0]["price"] == pytest.approx(10.0)


def test_weighted_average_cost(repo: PortfolioRepository, cache: PriceCache) -> None:
    execute_trade(repo, cache, "AAPL", 2, "buy")  # 2 @ 10
    cache.update("AAPL", 20.0)
    execute_trade(repo, cache, "AAPL", 2, "buy")  # 2 @ 20
    pos = repo.get_position("AAPL")
    assert pos is not None
    assert pos["quantity"] == pytest.approx(4.0)
    assert pos["avg_cost"] == pytest.approx(15.0)


def test_buy_rejected_for_non_positive_quantity(repo: PortfolioRepository, cache: PriceCache) -> None:
    for qty in (0, -3):
        result = execute_trade(repo, cache, "AAPL", qty, "buy")
        assert result.ok is False
        assert result.error
    assert repo.get_cash_balance() == pytest.approx(10000.0)
    assert repo.list_positions() == []
    assert repo.list_trades() == []


def test_buy_rejected_for_unknown_ticker(repo: PortfolioRepository, cache: PriceCache) -> None:
    result = execute_trade(repo, cache, "NOPE", 1, "buy")
    assert result.ok is False
    assert result.error
    assert repo.get_cash_balance() == pytest.approx(10000.0)
    assert repo.list_positions() == []
    assert repo.list_trades() == []


def test_buy_rejected_when_cost_exceeds_cash(repo: PortfolioRepository, cache: PriceCache) -> None:
    result = execute_trade(repo, cache, "TSLA", 1000, "buy")  # 100,000 > 10,000
    assert result.ok is False
    assert result.error
    assert repo.get_cash_balance() == pytest.approx(10000.0)
    assert repo.list_positions() == []
    assert repo.list_trades() == []


def test_sell_increases_cash_and_reduces_quantity(repo: PortfolioRepository, cache: PriceCache) -> None:
    execute_trade(repo, cache, "AAPL", 10, "buy")  # cash 9900, 10 @ 10
    cache.update("AAPL", 12.0)
    result = execute_trade(repo, cache, "AAPL", 4, "sell")
    assert result.ok is True
    assert result.side == "sell"
    assert result.price == pytest.approx(12.0)
    assert repo.get_cash_balance() == pytest.approx(9900.0 + 4 * 12.0)
    pos = repo.get_position("AAPL")
    assert pos is not None
    assert pos["quantity"] == pytest.approx(6.0)
    assert pos["avg_cost"] == pytest.approx(10.0)


def test_sell_full_position_removes_row(repo: PortfolioRepository, cache: PriceCache) -> None:
    execute_trade(repo, cache, "AAPL", 3, "buy")
    result = execute_trade(repo, cache, "AAPL", 3, "sell")
    assert result.ok is True
    assert repo.get_position("AAPL") is None
    assert repo.list_positions() == []
    assert repo.get_cash_balance() == pytest.approx(10000.0)


def test_sell_rejected_for_overselling(repo: PortfolioRepository, cache: PriceCache) -> None:
    execute_trade(repo, cache, "AAPL", 2, "buy")
    cash_before = repo.get_cash_balance()
    result = execute_trade(repo, cache, "AAPL", 5, "sell")
    assert result.ok is False
    assert result.error
    assert repo.get_cash_balance() == pytest.approx(cash_before)
    pos = repo.get_position("AAPL")
    assert pos is not None and pos["quantity"] == pytest.approx(2.0)
    assert len(repo.list_trades()) == 1  # no new trade row on rejection


def test_sell_rejected_when_no_position(repo: PortfolioRepository, cache: PriceCache) -> None:
    result = execute_trade(repo, cache, "AAPL", 1, "sell")
    assert result.ok is False
    assert result.error
    assert repo.get_cash_balance() == pytest.approx(10000.0)
    assert repo.list_trades() == []


def test_sell_rejected_for_non_positive_quantity(repo: PortfolioRepository, cache: PriceCache) -> None:
    execute_trade(repo, cache, "AAPL", 2, "buy")
    for qty in (0, -1):
        result = execute_trade(repo, cache, "AAPL", qty, "sell")
        assert result.ok is False
        assert result.error
    pos = repo.get_position("AAPL")
    assert pos is not None and pos["quantity"] == pytest.approx(2.0)


def test_invalid_side_rejected(repo: PortfolioRepository, cache: PriceCache) -> None:
    result = execute_trade(repo, cache, "AAPL", 1, "hold")
    assert result.ok is False
    assert result.error
    assert repo.get_cash_balance() == pytest.approx(10000.0)


def test_fractional_buy_and_sell(repo: PortfolioRepository, cache: PriceCache) -> None:
    execute_trade(repo, cache, "AAPL", 0.5, "buy")
    assert repo.get_cash_balance() == pytest.approx(10000.0 - 5.0)
    execute_trade(repo, cache, "AAPL", 0.25, "sell")
    pos = repo.get_position("AAPL")
    assert pos is not None and pos["quantity"] == pytest.approx(0.25)


def test_engine_contains_no_sql(tmp_path: Path) -> None:
    text = (Path(__file__).resolve().parent / "engine.py").read_text(encoding="utf-8").upper()
    assert "INSERT INTO" not in text
    assert "SELECT " not in text
    assert "UPDATE " not in text


def test_snapshot_not_recorded_by_engine_itself(repo: PortfolioRepository, cache: PriceCache) -> None:
    """The engine persists the trade only; snapshot recording is a separate step."""
    execute_trade(repo, cache, "AAPL", 1, "buy")
    assert repo.list_snapshots() == []