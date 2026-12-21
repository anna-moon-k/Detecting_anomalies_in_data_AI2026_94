"""Pydantic v2-схемы запросов и ответов API."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class TransactionInput(BaseModel):
    """Форма, которую присылает банк для проверки одной транзакции."""

    trans_date_trans_time: str  # "2026-12-20 00:07:25"
    merchant: str
    category: str
    amt: float
    gender: str
    city: str
    state: str
    city_pop: int
    job: str
    dob: str  # "2005-12-27"
    lat: float
    long: float
    merch_lat: float
    merch_long: float


class TransactionHistory(TransactionInput):
    """Схема ответа API и чтения из БД (все поля входа + id, prediction, query_date)."""

    id: int
    prediction: int  # 0 или 1 (вердикт модели)
    query_date: datetime

    model_config = ConfigDict(from_attributes=True)


class PredictionResponse(BaseModel):
    """Ответ POST /forward: вероятность, бинарный вердикт и id записи в истории."""

    probability: float = Field(..., description="Вероятность фрода [0, 1]")
    prediction: int = Field(..., description="1 = фрод, 0 = норма")
    threshold: float = Field(..., description="Порог, по которому вынесен вердикт")
    history_id: int = Field(..., description="id записи в transaction_history")


class UserCreate(BaseModel):
    """Тело запроса регистрации пользователя."""

    username: str = Field(..., min_length=3, max_length=100)
    email: EmailStr
    password: str = Field(..., min_length=6, max_length=128)


class UserLogin(BaseModel):
    """Тело запроса логина (альтернатива form-data)."""

    username: str
    password: str


class Token(BaseModel):
    """Ответ с JWT access-токеном."""

    access_token: str
    token_type: str = "bearer"


class ServiceInfo(BaseModel):
    """Краткое описание сервиса и модели для GET /info."""

    title: str
    version: str
    description: str
    model_name: str
    fraud_threshold: float
    features: list[str]


class HealthResponse(BaseModel):
    """Ответ GET /health."""

    status: str = "ok"


class UserResponse(BaseModel):
    """Безопасный ответ после регистрации пользователя (без пароля)."""

    id: int
    username: str
    email: EmailStr

    model_config = ConfigDict(from_attributes=True)


class DeleteResponse(BaseModel):
    """Типизированный ответ на удаление записи из истории."""

    status: str
    deleted_id: int
    detail: str

class StatsResponse(BaseModel):
    """Статистика работы сервиса."""

    total_requests: int = Field(..., description="Всего обработано HTTP-запросов")
    total_predictions: int = Field(..., description="Всего проверено транзакций в БД")
    fraud_detected: int = Field(..., description="Количество выявленных мошеннических операций")
    latency_p50_ms: float = Field(..., description="Медиана времени ответа (мс)")
    latency_p95_ms: float = Field(..., description="95-й квантиль времени ответа (мс)")
    latency_p99_ms: float = Field(..., description="99-й квантиль времени ответа (мс)")
