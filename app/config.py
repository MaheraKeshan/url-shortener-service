
import os
from urllib.parse import urlparse

from dotenv import load_dotenv

load_dotenv()


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./url_shortener.db",
).strip()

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


BASE_URL = os.getenv(
    "BASE_URL",
    "http://localhost:8000",
).strip().rstrip("/")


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


if not DATABASE_URL:
    raise ValueError("DATABASE_URL cannot be empty")


parsed_base_url = urlparse(BASE_URL)

if (
    parsed_base_url.scheme not in ("http", "https")
    or not parsed_base_url.hostname
    or parsed_base_url.username
    or parsed_base_url.password
    or parsed_base_url.query
    or parsed_base_url.fragment
):
    raise ValueError("BASE_URL must be a valid HTTP or HTTPS URL")


CODE_LENGTH = get_code_length()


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


JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "").strip()

if len(JWT_SECRET_KEY) < 32:
    raise ValueError(
        "JWT_SECRET_KEY must contain at least 32 characters"
    )

JWT_ALGORITHM = "HS256"

ACCESS_TOKEN_EXPIRE_MINUTES = get_positive_int(
    "ACCESS_TOKEN_EXPIRE_MINUTES",
    30,
    maximum=1440,
)
