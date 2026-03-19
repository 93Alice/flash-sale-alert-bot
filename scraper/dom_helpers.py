"""
使用 Playwright async API 從 DOM 元素中擷取資訊的工具函式。
"""

import re
from datetime import datetime
from typing import Any, Dict, List, Optional


async def get_mental_blocks(page) -> List[Any]:
    """取得頁面上所有商品容器區塊（div.MENTAL）。"""
    return await page.query_selector_all("div.MENTAL")


async def get_products_from_block(block) -> List[Any]:
    """從容器區塊中取得所有個別商品元素（li.box1）。"""
    return await block.query_selector_all("ul.product_Area li.box1")


async def extract_purchase_time(block) -> str:
    """擷取購買時段文字（例如：'12/01 15:00 ~ 12/02 15:00'）。"""
    period = await block.query_selector("div.dateTime div.period span")
    if period:
        return await period.inner_text()
    return ""


async def extract_product_info(product_element, purchase_time: str) -> Optional[Dict[str, Any]]:
    """
    擷取單一商品元素的詳細資訊。
    若缺少關鍵欄位（i_code），則回傳 None。
    """
    # 1. 商品 ID（i_code）— 必要欄位
    link_element = await product_element.query_selector('a[id^="gdsHref_1"]')
    i_code = None
    if link_element:
        href = await link_element.get_attribute("href")
        if href:
            match = re.search(r"i_code=(\d+)", href)
            if match:
                i_code = match.group(1)

    if not i_code:
        return None

    # 2. 基本資訊
    image = None
    image_elem = await product_element.query_selector("img#nowPImg_1")
    if image_elem:
        src = await image_elem.get_attribute("src")
        image = src.strip() if src else None

    brand = None
    brand_elem = await product_element.query_selector("div.brand")
    if brand_elem:
        brand = (await brand_elem.inner_text()).strip()

    product_name = None
    name_elem = await product_element.query_selector("div.brand2")
    if name_elem:
        product_name = (await name_elem.inner_text()).strip()

    # 3. 數值資料 — 以原始字串回傳，型別轉換由 product_service 的 safe_int 處理
    countdown = None
    countdown_elem = await product_element.query_selector("div.last #gdsStock_1")
    if countdown_elem:
        countdown = (await countdown_elem.inner_text()).strip()

    price_raw = None
    price_elem = await product_element.query_selector("div.price")
    if price_elem:
        price_raw = (await price_elem.inner_text()).strip()

    # 4. 購買時段解析
    purchase_start_time = None
    purchase_end_time = None
    try:
        if purchase_time and "~" in purchase_time:
            start_str, end_str = purchase_time.split("~")
            current_year = datetime.now().year
            purchase_start_time = datetime.strptime(start_str.strip(), "%m/%d %H:%M").replace(year=current_year)
            purchase_end_time = datetime.strptime(end_str.strip(), "%m/%d %H:%M").replace(year=current_year)
    except ValueError:
        pass  # 缺少時間的資料由呼叫端透過驗證過濾

    product_info_block = f"{purchase_start_time}|{purchase_end_time}|{brand}|{product_name}"

    return {
        "id": i_code,
        "product_info_block": product_info_block,
        "image": image,
        "brand": brand,
        "product_name": product_name,
        "price": price_raw,
        "purchase_start_time": purchase_start_time,
        "purchase_end_time": purchase_end_time,
        "countdown": countdown,
    }


async def extract_categories(page) -> List[str]:
    """從頁面導覽列中擷取分類清單。"""
    container = await page.query_selector("div#bt_996_layout div.navcontent_list ul#toothUl")
    categories = []
    if container:
        items = await container.query_selector_all("li.FBGO")
        for item in items:
            text = await item.inner_text()
            categories.append(text)
    return categories