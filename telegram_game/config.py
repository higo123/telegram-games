from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse


@dataclass(frozen=True)
class GameConfig:
    """Configuration for one Telegram game registration on one bot."""
    short_name: str
    game_url: str
    db_path: str = "data/telegram_game.sqlite3"
    instance_id: str = "default"
    command: str = "game"
    max_score: int = 100_000
    session_ttl_seconds: int = 1800
    max_sessions: int = 10_000

    def __post_init__(self):
        if not self.short_name or not self.short_name.strip():
            raise ValueError("short_name không được để trống")
        parsed = urlparse(self.game_url)
        if parsed.scheme != "https" or not parsed.netloc:
            raise ValueError("game_url phải là URL HTTPS hợp lệ")
        if not self.command.isidentifier():
            raise ValueError("command chỉ được chứa chữ, số và dấu gạch dưới")
        if self.max_score < 0:
            raise ValueError("max_score phải >= 0")
        if self.session_ttl_seconds < 60:
            raise ValueError("session_ttl_seconds phải >= 60")
        if self.max_sessions < 1:
            raise ValueError("max_sessions phải >= 1")
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
