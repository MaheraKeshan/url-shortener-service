import os
import redis

from .config import REDIS_URL


# Shared Redis client for the application.
redis_client = redis.Redis.from_url(
    REDIS_URL,
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5,
    health_check_interval=30,
)

# Namespace keeps this application's keys separate.
REDIS_KEY_PREFIX = os.getenv(
    "REDIS_KEY_PREFIX",
    "url_shortener:rate_limit:",
).strip()

if not REDIS_KEY_PREFIX:
    raise ValueError("REDIS_KEY_PREFIX cannot be empty")

def connect_redis():
    """Verify that Redis is reachable."""
    redis_client.ping()


def close_redis():
    """Disconnect Redis connections while keeping the pool reusable."""
    redis_client.connection_pool.disconnect()