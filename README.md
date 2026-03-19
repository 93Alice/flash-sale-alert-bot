# 限時搶購通知機器人

一個整合 Telegram Bot、自動爬蟲與 Email 通知的特價商品查詢系統，專為 momo 購物網站的限時搶購商品設計。

---

## 功能概述

- **Telegram Bot 查詢**：使用者可透過 Bot 指令查詢當日特價商品，支援依類別篩選。
- **自動爬蟲**：定時爬取 momo 網站限時搶購頁面，自動解析並儲存商品資訊。
- **每日通知**：每日定時透過 Telegram 與 Email 主動發送當日特價商品資訊。
- **分類補齊**：自動偵測並補齊尚未設定分類的商品。

---

## 專案架構

```
.
├── main.py                         # 應用程式進入點
├── bot/
│   └── telegram_bot.py             # Telegram Bot 指令與訊息處理器
├── config/
│   ├── config.py                   # 環境變數讀取
│   ├── constants.py                # 常數定義（DB、Email、Telegram、商品欄位）
│   ├── logger.py                   # 標準化 Logger 設定
│   └── scheduler_config.py         # 排程器 Cron 設定
├── database/
│   ├── db_connection.py            # asyncpg 非同步連線池管理
│   └── product_repository.py       # products 資料表的 CRUD 操作
├── jobs/
│   └── schedule_job.py             # APScheduler 排程任務定義
├── messages/
│   ├── email_formatter.py          # 商品資料格式化為 Email HTML
│   ├── email_sender.py             # Gmail SMTP 發送邏輯
│   ├── notification_manager.py     # 統一協調各通知管道
│   ├── telegram_formatter.py       # 商品資料格式化為 Telegram HTML
│   └── telegram_sender.py          # Telegram Bot API 發送邏輯
├── scraper/
│   ├── category_scraper.py         # 商品分類擷取（Playwright）
│   ├── dom_helpers.py              # DOM 元素擷取工具函式
│   ├── scraper.py                  # 主爬蟲流程
│   └── scraper_process.py          # 爬蟲資料分類（新增 vs 更新）
├── services/
│   └── product_service.py          # 服務層（型別轉換、對外 API）
└── utils/
    └── helpers.py                  # 共用工具函式（型別轉換、時間格式化）
```

---

## 系統需求

- Python 3.10+
- PostgreSQL 資料庫
- Playwright（Chromium）
- Gmail 帳號（用於 Email 通知）
- Telegram Bot Token 與 Chat ID

---

## 環境變數設定

在專案根目錄建立 `.env` 檔案，填入以下變數：

```env
# 資料庫
DB_NAME=your_db_name
DB_USER=your_db_user
DB_PASSWORD=your_db_password
DB_HOST=your_db_host
DB_PORT=5432

# Email
EMAIL_ACCOUNT=your_gmail@gmail.com
EMAIL_PASSWORD=your_app_password
RECEIVER_EMAIL=receiver@example.com

# Telegram
TELEGRAM_API_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id

```

---

## 安裝與啟動

**1. 安裝相依套件**

```bash
pip install -r requirements.txt
playwright install chromium
```

**2. 設定環境變數**

建立 `.env` 並填入上述所有必要變數。

**3. 啟動應用程式**

```bash
python main.py
```

---

## Telegram Bot 指令

| 指令           | 說明                             |
| -------------- | -------------------------------- |
| `/start`       | 顯示歡迎訊息與快捷鍵盤           |
| `/about`       | 顯示機器人功能說明               |
| `/categories`  | 顯示商品分類選單，點選後篩選商品 |
| `/all`         | 顯示今日所有特價商品             |
| 文字（類別名） | 直接輸入類別名稱可篩選商品       |

> 機器人每天 **00:00** 會主動發送當日商品資訊（時間可透過環境變數調整）。

---

## 排程任務

| 任務     | 執行時間           |
| -------- | ------------------ |
| 爬蟲     | 每小時第 50 分執行 |
| 每日通知 | 每日 00:00 執行    |

排程時間直接定義於 `config/scheduler_config.py`，若需調整請直接修改該檔案的常數值。排程器使用 APScheduler 的 `AsyncIOScheduler`，與 Telegram Bot 共用同一 event loop。

---

## 通知管道

通知透過 `notification_manager.py` 統一分發，目前支援兩個管道：

- **Telegram**：將商品清單以 HTML 格式分批發送至指定聊天室。
- **Email**：將商品清單以 HTML 格式透過 Gmail SMTP 發送。

新增通知管道時，只需實作對應的 sender 函式並加入 `_SENDER_REGISTRY` 清單。

---

## 爬蟲流程說明

1. 使用 Playwright（Chromium headless）前往 momo 首頁，導航至限時搶購頁面。
2. 解析頁面上所有商品區塊（`div.MENTAL`），擷取商品 ID、名稱、品牌、圖片、價格、庫存與購買時段。
3. 與資料庫中現有的 `product_info_block` 批次比對，分類為「待新增」或「待更新」。
4. 對待新增商品，另開獨立 context 前往商品頁面，從麵包屑導覽列擷取分類資訊（最大並行數：5）。
5. 寫入或更新資料庫，並補齊仍缺少分類的既有商品。
6. 爬取失敗時最多重試 3 次，每次間隔 5 秒。

---

## 架構設計說明

- **分層架構**：`bot` / `scraper` / `jobs` 層不直接存取資料庫，一律透過 `services/product_service.py` 服務層。
- **非同步設計**：全程使用 `asyncpg` 非同步連線池，無需 `asyncio.to_thread` 包裝 SQL 操作（Email SMTP 除外）。
- **開放封閉原則**：通知管道透過 `_SENDER_REGISTRY` 擴充，核心分發邏輯 `_dispatch()` 不需修改。
- **N+1 查詢防護**：爬蟲開始前一次性查出所有 `product_info_block`，在記憶體中批次比對，避免對每筆商品各發一次查詢。
