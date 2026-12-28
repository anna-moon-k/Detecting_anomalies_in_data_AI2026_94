"""Сервис подсчёта статистики вызовов и квантилей времени ответа."""

from collections import deque

import numpy as np
from sqlalchemy import func
from sqlalchemy import select
from sqlalchemy.orm import Session

from detecting_anomalies.db.models import TransactionHistoryORM
from detecting_anomalies.schemas.schemas import StatsResponse


class StatsService:
    """Автоматический сбор статистики HTTP-запросов и метрик из БД."""

    def __init__(self, max_samples: int = 10_000) -> None:
        self.total_requests: int = 0
        self.latencies_ms: deque[float] = deque(maxlen=max_samples)

    def record_request(self, duration_ms: float) -> None:
        """Фиксирует каждый обработанный HTTP-запрос и время его выполнения."""
        self.total_requests += 1
        self.latencies_ms.append(duration_ms)

    def get_stats(self, db: Session) -> StatsResponse:
        """Вычисляет статистику по БД и квантили времени ответа."""
        total_predictions = int(
            db.scalar(select(func.count()).select_from(TransactionHistoryORM)) or 0
        )

        fraud_detected = int(
            db.scalar(
                select(func.count())
                .select_from(TransactionHistoryORM)
                .where(TransactionHistoryORM.prediction == 1)
            )
            or 0
        )

        if self.latencies_ms:
            arr = np.array(self.latencies_ms, dtype=float)
            p50 = float(np.percentile(arr, 50))
            p95 = float(np.percentile(arr, 95))
            p99 = float(np.percentile(arr, 99))
        else:
            p50 = p95 = p99 = 0.0

        return StatsResponse(
            total_requests=self.total_requests,
            total_predictions=total_predictions,
            fraud_detected=fraud_detected,
            latency_p50_ms=round(p50, 2),
            latency_p95_ms=round(p95, 2),
            latency_p99_ms=round(p99, 2),
        )


stats_service = StatsService()
