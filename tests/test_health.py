from fastapi.testclient import TestClient

from exegesis.api.app import create_app


def test_returns_ok_when_health_is_requested() -> None:
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
