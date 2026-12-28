"""Точка входа FastAPI-приложения."""

import time

from fastapi import FastAPI
from fastapi import Request
from fastapi import Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.base import RequestResponseEndpoint

from detecting_anomalies.api.endpoints import router
from detecting_anomalies.core.config import get_settings
from detecting_anomalies.services.stats_service import stats_service


class LatencyMiddleware(BaseHTTPMiddleware):
    """Замеряет время ответа каждого HTTP-запроса и пишет в StatsService."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        started = time.perf_counter()
        response: Response = await call_next(request)
        duration_ms = (time.perf_counter() - started) * 1000.0
        stats_service.record_request(duration_ms)
        return response


def create_app() -> FastAPI:
    """Фабрика приложения: title/version из config, роутер и middleware latency."""
    settings = get_settings()
    app = FastAPI(
        title=settings.app_title,
        version=settings.app_version,
        description=settings.app_description,
    )
    app.add_middleware(LatencyMiddleware)
    app.include_router(router)
    return app


app = create_app()
