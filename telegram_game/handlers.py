import logging
import secrets
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from telegram import Update
from telegram.error import BadRequest, TelegramError
from telegram.ext import (
    Application, ApplicationHandlerStop, BaseHandler,
    CommandHandler, ContextTypes, filters,
)

from .config import GameConfig
from .session_store import SQLiteSessionStore

logger = logging.getLogger(__name__)


def _game_url(base_url: str, token: str, bot_username: str | None) -> str:
    parts = urlsplit(base_url)
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query.update({"t": token, "b": bot_username or ""})
    return urlunsplit((parts.scheme, parts.netloc, parts.path,
                       urlencode(query), parts.fragment))


class _GameCallbackHandler(BaseHandler):
    """Match only Telegram Game callbacks for this module's short name."""

    def __init__(self, callback, short_name: str):
        super().__init__(callback)
        self.short_name = short_name

    def check_update(self, update):
        query = getattr(update, "callback_query", None)
        return bool(query and query.game_short_name == self.short_name)


class TelegramGame:
    """Owns handlers and storage for one game instance on one Telegram bot."""

    def __init__(self, config: GameConfig):
        self.config = config
        self.store = SQLiteSessionStore(config.db_path, config.max_sessions)

    async def cmd_game(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        if not update.effective_chat:
            return
        await context.bot.send_game(
            chat_id=update.effective_chat.id,
            game_short_name=self.config.short_name,
        )

    async def on_game_callback(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        query = update.callback_query
        if not query or query.game_short_name != self.config.short_name:
            return
        token = secrets.token_hex(16)
        message = query.message
        self.store.create(
            token=token,
            instance_id=self.config.instance_id,
            user_id=query.from_user.id,
            chat_id=message.chat.id if message else None,
            message_id=message.message_id if message else None,
            inline_message_id=query.inline_message_id,
            ttl_seconds=self.config.session_ttl_seconds,
        )
        await query.answer(url=_game_url(
            self.config.game_url, token, getattr(context.bot, "username", None)
        ))

    async def on_score_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        message = update.effective_message
        user = update.effective_user
        try:
            payload = context.args[0]
            prefix, token, raw_score = payload.split("_", 2)
            if prefix != "s" or not token or not raw_score.isdigit():
                raise ValueError("payload không hợp lệ")
            score = int(raw_score)
        except (IndexError, ValueError):
            if message:
                await message.reply_text("Liên kết gửi điểm không hợp lệ. Vào nhóm bấm chơi lại nhé!")
            raise ApplicationHandlerStop

        if score < 0 or score > self.config.max_score:
            if message:
                await message.reply_text("Điểm số không hợp lệ. Vui lòng chơi lại.")
            raise ApplicationHandlerStop

        session = self.store.consume(
            token, self.config.instance_id, user.id if user else 0
        )
        if session is None:
            if message:
                await message.reply_text(
                    "Lượt chơi này không hợp lệ, đã hết hạn hoặc đã gửi điểm. Vào nhóm chơi lại nhé!"
                )
            raise ApplicationHandlerStop

        target = (
            {"inline_message_id": session.inline_message_id}
            if session.inline_message_id
            else {"chat_id": session.chat_id, "message_id": session.message_id}
        )
        if not session.inline_message_id and (
            session.chat_id is None or session.message_id is None
        ):
            if message:
                await message.reply_text("Không tìm thấy tin nhắn game để cập nhật bảng điểm.")
            raise ApplicationHandlerStop

        try:
            await context.bot.set_game_score(
                user_id=session.user_id, score=score, **target
            )
            reply = f"🏆 Đã ghi {score:,} điểm vào bảng xếp hạng!".replace(",", ".")
        except BadRequest as exc:
            error = str(exc).lower()
            if "not modified" in error or "not_modified" in error:
                reply = "Bạn chưa vượt kỷ lục cũ của mình. Cố lên nhé! 💪"
            else:
                logger.warning("Telegram từ chối cập nhật điểm: %s", exc)
                reply = "Không cập nhật được điểm lên Telegram. Bạn thử chơi lại nhé."
        except TelegramError:
            logger.exception("Lỗi Telegram khi cập nhật điểm game")
            reply = "Telegram đang gặp lỗi khi cập nhật điểm. Bạn thử lại sau nhé."

        if message:
            await message.reply_text(reply)
        raise ApplicationHandlerStop

    def register(self, app: Application, command_group=0,
                 score_group=-1, callback_group=1):
        # Only /start messages carrying a game score payload enter this handler.
        score_filter = filters.Regex(r"^/start(?:@\w+)?\s+s_[A-Fa-f0-9]+_\d+$")
        app.add_handler(
            CommandHandler("start", self.on_score_start, filters=score_filter),
            group=score_group,
        )
        app.add_handler(
            CommandHandler(self.config.command, self.cmd_game),
            group=command_group,
        )
        # Do not capture ordinary button callbacks belonging to other bot features.
        app.add_handler(
            _GameCallbackHandler(self.on_game_callback, self.config.short_name),
            group=callback_group,
        )
        return self


def register_game(app: Application, config: GameConfig, **groups) -> TelegramGame:
    """Register a configured game and return its owner (retain it for app lifetime)."""
    return TelegramGame(config).register(app, **groups)
