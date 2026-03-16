from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = Field(default="sqlite:///./loan_app.db", alias="DATABASE_URL")
    secret_key: str = Field(default="IndianLoan2024SecretKey@XYZ", alias="SECRET_KEY")
    algorithm: str = Field(default="HS256", alias="ALGORITHM")
    access_token_expire_minutes: int = Field(default=1440, alias="ACCESS_TOKEN_EXPIRE_MINUTES")
    smtp_host: str = Field(default="", alias="SMTP_HOST")
    smtp_port: int = Field(default=587, alias="SMTP_PORT")
    smtp_user: str = Field(default="", alias="SMTP_USER")
    smtp_pass: str = Field(default="", alias="SMTP_PASS")
    cors_origins: str = Field(default="http://localhost:5500,http://127.0.0.1:5500,http://localhost:8000", alias="CORS_ORIGINS")
    model_artifact_dir: str = Field(default="backend/ml/artifacts", alias="MODEL_ARTIFACT_DIR")
    approval_threshold: float = Field(default=0.35, alias="APPROVAL_THRESHOLD")
    max_loan_amount: float = Field(default=5_000_000, alias="MAX_LOAN_AMOUNT")
    min_income: float = Field(default=120_000, alias="MIN_INCOME")
    upload_dir: str = Field(default="uploads/", alias="UPLOAD_DIR")
    max_file_size: int = Field(default=5_242_880, alias="MAX_FILE_SIZE")
    allowed_extensions: str = Field(default="pdf,jpg,jpeg,png", alias="ALLOWED_EXTENSIONS")

    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).resolve().parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
