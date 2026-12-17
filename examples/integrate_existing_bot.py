"""Example: add the reusable game module to an existing PTB Application."""
from telegram_game import GameConfig, register_game

# Call after creating your Application, before run_polling().
game = register_game(
    app,
    GameConfig(
        short_name="mot_sach_chay_tron",
        game_url="https://higo123.github.io/motsach/",
        db_path="data/mot_sach_game.sqlite3",
        instance_id="mot_sach_chay_tron",
    ),
)
# Keep `game` in scope for the lifetime of the application.
