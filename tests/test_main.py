import psycopg
import pytest
from fastapi.testclient import TestClient

from main import app
from settings import settings

client = TestClient(app)


def test_root() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Hello World"}


def test_version() -> None:
    response = client.get("/version")
    assert response.status_code == 200
    assert response.json() == {"version": app.version, "team": "BookNest"}


def test_health_ok() -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "database": "ok"}


def test_health_database_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(settings, "database_url", "postgresql://127.0.0.1:1/booknest")
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json() == {"status": "unhealthy", "database": "unavailable"}


def test_migrations_applied() -> None:
    with psycopg.connect(settings.database_url, connect_timeout=3) as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT table_name FROM information_schema.tables WHERE table_schema='public'"
            ).fetchall()
        }
    assert {"alembic_version", "books"} <= tables


def test_book_statuses() -> None:
    response = client.get("/books/statuses")
    assert response.status_code == 200
    assert response.json() == {}
