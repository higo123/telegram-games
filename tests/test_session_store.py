import tempfile
import unittest
from pathlib import Path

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


if __name__ == "__main__":
    unittest.main()
