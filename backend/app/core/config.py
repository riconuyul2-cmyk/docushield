"""Application configuration."""

import os
from dataclasses import dataclass


@dataclass
class Settings:
    MIMO_API_KEY: str = os.getenv("MIMO_API_KEY", "")
    MIMO_BASE_URL: str = os.getenv("MIMO_BASE_URL", "https://api.xiaomimimo.com/v1")
    MIMO_MODEL: str = os.getenv("MIMO_MODEL", "mimo-v2.5-pro")

    APP_ENV: str = os.getenv("APP_ENV", "development")
    APP_PORT: int = int(os.getenv("APP_PORT", "8000"))
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "info")

    # Token management
    DAILY_TOKEN_BUDGET: int = 8_000_000  # 8M tokens/day target
    MAX_CONCURRENT_REVIEWS: int = 5
    MAX_CONTRACT_SIZE_KB: int = 800

    # Analysis pipeline config
    AGENTS_PER_REVIEW: int = 4  # Number of AI agents per contract review
    CHUNK_SIZE_LINES: int = 300  # Lines per analysis chunk
    OVERLAP_LINES: int = 30  # Overlap between chunks


settings = Settings()
