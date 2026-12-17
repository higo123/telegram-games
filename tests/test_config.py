import tempfile
import unittest
from pathlib import Path

from telegram_game.config import GameConfig


class GameConfigTests(unittest.TestCase):
    def test_valid_config_creates_database_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = str(Path(tmp) / "nested" / "game.sqlite3")
            config = GameConfig(
                short_name="mot_sach_chay_tron",
                game_url="https://example.com/game/",
                db_path=db_path,
            )
            self.assertEqual(config.db_path, db_path)
            self.assertTrue(Path(db_path).parent.is_dir())

    def test_rejects_non_https_url(self):
        with self.assertRaises(ValueError):
            GameConfig(short_name="game", game_url="http://example.com")

    def test_rejects_invalid_command(self):
        with self.assertRaises(ValueError):
            GameConfig(short_name="game", game_url="https://example.com", command="Game!")

    def test_rejects_invalid_numeric_settings(self):
        for kwargs in (
            {"max_score": True},
            {"max_score": -1},
            {"session_ttl_seconds": 59},
            {"max_sessions": 0},
        ):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                GameConfig(short_name="game", game_url="https://example.com", **kwargs)


if __name__ == "__main__":
    unittest.main()
