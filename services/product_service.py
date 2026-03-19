"""
服務層：介於 bot/sender/scraper 層與資料庫層之間。
提供穩定的 API 介面，讓上層元件不需直接 import database 模組。

職責：
  - 資料型別轉換（委派給 utils.helpers）
  - 將 asyncpg Record 轉為具型別的 dict
  - 所有 SQL 操作委派給 product_repository
  - 若未來資料來源變更（如快取、外部 API），只需修改此檔案
"""

from datetime import date
from typing import Any, Dict, List, Optional, Set

from database.product_repository import (
    fetch_all_product_info_blocks,
    fetch_products_today,
    fetch_products_with_empty_category,
    fetch_all_categories as repo_fetch_all_categories,
    fetch_products_by_category as repo_fetch_products_by_category,
    insert_product,
    update_product,
)
from utils.helpers import safe_int, format_datetime
from config.logger import setup_logger

logger = setup_logger("product_service")


# ---------------------------------------------------------------------------
# 讀取 API（供 bot / sender 層呼叫）
# ---------------------------------------------------------------------------

async def fetch_all_categories() -> List[str]:
    """回傳所有可用的商品分類。"""
    rows = await repo_fetch_all_categories()
    return [row["category"] for row in rows]


async def fetch_all_products_today(target_date: Optional[date] = None) -> List[Dict]:
    """
    回傳指定日期的所有特價商品。

    參數：
        target_date: 查詢日期，預設為 None（表示今日）。
                     傳入明確日期可用於測試或查詢歷史資料。
    """
    rows = await fetch_products_today(target_date)
    return [
        {
            "id": row["id"],
            "product_name": row["product_name"],
            "brand": row["brand"],
            "image_url": row["image_url"],
            "price": row["price"],
            "countdown": row["countdown"],
            "purchase_start_time": format_datetime(row["purchase_start_time"]),
            "purchase_end_time": format_datetime(row["purchase_end_time"]),
        }
        for row in rows
    ]


async def fetch_products_by_category(
    category: str,
    target_date: Optional[date] = None,
) -> List[Dict]:
    """
    回傳符合指定分類的商品。

    參數：
        category: 分類名稱（支援部分比對）。
        target_date: 查詢日期，預設為 None（表示今日）。
                     傳入明確日期可用於測試或查詢歷史資料。
    """
    rows = await repo_fetch_products_by_category(category, target_date)
    return [
        {
            "id": row["id"],
            "product_name": row["product_name"],
            "brand": row["brand"],
            "image_url": row["image_url"],
            "price": row["price"],
            "countdown": row["countdown"],
            "purchase_start_time": format_datetime(row["purchase_start_time"]),
            "purchase_end_time": format_datetime(row["purchase_end_time"]),
        }
        for row in rows
    ]


# ---------------------------------------------------------------------------
# 寫入 API（供 scraper 層呼叫）
# ---------------------------------------------------------------------------

async def fetch_existing_product_blocks() -> Set[str]:
    """
    回傳所有現有 product_info_block 值的集合。
    用於批次記憶體比對，避免 N+1 查詢問題。
    """
    return await fetch_all_product_info_blocks()


async def fetch_products_missing_category() -> List[Dict]:
    """回傳尚未設定分類的商品清單（僅包含 id 與 product_info_block）。"""
    rows = await fetch_products_with_empty_category()
    return [{"id": row["id"], "product_info_block": row["product_info_block"]} for row in rows]


async def save_new_product(product_info: Dict[str, Any]) -> None:
    """
    新增一筆商品資料（含分類）。
    將爬蟲取得的原始字串轉換為正確型別後，再傳入 repository 層。
    """
    await insert_product(
        product_id=safe_int(product_info["id"]),
        product_info_block=product_info["product_info_block"],
        product_name=product_info.get("product_name"),
        brand=product_info.get("brand"),
        image_url=product_info.get("image"),
        price=safe_int(product_info.get("price")),
        purchase_start_time=product_info.get("purchase_start_time"),
        purchase_end_time=product_info.get("purchase_end_time"),
        countdown=safe_int(product_info.get("countdown")),
        category=", ".join(product_info.get("categories", ["其他"])),
    )


async def save_updated_product(product_info: Dict[str, Any]) -> None:
    """
    更新既有商品的價格、庫存或分類。
    僅更新 dict 中存在的欄位。
    """
    product_info_block = product_info.get("product_info_block")
    if not product_info_block:
        logger.warning("save_updated_product 缺少 product_info_block，略過此筆。")
        return

    await update_product(
        product_info_block,
        price=safe_int(product_info["price"]) if "price" in product_info else None,
        countdown=safe_int(product_info["countdown"]) if "countdown" in product_info else None,
        category=", ".join(product_info["categories"]) if product_info.get("categories") else None,
    )