"""Точка входа для офлайн-обучения модели."""

from detecting_anomalies.models.process_data import ProcessData
from detecting_anomalies.models.train_model import TrainModel


def main() -> None:
    """Загружает данные, обучает CatBoost, печатает метрики и сохраняет .cbm."""
    df_train_clean, df_test_clean = ProcessData().process_data()
    model = TrainModel(df_train_clean, df_test_clean)
    model.train()
    model.evaluate()
    model.save()


if __name__ == "__main__":
    main()
