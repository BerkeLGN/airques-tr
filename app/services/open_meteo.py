import asyncio
from datetime import datetime, timezone
from typing import Any

import httpx
import pandas as pd
from cachetools import TTLCache

from app.config import settings

# İl bazlı RAM önbellek (slug -> {"data": ..., "fetched_at": ...})
_cache: TTLCache = TTLCache(
    maxsize=settings.CACHE_MAX_SIZE,
    ttl=settings.CACHE_TTL_SECONDS,
)

# Eşzamanlı ilk istekleri tek API çağrısında toplamak için il bazlı kilitler
_city_locks: dict[str, asyncio.Lock] = {}
_locks_guard = asyncio.Lock()


async def _get_city_lock(slug: str) -> asyncio.Lock:
    async with _locks_guard:
        if slug not in _city_locks:
            _city_locks[slug] = asyncio.Lock()
        return _city_locks[slug]


def get_cache_info() -> dict[str, int]:
    """Admin ve health endpoint'leri için anlık önbellek istatistiklerini döndürür."""
    return {
        "cache_size": len(_cache),
        "cache_maxsize": settings.CACHE_MAX_SIZE,
        "cache_ttl_seconds": settings.CACHE_TTL_SECONDS,
    }


def clear_cache() -> int:
    """Tüm önbelleği temizler ve silinen kayıt sayısını döndürür."""
    count = len(_cache)
    _cache.clear()
    return count


async def _fetch_weather_and_aq(lat: float, lon: float) -> tuple[pd.DataFrame, float]:
    """Open-Meteo'dan son 8 günün günlük hava durumu ve kirletici verilerini paralel çeker."""
    weather_params = {
        "latitude": lat,
        "longitude": lon,
        "daily": ",".join([
            "temperature_2m_mean",
            "relative_humidity_2m_mean",
            "pressure_msl_mean",
            "wind_speed_10m_mean",
            "wind_direction_10m_dominant",
            "precipitation_sum",
        ]),
        "timezone": "Europe/Istanbul",
        "past_days": 8,
        "forecast_days": 1,
    }

    aq_params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": "pm2_5,pm10,nitrogen_dioxide",
        "timezone": "Europe/Istanbul",
        "past_days": 8,
        "forecast_days": 1,
    }

    timeout = httpx.Timeout(settings.HTTP_TIMEOUT_SECONDS)
    async with httpx.AsyncClient(timeout=timeout) as client:
        w_resp, aq_resp = await asyncio.gather(
            client.get(settings.OPEN_METEO_FORECAST_URL, params=weather_params),
            client.get(settings.OPEN_METEO_AQ_URL, params=aq_params),
        )
        w_resp.raise_for_status()
        aq_resp.raise_for_status()

        w_json = w_resp.json()
        aq_json = aq_resp.json()

    elevation = float(w_json.get("elevation", 0.0) or 0.0)

    # Günlük hava durumu tablosu
    w_df = pd.DataFrame(w_json["daily"])
    w_df = w_df.rename(columns={"time": "date"})
    w_df["date"] = pd.to_datetime(w_df["date"])

    # Saatlik hava kalitesi verilerini günlük ortalamaya çevir
    aq_df = pd.DataFrame(aq_json["hourly"])
    aq_df["date"] = pd.to_datetime(aq_df["time"]).dt.normalize()
    aq_daily = (
        aq_df.groupby("date", as_index=False)[["pm2_5", "pm10", "nitrogen_dioxide"]]
        .mean()
    )

    merged = (
        pd.merge(w_df, aq_daily, on="date", how="inner")
        .sort_values("date")
        .reset_index(drop=True)
    )

    value_cols = [
        "temperature_2m_mean",
        "relative_humidity_2m_mean",
        "pressure_msl_mean",
        "wind_speed_10m_mean",
        "wind_direction_10m_dominant",
        "precipitation_sum",
        "pm2_5",
        "pm10",
        "nitrogen_dioxide",
    ]
    # Sadece geçmişten ileriye doldur
    merged[value_cols] = merged[value_cols].ffill()

    return merged, elevation


async def get_recent_city_history(
    slug: str,
    lat: float,
    lon: float,
    force_refresh: bool = False,
) -> tuple[dict[str, Any], bool]:
    """
    İl için son 8 günlük birleştirilmiş veriyi döndürür.
    Dönüş: (payload_dict, cache_hit)
    """
    if not force_refresh and slug in _cache:
        return _cache[slug], True

    lock = await _get_city_lock(slug)
    async with lock:
        # Kilit beklerken başka bir istek önbelleği doldurmuş olabilir.
        if not force_refresh and slug in _cache:
            return _cache[slug], True

        df, elevation = await _fetch_weather_and_aq(lat, lon)
        payload = {
            "df": df,
            "elevation": elevation,
            "fetched_at": datetime.now(timezone.utc),
        }
        _cache[slug] = payload
        return payload, False