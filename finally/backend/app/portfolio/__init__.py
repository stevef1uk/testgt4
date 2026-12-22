"""FinAlly portfolio package marker.

Marks ``app.portfolio`` as a real Python package containing the repository,
trade engine and snapshot modules (``repository.py``, ``engine.py``,
``snapshots.py``). This module deliberately imports nothing and defines no
logic: SQL CRUD lives in ``repository.py``, trade validation/math in
``engine.py`` and snapshot recording in ``snapshots.py``.
"""

from __future__ import annotations

__all__: list[str] = []