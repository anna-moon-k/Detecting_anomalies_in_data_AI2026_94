"""Подготовка признаков для обучения и инференса."""

from typing import Any

import numpy as np
import numpy.typing as npt
import pandas as pd

from detecting_anomalies.core.config import get_settings


class FeatureBuilder:
    """Единый билдер признаков для обучения и для API."""

    def __init__(self) -> None:
        """Читает список признаков из конфигурации."""
        self.settings = get_settings()
        self.feature_columns: list[str] = self.settings.feature_columns

    @staticmethod
    def haversine_km(
        lat1: npt.NDArray[Any],
        lon1: npt.NDArray[Any],
        lat2: npt.NDArray[Any],
        lon2: npt.NDArray[Any],
    ) -> npt.NDArray[Any]:
        """Считает расстояние между точками на карте в километрах (формула гаверсинуса)."""
        radius_km = 6371.0
        p1 = np.radians(lat1)
        p2 = np.radians(lat2)
        dp = np.radians(lat2 - lat1)
        dl = np.radians(lon2 - lon1)
        a = np.sin(dp / 2.0) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2.0) ** 2
        res: npt.NDArray[Any] = radius_km * 2.0 * np.arctan2(np.sqrt(a), np.sqrt(1.0 - a))
        return res

    def build(self, df: pd.DataFrame, is_training: bool = False) -> pd.DataFrame:
        """Готовит признаки из сырых колонок транзакции."""
        result = df.copy()

        trans_dt = pd.to_datetime(result["trans_date_trans_time"])
        result["hour"] = trans_dt.dt.hour
        result["day_of_week"] = trans_dt.dt.dayofweek

        dob_dt = pd.to_datetime(result["dob"])
        result["age"] = (trans_dt - dob_dt).dt.days // 365

        result["merchant"] = result["merchant"].str.replace("^fraud_", "", regex=True)
        result["distance_km"] = self.haversine_km(
            result["lat"].to_numpy(dtype=np.float64),
            result["long"].to_numpy(dtype=np.float64),
            result["merch_lat"].to_numpy(dtype=np.float64),
            result["merch_long"].to_numpy(dtype=np.float64),
        )

        cols = self.feature_columns + (["is_fraud"] if is_training else [])
        return result[cols]
