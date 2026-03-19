"""
應用程式進入點。
職責：串接 Telegram Bot、排程器與資料庫連線池。
各功能邏輯分別實作於對應的子套件中。
"""

import asyncio
import sys

from telegram.ext import Application, ContextTypes
from telegram.error import TimedOut, NetworkError

from config.config import get_env_var
from config.constants import TelegramConfig
from config.logger import setup_logger
from database.db_connection import DatabasePool
from jobs.schedule_job import start_scheduler
from bot.telegram_bot import get_bot_handlers

logger = setup_logger("main")


# ---------------------------------------------------------------------------
# 全域錯誤處理器
# ---------------------------------------------------------------------------

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    攔截所有未捕捉的例外，防止 TimedOut / NetworkError 等網路錯誤導致程式崩潰。
    TimedOut 與 NetworkError 屬於正常的瞬間性故障，僅記錄 warning；
    其他未知錯誤則記錄 error 以便追蹤。
    """
    err = context.error
    if isinstance(err, (TimedOut, NetworkError)):
        logger.warning(f"網路暫時性錯誤（已忽略）：{err}")
    else:
        logger.error(f"未預期的錯誤：{err}", exc_info=err)


# ---------------------------------------------------------------------------
# 應用程式生命週期鉤子
# ---------------------------------------------------------------------------

async def post_init(application: Application) -> None:
    """Bot 初始化完成後，建立資料庫連線池並啟動排程器。"""
    logger.info("Bot 初始化完成，建立資料庫連線池...")
    await DatabasePool.initialize()

    logger.info("啟動排程器...")
    # 傳入整個 application.bot，
    # 讓排程任務執行時才取用 bot，確保此時 bot 已完成初始化，
    # 避免在 post_init 階段直接存取 bot 屬性觸發
    # 'ExtBot is not properly initialized' 的錯誤。
    scheduler = start_scheduler(application=application)
    application.bot_data["scheduler"] = scheduler
    logger.info("排程器已啟動。")


async def post_shutdown(application: Application) -> None:
    """
    關閉排程器與資料庫連線池。

    關閉順序說明：
      1. 先停止排程器（wait=True），確保正在執行中的排程任務完成後才繼續，
         避免任務執行到一半時 Bot session 已關閉而引發
         'ExtBot is not properly initialized' 錯誤。
      2. 再關閉資料庫連線池。
    """
    logger.info("開始關閉程序...")

    scheduler = application.bot_data.get("scheduler")
    if scheduler and scheduler.running:
        scheduler.shutdown(wait=True)
        logger.info("排程器已停止。")

    await DatabasePool.close_all()
    logger.info("資料庫連線池已關閉。")


# ---------------------------------------------------------------------------
# 程式進入點
# ---------------------------------------------------------------------------

def main() -> None:
    token = get_env_var(TelegramConfig.TELEGRAM_API_TOKEN.value)

    application = (
        Application.builder()
        .token(token)
        .post_init(post_init)
        .post_shutdown(post_shutdown)
        .build()
    )

    for handler in get_bot_handlers():
        application.add_handler(handler)

    application.add_error_handler(error_handler)

    logger.info("Bot 啟動中...（按 Ctrl+C 停止）")
    try:
        application.run_polling(
            allowed_updates=["message"],
        )
    except Exception as e:
        logger.error(f"發生嚴重錯誤：{e}", exc_info=True)


if __name__ == "__main__":
    if sys.platform == "win32":
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    main()