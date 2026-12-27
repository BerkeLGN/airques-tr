from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


# --- Şehir Şemaları ---

class CityOut(BaseModel):
    plate: str
    name: str
    slug: str
    lat: float
    lon: float
    is_featured: bool

    model_config = ConfigDict(from_attributes=True)


# --- Tahmin ve Hava Kalitesi Şemaları ---

class PollutantValues(BaseModel):
    pm2_5: float = Field(..., description="PM2.5 (µg/m³)")
    pm10: float = Field(..., description="PM10 (µg/m³)")
    no2: float = Field(..., description="NO2 (µg/m³)")


class CurrentConditions(BaseModel):
    date: str
    temperature_c: float | None = None
    humidity_pct: float | None = None
    pressure_hpa: float | None = None
    wind_speed_kmh: float | None = None
    wind_direction_deg: float | None = None
    precipitation_mm: float | None = None
    pollutants: PollutantValues


class ForecastResponse(BaseModel):
    city: CityOut
    target_date: str
    predicted_pollutants: PollutantValues
    european_aqi: int
    aqi_category: str
    aqi_color: str
    health_advice: str
    current_conditions: CurrentConditions
    cache_hit: bool
    generated_at: datetime


class PredictionLogOut(BaseModel):
    id: int
    city_id: int
    pred_pm2_5: float
    pred_pm10: float
    pred_no2: float
    european_aqi: int
    aqi_category: str
    cache_hit: bool
    target_date: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# --- Kimlik Doğrulama (Admin JWT) Şemaları ---

class LoginRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int


# --- Admin Paneli ve Sistem Sağlığı Şemaları ---

class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    model_loaded: bool
    cache_size: int
    cache_ttl_seconds: int


class AdminStatsResponse(BaseModel):
    total_cities: int
    total_predictions: int
    cache_hits: int
    cache_hit_rate_pct: float
    top_cities: list[dict[str, Any]]
    recent_predictions: list[PredictionLogOut]


class ModelMetricsResponse(BaseModel):
    version: str
    trained_at: str
    total_rows: int
    feature_count: int
    best_params: dict[str, Any]
    validation_models: dict[str, Any] | None = None
    models: dict[str, Any] 