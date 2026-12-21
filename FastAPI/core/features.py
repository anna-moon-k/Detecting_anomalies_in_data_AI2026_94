"""Подготовка признаков для обучения и инференса."""

import numpy as np
import pandas as pd

from core.config import get_settings


class FeatureBuilder:
    """Единый билдер признаков для обучения и для API.

    Считает производные поля (час, день недели, возраст, расстояние)
    и возвращает DataFrame только с нужными колонками.
    """

    def __init__(self) -> None:
        """Читает список признаков из конфигурации."""
        self.settings = get_settings()
        self.feature_columns = self.settings.feature_columns

    @staticmethod
    def haversine_km(
        lat1: pd.Series | np.ndarray,
        lon1: pd.Series | np.ndarray,
        lat2: pd.Series | np.ndarray,
        lon2: pd.Series | np.ndarray,
    ) -> pd.Series | np.ndarray:
        """Считает расстояние между точками на карте в километрах (формула гаверсинуса)."""
        r = 6371.0
        p1, p2 = np.radians(lat1), np.radians(lat2)
        dp = np.radians(lat2 - lat1)
        dl = np.radians(lon2 - lon1)
        a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
        return r * 2 * np.arctan2(np.sqrt(a), np.sqrt(1 - a))

    def build(self, df: pd.DataFrame, is_training: bool = False) -> pd.DataFrame:
        """Готовит признаки из сырых колонок транзакции.

        Параметры:
        - df: исходный DataFrame с полями банка (trans_date_trans_time, dob, lat, ...).
        - is_training: если True, сохраняет целевую колонку is_fraud.

        Возвращает DataFrame только с feature_columns (+ is_fraud при обучении).
        """
        df = df.copy()

        trans_dt = pd.to_datetime(df["trans_date_trans_time"])
        df["hour"] = trans_dt.dt.hour
        df["day_of_week"] = trans_dt.dt.dayofweek

        dob_dt = pd.to_datetime(df["dob"])
        df["age"] = (trans_dt - dob_dt).dt.days // 365

        df["merchant"] = df["merchant"].str.replace("^fraud_", "", regex=True)
        df["distance_km"] = self.haversine_km(
            df["lat"], df["long"], df["merch_lat"], df["merch_long"]
        )

        cols = self.feature_columns + (["is_fraud"] if is_training else [])
        return df[cols]


def haversine_km(
    lat1: pd.Series | np.ndarray,
    lon1: pd.Series | np.ndarray,
    lat2: pd.Series | np.ndarray,
    lon2: pd.Series | np.ndarray,
) -> pd.Series | np.ndarray:
    """Обёртка над FeatureBuilder.haversine_km."""
    return FeatureBuilder.haversine_km(lat1, lon1, lat2, lon2)


def build_features(df: pd.DataFrame, is_training: bool = False) -> pd.DataFrame:
    """Обёртка над FeatureBuilder.build для старого кода обучения."""
    return FeatureBuilder().build(df, is_training=is_training)
