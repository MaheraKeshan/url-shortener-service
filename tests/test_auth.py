from datetime import datetime, timedelta, timezone

import jwt

from app.config import JWT_SECRET_KEY, JWT_ALGORITHM
from sqlalchemy import select

from app.auth import verify_password
from app.database import SessionLocal
from app.models import User


def test_user_registration(client):
    response = client.post(
        "/api/auth/register",
        json={
            "email": "alice@example.com",
            "password": "SecurePassword123!",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["email"] == "alice@example.com"
    assert data["id"]
    assert "hashed_password" not in data
    assert "password" not in data


def test_registration_normalizes_email(client):
    response = client.post(
        "/api/auth/register",
        json={
            "email": "  ALICE@EXAMPLE.COM  ",
            "password": "SecurePassword123!",
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == "alice@example.com"


def test_duplicate_email_is_rejected(client):
    payload = {
        "email": "alice@example.com",
        "password": "SecurePassword123!",
    }

    first = client.post("/api/auth/register", json=payload)
    second = client.post("/api/auth/register", json=payload)

    assert first.status_code == 201
    assert second.status_code == 409


def test_password_is_stored_as_hash(client):
    client.post(
        "/api/auth/register",
        json={
            "email": "alice@example.com",
            "password": "SecurePassword123!",
        },
    )

    db = SessionLocal()

    try:
        user = db.scalar(
            select(User).where(
                User.email == "alice@example.com"
            )
        )

        assert user is not None
        assert user.hashed_password != "SecurePassword123!"
        assert verify_password(
            "SecurePassword123!",
            user.hashed_password,
        )
    finally:
        db.close()


def test_invalid_email_is_rejected(client):
    response = client.post(
        "/api/auth/register",
        json={
            "email": "not-an-email",
            "password": "SecurePassword123!",
        },
    )

    assert response.status_code == 422


def test_short_password_is_rejected(client):
    response = client.post(
        "/api/auth/register",
        json={
            "email": "alice@example.com",
            "password": "short",
        },
    )

    assert response.status_code == 422


def test_user_login(client):
    registration = client.post(
        "/api/auth/register",
        json={
            "email": "alice@example.com",
            "password": "SecurePassword123!",
        },
    )

    assert registration.status_code == 201

    response = client.post(
        "/api/auth/login",
        json={
            "email": "alice@example.com",
            "password": "SecurePassword123!",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["access_token"]
    assert data["token_type"] == "bearer"


def test_login_with_wrong_password(client):
    client.post(
        "/api/auth/register",
        json={
            "email": "alice@example.com",
            "password": "SecurePassword123!",
        },
    )

    response = client.post(
        "/api/auth/login",
        json={
            "email": "alice@example.com",
            "password": "WrongPassword123!",
        },
    )

    assert response.status_code == 401


def test_login_with_unknown_email(client):
    response = client.post(
        "/api/auth/login",
        json={
            "email": "unknown@example.com",
            "password": "SecurePassword123!",
        },
    )

    assert response.status_code == 401


def test_login_rejects_invalid_email(client):
    response = client.post(
        "/api/auth/login",
        json={
            "email": "invalid-email",
            "password": "SecurePassword123!",
        },
    )

    assert response.status_code == 422

def test_protected_endpoint_rejects_missing_token(client):
    response = client.get("/api/stats")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_protected_endpoint_rejects_invalid_token(client):
    response = client.get(
        "/api/stats",
        headers={
            "Authorization": "Bearer invalid.jwt.token"
        },
    )

    assert response.status_code == 401


def test_protected_endpoint_rejects_expired_token(client):
    expired_token = jwt.encode(
        {
            "sub": "nonexistent-user",
            "exp": datetime.now(timezone.utc)
            - timedelta(minutes=5),
        },
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )

    response = client.get(
        "/api/stats",
        headers={
            "Authorization": f"Bearer {expired_token}"
        },
    )

    assert response.status_code == 401


def test_protected_endpoint_rejects_nonexistent_user(client):
    token = jwt.encode(
        {
            "sub": "00000000-0000-0000-0000-000000000000",
            "exp": datetime.now(timezone.utc)
            + timedelta(minutes=30),
        },
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )

    response = client.get(
        "/api/stats",
        headers={
            "Authorization": f"Bearer {token}"
        },
    )

    assert response.status_code == 401


def test_statistics_requires_authentication(client):
    response = client.get("/api/stats")

    assert response.status_code == 401
