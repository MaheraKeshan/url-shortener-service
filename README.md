# URL Shortener Service

A secure URL shortening REST API built with **FastAPI, SQLAlchemy, SQLite, and JWT authentication**. Create custom or randomly generated short links, manage user-owned links, track usage statistics, and protect API endpoints with authentication and configurable rate limiting.

## Features

### URL Management
- Create short links with randomly generated or custom codes.
- Redirect users to original destinations.
- Set optional link expiration (TTL).
- Retrieve link metadata.
- Delete links with ownership checks.
- Track redirect hits and usage statistics.
- Validate destination URLs.
- Prevent duplicate short codes using database constraints.
- Handle concurrent redirect requests with atomic hit counting.

### Authentication and Security
- User registration and login.
- JWT-based authentication using Bearer tokens.
- Argon2 password hashing.
- Password validation with a minimum length of 12 characters.
- Email normalization and duplicate-account prevention.
- Required JWT subject and expiration claims.
- Token expiration and user existence validation.
- Protected user-specific endpoints.
- Login and registration rate limiting.
- Generic login errors and dummy password verification for unknown email addresses.

### Rate Limiting
- Configurable link creation limits.
- Configurable redirect limits.
- Configurable login limits.
- Configurable registration limits.
- Thread-safe sliding-window request tracking.
- HTTP 429 responses with `Retry-After` headers.
- Periodic cleanup of expired rate-limit entries.

## Technology Stack

- Python 3.14
- FastAPI
- SQLAlchemy
- Pydantic
- SQLite
- PyJWT
- pwdlib with Argon2
- python-dotenv
- Pytest

## Requirements

- Python 3.14
- pip

## Installation

Clone the repository:

```bash
git clone https://github.com/MaheraKeshan/url-shortener-service.git
cd url-shortener-service
```

Create and activate a virtual environment.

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
python -m pip install -r requirements.txt
```

Create your environment file.

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

**macOS/Linux**

```bash
cp .env.example .env
```

Generate a secure JWT secret and configure it as `JWT_SECRET_KEY` in your `.env` file:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Never commit your actual `.env` file or expose your JWT secret.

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
| `LOGIN_RATE_LIMIT` | `5` | Maximum login requests per window |
| `REGISTER_RATE_LIMIT` | `5` | Maximum registration requests per window |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | Rate-limit window duration |
| `JWT_SECRET_KEY` | Required | Secret used to sign JWTs (minimum 32 characters) |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | JWT access-token lifetime |

## API Endpoints

All error responses use FastAPI's standard JSON format:

```json
{
  "detail": "Error description"
}
```

### Authentication

| Method | Endpoint | Description | Success |
|---|---|---|---|
| POST | `/api/auth/register` | Register a new account | 201 |
| POST | `/api/auth/login` | Authenticate and obtain a JWT | 200 |

### Link Management

| Method | Endpoint | Authentication | Success |
|---|---|---|---|
| POST | `/api/links` | Required | 201 |
| GET | `/{code}` | Public | 307 |
| GET | `/api/links/{code}` | Required | 200 |
| DELETE | `/api/links/{code}` | Required | 204 |
| GET | `/api/stats` | Required | 200 |
| GET | `/health` | Public | 200 |

### Register an Account

**Request**

```http
POST /api/auth/register
Content-Type: application/json
```

```json
{
  "email": "alice@example.com",
  "password": "StrongPassword123!"
}
```

**Response:** `201 Created`

```json
{
  "id": "user-uuid",
  "email": "alice@example.com",
  "created_at": "2026-01-01T12:00:00"
}
```

Passwords must contain between 12 and 128 characters.

Registering an email address that already exists returns `409 Conflict`.

### Login

**Request**

```http
POST /api/auth/login
Content-Type: application/json
```

```json
{
  "email": "alice@example.com",
  "password": "StrongPassword123!"
}
```

**Response:** `200 OK`

```json
{
  "access_token": "your-jwt-access-token",
  "token_type": "bearer"
}
```

Invalid credentials return `401 Unauthorized` with a generic error message.

Use the returned access token to access protected endpoints.

### Authentication Header

Include the token in the Authorization header:

```http
Authorization: Bearer your-jwt-access-token
```

Protected endpoints require a valid, unexpired token belonging to an existing user.

### Create a Short Link

**Request**

```http
POST /api/links
Authorization: Bearer your-jwt-access-token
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

Validation rules:

- Custom codes must contain 3–32 letters, digits, underscores, or hyphens.
- TTL must be between 1 second and 365 days.
- Only HTTP and HTTPS destination URLs are accepted.
- Embedded URL credentials are rejected.
- Localhost, `.localhost`, and `.local` hostnames are rejected.
- Private, reserved, and non-public IP address literals are rejected.
- Reserved short codes cannot be used.

**Response:** `201 Created`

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

### Redirect to Original URL

**Endpoint:** `GET /{code}`

Redirects visitors to the original destination using HTTP `307 Temporary Redirect`.

Redirects are public and do not require authentication.

- Successful redirect: `307 Temporary Redirect`
- Unknown short code: `404 Not Found`
- Expired link: `410 Gone`
- Rate limit exceeded: `429 Too Many Requests`

Each successful redirect increments the link's hit counter.

### Link Metadata

**Endpoint:** `GET /api/links/{code}`

Requires authentication.

Returns:

- Short code
- Original URL
- Owner ID
- Creation date
- Expiration date
- Hit count

Only the link owner can retrieve its metadata.

### Delete a Link

**Endpoint:** `DELETE /api/links/{code}`

Requires authentication.

Only the link owner can delete the link.

**Response:** `204 No Content`

### Usage Statistics

**Endpoint:** `GET /api/stats`

Requires authentication.

Returns statistics belonging to the authenticated user:

```json
{
  "total_links": 10,
  "active_links": 8,
  "expired_links": 2,
  "total_hits": 150
}
```

The values above are illustrative examples.

## Security Considerations and Limitations

### Password Security
- Passwords are hashed using Argon2 through `pwdlib`.
- Plaintext passwords are never stored.
- Login failures use generic error messages.
- Dummy Argon2 verification is performed for unknown email addresses to reduce account-enumeration timing differences.

### JWT Authentication
- JWTs are signed using HS256.
- The signing secret must contain at least 32 characters.
- Tokens include subject and expiration claims.
- Protected requests validate the token and check that its associated user still exists.

### Destination URL Validation
- Only HTTP and HTTPS URLs are accepted.
- Embedded credentials, local hostnames, and non-public IP address literals are rejected.
- Domain names are not resolved through DNS to check whether they point to private IP addresses.
- The service redirects visitors to destinations; it does not fetch destination URLs itself.

### Rate Limiting
- Configurable link creation limits.
- Configurable redirect limits.
- Configurable login limits.
- Configurable registration limits.
- Thread-safe, in-memory sliding-window request tracking by client IP.
- HTTP 429 responses with `Retry-After` headers.
- Periodic cleanup of expired rate-limit entries.
- Rate-limit state is local to each application process.

### Production Considerations
Before production deployment, consider:

- Use HTTPS for all public API traffic.
- Use a strong, unique JWT secret stored in a secure environment-variable or secrets-management system.
- Use PostgreSQL for production database workloads.
- Introduce Alembic database migrations.
- Use Redis or another shared store for distributed rate limiting.
- Configure trusted reverse proxies correctly when deploying behind a load balancer.
- Configure backups, monitoring, logging, and operational alerts.
- Review account registration and abuse-prevention policies.

## Running Tests

Run the complete test suite:

```bash
python -m pytest -v
```

Run authentication tests:

```bash
python -m pytest tests/test_auth.py -v
```

Run rate-limiting tests:

```bash
python -m pytest tests/test_rate_limit.py -v
```

The project includes tests for:

- User registration and login.
- Password hashing and authentication.
- JWT validation and expiration.
- Protected endpoint access.
- Link creation and ownership.
- Redirect behavior and expiration.
- Rate limiting.
- Response contracts.
- Concurrent operations.

## License

Add your chosen open-source license before distributing this project.