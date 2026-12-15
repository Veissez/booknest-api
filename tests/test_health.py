import logging

import psycopg
import pytest
from fastapi.testclient import TestClient

from main import app


def unavailable(*args: object, **kwargs: object) -> None:
    raise psycopg.OperationalError("private-dsn-marker")


def test_database_unavailable(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(psycopg, "connect", unavailable)
    monkeypatch.setattr(logging.getLogger("booknest"), "handlers", [caplog.handler])
    with TestClient(app) as client:
        response = client.get(
            "/health", headers={"X-Request-ID": "booknest-db-failure"}
        )
    assert response.status_code == 503
    assert response.json() == {"status": "unhealthy", "database": "unavailable"}
    assert response.headers["X-Request-ID"] == "booknest-db-failure"
    output = caplog.text
    assert "database unavailable" in output
    assert "booknest-db-failure" in output
    assert "private-dsn-marker" not in output
