"""Tests for app.portfolio.snapshots — portfolio snapshot recorder."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.market.cache import PriceCache
from app.portfolio import snapshots
from app.portfolio.repository import PortfolioRepository
from app.portfolio.snapshots import record_snapshot


@pytest.fixture()
def cache() -> PriceCache:
    c = PriceCache()
    c.update("AAPL", 100.0)
    c.update("MSFT", 50.0)
    return c


@pytest.fixture()
def repo(tmp_path: Path) -> PortfolioRepository:
    r = PortfolioRepository(tmp_path / "snap_test.db")
    yield r
    r.close()


def test_snapshot_value_includes_positions(repo: PortfolioRepository, cache: PriceCache) -> None:
    repo.set_cash_balance(9000.0)
    repo.upsert_position("AAPL", 10.0, 90.0)  # 10 * 100 = 1000
    total = record_snapshot(repo, cache)
    assert total == pytest.approx(10000.0)


def test_snapshot_persists_matching_row(repo: PortfolioRepository, cache: PriceCache) -> None:
    repo.set_cash_balance(9000.0)
    repo.upsert_position("AAPL", 10.0, 90.0)
    total = record_snapshot(repo, cache)
    rows = repo.list_snapshots()
    assert len(rows) == 1
    assert rows[0]["total_value"] == pytest.approx(total)
    assert rows[0]["recorded_at"]


def test_empty_portfolio_snapshot_equals_cash(repo: PortfolioRepository, cache: PriceCache) -> None:
    repo.set_cash_balance(1234.56)
    total = record_snapshot(repo, cache)
    assert total == pytest.approx(1234.56)
    rows = repo.list_snapshots()
    assert rows[-1]["total_value"] == pytest.approx(1234.56)


def test_snapshot_uses_fresh_cache_prices(repo: PortfolioRepository, cache: PriceCache) -> None:
    repo.set_cash_balance(1000.0)
    repo.upsert_position("AAPL", 2.0, 90.0)
    first = record_snapshot(repo, cache)  # 1000 + 200
    cache.update("AAPL", 150.0)
    second = record_snapshot(repo, cache)  # 1000 + 300
    assert first == pytest.approx(1200.0)
    assert second == pytest.approx(1300.0)
    assert [r["total_value"] for r in repo.list_snapshots()] == pytest.approx([1200.0, 1300.0])


def test_snapshot_multiple_positions(repo: PortfolioRepository, cache: PriceCache) -> None:
    repo.set_cash_balance(5000.0)
    repo.upsert_position("AAPL", 10.0, 90.0)   # 1000
    repo.upsert_position("MSFT", 20.0, 40.0)   # 1000
    total = record_snapshot(repo, cache)
    assert total == pytest.approx(7000.0)


def test_snapshot_with_unpriced_position(repo: PortfolioRepository, cache: PriceCache) -> None:
    """A position with no cached price contributes nothing rather than crashing."""
    repo.set_cash_balance(8000.0)
    repo.upsert_position("UNKNOWN", 5.0, 10.0)
    total = record_snapshot(repo, cache)
    assert total == pytest.approx(8000.0)


def test_snapshot_module_has_no_sql_or_trade_logic() -> None:
    text = (Path(__file__).resolve().parent / "snapshots.py").read_text(encoding="utf-8").upper()
    assert "INSERT INTO" not in text
    assert "SELECT " not in text
    assert "EXECUTE_TRADE" not in text
    assert snapshots.record_snapshot is record_snapshot