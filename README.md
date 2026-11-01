# Transport Collection and Authentication System

A REST API for managing transport drivers, daily vehicle collections, operating expenses, user authentication, reports, email notifications, and Razorpay payment-order creation.

## Features

### Authentication and authorization
- User registration and login
- Argon2 password hashing through `pwdlib`
- JWT access tokens
- Opaque refresh tokens stored as SHA-256 hashes
- Refresh-token rotation and revocation
- Current-user and token-information endpoints
- Role-based access control with `admin` and `driver` roles

### Driver management
- Create, read, update, patch, and delete drivers
- Retrieve a driver with associated collection records
- Pagination
- Unique phone and license-number constraints
- Admin email notification after driver creation
- Driver deletion through a PostgreSQL stored procedure

### Transport collections
- Record morning and evening trips and collections
- Record fuel and other expenses
- Calculate total trips, total collection, total expenses, and net collection
- Create, read, update, and delete collection records
- Filter by driver and collection-date range
- Paginated collection listing

### Reports
Driver report aggregates include:
- Number of collection records
- Total trips
- Total collection
- Total expenses
- Net collection
- Highest collection
- Optional date-range filtering

### Payments
- Razorpay order creation in INR

> Payment verification, webhook processing, and persistent payment-status tracking are not implemented in the current code and should be added before accepting real payments.

## Technology stack

- Python
- FastAPI
- Pydantic v2
- SQLAlchemy 2.x asynchronous ORM
- PostgreSQL and asyncpg
- Alembic
- PyJWT
- pwdlib with Argon2
- python-dotenv
- SMTP
- Razorpay Python SDK
- Pytest, pytest-asyncio, HTTPX, aiosqlite

## Architecture

The application uses a layered structure:

```text
HTTP request
    |
    v
FastAPI router
    |
    v
Dependency providers
    |
    v
Service layer (business rules)
    |
    v
Repository interface
    |
    v
Repository implementation
    |
    v
SQLAlchemy AsyncSession
    |
    v
PostgreSQL
```

- **Routers** define HTTP endpoints and response models.
- **Dependencies** provide authenticated users, database sessions, and services.
- **Services** implement business logic and transaction boundaries.
- **Repository interfaces** define persistence contracts.
- **Repository implementations** execute SQLAlchemy queries.
- **Models** describe database tables and relationships.
- **Schemas** validate input and serialize output.
- **Core** contains configuration, security, and logging.
- **Middleware** provides request observability.

## Project structure

```text
Transport_Collection_Authentication/
├── alembic/
│   ├── versions/
│   └── env.py
├── app/
│   ├── api/
│   │   ├── dependencies/
│   │   └── routers/
│   ├── core/
│   ├── database/
│   ├── exceptions/
│   ├── middleware/
│   ├── models/
│   ├── repositories/
│   │   ├── interfaces/
│   │   └── implementations/
│   ├── schemas/
│   ├── scripts/
│   └── services/
├── tests/
│   ├── api/
│   ├── integration/
│   └── unit/
├── .env.example
├── alembic.ini
├── main.py
├── query.sql
├── requirements.txt
└── README.md
```

## Requirements

- Python 3.10 or newer (use a version compatible with the pinned dependency set)
- PostgreSQL
- A Razorpay account only if using payment-order functionality
- SMTP credentials only if using email notifications

## Setup

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd Transport_Collection_Authentication
```

### 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS/Linux:

```bash
python -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Check that the Razorpay SDK is installed. If it is not listed in your dependency file, add it:

```bash
pip install razorpay
```

### 4. Configure environment variables

Copy `.env.example` to `.env` and replace every placeholder with your own local values.

```bash
# Windows PowerShell
Copy-Item .env.example .env

# macOS/Linux
cp .env.example .env
```

Required configuration includes:

| Variable | Purpose |
|---|---|
| `DB_HOST` | PostgreSQL host |
| `DB_PORT` | PostgreSQL port |
| `DB_NAME` | Database name |
| `DB_USER` | Database username |
| `DB_PASSWORD` | Database password |
| `JWT_SECRET_KEY` | Secret used to sign JWTs |
| `JWT_ALGORITHM` | JWT signing algorithm |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access-token lifetime |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh-token lifetime |
| `LOG_LEVEL` | Logging level |
| `LOG_DIR` | Log directory |
| `EMAIL_SENDER` | SMTP sender account |
| `EMAIL_PASSWORD` | SMTP app password |
| `ADMIN_EMAIL` | Notification recipient |
| `RAZORPAY_KEY_ID` | Razorpay key ID |
| `RAZORPAY_KEY_SECRET` | Razorpay key secret |

Generate a strong JWT secret:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Never commit `.env` or real credentials. If a credential has been exposed, rotate it.

### 5. Create the PostgreSQL database

Create the database configured by `DB_NAME` in PostgreSQL. Ensure the configured database user has the required privileges.

### 6. Apply migrations

```bash
alembic upgrade head
```

The driver-deletion operation calls a PostgreSQL stored procedure named `delete_driver`. Confirm that the procedure is created in the target database. Review `query.sql` and the migration scripts before applying database-specific SQL.

### 7. Start the API

```bash
uvicorn main:app --reload
```

The development server normally runs at `http://127.0.0.1:8000`.

Interactive API documentation:
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

## API endpoints

The following routes are defined in the current router code. Authentication and role requirements should be checked against the endpoint decorators.

### Authentication — `/api/auth`

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/register` | Register a user |
| POST | `/login` | Authenticate and issue tokens |
| POST | `/refresh` | Rotate refresh token and issue a new pair |
| POST | `/logout` | Revoke refresh token |
| GET | `/me` | Get current user |
| GET | `/token-info` | Get authenticated token information |

Login uses FastAPI's OAuth2 password form (`username` and `password` form fields).

### Drivers — `/api/drivers`

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/` | Create driver |
| GET | `/` | List drivers |
| GET | `/{driver_id}` | Get driver |
| GET | `/{driver_id}/collections` | Get driver with collections |
| PUT | `/{driver_id}` | Replace driver fields |
| PATCH | `/{driver_id}` | Partially update driver |
| DELETE | `/{driver_id}` | Delete driver |

### Collections — `/api/collections`

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/` | Create collection |
| GET | `/` | List collections |
| GET | `/{collection_id}` | Get collection |
| PATCH | `/{collection_id}` | Update collection |
| DELETE | `/{collection_id}` | Delete collection |

Collection listing supports `page`, `limit`, `driver_id`, `start_date`, and `end_date`.

Example:

```text
GET /api/collections/?page=1&limit=10&driver_id=1&start_date=2025-01-01&end_date=2025-01-31
```

### Reports — `/api/reports`

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/drivers` | Aggregated driver collection report |

Optional query parameters: `start_date` and `end_date`.

### Payments — `/api/payments`

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/create-order` | Create Razorpay order |

The current payment endpoint accepts an amount and returns the Razorpay order ID, amount, and currency. Add input validation, authentication, payment verification, and webhook handling before production use.

### General

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | API welcome response |
| GET | Health route | See `/docs` for the registered health endpoint |

## Collection calculation rules

The service calculates:

```text
total_trips      = morning_trips + evening_trips
total_collection = morning_collection + evening_collection
total_expense    = fuel_expense + other_expense
net_collection   = total_collection - total_expense
```

Amounts use decimal values and are stored in SQL `NUMERIC(10, 2)` columns.

## Testing

Run the test suite from the project root:

```bash
pytest -v
```

Run a specific test group:

```bash
pytest tests/unit -v
pytest tests/integration -v
pytest tests/api -v
```

The test configuration uses an in-memory SQLite database through `aiosqlite` and HTTPX's ASGI transport. PostgreSQL-specific stored procedures and SQL behavior still need separate PostgreSQL integration tests.

## Additional exception-handling improvements

The project currently defines `AuthenticationError`, `RegistrationConflict`, and `RepositoryError`. Consider adding the following domain exceptions:

| Exception | Suggested HTTP status | Use |
|---|---:|---|
| `ResourceNotFoundError` | 404 | Driver, collection, or user does not exist |
| `AuthorizationError` | 403 | User lacks permission |
| `InvalidTokenError` | 401 | Invalid access or refresh token |
| `TokenExpiredError` | 401 | Expired token |
| `TokenRevokedError` | 401 | Revoked refresh token |
| `DuplicateResourceError` | 409 | Duplicate phone, license, username, or email |
| `ValidationError` | 422 | Invalid business input |
| `InvalidDateRangeError` | 400 or 422 | Start date is after end date |
| `InvalidPaginationError` | 422 | Invalid page or page size |
| `BusinessRuleViolationError` | 422 | A domain rule is violated |
| `PaymentError` | 502 | Payment provider operation failed |
| `PaymentVerificationError` | 400 | Payment signature verification failed |
| `EmailDeliveryError` | 503 | Notification delivery failed |
| `DatabaseOperationError` | 500 | Unexpected persistence failure |
| `ConcurrencyConflictError` | 409 | Concurrent update or token rotation conflict |

Recommended implementation approach:
1. Define domain exceptions in `app/exceptions/`.
2. Register centralized FastAPI exception handlers during application creation.
3. Convert database/provider exceptions into safe domain exceptions at service or integration boundaries.
4. Return consistent JSON error responses.
5. Log technical details internally, but never expose passwords, tokens, SQL, credentials, or provider secrets to API clients.
6. Preserve exception chaining with `raise ... from exc`.
7. Roll back failed transactions before returning an error.

Example error response format:

```json
{
  "error": "resource_not_found",
  "message": "Driver not found",
  "status_code": 404
}
```

## Important review notes and known limitations

These are follow-up items identified during source inspection, not claims that they are already fixed:

- Restrict driver users to their own driver and collection records. The current role checks do not consistently enforce record ownership.
- Review collection deletion permissions; the current route allows the `driver` role only.
- Protect payment order creation and validate positive integer amounts.
- Verify Razorpay payment signatures and implement webhooks before treating an order as paid.
- Add transaction/concurrency protection to refresh-token rotation.
- Add a database uniqueness constraint for usernames if usernames must be unique; the current user model visibly defines email uniqueness but not username uniqueness.
- Normalize usernames and emails consistently before storing them, not only during lookup.
- Add tests for expired, revoked, malformed, and rotated refresh tokens.
- Add tests for invalid date ranges, pagination boundaries, duplicate drivers, and database failures.
- Review the stored procedure and cascade behavior together to avoid accidental data loss.
- Add rate limiting to login and registration endpoints.
- Add CORS policy, trusted-host configuration, HTTPS deployment, and secure secret management as appropriate for the deployment environment.
- Consider moving email delivery to a durable background worker if notifications must not be lost.

'