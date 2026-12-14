import pytest
from fastapi.testclient import TestClient

from main import app


def test_routes() -> None:
    with TestClient(app) as client:
        assert client.get("/").json() == {"message": "Hello World"}
        response = client.get("/version")
        assert response.status_code == 200
        assert response.json() == {"version": "0.2.0", "team": "BookNest"}


@pytest.mark.parametrize("incoming", ["booknest-test-1", "", "invalid id"])
def test_request_id(incoming: str) -> None:
    with TestClient(app) as client:
        response = client.get("/version", headers={"X-Request-ID": incoming})
        actual = response.headers["X-Request-ID"]
        assert response.status_code == 200
        if incoming == "booknest-test-1":
            assert actual == incoming
        else:
            assert len(actual) == 32
            assert all(char in "0123456789abcdef" for char in actual)
