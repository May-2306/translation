"""Application configuration via environment variables."""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # OpenAI
    openai_api_key: str = ""

    # Environment
    environment: str = "development"  # development | production

    # File limits
    max_file_size_mb: int = 200
    max_video_duration_minutes: int = 60

    # Directories
    upload_dir: str = "uploads"
    output_dir: str = "output"
    data_dir: str = "data"

    # Free tier
    free_daily_uses: int = 2
    watermark_enabled: bool = True

    # Pay-per-use pricing (CNY)
    pay_per_use_price: float = 5.0
    pro_monthly_price: float = 49.0
    business_monthly_price: float = 199.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
