from contextlib import asynccontextmanager

from sqlalchemy import text

from fastapi import FastAPI, Depends, HTTPException, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from .database import engine, get_db
from .redis_client import connect_redis, close_redis, redis_client
from .models import User
from .schemas import (
    LinkCreate,
    LinkResponse,
    LinkMetadata,
    StatsResponse,
    UserRegister,
    UserResponse,
    UserLogin,
    TokenResponse,
)
from .service import (
    create_link,
    get_link,
    redirect_target,
    delete_link,
    get_stats,
    LinkNotFound,
    LinkExpired,
    CodeConflict,
    NotOwner,
)
from .config import BASE_URL, CODE_LENGTH
from .rate_limit import (
    limit_link_creation,
    limit_redirect,
    limit_login,
    limit_registration,
)
from .user_service import (
    register_user,
    authenticate_user,
    EmailAlreadyRegistered,
)
from .auth import create_access_token, get_current_user


@asynccontextmanager
async def lifespan(app: FastAPI):
    connect_redis()
    try:
        yield
    finally:
        close_redis()


app = FastAPI(
    title="URL Shortener Service",
    version="1.0.0",
    description="Create, manage, redirect and measure short links.",
    lifespan=lifespan,
)


def map_lookup_errors(exc):
    if isinstance(exc, LinkNotFound):
        raise HTTPException(
            status_code=404,
            detail="Short link not found",
        )

    if isinstance(exc, LinkExpired):
        raise HTTPException(
            status_code=410,
            detail="Short link has expired",
        )


@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/ready")
def readiness():
    checks = {}

    # Check database connectivity.
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))

        checks["database"] = "ok"

    except Exception:
        checks["database"] = "unavailable"

    # Check Redis connectivity.
    try:
        redis_client.ping()
        checks["redis"] = "ok"

    except Exception:
        checks["redis"] = "unavailable"

    if any(status != "ok" for status in checks.values()):
        raise HTTPException(
            status_code=503,
            detail={
                "status": "not_ready",
                "checks": checks,
            },
        )

    return {
        "status": "ok",
        "checks": checks,
    }


@app.post(
    "/api/auth/register",
    response_model=UserResponse,
    status_code=201,
    dependencies=[Depends(limit_registration)],
)

def register(
    payload: UserRegister,
    db: Session = Depends(get_db),
):
    try:
        user = register_user(
            db,
            str(payload.email),
            payload.password,
        )
    except EmailAlreadyRegistered:
        raise HTTPException(
            status_code=409,
            detail="An account with this email already exists",
        )

    return user


@app.post(
    "/api/auth/login",
    response_model=TokenResponse,
    dependencies=[Depends(limit_login)],
)
def login(
    payload: UserLogin,
    db: Session = Depends(get_db),
):
    user = authenticate_user(
        db,
        str(payload.email),
        payload.password,
    )

    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return TokenResponse(
        access_token=create_access_token(user.id),
    )


@app.post(
    "/api/links",
    response_model=LinkResponse,
    status_code=201,
    dependencies=[Depends(limit_link_creation)],
)
def create(
    payload: LinkCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        link = create_link(
            db,
            str(payload.url),
            current_user.id,
            payload.custom_code,
            payload.ttl_seconds,
            CODE_LENGTH,
        )
    except CodeConflict:
        raise HTTPException(
            status_code=409,
            detail="Short code is already in use",
        )

    return LinkResponse(
        code=link.code,
        short_url=f"{BASE_URL}/{link.code}",
        original_url=link.original_url,
        created_at=link.created_at,
        expires_at=link.expires_at,
        hit_count=link.hit_count,
    )


@app.get(
    "/{code}",
    dependencies=[Depends(limit_redirect)],
)
def redirect(
    code: str,
    db: Session = Depends(get_db),
):
    try:
        target = redirect_target(db, code)
    except (LinkNotFound, LinkExpired) as exc:
        map_lookup_errors(exc)

    return RedirectResponse(
        url=target,
        status_code=307,
    )


@app.get(
    "/api/links/{code}",
    response_model=LinkMetadata,
)
def metadata(
    code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        link = get_link(db, code)
    except (LinkNotFound, LinkExpired) as exc:
        map_lookup_errors(exc)

    if link.owner_id != current_user.id:
        raise HTTPException(
            status_code=403,
            detail="You do not own this link",
        )

    return link


@app.delete(
    "/api/links/{code}",
    status_code=204,
)
def remove(
    code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        delete_link(db, code, current_user.id)
    except LinkNotFound as exc:
        map_lookup_errors(exc)
    except NotOwner:
        raise HTTPException(
            status_code=403,
            detail="You do not own this link",
        )

    return Response(status_code=204)


@app.get(
    "/api/stats",
    response_model=StatsResponse,
)
def stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_stats(db, current_user.id)
