"""Application configuration loaded from environment variables."""

import os
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote_plus

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BACKEND_DIR / ".env"
load_dotenv(ENV_FILE)


class Settings(BaseSettings):
    APP_NAME: str = "FoodSaver AI"
    APP_ENV: str = "development"
    DEBUG: bool = True

    HOST: str = "127.0.0.1"
    PORT: int = 8000

    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "foodsaver_db"
    DB_USER: str = "postgres"
    DB_PASSWORD: str = ""

    JWT_SECRET_KEY: str = "foodsaver-dev-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120

    ML_MODEL_PATH: str = str(BACKEND_DIR.parent / "ml" / "models" / "food_demand_model.pkl")
    DATASET_PATH: str = str(BACKEND_DIR.parent / "ml" / "datasets" / "restaurant_sales.csv")

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def database_url(self) -> str:
        password = quote_plus(self.DB_PASSWORD)
        return (
            f"postgresql+psycopg://{self.DB_USER}:{password}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"
        )

    @property
    def resolved_ml_model_path(self) -> Path:
        p = Path(self.ML_MODEL_PATH)
        if not p.is_absolute():
            # Support relative paths from backend/ or project root
            root_candidate = BACKEND_DIR.parent / "ml" / "models" / p.name
            if root_candidate.exists():
                return root_candidate
            return BACKEND_DIR / p
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()
