"""ORM-модели таблиц PostgreSQL."""

from datetime import datetime

from sqlalchemy import DateTime
from sqlalchemy import Float
from sqlalchemy import Integer
from sqlalchemy import String
from sqlalchemy import func
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column

from detecting_anomalies.db.database import Base


class TransactionHistoryORM(Base):
    """ORM-модель таблицы для хранения истории транзакций и предсказаний."""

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
    """ORM-модель пользователей для JWT-авторизации."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(100), unique=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
