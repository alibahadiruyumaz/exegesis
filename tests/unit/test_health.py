import tomllib
from pathlib import Path

from fastapi.testclient import TestClient

from exegesis.api.app import create_app

PYPROJECT = Path(__file__).parents[2] / "pyproject.toml"


def test_returns_ok_when_health_is_requested() -> None:
    client = TestClient(create_app())

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_the_api_schema_reports_the_version_in_pyproject() -> None:
    project = tomllib.loads(PYPROJECT.read_text(encoding="utf-8"))["project"]

    response = TestClient(create_app()).get("/openapi.json")

    assert response.json()["info"]["version"] == project["version"]
