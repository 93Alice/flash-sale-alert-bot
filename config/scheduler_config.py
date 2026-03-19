"""
排程器 Cron 設定。

排程時間直接定義於此檔案，若需調整請直接修改對應的常數值。
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class SchedulerEntry:
    """單一排程設定項目。"""
    default: int
    description: str


SCRAPE_MINUTE = SchedulerEntry(
    default=50,
    description="爬蟲每小時在第幾分執行",
)

NOTIFY_HOUR = SchedulerEntry(
    default=0,
    description="每日通知的整點小時（0 = 午夜）",
)

NOTIFY_MINUTE = SchedulerEntry(
    default=0,
    description="每日通知的分鐘",
)