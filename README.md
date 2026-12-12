# URL Shortener Service

A complete FastAPI + SQLAlchemy + SQLite backend for shortening URLs.

## Requirements
- Python 3.10+
- pip

## Setup

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs  
Health: http://localhost:8000/health

## Authentication / ownership model
This starter uses an `X-Owner-ID` request header as a simple identity boundary for demonstrating ownership. It is **not production authentication**. Replace it with verified user identity from JWT/session middleware before deployment. Never trust a client-supplied owner ID in a public production API.

## API contract

All error responses use FastAPI's JSON shape: `{"detail":"..."}`.

| Method | Route | Purpose | Success |
|---|---|---|---|
| POST | `/api/links` | Create a link | `201` |
| GET | `/{code}` | Redirect to original URL | `307` |
| GET | `/api/links/{code}` | Owner-only metadata | `200` |
| DELETE | `/api/links/{code}` | Owner-only deletion | `204` |
| GET | `/api/stats` | Owner aggregate statistics | `200` |
| GET | `/health` | Health check | `200` |

### Create request
Header: `X-Owner-ID: alice`

```json
{
  "url": "https://example.com/article",
  "custom_code": "my-article",
  "ttl_seconds": 86400
}
```

`custom_code` and `ttl_seconds` are optional. Codes must be 3–32 characters and contain only letters, digits, `_` or `-`. TTL must be between 1 second and 365 days. Only HTTP(S) URLs are accepted by `HttpUrl`.

### Create response (`201`)
```json
{
  "code": "my-article",
  "short_url": "http://localhost:8000/my-article",
  "original_url": "https://example.com/article",
  "created_at": "2026-01-01T12:00:00",
  "expires_at": "2026-01-02T12:00:00",
  "hit_count": 0
}
```

### Metadata response (`200`)
Returns `code`, `original_url`, `owner_id`, `created_at`, `expires_at`, and `hit_count`.

### Statistics response (`200`)
```json
{
  "total_links": 4,
  "active_links": 3,
  "expired_links": 1,
  "total_hits": 28
}
```

## Status codes
- `201`: link created
- `204`: link deleted
- `307`: temporary redirect
- `400`: invalid owner header
- `403`: caller does not own the link
- `404`: code does not exist
- `409`: custom code conflict / generated-code allocation failure
- `410`: link expired
- `422`: request validation failure

## Consistency and concurrency
- `code` has a database-level unique constraint. Custom-code races are resolved by the database constraint, not a prior existence check.
- Generated-code creation retries after unique-key collisions.
- Hit counting uses one SQL expression (`hit_count = hit_count + 1`) rather than a read/modify/write in application memory, preventing lost increments between concurrent requests.
- SQLite connections disable the single-thread check and configure a busy timeout. SQLite serializes writers; for high write throughput, move to PostgreSQL and retain atomic SQL updates.
- TTL is enforced when a code is accessed. Expired rows remain stored and are counted as expired; this implementation does not physically purge them. A periodic cleanup job can be added if physical deletion is required.

## Run tests
```bash
pytest -q
```

## Production hardening checklist
- Replace `X-Owner-ID` with authenticated identity (JWT/OAuth/session).
- Use HTTPS and set `BASE_URL` to the public domain.
- Use Alembic migrations instead of `create_all`.
- Add rate limiting, request logging, abuse detection, and monitoring.
- Consider PostgreSQL for concurrent production workloads.
- Define whether stats should include deleted/expired links and whether redirects should be cached.
