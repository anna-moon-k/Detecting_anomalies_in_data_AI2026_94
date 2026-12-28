"""Точка входа пакета для запуска веб-сервиса."""

import uvicorn


def main() -> None:
    """Запускает HTTP-сервер Uvicorn с приложением FastAPI."""
    uvicorn.run(
        "detecting_anomalies.main:app",
        host="0.0.0.0",
        port=8000,
    )


if __name__ == "__main__":
    main()
