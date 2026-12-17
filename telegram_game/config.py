import re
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
        if not isinstance(self.short_name, str) or not self.short_name.strip():
            raise ValueError("short_name không được để trống")
        if not re.fullmatch(r"[A-Za-z0-9_]{1,64}", self.short_name):
            raise ValueError("short_name chỉ được chứa chữ, số, dấu gạch dưới (tối đa 64 ký tự)")

        if not isinstance(self.game_url, str):
            raise ValueError("game_url phải là URL HTTPS hợp lệ")
        parsed = urlparse(self.game_url)
        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
        ):
            raise ValueError("game_url phải là URL HTTPS hợp lệ")

        if not isinstance(self.db_path, str) or not self.db_path.strip():
            raise ValueError("db_path không được để trống")
        if not isinstance(self.instance_id, str) or not self.instance_id.strip():
            raise ValueError("instance_id không được để trống")
        if not isinstance(self.command, str) or not re.fullmatch(r"[a-z0-9_]{1,32}", self.command):
            raise ValueError("command chỉ được chứa chữ thường, số và dấu gạch dưới (1-32 ký tự)")

        for field_name, value, minimum in (
            ("max_score", self.max_score, 0),
            ("session_ttl_seconds", self.session_ttl_seconds, 60),
            ("max_sessions", self.max_sessions, 1),
        ):
            if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
                raise ValueError(f"{field_name} phải là số nguyên >= {minimum}")

        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
