from fastapi import FastAPI, Depends, Header, HTTPException, Response
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session
from .database import Base, engine, get_db
from .schemas import LinkCreate, LinkResponse, LinkMetadata, StatsResponse
from .service import create_link, get_link, redirect_target, delete_link, get_stats, LinkNotFound, LinkExpired, CodeConflict, NotOwner
from .config import BASE_URL, CODE_LENGTH
from .rate_limit import (
    limit_link_creation,
    limit_redirect,
)

Base.metadata.create_all(bind=engine)
app = FastAPI(title="URL Shortener Service", version="1.0.0",
              description="Create, manage, redirect and measure short links.")

def owner(x_owner_id: str = Header(..., alias="X-Owner-ID")):
    value = x_owner_id.strip()
    if not value or len(value) > 128:
        raise HTTPException(status_code=400, detail="Invalid X-Owner-ID header")
    return value

def map_lookup_errors(exc):
    if isinstance(exc, LinkNotFound):
        raise HTTPException(status_code=404, detail="Short link not found")
    if isinstance(exc, LinkExpired):
        raise HTTPException(status_code=410, detail="Short link has expired")

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post(
    "/api/links",
    response_model=LinkResponse,
    status_code=201,
    dependencies=[Depends(limit_link_creation)],
)
def create(payload: LinkCreate, db: Session = Depends(get_db), owner_id: str = Depends(owner)):
    try:
        link = create_link(db, str(payload.url), owner_id, payload.custom_code, payload.ttl_seconds, CODE_LENGTH)
    except CodeConflict:
        raise HTTPException(status_code=409, detail="Short code is already in use")
    return LinkResponse(code=link.code, short_url=f"{BASE_URL}/{link.code}",
                        original_url=link.original_url, created_at=link.created_at,
                        expires_at=link.expires_at, hit_count=link.hit_count)

@app.get(
    "/{code}",
    dependencies=[Depends(limit_redirect)],
)
def redirect(code: str, db: Session = Depends(get_db)):
    try:
        target = redirect_target(db, code)
    except (LinkNotFound, LinkExpired) as exc:
        map_lookup_errors(exc)
    return RedirectResponse(url=target, status_code=307)

@app.get("/api/links/{code}", response_model=LinkMetadata)
def metadata(code: str, db: Session = Depends(get_db), owner_id: str = Depends(owner)):
    try:
        link = get_link(db, code)
    except (LinkNotFound, LinkExpired) as exc:
        map_lookup_errors(exc)
    if link.owner_id != owner_id:
        raise HTTPException(status_code=403, detail="You do not own this link")
    return link

@app.delete("/api/links/{code}", status_code=204)
def remove(code: str, db: Session = Depends(get_db), owner_id: str = Depends(owner)):
    try:
        delete_link(db, code, owner_id)
    except LinkNotFound as exc:
        map_lookup_errors(exc)
    except NotOwner:
        raise HTTPException(status_code=403, detail="You do not own this link")
    return Response(status_code=204)

@app.get("/api/stats", response_model=StatsResponse)
def stats(db: Session = Depends(get_db), owner_id: str = Depends(owner)):
    return get_stats(db, owner_id)
