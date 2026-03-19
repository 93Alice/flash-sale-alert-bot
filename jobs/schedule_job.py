"""
使用 APScheduler 的 AsyncIOScheduler 定義並啟動排程任務。

排程時間直接取自 scheduler_config.py 中的常數：
  - SCRAPE_MINUTE  : 爬蟲執行分鐘
  - NOTIFY_HOUR    : 通知執行小時
  - NOTIFY_MINUTE  : 通知執行分鐘
"""

import functools
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
from telegram.ext import Application

from config.scheduler_config import SCRAPE_MINUTE, NOTIFY_HOUR, NOTIFY_MINUTE
from config.logger import setup_logger
from messages.notification_manager import send_notifications
from scraper.scraper import scrape_job
from services.product_service import fetch_all_products_today

logger = setup_logger("schedule_job")


async def _notify_job(application: Application) -> None:
    """
    每日通知排程的實際執行函式。
    執行時才從 application.bot 取得 Bot 實例，確保 Bot 已完成初始化。

    參數：
        application: PTB Application 實例，由 start_scheduler 透過 partial 綁定傳入。
                     執行時再取 application.bot，避免 post_init 階段 bot 尚未初始化
                     導致 'ExtBot is not properly initialized' 的問題。
    """
    bot = application.bot
    try:
        products = await fetch_all_products_today()
    except Exception as e:
        logger.error(f"通知排程：取得商品資料失敗：{e}")
        return

    await send_notifications(products, bot=bot)


def schedule_scrape_jobs(scheduler: AsyncIOScheduler) -> None:
    """每小時第 SCRAPE_MINUTE 分執行一次爬蟲。"""
    scrape_minute = SCRAPE_MINUTE.default
    scheduler.add_job(
        scrape_job,
        CronTrigger(minute=scrape_minute),
        misfire_grace_time=60,
    )
    logger.info(f"爬蟲排程設定：每小時第 {scrape_minute} 分執行。")


def schedule_notify_jobs(scheduler: AsyncIOScheduler, application: Application) -> None:
    """
    每日 NOTIFY_HOUR:NOTIFY_MINUTE 取得商品資料並發送通知。

    參數：
        application: PTB Application 實例，執行時再取 application.bot，
                     確保 Bot 已完成初始化後才存取。
    """
    notify_hour   = NOTIFY_HOUR.default
    notify_minute = NOTIFY_MINUTE.default
    scheduler.add_job(
        functools.partial(_notify_job, application=application),
        CronTrigger(hour=notify_hour, minute=notify_minute),
        misfire_grace_time=60,
    )
    logger.info(f"通知排程設定：每日 {notify_hour:02d}:{notify_minute:02d} 執行。")


def start_scheduler(application: Application) -> AsyncIOScheduler:
    """
    初始化、設定並啟動排程器，回傳排程器實例。

    參數：
        application: PTB Application 實例，供通知排程延遲取得已初始化的 Bot。
    """
    scheduler = AsyncIOScheduler()
    schedule_scrape_jobs(scheduler)
    schedule_notify_jobs(scheduler, application=application)
    scheduler.start()
    return scheduler