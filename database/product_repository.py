"""
products 資料表的底層 CRUD 操作。
所有函式僅封裝 SQL，不包含任何業務邏輯。
使用 asyncpg 原生非同步連線池，無需 asyncio.to_thread 包裝。
"""

from datetime import date, datetime
from typing import Any, List, Optional, Set

from database.db_connection import DatabasePool
from config.constants import ProductTable
from config.logger import setup_logger

logger = setup_logger("product_repository")

T = ProductTable  # 縮短引用長度


# ---------------------------------------------------------------------------
# 讀取操作
# ---------------------------------------------------------------------------

async def fetch_all_product_info_blocks() -> Set[str]:
    """回傳資料庫中所有 product_info_block 值的集合，供批次比對使用。"""
    query = f'SELECT "{T.PRODUCT_INFO_BLOCK.value}" FROM "{T.TABLE_NAME.value}";'
    pool = DatabasePool.get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(query)
    return {row[0] for row in rows}


async def fetch_products_today(target_date: Optional[date] = None) -> List[Any]:
    """
    回傳指定日期購買期間截止的所有商品。

    參數：
        target_date: 查詢日期，預設為 None（表示資料庫的 CURRENT_DATE）。
                     傳入明確日期可用於測試或查詢歷史資料。
    """
    pool = DatabasePool.get_pool()
    date_clause = "CURRENT_DATE" if target_date is None else "$1"
    query = f"""
        SELECT DISTINCT ON ("{T.ID.value}")
            "{T.ID.value}", "{T.PRODUCT_NAME.value}", "{T.BRAND.value}",
            "{T.IMAGE_URL.value}", "{T.PRICE.value}",
            "{T.COUNTDOWN.value}", "{T.PURCHASE_START_TIME.value}",
            "{T.PURCHASE_END_TIME.value}"
        FROM "{T.TABLE_NAME.value}"
        WHERE DATE("{T.PURCHASE_END_TIME.value}") = {date_clause};
    """
    async with pool.acquire() as conn:
        rows = await conn.fetch(query) if target_date is None else await conn.fetch(query, target_date)
    return rows


async def fetch_products_with_empty_category() -> List[Any]:
    """回傳尚未設定分類的商品（id 與 product_info_block）。"""
    query = f"""
        SELECT "{T.ID.value}", "{T.PRODUCT_INFO_BLOCK.value}"
        FROM "{T.TABLE_NAME.value}"
        WHERE "{T.CATEGORY.value}" = '' OR "{T.CATEGORY.value}" IS NULL;
    """
    pool = DatabasePool.get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(query)
    return rows


async def fetch_all_categories() -> List[Any]:
    """回傳所有不重複且非空的分類名稱。"""
    query = f"""
        SELECT DISTINCT "{T.CATEGORY.value}"
        FROM "{T.TABLE_NAME.value}"
        WHERE "{T.CATEGORY.value}" IS NOT NULL AND "{T.CATEGORY.value}" != '';
    """
    pool = DatabasePool.get_pool()
    async with pool.acquire() as conn:
        rows = await conn.fetch(query)
    return rows


async def fetch_products_by_category(
    category: str,
    target_date: Optional[date] = None,
) -> List[Any]:
    """
    回傳符合指定分類的商品（使用部分 LIKE 比對）。

    參數：
        category: 分類名稱（支援部分比對）。
        target_date: 查詢日期，預設為 None（表示資料庫的 CURRENT_DATE）。
                     傳入明確日期可用於測試或查詢歷史資料。
    """
    pool = DatabasePool.get_pool()
    date_clause = "CURRENT_DATE" if target_date is None else "$2"
    query = f"""
        SELECT "{T.ID.value}", "{T.PRODUCT_NAME.value}", "{T.BRAND.value}",
               "{T.IMAGE_URL.value}", "{T.PRICE.value}",
               "{T.COUNTDOWN.value}", "{T.PURCHASE_START_TIME.value}",
               "{T.PURCHASE_END_TIME.value}"
        FROM "{T.TABLE_NAME.value}"
        WHERE "{T.CATEGORY.value}" LIKE $1
          AND DATE("{T.PURCHASE_END_TIME.value}") = {date_clause};
    """
    async with pool.acquire() as conn:
        args = (f"%{category}%",) if target_date is None else (f"%{category}%", target_date)
        rows = await conn.fetch(query, *args)
    return rows


# ---------------------------------------------------------------------------
# 寫入操作
# ---------------------------------------------------------------------------

async def insert_product(
    product_id: int,
    product_info_block: str,
    product_name: Optional[str],
    brand: Optional[str],
    image_url: Optional[str],
    price: int,
    purchase_start_time,
    purchase_end_time,
    countdown: int,
    category: str,
) -> None:
    """新增一筆商品資料，若發生衝突則靜默略過。"""
    query = f"""
        INSERT INTO "{T.TABLE_NAME.value}" (
            "{T.ID.value}", "{T.PRODUCT_INFO_BLOCK.value}", "{T.PRODUCT_NAME.value}",
            "{T.BRAND.value}", "{T.IMAGE_URL.value}", "{T.PRICE.value}",
            "{T.PURCHASE_START_TIME.value}", "{T.PURCHASE_END_TIME.value}",
            "{T.COUNTDOWN.value}", "{T.ORIGINAL_COUNT.value}",
            "{T.LAST_UPDATED.value}", "{T.CATEGORY.value}"
        )
        VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11, $12)
        ON CONFLICT ("{T.PRODUCT_INFO_BLOCK.value}") DO NOTHING;
    """
    pool = DatabasePool.get_pool()
    async with pool.acquire() as conn:
        await conn.execute(
            query,
            product_id, product_info_block, product_name,
            brand, image_url, price,
            purchase_start_time, purchase_end_time,
            countdown, countdown,  # original_count 初始值與 countdown 相同
            datetime.now(), category,
        )


async def update_product(
    product_info_block: str,
    *,
    price: Optional[int] = None,
    countdown: Optional[int] = None,
    category: Optional[str] = None,
) -> None:
    """部分更新商品資料，僅更新有傳入值的欄位。"""
    update_fields: list[str] = []
    update_values: list[Any] = []
    idx = 1  # asyncpg 使用 $1, $2, ... 的位置參數

    if category is not None:
        update_fields.append(f'"{T.CATEGORY.value}" = ${idx}')
        update_values.append(category)
        idx += 1

    if price is not None:
        update_fields.append(f'"{T.PRICE.value}" = ${idx}')
        update_values.append(price)
        idx += 1

    if countdown is not None:
        update_fields.append(f'"{T.COUNTDOWN.value}" = ${idx}')
        update_values.append(countdown)
        idx += 1

    update_fields.append(f'"{T.LAST_UPDATED.value}" = ${idx}')
    update_values.append(datetime.now())
    idx += 1

    if not update_fields:
        return

    query = f"""
        UPDATE "{T.TABLE_NAME.value}"
        SET {", ".join(update_fields)}
        WHERE "{T.PRODUCT_INFO_BLOCK.value}" = ${idx};
    """
    update_values.append(product_info_block)

    pool = DatabasePool.get_pool()
    async with pool.acquire() as conn:
        await conn.execute(query, *update_values)