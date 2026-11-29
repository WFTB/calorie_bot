from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    bot_token: SecretStr | None = None

    db_host: str = "127.0.0.1"
    db_port: int = 5433
    db_name: str = "calorie_bot"
    db_user: str = "calorie_bot_user"
    db_password: SecretStr = SecretStr("")

    db_echo: bool = False

    deepseek_api_key: SecretStr | None = None

    @property
    def db_url(self) -> URL:
        return URL.create(
            drivername="postgresql+asyncpg",
            username=self.db_user,
            password=self.db_password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()