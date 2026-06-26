"""应用配置管理 — 基于 pydantic-settings，自动从 .env 加载"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # --- Ollama ---
    ollama_base_url: str = "http://localhost:11434"
    ollama_default_model: str = "qwen2.5:latest"
    ollama_request_timeout: int = 120

    # --- Database ---
    database_url: str = "sqlite:///./data/chatbot.db"

    # --- Server ---
    host: str = "0.0.0.0"
    port: int = 8000

    # --- Chat Defaults ---
    default_temperature: float = 0.7
    default_max_tokens: int = 1024
    default_top_p: float = 0.9
    max_history_messages: int = 20

    # --- Webhook ---
    webhook_max_retries: int = 3
    webhook_retry_backoff: float = 2.0
    webhook_timeout_seconds: int = 30

    # --- Search ---
    search_proxy: str = ""
    search_api_url: str = ""

    # --- Logging ---
    log_level: str = "INFO"

    @property
    def db_path(self) -> Path:
        """解析数据库文件的绝对路径"""
        if self.database_url.startswith("sqlite:///"):
            relative = self.database_url.replace("sqlite:///", "")
            return Path(__file__).parent.parent / relative
        return Path("data/chatbot.db")


# 全局单例
settings = Settings()
