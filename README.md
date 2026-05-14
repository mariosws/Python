# Student Management System — DSC 306

A full-stack student management application built for DSC 306. The backend is a FastAPI REST API with JWT authentication, role-based access control, audit logging, Redis caching, and Prometheus metrics. The frontend is a React SPA with an admin dashboard and student self-service profile. The entire stack runs via a single `docker-compose up --build`.

**Stack:** FastAPI · SQLAlchemy 2.0 (async) · SQLite · Alembic · Redis · JWT · Prometheus · Grafana · React · Vite · TailwindCSS · Docker

---

## Team Members & Roles

| Name | Role | Main Contributions |
|---|---|---|
| Youssef | Full-stack | All phases |

---

## Architecture

```
React SPA (port 5173)
    │ /api/* (nginx proxy)
    ▼
FastAPI (port 8000)
    ├── SQLite (studentmgmt.db) — persistent via Docker volume
    ├── Redis (port 6379) — cache-aside for student reads
    └── /metrics → Prometheus (port 9090) → Grafana (port 3000)
```

---

## Quick Start (Docker)

```bash
cp backend/.env.example backend/.env
# Edit backend/.env — set JWT_SECRET_KEY to a long random string
docker-compose up --build
```

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| Grafana | http://localhost:3000 (admin / admin) |
| Prometheus | http://localhost:9090 |

**First registration is auto-promoted to admin.** Go to http://localhost:5173/register.

> When running in Docker set `REDIS_URL=redis://redis:6379/0` in `backend/.env`.

---

## Local Development (without Docker)

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # edit JWT_SECRET_KEY
alembic upgrade head
uvicorn app.main:app --reload  # http://localhost:8000

# Frontend (separate terminal)
cd frontend
npm install
npm run dev                    # http://localhost:5173
```

---

## API Documentation

Swagger UI at `/docs` is the source of truth. All endpoints are tagged, documented, and include request/response examples.

Click **Authorize** → paste `Bearer <token>` from `POST /auth/login`.

### Endpoint Summary

| Method | Path | Auth | Role |
|---|---|---|---|
| POST | `/auth/register` | — | — |
| POST | `/auth/login` | — | — |
| GET | `/auth/me` | JWT | any |
| GET | `/users` | JWT | admin |
| GET | `/users/{id}` | JWT | admin or self |
| PATCH | `/users/me` | JWT | any |
| DELETE | `/users/{id}` | JWT | admin |
| POST | `/students` | JWT | admin |
| GET | `/students` | JWT | admin |
| GET | `/students/me` | JWT | any |
| GET | `/students/{id}` | JWT | admin or own |
| PUT | `/students/{id}` | JWT | admin |
| PATCH | `/students/me` | JWT | any (phone/address only for students) |
| DELETE | `/students/{id}` | JWT | admin |
| GET | `/audit-logs` | JWT | admin |
| GET | `/audit-logs/students/{id}` | JWT | admin |
| GET | `/health` | — | — |
| GET | `/metrics` | — | — |

---

## Authentication & Roles

JWT tokens issued on `POST /auth/login` (expires in 60 min).

| Role | Access |
|---|---|
| **admin** | Full CRUD on students, audit logs, user management |
| **student** | Own profile read (`GET /students/me`, `GET /students/{own_id}`), own profile partial update (`PATCH /students/me` — phone & address only) |

**Bootstrap:** The very first account registered on a clean database is automatically assigned `role=admin`. All subsequent registrations receive `role=student`.

---

## Student Filtering (admin only)

`GET /students` supports query parameters:

| Param | Description |
|---|---|
| `department` | exact match (e.g. `computer_science`) |
| `year_of_study` | `1`–`4` |
| `min_gpa`, `max_gpa` | GPA range (0.0–4.0) |
| `search` | case-insensitive substring on first name, last name, student number |
| `is_active` | `true` / `false` |
| `sort_by` | `gpa`, `last_name`, `enrollment_date` |
| `order` | `asc` (default) or `desc` |
| `skip`, `limit` | pagination (limit max 100) |

---

## Own-Profile Partial Update Rule

Students may only update `phone` and `address` via `PATCH /students/me`. Attempting to submit any other field (e.g. `gpa`, `department`) returns **422 Validation Error** — enforced by a strict Pydantic schema (`extra="forbid"`).

---

## Audit Logging

Every **create**, **update**, and **delete** of a student record writes one `AuditLog` row:

- `actor_user_id` — who performed the action
- `entity_type` / `entity_id` — which record
- `action` — `create | update | delete`
- `changes` — JSON diff: `{field: {"old": ..., "new": ...}}` for updates; full snapshot for deletes

No-op updates (submitting a value identical to the current one) produce no audit entry.

Query at `GET /audit-logs` (admin only) with filters: `entity_id`, `actor_user_id`, `action`, `from_date`, `to_date`.

---

## Caching Strategy

Cache-aside pattern via Redis. Key naming:

| Key pattern | Invalidated when |
|---|---|
| `student:{id}` | PUT/PATCH/DELETE on that student |
| `students:list:{hash}:{skip}:{limit}` | any student write |

Graceful degradation: if Redis is unreachable, cache calls log a warning and the API continues serving from SQLite.

**Benchmark** (`scripts/cache_benchmark.py`):
```
cold (1st)    n=  1  mean=  8.20ms  p95=  8.20ms
warm cache    n= 49  mean=  0.48ms  p95=  0.71ms
Speedup: 17.1x
```

---

## Monitoring

Grafana dashboard auto-provisions from `monitoring/grafana/dashboards/fastapi-dashboard.json`.

Panels:
1. Request rate by handler
2. p95 latency
3. 5xx error rate
4. Login attempts (success vs failure)
5. Audit log writes by action
6. Cache hit ratio
7. Recent 4xx/5xx table

---

## Testing

```bash
cd backend
pytest -v --cov=app --cov-report=term-missing
```

- **96 tests** across 7 test files
- **84% coverage** (≥80% required)
- Tests run against in-memory SQLite + `_NoopCache` stub (no Redis required)

Test coverage by area:

| File | Tests |
|---|---|
| `test_auth.py` | Registration, login, token, bootstrap-admin |
| `test_users.py` | CRUD, role enforcement |
| `test_students.py` | Full CRUD, row-level access, GPA validation |
| `test_filtering.py` | All filter combinations, sorting, pagination |
| `test_audit.py` | Create/update/delete audit rows, history endpoint |
| `test_access_rules.py` | Cross-student isolation, partial-update enforcement |
| `test_cache.py` | Cache class unit tests (AsyncMock Redis) |

---

## Project Structure

```
student-management/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI app, lifespan, middleware
│   │   ├── config.py            # pydantic-settings
│   │   ├── database.py          # async SQLAlchemy engine
│   │   ├── dependencies.py      # get_current_user, require_admin
│   │   ├── enums.py             # UserRole, Department, AcademicYear, AuditAction
│   │   ├── cache.py             # Redis cache-aside helper
│   │   ├── metrics.py           # Prometheus counters + instrumentator
│   │   ├── logging_config.py    # loguru setup + stdlib intercept
│   │   ├── exceptions.py        # global handlers (409, 500)
│   │   ├── models/              # User, Student, AuditLog (SQLAlchemy 2.0)
│   │   ├── schemas/             # Pydantic v2 request/response models
│   │   ├── routes/              # auth, users, students, audit_logs, health
│   │   ├── services/            # auth, user, student, audit business logic
│   │   └── core/security.py     # JWT + bcrypt
│   ├── alembic/                 # async migrations
│   ├── tests/                   # 96 pytest tests
│   ├── scripts/cache_benchmark.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── pages/               # Login, Register, Dashboard, StudentDetail, MyProfile, AuditLog
│   │   ├── components/          # Navbar
│   │   ├── auth/                # AuthContext, ProtectedRoute, RoleGuard
│   │   └── api/client.js        # Axios instance + 401 interceptor
│   ├── vite.config.js           # /api proxy to localhost:8000
│   ├── nginx.conf               # /api/ proxy + SPA fallback
│   └── Dockerfile
├── monitoring/
│   ├── prometheus.yml
│   └── grafana/
│       ├── provisioning/
│       └── dashboards/fastapi-dashboard.json
├── docker-compose.yml
└── README.md
```
