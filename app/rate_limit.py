
import math
import threading
import time

from collections import defaultdict, deque

from fastapi import HTTPException, Request

from .config import (
    CREATE_RATE_LIMIT,
    REDIRECT_RATE_LIMIT,
    LOGIN_RATE_LIMIT,
    REGISTER_RATE_LIMIT,
    RATE_LIMIT_WINDOW_SECONDS,
)

_requests = defaultdict(deque)
_lock = threading.Lock()

_cleanup_counter = 0
CLEANUP_INTERVAL = 256


def reset_rate_limits():
    """Clear rate-limit data for tests."""
    global _cleanup_counter

    with _lock:
        _requests.clear()
        _cleanup_counter = 0


def cleanup_expired_entries(now, window_seconds):
    """Remove timestamps and client entries outside the window."""
    cutoff = now - window_seconds

    for key in list(_requests):
        timestamps = _requests[key]

        while timestamps and timestamps[0] <= cutoff:
            timestamps.popleft()

        if not timestamps:
            del _requests[key]


def check_rate_limit(key, limit, window_seconds):
    global _cleanup_counter

    now = time.monotonic()
    cutoff = now - window_seconds

    with _lock:
        _cleanup_counter += 1

        if _cleanup_counter >= CLEANUP_INTERVAL:
            cleanup_expired_entries(now, window_seconds)
            _cleanup_counter = 0

        timestamps = _requests[key]

        while timestamps and timestamps[0] <= cutoff:
            timestamps.popleft()

        if len(timestamps) >= limit:
            retry_after = max(
                1,
                math.ceil(
                    window_seconds - (now - timestamps[0])
                ),
            )

            raise HTTPException(
                status_code=429,
                detail="Too many requests. Please try again later.",
                headers={"Retry-After": str(retry_after)},
            )

        timestamps.append(now)


def client_ip(request: Request):
    if request.client is None:
        return "unknown"

    return request.client.host


def limit_link_creation(request: Request):
    check_rate_limit(
        f"create:{client_ip(request)}",
        CREATE_RATE_LIMIT,
        RATE_LIMIT_WINDOW_SECONDS,
    )


def limit_redirect(request: Request):
    check_rate_limit(
        f"redirect:{client_ip(request)}",
        REDIRECT_RATE_LIMIT,
        RATE_LIMIT_WINDOW_SECONDS,
    )


def limit_login(request: Request):
    check_rate_limit(
        f"login:{client_ip(request)}",
        LOGIN_RATE_LIMIT,
        RATE_LIMIT_WINDOW_SECONDS,
    )


def limit_registration(request: Request):
    check_rate_limit(
        f"register:{client_ip(request)}",
        REGISTER_RATE_LIMIT,
        RATE_LIMIT_WINDOW_SECONDS,
    )
