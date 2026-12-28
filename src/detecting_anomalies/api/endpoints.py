"""HTTP-маршруты FastAPI."""

from typing import Annotated

from fastapi import APIRouter
from fastapi import Depends
from fastapi import HTTPException
from fastapi import Query
from fastapi import status
from fastapi.security import HTTPAuthorizationCredentials
from fastapi.security import HTTPBearer
from sqlalchemy import text
from sqlalchemy.orm import Session

from detecting_anomalies.core.config import get_settings
from detecting_anomalies.db.database import get_db
from detecting_anomalies.schemas.schemas import DeleteAllResponse
from detecting_anomalies.schemas.schemas import DeleteResponse
from detecting_anomalies.schemas.schemas import HealthResponse
from detecting_anomalies.schemas.schemas import PredictionResponse
from detecting_anomalies.schemas.schemas import ServiceInfo
from detecting_anomalies.schemas.schemas import StatsResponse
from detecting_anomalies.schemas.schemas import Token
from detecting_anomalies.schemas.schemas import TransactionHistory
from detecting_anomalies.schemas.schemas import TransactionInput
from detecting_anomalies.schemas.schemas import UserCreate
from detecting_anomalies.schemas.schemas import UserLogin
from detecting_anomalies.schemas.schemas import UserResponse
from detecting_anomalies.services.auth_services import auth_service
from detecting_anomalies.services.db_services import db_service
from detecting_anomalies.services.ml_services import ml_service
from detecting_anomalies.services.stats_service import stats_service

router = APIRouter()
security = HTTPBearer()


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(security)],
) -> str:
    """Зависимость для проверки JWT-токена в защищённых маршрутах."""
    try:
        return auth_service.verify_access_token(credentials.credentials)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


@router.get("/info", response_model=ServiceInfo, tags=["meta"])
def get_info() -> ServiceInfo:
    """Краткое описание сервиса, модели и используемых признаков."""
    settings = get_settings()
    return ServiceInfo(
        title=settings.app_title,
        version=settings.app_version,
        description=settings.app_description,
        model_name=settings.model_name,
        fraud_threshold=settings.fraud_threshold,
        features=list(settings.feature_columns),
    )


@router.get("/health", response_model=HealthResponse, tags=["meta"])
def health_check(db: Annotated[Session, Depends(get_db)]) -> HealthResponse:
    """Проверка готовности БД (SELECT 1)."""
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"БД недоступна: {exc}",
        ) from exc
    return HealthResponse(status="ok")


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["auth"],
)
def register_user(
    user: UserCreate,
    db: Annotated[Session, Depends(get_db)],
) -> UserResponse:
    """Регистрация нового пользователя."""
    try:
        new_user = db_service.register_user(
            db=db,
            username=user.username,
            email=user.email,
            password=user.password,
        )
        return UserResponse.model_validate(new_user)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.post("/token", response_model=Token, tags=["auth"])
def login_for_access_token(
    user: UserLogin,
    db: Annotated[Session, Depends(get_db)],
) -> Token:
    """Авторизация по логину и паролю с выдачей JWT-токена."""
    access_token = db_service.authenticate_user(
        db=db,
        username=user.username,
        password=user.password,
    )
    return Token(access_token=access_token, token_type="bearer")


@router.post("/forward", response_model=PredictionResponse, tags=["predict"])
def forward_transaction(
    transaction: TransactionInput,
    db: Annotated[Session, Depends(get_db)],
) -> PredictionResponse:
    """Инференс модели для одной транзакции и сохранение результата в БД."""
    settings = get_settings()
    try:
        probability = ml_service.predict_transaction(transaction)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Модель недоступна: {exc}",
        ) from exc

    record = db_service.write_prediction(
        db=db,
        data=transaction,
        probability=probability,
        threshold=settings.fraud_threshold,
    )
    return PredictionResponse(
        probability=round(probability, 4),
        prediction=record.prediction,
        threshold=settings.fraud_threshold,
        history_id=record.id,
    )


@router.get("/history", response_model=list[TransactionHistory], tags=["history"])
def get_transaction_history(
    db: Annotated[Session, Depends(get_db)],
    limit: Annotated[int, Query(ge=1, le=1000)] = 100,
    offset: Annotated[int, Query(ge=0)] = 0,
    prediction: Annotated[int | None, Query(ge=0, le=1)] = None,
) -> list[TransactionHistory]:
    """История проверенных транзакций с пагинацией и фильтрацией по классу."""
    records = db_service.get_transaction_history(
        db=db,
        limit=limit,
        offset=offset,
        prediction=prediction,
    )
    return [TransactionHistory.model_validate(item) for item in records]


@router.delete(
    "/history",
    response_model=DeleteAllResponse,
    tags=["history"],
)
def clear_transaction_history(
    current_user: Annotated[str, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> DeleteAllResponse:
    """Защищённая JWT полная очистка истории предсказаний."""
    deleted_count = db_service.delete_all_transaction_history(db=db)
    return DeleteAllResponse(
        status="ok",
        deleted_count=deleted_count,
        detail=f"История очищена (удалено записей: {deleted_count}) пользователем {current_user}",
    )


@router.delete(
    "/history/{history_id}",
    response_model=DeleteResponse,
    tags=["history"],
)
def delete_transaction_history(
    history_id: int,
    current_user: Annotated[str, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> DeleteResponse:
    """Защищённое JWT удаление записи из истории по ID."""
    deleted = db_service.delete_transaction_history(db=db, record_id=history_id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Запись с ID {history_id} не найдена",
        )
    return DeleteResponse(
        status="ok",
        deleted_id=history_id,
        detail=f"Запись {history_id} успешно удалена пользователем {current_user}",
    )


@router.get("/stats", response_model=StatsResponse, tags=["meta"])
def get_service_stats(
    current_user: Annotated[str, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> StatsResponse:
    """Статистика вызовов и квантили latency (JWT). PRO-трек."""
    _ = current_user
    return stats_service.get_stats(db)
