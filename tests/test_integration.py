import psycopg
from fastapi.testclient import TestClient

from main import app
from settings import settings


def test_real_database() -> None:
    with psycopg.connect(settings.database_url, connect_timeout=3) as connection:
        assert connection.execute("SELECT 1").fetchone() == (1,)
    with TestClient(app) as client:
        response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "database": "ok"}
