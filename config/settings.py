from pydantic_settings import BaseSettings
from pydantic import Field
from typing import Optional


class Settings(BaseSettings):
    # Gemini
    gemini_api_key: str = Field(default="", env="GEMINI_API_KEY")

    # Email
    email_host: str = Field(default="smtp.gmail.com", env="EMAIL_HOST")
    email_port: int = Field(default=587, env="EMAIL_PORT")
    email_user: str = Field(default="", env="EMAIL_USER")
    email_password: str = Field(default="", env="EMAIL_PASSWORD")
    email_to: str = Field(default="", env="EMAIL_TO")

    # Kakao
    kakao_access_token: Optional[str] = Field(default=None, env="KAKAO_ACCESS_TOKEN")

    # App
    secret_key: str = Field(default="dev-secret-key", env="SECRET_KEY")
    database_url: str = Field(default="./job_tracker.db", env="DATABASE_URL")
    app_base_url: str = Field(default="http://localhost:5173", env="APP_BASE_URL")

    # User preferences (저장은 DB에, 기본값은 여기)
    fit_score_threshold: int = 60
    max_daily_notifications: int = 10
    crawl_mode: str = "all"  # "all" | "filter"
    filter_keywords: list[str] = []
    notification_channel: str = "email"  # "email" | "kakao" | "both"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
