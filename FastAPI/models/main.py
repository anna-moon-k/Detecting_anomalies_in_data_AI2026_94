"""Точка входа для офлайн-обучения модели.

Запускать отдельно от API:
    python -m models.main

Сохраняет артефакт в путь из Settings.model_path (по умолчанию .artifacts/z_v3.cbm).
"""

from models.process_data import ProcessData
from models.train_model import TrainModel


def main() -> None:
    """Загружает данные, обучает CatBoost, печатает метрики и сохраняет .cbm."""
    df_train_clean, df_test_clean = ProcessData().process_data()
    model = TrainModel(df_train_clean, df_test_clean)
    model.train()
    model.evaluate()
    model.save()


if __name__ == "__main__":
    main()
