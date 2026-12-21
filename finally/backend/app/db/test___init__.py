"""Tests for the ``app.db`` package marker."""

from __future__ import annotations

import importlib

import pytest


def test_db_package_imports() -> None:
    module = importlib.import_module("app.db")
    assert module is not None
    assert module.__name__ == "app.db"


def test_db_package_marker_file_exists() -> None:
    """``app.db`` must be a real package with an ``__init__.py`` marker."""
    from pathlib import Path

    import app.db as db_pkg

    marker = Path(db_pkg.__file__)
    assert marker.name == "__init__.py"
    assert marker.is_file()


def test_db_package_exposes_no_connection_import_side_effect() -> None:
    """Importing ``app.db`` must not pull in ``app.db.connection``."""
    import sys

    sys.modules.pop("app.db.connection", None)
    importlib.import_module("app.db")
    assert "app.db.connection" not in sys.modules


def test_db_package_does_not_duplicate_schema_or_seed() -> None:
    import app.db as db_pkg

    attrs = {name for name in vars(db_pkg) if not name.startswith("_")}
    # Package marker only: no schema text or seed helpers duplicated here.
    assert "SCHEMA_SQL" not in attrs
    assert "seed_default_data" not in attrs
    assert "DEFAULT_WATCHLIST_TICKERS" not in attrs


def test_from_app_db_import_succeeds() -> None:
    from app.db import __doc__  # noqa: F401

    with pytest.raises(ImportError):
        from app.db import definitely_missing_attr  # type: ignore[attr-defined]  # noqa: F401