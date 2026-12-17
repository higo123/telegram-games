import unittest
from types import SimpleNamespace

from telegram_game.handlers import _GameCallbackHandler


class GameCallbackHandlerTests(unittest.TestCase):
    async def callback(self, update, context):
        return None

    def test_only_matching_game_callback_is_handled(self):
        handler = _GameCallbackHandler(self.callback, "mot_sach_chay_tron")
        matching = SimpleNamespace(
            callback_query=SimpleNamespace(game_short_name="mot_sach_chay_tron")
        )
        other_game = SimpleNamespace(
            callback_query=SimpleNamespace(game_short_name="another_game")
        )
        ordinary_button = SimpleNamespace(
            callback_query=SimpleNamespace(game_short_name=None, data="menu:open")
        )
        unrelated_update = SimpleNamespace(callback_query=None)

        self.assertTrue(handler.check_update(matching))
        self.assertFalse(handler.check_update(other_game))
        self.assertFalse(handler.check_update(ordinary_button))
        self.assertFalse(handler.check_update(unrelated_update))


if __name__ == "__main__":
    unittest.main()
