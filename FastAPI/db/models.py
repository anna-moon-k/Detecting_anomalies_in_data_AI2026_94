"""ORM-модели таблиц PostgreSQL."""

from datetime import datetime

from sqlalchemy import DateTime, Float, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from db.database import Base


class TransactionHistoryORM(Base):
    """ORM-модель таблицы для хранения истории транзакций и предсказаний.

    Хранит исходные поля транзакции, бинарный вердикт модели (prediction)
    и время запроса (query_date, проставляется сервером).
    """

    __tablename__ = "transaction_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    trans_date_trans_time: Mapped[str] = mapped_column(String(50))
    merchant: Mapped[str] = mapped_column(String(255))
    category: Mapped[str] = mapped_column(String(100))
    amt: Mapped[float] = mapped_column(Float)
    gender: Mapped[str] = mapped_column(String(10))
    city: Mapped[str] = mapped_column(String(100))
    state: Mapped[str] = mapped_column(String(50))
    city_pop: Mapped[int] = mapped_column(Integer)
    job: Mapped[str] = mapped_column(String(150))
    dob: Mapped[str] = mapped_column(String(20))
    lat: Mapped[float] = mapped_column(Float)
    long: Mapped[float] = mapped_column(Float)
    merch_lat: Mapped[float] = mapped_column(Float)
    merch_long: Mapped[float] = mapped_column(Float)

    prediction: Mapped[int] = mapped_column(Integer)
    query_date: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )


class Users(Base):
    """ORM-модель пользователей для JWT-авторизации.

    Поля username и email уникальны; пароль хранится только в виде хэша.
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
