"""
集中定義資料庫、Email、商品資料表、Telegram 與排程器的設定常數。
"""

from enum import Enum


class DatabaseConfig(Enum):
    """資料庫連線設定。"""
    DB_NAME = "DB_NAME"
    DB_USER = "DB_USER"
    DB_PASSWORD = "DB_PASSWORD"
    DB_HOST = "DB_HOST"
    DB_PORT = "DB_PORT"


class EmailConfig(Enum):
    """Email 寄送設定。"""
    EMAIL_ACCOUNT = "EMAIL_ACCOUNT"
    EMAIL_PASSWORD = "EMAIL_PASSWORD"
    RECEIVER_EMAIL = "RECEIVER_EMAIL"


class ProductTable(Enum):
    """products 資料表的欄位名稱。"""
    TABLE_NAME = "products"
    ID = "id"
    PRODUCT_INFO_BLOCK = "product_info_block"
    PRODUCT_NAME = "product_name"
    BRAND = "brand"
    IMAGE_URL = "image_url"
    PRICE = "price"
    PURCHASE_START_TIME = "purchase_start_time"
    PURCHASE_END_TIME = "purchase_end_time"
    LAST_UPDATED = "last_updated"
    COUNTDOWN = "countdown"
    ORIGINAL_COUNT = "original_count"
    CATEGORY = "category"


class TelegramConfig(Enum):
    """Telegram Bot 設定。"""
    TELEGRAM_API_TOKEN = "TELEGRAM_API_TOKEN"
    TELEGRAM_CHAT_ID = "TELEGRAM_CHAT_ID"