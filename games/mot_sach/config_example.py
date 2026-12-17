"""Example configuration for the game 'Mọt Sách Chạy Trốn'."""
from telegram_game import GameConfig

MOT_SACH = GameConfig(
    short_name="mot_sach_chay_tron",  # Must match the short name registered with @BotFather.
    game_url="https://higo123.github.io/motsach/",
    db_path="data/mot_sach_game.sqlite3",
    instance_id="mot_sach_chay_tron",
    command="game",
    max_score=100_000,
    session_ttl_seconds=1800,
)
