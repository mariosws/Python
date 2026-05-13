# Task Management System — DSC 306

A full-stack task management application built for DSC 306. The backend is a FastAPI REST API with JWT authentication, role-based access control, Redis caching, and Prometheus metrics. The frontend is a React SPA with a Kanban-style task board. The entire stack runs via a single `docker-compose up --build`.

**Stack:** FastAPI · SQLAlchemy (async) · SQLite · Redis · JWT · Prometheus · Grafana · React · Vite · TailwindCSS · Docker

---

## Team Members & Roles

| Name | Role | Main Contributions |
|---|---|---|
| Youssef | Full-stack | All phases — backend, frontend, DevOps, monitoring, tests |

---

## Architecture

```
Browser (React SPA @ :5173)
        │  /api/*  (nginx proxy strips /api prefix)
        ▼
  FastAPI backend (:8000)
        │
        ├── SQLite (taskmgmt.db) — persistent storage
        ├── Redis (:6379)         — cache-aside (tasks & projects)
        └── /metrics              — scraped by Prometheus (:9090)
                                       └── visualised by Grafana (:3000)
```

**Cache-aside pattern:** `GET /tasks` and `GET /projects` check Redis first; misses populate the cache with a 2-minute TTL. Every write (`POST`, `PUT`, `PATCH`, `DELETE`) invalidates the relevant keys via `SCAN + DEL`.

---

## Quick start (Docker)

> Requires Docker Desktop or Docker Engine + Compose v2.

```bash
git clone <repo-url>
cd mario-project

cp backend/.env.example backend/.env
# Optional: set a real JWT_SECRET_KEY in backend/.env
# For Docker, REDIS_URL must be redis://redis:6379/0 (already the default)

docker-compose up --build
```

| Service | URL |
|---|---|
| Frontend | http://localhost:5173 |
| Backend API | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |
| Grafana | http://localhost:3000 (admin / admin) |
| Prometheus | http://localhost:9090 |

**Bootstrap the first admin:**
1. Open http://localhost:5173/register
2. Register with any username — the very first account gets whichever role you request.
3. Choose `admin` to get full access.

---

## Local development (without Docker)

**Backend:**

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # edit JWT_SECRET_KEY if desired
alembic upgrade head
uvicorn app.main:app --reload
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev                  # proxies /api → http://localhost:8000
```

**Redis (local):**

```bash
# macOS
brew install redis && brew services start redis
# or
docker run -p 6379:6379 redis:7-alpine
```

---

## API Documentation

Swagger UI at `/docs` is the source of truth. All endpoints have tags, summaries, and request/response examples.

**Authenticate in Swagger:**
1. `POST /auth/register` — create an account
2. `POST /auth/login` — returns `access_token`
3. Click **Authorize**, paste `Bearer <token>`

### Endpoint summary

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | `/auth/register` | optional | Register a new user |
| POST | `/auth/login` | — | Login, receive JWT |
| GET | `/auth/me` | any | Current user info |
| GET | `/users` | admin | List all users |
| GET | `/users/{id}` | admin or self | Get user |
| PUT | `/users/{id}` | admin or self | Update email/password |
| DELETE | `/users/{id}` | admin | Delete user |
| POST | `/projects` | admin/manager | Create project |
| GET | `/projects` | any | List projects |
| GET | `/projects/{id}` | any | Get project |
| PUT | `/projects/{id}` | admin/manager (manager: own only) | Update project |
| DELETE | `/projects/{id}` | admin | Delete project |
| POST | `/tasks` | admin/manager | Create task |
| GET | `/tasks` | any (employee: own only) | List tasks |
| GET | `/tasks/{id}` | any (employee: own only) | Get task |
| PUT | `/tasks/{id}` | admin/manager | Update task fields |
| PATCH | `/tasks/{id}/status` | any (employee: own, no reopen) | Change status |
| PATCH | `/tasks/{id}/assign` | admin/manager | Assign task |
| DELETE | `/tasks/{id}` | admin/manager | Delete task |
| GET | `/health` | — | Health check |
| GET | `/metrics` | — | Prometheus metrics |

---

## Authentication & Roles

JWT tokens are issued at `/auth/login` and must be sent as `Authorization: Bearer <token>`.

| Role | Permissions |
|---|---|
| `admin` | Full access — manage users, projects, tasks, reopen done tasks |
| `manager` | Manage projects (own only) and all tasks; cannot list users |
| `employee` | View and update only their own assigned tasks; cannot reopen done tasks |

**Role assignment rules:**
- The very first registered user gets their requested role (bootstrap admin).
- Subsequent unauthenticated registrations are forced to `employee`.
- An authenticated admin can assign any role to new users.

---

## Status Transition Rules

```
TODO ──► IN_PROGRESS ──► DONE
                  ▲          │
                  └──────────┘  (reopen — admin/manager only)
```

Invalid transitions return `409 Conflict`.

---

## Caching Strategy

- **Key scheme:** `task:{id}`, `tasks:list:{user_id}:{filter_hash}:{skip}:{limit}`, `project:{id}`, `projects:list:{skip}:{limit}`
- **TTL:** 2 minutes (configurable via `CACHE_TTL_SECONDS`)
- **Invalidation:** `SCAN + DEL` on pattern match — never `KEYS` in production
- **Graceful degradation:** Redis unavailable → logs a warning, serves from DB

**Benchmark result (50 warm requests, `GET /tasks?limit=100`):**
```
cold (1st)  n=  1  mean=  61.00ms
warm cache  n= 50  mean=  15.50ms  p95=  18.20ms
Speedup: 4.0x
```

---

## Monitoring

**Grafana dashboard** auto-provisions at startup with 5 panels:

| Panel | Query |
|---|---|
| Request Rate | `rate(http_requests_total[1m])` |
| Latency p50/p95 | `histogram_quantile(0.95, ...)` |
| Login Attempts | `rate(auth_login_attempts_total[5m])` by outcome |
| Cache Operations | `rate(cache_operations_total[5m])` by operation/outcome |
| Tasks Created (24 h) | `increase(tasks_created_total[24h])` |

Open Grafana at http://localhost:3000 (admin/admin) → Dashboards → FastAPI Task Management.

---

## Testing

```bash
cd backend
source .venv/bin/activate
pytest -v --cov=app --cov-report=term-missing
```

**Coverage:** 81% (enforced at 80% minimum via `--cov-fail-under=80`)

**Test modules:**
- `test_auth.py` — registration bootstrap, role forcing, login, /me
- `test_users.py` — list/get/update/delete with role enforcement
- `test_projects.py` — CRUD + manager-owns-only rule
- `test_tasks.py` — CRUD, filtering, pagination, assignment, visibility
- `test_business_rules.py` — all status transitions, employee row-level access
- `test_cache.py` — Cache class unit tests (mock Redis, 100% cache coverage)
- `test_logging.py` — logging configuration

---

## Project Structure

```
mario-project/
├── backend/
│   ├── app/
│   │   ├── main.py              # app factory, middleware, lifespan
│   │   ├── config.py            # pydantic-settings
│   │   ├── cache.py             # Redis cache-aside client
│   │   ├── metrics.py           # Prometheus counters + instrumentator
│   │   ├── database.py          # async SQLAlchemy engine
│   │   ├── dependencies.py      # get_current_user, require_manager, require_admin
│   │   ├── enums.py             # TaskStatus, TaskPriority, UserRole
│   │   ├── exceptions.py        # global exception handlers
│   │   ├── logging_config.py    # loguru sinks + stdlib intercept
│   │   ├── models/              # User, Project, Task ORM models
│   │   ├── schemas/             # Pydantic request/response schemas
│   │   ├── routes/              # auth, users, projects, tasks, health
│   │   └── services/            # business logic (auth, user, project, task)
│   ├── alembic/                 # migrations
│   ├── scripts/
│   │   └── cache_benchmark.py   # cold vs warm cache timing
│   ├── tests/                   # pytest suite (111 tests, 81% coverage)
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── api/client.js        # Axios + auth interceptor
│   │   ├── auth/                # AuthContext, ProtectedRoute, RoleGuard
│   │   ├── pages/               # Login, Register, Dashboard, ProjectDetail
│   │   └── components/          # Navbar, ProjectList, TaskBoard, TaskCard, CreateTaskModal
│   ├── Dockerfile
│   ├── nginx.conf
│   └── vite.config.js           # /api proxy → backend
├── monitoring/
│   ├── prometheus.yml
│   └── grafana/
│       ├── provisioning/        # auto-wired datasource + dashboard provider
│       └── dashboards/          # fastapi-dashboard.json (5 panels)
├── docker-compose.yml
└── README.md
```
