"""
跨模組共用的工具函式。
避免在 service / handler 層重複定義相同的型別轉換邏輯。
"""

from typing import Any, Optional

from config.logger import setup_logger

logger = setup_logger("helpers")


def safe_int(value: Any) -> Optional[int]:
    """
    將值轉換為 int，無法轉換時回傳 None。

    回傳 None 而非 0，讓呼叫端能區分「真實的零值」與「缺值/轉換失敗」，
    避免將缺少的 price 或 countdown 靜默變成 0 而掩蓋資料問題。

    字串處理規則：
      - 允許移除貨幣符號（$）、千分位逗號（,）與前後空白，這屬於正常格式。
    """
    if value is None:
        return None
    try:
        if isinstance(value, str):
            # 移除合法的格式字元：貨幣符號、千分位逗號、空白
            clean = value.strip().lstrip("$").replace(",", "")
            if not clean:
                return None
            check = clean.lstrip("-")
            if not check.isdigit():
                logger.warning(f"safe_int 收到非預期格式的值：{value!r}")
                return None
            return int(clean)
        return int(value)
    except (ValueError, TypeError):
        return None


def format_datetime(dt) -> Optional[str]:
    """將 datetime 物件格式化為字串，若為 None 則直接回傳 None。"""
    return dt.strftime("%Y-%m-%d %H:%M:%S") if dt else None