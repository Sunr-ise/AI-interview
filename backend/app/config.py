"""应用配置：从 .env 读取"""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # 数据库
    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = "root"
    DB_NAME: str = "ai_interview"

    # JWT
    JWT_SECRET: str = "change-me"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 10080

    # 加密
    AES_KEY: str = "0123456789abcdef0123456789abcdef"
    HMAC_SECRET: str = "hmac-secret"

    # AI 适配
    AI_PROVIDER: str = "mock"
    OPENAI_BASE_URL: str = ""
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"

    # 存储
    LOCAL_STORAGE_DIR: str = "./uploads"
    STATIC_URL_PREFIX: str = "/static"

    # 短信
    DEV_SMS_CODE: str = "1234"
    SMS_PROVIDER: str = "dev"

    @property
    def db_url(self) -> str:
        return (
            f"mysql+aiomysql://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"
        )

    @property
    def storage_path(self) -> Path:
        p = Path(self.LOCAL_STORAGE_DIR)
        p.mkdir(parents=True, exist_ok=True)
        (p / "resume").mkdir(exist_ok=True)
        (p / "audio").mkdir(exist_ok=True)
        (p / "pdf").mkdir(exist_ok=True)
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
