
import time
from concurrent.futures import ThreadPoolExecutor

import redis
import pytest
from fastapi import HTTPException

from app import rate_limit
from app.config import REDIS_URL


def test_link_creation_rate_limit(client, auth_headers, monkeypatch):
    monkeypatch.setattr(rate_limit, "CREATE_RATE_LIMIT", 2)

    payload = {"url": "https://example.com"}

    first = client.post("/api/links", headers=auth_headers, json=payload)
    second = client.post("/api/links", headers=auth_headers, json=payload)
    third = client.post("/api/links", headers=auth_headers, json=payload)

    assert first.status_code == 201
    assert second.status_code == 201
    assert third.status_code == 429
    assert "Retry-After" in third.headers


def test_redirect_rate_limit(client, auth_headers, monkeypatch):
    monkeypatch.setattr(rate_limit, "REDIRECT_RATE_LIMIT", 2)

    response = client.post(
        "/api/links",
        headers=auth_headers,
        json={"url": "https://example.com"},
    )
    assert response.status_code == 201

    code = response.json()["code"]

    first = client.get(f"/{code}", follow_redirects=False)
    second = client.get(f"/{code}", follow_redirects=False)
    third = client.get(f"/{code}", follow_redirects=False)

    assert first.status_code == 307
    assert second.status_code == 307
    assert third.status_code == 429
    assert "Retry-After" in third.headers


def test_creation_and_redirect_limits_are_independent(
    client,
    auth_headers,
    monkeypatch,
):
    monkeypatch.setattr(rate_limit, "CREATE_RATE_LIMIT", 1)
    monkeypatch.setattr(rate_limit, "REDIRECT_RATE_LIMIT", 1)

    created = client.post(
        "/api/links",
        headers=auth_headers,
        json={"url": "https://example.com"},
    )
    assert created.status_code == 201

    code = created.json()["code"]

    blocked_creation = client.post(
        "/api/links",
        headers=auth_headers,
        json={"url": "https://example.org"},
    )
    allowed_redirect = client.get(f"/{code}", follow_redirects=False)
    blocked_redirect = client.get(f"/{code}", follow_redirects=False)

    assert blocked_creation.status_code == 429
    assert allowed_redirect.status_code == 307
    assert blocked_redirect.status_code == 429


def test_redis_rate_limit_keys_expire():
    key = f"{rate_limit.REDIS_KEY_PREFIX}expiry:test"

    rate_limit.redis_client.delete(key)

    rate_limit.check_rate_limit("expiry:test", 1, 1)

    assert rate_limit.redis_client.exists(key) == 1
    assert rate_limit.redis_client.pttl(key) > 0

    time.sleep(1.2)

    assert rate_limit.redis_client.exists(key) == 0


def test_sliding_window_allows_request_after_old_request_expires():
    key = "sliding-window:boundary:test"

    rate_limit.check_rate_limit(key, 2, 2)

    time.sleep(1.1)

    rate_limit.check_rate_limit(key, 2, 2)

    time.sleep(1.1)

    # The first request is now outside the two-second window.
    # The second request is still inside it.
    rate_limit.check_rate_limit(key, 2, 2)

    # Two requests are now inside the sliding window.
    with pytest.raises(HTTPException) as exc_info:
        rate_limit.check_rate_limit(key, 2, 2)

    assert exc_info.value.status_code == 429

def test_login_rate_limit(client, monkeypatch):
    monkeypatch.setattr(rate_limit, "LOGIN_RATE_LIMIT", 2)

    payload = {
        "email": "alice@example.com",
        "password": "WrongPassword123!",
    }

    first = client.post("/api/auth/login", json=payload)
    second = client.post("/api/auth/login", json=payload)
    third = client.post("/api/auth/login", json=payload)

    assert first.status_code == 401
    assert second.status_code == 401
    assert third.status_code == 429
    assert "Retry-After" in third.headers


def test_registration_rate_limit(client, monkeypatch):
    monkeypatch.setattr(rate_limit, "REGISTER_RATE_LIMIT", 2)

    def register(email):
        return client.post(
            "/api/auth/register",
            json={
                "email": email,
                "password": "StrongPassword123!",
            },
        )

    first = register("first@example.com")
    second = register("second@example.com")
    third = register("third@example.com")

    assert first.status_code == 201
    assert second.status_code == 201
    assert third.status_code == 429
    assert "Retry-After" in third.headers


def test_login_and_registration_limits_are_independent(
    client,
    monkeypatch,
):
    monkeypatch.setattr(rate_limit, "LOGIN_RATE_LIMIT", 1)
    monkeypatch.setattr(rate_limit, "REGISTER_RATE_LIMIT", 1)

    login_payload = {
        "email": "unknown@example.com",
        "password": "WrongPassword123!",
    }

    first_login = client.post("/api/auth/login", json=login_payload)
    blocked_login = client.post("/api/auth/login", json=login_payload)

    registration = client.post(
        "/api/auth/register",
        json={
            "email": "new@example.com",
            "password": "StrongPassword123!",
        },
    )

    assert first_login.status_code == 401
    assert blocked_login.status_code == 429
    assert registration.status_code == 201


def test_authentication_limits_are_independent_of_link_limits(
    client,
    auth_headers,
    monkeypatch,
):
    monkeypatch.setattr(rate_limit, "LOGIN_RATE_LIMIT", 1)
    monkeypatch.setattr(rate_limit, "CREATE_RATE_LIMIT", 1)

    rate_limit.reset_rate_limits()

    first_login = client.post(
        "/api/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "WrongPassword123!",
        },
    )

    blocked_login = client.post(
        "/api/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "WrongPassword123!",
        },
    )

    created = client.post(
        "/api/links",
        headers=auth_headers,
        json={"url": "https://example.com"},
    )

    assert first_login.status_code == 401
    assert blocked_login.status_code == 429
    assert created.status_code == 201


def test_concurrent_requests_cannot_exceed_limit(monkeypatch):
    monkeypatch.setattr(rate_limit, "CREATE_RATE_LIMIT", 5)

    def make_request():
        try:
            rate_limit.check_rate_limit("concurrency:test", 5, 60)
            return True
        except HTTPException as exc:
            assert exc.status_code == 429
            return False

    with ThreadPoolExecutor(max_workers=20) as executor:
        results = list(executor.map(lambda _: make_request(), range(20)))

    assert sum(results) == 5


def test_rate_limit_is_shared_between_clients():
    second_client = redis.Redis.from_url(
        REDIS_URL,
        decode_responses=True,
    )

    try:
        rate_limit.check_rate_limit("shared:test", 1, 60)

        original_client = rate_limit.redis_client
        rate_limit.redis_client = second_client

        try:
            with pytest.raises(HTTPException) as exc_info:
                rate_limit.check_rate_limit("shared:test", 1, 60)

            assert exc_info.value.status_code == 429
            assert "Retry-After" in exc_info.value.headers

        finally:
            rate_limit.redis_client = original_client

    finally:
        second_client.close()


def test_redis_unavailable_returns_503(monkeypatch):
    def raise_connection_error(*args, **kwargs):
        raise redis.exceptions.ConnectionError("Redis unavailable")

    monkeypatch.setattr(
        rate_limit.redis_client,
        "eval",
        raise_connection_error,
    )

    with pytest.raises(HTTPException) as exc_info:
        rate_limit.check_rate_limit("outage:test", 5, 60)

    assert exc_info.value.status_code == 503
    assert "temporarily unavailable" in exc_info.value.detail
