import sqlite3
import time


class ProcessedStore:
    """Remembers which files were handled, so a restart never repeats work."""

    def __init__(self, db_path):
        self._conn = sqlite3.connect(str(db_path))
        self._conn.execute(
            "CREATE TABLE IF NOT EXISTS files ("
            " name TEXT PRIMARY KEY,"
            " status TEXT NOT NULL,"
            " error TEXT,"
            " updated_at REAL NOT NULL)"
        )
        self._conn.commit()

    def status(self, name):
        """Return 'done', 'failed', or None if we have never seen this file."""
        row = self._conn.execute(
            "SELECT status FROM files WHERE name = ?", (name,)
        ).fetchone()
        return row[0] if row else None

    def mark_done(self, name):
        self._save(name, "done", None)

    def mark_failed(self, name, error):
        self._save(name, "failed", error)

    def _save(self, name, status, error):
        self._conn.execute(
            "INSERT OR REPLACE INTO files (name, status, error, updated_at)"
            " VALUES (?, ?, ?, ?)",
            (name, status, error, time.time()),
        )
        self._conn.commit()

    def close(self):
        self._conn.close()