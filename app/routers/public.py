from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import City, PredictionLog
from app.schemas import CityOut, ForecastResponse, HealthResponse
from app.services.aqi import calculate_european_aqi
from app.services.limiter import limiter
from app.services.open_meteo import get_cache_info, get_recent_city_history
from app.services.predictor import predictor

router = APIRouter(prefix="/api", tags=["Public"])


@router.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Sistem sağlığı, model yükleme ve önbellek durumunu döndürür."""
    cache_info = get_cache_info()
    return HealthResponse(
        status="ok",
        app_name=settings.APP_NAME,
        version=settings.APP_VERSION,
        model_loaded=predictor.is_loaded,
        cache_size=cache_info["cache_size"],
        cache_ttl_seconds=cache_info["cache_ttl_seconds"],
    )


@router.get("/cities", response_model=list[CityOut])
def list_cities(
    featured: bool | None = Query(default=None, description="Sadece öne çıkan illeri filtrele"),
    db: Session = Depends(get_db),
) -> list[City]:
    """81 il listesini plaka sırasıyla döndürür."""
    query = db.query(City)
    if featured is not None:
        query = query.filter(City.is_featured.is_(featured))
    return query.order_by(City.plate.asc()).all()


@router.get("/forecast/{slug}", response_model=ForecastResponse)
@limiter.limit(settings.RATE_LIMIT_PUBLIC)
async def get_city_forecast(
    request: Request,
    slug: str,
    db: Session = Depends(get_db),
) -> ForecastResponse:
    """Verilen il için ertesi günün (t+1) hava kalitesi tahminini ve EAQI skorunu döndürür."""
    city = db.query(City).filter(City.slug == slug.lower()).first()
    if city is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"İl bulunamadı: '{slug}'",
        )

    try:
        payload, cache_hit = await get_recent_city_history(
            slug=city.slug,
            lat=city.lat,
            lon=city.lon,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Open-Meteo verisi alınamadı: {exc}",
        ) from exc

    try:
        pred = predictor.predict_next_day(
            history_df=payload["df"],
            city_name=city.name,
            plate=city.plate,
            lat=city.lat,
            lon=city.lon,
            elevation=payload["elevation"],
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Tahmin üretilirken hata oluştu: {exc}",
        ) from exc

    pollutants = pred["predicted_pollutants"]
    aqi = calculate_european_aqi(
        pm2_5=pollutants["pm2_5"],
        pm10=pollutants["pm10"],
        no2=pollutants["no2"],
    )

    log_entry = PredictionLog(
        city_id=city.id,
        pred_pm2_5=pollutants["pm2_5"],
        pred_pm10=pollutants["pm10"],
        pred_no2=pollutants["no2"],
        european_aqi=aqi["european_aqi"],
        aqi_category=aqi["aqi_category"],
        cache_hit=cache_hit,
        target_date=pred["target_date"],
    )
    db.add(log_entry)
    db.commit()

    return ForecastResponse(
        city=CityOut.model_validate(city),
        target_date=pred["target_date"],
        predicted_pollutants=pollutants,
        european_aqi=aqi["european_aqi"],
        aqi_category=aqi["aqi_category"],
        aqi_color=aqi["aqi_color"],
        health_advice=aqi["health_advice"],
        current_conditions=pred["current_conditions"],
        cache_hit=cache_hit,
        generated_at=datetime.now(timezone.utc),
    )