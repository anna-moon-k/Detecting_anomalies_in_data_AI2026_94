"""Обучение и оценка CatBoost-модели детекции фрода."""

import pandas as pd
from catboost import CatBoostClassifier
from sklearn.metrics import average_precision_score, classification_report

from core.config import get_settings


class TrainModel:
    def __init__(self, df_train: pd.DataFrame, df_test: pd.DataFrame):
        """Инициализирует данные и конфигурацию улучшенной модели CatBoost.

        Отделяет признаки (X) от целевой переменной (y), определяет
        категориальные признаки и задаёт параметры классификатора из Settings:
        - iterations: максимальное количество решающих деревьев.
        - learning_rate: скорость обучения модели.
        - depth: глубина каждого дерева для поиска более сложных правил.
        - auto_class_weights="Balanced": увеличивает штраф за пропуск фрода,
          компенсируя сильный дисбаланс классов.
        - eval_metric="Logloss": функция оценки ошибки для отслеживания прогресса
          на тесте.
        - early_stopping_rounds: останавливает обучение, если качество на тесте
          не растёт N итераций.
        - random_seed: фиксирует случайность для воспроизводимости.
        - verbose: выводит лог обучения каждые N итераций.
        """
        settings = get_settings()

        self.X_train = df_train.drop(columns=["is_fraud"])
        self.y_train = df_train["is_fraud"]

        self.X_test = df_test.drop(columns=["is_fraud"])
        self.y_test = df_test["is_fraud"]

        self.cat_features = list(settings.cat_features)
        self.default_save_path = settings.model_path
        self.eval_thresholds = [0.85, 0.90, 0.93, 0.95]

        self.model = CatBoostClassifier(
            iterations=settings.catboost_iterations,
            learning_rate=settings.catboost_learning_rate,
            depth=settings.catboost_depth,
            auto_class_weights=settings.catboost_auto_class_weights,
            cat_features=self.cat_features,
            eval_metric=settings.catboost_eval_metric,
            early_stopping_rounds=settings.catboost_early_stopping_rounds,
            random_seed=settings.catboost_random_seed,
            verbose=settings.catboost_verbose,
        )

    def train(self) -> None:
        """Обучает модель на тренировочной выборке с контролем качества на тесте."""
        self.model.fit(
            self.X_train,
            self.y_train,
            eval_set=(self.X_test, self.y_test),
            use_best_model=True,
        )

    def evaluate(self) -> None:
        """Оценивает качество модели сразу для нескольких порогов уверенности."""
        probs = self.model.predict_proba(self.X_test)[:, 1]
        print(
            f"Общий PR-AUC модели: {average_precision_score(self.y_test, probs):.4f}\n"
        )

        for threshold in self.eval_thresholds:
            preds = (probs >= threshold).astype(int)
            print(f"Отчет при пороге {threshold}:")
            print(classification_report(self.y_test, preds))

    def save(self, path: str | None = None) -> None:
        """Сохраняет обученную модель в бинарный файл формата .cbm.

        По умолчанию путь берётся из Settings.model_path (.artifacts/z_v3.cbm).
        """
        save_path = path or self.default_save_path
        self.model.save_model(save_path)
