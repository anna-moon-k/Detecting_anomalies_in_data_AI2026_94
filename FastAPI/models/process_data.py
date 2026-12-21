"""Загрузка и подготовка данных Kaggle fraud-detection для обучения."""

import os

import kagglehub
import pandas as pd

from core.features import FeatureBuilder


class ProcessData:
    """Скачивает датасет kartik2112/fraud-detection и готовит train/test признаки.

    Использует FeatureBuilder, чтобы признаки при обучении совпадали с API.
    """

    def __init__(self) -> None:
        """Скачивает датасет и читает fraudTrain.csv / fraudTest.csv."""
        self.data_path = kagglehub.dataset_download("kartik2112/fraud-detection")
        self.train_path = os.path.join(self.data_path, "fraudTrain.csv")
        self.test_path = os.path.join(self.data_path, "fraudTest.csv")

        self.df_train = pd.read_csv(self.train_path)
        self.df_test = pd.read_csv(self.test_path)
        self.feature_builder = FeatureBuilder()

    def process_data(self) -> tuple[pd.DataFrame, pd.DataFrame]:
        """Возвращает очищенные train и test DataFrame с is_fraud."""
        df_train_clean = self.feature_builder.build(self.df_train, is_training=True)
        df_test_clean = self.feature_builder.build(self.df_test, is_training=True)
        return df_train_clean, df_test_clean
