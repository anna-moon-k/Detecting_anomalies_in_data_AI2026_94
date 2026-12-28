"""Сервис работы с БД: история предсказаний и пользователи."""

from fastapi import HTTPException
from fastapi import status
from sqlalchemy import delete
from sqlalchemy import select
from sqlalchemy.orm import Session

from detecting_anomalies.core.config import get_settings
from detecting_anomalies.db.models import TransactionHistoryORM
from detecting_anomalies.db.models import Users
from detecting_anomalies.schemas.schemas import TransactionInput
from detecting_anomalies.services.auth_services import AuthService
from detecting_anomalies.services.auth_services import auth_service


class DbService:
    """Операции CRUD для транзакций и пользователей."""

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
        """Записывает транзакцию и бинарное предсказание (0/1) в БД."""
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

    def delete_all_transaction_history(self, db: Session) -> int:
        """Очищает всю таблицу истории транзакций и возвращает число удалённых строк."""
        result = db.execute(delete(TransactionHistoryORM))
        db.commit()
        rowcount = getattr(result, "rowcount", 0)
        return int(rowcount or 0)

    def register_user(
        self,
        db: Session,
        username: str,
        email: str,
        password: str,
    ) -> Users:
        """Регистрирует пользователя: хэширует пароль и пишет в users."""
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
        """Проверяет логин/пароль и возвращает готовый JWT access-токен."""
        user = db.scalar(select(Users).where(Users.username == username))
        if user is None or not self.auth.verify_password(password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Неверное имя пользователя или пароль",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return self.auth.create_access_token(username=user.username)


db_service = DbService()
