
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .models import User
from .auth import hash_password, verify_password

DUMMY_PASSWORD_HASH = hash_password(
    "dummy-password-for-timing-protection"
)


class EmailAlreadyRegistered(Exception):
    pass


def register_user(
    db: Session,
    email: str,
    password: str,
) -> User:
    normalized_email = email.strip().lower()

    existing_user = db.scalar(
        select(User).where(User.email == normalized_email)
    )

    if existing_user:
        raise EmailAlreadyRegistered()

    user = User(
        email=normalized_email,
        hashed_password=hash_password(password),
    )

    db.add(user)

    try:
        db.commit()
        db.refresh(user)
        return user

    except IntegrityError:
        db.rollback()

        # Handle concurrent registration attempts safely.
        existing_user = db.scalar(
            select(User).where(User.email == normalized_email)
        )

        if existing_user:
            raise EmailAlreadyRegistered()

        raise


def authenticate_user(
    db: Session,
    email: str,
    password: str,
) -> User | None:
    normalized_email = email.strip().lower()

    user = db.scalar(
        select(User).where(User.email == normalized_email)
    )

    if user is None:
        verify_password(password, DUMMY_PASSWORD_HASH)
        return None

    if not verify_password(password, user.hashed_password):
        return None

    return user