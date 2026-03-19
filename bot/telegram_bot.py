"""
Telegram Bot 的指令與訊息處理器。
所有處理器透過 get_bot_handlers() 在 main.py 中統一註冊。
"""

from telegram import Update, ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove
from telegram.ext import (
    BaseHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from messages.telegram_formatter import format_telegram_message
from services.product_service import (
    fetch_all_categories,
    fetch_all_products_today,
    fetch_products_by_category,
)


# ---------------------------------------------------------------------------
# 指令處理器
# ---------------------------------------------------------------------------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/start 指令：顯示歡迎訊息與快捷鍵盤。"""
    keyboard = [
        [KeyboardButton("/start")],
        [KeyboardButton("/about")],
        [KeyboardButton("/categories")],
    ]
    await update.message.reply_text(
        (
            "歡迎使用 <b>特價查詢機器人</b>！\n\n"
            "請直接點擊選單按鈕或選擇以下指令：\n"
            "/about - 關於機器人\n"
            "/categories - 選擇類別\n"
            "/all - 所有商品"
        ),
        parse_mode="HTML",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
    )


async def about_bot(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/about 指令：顯示機器人功能說明。"""
    await update.message.reply_text(
        (
            "這是一個 <b>特價查詢機器人</b>，提供商品特價資訊查詢功能！\n\n"
            "目前支持以下功能：\n"
            "1. <b>查詢商品類別</b>\n"
            "   ● 使用 /categories 或選單，選擇不同商品類別進行查詢。\n"
            "2. <b>查詢搶購商品</b>\n"
            "   ● 根據選擇的類別，顯示符合條件的商品資訊。\n"
            "3. <b>查詢所有商品</b>\n"
            "   ● 直接輸入 /all ，查看當日所有商品的特價資訊\n\n"
            "<i>機器人每天 <b>00:00</b> 會主動發送當日的商品資訊\n\n</i>"
            "<i>此資料非即時性更新，若有與官網不符請依照官網為準。祝您使用愉快！</i>"
        ),
        parse_mode="HTML",
        reply_markup=ReplyKeyboardRemove(),
    )


async def categories(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/categories 指令：顯示商品分類選單。"""
    categories_list = await fetch_all_categories()

    if not categories_list:
        await update.message.reply_text("目前沒有可用的類別。")
        return

    keyboard = [[KeyboardButton(c)] for c in categories_list]
    keyboard.append([KeyboardButton("全部")])

    await update.message.reply_text(
        "請選擇一個類別：",
        reply_markup=ReplyKeyboardMarkup(keyboard, resize_keyboard=True),
    )


async def all_products(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/all 指令：顯示今日所有商品。"""
    products = await fetch_all_products_today()

    if not products:
        await update.message.reply_text("今天沒有任何商品資訊。")
        return

    for message in format_telegram_message(products):
        await update.message.reply_text(text=message, parse_mode="HTML")


async def handle_category_selection(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """處理使用者選擇分類的文字輸入。"""
    selected_category = update.message.text

    if selected_category == "全部":
        products = await fetch_all_products_today()
    else:
        products = await fetch_products_by_category(selected_category)

    if not products:
        await update.message.reply_text(
            f"「{selected_category}」不是有效的商品類別，或該類別今日無特價商品。"
        )
        return

    for message in format_telegram_message(products):
        await update.message.reply_text(text=message, parse_mode="HTML")


# ---------------------------------------------------------------------------
# 處理器註冊
# ---------------------------------------------------------------------------

def get_bot_handlers() -> list[BaseHandler]:
    """回傳所有設定好的處理器，供 main.py 統一註冊。"""
    return [
        CommandHandler("start", start),
        CommandHandler("about", about_bot),
        CommandHandler("categories", categories),
        CommandHandler("all", all_products),
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_category_selection),
    ]