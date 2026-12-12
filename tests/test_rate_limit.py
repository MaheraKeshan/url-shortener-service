
from app import rate_limit


OWNER = {"X-Owner-ID": "alice"}


def test_link_creation_rate_limit(client, monkeypatch):
    monkeypatch.setattr(rate_limit, "CREATE_RATE_LIMIT", 2)

    payload = {"url": "https://example.com"}

    first = client.post(
        "/api/links",
        headers=OWNER,
        json=payload,
    )

    second = client.post(
        "/api/links",
        headers=OWNER,
        json=payload,
    )

    third = client.post(
        "/api/links",
        headers=OWNER,
        json=payload,
    )

    assert first.status_code == 201
    assert second.status_code == 201
    assert third.status_code == 429

    assert "Retry-After" in third.headers


def test_redirect_rate_limit(client, monkeypatch):
    monkeypatch.setattr(rate_limit, "REDIRECT_RATE_LIMIT", 2)

    response = client.post(
        "/api/links",
        headers=OWNER,
        json={"url": "https://example.com"},
    )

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
    monkeypatch,
):
    monkeypatch.setattr(rate_limit, "CREATE_RATE_LIMIT", 1)
    monkeypatch.setattr(rate_limit, "REDIRECT_RATE_LIMIT", 1)

    created = client.post(
        "/api/links",
        headers=OWNER,
        json={"url": "https://example.com"},
    )

    assert created.status_code == 201

    code = created.json()["code"]

    blocked_creation = client.post(
        "/api/links",
        headers=OWNER,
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

