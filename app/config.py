
import os
from urllib.parse import urlparse

from dotenv import load_dotenv

load_dotenv()


# --------------------------------------------------
# Helpers
# --------------------------------------------------

def get_positive_int(name, default, maximum=100000):
    raw_value = os.getenv(name, str(default))

    try:
        value = int(raw_value)
    except ValueError as exc:
        raise ValueError(
            f"{name} must be a valid integer"
        ) from exc

    if not 1 <= value <= maximum:
        raise ValueError(
            f"{name} must be between 1 and {maximum}"
        )

    return value


def get_non_negative_int(name, default, maximum=100000):
    raw_value = os.getenv(name, str(default))

    try:
        value = int(raw_value)
    except ValueError as exc:
        raise ValueError(
            f"{name} must be a valid integer"
        ) from exc

    if not 0 <= value <= maximum:
        raise ValueError(
            f"{name} must be between 0 and {maximum}"
        )

    return value


def get_bool(name, default):
    raw_value = os.getenv(name, str(default)).strip().lower()

    if raw_value in ("true", "1", "yes", "on"):
        return True

    if raw_value in ("false", "0", "no", "off"):
        return False

    raise ValueError(
        f"{name} must be a valid boolean"
    )


# --------------------------------------------------
# Application environment
# --------------------------------------------------

APP_ENV = os.getenv(
    "APP_ENV", "development"
).strip().lower()

if APP_ENV not in ("development", "production", "testing"):
    raise ValueError(
        "APP_ENV must be development, production, or testing"
    )

IS_PRODUCTION = APP_ENV == "production"


# --------------------------------------------------
# Database
# --------------------------------------------------

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./url_shortener.db",
).strip()

if not DATABASE_URL:
    raise ValueError("DATABASE_URL cannot be empty")

if not DATABASE_URL.startswith(
    ("sqlite://", "postgresql+psycopg://")
):
    raise ValueError(
        "DATABASE_URL must use SQLite or PostgreSQL with Psycopg 3"
    )


DB_POOL_SIZE = get_positive_int(
    "DB_POOL_SIZE", 5, maximum=100
)

DB_MAX_OVERFLOW = get_non_negative_int(
    "DB_MAX_OVERFLOW", 10, maximum=100
)

DB_POOL_TIMEOUT = get_positive_int(
    "DB_POOL_TIMEOUT", 30, maximum=300
)

DB_POOL_RECYCLE = get_positive_int(
    "DB_POOL_RECYCLE", 1800, maximum=86400
)

DB_POOL_PRE_PING = get_bool(
    "DB_POOL_PRE_PING", "true"
)


# --------------------------------------------------
# Redis
# --------------------------------------------------

REDIS_URL = os.getenv(
    "REDIS_URL",
    "redis://localhost:6380/0",
).strip()

if not REDIS_URL:
    raise ValueError("REDIS_URL cannot be empty")

parsed_redis_url = urlparse(REDIS_URL)

if (
    parsed_redis_url.scheme not in ("redis", "rediss")
    or not parsed_redis_url.hostname
    or parsed_redis_url.query
    or parsed_redis_url.fragment
):
    raise ValueError(
        "REDIS_URL must be a valid Redis or Redis TLS URL"
    )

try:
    parsed_redis_url.port
except ValueError as exc:
    raise ValueError(
        "REDIS_URL contains an invalid port"
    ) from exc


# --------------------------------------------------
# Public application URL
# --------------------------------------------------

BASE_URL = os.getenv(
    "BASE_URL",
    "http://localhost:8000",
).strip().rstrip("/")

parsed_base_url = urlparse(BASE_URL)

if (
    parsed_base_url.scheme not in ("http", "https")
    or not parsed_base_url.hostname
    or parsed_base_url.username
    or parsed_base_url.password
    or parsed_base_url.query
    or parsed_base_url.fragment
):
    raise ValueError(
        "BASE_URL must be a valid HTTP or HTTPS URL"
    )


# --------------------------------------------------
# Short-code configuration
# --------------------------------------------------

def get_code_length():
    raw_value = os.getenv("CODE_LENGTH", "7")

    try:
        value = int(raw_value)
    except ValueError as exc:
        raise ValueError(
            "CODE_LENGTH must be a valid integer"
        ) from exc

    if not 3 <= value <= 32:
        raise ValueError(
            "CODE_LENGTH must be between 3 and 32"
        )

    return value


CODE_LENGTH = get_code_length()


# --------------------------------------------------
# Rate limiting
# --------------------------------------------------

CREATE_RATE_LIMIT = get_positive_int(
    "CREATE_RATE_LIMIT", 10
)

REDIRECT_RATE_LIMIT = get_positive_int(
    "REDIRECT_RATE_LIMIT", 120
)

LOGIN_RATE_LIMIT = get_positive_int(
    "LOGIN_RATE_LIMIT", 5
)

REGISTER_RATE_LIMIT = get_positive_int(
    "REGISTER_RATE_LIMIT", 5
)

RATE_LIMIT_WINDOW_SECONDS = get_positive_int(
    "RATE_LIMIT_WINDOW_SECONDS", 60
)


# --------------------------------------------------
# Authentication
# --------------------------------------------------

JWT_SECRET_KEY = os.getenv(
    "JWT_SECRET_KEY", ""
).strip()

if len(JWT_SECRET_KEY) < 32:
    raise ValueError(
        "JWT_SECRET_KEY must contain at least 32 characters"
    )

if IS_PRODUCTION and len(JWT_SECRET_KEY) < 64:
    raise ValueError(
        "Production JWT_SECRET_KEY must contain at least 64 characters"
    )

JWT_ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = get_positive_int(
    "ACCESS_TOKEN_EXPIRE_MINUTES",
    30,
    maximum=1440,
)


# --------------------------------------------------
# Production validation
# --------------------------------------------------

if IS_PRODUCTION:
    if not os.getenv("DATABASE_URL", "").strip():
        raise ValueError(
            "DATABASE_URL must be explicitly configured in production"
        )

    if not DATABASE_URL.startswith("postgresql+psycopg://"):
        raise ValueError(
            "Production DATABASE_URL must use PostgreSQL"
        )

    if not os.getenv("BASE_URL", "").strip():
        raise ValueError(
            "BASE_URL must be explicitly configured in production"
        )

    if parsed_base_url.scheme != "https":
        raise ValueError(
            "Production BASE_URL must use HTTPS"
        )

    if not os.getenv("REDIS_URL", "").strip():
        raise ValueError(
            "REDIS_URL must be explicitly configured in production"
        )

    if not REDIS_URL.startswith("rediss://"):
        raise ValueError(
            "Production REDIS_URL must use TLS (rediss://)"
        )
