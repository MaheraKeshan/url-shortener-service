
import pytest


def test_create_response_contract(client, auth_headers):
    response = client.post(
        "/api/links",
        headers=auth_headers,
        json={"url": "https://example.com"},
    )

    assert response.status_code == 201
    assert response.headers["content-type"].startswith(
        "application/json"
    )

    data = response.json()

    assert set(data.keys()) == {
        "code",
        "short_url",
        "original_url",
        "created_at",
        "expires_at",
        "hit_count",
    }

    assert data["original_url"] == "https://example.com/"
    assert data["hit_count"] == 0
    assert data["code"] in data["short_url"]


def test_metadata_response_contract(
    client,
    auth_headers,
    registered_user,
):
    created_response = client.post(
        "/api/links",
        headers=auth_headers,
        json={"url": "https://example.com"},
    )

    assert created_response.status_code == 201
    created = created_response.json()

    response = client.get(
        f"/api/links/{created['code']}",
        headers=auth_headers,
    )

    assert response.status_code == 200

    data = response.json()

    assert set(data.keys()) == {
        "code",
        "original_url",
        "owner_id",
        "created_at",
        "expires_at",
        "hit_count",
    }

    assert data["owner_id"] == registered_user["id"]


def test_delete_response_contract(client, auth_headers):
    created = client.post(
        "/api/links",
        headers=auth_headers,
        json={"url": "https://example.com"},
    ).json()

    response = client.delete(
        f"/api/links/{created['code']}",
        headers=auth_headers,
    )

    assert response.status_code == 204
    assert response.content == b""


def test_not_found_error_contract(client, auth_headers):
    response = client.get(
        "/api/links/unknown-code",
        headers=auth_headers,
    )

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Short link not found"
    }


def test_forbidden_error_contract(
    client,
    auth_headers,
    other_auth_headers,
):
    created = client.post(
        "/api/links",
        headers=auth_headers,
        json={"url": "https://example.com"},
    ).json()

    response = client.get(
        f"/api/links/{created['code']}",
        headers=other_auth_headers,
    )

    assert response.status_code == 403
    assert response.json() == {
        "detail": "You do not own this link"
    }


def test_conflict_error_contract(client, auth_headers):
    payload = {
        "url": "https://example.com",
        "custom_code": "contract-test",
    }

    first = client.post(
        "/api/links",
        headers=auth_headers,
        json=payload,
    )

    response = client.post(
        "/api/links",
        headers=auth_headers,
        json=payload,
    )

    assert first.status_code == 201
    assert response.status_code == 409
    assert response.json() == {
        "detail": "Short code is already in use"
    }


def test_statistics_response_contract(client, auth_headers):
    created = client.post(
        "/api/links",
        headers=auth_headers,
        json={"url": "https://example.com"},
    ).json()

    client.get(
        f"/{created['code']}",
        follow_redirects=False,
    )

    response = client.get(
        "/api/stats",
        headers=auth_headers,
    )

    assert response.status_code == 200
    assert response.json() == {
        "total_links": 1,
        "active_links": 1,
        "expired_links": 0,
        "total_hits": 1,
    }


@pytest.mark.parametrize(
    "url",
    [
        "https://example.com",
        "http://example.com",
        "https://8.8.8.8",
    ],
)
def test_public_urls_are_accepted(client, auth_headers, url):
    response = client.post(
        "/api/links",
        headers=auth_headers,
        json={"url": url},
    )

    assert response.status_code == 201


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://192.168.1.10:8080",
        "http://internal-service.local",
    ],
)
def test_internal_urls_are_rejected(client, auth_headers, url):
    response = client.post(
        "/api/links",
        headers=auth_headers,
        json={"url": url},
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "url",
    [
        "https://admin:secret@example.com",
        "http://user:password@internal-service.local",
    ],
)
def test_urls_with_embedded_credentials_are_rejected(
    client,
    auth_headers,
    url,
):
    response = client.post(
        "/api/links",
        headers=auth_headers,
        json={"url": url},
    )

    assert response.status_code == 422
