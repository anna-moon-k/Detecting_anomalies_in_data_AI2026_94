from collections.abc import Generator
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from db.database import get_db
from db.models import Base
from main import create_app

SQLALCHEMY_TEST_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db() -> Generator[Session, None, None]:
    """Подменяет боевую сессию PostgreSQL на тестовую SQLite в памяти."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    """Создаёт чистую БД в памяти и тестовый клиент перед каждым тестом."""
    Base.metadata.create_all(bind=engine)
    app = create_app()
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    Base.metadata.drop_all(bind=engine)


def test_get_info(client: TestClient) -> None:
    response = client.get("/info")
    assert response.status_code == 200
    data = response.json()
    assert "title" in data
    assert "model_name" in data
    assert isinstance(data["features"], list)


def test_forward_validation_error_422(client: TestClient) -> None:
    bad_payload = {
        "merchant": "Test Shop",
        "amt": "not-a-number",
    }
    response = client.post("/forward", json=bad_payload)
    assert response.status_code == 422


def test_delete_history_unauthorized(client: TestClient) -> None:
    response = client.delete("/history/1")
    assert response.status_code in (401, 403)


def test_forward_success(client: TestClient) -> None:
    valid_transaction = {
        "trans_date_trans_time": "2026-12-20 00:07:25",
        "merchant": "fraud_Kirlin and Sons",
        "category": "personal_care",
        "amt": 125.50,
        "gender": "M",
        "city": "Columbia",
        "state": "SC",
        "city_pop": 333497,
        "job": "Mechanical engineer",
        "dob": "1988-03-19",
        "lat": 33.9659,
        "long": -80.9355,
        "merch_lat": 33.986391,
        "merch_long": -81.200714,
    }

    with patch("services.ml_services.ml_service.predict_transaction", return_value=0.96):
        response = client.post("/forward", json=valid_transaction)

    assert response.status_code == 200
    data = response.json()
    assert data["probability"] == 0.96
    assert data["prediction"] == 1
    assert data["history_id"] == 1

    history_resp = client.get("/history")
    assert history_resp.status_code == 200
    assert len(history_resp.json()) == 1
