"""Централизованная конфигурация сервиса.

Все секреты и параметры читаются из переменных окружения.
Значения по умолчанию удобны для локальной разработки.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Настройки приложения: БД, JWT, модель, пороги.

    Параметры:
    - database_url: строка подключения SQLAlchemy к PostgreSQL.
    - jwt_secret_key: секрет для подписи JWT (только через env в проде).
    - jwt_algorithm: алгоритм подписи токена.
    - access_token_expire_minutes: время жизни access-токена в минутах.
    - model_name: имя файла модели CatBoost (.cbm).
    - model_dir: каталог с артефактами модели.
    - fraud_threshold: порог вероятности, выше которого транзакция = фрод.
    - app_title / app_version / app_description: метаданные для /info и Swagger.
    - catboost_*: гиперпараметры обучения (используются в TrainModel).
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/fraud_db"

    jwt_secret_key: str = "dev-secret-key-change-me"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    model_name: str = "z_v3.cbm"
    model_dir: str = ".artifacts"
    fraud_threshold: float = 0.85

    app_title: str = "Fraud Detection ML Service"
    app_version: str = "1.0.0"
    app_description: str = (
        "Веб-сервис детекции мошеннических транзакций на базе CatBoost. "
        "Принимает данные транзакции, возвращает вероятность фрода и бинарный вердикт."
    )

    catboost_iterations: int = 1500
    catboost_learning_rate: float = 0.05
    catboost_depth: int = 8
    catboost_auto_class_weights: str = "Balanced"
    catboost_eval_metric: str = "Logloss"
    catboost_early_stopping_rounds: int = 100
    catboost_random_seed: int = 42
    catboost_verbose: int = 100

    feature_columns: list[str] = [
        "merchant",
        "category",
        "amt",
        "gender",
        "city",
        "state",
        "city_pop",
        "job",
        "hour",
        "day_of_week",
        "age",
        "distance_km",
    ]
    cat_features: list[str] = [
        "merchant",
        "category",
        "gender",
        "city",
        "state",
        "job",
    ]

    @property
    def model_path(self) -> str:
        """Полный путь к файлу модели."""
        return f"{self.model_dir.rstrip('/')}/{self.model_name}"


@lru_cache
def get_settings() -> Settings:
    """Возвращает кэшированный экземпляр настроек (singleton)."""
    return Settings()
