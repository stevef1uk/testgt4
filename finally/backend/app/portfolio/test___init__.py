"""Tests for the ``app.portfolio`` package marker."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path


def test_portfolio_package_imports() -> None:
    module = importlib.import_module("app.portfolio")
    assert module.__name__ == "app.portfolio"


def test_portfolio_package_marker_file_exists() -> None:
    import app.portfolio as pkg

    marker = Path(pkg.__file__)
    assert marker.name == "__init__.py"
    assert marker.is_file()


def test_portfolio_package_has_no_business_logic() -> None:
    """The marker must not smuggle in repository/engine/snapshot modules."""
    sys.modules.pop("app.portfolio.repository", None)
    sys.modules.pop("app.portfolio.engine", None)
    sys.modules.pop("app.portfolio.snapshots", None)
    importlib.import_module("app.portfolio")
    assert "app.portfolio.repository" not in sys.modules
    assert "app.portfolio.engine" not in sys.modules
    assert "app.portfolio.snapshots" not in sys.modules


def test_portfolio_package_exposes_no_sql_or_trade_helpers() -> None:
    import app.portfolio as pkg

    attrs = set(vars(pkg))
    for forbidden in ("execute_trade", "record_snapshot", "get_connection", "SCHEMA_SQL"):
        assert forbidden not in attrs