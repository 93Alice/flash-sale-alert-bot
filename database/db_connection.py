"""
使用 asyncpg 管理原生非同步連線池。
全程非同步，無需 asyncio.to_thread 包裝，適合高並發場景。
"""

import asyncpg
from config.constants import DatabaseConfig
from config.config import get_env_var
from config.logger import setup_logger

logger = setup_logger("db_connection")


class DatabasePool:
    _pool: asyncpg.Pool | None = None

    @classmethod
    async def initialize(cls) -> None:
        """初始化非同步連線池（最小 1 條、最大 20 條連線）。"""
        if cls._pool is None:
            try:
                cls._pool = await asyncpg.create_pool(
                    database=get_env_var(DatabaseConfig.DB_NAME.value),
                    user=get_env_var(DatabaseConfig.DB_USER.value),
                    password=get_env_var(DatabaseConfig.DB_PASSWORD.value),
                    host=get_env_var(DatabaseConfig.DB_HOST.value),
                    port=get_env_var(DatabaseConfig.DB_PORT.value),
                    min_size=1,
                    max_size=20,
                )
                logger.info("資料庫連線池建立完成（asyncpg）。")
            except Exception as e:
                logger.error(f"建立連線池失敗：{e}")
                raise

    @classmethod
    async def close_all(cls) -> None:
        """關閉所有連線並釋放連線池資源。"""
        if cls._pool:
            await cls._pool.close()
            cls._pool = None
            logger.info("資料庫連線池已關閉。")

    @classmethod
    def get_pool(cls) -> asyncpg.Pool:
        """取得連線池實例；若未初始化則拋出例外。"""
        if cls._pool is None:
            raise RuntimeError("資料庫連線池尚未初始化，請先呼叫 DatabasePool.initialize()。")
        return cls._pool
