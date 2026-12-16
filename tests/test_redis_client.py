
import importlib

import pytest

import app.redis_client as redis_client_module


def test_empty_redis_key_prefix_is_rejected(monkeypatch):
    monkeypatch.setenv("REDIS_KEY_PREFIX", " ")

    try:
        with pytest.raises(
            ValueError,
            match="REDIS_KEY_PREFIX cannot be empty",
        ):
            importlib.reload(redis_client_module)
    finally:
        monkeypatch.setenv(
            "REDIS_KEY_PREFIX",
            "url_shortener:test:rate_limit:",
        )
        importlib.reload(redis_client_module)
