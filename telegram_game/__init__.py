"""Reusable Telegram HTML5 Game module for python-telegram-bot v21+."""
from .config import GameConfig
from .handlers import TelegramGame, register_game

__all__ = ["GameConfig", "TelegramGame", "register_game"]
