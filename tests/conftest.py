
import os
import sys
from pathlib import Path

# Add project root before importing application modules.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

# Configure test environment before any app imports.
os.environ["DATABASE_URL"] = "sqlite:///./test_url_shortener.db"
os.environ["BASE_URL"] = "http://testserver"
os.environ["JWT_SECRET_KEY"] = (
    "test-only-secret-key-that-is-at-least-32-characters"
)
os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"] = "30"
os.environ["REDIS_URL"] = "redis://localhost:6380/0"
os.environ["REDIS_KEY_PREFIX"] = "url_shortener:test:rate_limit:"

import pytest
from fastapi.testclient import TestClient

from app.rate_limit import reset_rate_limits
from app.database import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def clean_db():
    reset_rate_limits()

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    yield

    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def registered_user(client):
    response = client.post(
        "/api/auth/register",
        json={
            "email": "alice@example.com",
            "password": "StrongPassword123!",
        },
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def auth_headers(client, registered_user):
    response = client.post(
        "/api/auth/login",
        json={
            "email": "alice@example.com",
            "password": "StrongPassword123!",
        },
    )
    assert response.status_code == 200

    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def other_user(client):
    response = client.post(
        "/api/auth/register",
        json={
            "email": "bob@example.com",
            "password": "AnotherPassword123!",
        },
    )
    assert response.status_code == 201
    return response.json()


@pytest.fixture
def other_auth_headers(client, other_user):
    response = client.post(
        "/api/auth/login",
        json={
            "email": "bob@example.com",
            "password": "AnotherPassword123!",
        },
    )
    assert response.status_code == 200

    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
