from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings

connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}
    db_path_str = settings.DATABASE_URL.replace("sqlite:///", "", 1)
    if db_path_str and db_path_str != ":memory:":
        Path(db_path_str).parent.mkdir(parents=True, exist_ok=True)

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    future=True,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    class_=Session,
)


class Base(DeclarativeBase):
    """Tüm SQLAlchemy modellerinin türeyeceği temel sınıf."""
    pass


def get_db() -> Generator[Session, None, None]:
    """FastAPI Depends ile her istek için izole veritabanı oturumu sağlar."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Tanımlı tüm tabloları veritabanında oluşturur (yoksa)."""
    import app.models
    Base.metadata.create_all(bind=engine)