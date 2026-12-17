
import importlib

import pytest

import app.config as config


def reload_config(monkeypatch, **settings):
    for key, value in settings.items():
        if value is None:
            monkeypatch.delenv(key, raising=False)
        else:
            monkeypatch.setenv(key, str(value))

    return importlib.reload(config)


def test_default_code_length(monkeypatch):
    monkeypatch.delenv("CODE_LENGTH", raising=False)
    reloaded = importlib.reload(config)

    assert reloaded.CODE_LENGTH == 7


@pytest.mark.parametrize("value", ["2", "33", "0", "-1"])
def test_invalid_code_length(monkeypatch, value):
    with pytest.raises(ValueError):
        reload_config(monkeypatch, CODE_LENGTH=value)

    reload_config(monkeypatch, CODE_LENGTH="7")


def test_non_integer_code_length(monkeypatch):
    with pytest.raises(ValueError):
        reload_config(monkeypatch, CODE_LENGTH="invalid")

    reload_config(monkeypatch, CODE_LENGTH="7")


def test_empty_database_url(monkeypatch):
    with pytest.raises(ValueError):
        reload_config(monkeypatch, DATABASE_URL=" ")

    reload_config(monkeypatch, DATABASE_URL=None)


def test_invalid_base_url(monkeypatch):
    with pytest.raises(ValueError):
        reload_config(monkeypatch, BASE_URL="ftp://example.com")

    reload_config(monkeypatch, BASE_URL="http://localhost:8000")


def test_default_environment(monkeypatch):
    reloaded = reload_config(monkeypatch, APP_ENV=None)

    assert reloaded.APP_ENV == "development"
    assert reloaded.IS_PRODUCTION is False


@pytest.mark.parametrize(
    "value",
    ["invalid", "staging", "prod"],
)
def test_invalid_environment(monkeypatch, value):
    with pytest.raises(ValueError, match="APP_ENV"):
        reload_config(monkeypatch, APP_ENV=value)

    reload_config(monkeypatch, APP_ENV="development")


def test_database_pool_defaults(monkeypatch):
    reloaded = reload_config(
        monkeypatch,
        DB_POOL_SIZE=None,
        DB_MAX_OVERFLOW=None,
        DB_POOL_TIMEOUT=None,
        DB_POOL_RECYCLE=None,
        DB_POOL_PRE_PING=None,
    )

    assert reloaded.DB_POOL_SIZE == 5
    assert reloaded.DB_MAX_OVERFLOW == 10
    assert reloaded.DB_POOL_TIMEOUT == 30
    assert reloaded.DB_POOL_RECYCLE == 1800
    assert reloaded.DB_POOL_PRE_PING is True


def test_zero_database_pool_overflow(monkeypatch):
    reloaded = reload_config(
        monkeypatch,
        DB_MAX_OVERFLOW="0",
    )

    assert reloaded.DB_MAX_OVERFLOW == 0


@pytest.mark.parametrize(
    "value",
    ["invalid", "-1", "101"],
)
def test_invalid_database_pool_size(monkeypatch, value):
    with pytest.raises(ValueError):
        reload_config(monkeypatch, DB_POOL_SIZE=value)

    reload_config(monkeypatch, DB_POOL_SIZE="5")


@pytest.mark.parametrize(
    "value",
    ["invalid", "maybe", "2"],
)
def test_invalid_database_pool_pre_ping(monkeypatch, value):
    with pytest.raises(ValueError):
        reload_config(monkeypatch, DB_POOL_PRE_PING=value)

    reload_config(monkeypatch, DB_POOL_PRE_PING="true")


def test_authenticated_redis_url(monkeypatch):
    reloaded = reload_config(
        monkeypatch,
        REDIS_URL="rediss://default:secret@example.com:6380/0",
    )

    assert reloaded.REDIS_URL.startswith("rediss://")


def test_invalid_redis_url(monkeypatch):
    with pytest.raises(ValueError):
        reload_config(monkeypatch, REDIS_URL="http://localhost:6379")

    reload_config(
        monkeypatch,
        REDIS_URL="redis://localhost:6380/0",
    )


def test_production_requires_postgres(monkeypatch):
    with pytest.raises(ValueError, match="PostgreSQL"):
        reload_config(
            monkeypatch,
            APP_ENV="production",
            DATABASE_URL="sqlite:///./url_shortener.db",
            BASE_URL="https://example.com",
            REDIS_URL="rediss://localhost:6380/0",
            JWT_SECRET_KEY="A" * 64,
        )

    reload_config(monkeypatch, APP_ENV="development")


def test_production_requires_https(monkeypatch):
    with pytest.raises(ValueError, match="HTTPS"):
        reload_config(
            monkeypatch,
            APP_ENV="production",
            DATABASE_URL="postgresql+psycopg://user:pass@localhost:5432/app",
            BASE_URL="http://example.com",
            REDIS_URL="rediss://localhost:6380/0",
            JWT_SECRET_KEY="A" * 64,
        )

    reload_config(monkeypatch, APP_ENV="development")


def test_production_requires_redis_tls(monkeypatch):
    with pytest.raises(ValueError, match="TLS"):
        reload_config(
            monkeypatch,
            APP_ENV="production",
            DATABASE_URL="postgresql+psycopg://user:pass@localhost:5432/app",
            BASE_URL="https://example.com",
            REDIS_URL="redis://localhost:6380/0",
            JWT_SECRET_KEY="A" * 64,
        )

    reload_config(monkeypatch, APP_ENV="development")


def test_production_requires_long_jwt_secret(monkeypatch):
    with pytest.raises(ValueError, match="64 characters"):
        reload_config(
            monkeypatch,
            APP_ENV="production",
            DATABASE_URL="postgresql+psycopg://user:pass@localhost:5432/app",
            BASE_URL="https://example.com",
            REDIS_URL="rediss://localhost:6380/0",
            JWT_SECRET_KEY="A" * 32,
        )

    reload_config(monkeypatch, APP_ENV="development")

def test_production_requires_psycopg_driver(monkeypatch):
    with pytest.raises(ValueError, match="PostgreSQL"):
        reload_config(
            monkeypatch,
            APP_ENV="production",
            DATABASE_URL="postgresql://user:pass@localhost:5432/app",
            BASE_URL="https://example.com",
            REDIS_URL="rediss://localhost:6380/0",
            JWT_SECRET_KEY="A" * 64,
        )

    reload_config(
        monkeypatch,
        APP_ENV="development",
        DATABASE_URL="sqlite:///./url_shortener.db",
    )

@pytest.mark.parametrize(
    "value",
    [
        "mysql://user:pass@localhost:3306/app",
        "postgresql://user:pass@localhost:5432/app",
        "mongodb://localhost:27017/app",
    ],
)
def test_unsupported_database_url(value, monkeypatch):
    with pytest.raises(ValueError, match="DATABASE_URL"):
        reload_config(monkeypatch, DATABASE_URL=value)

    reload_config(monkeypatch, DATABASE_URL=None)