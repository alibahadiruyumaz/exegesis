"""FastAPI application factory."""

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok"]


def create_app() -> FastAPI:
    """Build the application. A factory keeps tests free of import-time state."""
    app = FastAPI(title="Exegesis")

    @app.get("/health")
    def health() -> HealthResponse:
        return HealthResponse(status="ok")

    return app
