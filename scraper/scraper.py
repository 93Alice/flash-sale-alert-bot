"""
從網站爬取限時搶購商品資料，並透過服務層寫入資料庫。

分類擷取邏輯在 scraper/category_scraper.py，
主流程只負責頁面導航、DOM 解析與資料庫寫入。
"""

import asyncio
from playwright.async_api import Browser, Page, BrowserContext, async_playwright

from scraper.scraper_process import classify_scraped_products
from scraper.category_scraper import fetch_categories_for_products
from services.product_service import (
    fetch_existing_product_blocks,
    fetch_products_missing_category,
    save_new_product,
    save_updated_product,
)
from config.logger import setup_logger

logger = setup_logger("scraper")


# ---------------------------------------------------------------------------
# 批次商品處理
# ---------------------------------------------------------------------------

async def _process_and_save(products: list, browser: Browser, operation_type: str) -> None:
    """
    批次取得分類後，依 operation_type 執行新增或更新。

    參數：
        operation_type: "insert" 新增商品；"update" 更新分類。
    """
    if not products:
        return

    enriched = await fetch_categories_for_products(products, browser)

    for product in enriched:
        try:
            if operation_type == "insert":
                await save_new_product(product)
                logger.info(f"新增成功：{product['id']}")
            elif operation_type == "update":
                await save_updated_product(product)
                logger.info(f"分類更新成功：{product['id']}")
        except Exception as e:
            logger.error(f"資料庫操作失敗，商品 {product.get('id')}：{e}")


# ---------------------------------------------------------------------------
# 私有輔助函式
# ---------------------------------------------------------------------------

async def _navigate_to_limited_sales(page: Page) -> None:
    """從首頁導航至限時搶購頁面。"""
    logger.info("嘗試導航至限時搶購頁面...")
    try:
        await page.click("text=限時搶購", timeout=5000)
        logger.info("點擊「限時搶購」成功。")
    except Exception:
        logger.warning("連結點擊失敗，改以 href 屬性定位...")
        await page.click('a[href*="cmmedm.jsp"]', timeout=5000)
        logger.info("以 href 屬性點擊「限時搶購」成功。")

    logger.info("等待商品列表載入...")
    await page.wait_for_selector("div.MENTAL", timeout=15000)
    logger.info("商品列表載入成功。")


async def _scrape_page(browser: Browser) -> dict:
    """建立新的 context、取得既有 blocks，並擷取限時搶購資料。"""
    context: BrowserContext = await browser.new_context()
    try:
        page = await context.new_page()
        await page.goto("https://www.momoshop.com.tw/main/Main.jsp", timeout=60000)
        await page.wait_for_load_state("networkidle")

        await _navigate_to_limited_sales(page)
        await page.wait_for_load_state("networkidle")

        existing_blocks_set = await fetch_existing_product_blocks()
        data = await classify_scraped_products(page, existing_blocks_set)
        logger.info(f"爬取完成。待新增：{len(data['toInsert'])} 筆，待更新：{len(data['toUpdate'])} 筆")

        if not data["toInsert"] and not data["toUpdate"]:
            logger.warning("導航成功但未抓到任何商品，請確認頁面結構是否有異動。")

        return data
    finally:
        await context.close()


async def _insert_new_products(data: dict, browser: Browser) -> None:
    """新增尚未存在於資料庫的商品（含分類擷取）。"""
    await _process_and_save(data["toInsert"], browser, "insert")


async def _update_existing_products(data: dict) -> None:
    """更新已存在商品的價格與庫存（不重新取分類）。"""
    for product in data["toUpdate"]:
        await save_updated_product(product)
        logger.info(f"商品資訊更新完成：{product['id']}")


async def _backfill_missing_categories(browser: Browser) -> None:
    """補齊資料庫中仍缺少分類的商品。"""
    empty_cat_products = await fetch_products_missing_category()
    if empty_cat_products:
        logger.info(f"發現 {len(empty_cat_products)} 筆商品無分類，重新嘗試取得分類。")
        await _process_and_save(empty_cat_products, browser, "update")


async def _write_to_db(data: dict, browser: Browser) -> None:
    """
    將爬取結果寫入資料庫，依序執行：
      1. 新增尚未存在的商品（含分類擷取）
      2. 更新已存在商品的價格與庫存
      3. 補齊資料庫中仍缺少分類的商品
    """
    await _insert_new_products(data, browser)
    await _update_existing_products(data)
    await _backfill_missing_categories(browser)


# ---------------------------------------------------------------------------
# 主爬蟲流程
# ---------------------------------------------------------------------------

async def fetch_limited_sales_products(max_retries: int = 3) -> None:
    """主爬蟲流程，失敗時最多重試 max_retries 次。"""
    async with async_playwright() as playwright:
        for attempt in range(1, max_retries + 1):
            browser = None
            try:
                logger.info(f"開始爬取（第 {attempt}/{max_retries} 次）...")
                browser = await playwright.chromium.launch(headless=True)
                data = await _scrape_page(browser)
                await _write_to_db(data, browser)
                return

            except Exception as e:
                logger.error(f"爬取錯誤：{e}。重試 {attempt}/{max_retries}")
                await asyncio.sleep(5)
            finally:
                if browser:
                    try:
                        await browser.close()
                    except Exception:
                        pass

        logger.error("已達最大重試次數，爬取失敗。")


async def scrape_job() -> None:
    """排程器呼叫的爬蟲入口點。"""
    await fetch_limited_sales_products()
    logger.info("爬取任務結束。")