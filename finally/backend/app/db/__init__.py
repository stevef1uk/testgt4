"""FinAlly database package marker.

This module marks ``app.db`` as a real Python package so the database
subpackage (schema, seed data and connection helpers) is importable.

Layering rule: this module imports nothing. ``app.db.connection`` owns the
SQLite connection/initialisation helpers, ``app.db.schema.sql`` owns the schema
DDL, and ``app.db.seed`` owns the default seed data — none of that is
duplicated or eagerly imported here.
"""

from __future__ import annotations

__all__: list[str] = ["__version__"]

__version__ = "0.1.0"