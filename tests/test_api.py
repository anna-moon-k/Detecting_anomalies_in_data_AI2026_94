from collections.abc import Generator
from pathlib import Path
from typing import Any
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from detecting_anomalies.core.config import get_settings
from detecting_anomalies.db.database import Base
from detecting_anomalies.db.database import get_db
from detecting_anomalies.main import create_app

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


def _sample_transaction() -> dict[str, Any]:
    return {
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

    bad_date_payload = _sample_transaction()
    bad_date_payload["dob"] = "not-a-valid-date"
    response_date = client.post("/forward", json=bad_date_payload)
    assert response_date.status_code == 422


def test_protected_endpoints_unauthorized(client: TestClient) -> None:
    assert client.delete("/history/1").status_code in (401, 403)
    assert client.delete("/history").status_code in (401, 403)
    assert client.get("/stats").status_code in (401, 403)

    bad_headers = {"Authorization": "Bearer invalid.jwt.token"}
    assert client.delete("/history", headers=bad_headers).status_code == 401


def test_forward_auth_stats_and_delete_flow(client: TestClient) -> None:
    valid_transaction = _sample_transaction()

    with patch(
        "detecting_anomalies.services.ml_services.ml_service.predict_transaction",
        return_value=0.96,
    ):
        response = client.post("/forward", json=valid_transaction)
        response_second = client.post("/forward", json=valid_transaction)

    assert response.status_code == 200
    assert response_second.status_code == 200
    data = response.json()
    assert data["probability"] == 0.96
    assert data["prediction"] == 1
    assert data["history_id"] == 1

    history_resp = client.get("/history")
    assert history_resp.status_code == 200
    assert len(history_resp.json()) == 2

    reg_resp = client.post(
        "/register",
        json={"username": "tester", "email": "tester@example.com", "password": "secret123"},
    )
    assert reg_resp.status_code == 201

    token_resp = client.post(
        "/token",
        json={"username": "tester", "password": "secret123"},
    )
    assert token_resp.status_code == 200
    headers = {"Authorization": f"Bearer {token_resp.json()['access_token']}"}

    stats_resp = client.get("/stats", headers=headers)
    assert stats_resp.status_code == 200
    assert stats_resp.json()["total_predictions"] == 2
    assert stats_resp.json()["fraud_detected"] == 2

    del_one = client.delete("/history/1", headers=headers)
    assert del_one.status_code == 200
    assert client.delete("/history/1", headers=headers).status_code == 404

    clear_resp = client.delete("/history", headers=headers)
    assert clear_resp.status_code == 200
    assert clear_resp.json()["deleted_count"] == 1


def test_real_model_inference_if_artifact_exists(client: TestClient) -> None:
    settings = get_settings()
    if not Path(settings.model_path).exists():
        pytest.skip("Файл модели .artifacts/z_v3.cbm отсутствует")

    response = client.post("/forward", json=_sample_transaction())
    assert response.status_code == 200
    data = response.json()
    assert 0.0 <= data["probability"] <= 1.0
    assert data["prediction"] in (0, 1)
