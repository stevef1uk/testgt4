"""SQLite CRUD layer for FinAlly (docs/specs/database-and-portfolio.md §4).

Owns every SQL statement used for profile, positions, trades, snapshots,
watchlist and chat messages. No validation, trade-decision or pricing logic
lives here — that belongs to ``engine.py`` / ``snapshots.py``.

The repository is constructed with a database path and performs lazy
initialisation (schema + seed) through ``app.db.connection.init_db``.
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from app.db.connection import get_connection, init_db

DEFAULT_USER_ID = "default"


class _Result:
    """Materialised query result so cursor iteration stays inside the lock."""

    __slots__ = ("_rows", "lastrowid")

    def __init__(self, rows: list[Any], lastrowid: int | None) -> None:
        self._rows = rows
        self.lastrowid = lastrowid

    def fetchone(self) -> Any:
        return self._rows[0] if self._rows else None

    def fetchall(self) -> list[Any]:
        return self._rows


class _LockedConnection:
    """Serialises access to a single SQLite connection across threads.

    FastAPI runs sync handlers in a threadpool; a single sqlite3 connection
    must not be operated on concurrently or it raises "bad parameter or other
    API misuse".
    """

    def __init__(self, conn: Any) -> None:
        self._conn = conn
        self._lock = threading.RLock()

    def execute(self, sql: str, parameters: Any = ()) -> _Result:
        with self._lock:
            cur = self._conn.execute(sql, parameters)
            rows = cur.fetchall() if cur.description is not None else []
            return _Result(list(rows), cur.lastrowid)

    def commit(self) -> None:
        with self._lock:
            self._conn.commit()

    def close(self) -> None:
        with self._lock:
            self._conn.close()


class PortfolioRepository:
    """Thin SQLite repository scoped to a single database file."""

    def __init__(self, db_path: str | Path, user_id: str = DEFAULT_USER_ID) -> None:
        self.db_path = Path(db_path)
        self.user_id = user_id
        init_db(self.db_path)
        self._conn = _LockedConnection(get_connection(self.db_path))

    # ------------------------------------------------------------------
    # lifecycle
    # ------------------------------------------------------------------
    def close(self) -> None:
        """Close the underlying SQLite connection."""
        self._conn.close()



    # ------------------------------------------------------------------
    # profile
    # ------------------------------------------------------------------
    def get_cash_balance(self) -> float:
        row = self._conn.execute(
            "SELECT cash_balance FROM users_profile WHERE id = ?",
            (self.user_id,),
        ).fetchone()
        if row is None:
            return 0.0
        return float(row["cash_balance"])

    def set_cash_balance(self, cash_balance: float) -> None:
        self._conn.execute(
            "UPDATE users_profile SET cash_balance = ? WHERE id = ?",
            (float(cash_balance), self.user_id),
        )
        self._conn.commit()

    # ------------------------------------------------------------------
    # positions
    # ------------------------------------------------------------------
    def list_positions(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT ticker, quantity, avg_cost, updated_at FROM positions "
            "WHERE user_id = ? ORDER BY ticker",
            (self.user_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def get_position(self, ticker: str) -> dict[str, Any] | None:
        row = self._conn.execute(
            "SELECT ticker, quantity, avg_cost, updated_at FROM positions "
            "WHERE user_id = ? AND ticker = ?",
            (self.user_id, ticker.upper()),
        ).fetchone()
        return dict(row) if row is not None else None

    def upsert_position(self, ticker: str, quantity: float, avg_cost: float) -> None:
        """Insert or replace the single position row for ``ticker``."""
        self._conn.execute(
            "INSERT INTO positions (user_id, ticker, quantity, avg_cost) "
            "VALUES (?, ?, ?, ?) "
            "ON CONFLICT(user_id, ticker) DO UPDATE SET "
            "quantity = excluded.quantity, avg_cost = excluded.avg_cost, "
            "updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')",
            (self.user_id, ticker.upper(), float(quantity), float(avg_cost)),
        )
        self._conn.commit()

    def delete_position(self, ticker: str) -> None:
        self._conn.execute(
            "DELETE FROM positions WHERE user_id = ? AND ticker = ?",
            (self.user_id, ticker.upper()),
        )
        self._conn.commit()

    # ------------------------------------------------------------------
    # trades (append-only)
    # ------------------------------------------------------------------
    def insert_trade(
        self,
        ticker: str,
        side: str,
        quantity: float,
        price: float,
        executed_at: str | None = None,
    ) -> int:
        """Append a trade row and return its row id."""
        if executed_at is None:
            cur = self._conn.execute(
                "INSERT INTO trades (user_id, ticker, side, quantity, price) "
                "VALUES (?, ?, ?, ?, ?)",
                (self.user_id, ticker.upper(), side, float(quantity), float(price)),
            )
        else:
            cur = self._conn.execute(
                "INSERT INTO trades (user_id, ticker, side, quantity, price, executed_at) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    self.user_id,
                    ticker.upper(),
                    side,
                    float(quantity),
                    float(price),
                    executed_at,
                ),
            )
        self._conn.commit()
        return int(cur.lastrowid)

    def list_trades(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT id, ticker, side, quantity, price, executed_at FROM trades "
            "WHERE user_id = ? ORDER BY id",
            (self.user_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    # ------------------------------------------------------------------
    # snapshots
    # ------------------------------------------------------------------
    def insert_snapshot(self, total_value: float, recorded_at: str | None = None) -> int:
        """Persist a portfolio snapshot and return its row id."""
        if recorded_at is None:
            cur = self._conn.execute(
                "INSERT INTO portfolio_snapshots (user_id, total_value) VALUES (?, ?)",
                (self.user_id, float(total_value)),
            )
        else:
            cur = self._conn.execute(
                "INSERT INTO portfolio_snapshots (user_id, total_value, recorded_at) "
                "VALUES (?, ?, ?)",
                (self.user_id, float(total_value), recorded_at),
            )
        self._conn.commit()
        return int(cur.lastrowid)

    def list_snapshots(self) -> list[dict[str, Any]]:
        """Return snapshots ordered chronologically for the history endpoint."""
        rows = self._conn.execute(
            "SELECT id, total_value, recorded_at FROM portfolio_snapshots "
            "WHERE user_id = ? ORDER BY recorded_at, id",
            (self.user_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    # ------------------------------------------------------------------
    # watchlist
    # ------------------------------------------------------------------
    def list_watchlist(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT ticker, added_at FROM watchlist WHERE user_id = ? ORDER BY ticker",
            (self.user_id,),
        ).fetchall()
        return [dict(row) for row in rows]

    def add_watchlist(self, ticker: str) -> None:
        """Add a ticker (idempotent — duplicates are ignored)."""
        self._conn.execute(
            "INSERT OR IGNORE INTO watchlist (user_id, ticker) VALUES (?, ?)",
            (self.user_id, ticker.upper()),
        )
        self._conn.commit()

    def remove_watchlist(self, ticker: str) -> None:
        self._conn.execute(
            "DELETE FROM watchlist WHERE user_id = ? AND ticker = ?",
            (self.user_id, ticker.upper()),
        )
        self._conn.commit()

    # ------------------------------------------------------------------
    # chat messages
    # ------------------------------------------------------------------
    def insert_chat_message(
        self, role: str, content: str, actions: str | None = None
    ) -> int:
        cur = self._conn.execute(
            "INSERT INTO chat_messages (user_id, role, content, actions) "
            "VALUES (?, ?, ?, ?)",
            (self.user_id, role, content, actions),
        )
        self._conn.commit()
        return int(cur.lastrowid)

    def list_chat_messages(self) -> list[dict[str, Any]]:
        rows = self._conn.execute(
            "SELECT id, role, content, actions, created_at FROM chat_messages "
            "WHERE user_id = ? ORDER BY id",
            (self.user_id,),
        ).fetchall()
        return [dict(row) for row in rows]