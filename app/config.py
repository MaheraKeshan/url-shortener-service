
import os


DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "sqlite:///./url_shortener.db",
).strip()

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

if not BASE_URL.startswith(("http://", "https://")):
    raise ValueError("BASE_URL must use HTTP or HTTPS")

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

RATE_LIMIT_WINDOW_SECONDS = get_positive_int(
    "RATE_LIMIT_WINDOW_SECONDS", 60
)