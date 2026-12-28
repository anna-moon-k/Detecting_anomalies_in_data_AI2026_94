"""Подключение к БД и фабрика сессий SQLAlchemy."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Session
from sqlalchemy.orm import sessionmaker

from detecting_anomalies.core.config import get_settings


class Base(DeclarativeBase):
    """Базовый класс ORM-моделей."""


class Database:
    """Обёртка над engine и sessionmaker."""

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
