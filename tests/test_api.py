
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app.database import SessionLocal
from app.models import ShortLink
from app.service import create_link


@pytest.mark.parametrize(
    "reserved_code",
    ["api", "docs", "redoc", "health", "API", "Docs"],
)
def test_reserved_custom_codes_are_rejected(
    client,
    auth_headers,
    reserved_code,
):
    response = client.post(
        "/api/links",
        headers=auth_headers,
        json={
            "url": "https://example.com",
            "custom_code": reserved_code,
        },
    )

    assert response.status_code == 422


def test_valid_custom_code_is_accepted(client, auth_headers):
    response = client.post(
        "/api/links",
        headers=auth_headers,
        json={
            "url": "https://example.com",
            "custom_code": "my-article-2026",
        },
    )

    assert response.status_code == 201


def test_zero_ttl_is_rejected(client, auth_headers):
    response = client.post(
        "/api/links",
        headers=auth_headers,
        json={
            "url": "https://example.com",
            "ttl_seconds": 0,
        },
    )

    assert response.status_code == 422


def test_create_redirect_metadata_delete(client, auth_headers):
    response = client.post(
        "/api/links",
        headers=auth_headers,
        json={"url": "https://example.com/path"},
    )

    assert response.status_code == 201

    data = response.json()
    code = data["code"]

    assert data["short_url"].endswith("/" + code)

    redirect_response = client.get(
        f"/{code}",
        follow_redirects=False,
    )

    assert redirect_response.status_code == 307
    assert redirect_response.headers["location"] == (
        "https://example.com/path"
    )

    metadata_response = client.get(
        f"/api/links/{code}",
        headers=auth_headers,
    )

    assert metadata_response.status_code == 200
    assert metadata_response.json()["hit_count"] == 1

    delete_response = client.delete(
        f"/api/links/{code}",
        headers=auth_headers,
    )

    assert delete_response.status_code == 204
    assert client.get(f"/{code}").status_code == 404


def test_custom_code_conflict(client, auth_headers):
    body = {
        "url": "https://example.com",
        "custom_code": "my-link",
    }

    first = client.post(
        "/api/links",
        headers=auth_headers,
        json=body,
    )

    second = client.post(
        "/api/links",
        headers=auth_headers,
        json=body,
    )

    assert first.status_code == 201
    assert second.status_code == 409


def test_owner_authorization(
    client,
    auth_headers,
    other_auth_headers,
):
    response = client.post(
        "/api/links",
        headers=auth_headers,
        json={"url": "https://example.com"},
    )

    assert response.status_code == 201
    code = response.json()["code"]

    other_metadata = client.get(
        f"/api/links/{code}",
        headers=other_auth_headers,
    )

    other_delete = client.delete(
        f"/api/links/{code}",
        headers=other_auth_headers,
    )

    assert other_metadata.status_code == 403
    assert other_delete.status_code == 403


def test_expiration(client, registered_user, auth_headers):
    db = SessionLocal()

    try:
        db.add(
            ShortLink(
                code="expired",
                original_url="https://example.com",
                owner_id=registered_user["id"],
                expires_at=(
                    datetime.now(timezone.utc)
                    - timedelta(seconds=5)
                ),
            )
        )
        db.commit()
    finally:
        db.close()

    redirect_response = client.get(
        "/expired",
        follow_redirects=False,
    )

    metadata_response = client.get(
        "/api/links/expired",
        headers=auth_headers,
    )

    assert redirect_response.status_code == 410
    assert metadata_response.status_code == 410


def test_validation_and_stats(client, auth_headers):
    invalid_url = client.post(
        "/api/links",
        headers=auth_headers,
        json={"url": "not-a-url"},
    )

    invalid_code = client.post(
        "/api/links",
        headers=auth_headers,
        json={
            "url": "https://example.com",
            "custom_code": "x",
        },
    )

    assert invalid_url.status_code == 422
    assert invalid_code.status_code == 422

    response = client.post(
        "/api/links",
        headers=auth_headers,
        json={"url": "https://example.com"},
    )

    assert response.status_code == 201
    code = response.json()["code"]

    client.get(f"/{code}", follow_redirects=False)

    stats_response = client.get(
        "/api/stats",
        headers=auth_headers,
    )

    assert stats_response.status_code == 200
    assert stats_response.json() == {
        "total_links": 1,
        "active_links": 1,
        "expired_links": 0,
        "total_hits": 1,
    }


def test_unauthenticated_link_creation(client):
    response = client.post(
        "/api/links",
        json={"url": "https://example.com"},
    )

    assert response.status_code == 401


def test_unrelated_integrity_error_is_not_treated_as_code_conflict():
    class FakeSession:
        rollback_called = False

        def add(self, link):
            pass

        def commit(self):
            raise IntegrityError(
                "INSERT INTO short_links",
                {},
                Exception(
                    "NOT NULL constraint failed: short_links.owner_id"
                ),
            )

        def rollback(self):
            self.rollback_called = True

    db = FakeSession()

    with pytest.raises(IntegrityError):
        create_link(
            db,
            "https://example.com",
            "alice",
            custom_code="safe-code",
        )

    assert db.rollback_called
