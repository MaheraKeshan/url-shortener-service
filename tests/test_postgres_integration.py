import os
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import ShortLink, User
from app.service import CodeConflict, create_link, redirect_target


@pytest.fixture(scope="module")
def postgres_session_factory():
    database_url = os.getenv("POSTGRES_TEST_DATABASE_URL")

    if not database_url:
        pytest.skip("POSTGRES_TEST_DATABASE_URL is not configured")

    parsed_url = make_url(database_url)

    if (
        parsed_url.drivername != "postgresql+psycopg"
        or parsed_url.database != "url_shortener_test"
        or parsed_url.host not in ("localhost", "127.0.0.1")
        or parsed_url.port != 5433
    ):
        pytest.fail(
            "PostgreSQL integration tests may only use "
            "the local url_shortener_test database on port 5433."
        )

    engine = create_engine(database_url, pool_pre_ping=True)

    try:
        Base.metadata.drop_all(bind=engine)
        Base.metadata.create_all(bind=engine)

        yield sessionmaker(
            bind=engine,
            autoflush=False,
            expire_on_commit=False,
        )
    finally:
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def postgres_owner(postgres_session_factory):
    with postgres_session_factory() as db:
        owner = User(
            email=f"postgres-test-{uuid.uuid4()}@example.com",
            hashed_password="test-password-hash",
        )
        db.add(owner)
        db.commit()
        db.refresh(owner)

        yield owner.id


def test_postgres_custom_code_conflict(
    postgres_session_factory,
    postgres_owner,
):
    with postgres_session_factory() as db:
        link = create_link(
            db=db,
            url="https://example.com/first",
            owner_id=postgres_owner,
            custom_code="postgres-test-code",
        )

        assert link.code == "postgres-test-code"

        with pytest.raises(CodeConflict):
            create_link(
                db=db,
                url="https://example.com/second",
                owner_id=postgres_owner,
                custom_code="postgres-test-code",
            )

        existing = db.scalar(
            select(ShortLink).where(
                ShortLink.code == "postgres-test-code"
            )
        )

        assert existing is not None
        assert existing.original_url == "https://example.com/first"


def test_postgres_unrelated_integrity_error_is_not_code_conflict(
    postgres_session_factory,
):
    with postgres_session_factory() as db:
        with pytest.raises(IntegrityError):
            create_link(
                db=db,
                url="https://example.com",
                owner_id=str(uuid.uuid4()),
                custom_code="postgres-orphan-test",
            )


def test_postgres_redirect_increments_hit_count(
    postgres_session_factory,
    postgres_owner,
):
    with postgres_session_factory() as db:
        link = create_link(
            db=db,
            url="https://example.com/redirect-target",
            owner_id=postgres_owner,
            custom_code="postgres-hit-test",
        )

        for _ in range(5):
            redirect_target(db, link.code)

        db.refresh(link)

        assert link.hit_count == 5

from concurrent.futures import ThreadPoolExecutor


def test_postgres_concurrent_hit_counting(
    postgres_session_factory,
    postgres_owner,
):
    """Concurrent PostgreSQL redirects must not lose hit-count increments."""

    with postgres_session_factory() as db:
        link = create_link(
            db=db,
            url="https://example.com/concurrent",
            owner_id=postgres_owner,
            custom_code="postgres-concurrent-test",
        )
        code = link.code

    request_count = 50

    def perform_redirect(_):
        with postgres_session_factory() as db:
            return redirect_target(db, code)

    with ThreadPoolExecutor(max_workers=10) as executor:
        results = list(
            executor.map(perform_redirect, range(request_count))
        )

    assert all(
        url == "https://example.com/concurrent"
        for url in results
    )

    with postgres_session_factory() as db:
        link = db.scalar(
            select(ShortLink).where(ShortLink.code == code)
        )

        assert link is not None
        assert link.hit_count == request_count

def test_postgres_generated_code_collision_retry(
    postgres_session_factory,
    postgres_owner,
    monkeypatch,
):
    """Generated codes must be regenerated after a PostgreSQL uniqueness collision."""

    with postgres_session_factory() as db:
        create_link(
            db=db,
            url="https://example.com/first",
            owner_id=postgres_owner,
            custom_code="postgres-taken-code",
        )

    generated_codes = iter([
        "postgres-taken-code",
        "postgres-fresh-code",
    ])

    import app.service as service

    monkeypatch.setattr(
        service,
        "generate_code",
        lambda length=7: next(generated_codes),
    )

    with postgres_session_factory() as db:
        link = create_link(
            db=db,
            url="https://example.com/second",
            owner_id=postgres_owner,
        )

        assert link.code == "postgres-fresh-code"

def test_postgres_expiration_preserves_timezone(
    postgres_session_factory,
    postgres_owner,
):
    """PostgreSQL must preserve timezone-aware expiration timestamps."""

    with postgres_session_factory() as db:
        link = create_link(
            db=db,
            url="https://example.com/expiring",
            owner_id=postgres_owner,
            custom_code="postgres-expiry-test",
            ttl_seconds=600,
        )

        db.refresh(link)

        assert link.expires_at is not None
        assert link.expires_at.tzinfo is not None
        assert link.expires_at.utcoffset() == timedelta(0)
        assert link.expires_at > datetime.now(timezone.utc)
