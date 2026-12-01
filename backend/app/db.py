"""SQLite storage. Every connection enforces foreign keys and transactions."""
from contextlib import contextmanager
from pathlib import Path
import os
import sqlite3


DEFAULT_DB_PATH = Path(__file__).resolve().parents[1] / "data" / "nearby.db"
SCHEMA_PATH = Path(__file__).with_name("schema.sql")


class Database:
    def __init__(self, path=None):
        self.path = Path(path or os.environ.get("NEARBY_DB_PATH", DEFAULT_DB_PATH)).resolve()

    def connect(self):
        conn = sqlite3.connect(str(self.path), timeout=15, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA busy_timeout = 15000")
        return conn

    def initialize(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        conn = self.connect()
        try:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        finally:
            conn.close()

    @contextmanager
    def transaction(self, *, write=False):
        conn = self.connect()
        try:
            # Reserve the writer BEFORE checking stock or duplicate claims.
            conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield conn
            conn.commit()
        except BaseException:
            conn.rollback()
            raise
        finally:
            conn.close()
