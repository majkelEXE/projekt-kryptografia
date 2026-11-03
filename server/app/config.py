"""Server configuration loaded from environment variables and server/.env."""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

SERVER_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=SERVER_DIR / ".env",
        env_prefix="SSS_",
        extra="ignore",
    )

    database_path: Path = SERVER_DIR / "server.db"
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60
    seed_password: str


settings = Settings()
