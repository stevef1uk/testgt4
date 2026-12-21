"""Lazy default-seed module for the FinAlly SQLite database.

Specced in `docs/specs/database-and-portfolio.md` §1 and §3. The module is
imported lazily by the later-phase `connection.py` when the database is
created or found empty. It operates on a standard-library `sqlite3`
connection supplied by the caller and is safe to run repeatedly.

It must NOT import `app.db.connection` (that module is delivered later by the
database-portfolio-engine phase).
"""

from __future__ import annotations

import sqlite3

DEFAULT_USER_ID = "default"
DEFAULT_CASH_BALANCE = 10000.0
DEFAULT_WATCHLIST_TICKERS: tuple[str, ...] = (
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
)


def seed_default_data(conn: sqlite3.Connection) -> None:
    """Populate the default profile and watchlist onto an initialised schema.

    Idempotent: repeated calls leave the single ``default`` profile (with its
    ``$10,000`` cash balance) and the ten default watchlist rows unchanged.
    """
    cur = conn.cursor()

    cur.execute(
        "INSERT OR IGNORE INTO users_profile (id, cash_balance) VALUES (?, ?)",
        (DEFAULT_USER_ID, DEFAULT_CASH_BALANCE),
    )

    for ticker in DEFAULT_WATCHLIST_TICKERS:
        cur.execute(
            "INSERT OR IGNORE INTO watchlist (user_id, ticker) VALUES (?, ?)",
            (DEFAULT_USER_ID, ticker),
        )

    conn.commit()