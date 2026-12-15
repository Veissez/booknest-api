import pytest
from pydantic import ValidationError

from settings import Settings


@pytest.mark.parametrize("value", ["1", "30"])
def test_timeout_bounds(value: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_CONNECT_TIMEOUT", value)
    assert Settings(_env_file=None).db_connect_timeout == int(value)


def test_default_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DB_CONNECT_TIMEOUT", raising=False)
    assert Settings(_env_file=None).db_connect_timeout == 3


@pytest.mark.parametrize("value", ["0", "-1", "31", "not-a-number"])
def test_invalid_timeout(value: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DB_CONNECT_TIMEOUT", value)
    monkeypatch.setenv("DATABASE_URL", "private-dsn-marker")
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None)
    message = str(error.value)
    assert "db_connect_timeout" in message
    assert "private-dsn-marker" not in message
    assert "input_value" not in message
