"""
將爬蟲取得的原始 DOM 資料分類為「待新增」與「待更新」兩個列表。

此模組僅負責 DOM 解析與資料分類，不依賴任何 service 或 database 層。
existing_blocks 由呼叫端（scraper.py）傳入。
"""

from typing import Set

from scraper.dom_helpers import (
    extract_product_info,
    get_mental_blocks,
    extract_purchase_time,
    get_products_from_block,
)


async def classify_scraped_products(page, existing_blocks_set: Set[str]) -> dict:
    """
    從網頁擷取商品資訊，並依 existing_blocks_set 分類為新增或更新。

    參數：
        page: Playwright Page 物件。
        existing_blocks_set: 資料庫中現有的 product_info_block 集合，由呼叫端提供。

    回傳：
        包含 'toInsert' 與 'toUpdate' 兩個 key 的 dict，各為商品 dict 列表。
    """
    products_insert = []
    product_update = []

    mental_blocks = await get_mental_blocks(page)

    for block in mental_blocks:
        purchase_time = await extract_purchase_time(block)
        products = await get_products_from_block(block)

        for product_element in products:
            product_info = await extract_product_info(product_element, purchase_time)

            if not product_info or not product_info.get("id"):
                continue

            if not product_info.get("purchase_start_time") or not product_info.get("purchase_end_time"):
                continue

            if product_info["product_info_block"] in existing_blocks_set:
                product_update.append(product_info)
            else:
                products_insert.append(product_info)

    return {
        "toInsert": products_insert,
        "toUpdate": product_update,
    }