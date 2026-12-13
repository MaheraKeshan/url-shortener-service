
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier
import uuid

import pytest

from app.database import SessionLocal
from app.models import ShortLink, User
from app.service import (
    CodeConflict,
    LinkExpired,
    LinkNotFound,
    create_link,
    get_link,
    redirect_target,
)


def create_test_owner():
    """Create a real database user for foreign-key-compliant test links."""
    db = SessionLocal()
    try:
        user = User(
            email=f"concurrency-{uuid.uuid4()}@example.com",
            hashed_password="test-only-hash",
        )
        db.add(user)
        db.commit()
        return user.id
    finally:
        db.close()


def test_concurrent_hit_counting():
    """Concurrent redirects must not lose hit-count increments."""

    owner_id = create_test_owner()

    db = SessionLocal()
    try:
        link = create_link(
            db,
            "https://example.com",
            owner_id,
            custom_code="concurrent-test",
        )
        code = link.code
    finally:
        db.close()

    request_count = 50

    def perform_redirect(_):
        session = SessionLocal()
        try:
            return redirect_target(session, code)
        finally:
            session.close()

    with ThreadPoolExecutor(max_workers=10) as executor:
        results = list(executor.map(perform_redirect, range(request_count)))

    assert all(url == "https://example.com" for url in results)

    db = SessionLocal()
    try:
        link = db.query(ShortLink).filter_by(code=code).one()
        assert link.hit_count == request_count
    finally:
        db.close()


def test_concurrent_custom_code_creation():
    """Only one request may successfully claim the same custom code."""

    owner_id = create_test_owner()
    barrier = Barrier(2)

    def create_attempt():
        session = SessionLocal()
        try:
            barrier.wait(timeout=5)
            try:
                create_link(
                    session,
                    "https://example.com",
                    owner_id,
                    custom_code="race-test",
                )
                return "created"
            except CodeConflict:
                return "conflict"
        finally:
            session.close()

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: create_attempt(), range(2)))

    assert results.count("created") == 1
    assert results.count("conflict") == 1

    db = SessionLocal()
    try:
        links = db.query(ShortLink).filter_by(code="race-test").all()
        assert len(links) == 1
    finally:
        db.close()


def test_generated_code_collision_retry(monkeypatch):
    """Generated codes must be regenerated after a uniqueness collision."""

    owner_id = create_test_owner()

    db = SessionLocal()
    try:
        create_link(
            db,
            "https://first.example.com",
            owner_id,
            custom_code="taken-code",
        )
    finally:
        db.close()

    generated_codes = iter(["taken-code", "fresh-code"])

    import app.service as service

    monkeypatch.setattr(
        service,
        "generate_code",
        lambda length=7: next(generated_codes),
    )

    db = SessionLocal()
    try:
        link = create_link(
            db,
            "https://second.example.com",
            owner_id,
        )
        assert link.code == "fresh-code"
    finally:
        db.close()


def test_expiration_boundary():
    """A link is expired at the exact expiration timestamp."""

    import app.service as service

    owner_id = create_test_owner()

    expiry = datetime(2026, 12, 12, 12, 0, 0, tzinfo=timezone.utc)

    link = ShortLink(
        code="boundary-test",
        original_url="https://example.com",
        owner_id=owner_id,
        expires_at=expiry,
    )

    assert service.is_expired(
        link,
        now=expiry - timedelta(microseconds=1),
    ) is False

    assert service.is_expired(link, now=expiry) is True


def test_expired_link_cannot_be_redirected():
    """An expired link must not increment its hit count."""

    owner_id = create_test_owner()

    db = SessionLocal()
    try:
        link = ShortLink(
            code="expired-redirect",
            original_url="https://example.com",
            owner_id=owner_id,
            expires_at=datetime.now(timezone.utc) - timedelta(seconds=10),
        )
        db.add(link)
        db.commit()

        with pytest.raises(LinkExpired):
            redirect_target(db, "expired-redirect")

        db.refresh(link)
        assert link.hit_count == 0
    finally:
        db.close()


def test_deleted_link_cannot_be_retrieved():
    """A deleted link must no longer be available."""

    owner_id = create_test_owner()

    db = SessionLocal()
    try:
        create_link(
            db,
            "https://example.com",
            owner_id,
            custom_code="deleted-test",
        )

        db.query(ShortLink).filter_by(code="deleted-test").delete()
        db.commit()

        with pytest.raises(LinkNotFound):
            get_link(db, "deleted-test")
    finally:
        db.close()


def test_concurrent_delete_and_redirect():
    """Concurrent deletion and redirection must remain consistent."""

    from app.service import delete_link

    owner_id = create_test_owner()

    db = SessionLocal()
    try:
        create_link(
            db,
            "https://example.com",
            owner_id,
            custom_code="delete-race",
        )
    finally:
        db.close()

    barrier = Barrier(2)

    def perform_redirect():
        session = SessionLocal()
        try:
            barrier.wait(timeout=5)
            try:
                return redirect_target(session, "delete-race")
            except LinkNotFound:
                return "not_found"
        finally:
            session.close()

    def perform_delete():
        session = SessionLocal()
        try:
            barrier.wait(timeout=5)
            delete_link(session, "delete-race", owner_id)
            return "deleted"
        finally:
            session.close()

    with ThreadPoolExecutor(max_workers=2) as executor:
        redirect_future = executor.submit(perform_redirect)
        delete_future = executor.submit(perform_delete)

        redirect_result = redirect_future.result()
        delete_result = delete_future.result()

    assert delete_result == "deleted"
    assert redirect_result in ("https://example.com", "not_found")

    db = SessionLocal()
    try:
        link = db.query(ShortLink).filter_by(code="delete-race").first()
        assert link is None
    finally:
        db.close()


def test_redirect_expiration_is_checked_atomically(monkeypatch):
    """A link expiring at the update boundary must not receive a hit."""

    import app.service as service

    owner_id = create_test_owner()

    expiry = datetime(
        2026, 12, 12, 12, 0, 0,
        tzinfo=timezone.utc,
    )

    db = SessionLocal()
    try:
        db.add(
            ShortLink(
                code="atomic-expiry",
                original_url="https://example.com",
                owner_id=owner_id,
                expires_at=expiry,
            )
        )
        db.commit()
    finally:
        db.close()

    monkeypatch.setattr(service, "now_utc", lambda: expiry)

    db = SessionLocal()
    try:
        with pytest.raises(LinkExpired):
            redirect_target(db, "atomic-expiry")
    finally:
        db.close()

    db = SessionLocal()
    try:
        link = db.query(ShortLink).filter_by(
            code="atomic-expiry"
        ).one()

        assert link.hit_count == 0
    finally:
        db.close()
