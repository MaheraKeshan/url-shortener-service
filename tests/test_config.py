
import importlib

import pytest

import app.config as config


def test_default_code_length(monkeypatch):
    monkeypatch.delenv("CODE_LENGTH", raising=False)

    reloaded = importlib.reload(config)

    assert reloaded.CODE_LENGTH == 7


@pytest.mark.parametrize(
    "value",
    ["2", "33", "0", "-1"],
)
def test_invalid_code_length(monkeypatch, value):
    monkeypatch.setenv("CODE_LENGTH", value)

    with pytest.raises(ValueError):
        importlib.reload(config)

    monkeypatch.setenv("CODE_LENGTH", "7")
    importlib.reload(config)


def test_non_integer_code_length(monkeypatch):
    monkeypatch.setenv("CODE_LENGTH", "invalid")

    with pytest.raises(ValueError):
        importlib.reload(config)

    monkeypatch.setenv("CODE_LENGTH", "7")
    importlib.reload(config)


def test_empty_database_url(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", " ")

    with pytest.raises(ValueError):
        importlib.reload(config)

    monkeypatch.delenv("DATABASE_URL", raising=False)
    importlib.reload(config)


def test_invalid_base_url(monkeypatch):
    monkeypatch.setenv("BASE_URL", "ftp://example.com")

    with pytest.raises(ValueError):
        importlib.reload(config)

    monkeypatch.setenv("BASE_URL", "http://localhost:8000")
    importlib.reload(config)
