
from app import rate_limit


def test_link_creation_rate_limit(client, auth_headers, monkeypatch):
    monkeypatch.setattr(rate_limit, "CREATE_RATE_LIMIT", 2)

    payload = {"url": "https://example.com"}

    first = client.post(
        "/api/links",
        headers=auth_headers,
        json=payload,
    )

    second = client.post(
        "/api/links",
        headers=auth_headers,
        json=payload,
    )

    third = client.post(
        "/api/links",
        headers=auth_headers,
        json=payload,
    )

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

    first = client.get(
        f"/{code}",
        follow_redirects=False,
    )

    second = client.get(
        f"/{code}",
        follow_redirects=False,
    )

    third = client.get(
        f"/{code}",
        follow_redirects=False,
    )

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

    allowed_redirect = client.get(
        f"/{code}",
        follow_redirects=False,
    )

    blocked_redirect = client.get(
        f"/{code}",
        follow_redirects=False,
    )

    assert blocked_creation.status_code == 429
    assert allowed_redirect.status_code == 307
    assert blocked_redirect.status_code == 429


def test_expired_client_entries_are_cleaned_up(monkeypatch):
    rate_limit.reset_rate_limits()

    monkeypatch.setattr(rate_limit, "CLEANUP_INTERVAL", 2)

    rate_limit.check_rate_limit("client:one", 5, 60)

    assert "client:one" in rate_limit._requests

    rate_limit._requests["client:one"].clear()

    rate_limit.check_rate_limit("client:two", 5, 60)

    assert "client:one" not in rate_limit._requests
    assert "client:two" in rate_limit._requests

    rate_limit.reset_rate_limits()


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

    first_login = client.post(
        "/api/auth/login",
        json=login_payload,
    )

    blocked_login = client.post(
        "/api/auth/login",
        json=login_payload,
    )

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
