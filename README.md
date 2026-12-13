# URL Shortener Service

A URL shortening REST API built with **FastAPI, SQLAlchemy, and SQLite**. Supports custom short codes, link expiration, ownership-based management, usage statistics, and rate limiting.

## Features

- Create short links with randomly generated or custom codes.
- Redirect users to original destinations.
- Set optional link expiration (TTL).
- Retrieve link metadata.
- Delete links with ownership checks.
- Track redirect hits and usage statistics.
- Validate destination URLs.
- Prevent duplicate short codes using database constraints.
- Apply configurable rate limits to link creation and redirects.
- Handle concurrent redirect requests with atomic hit counting.

## Technology Stack

- Python 3.14
- FastAPI
- SQLAlchemy
- Pydantic
- SQLite
- Pytest

## Requirements

- Python 3.10+
- pip

## Installation

Clone the repository:

```bash
git clone https://github.com/MaheraKeshan/url-shortener-service.git
cd url-shortener-service
```

Create and activate a virtual environment:

**Windows PowerShell**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS/Linux**

```bash
python -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create your environment file:

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

**macOS/Linux**

```bash
cp .env.example .env
```

Start the development server:

```bash
uvicorn app.main:app --reload
```

API documentation:

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health check: http://localhost:8000/health

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./url_shortener.db` | Database connection URL |
| `BASE_URL` | `http://localhost:8000` | Base URL used to generate short links |
| `CODE_LENGTH` | `7` | Length of randomly generated codes |
| `CREATE_RATE_LIMIT` | `10` | Maximum link creation requests per window |
| `REDIRECT_RATE_LIMIT` | `120` | Maximum redirect requests per window |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | Rate-limit window duration |

## API Endpoints

All error responses use FastAPI's standard JSON format:

```json
{
  "detail": "Error description"
}
```

| Method | Endpoint | Description | Success |
|---|---|---|---|
| POST | `/api/links` | Create a short link | 201 |
| GET | `/{code}` | Redirect to original URL | 307 |
| GET | `/api/links/{code}` | Retrieve link metadata | 200 |
| DELETE | `/api/links/{code}` | Delete a short link | 204 |
| GET | `/api/stats` | Retrieve owner statistics | 200 |
| GET | `/health` | Health check | 200 |

### Create a Short Link

**Request**

```http
POST /api/links
X-Owner-ID: alice
Content-Type: application/json
```

```json
{
  "url": "https://example.com/article",
  "custom_code": "my-article",
  "ttl_seconds": 86400
}
```

`custom_code` and `ttl_seconds` are optional.

- Custom codes must contain 3–32 letters, digits, underscores, or hyphens.
- TTL must be between 1 second and 365 days.
- Only HTTP and HTTPS destination URLs are accepted.
- Embedded URL credentials are rejected.
- Localhost, private/non-public IP addresses, and `.localhost` and `.local` hostnames are rejected.
- Reserved short codes cannot be used.

### Create Response

**Status:** `201 Created`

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

### Link Metadata

**Endpoint:** `GET /api/links/{code}`

Returns the code, original URL, owner ID, creation date, expiration date, and hit count.

### Delete a Link

**Endpoint:** `DELETE /api/links/{code}`

Only the link owner can delete the link.

### Statistics

**Endpoint:** `GET /api/stats`

Example response:

```json
{
  "total_links": 4,
  "active_links": 3,
  "expired_links": 1,
  "total_hits": 28
}
```

## Status Codes

| Status | Meaning |
|---|---|
| 201 | Link created |
| 204 | Link deleted |
| 307 | Temporary redirect |
| 400 | Invalid owner header |
| 403 | Ownership permission denied |
| 404 | Short link not found |
| 409 | Short code conflict |
| 410 | Link expired |
| 422 | Request validation failed |

## Consistency and Concurrency

- Short codes have a database-level unique constraint.
- Generated short codes are retried when collisions occur.
- Custom-code conflicts are handled through database constraints.
- Redirect hit counting uses an atomic SQL update to avoid lost increments.
- SQLite connections use a busy timeout and support multithreaded application access.
- Expired links return `410 Gone` but remain in the database.
- A cleanup job can be introduced if physical deletion of expired links is required.

## Rate Limiting

The service includes configurable rate limits for:

- Link creation.
- Redirect requests.

The current implementation uses in-memory rate limiting. Limits are local to the running application process and are reset when the process restarts. A shared backend such as Redis would be needed for consistent rate limiting across multiple application instances.

## Running Tests

Run the complete test suite:

```bash
python -m pytest -v
```

Or use the concise output:

```bash
python -m pytest -q
```

Latest local test result: **68 passed**.

## Security and Production Considerations

- `X-Owner-ID` is a demonstration ownership mechanism, not production authentication. Replace it with verified JWT, OAuth, or session-based identity.
- Destination URL validation rejects common local and non-public address forms, but does not perform DNS resolution checks. It should not be treated as a complete destination-security guarantee.
- Use HTTPS and configure `BASE_URL` with your public domain.
- Use Alembic migrations instead of relying on `create_all` for production schema management.
- Use a shared rate-limiting backend when running multiple application instances.
- Consider PostgreSQL for higher-concurrency production workloads.
- Add structured logging, monitoring, abuse detection, and operational backups.
- Define retention policies for expired and deleted links.

## License

Add your chosen open-source license before distributing the project.
