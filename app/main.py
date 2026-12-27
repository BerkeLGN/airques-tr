from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from sqlalchemy.orm import Session
from app.config import settings
from app.database import SessionLocal, init_db
from app.models import AdminUser, City
from app.routers import admin, public
from app.security import hash_password
from app.services.limiter import limiter
from app.services.predictor import predictor
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.config import BASE_DIR, settings 

# Ana vitrin / öne çıkan iller
FEATURED_PLATES = {"01", "06", "07", "16", "21", "25", "27", "34", "35", "38", "42", "44", "61"}


def _seed_cities(db: Session) -> None:
    """cities tablosu boşsa ml/cities_81.py üzerinden 81 ili veritabanına ekler."""
    if db.query(City).count() > 0:
        return

    from ml.cities_81 import CITIES_81

    city_objects = [
        City(
            plate=str(item["plate"]).zfill(2),
            name=item["name"],
            slug=item["slug"],
            lat=float(item["lat"]),
            lon=float(item["lon"]),
            is_featured=str(item["plate"]).zfill(2) in FEATURED_PLATES,
        )
        for item in CITIES_81
    ]
    db.add_all(city_objects)
    db.commit()


def _seed_admin(db: Session) -> None:
    """Varsayılan admin kullanıcısı yoksa bcrypt hash'li olarak oluşturur."""
    exists = (
        db.query(AdminUser)
        .filter(AdminUser.username == settings.ADMIN_USERNAME)
        .first()
    )
    if exists is not None:
        return

    admin_user = AdminUser(
        username=settings.ADMIN_USERNAME,
        password_hash=hash_password(settings.ADMIN_PASSWORD),
        is_active=True,
    )
    db.add(admin_user)
    db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Açılışta DB, seed ve model yükleme
    init_db()
    db = SessionLocal()
    try:
        _seed_cities(db)
        _seed_admin(db)
    finally:
        db.close()

    predictor.load_model()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Türkiye'nin 81 ili için ertesi gün hava kalitesi puanı tahmin servisi.",
    lifespan=lifespan,
)

# Rate limit yapılandırması
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# CORS 
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Router kayıtları
app.include_router(public.router)
app.include_router(admin.router)

app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.get("/", include_in_schema=False)
def serve_index() -> FileResponse:
    return FileResponse(BASE_DIR / "app" / "templates" / "index.html")


@app.get("/admin", include_in_schema=False)
def serve_admin() -> FileResponse:
    return FileResponse(BASE_DIR / "app" / "templates" / "admin.html") 