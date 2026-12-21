"""Подключение к БД и фабрика сессий SQLAlchemy."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from core.config import get_settings


class Base(DeclarativeBase):
    """Базовый класс ORM-моделей."""

    pass


class Database:
    """Обёртка над engine и sessionmaker.

    Берёт DATABASE_URL из конфигурации, создаёт engine и фабрику сессий.
    Метод get_session — генератор для Depends(get_db) в FastAPI.
    """

    def __init__(self) -> None:
        """Инициализирует engine и SessionLocal из settings.database_url."""
        settings = get_settings()
        self.engine = create_engine(settings.database_url)
        self.SessionLocal = sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=self.engine,
        )

    def get_session(self) -> Generator[Session, None, None]:
        """Открывает сессию, отдаёт её вызывающему коду, закрывает в finally."""
        db = self.SessionLocal()
        try:
            yield db
        finally:
            db.close()


_db = Database()
engine = _db.engine
SessionLocal = _db.SessionLocal


def get_db() -> Generator[Session, None, None]:
    """Зависимость FastAPI: yield-сессия БД."""
    yield from _db.get_session()


def init_db() -> None:
    """Создаёт таблицы в БД при старте приложения.

    Импортирует ORM-модели из db.models, чтобы они зарегистрировались на Base,
    затем вызывает create_all. (Пакет models/ — это обучение CatBoost, не ORM.)
    """
    import db.models  # noqa: F401

    Base.metadata.create_all(bind=engine)
