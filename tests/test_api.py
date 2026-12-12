from sqlalchemy.exc import IntegrityError
from app.service import create_link
from datetime import datetime, timedelta, timezone
from app.database import SessionLocal
from app.models import ShortLink
import pytest


@pytest.mark.parametrize(
    "reserved_code",
    ["api", "docs", "redoc", "health", "API", "Docs"],
)
def test_reserved_custom_codes_are_rejected(client, reserved_code):
    response = client.post(
        "/api/links",
        headers=OWNER,
        json={
            "url": "https://example.com",
            "custom_code": reserved_code,
        },
    )

    assert response.status_code == 422


def test_valid_custom_code_is_accepted(client):
    response = client.post(
        "/api/links",
        headers=OWNER,
        json={
            "url": "https://example.com",
            "custom_code": "my-article-2026",
        },
    )

    assert response.status_code == 201


def test_zero_ttl_is_rejected(client):
    response = client.post(
        "/api/links",
        headers=OWNER,
        json={
            "url": "https://example.com",
            "ttl_seconds": 0,
        },
    )

    assert response.status_code == 422

OWNER = {"X-Owner-ID": "alice"}

def test_create_redirect_metadata_delete(client):
    r = client.post("/api/links", headers=OWNER, json={"url": "https://example.com/path"})
    assert r.status_code == 201
    data = r.json()
    code = data["code"]
    assert data["short_url"].endswith("/" + code)
    redir = client.get(f"/{code}", follow_redirects=False)
    assert redir.status_code == 307
    assert redir.headers["location"] == "https://example.com/path"
    meta = client.get(f"/api/links/{code}", headers=OWNER)
    assert meta.status_code == 200 and meta.json()["hit_count"] == 1
    assert client.delete(f"/api/links/{code}", headers=OWNER).status_code == 204
    assert client.get(f"/{code}").status_code == 404

def test_custom_code_conflict(client):
    body = {"url": "https://example.com", "custom_code": "my-link"}
    assert client.post("/api/links", headers=OWNER, json=body).status_code == 201
    assert client.post("/api/links", headers=OWNER, json=body).status_code == 409

def test_owner_authorization(client):
    code = client.post("/api/links", headers=OWNER, json={"url":"https://example.com"}).json()["code"]
    other = {"X-Owner-ID": "bob"}
    assert client.get(f"/api/links/{code}", headers=other).status_code == 403
    assert client.delete(f"/api/links/{code}", headers=other).status_code == 403

def test_expiration(client):
    db = SessionLocal()
    db.add(ShortLink(code="expired", original_url="https://example.com", owner_id="alice",
                     expires_at=datetime.now(timezone.utc)-timedelta(seconds=5)))
    db.commit(); db.close()
    assert client.get("/expired", follow_redirects=False).status_code == 410
    assert client.get("/api/links/expired", headers=OWNER).status_code == 410

def test_validation_and_stats(client):
    assert client.post("/api/links", headers=OWNER, json={"url":"not-a-url"}).status_code == 422
    assert client.post("/api/links", headers=OWNER, json={"url":"https://example.com","custom_code":"x"}).status_code == 422
    code = client.post("/api/links", headers=OWNER, json={"url":"https://example.com"}).json()["code"]
    client.get(f"/{code}", follow_redirects=False)
    stats = client.get("/api/stats", headers=OWNER).json()
    assert stats == {"total_links": 1, "active_links": 1, "expired_links": 0, "total_hits": 1}

def test_missing_owner_header(client):
    assert client.post("/api/links", json={"url":"https://example.com"}).status_code == 422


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

