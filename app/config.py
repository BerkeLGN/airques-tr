from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Proje kök dizini (aircast-tr/)
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # Uygulama Bilgileri
    APP_NAME: str = "AirQues TR" 
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False

    # Dosya ve Veritabanı Yolları
    DATABASE_URL: str = f"sqlite:///{BASE_DIR / 'data' / 'aircast.db'}"
    MODEL_PATH: str = str(BASE_DIR / "model_artifacts" / "model.joblib")
    METRICS_PATH: str = str(BASE_DIR / "model_artifacts" / "model_metrics.json")

    # Dış API (Open-Meteo)
    OPEN_METEO_WEATHER_URL: str = "https://archive-api.open-meteo.com/v1/archive"
    OPEN_METEO_FORECAST_URL: str = "https://api.open-meteo.com/v1/forecast"
    OPEN_METEO_AQ_URL: str = "https://air-quality-api.open-meteo.com/v1/air-quality"
    HTTP_TIMEOUT_SECONDS: float = 15.0

    # Önbellek ve İstek Sınırlama (Rate Limit)
    CACHE_TTL_SECONDS: int = 1800          # 30 dakika RAM önbellek
    CACHE_MAX_SIZE: int = 256              # Maksimum önbellek kaydı
    RATE_LIMIT_PUBLIC: str = "60/minute"   # Genel API limiti

    # Güvenlik ve Admin JWT Ayarları
    JWT_SECRET_KEY: str = "dev-secret-key-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    ADMIN_USERNAME: str = "admin"
    ADMIN_PASSWORD: str = "admin123"

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Ayarları bir kez yükleyip uygulama boyunca aynı nesneyi döndürür."""
    return Settings()


settings = get_settings()