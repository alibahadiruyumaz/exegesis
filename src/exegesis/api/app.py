"""FastAPI application factory."""

from typing import Literal

from fastapi import FastAPI
from pydantic import BaseModel

from exegesis.api.errors import install_error_handling
from exegesis.api.request_id import RequestIdMiddleware


class HealthResponse(BaseModel):
    status: Literal["ok"]


def create_app() -> FastAPI:
    """Build the application. A factory keeps tests free of import-time state."""
    app = FastAPI(title="Exegesis")
    install_error_handling(app)
    # Added last, so it wraps the error handling: a 500 response gets the id too.
    app.add_middleware(RequestIdMiddleware)

    @app.get("/health")
    def health() -> HealthResponse:
        return HealthResponse(status="ok")

    return app
