from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    # DB
    db_url: str
    redis_url: str
    # Server
    port: int
    # App
    version: str
    secret_key: str
    secret_key_refresh: str
    algorithm: str
    token_expires: int
    # Images
    base_upload_dir: Path
    allowed_extensions: set[str]
    max_file_size: int


settings = Settings()
