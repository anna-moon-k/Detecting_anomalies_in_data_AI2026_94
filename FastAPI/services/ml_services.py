"""Сервис инференса: загрузка CatBoost и предсказание по одной транзакции."""

from functools import lru_cache

import pandas as pd
from catboost import CatBoostClassifier

from core.config import Settings, get_settings
from core.features import FeatureBuilder
from schemas.schemas import TransactionInput


class MlService:
    """Обёртка над CatBoostClassifier для API.

    Путь к модели и имя файла берутся из Settings.
    Модель кэшируется в памяти (lru_cache на уровне загрузки).
    """

    def __init__(self, settings: Settings | None = None) -> None:
        """Сохраняет settings и билдер признаков."""
        self.settings = settings or get_settings()
        self.feature_builder = FeatureBuilder()

    def load_model(self, name: str | None = None) -> CatBoostClassifier:
        """Загружает модель CatBoost из model_dir и кэширует её."""
        model_name = name or self.settings.model_name
        return _load_model_cached(self.settings.model_dir, model_name)

    def prepare_single_transaction(self, data: TransactionInput) -> pd.DataFrame:
        """Превращает Pydantic-модель в DataFrame и строит признаки для модели."""
        df = pd.DataFrame([data.model_dump()])
        return self.feature_builder.build(df, is_training=False)

    def predict_transaction(
        self,
        data: TransactionInput,
        model_name: str | None = None,
    ) -> float:
        """Возвращает вероятность того, что транзакция мошенническая (класс 1)."""
        model = self.load_model(model_name)
        df = self.prepare_single_transaction(data)
        return float(model.predict_proba(df)[:, 1][0])


@lru_cache(maxsize=3)
def _load_model_cached(model_dir: str, name: str) -> CatBoostClassifier:
    """Внутренняя кэшируемая загрузка .cbm-файла."""
    model = CatBoostClassifier()
    path = f"{model_dir.rstrip('/')}/{name}"
    model.load_model(path)
    return model


ml_service = MlService()
