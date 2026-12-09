# Project Review

Date: 2026-12-09

## Executive Summary

The backend compiles, the SQLAlchemy metadata matches the Alembic migration graph, and direct smoke tests succeeded for `/`, `/test-db`, unauthenticated `/api/v1/auth/me`, and invalid-login handling.

The project is not currently production-ready. The most serious issue is that password hashing is deliberately disabled, so new and existing passwords are stored and compared as plaintext. The refresh-token implementation is also incomplete: tokens are generated and stored by a service, but authentication does not issue or validate them and no refresh/logout endpoints exist. Setup and test coverage are also incomplete.

No source files were changed during this review.

## Findings

| Severity | Area | Finding |
|---|---|---|
| Critical | Authentication/password storage | Password hashing is disabled by `HASH_PASSWORD = False` in [password.py](/home/upendra/Projects/Bla%20Bike/backend/app/utils/password.py:4). `hash_password()` and `verify_password()` therefore store and compare plaintext passwords at [password.py](/home/upendra/Projects/Bla%20Bike/backend/app/utils/password.py:7) and [password.py](/home/upendra/Projects/Bla%20Bike/backend/app/utils/password.py:14). This exposes passwords in the database and should be treated as a security incident until existing data is migrated and reset where necessary. |
| High | Refresh-token authentication | The refresh-token model, migration, service, and JWT helpers exist, but the login API returns only an access token and never calls the refresh-token service. There are no refresh or logout/revoke endpoints. [auth.py](/home/upendra/Projects/Bla%20Bike/backend/app/api/v1/endpoints/auth.py:194) only returns `access_token` plus user metadata. [refresh_token_service.py](/home/upendra/Projects/Bla%20Bike/backend/app/services/refresh_token_service.py:13) is not integrated anywhere. |
| High | Setup documentation | [.env.example](/home/upendra/Projects/Bla%20Bike/backend/.env.example) is empty, even though [config.py](/home/upendra/Projects/Bla%20Bike/backend/app/core/config.py:7) requires database, JWT, and SMTP settings. A clean setup cannot discover the required environment variables. The application [README.md](/home/upendra/Projects/Bla%20Bike/backend/README.md) is also empty. |
| Medium | Automated testing | There are no test files and no configured test suite. `unittest discover` found zero tests. Starlette's test client also cannot start because `httpx2` is missing, so even adding standard TestClient-based tests would require another dependency/test setup change. |
| Medium | JWT implementation consistency | JWT behavior is implemented twice, with [core/security.py](/home/upendra/Projects/Bla%20Bike/backend/app/core/security.py:1) using PyJWT and [utils/security.py](/home/upendra/Projects/Bla%20Bike/backend/app/utils/security.py:1) using python-jose. The API currently mixes these helpers: access-token creation comes from `utils.security`, while access-token validation comes from `core.security`. The implementations are currently interoperable, but maintaining two libraries and token formats creates avoidable drift and makes refresh-token integration risky. |
| Medium | Refresh-token persistence semantics | [refresh_token_service.py](/home/upendra/Projects/Bla%20Bike/backend/app/services/refresh_token_service.py:21) flushes the refresh-token row but does not commit it. It is safe only if every future caller explicitly commits; otherwise the row may not be persisted. The service also does not check expiry or revoked state when retrieving a record. |
| Low | API surface and operational coverage | The API exposes only authentication and database-check routes. Profile, vehicle, document, ride, booking, payment, and admin features described in [Plan.md](/home/upendra/Projects/Bla%20Bike/backend/Plan.md) are not implemented. These are feature gaps rather than confirmed runtime breakages. |
| Low | Startup/database configuration | [alembic.ini](/home/upendra/Projects/Bla%20Bike/backend/alembic.ini:89) contains a placeholder database URL, although migrations correctly use `settings.DATABASE_URL` through [alembic/env.py](/home/upendra/Projects/Bla%20Bike/backend/alembic/env.py:22). This placeholder could confuse operators or break tools that read `alembic.ini` without invoking `env.py`. |

## Validation Performed

- Confirmed all application and migration Python files compile with `compileall`.
- Confirmed the Alembic migration graph has one head: `3c5ae76d2c8d`.
- Ran `alembic check`; it reported no model/migration drift.
- Confirmed package consistency with `pip check`; no broken Python requirements were found.
- Imported the FastAPI app and generated the OpenAPI route map successfully.
- Confirmed database connectivity; a direct `SELECT 1` returned `1`.
- Started Uvicorn and smoke-tested:
  - `GET /` returned `200`.
  - `GET /test-db` returned `200`.
  - `GET /api/v1/auth/me` without credentials returned `401`.
  - `POST /api/v1/auth/login` with invalid credentials returned `401`.
- Confirmed that no test files are present.

## File Coverage

Reviewed project source, configuration, requirements, migrations, and planning/documentation files. The Python virtual environment and generated cache files were excluded from source review.
