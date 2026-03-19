"""
負責為單一商品或批次商品擷取分類資訊。

此模組與主爬蟲流程（scraper.py）完全解耦：
  - 只依賴 dom_helpers.extract_categories 與 Playwright Browser
  - 不依賴 product_service 或任何資料庫層
  - 若未來改為 API 取分類，只需修改此檔案
"""

import asyncio
import random
from typing import List

from playwright.async_api import Browser

from scraper.dom_helpers import extract_categories
from config.logger import setup_logger

logger = setup_logger("category_scraper")

SEMAPHORE_LIMIT = 5
MOMO_PRODUCT_URL = "https://www.momoshop.com.tw/goods/GoodsDetail.jsp?i_code={i_code}"


async def fetch_category_for_product(
    product_info: dict,
    browser: Browser,
    semaphore: asyncio.Semaphore,
) -> dict:
    """
    為單一商品開啟新 context，擷取其分類資訊後回傳更新後的 dict。

    semaphore 由呼叫端（fetch_categories_for_products）在同一 event loop 中建立並傳入，
    避免跨 event loop 共用的問題（例如 pytest-asyncio 測試環境）。

    成功時設定 product_info["categories"]；失敗時設定為空列表。
    呼叫端應自行決定空列表的處理方式（例如填入預設值「其他」）。
    """
    async with semaphore:
        context = None
        try:
            await asyncio.sleep(random.uniform(0.5, 1.5))
            context = await browser.new_context()
            page = await context.new_page()

            url = MOMO_PRODUCT_URL.format(i_code=product_info["id"])
            await page.goto(url, timeout=30000)

            categories = await extract_categories(page)
            product_info["categories"] = categories if categories else ["其他"]
            return product_info

        except Exception as e:
            logger.error(f"取得商品 {product_info.get('id')} 分類失敗：{e}")
            product_info["categories"] = []
            return product_info
        finally:
            if context:
                try:
                    await context.close()
                except Exception:
                    pass


async def fetch_categories_for_products(products: List[dict], browser: Browser) -> List[dict]:
    """
    批次為商品列表擷取分類，並發並行執行（受 semaphore 限制）。

    Semaphore 在此函式內建立，確保每次呼叫都綁定至當前的 event loop，
    不會因模組層級的全域 Semaphore 跨 loop 共用而引發錯誤。

    回傳：已填入 categories 欄位的商品 dict 列表（例外結果會被過濾掉）。
    """
    if not products:
        return []

    semaphore = asyncio.Semaphore(SEMAPHORE_LIMIT)
    tasks = [fetch_category_for_product(p, browser, semaphore) for p in products]
    results = await asyncio.gather(*tasks, return_exceptions=True)

    valid = []
    for res in results:
        if isinstance(res, dict):
            valid.append(res)
        else:
            logger.error(f"分類擷取任務發生非預期例外：{res}")
    return valid
