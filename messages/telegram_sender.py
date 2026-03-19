"""
負責透過 Telegram Bot API 發送 HTML 格式訊息。

Bot 實例由 main.py 透過 Application 統一管理並注入，
此模組只負責發送邏輯，不持有任何全域狀態。
"""

from telegram import Bot
from telegram.error import TelegramError

from config.config import get_env_var
from config.constants import TelegramConfig
from config.logger import setup_logger

logger = setup_logger("telegram_sender")


async def send_telegram(messages: list[str], bot: Bot) -> None:
    """
    將 HTML 格式訊息列表發送至指定的 Telegram 聊天室。

    參數：
        messages: 要發送的訊息列表。
        bot: Telegram Bot 實例，由 main.py 透過 Application.bot 傳入，
             以共用同一個 HTTP session，避免跨 event loop 問題。
    """
    chat_id = get_env_var(TelegramConfig.TELEGRAM_CHAT_ID.value)

    try:
        for message in messages:
            await bot.send_message(chat_id=chat_id, text=message, parse_mode="HTML")
        logger.info("Telegram 訊息發送成功。")
    except TelegramError as e:
        logger.error(f"Telegram API 錯誤：{e}")
    except Exception as e:
        logger.error(f"send_telegram 發生非預期錯誤：{e}")