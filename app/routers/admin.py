import json
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import AdminUser, City, PredictionLog
from app.schemas import (
    AdminStatsResponse,
    LoginRequest,
    ModelMetricsResponse,
    PredictionLogOut,
    TokenResponse,
)
from app.security import create_access_token, get_current_admin, verify_password
from app.services.open_meteo import clear_cache

router = APIRouter(prefix="/api/admin", tags=["Admin"])


@router.post("/login", response_model=TokenResponse)
def admin_login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    """Admin kullanıcı adı/şifre doğrulaması yapar ve JWT erişim token'ı döndürür."""
    admin = (
        db.query(AdminUser)
        .filter(AdminUser.username == payload.username, AdminUser.is_active.is_(True))
        .first()
    )
    if admin is None or not verify_password(payload.password, admin.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Kullanıcı adı veya şifre hatalı.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(subject=admin.username)
    return TokenResponse(
        access_token=token,
        token_type="bearer",
        expires_in_minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES,
    )


@router.get("/stats", response_model=AdminStatsResponse)
def get_admin_stats(
    _admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db),
) -> AdminStatsResponse:
    """Sistem kullanım istatistiklerini ve son tahmin loglarını döndürür."""
    total_cities = db.query(func.count(City.id)).scalar() or 0
    total_predictions = db.query(func.count(PredictionLog.id)).scalar() or 0
    cache_hits = (
        db.query(func.count(PredictionLog.id))
        .filter(PredictionLog.cache_hit.is_(True))
        .scalar()
        or 0
    )

    hit_rate = (
        round((cache_hits / total_predictions) * 100.0, 2)
        if total_predictions > 0
        else 0.0
    )

    top_rows = (
        db.query(
            City.name,
            City.slug,
            func.count(PredictionLog.id).label("request_count"),
        )
        .join(PredictionLog, PredictionLog.city_id == City.id)
        .group_by(City.id, City.name, City.slug)
        .order_by(desc("request_count"))
        .limit(5)
        .all()
    )
    top_cities = [
        {"name": row.name, "slug": row.slug, "request_count": row.request_count}
        for row in top_rows
    ]

    recent = (
        db.query(PredictionLog)
        .order_by(PredictionLog.created_at.desc())
        .limit(10)
        .all()
    )

    return AdminStatsResponse(
        total_cities=total_cities,
        total_predictions=total_predictions,
        cache_hits=cache_hits,
        cache_hit_rate_pct=hit_rate,
        top_cities=top_cities,
        recent_predictions=[PredictionLogOut.model_validate(item) for item in recent],
    )


@router.get("/metrics", response_model=ModelMetricsResponse)
def get_model_metrics(
    _admin: AdminUser = Depends(get_current_admin),
) -> ModelMetricsResponse:
    """Eğitilmiş final modelin doğrulama ve test metriklerini döndürür."""
    metrics_path = Path(settings.METRICS_PATH)
    if not metrics_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Metrik dosyası bulunamadı: {metrics_path}",
        )

    with open(metrics_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    return ModelMetricsResponse(
        version=data["version"],
        trained_at=data["trained_at"],
        total_rows=data["total_rows"],
        feature_count=data["feature_count"],
        best_params=data["best_params"],
        validation_models=data.get("validation_models"),
        models=data["models"],
    )


@router.post("/cache/clear")
def flush_cache(
    _admin: AdminUser = Depends(get_current_admin),
) -> dict[str, int | str]:
    """RAM'deki şehir önbelleğini temizler."""
    cleared = clear_cache()
    return {
        "status": "cleared",
        "removed_entries": cleared,
    }