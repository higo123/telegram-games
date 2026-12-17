import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import importlib.util
_module_path = Path(__file__).resolve().parents[1] / "telegram_game" / "session_store.py"
_spec = importlib.util.spec_from_file_location("session_store_under_test", _module_path)
_session_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_session_module)
SQLiteSessionStore = _session_module.SQLiteSessionStore


class SessionStoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = str(Path(self.tmp.name) / "sessions.sqlite3")
        self.store = SQLiteSessionStore(self.path)

    def tearDown(self):
        self.store.close()
        self.tmp.cleanup()

    def test_session_can_be_consumed_once(self):
        self.store.create("abc123", "game-a", 42, -100, 7, None, 300)
        self.assertIsNotNone(self.store.consume("abc123", "game-a", 42))
        self.assertIsNone(self.store.consume("abc123", "game-a", 42))

    def test_user_and_instance_are_scoped(self):
        self.store.create("def456", "game-a", 42, -100, 7, None, 300)
        self.assertIsNone(self.store.consume("def456", "game-b", 42))
        self.assertIsNone(self.store.consume("def456", "game-a", 99))
        self.assertIsNotNone(self.store.consume("def456", "game-a", 42))

    def test_expired_session_cannot_be_consumed(self):
        with patch.object(_session_module.time, "time", return_value=1_000):
            self.store.create("expired", "game-a", 42, -100, 7, None, 60)
        with patch.object(_session_module.time, "time", return_value=1_061):
            self.assertIsNone(self.store.consume("expired", "game-a", 42))

    def test_session_is_valid_at_exact_expiry_second(self):
        with patch.object(_session_module.time, "time", return_value=3_000):
            self.store.create("boundary", "game-a", 42, -100, 7, None, 60)
        with patch.object(_session_module.time, "time", return_value=3_060):
            self.assertIsNotNone(self.store.consume("boundary", "game-a", 42))

    def test_session_limit_is_applied_per_instance(self):
        limited = SQLiteSessionStore(self.path, max_sessions=2)
        try:
            with patch.object(_session_module.time, "time", return_value=2_000):
                limited.create("a", "game-a", 1, -100, 1, None, 300)
                limited.create("b", "game-a", 2, -100, 2, None, 300)
                limited.create("c", "game-a", 3, -100, 3, None, 300)
                limited.create("other", "game-b", 4, -100, 4, None, 300)
            with patch.object(_session_module.time, "time", return_value=2_000):
                self.assertIsNone(limited.consume("a", "game-a", 1))
                self.assertIsNotNone(limited.consume("b", "game-a", 2))
                self.assertIsNotNone(limited.consume("c", "game-a", 3))
                self.assertIsNotNone(limited.consume("other", "game-b", 4))
        finally:
            limited.close()


if __name__ == "__main__":
    unittest.main()
