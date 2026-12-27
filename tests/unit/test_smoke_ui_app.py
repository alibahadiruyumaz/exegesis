import logging
from collections.abc import Iterator
from types import ModuleType

import pytest
from fastapi.testclient import TestClient

# The status each canned case had before the clock fix; the fix must not change any of them.
CASE_STATUSES = {
    "normal": 200,
    "script": 200,
    "img-onerror": 200,
    "quotes-amp": 200,
    "s11": 200,
    "reason-proto": 200,
    "reason-constructor": 200,
    "reason-tostring": 200,
    "reason-no-source": 200,
    "disclaimer-empty": 200,
    "disclaimer-markup": 200,
    "retry-after-99999": 429,
    "retry-after-30": 429,
    "request-id-markup": 500,
    "wrong-type": 200,
    "html-content-type": 200,
}


@pytest.fixture(autouse=True)
def restore_logging() -> Iterator[None]:
    names = ("", "uvicorn", "uvicorn.error", "uvicorn.access")
    loggers = [logging.getLogger(name) for name in names]
    saved = [(list(item.handlers), item.level, item.propagate) for item in loggers]
    yield
    logging.captureWarnings(False)
    for item, (handlers, level, propagate) in zip(loggers, saved, strict=True):
        item.handlers = handlers
        item.setLevel(level)
        item.propagate = propagate


@pytest.fixture
def smoke(restore_logging: None) -> ModuleType:
    # Imported here, not at the top: importing it replaces the log configuration.
    import smoke_ui_app

    return smoke_ui_app


def test_a_question_that_is_not_a_case_name_gets_the_fake_answer(smoke: ModuleType) -> None:
    http = TestClient(smoke.app)

    response = http.post("/ask", json={"question": "soru"})

    assert response.status_code == 200
    assert response.json()["answer"] == smoke.IMG


def test_every_case_keeps_its_status(smoke: ModuleType) -> None:
    http = TestClient(smoke.app)

    statuses = {
        name: http.post("/ask", json={"question": name}).status_code for name in smoke.CASES
    }

    assert statuses == CASE_STATUSES
