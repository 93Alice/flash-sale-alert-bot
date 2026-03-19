"""
統一協調各通知管道（Email、Telegram）的發送流程。

職責：
  - 接收已準備好的商品資料，格式化並分發給各通知管道
  - 不負責資料取得，由排程任務統一處理

擴充新管道時，只需實作對應的 sender 函式並加入 _SENDER_REGISTRY，
不需修改 _dispatch() 的核心邏輯（符合開放封閉原則）。

Sender 函式簽章規範：
    async def sender(products: List[Dict], **kwargs) -> None
"""

from typing import Callable, Coroutine, Dict, List, Any
from telegram import Bot

from config.logger import setup_logger
from messages.email_formatter import format_email_message
from messages.telegram_formatter import format_telegram_message
from messages.email_sender import send_email
from messages.telegram_sender import send_telegram

logger = setup_logger("notification_manager")

# ---------------------------------------------------------------------------
# 型別別名
# ---------------------------------------------------------------------------

SenderFunc = Callable[..., Coroutine[Any, Any, None]]


# ---------------------------------------------------------------------------
# 個別管道的 sender 函式
# ---------------------------------------------------------------------------

async def _send_email_notification(products: List[Dict], **_) -> None:
    """格式化商品資料並透過 Email 發送。"""
    body = format_email_message(products)
    await send_email("特價商品資訊", body)


async def _send_telegram_notification(products: List[Dict], bot: Bot, **_) -> None:
    """格式化商品資料並透過 Telegram 發送。"""
    messages = format_telegram_message(products)
    await send_telegram(messages, bot=bot)


# ---------------------------------------------------------------------------
# Sender Registry
# 新增通知管道時，只需在此列表加入對應的 sender 函式即可。
# ---------------------------------------------------------------------------

_SENDER_REGISTRY: list[SenderFunc] = [
    _send_email_notification,
    _send_telegram_notification,
]


# ---------------------------------------------------------------------------
# 核心分發邏輯
# ---------------------------------------------------------------------------

async def _dispatch(products: List[Dict], bot: Bot) -> None:
    """
    將商品資料分發至 _SENDER_REGISTRY 中所有已註冊的通知管道。
    各管道獨立捕捉例外，單一管道失敗不影響其他管道。
    """
    for sender in _SENDER_REGISTRY:
        try:
            await sender(products, bot=bot)
        except Exception as e:
            logger.error(f"通知管道 [{sender.__name__}] 發送失敗：{e}")


async def send_notifications(products: List[Dict], bot: Bot) -> None:
    """
    接收商品資料並透過所有已註冊的通知管道發送。

    參數：
        products: 已由呼叫端（排程任務）取得的商品 dict 列表。
                  若為空列表，則略過發送流程。
        bot: Telegram Bot 實例，由 main.py 透過 Application.bot 傳入，
             以共用同一個 HTTP session，避免跨 event loop 問題。
    """
    if not products:
        logger.info("今日無商品需通知。")
        return

    logger.info(f"開始通知流程，共 {len(products)} 筆商品...")
    await _dispatch(products, bot=bot)
    logger.info("通知流程結束。")