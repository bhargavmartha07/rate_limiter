# Rate Limiter Microservice

A production-grade API rate limiting microservice built with FastAPI, PostgreSQL, and Redis. Implements the **Token Bucket** algorithm via an atomic Lua script for thread-safe, high-throughput rate enforcement.

## Features

- **Token Bucket Algorithm** — Atomic rate limiting via a custom Redis Lua script with time-based token refill
- **Client Management** — Register API clients with per-client rate limits (max requests + window)
- **API Key Security** — bcrypt-hashed API keys with SHA-256 uniqueness enforcement
- **Redis Caching** — Cache-aside pattern for client configurations with configurable TTL
- **Graceful Degradation** — Falls back to defaults when a client is not found (no hard failures)
- **Docker Ready** — Multi-stage Dockerfile, docker-compose with health checks, seed data on init
- **CI/CD** — GitHub Actions pipeline: service containers → tests → build → push to GHCR
- **Consistent Error Handling** — Pydantic validation errors mapped to 400 responses

## Architecture

```
┌─────────────┐     ┌───────────────────┐     ┌─────────────┐
│   Client    │────▶│  FastAPI Server   │────▶│  PostgreSQL  │
│  (HTTP)     │     │  (uvicorn)        │     │  (Primary)   │
└─────────────┘     │                   │     └─────────────┘
                    │  ┌─────────────┐  │            │
                    │  │ TokenBucket │  │     ┌──────┴──────┐
                    │  │ Lua Script  │──│────▶│    Redis    │
                    │  └─────────────┘  │     │  (Volatile) │
                    └───────────────────┘     └─────────────┘
```

**Request flow:**

1. Client sends a request with `clientId` and `path`
2. Service checks Redis cache for client config (TTL-backed)
3. On cache miss, fetches from PostgreSQL; falls back to app defaults
4. Token Bucket Lua script evaluates the rate limit atomically
5. Returns `200` (allowed) or `429` (rate limited)

## Tech Stack

| Layer       | Technology                        |
|-------------|-----------------------------------|
| API         | Python 3.12, FastAPI, Uvicorn     |
| Database    | PostgreSQL 16 (SQLAlchemy ORM)    |
| Cache       | Redis 7 (atomic Lua scripting)    |
| Auth        | bcrypt, SHA-256                   |
| Validation  | Pydantic v2                       |
| Container   | Docker (multi-stage build)        |
| CI/CD       | GitHub Actions, GitHub Container Registry |

## Prerequisites

- Docker & Docker Compose

## Getting Started

### 1. Clone the repository

```bash
git clone <repo-url>
cd rate-limiter
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` as needed (defaults work for local Docker development).

### 3. Start the services

```bash
docker compose up -d
```

This starts three containers:

- `app` — FastAPI server on `http://localhost:8000`
- `postgres` — PostgreSQL 16 with 3 pre-seeded test clients
- `redis` — Redis 7

### 4. Verify it's running

```bash
curl http://localhost:8000/health
# {"status":"ok"}
```

## Configuration

All configuration is managed via environment variables (see `.env.example`).

### Key variables

| Variable                              | Default                                              | Description                          |
|---------------------------------------|------------------------------------------------------|--------------------------------------|
| `APP_NAME`                            | `Rate Limiter Microservice`                          | Application name                     |
| `DATABASE_URL`                        | `postgresql+psycopg2://postgres:postgres@postgres:5432/ratelimiter` | PostgreSQL connection string |
| `REDIS_URL`                           | `redis://redis:6379/0`                               | Redis connection string              |
| `DEFAULT_RATE_LIMIT_MAX_REQUESTS`     | `100`                                                | Default max requests (unknown clients) |
| `DEFAULT_RATE_LIMIT_WINDOW_SECONDS`   | `60`                                                 | Default window in seconds            |
| `CLIENT_CONFIG_CACHE_TTL`             | `300`                                                | Redis cache TTL for client configs   |
| `BUCKET_STATE_TTL`                    | `3600`                                               | Redis TTL for token bucket state     |
| `BCRYPT_ROUNDS`                       | `12`                                                 | bcrypt cost factor                   |
| `API_PREFIX`                          | `/api/v1`                                            | Global API prefix                    |

## API Reference

All endpoints are prefixed with `/api/v1`.

### `POST /api/v1/clients`

Register a new API client.

**Request body:**

```json
{
  "clientId": "my-app",
  "apiKey": "sk-abc123",
  "maxRequests": 100,
  "windowSeconds": 60
}
```

**Responses:**

| Status | Description          |
|--------|----------------------|
| `201`  | Client registered    |
| `400`  | Validation error     |
| `409`  | Duplicate client/API key |

### `POST /api/v1/ratelimit/check`

Check if a request is within the rate limit.

**Request body:**

```json
{
  "clientId": "my-app",
  "path": "/api/v1/resource"
}
```

**Responses:**

| Status | Description     |
|--------|-----------------|
| `200`  | Request allowed |
| `429`  | Rate limited    |

**200 (Allowed):**

```json
{
  "allowed": true,
  "remainingRequests": 42,
  "resetTime": "2026-06-26T12:00:00+00:00"
}
```

**429 (Denied):**

```json
{
  "allowed": false,
  "retryAfter": 30,
  "resetTime": "2026-06-26T12:00:30+00:00"
}
```

### `GET /health`

Health check endpoint.

**Response:** `200 OK`

```json
{ "status": "ok" }
```

## Seeded Test Clients

The database is pre-loaded with 3 test clients on first startup:

| Client ID       | API Key              | Max Requests | Window |
|-----------------|----------------------|--------------|--------|
| `client-free`   | `free-key`           | 5            | 60s    |
| `client-pro`    | `pro-key`            | 50           | 60s    |
| `client-enterprise` | `enterprise-key` | 1000         | 60s    |

> Quick test: `curl -X POST http://localhost:8000/api/v1/ratelimit/check -H "Content-Type: application/json" -d '{"clientId": "client-free", "path": "/api/test"}'`

## Docker

### Build

```bash
docker compose build --no-cache app
```

### Run

```bash
docker compose up -d
```

### Stop & clean

```bash
docker compose down          # stop containers
docker compose down -v       # stop + remove volumes (resets database)
```

### Multi-stage build

The `Dockerfile` uses a two-stage build:

1. **`builder`** — Installs Python dependencies into a virtual environment
2. **`runtime`** — Slim `python:3.12-slim` base, copies the venv and application code

This keeps the final image small (~300 MB).

## Testing

### Unit tests

```bash
python -m pytest tests/unit -v
```

### Integration tests

Requires running PostgreSQL and Redis.

```bash
python -m pytest tests/integration -v
```

### All tests

```bash
python -m pytest tests/ -v --cov=services --cov=repositories --cov=api --cov=config
```

The test suite covers:

- Rate limit allowance and denial
- Token refill over time
- Client registration (success, duplicate, validation)
- Graceful fallback for unknown clients
- Redis Lua script atomicity
- Cache-aside (Redis → DB → defaults)

## CI/CD

The `.github/workflows/ci.yml` pipeline runs on push/PR to `main`:

1. Spins up **PostgreSQL** and **Redis** as GitHub Actions service containers
2. Installs Python dependencies
3. Runs **unit tests** and **integration tests**
4. Builds the **Docker image**
5. Pushes to **GitHub Container Registry** (on `main` branch only)

## Project Structure

```
├── api/                    # FastAPI route handlers
│   ├── clients.py          # POST /clients
│   └── ratelimit.py        # POST /ratelimit/check
├── config/                 # Application configuration
│   ├── database.py         # SQLAlchemy engine & session
│   ├── redis.py            # Redis client
│   └── settings.py         # Pydantic settings from env
├── models/                 # SQLAlchemy ORM models
│   └── client.py           # Client model
├── repositories/           # Data access layer
│   ├── cache_repository.py # Redis cache operations
│   └── client_repository.py# PostgreSQL CRUD operations
├── schemas/                # Pydantic request/response models
│   ├── client_schema.py
│   └── ratelimit_schema.py
├── scripts/                # Database scripts
│   └── seed.sql            # Initial schema + test data
├── services/               # Business logic
│   ├── client_service.py   # Client registration with bcrypt
│   ├── rate_limit_service.py # Rate limit orchestration
│   └── redis_lua_service.py# Token bucket Lua script
├── tests/                  # Test suite
│   ├── integration/        # Integration tests (DB + Redis)
│   └── unit/               # Unit tests (mocked)
├── .github/workflows/      # CI/CD pipeline
│   └── ci.yml
├── docker-compose.yml      # Local development orchestration
├── Dockerfile              # Multi-stage production build
├── main.py                 # FastAPI application entry point
└── requirements.txt        # Python dependencies
```

## How the Token Bucket Works

The rate limiter uses a **token bucket** algorithm implemented as an atomic Redis Lua script:

- Each `(clientId, path)` pair has a bucket with `maxRequests` tokens that refill over `windowSeconds`
- Tokens refill continuously at a rate of `maxRequests / windowSeconds` per second
- If a token is available, the request is allowed and a token is consumed
- If no tokens remain, the request is denied with a `retryAfter` duration
- The Lua script is atomic — no race conditions under concurrent access
- Bucket state expires after `2 × windowSeconds` of inactivity
