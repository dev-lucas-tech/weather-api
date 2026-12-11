from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Configuration read from environment variables."""

    openweather_api_key: SecretStr = Field(min_length=1)
    api_token: SecretStr = Field(min_length=16)
    app_db_password: SecretStr = Field(min_length=1)
    db_host: str = "db"
    db_port: int = 5432
    db_name: str = "weather"
    db_user: str = "weather_app"
    cache_ttl_seconds: int = Field(600, ge=0)
