from __future__ import annotations

import logging
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # OpenAI
    openai_api_key: str = Field(default="", description="OpenAI API key — required for LLM calls")
    openai_model: str = Field("gpt-4o", description="Model for SQL generation")
    openai_model_simple: str = Field("gpt-4o-mini", description="Model for explanations")

    # Database
    database_path: str = Field("./data/product_catalog.db", description="SQLite DB path")
    db_dialect: str = Field("sqlite", description="SQL dialect: sqlite | postgresql | mysql")

    # Query engine
    max_retries: int = Field(3, description="Max self-correction retries")
    max_result_rows: int = Field(500, description="Max rows returned to UI")

    # Logging
    log_level: str = Field("INFO", description="Python log level")

    @property
    def database_dir(self) -> Path:
        return Path(self.database_path).parent

    def configure_logging(self) -> None:
        logging.basicConfig(
            level=getattr(logging, self.log_level.upper(), logging.INFO),
            format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
        _settings.configure_logging()
    return _settings
