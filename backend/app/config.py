from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env", extra="ignore"
    )
    database_url: str
    redis_url: str
    jwt_secret: str = Field(min_length=32)
    admin_email: str = "manager@example.test"
    admin_password: str = Field(min_length=12)
    groq_api_key: str = ""
    llm_model: str = "openai/gpt-oss-120b"
    embedding_model: str = "BAAI/bge-small-en-v1.5"
    cors_origins: str = "http://localhost:5173"
    smtp_host: str
    smtp_port: int = 1025
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_tls: bool = False
    report_recipient: str
    timezone: str = "Asia/Kolkata"
    max_attempts: int = Field(3, ge=1)
    min_gap_hours: int = Field(24, ge=1)
    contact_start: int = Field(9, ge=0, le=22)
    contact_end: int = Field(20, ge=1, le=23)
    demo_mode: bool = False


settings = Settings()
if settings.contact_end <= settings.contact_start:
    raise ValueError("Contact window must end after it starts")
