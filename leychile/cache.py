"""Cache SQLite para normas."""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path


class NormaCache:
    """Cache persistente basado en SQLite con TTL."""

    def __init__(self, cache_dir: Path | None = None, ttl: int = 86400):
        self.ttl = ttl
        if ttl == 0:
            self._conn = None
            return
        if cache_dir is None:
            cache_dir = Path.home() / ".cache" / "leychile"
        cache_dir.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(cache_dir / "cache.db"))
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS cache "
            "(key TEXT PRIMARY KEY, data TEXT, expires_at REAL)"
        )
        self._conn.commit()

    def get(self, key: str) -> str | None:
        if self._conn is None:
            return None
        row = self._conn.execute(
            "SELECT data, expires_at FROM cache WHERE key = ?", (key,)
        ).fetchone()
        if row is None:
            return None
        if row[1] < time.time():
            self._conn.execute("DELETE FROM cache WHERE key = ?", (key,))
            self._conn.commit()
            return None
        return row[0]

    def set(self, key: str, data: str) -> None:
        if self._conn is None:
            return
        expires_at = time.time() + self.ttl
        self._conn.execute(
            "INSERT OR REPLACE INTO cache (key, data, expires_at) VALUES (?, ?, ?)",
            (key, data, expires_at),
        )
        self._conn.commit()

    def clear(self) -> None:
        if self._conn is None:
            return
        self._conn.execute("DELETE FROM cache")
        self._conn.commit()

    @staticmethod
    def make_key(
        id_norma: int | None = None,
        id_ley: int | None = None,
        notas_pie: bool = False,
    ) -> str:
        identifier = f"norma:{id_norma}" if id_norma else f"ley:{id_ley}"
        if notas_pie:
            identifier += ":notas"
        return identifier
