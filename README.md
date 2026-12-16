# ≡ƒöù URL Shortener Service

<p align="left">
  <img src="https://img.shields.io/badge/Python-3.14-blue?style=flat-square&logo=python&logoColor=white" alt="Python 3.14"/>
  <img src="https://img.shields.io/badge/FastAPI-REST%20API-009688?style=flat-square&logo=fastapi&logoColor=white" alt="FastAPI"/>
  <img src="https://img.shields.io/badge/SQLAlchemy-ORM-red?style=flat-square" alt="SQLAlchemy"/>
  <img src="https://img.shields.io/badge/Alembic-Database%20Migrations-6BA81E?style=flat-square" alt="Alembic"/>
  <img src="https://img.shields.io/badge/JWT-Authentication-black?style=flat-square&logo=jsonwebtokens" alt="JWT"/>
  <img src="https://img.shields.io/badge/PostgreSQL-Supported-4169E1?style=flat-square&logo=postgresql&logoColor=white" alt="PostgreSQL"/>
  <img src="https://img.shields.io/badge/SQLite-Supported-003B57?style=flat-square&logo=sqlite&logoColor=white" alt="SQLite"/>
  <img src="https://img.shields.io/badge/Redis-Distributed%20Rate%20Limiting-DC382D?style=flat-square&logo=redis&logoColor=white" alt="Redis"/>
  <img src="https://img.shields.io/badge/Tests-Pytest-0A9EDC?style=flat-square&logo=pytest&logoColor=white" alt="Pytest"/>
  <img src="https://img.shields.io/badge/CI-GitHub%20Actions-2088FF?style=flat-square&logo=githubactions&logoColor=white" alt="GitHub Actions"/>
</p>

A secure, authenticated URL shortening REST API built with **Python, FastAPI, SQLAlchemy, Redis, and support for both SQLite and PostgreSQL**.

The service allows users to create custom or randomly generated short links, manage their own URLs, track usage statistics, and protect their accounts with JWT authentication.

**Engineering focus:** REST API development, authentication, database design, schema migrations, URL validation, distributed rate limiting, automated testing, database integration, and backend security.

> **Project status:** Actively under development. Production deployment has not yet been completed. This project is not currently presented as a production-ready service.

---

## ≡ƒôæ Table of Contents

- [≡ƒÜÇ Project Overview](#-project-overview)
- [Γ£¿ Features](#-features)
- [≡ƒ¢á∩╕Å Technology Stack](#∩╕Å-technology-stack)
- [≡ƒÅù∩╕Å Architecture](#∩╕Å-architecture)
- [ΓÜÖ∩╕Å Installation and Setup](#∩╕Å-installation-and-setup)
- [≡ƒöÉ Environment Variables](#-environment-variables)
- [≡ƒôí API Documentation](#-api-documentation)
- [≡ƒùä∩╕Å Database Migrations](#∩╕Å-database-migrations)
- [≡ƒöÆ Security](#-security)
- [≡ƒº¬ Testing](#-testing)
- [≡ƒÜº Development Roadmap](#-development-roadmap)
- [≡ƒñ¥ Contributing](#-contributing)
- [≡ƒôä License](#-license)
- [≡ƒæ¿ΓÇì≡ƒÆ╗ Author](#-author)

---

## ≡ƒÜÇ Project Overview

This project is a backend-focused URL shortening service designed to demonstrate practical software engineering concepts beyond basic CRUD operations.

Users can register, authenticate, create short URLs, and manage their own links. Public visitors can access short URLs and get redirected to their original destinations.

The application emphasizes:

- Secure user authentication and authorization.
- Ownership-based resource access.
- Relational database design and integrity.
- Support for SQLite and PostgreSQL.
- Version-controlled database schema changes.
- Redis-backed distributed rate limiting.
- Reliable redirect and hit-count operations.
- Automated testing and continuous integration.
- Environment-based application configuration.

---

## Γ£¿ Features

### ≡ƒöù URL Management

- Generate randomly generated short codes.
- Create custom short codes.
- Redirect visitors to original destinations.
- Configure optional link expiration (TTL).
- Retrieve short-link metadata.
- Delete links with ownership verification.
- Track redirect hits.
- Retrieve account-specific usage statistics.
- Prevent duplicate short codes through database constraints.
- Atomically increment redirect hit counts.
- Handle concurrent database operations.

### ≡ƒöÉ Authentication and Authorization

- User registration and login.
- JWT-based authentication using Bearer tokens.
- Argon2 password hashing.
- Email validation and normalization.
- Password length validation.
- Protected API endpoints.
- User-specific link ownership.
- Generic login error responses.
- Dummy password verification for unknown accounts.
- JWT expiration and user existence validation.

### ≡ƒ¢í∩╕Å Distributed Rate Limiting

The application uses Redis to implement distributed rate limiting through an atomic sliding-window algorithm.

Features include:

- Redis-backed shared rate-limit state.
- Atomic request tracking using Redis Lua scripts.
- Redis server time for consistent request-window calculations.
- Configurable link creation limits.
- Configurable redirect limits.
- Configurable login limits.
- Configurable registration limits.
- Automatic expiration of inactive rate-limit keys.
- Configurable Redis key namespacing.
- HTTP `429 Too Many Requests` responses.
- `Retry-After` response headers.
- Fail-closed behavior returning HTTP `503 Service Unavailable` when Redis is unavailable.

Redis allows multiple application processes to share rate-limit state instead of maintaining independent in-memory counters.

### ≡ƒùä∩╕Å Database Management

- SQLAlchemy ORM.
- SQLite and PostgreSQL database support.
- Configurable database connections through environment variables.
- Relational user and short-link models.
- Foreign-key ownership relationships.
- Cascade deletion for user-owned links.
- Unique and performance-oriented indexes.
- Alembic version-controlled migrations.
- Fresh database initialization through migrations.
- Migration support for the project's previous SQLite schema.
- PostgreSQL-specific integration tests.

### ΓÜÖ∩╕Å API and Development

- RESTful API architecture.
- Pydantic request and response validation.
- FastAPI automatic OpenAPI documentation.
- Pytest automated test suite.
- GitHub Actions continuous integration.
- Environment-based configuration.
- Shared Redis client and connection lifecycle management.

---

## ≡ƒ¢á∩╕Å Technology Stack

| Category | Technology |
|---|---|
| Programming Language | Python 3.14 |
| Backend Framework | FastAPI |
| Databases | SQLite, PostgreSQL |
| PostgreSQL Driver | Psycopg 3 |
| ORM | SQLAlchemy |
| Database Migrations | Alembic |
| Data Validation | Pydantic |
| Authentication | JWT / PyJWT |
| Password Hashing | Argon2 / pwdlib |
| Distributed Rate Limiting | Redis |
| Redis Client | redis-py |
| Environment Configuration | python-dotenv |
| Testing | Pytest |
| HTTP Testing | httpx |
| Continuous Integration | GitHub Actions |
| Version Control | Git and GitHub |

---

## ≡ƒÅù∩╕Å Architecture

The application follows a layered backend structure, separating HTTP request handling, authentication, business logic, database operations, and distributed rate limiting.

```text
                         Client
                            |
                            v
                   FastAPI Application
                            |
                  +---------+---------+
                  |                   |
                  v                   v
            Authentication      Link Management
                  |                   |
                  v                   v
             JWT Validation      URL Validation
                  |                   |
                  +---------+---------+
                            |
                 +----------+----------+
                 |                     |
                 v                     v
           SQLAlchemy ORM          Redis Client
                 |                     |
          +------+------+              v
          |             |       Distributed Rate
          v             v          Limiting
        SQLite      PostgreSQL
```

The database backend is selected through the `DATABASE_URL` environment variable. Application models and business logic are shared across both database engines.

Redis provides shared rate-limit state across application processes. The Redis connection is initialized during application startup and its connection pool is closed during application shutdown.

### Main Application Components

| Component | Responsibility |
|---|---|
| `app/main.py` | FastAPI application, route registration, and application lifecycle |
| `app/models.py` | SQLAlchemy database models |
| `app/schemas.py` | Pydantic request and response schemas |
| `app/database.py` | Database engine and session management |
| `app/auth.py` | JWT authentication and authorization |
| `app/user_service.py` | User registration and authentication logic |
| `app/service.py` | Link creation, redirection, ownership operations, and statistics |
| `app/rate_limit.py` | Redis-backed distributed rate-limiting logic |
| `app/redis_client.py` | Shared Redis client and connection lifecycle |
| `migrations/` | Alembic migration environment and revisions |
| `tests/` | Automated application and database integration tests |

---

## ΓÜÖ∩╕Å Installation and Setup

### Requirements

- Python 3.14
- pip
- Git
- Docker (for the local Redis container)

For PostgreSQL:

- PostgreSQL database server.
- PostgreSQL credentials and an accessible database.

For Redis:

- Redis 7 or a compatible Redis server.

For PostgreSQL:
- PostgreSQL database server.
- PostgreSQL credentials and an accessible database.

### 1. Clone the Repository

```bash
git clone https://github.com/MaheraKeshan/url-shortener-service.git

cd url-shortener-service
```

### 2. Create a Virtual Environment

**Windows PowerShell**

```powershell
python -m venv .venv

.venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
python -m venv .venv

source .venv/bin/activate
```

### 3. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Configure Environment Variables

**Windows PowerShell**

```powershell
Copy-Item .env.example .env
```

**macOS / Linux**

```bash
cp .env.example .env
```

By default, the project uses SQLite. To use PostgreSQL, update `DATABASE_URL` in your `.env` file with your PostgreSQL connection string.

**SQLite example:**

```dotenv
DATABASE_URL=sqlite:///./url_shortener.db
```

**PostgreSQL example:**

```dotenv
DATABASE_URL=postgresql+psycopg://username:password@localhost:5432/url_shortener
```

Replace the example credentials and connection details with your actual PostgreSQL configuration. URL-encode special characters in the password.

Generate a secure JWT signing secret:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Set the generated value as `JWT_SECRET_KEY` in your `.env` file.

Never commit your actual `.env` file or expose your database credentials or JWT secret.

### 5. Start Redis

The default local configuration uses Redis at `localhost:6380`.

Create a dedicated Redis container:

```powershell
docker run -d `
  --name url-shortener-rate-limit-store `
  --restart unless-stopped `
  -p 6380:6379 `
  redis:7-alpine
```

If the container already exists, start it instead:

```powershell
docker start url-shortener-rate-limit-store
```

Verify Redis connectivity:

```powershell
docker exec url-shortener-rate-limit-store redis-cli ping
```

Expected response:

```text
PONG
```

The Redis connection URL and key namespace can be configured through `REDIS_URL` and `REDIS_KEY_PREFIX`.

### 6. Apply Database Migrations

Initialize the database schema:

```bash
python -m alembic upgrade head
```

Alembic applies migrations to the database selected by `DATABASE_URL`.

### 7. Start the Development Server

```bash
uvicorn app.main:app --reload
```

The API will be available at:

- API: http://localhost:8000
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Health Check: http://localhost:8000/health

---

## ≡ƒöÉ Environment Variables

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./url_shortener.db` | SQLite or PostgreSQL database connection URL |
| `BASE_URL` | `http://localhost:8000` | Public URL used to generate short links |
| `CODE_LENGTH` | `7` | Random short-code length |
| `CREATE_RATE_LIMIT` | `10` | Link creation requests per window |
| `REDIRECT_RATE_LIMIT` | `120` | Redirect requests per window |
| `LOGIN_RATE_LIMIT` | `5` | Login requests per window |
| `REGISTER_RATE_LIMIT` | `5` | Registration requests per window |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | Rate-limit window duration |
| `REDIS_URL` | `redis://localhost:6380/0` | Redis connection URL |
| `REDIS_KEY_PREFIX` | `url_shortener:rate_limit:` | Namespace prefix for rate-limit keys |
| `JWT_SECRET_KEY` | Required | JWT signing secret; minimum 32 characters |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `30` | JWT access-token lifetime |

The PostgreSQL integration tests additionally use `POSTGRES_TEST_DATABASE_URL` to connect to a separate test database. This variable is only needed when running those integration tests.

**Redis configuration notes:**

- Redis must be available when the application starts.
- The application verifies Redis connectivity during startup.
- The Redis connection pool is closed during application shutdown.
- `REDIS_KEY_PREFIX` isolates this application's rate-limit keys from other Redis workloads.
- Use `rediss://` for production Redis services that support TLS.

Never commit actual credentials, database URLs containing passwords, or JWT secrets.

---

## ≡ƒôí API Documentation

All error responses use FastAPI's standard JSON format.

### Authentication Endpoints

| Method | Endpoint | Description | Authentication |
|---|---|---|---|
| POST | `/api/auth/register` | Register a new account | Public |
| POST | `/api/auth/login` | Authenticate and obtain a JWT | Public |

### Link Management Endpoints

| Method | Endpoint | Description | Authentication |
|---|---|---|---|
| POST | `/api/links` | Create a short link | Required |
| GET | `/{code}` | Redirect to original URL | Public |
| GET | `/api/links/{code}` | Retrieve link metadata | Required |
| DELETE | `/api/links/{code}` | Delete an owned link | Required |
| GET | `/api/stats` | Retrieve account statistics | Required |
| GET | `/health` | Application health check | Public |

### Register an Account

`POST /api/auth/register`

**Request**

```json
{
  "email": "alice@example.com",
  "password": "StrongPassword123!"
}
```

Passwords must contain between 12 and 128 characters.

### Login

`POST /api/auth/login`

**Request**

```json
{
  "email": "alice@example.com",
  "password": "StrongPassword123!"
}
```

Successful authentication returns an access token:

```json
{
  "access_token": "your-jwt-access-token",
  "token_type": "bearer"
}
```

### Authentication Header

Include the token in protected API requests:

```http
Authorization: Bearer your-jwt-access-token
```

### Create a Short Link

`POST /api/links`

**Request**

```json
{
  "url": "https://example.com/article",
  "custom_code": "my-article",
  "ttl_seconds": 86400
}
```

`custom_code` and `ttl_seconds` are optional.

**Validation rules:**

- Custom codes must contain 3ΓÇô32 letters, digits, underscores, or hyphens.
- TTL must be between 1 second and 365 days.
- Only HTTP and HTTPS destination URLs are accepted.
- Embedded URL credentials are rejected.
- Localhost, `.localhost`, and `.local` hostnames are rejected.
- Private, reserved, and non-public IP address literals are rejected.
- Reserved short codes cannot be used.

### Redirect to Original URL

`GET /{code}`

The service redirects visitors using HTTP `307 Temporary Redirect`.

| Response | Meaning |
|---|---|
| 307 | Successful redirect |
| 404 | Short code not found |
| 410 | Link expired |
| 429 | Rate limit exceeded |
| 503 | Rate-limiting service unavailable |

Successful redirects increment the link's hit counter.

### Link Metadata

`GET /api/links/{code}`

Requires authentication.

Returns:

- Short code.
- Original URL.
- Owner ID.
- Creation date.
- Expiration date.
- Hit count.

Only the link owner can retrieve its metadata.

### Delete a Link

`DELETE /api/links/{code}`

Requires authentication.

Only the link owner can delete the link.

Successful deletion returns `204 No Content`.

### Usage Statistics

`GET /api/stats`

Requires authentication.

Returns statistics belonging to the authenticated user.

**Example response:**

```json
{
  "total_links": 10,
  "active_links": 8,
  "expired_links": 2,
  "total_hits": 150
}
```

The values are illustrative examples.

---

## ≡ƒùä∩╕Å Database Migrations

The project uses **Alembic** to manage database schema changes.

Application startup does not automatically create database tables. Schema changes are applied through versioned migrations.

### Apply Migrations

```bash
python -m alembic upgrade head
```

### Check Current Migration

```bash
python -m alembic current
```

### View Migration History

```bash
python -m alembic history
```

### Generate a New Migration

```bash
python -m alembic revision --autogenerate -m "describe schema change"
```

Review generated migration files before applying them.

### Migration Design

The initial migration supports:

- Fresh database creation.
- Migration from the project's previous SQLite schema.
- User ownership foreign-key constraints.
- Database indexes.
- Validation of orphaned short-link records before migration.

Migrations are applied to the database configured through `DATABASE_URL`, allowing the application to use either SQLite or PostgreSQL.

**Important:** Review migration downgrade operations carefully. The initial migration's downgrade removes the application tables and their data. Back up important databases before performing destructive schema operations.

---

## ≡ƒöÆ Security

### Password Security

- Passwords are hashed using Argon2.
- Plaintext passwords are never stored.
- Generic login errors reduce account enumeration.
- Dummy password verification is used for unknown email addresses.

### JWT Authentication

- JWT tokens use HS256 signing.
- Signing secrets must contain at least 32 characters.
- Tokens include subject and expiration claims.
- Protected requests validate token expiration and associated user existence.

### URL Validation

- Only HTTP and HTTPS URLs are accepted.
- Embedded credentials are rejected.
- Local hostnames and non-public IP address literals are rejected.
- The application redirects visitors rather than fetching destination URLs.

**Known limitation:** Domain names are not resolved through DNS to detect whether they point to private IP addresses.

### Distributed Rate Limiting

- Redis-backed distributed rate limiting.
- Atomic sliding-window request tracking using Lua scripts.
- Shared rate-limit state across application instances.
- Redis server time for consistent request-window calculations.
- Automatic expiration of inactive rate-limit keys.
- HTTP `429 Too Many Requests` responses.
- `Retry-After` response headers.
- Fail-closed behavior returning HTTP `503 Service Unavailable` when Redis is unavailable.

### Production Considerations

Before production deployment:

- Configure HTTPS.
- Use a strong JWT secret stored in a secure secret manager.
- Select and configure an appropriate production database, such as PostgreSQL.
- Configure a reliable shared Redis service with appropriate security and TLS settings.
- Configure trusted reverse proxies correctly.
- Establish automated backups and recovery procedures.
- Add production monitoring, logging, and alerting.
- Review abuse-prevention and account-registration policies.

---

## ≡ƒº¬ Testing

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

Run Redis client tests:

```bash
python -m pytest tests/test_redis_client.py -v
```

### PostgreSQL Integration Tests

The PostgreSQL integration tests require a separate PostgreSQL test database.

Set `POSTGRES_TEST_DATABASE_URL` to the connection string for the local `url_shortener_test` database, then run:

```powershell
python -m pytest tests/test_postgres_integration.py -v
```

The integration tests cover:

- PostgreSQL custom-code conflict handling.
- Unrelated database integrity errors.
- Redirect hit-count updates.
- Concurrent hit-count operations.
- Generated short-code collision retries.
- Expiration and timezone handling.

The PostgreSQL integration fixture is restricted to the designated local test database. It recreates its test tables, so never point it at a production or personal data database.

### Test Coverage Areas

- User registration and login.
- Password hashing and authentication.
- JWT validation and expiration.
- Protected endpoint access.
- Link creation and ownership.
- Redirect behavior and expiration.
- Redis client configuration and connection handling.
- Atomic sliding-window rate limiting.
- Shared rate-limit state across independent Redis clients.
- Concurrent rate-limit requests.
- Rate-limit window expiration.
- Redis unavailability and fail-closed behavior.
- Database operations.
- Concurrent operations.
- API response contracts.
- PostgreSQL integration and database-specific behavior.

### Continuous Integration

GitHub Actions runs the automated test suite with PostgreSQL and Redis services.

The merged Redis implementation was verified with:

- **98 tests passed**
- **0 failures**
- **0 skipped tests**
- PostgreSQL integration tests executed successfully.
- Redis outage and recovery manually verified.

---

## ≡ƒÜº Development Roadmap

The project is developed incrementally with a focus on backend engineering quality.

| Milestone | Status |
|---|---|
| FastAPI application foundation | Completed |
| URL creation and redirection | Completed |
| User registration and authentication | Completed |
| JWT authorization and link ownership | Completed |
| Configurable rate limiting | Completed |
| Redis-based distributed rate limiting | Completed |
| Automated test suite | Completed |
| GitHub Actions CI with PostgreSQL and Redis services | Completed |
| Alembic database migrations | Completed |
| SQLite database support | Completed |
| PostgreSQL database support | Completed |
| PostgreSQL integration tests | Completed |
| Production deployment | Planned |
| Monitoring and operational improvements | Planned |

**Project status:** Actively under development. Production deployment and operational readiness work remain outstanding.

---

## ≡ƒñ¥ Contributing

Contributions, suggestions, and improvements are welcome.

1. Fork the repository.
2. Create a feature branch.
3. Implement your changes.
4. Add or update tests.
5. Run the test suite.
6. Submit a pull request with a clear description.

Please keep changes focused and include tests for new functionality.

---

## ≡ƒôä License

See the [LICENSE](./LICENSE) file for license information.

---

## ≡ƒæ¿ΓÇì≡ƒÆ╗ Author

**Mahera Keshan**

- GitHub: [@MaheraKeshan](https://github.com/MaheraKeshan)
- Repository: [url-shortener-service](https://github.com/MaheraKeshan/url-shortener-service)

If you find this project useful, consider giving the repository a Γ¡É.
