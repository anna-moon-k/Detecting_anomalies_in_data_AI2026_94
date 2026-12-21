"""Сервис работы с БД: история предсказаний и пользователи."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from core.config import get_settings
from db.models import TransactionHistoryORM, Users
from schemas.schemas import TransactionInput
from services.auth_services import AuthService, auth_service


class DbService:
    def __init__(self, auth: AuthService | None = None) -> None:
        """Сохраняет AuthService и settings (для threshold)."""
        self.auth = auth or auth_service
        self.settings = get_settings()

    def write_prediction(
        self,
        db: Session,
        data: TransactionInput,
        probability: float,
        threshold: float | None = None,
    ) -> TransactionHistoryORM:
        """Записывает транзакцию и бинарное предсказание (0/1) в БД.

        prediction = 1, если probability >= threshold (по умолчанию из config).
        """
        thr = threshold if threshold is not None else self.settings.fraud_threshold
        is_fraud = int(probability >= thr)

        db_record = TransactionHistoryORM(
            **data.model_dump(),
            prediction=is_fraud,
        )
        db.add(db_record)
        db.commit()
        db.refresh(db_record)
        return db_record

    def get_transaction_history(
        self,
        db: Session,
        limit: int = 100,
        offset: int = 0,
        prediction: int | None = None,
    ) -> list[TransactionHistoryORM]:
        """История транзакций с пагинацией и опциональным фильтром prediction."""
        stmt = select(TransactionHistoryORM)
        if prediction is not None:
            stmt = stmt.where(TransactionHistoryORM.prediction == prediction)
        stmt = stmt.order_by(TransactionHistoryORM.query_date.desc()).offset(offset).limit(limit)
        return list(db.scalars(stmt).all())

    def delete_transaction_history(self, db: Session, record_id: int) -> bool:
        """Удаляет запись истории по id. True — удалено, False — не найдено."""
        record = db.get(TransactionHistoryORM, record_id)
        if record is None:
            return False
        db.delete(record)
        db.commit()
        return True

    def register_user(
        self,
        db: Session,
        username: str,
        email: str,
        password: str,
    ) -> Users:
        """Регистрирует пользователя: хэширует пароль один раз и пишет в users.

        Бросает ValueError, если username или email уже заняты.
        """
        existing = db.scalar(
            select(Users).where((Users.username == username) | (Users.email == email))
        )
        if existing is not None:
            raise ValueError("Пользователь уже существует.")

        hashed_pw = self.auth.hash_password(password)
        new_user = Users(
            username=username,
            email=email,
            hashed_password=hashed_pw,
        )
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return new_user

    def authenticate_user(self, db: Session, username: str, password: str) -> str:
        """Проверяет логин/пароль и возвращает готовый JWT access-токен.

        При ошибке — HTTPException 401.
        """
        user = db.scalar(select(Users).where(Users.username == username))
        if user is None or not self.auth.verify_password(password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Неверное имя пользователя или пароль",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return self.auth.create_access_token(username=user.username)


db_service = DbService()
