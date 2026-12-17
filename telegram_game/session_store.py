import sqlite3
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass


@dataclass(frozen=True)
class GameSession:
    token: str
    instance_id: str
    user_id: int
    chat_id: int | None
    message_id: int | None
    inline_message_id: str | None
    created_at: int
    expires_at: int


class SQLiteSessionStore:
    """Small synchronous SQLite store; safe for concurrent handler calls in one process."""

    def __init__(self, db_path: str, max_sessions: int = 10_000):
        self.db_path = db_path
        self.max_sessions = max_sessions
        self._lock = threading.RLock()
        with self._connection() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS telegram_game_sessions (
                    token TEXT PRIMARY KEY,
                    instance_id TEXT NOT NULL,
                    user_id INTEGER NOT NULL,
                    chat_id INTEGER,
                    message_id INTEGER,
                    inline_message_id TEXT,
                    created_at INTEGER NOT NULL,
                    expires_at INTEGER NOT NULL,
                    consumed INTEGER NOT NULL DEFAULT 0
                )
            """)
            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_game_sessions_expiry
                ON telegram_game_sessions(expires_at)
            """)

    def _connect(self):
        db = sqlite3.connect(self.db_path, timeout=15)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA journal_mode=WAL")
        db.execute("PRAGMA busy_timeout=15000")
        return db

    @contextmanager
    def _connection(self):
        """Commit/rollback transaction scope and always release the SQLite connection."""
        db = self._connect()
        try:
            with db:
                yield db
        finally:
            db.close()

    def create(self, token, instance_id, user_id, chat_id, message_id,
               inline_message_id, ttl_seconds):
        now = int(time.time())
        with self._lock, self._connection() as db:
            db.execute("DELETE FROM telegram_game_sessions WHERE expires_at < ?", (now,))
            db.execute("""
                INSERT INTO telegram_game_sessions
                (token, instance_id, user_id, chat_id, message_id,
                 inline_message_id, created_at, expires_at, consumed)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)
            """, (token, instance_id, user_id, chat_id, message_id,
                  inline_message_id, now, now + ttl_seconds))
            # Bound storage per game instance, removing oldest sessions first.
            db.execute("""
                DELETE FROM telegram_game_sessions
                WHERE token IN (
                    SELECT token FROM telegram_game_sessions
                    WHERE instance_id = ?
                    ORDER BY created_at DESC, token DESC
                    LIMIT -1 OFFSET ?
                )
            """, (instance_id, self.max_sessions))

    def consume(self, token, instance_id, user_id):
        now = int(time.time())
        with self._lock, self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("""
                SELECT * FROM telegram_game_sessions
                WHERE token = ? AND instance_id = ? AND user_id = ?
                  AND consumed = 0 AND expires_at >= ?
            """, (token, instance_id, user_id, now)).fetchone()
            if row is None:
                return None

            changed = db.execute("""
                UPDATE telegram_game_sessions SET consumed = 1
                WHERE token = ? AND instance_id = ? AND user_id = ? AND consumed = 0
            """, (token, instance_id, user_id)).rowcount
            if changed != 1:
                return None

            return GameSession(
                token=row["token"], instance_id=row["instance_id"],
                user_id=row["user_id"], chat_id=row["chat_id"],
                message_id=row["message_id"],
                inline_message_id=row["inline_message_id"],
                created_at=row["created_at"], expires_at=row["expires_at"]
            )

    def close(self):
        # Connections are opened and closed per operation.
        return None
