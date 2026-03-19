import os
from dotenv import load_dotenv
from typing import Optional

load_dotenv()

def get_env_var(var_name: str, default: Optional[str] = None) -> str:
    """
    取得環境變數的值。若必要變數未設定且無預設值，則拋出例外。
    """
    value = os.getenv(var_name, default)
    if value is None:
        raise ValueError(f"環境變數 '{var_name}' 尚未設定。")
    return value