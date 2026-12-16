import uuid

import redis
from fastapi import HTTPException, Request

from .config import (
    CREATE_RATE_LIMIT,
    REDIRECT_RATE_LIMIT,
    LOGIN_RATE_LIMIT,
    REGISTER_RATE_LIMIT,
    RATE_LIMIT_WINDOW_SECONDS,
)
from .redis_client import redis_client, REDIS_KEY_PREFIX


RATE_LIMIT_SCRIPT = """
local key = KEYS[1]
local limit = tonumber(ARGV[1])
local window_ms = tonumber(ARGV[2])
local member = ARGV[3]

-- Use Redis server time to keep workers synchronized.
local time = redis.call('TIME')
local now_ms = (tonumber(time[1]) * 1000)
    + math.floor(tonumber(time[2]) / 1000)

local cutoff_ms = now_ms - window_ms

-- Remove requests outside the sliding window.
redis.call('ZREMRANGEBYSCORE', key, '-inf', cutoff_ms)

local request_count = redis.call('ZCARD', key)

if request_count >= limit then
    local oldest = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
    local oldest_ms = tonumber(oldest[2])

    local retry_after = math.max(
        1,
        math.ceil((oldest_ms + window_ms - now_ms) / 1000)
    )

    return {0, retry_after}
end

-- Record this request.
redis.call('ZADD', key, now_ms, member)

-- Automatically remove inactive rate-limit keys.
redis.call('PEXPIRE', key, window_ms)

return {1, 0}
"""


def reset_rate_limits():
    """Clear only this application's rate-limit keys."""
    keys = list(
        redis_client.scan_iter(
            match=f"{REDIS_KEY_PREFIX}*",
            count=100,
        )
    )

    if keys:
        redis_client.delete(*keys)


def check_rate_limit(key, limit, window_seconds):
    """Atomically enforce a sliding-window rate limit using Redis."""
    redis_key = f"{REDIS_KEY_PREFIX}{key}"
    window_ms = int(window_seconds * 1000)

    try:
        allowed, retry_after = redis_client.eval(
            RATE_LIMIT_SCRIPT,
            1,
            redis_key,
            limit,
            window_ms,
            uuid.uuid4().hex,
        )
    except redis.exceptions.RedisError:
        raise HTTPException(
            status_code=503,
            detail=(
                "Rate limiting is temporarily unavailable. "
                "Please try again later."
            ),
        )

    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Please try again later.",
            headers={"Retry-After": str(retry_after)},
        )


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
