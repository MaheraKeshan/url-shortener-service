
import secrets
import string
from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update, func
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from .models import ShortLink

ALPHABET = string.ascii_letters + string.digits


class LinkNotFound(Exception):
    pass


class LinkExpired(Exception):
    pass


class CodeConflict(Exception):
    pass


class NotOwner(Exception):
    pass


def now_utc():
    return datetime.now(timezone.utc)


def as_utc(value):
    # SQLite may return naive datetimes even when timezone=True.
    return (
        value.replace(tzinfo=timezone.utc)
        if value and value.tzinfo is None
        else value
    )


def is_expired(link, now=None):
    return (
        link.expires_at is not None
        and as_utc(link.expires_at) <= (now or now_utc())
    )


def generate_code(length=7):
    return ''.join(secrets.choice(ALPHABET) for _ in range(length))


def create_link(
    db: Session,
    url: str,
    owner_id: str,
    custom_code=None,
    ttl_seconds=None,
    code_length=7,
):
    expires_at = (
        now_utc() + timedelta(seconds=ttl_seconds)
        if ttl_seconds
        else None
    )

    attempts = 1 if custom_code else 10

    for _ in range(attempts):
        code = custom_code or generate_code(code_length)

        link = ShortLink(
            code=code,
            original_url=str(url),
            owner_id=owner_id,
            expires_at=expires_at,
        )

        db.add(link)

        try:
            db.commit()
            db.refresh(link)
            return link

        except IntegrityError as exc:
            db.rollback()

            original_error = exc.orig
            sqlstate = getattr(original_error, "sqlstate", None)

            diagnostic = getattr(original_error, "diag", None)
            constraint_name = getattr(
                diagnostic,
                "constraint_name",
                None,
            )

            is_code_conflict = (
                sqlstate == "23505"
                and constraint_name == "ix_short_links_code"
            )

            # SQLite reports unique violations differently.
            dialect = getattr(getattr(db, "bind", None), "dialect", None)

            if getattr(dialect, "name", None) == "sqlite":
                error_message = str(original_error).lower()
                is_code_conflict = (
                    "unique constraint failed: short_links.code"
                    in error_message
                )

            if not is_code_conflict:
                raise

            if custom_code:
                raise CodeConflict() from exc

    raise CodeConflict(
        "Could not allocate a unique short code; retry the request."
    )


def get_link(db: Session, code: str):
    link = db.scalar(
        select(ShortLink).where(ShortLink.code == code)
    )

    if link is None:
        raise LinkNotFound()

    if is_expired(link):
        raise LinkExpired()

    return link


def redirect_target(db: Session, code: str):
    now = now_utc()

    # Check expiration and increment hits in one atomic SQL operation.
    result = db.execute(
        update(ShortLink)
        .where(
            ShortLink.code == code,
            (ShortLink.expires_at.is_(None))
            | (ShortLink.expires_at > now),
        )
        .values(hit_count=ShortLink.hit_count + 1)
    )

    if result.rowcount != 1:
        link = db.scalar(
            select(ShortLink).where(ShortLink.code == code)
        )

        expired = link is not None and is_expired(link, now)
        db.rollback()

        if expired:
            raise LinkExpired()

        raise LinkNotFound()

    target = db.scalar(
        select(ShortLink.original_url).where(
            ShortLink.code == code
        )
    )

    if target is None:
        db.rollback()
        raise LinkNotFound()

    db.commit()
    return target


def delete_link(db: Session, code: str, owner_id: str):
    link = db.scalar(
        select(ShortLink).where(ShortLink.code == code)
    )

    if link is None:
        raise LinkNotFound()

    if link.owner_id != owner_id:
        raise NotOwner()

    db.delete(link)
    db.commit()


def get_stats(db: Session, owner_id: str):
    now = now_utc()

    total = db.scalar(
        select(func.count())
        .select_from(ShortLink)
        .where(ShortLink.owner_id == owner_id)
    )

    active = db.scalar(
        select(func.count())
        .select_from(ShortLink)
        .where(
            ShortLink.owner_id == owner_id,
            (ShortLink.expires_at.is_(None))
            | (ShortLink.expires_at > now),
        )
    )

    total_hits = db.scalar(
        select(func.coalesce(func.sum(ShortLink.hit_count), 0))
        .where(ShortLink.owner_id == owner_id)
    )

    total = total or 0
    active = active or 0

    return {
        "total_links": total,
        "active_links": active,
        "expired_links": total - active,
        "total_hits": total_hits or 0,
    }
