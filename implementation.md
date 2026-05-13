# Task Management System — Implementation Plan for Claude Code

**Course:** DSC 306 — R and Python Programming Language (Winter 2026)
**Project Option:** Project 5 — Task Management System
**Stack:** FastAPI + SQLite + SQLAlchemy + Redis + JWT + Prometheus/Grafana + pytest + Docker + React frontend
**Bonuses included:** Docker (+2), Frontend (+2)

---

## How to use this plan

This document is structured as **9 sequential phases**. Each phase is self-contained and ends with concrete deliverables you can verify before moving on. Hand phases to Claude Code one at a time — do not paste the whole document at once. Each phase has:

- **Goal** — what success looks like
- **Files to create/modify**
- **Implementation details** — exact code structure, libraries, decisions
- **Acceptance criteria** — what must work before moving on
- **Commit message** — for traceable git history (graded item)

> ⚠️ **Critical for grading:** Git history is worth marks and `bulk/last-minute commits will be penalized` per the rubric. Commit at the end of every phase, and ideally at the sub-task level within phases. If working in a team, assign phases to members so each contributes commits across feature branches.

---

## Tech stack decisions (locked)

| Concern | Choice | Why |
|---|---|---|
| Web framework | FastAPI | Required by spec |
| Database | SQLite via SQLAlchemy 2.x | Simplest, zero infra; SQLAlchemy keeps the door open to Postgres later |
| ORM | SQLAlchemy 2.0 (async) + Alembic | Async aligns with FastAPI; Alembic for migrations |
| Validation | Pydantic v2 | Required by spec |
| Auth | `python-jose[cryptography]` + `passlib[bcrypt]` | Industry standard JWT + password hashing |
| Cache | Redis 7 + `redis.asyncio` | Required by spec; async client matches FastAPI |
| Logging | `loguru` | Required (or stdlib); loguru is simpler for structured JSON output |
| Metrics | `prometheus-fastapi-instrumentator` + Grafana | Auto-instruments FastAPI; Grafana for dashboard |
| Testing | `pytest` + `pytest-asyncio` + `httpx.AsyncClient` | Required by spec |
| API docs | FastAPI's built-in Swagger UI (`/docs`) + ReDoc (`/redoc`) | Already there — enrich it (see Phase 2) |
| Frontend | React + Vite + Axios + TailwindCSS | Modern, fast dev loop |
| Containerization | Docker + docker-compose | Required for bonus |

### Project layout (locked)

```
task-management/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI app factory, middleware, lifespan
│   │   ├── config.py               # Pydantic Settings (env vars)
│   │   ├── database.py             # SQLAlchemy engine, async session
│   │   ├── dependencies.py         # Shared deps: get_db, get_current_user, require_role
│   │   ├── logging_config.py       # loguru setup, request/response middleware
│   │   ├── cache.py                # Redis client + cache_aside helper + invalidation
│   │   ├── metrics.py              # Prometheus instrumentation
│   │   ├── exceptions.py           # Custom exceptions + global handlers
│   │   ├── enums.py                # TaskStatus, TaskPriority, UserRole
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── base.py             # Base = declarative_base() with id/timestamps
│   │   │   ├── user.py
│   │   │   ├── project.py
│   │   │   └── task.py
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py             # LoginRequest, TokenResponse, RegisterRequest
│   │   │   ├── user.py
│   │   │   ├── project.py
│   │   │   └── task.py
│   │   ├── routes/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py
│   │   │   ├── users.py
│   │   │   ├── projects.py
│   │   │   ├── tasks.py
│   │   │   └── health.py
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── auth_service.py     # password hashing, token creation
│   │   │   ├── user_service.py
│   │   │   ├── project_service.py
│   │   │   └── task_service.py     # CRUD + status transition logic
│   │   └── core/
│   │       └── security.py         # JWT encode/decode, oauth2 scheme
│   ├── alembic/                    # migrations
│   ├── alembic.ini
│   ├── tests/
│   │   ├── conftest.py             # test fixtures: app, client, db, auth tokens
│   │   ├── test_auth.py
│   │   ├── test_users.py
│   │   ├── test_projects.py
│   │   ├── test_tasks.py
│   │   └── test_business_rules.py  # status transitions, role checks, edge cases
│   ├── requirements.txt
│   ├── .env.example
│   ├── Dockerfile
│   └── pytest.ini
├── frontend/
│   ├── src/
│   │   ├── api/                    # axios client + endpoint wrappers
│   │   ├── auth/                   # AuthContext, ProtectedRoute
│   │   ├── components/             # TaskCard, ProjectList, LoginForm, etc.
│   │   ├── pages/                  # Login, Register, Dashboard, ProjectDetail
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── package.json
│   ├── vite.config.js
│   ├── tailwind.config.js
│   ├── index.html
│   ├── Dockerfile
│   └── nginx.conf                  # serves built static assets in prod image
├── monitoring/
│   ├── prometheus.yml
│   └── grafana/
│       ├── provisioning/
│       │   ├── datasources/datasource.yml
│       │   └── dashboards/dashboard.yml
│       └── dashboards/fastapi-dashboard.json
├── docker-compose.yml
├── .gitignore
├── .github/
│   └── workflows/
│       └── ci.yml                  # optional: run pytest on PRs
└── README.md
```

### Entities & domain rules (locked)

- **User** — `id`, `username` (unique), `email` (unique), `hashed_password`, `role` (enum: `admin` | `manager` | `employee`), `created_at`.
- **Project** — `id`, `name`, `description`, `owner_id` (FK User), `created_at`, `updated_at`.
- **Task** — `id`, `title`, `description`, `status` (enum: `todo` | `in_progress` | `done`), `priority` (enum: `low` | `medium` | `high`), `project_id` (FK), `assignee_id` (FK User, nullable), `created_at`, `updated_at`.

**Status transition rule (enforced in service layer):**

```
todo  ──▶  in_progress  ──▶  done
  ▲                              │
  └──── (managers/admins only) ──┘   ← only admins/managers can reopen
```

Specifically: `todo → in_progress`, `in_progress → done`, and `done → in_progress` (reopen, manager/admin only). All others rejected with `409 Conflict`.

**Role permissions matrix:**

| Action | Admin | Manager | Employee |
|---|---|---|---|
| Register / login | ✓ | ✓ | ✓ |
| CRUD projects | ✓ | ✓ (create/update own) | ✗ |
| Delete project | ✓ | ✗ | ✗ |
| Create task | ✓ | ✓ | ✗ |
| Assign task | ✓ | ✓ | ✗ |
| Update task status | ✓ | ✓ | ✓ (only own assigned tasks) |
| Update task fields (title, desc, priority) | ✓ | ✓ | ✗ |
| Delete task | ✓ | ✓ | ✗ |
| View tasks | all | all | only assigned to self |
| Reopen task (done → in_progress) | ✓ | ✓ | ✗ |

---

# PHASE 1 — Scaffolding, config, and database foundation

**Goal:** A FastAPI app runs locally, connects to SQLite, and exposes `/health`. Logging is configured. Settings load from `.env`.

### Files to create
- `backend/requirements.txt`
- `backend/.env.example`
- `backend/app/main.py`
- `backend/app/config.py`
- `backend/app/database.py`
- `backend/app/logging_config.py`
- `backend/app/models/base.py`
- `backend/app/routes/health.py`
- `backend/alembic.ini` + `backend/alembic/` (init)
- `.gitignore` (Python, node, .env, `*.db`, `__pycache__`, `.venv`)
- `README.md` (initial)

### Implementation details

**`requirements.txt`** — pin major versions, don't over-pin minors:
```
fastapi>=0.110,<0.120
uvicorn[standard]>=0.27
sqlalchemy>=2.0,<2.1
aiosqlite>=0.19
alembic>=1.13
pydantic>=2.6
pydantic-settings>=2.2
python-jose[cryptography]>=3.3
passlib[bcrypt]>=1.7
python-multipart>=0.0.9
redis>=5.0
loguru>=0.7
prometheus-fastapi-instrumentator>=7.0
httpx>=0.27
pytest>=8.0
pytest-asyncio>=0.23
```

**`.env.example`:**
```
DATABASE_URL=sqlite+aiosqlite:///./taskmgmt.db
JWT_SECRET_KEY=change-me-to-a-long-random-string
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60
REDIS_URL=redis://localhost:6379/0
CACHE_TTL_SECONDS=120
LOG_LEVEL=INFO
ENV=development
```

**`config.py`** uses `pydantic_settings.BaseSettings` with `model_config = SettingsConfigDict(env_file=".env")`.

**`database.py`** — async engine via `create_async_engine`, `async_sessionmaker`, and a `get_db` async generator dependency:
```python
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session
```

**`models/base.py`** — `DeclarativeBase` with `Mapped[int]` PK `id`, `created_at`, `updated_at` using `func.now()` and `onupdate=func.now()`.

**`main.py`** — use a `lifespan` async context manager to: (1) initialize loguru, (2) ping Redis on startup (warn if down, don't crash), (3) close Redis on shutdown. Mount routes. Enable CORS for the frontend dev origin (`http://localhost:5173`).

**Alembic init** — run `alembic init alembic`, edit `alembic/env.py` to import `Base.metadata` and use the async URL. First migration comes in Phase 2 after models are defined.

### Acceptance criteria
- `uvicorn app.main:app --reload` starts cleanly.
- `GET /health` returns `{"status": "ok", "db": "ok"}` (the route does a `SELECT 1`).
- `GET /docs` renders Swagger UI.
- Logs appear in JSON format in stdout.

### Commit message
```
chore: scaffold FastAPI app with SQLAlchemy, Alembic, and loguru
```

---

# PHASE 2 — Models, schemas, Alembic migration, and rich Swagger metadata

**Goal:** Database tables exist for User, Project, Task. Pydantic schemas defined. Swagger UI is enriched with tags, descriptions, and security scheme metadata.

### Files to create/modify
- `backend/app/enums.py`
- `backend/app/models/user.py`, `project.py`, `task.py`
- `backend/app/schemas/auth.py`, `user.py`, `project.py`, `task.py`
- `backend/app/main.py` — enrich FastAPI app metadata
- `backend/alembic/versions/0001_initial.py` (autogenerated)

### Implementation details

**`enums.py`:**
```python
from enum import StrEnum

class UserRole(StrEnum):
    ADMIN = "admin"
    MANAGER = "manager"
    EMPLOYEE = "employee"

class TaskStatus(StrEnum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"

class TaskPriority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
```

**Models** use SQLAlchemy 2.0 typed syntax (`Mapped[str]`, `mapped_column`). Relationships: `Project.owner`, `Project.tasks`, `Task.project`, `Task.assignee`. Use `back_populates`, set `cascade="all, delete-orphan"` on `Project.tasks` so deleting a project removes its tasks.

**Schemas** — separate `*Create`, `*Update`, `*Response`:
- `UserResponse` excludes `hashed_password` (use `model_config = ConfigDict(from_attributes=True)`).
- `TaskResponse` includes nested `assignee` summary and `project_id`.
- `TaskUpdate` makes all fields optional (`Field(default=None)`); status updates go through a dedicated endpoint to keep transition logic centralized (see Phase 4).
- Use `Field(..., examples=[...])` on every field — these populate Swagger examples.

**Enrich Swagger** in `main.py`:
```python
app = FastAPI(
    title="Task Management System API",
    description="""
DSC 306 — Backend project. Manage projects and tasks with JWT auth and role-based access.

### Authentication
1. POST `/auth/register` to create an account
2. POST `/auth/login` to receive a JWT
3. Click **Authorize** in Swagger and paste `Bearer <token>`

### Roles
- **admin** — full access
- **manager** — manage projects/tasks
- **employee** — update only their own assigned tasks
""",
    version="1.0.0",
    contact={"name": "DSC 306 Team"},
    openapi_tags=[
        {"name": "auth", "description": "Registration, login, token issuance"},
        {"name": "users", "description": "User profiles and admin user management"},
        {"name": "projects", "description": "Project CRUD"},
        {"name": "tasks", "description": "Task CRUD, assignment, and status transitions"},
        {"name": "health", "description": "Service health and readiness"},
    ],
)
```

Every route decorator must include:
- `tags=["..."]`
- `summary="..."`
- `response_model=...`
- `responses={401: {...}, 403: {...}, 404: {...}}` where applicable
- `status_code=201` on creates, `204` on deletes

**Alembic migration:**
```bash
alembic revision --autogenerate -m "initial schema: users, projects, tasks"
alembic upgrade head
```

### Acceptance criteria
- `taskmgmt.db` is created with three tables.
- `/docs` shows organized sections by tag, each route has a summary, examples render in the "Try it out" panel.
- `/redoc` also renders cleanly.

### Commit message
```
feat(db): add User, Project, Task models with Alembic migration and enriched OpenAPI metadata
```

---

# PHASE 3 — JWT auth, password hashing, and role-based dependencies

**Goal:** Users can register and log in. Tokens are issued, validated, and tied to a role. Reusable dependencies enforce auth and roles.

### Files to create
- `backend/app/core/security.py`
- `backend/app/services/auth_service.py`, `user_service.py`
- `backend/app/routes/auth.py`, `users.py`
- `backend/app/dependencies.py`
- `backend/app/exceptions.py`

### Implementation details

**`core/security.py`:**
```python
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

def hash_password(plain: str) -> str: ...
def verify_password(plain: str, hashed: str) -> bool: ...
def create_access_token(subject: str, role: str, expires_delta: timedelta) -> str: ...
def decode_token(token: str) -> dict: ...   # raises JWTError on invalid
```

JWT payload: `{"sub": str(user.id), "username": ..., "role": ..., "exp": ..., "iat": ...}`.

**`dependencies.py`:**
```python
async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User: ...

def require_roles(*allowed: UserRole):
    async def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed:
            raise HTTPException(403, "Insufficient role")
        return user
    return checker

# Convenience
require_admin   = require_roles(UserRole.ADMIN)
require_manager = require_roles(UserRole.ADMIN, UserRole.MANAGER)
```

**`routes/auth.py`:**
- `POST /auth/register` — body: `RegisterRequest` (`username`, `email`, `password`, `role` — default `employee`, but **only admins can create admin/manager accounts**; if no users exist yet, first user can self-register as admin). Returns `UserResponse`.
- `POST /auth/login` — accepts `OAuth2PasswordRequestForm` (so Swagger's "Authorize" button works natively). Returns `{"access_token": ..., "token_type": "bearer", "expires_in": 3600}`.
- `GET /auth/me` — returns current user, protected.

**`routes/users.py`:**
- `GET /users` — admin only, with pagination (`?skip=0&limit=20`).
- `GET /users/{id}` — admin or self.
- `PUT /users/{id}` — admin or self (self cannot change own role).
- `DELETE /users/{id}` — admin only.

**Global exception handlers** in `exceptions.py`:
- Map `JWTError` → 401
- Map SQLAlchemy `IntegrityError` (unique violation) → 409 with helpful message
- Catch-all → log full traceback, return generic 500 (don't leak internals)

**Logging in auth flows** (anticipating Phase 6, do this now since the lines of code are right there):
- `INFO` on successful login (with `username`, never password)
- `WARNING` on failed login with reason (`user_not_found` / `bad_password`)
- `INFO` on token validation success in `get_current_user`
- `WARNING` on token validation failure

### Acceptance criteria
- Register → login → call `/auth/me` flow works end-to-end via Swagger.
- Bad password → 401 with `{"detail": "Invalid credentials"}`.
- Expired/malformed token → 401.
- Non-admin hitting `GET /users` → 403.
- Passwords are never returned in any response and stored as bcrypt hashes.

### Commit message
```
feat(auth): JWT authentication, password hashing, and role-based dependencies
```

---

# PHASE 4 — Projects & Tasks CRUD with business rules

**Goal:** Full CRUD for projects and tasks, with role enforcement, status transition validation, filtering, pagination, and the assignment workflow.

### Files to create
- `backend/app/services/project_service.py`, `task_service.py`
- `backend/app/routes/projects.py`, `tasks.py`

### Implementation details

**Routes (Projects):**
| Method | Path | Auth | Role |
|---|---|---|---|
| `POST` | `/projects` | yes | admin, manager |
| `GET` | `/projects` | yes | any |
| `GET` | `/projects/{id}` | yes | any |
| `PUT` | `/projects/{id}` | yes | admin, manager (owner only for manager) |
| `DELETE` | `/projects/{id}` | yes | admin only |

**Routes (Tasks):**
| Method | Path | Auth | Role |
|---|---|---|---|
| `POST` | `/tasks` | yes | admin, manager |
| `GET` | `/tasks` | yes | any (employees see only their assigned tasks) |
| `GET` | `/tasks/{id}` | yes | any (employees: only if assignee) |
| `PUT` | `/tasks/{id}` | yes | admin, manager (general fields) |
| `PATCH` | `/tasks/{id}/status` | yes | any with row-level rule (see below) |
| `PATCH` | `/tasks/{id}/assign` | yes | admin, manager |
| `DELETE` | `/tasks/{id}` | yes | admin, manager |

**Filtering (`GET /tasks` query params):**
`status`, `priority`, `assignee_id`, `project_id`, `skip`, `limit` (default 20, max 100). Return shape:
```json
{
  "items": [...],
  "total": 42,
  "skip": 0,
  "limit": 20
}
```

**Status transition logic** (in `task_service.update_status`):
```python
ALLOWED_TRANSITIONS = {
    TaskStatus.TODO:        {TaskStatus.IN_PROGRESS},
    TaskStatus.IN_PROGRESS: {TaskStatus.DONE},
    TaskStatus.DONE:        {TaskStatus.IN_PROGRESS},  # reopen
}

# Employees can only move their own tasks forward (todo→in_progress, in_progress→done).
# Reopening (done→in_progress) requires manager or admin.
```
Invalid transition → `HTTPException(409, "Cannot transition from X to Y")`.

**Row-level access for employees on `PATCH /tasks/{id}/status`:**
- If `current_user.role == EMPLOYEE` and `task.assignee_id != current_user.id` → 403.
- If `current_user.role == EMPLOYEE` and target status is `in_progress` and current is `done` → 403 (only managers reopen).

**Service layer pattern** — keep routes thin:
```python
# routes/tasks.py
@router.patch("/{task_id}/status", response_model=TaskResponse)
async def change_status(
    task_id: int,
    payload: TaskStatusUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await task_service.update_status(db, task_id, payload.status, user)
```

All business rules, transition checks, and authorization-beyond-role-check live in services.

### Acceptance criteria
- An employee can update their assigned task `todo → in_progress → done`, but cannot reopen.
- A manager can do everything an employee can, plus reopen and reassign.
- A manager cannot delete a project.
- Filtering and pagination return the right shapes.
- Trying to PATCH status with an illegal transition returns 409 with a clear message.

### Commit message
```
feat(tasks): projects & tasks CRUD with role enforcement, status transitions, filtering, pagination
```

---

# PHASE 5 — Redis caching with cache-aside + invalidation

**Goal:** GET-heavy endpoints are cached. Writes invalidate relevant keys. Demonstrable latency improvement on repeat reads.

### Files to create
- `backend/app/cache.py`
- Modify `project_service.py` and `task_service.py` to wrap reads/invalidate on writes.

### Implementation details

**`cache.py`:**
```python
class Cache:
    def __init__(self, redis_url: str, default_ttl: int):
        self._client: Redis | None = None
        self._url = redis_url
        self._default_ttl = default_ttl

    async def connect(self) -> None: ...
    async def close(self) -> None: ...

    async def get_json(self, key: str) -> Any | None: ...
    async def set_json(self, key: str, value: Any, ttl: int | None = None) -> None: ...
    async def delete(self, *keys: str) -> None: ...
    async def delete_pattern(self, pattern: str) -> None:
        # SCAN + DEL, never KEYS in prod
        ...
```

**Key naming convention** (document this in the README):
```
project:{id}                     # single project
projects:list:{skip}:{limit}     # list pages
task:{id}
tasks:list:{user_id}:{filters_hash}:{skip}:{limit}
user:{id}
```

**Cache-aside pattern:**
```python
async def get_project(db, project_id):
    key = f"project:{project_id}"
    cached = await cache.get_json(key)
    if cached:
        logger.info("cache.hit", key=key)
        return ProjectResponse.model_validate(cached)
    logger.info("cache.miss", key=key)
    project = await db.get(Project, project_id) or raise_404()
    resp = ProjectResponse.model_validate(project)
    await cache.set_json(key, resp.model_dump(mode="json"))
    return resp
```

**Invalidation rules:**
| Write op | Invalidate |
|---|---|
| `POST /projects` | `projects:list:*` |
| `PUT /projects/{id}` | `project:{id}`, `projects:list:*` |
| `DELETE /projects/{id}` | `project:{id}`, `projects:list:*`, `tasks:list:*` (project's tasks gone) |
| `POST /tasks` | `tasks:list:*` |
| `PUT /tasks/{id}` | `task:{id}`, `tasks:list:*` |
| `PATCH /tasks/{id}/status` | `task:{id}`, `tasks:list:*` |
| `DELETE /tasks/{id}` | `task:{id}`, `tasks:list:*` |

**Graceful degradation:** if Redis is unreachable, cache calls log a `WARNING` and return `None` / no-op — the API continues to function from the DB. Tests rely on this.

**Demonstrate performance improvement** — add a `scripts/cache_benchmark.py` that hits `GET /tasks?limit=100` 50 times, prints mean response time cold vs. warm. Include the output in the README.

### Acceptance criteria
- Hitting `GET /projects/1` twice in a row produces a cache miss then a cache hit (visible in logs).
- Updating project 1 invalidates `project:1` — the next GET is a miss again.
- Killing Redis (`docker stop redis`) doesn't break the API; it just stops caching.
- Benchmark script shows measurable speedup (typically 5–20×).

### Commit message
```
feat(cache): Redis cache-aside for project/task reads with invalidation on writes
```

---

# PHASE 6 — Structured logging + Prometheus/Grafana dashboard

**Goal:** Every request is logged with timing, every error captured, and a Grafana dashboard renders request rate, latency, error rate, and recent errors.

### Files to create/modify
- `backend/app/logging_config.py` (expand)
- `backend/app/metrics.py`
- Middleware in `main.py` for request logging
- `monitoring/prometheus.yml`
- `monitoring/grafana/provisioning/...`
- `monitoring/grafana/dashboards/fastapi-dashboard.json`

### Implementation details

**Loguru setup** — JSON sink to stdout in production, pretty in dev:
```python
def configure_logging(level: str, env: str) -> None:
    logger.remove()
    if env == "production":
        logger.add(sys.stdout, level=level, serialize=True)  # JSON lines
    else:
        logger.add(sys.stdout, level=level, format="{time:HH:mm:ss} | {level} | {message} | {extra}")
```

**Request logging middleware** in `main.py`:
```python
@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = str(uuid.uuid4())
    start = time.perf_counter()
    with logger.contextualize(request_id=request_id):
        logger.info("request.start", method=request.method, path=request.url.path)
        try:
            response = await call_next(request)
        except Exception:
            logger.exception("request.error")
            raise
        elapsed_ms = (time.perf_counter() - start) * 1000
        logger.info("request.end", status=response.status_code, elapsed_ms=round(elapsed_ms, 2))
        response.headers["X-Request-ID"] = request_id
        return response
```

**Log levels by event:**
- `DEBUG` — DB query echoes (when `ENV=development`), cache hits/misses
- `INFO` — request start/end, successful auth, CRUD operations (`task.created`, `project.deleted`)
- `WARNING` — auth failures, invalid state transitions, Redis unreachable
- `ERROR` — exceptions caught by handlers
- `CRITICAL` — startup failures (DB unreachable on boot)

**`metrics.py`:**
```python
from prometheus_fastapi_instrumentator import Instrumentator

def setup_metrics(app: FastAPI) -> None:
    Instrumentator(
        should_group_status_codes=False,
        excluded_handlers=["/metrics", "/health"],
    ).instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)
```
Exposes `http_requests_total`, `http_request_duration_seconds`, etc.

Add custom counters where useful:
- `auth_login_attempts_total{result="success|failure"}`
- `tasks_created_total`
- `cache_operations_total{op="hit|miss|set|invalidate"}`

**`prometheus.yml`:**
```yaml
global:
  scrape_interval: 5s
scrape_configs:
  - job_name: fastapi
    static_configs:
      - targets: ['backend:8000']
```

**Grafana provisioning** — auto-load datasource (Prometheus at `http://prometheus:9090`) and a dashboard JSON with these panels:
1. **Request rate** — `sum(rate(http_requests_total[1m])) by (handler)`
2. **p95 latency** — `histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))`
3. **Error rate** — `sum(rate(http_requests_total{status=~"5.."}[1m]))`
4. **Login attempts** — `sum(rate(auth_login_attempts_total[5m])) by (result)`
5. **Cache hit ratio** — `sum(rate(cache_operations_total{op="hit"}[5m])) / sum(rate(cache_operations_total{op=~"hit|miss"}[5m]))`
6. **Recent errors** — Loki/log panel if you wire it; otherwise a `last_5m` table of `http_requests_total{status=~"5.."}`

Build the dashboard interactively in Grafana once, then export the JSON into `monitoring/grafana/dashboards/`.

### Acceptance criteria
- `GET /metrics` returns Prometheus exposition format.
- Grafana at `http://localhost:3000` (admin/admin) loads the pre-provisioned dashboard automatically.
- Generating traffic (`curl` loop or the test suite) updates the panels live.
- Every request shows up in the backend logs as a `request.start` / `request.end` pair with the same `request_id`.

### Commit message
```
feat(observability): loguru structured logging + Prometheus metrics + provisioned Grafana dashboard
```

---

# PHASE 7 — pytest test suite

**Goal:** Test coverage across auth, CRUD, role enforcement, business rules, and edge cases. Tests run against an isolated in-memory SQLite and a mocked or local Redis.

### Files to create
- `backend/tests/conftest.py`
- `backend/tests/test_auth.py`
- `backend/tests/test_users.py`
- `backend/tests/test_projects.py`
- `backend/tests/test_tasks.py`
- `backend/tests/test_business_rules.py`
- `backend/pytest.ini`

### Implementation details

**`pytest.ini`:**
```ini
[pytest]
asyncio_mode = auto
addopts = -ra -q --tb=short
testpaths = tests
```

**`conftest.py`** — key fixtures:
```python
@pytest.fixture
async def db_session():
    # in-memory SQLite, create_all, yield session, drop_all
    ...

@pytest.fixture
async def app(db_session):
    # override get_db dependency to return db_session
    # override cache to a no-op in-memory stub (avoid Redis in unit tests)
    ...

@pytest.fixture
async def client(app):
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c

@pytest.fixture
async def admin_token(client): ...
@pytest.fixture
async def manager_token(client): ...
@pytest.fixture
async def employee_token(client): ...

def auth_headers(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
```

**Test coverage checklist** (rubric calls these out explicitly):

**`test_auth.py`:**
- Register success returns 201 with user (no password).
- Register duplicate username → 409.
- Register with weak password → 422.
- Login success returns valid JWT.
- Login wrong password → 401.
- Login nonexistent user → 401.
- `/auth/me` with valid token returns user.
- `/auth/me` with no token → 401.
- `/auth/me` with malformed token → 401.
- `/auth/me` with expired token → 401 (monkeypatch the expiry).

**`test_users.py`:**
- Non-admin listing users → 403.
- Admin listing users → 200, paginated.
- User updating own email → 200.
- User trying to change own role → 403.

**`test_projects.py`:**
- Employee creating project → 403.
- Manager creating project → 201.
- Manager deleting project → 403.
- Admin deleting project → 204 (and cascades tasks).
- Get nonexistent project → 404.

**`test_tasks.py`:**
- Full CRUD by admin.
- Employee can only see own tasks in `GET /tasks`.
- Employee can `PATCH /status` only on own tasks.
- Filtering by status and priority works.
- Pagination returns correct `total` and `items` count.

**`test_business_rules.py`:**
- `todo → done` directly → 409.
- `todo → in_progress → done` → all succeed.
- Employee trying `done → in_progress` → 403.
- Manager `done → in_progress` → 200.
- Deleting a project removes its tasks (verify count).
- Assigning task to nonexistent user → 404.
- Duplicate username on register → 409.
- Pagination `limit > 100` → 422 (or capped — pick one and test it).

### Acceptance criteria
- `pytest` runs green, all tests pass.
- Coverage report (`pytest --cov=app --cov-report=term-missing`) shows ≥80% on `services/` and `routes/`.
- Tests run in <30 seconds.

### Commit message
```
test: comprehensive pytest suite for auth, CRUD, roles, transitions, edge cases
```

---

# PHASE 8 — React frontend (Bonus +2)

**Goal:** A working SPA that registers, logs in, lists projects and tasks, supports CRUD via the API, and respects roles in the UI.

### Files to create
- `frontend/package.json` (Vite + React + Tailwind + Axios + React Router)
- `frontend/src/api/client.js` — Axios instance with interceptor that injects `Bearer` token from localStorage and handles 401 by redirecting to login
- `frontend/src/auth/AuthContext.jsx` — context for `user`, `token`, `login`, `logout`
- `frontend/src/auth/ProtectedRoute.jsx`, `RoleGuard.jsx`
- `frontend/src/pages/Login.jsx`, `Register.jsx`, `Dashboard.jsx`, `ProjectDetail.jsx`
- `frontend/src/components/TaskCard.jsx`, `TaskBoard.jsx` (3 columns by status), `CreateTaskModal.jsx`, `ProjectList.jsx`, `Navbar.jsx`
- `frontend/vite.config.js` — proxy `/api` → `http://localhost:8000`

### Implementation details

**Pages:**
- **Login** — form posting to `/auth/login` (use `application/x-www-form-urlencoded` because backend uses `OAuth2PasswordRequestForm`). Save token to localStorage on success, populate `AuthContext`, redirect to `/dashboard`.
- **Register** — form posting to `/auth/register`; on success, auto-login.
- **Dashboard** — list of projects (cards). Buttons gated by role: "New Project" hidden for employees.
- **ProjectDetail** — Kanban-style board with 3 columns (`todo`, `in_progress`, `done`). Tasks are cards. Status changes via drag-and-drop or "Move →" buttons (drag-and-drop is nicer but optional — buttons are fine for grading).

**Role-aware UI:**
- Hide "Delete project" unless admin.
- Hide "Create task" / "Assign" unless admin/manager.
- Employees see only their own tasks (backend already enforces this — UI just renders what comes back).

**Error handling:**
- Axios interceptor catches 401 → clear token, redirect to `/login`.
- Show toast/alert for 403, 409 (invalid transitions), 422 (validation).

**Styling:** TailwindCSS, clean and minimal. Don't over-design — graders care that it works.

### Acceptance criteria
- Fresh user can register → log in → see empty dashboard.
- Admin can create a project, add tasks, assign them.
- Employee logs in, sees only their tasks on a Kanban board, can move them across columns.
- 401 from the backend redirects to login automatically.

### Commit message
```
feat(frontend): React SPA with auth, role-aware UI, and Kanban task board
```

---

# PHASE 9 — Docker, docker-compose, README, and final polish (Bonus +2)

**Goal:** `docker-compose up --build` brings up the entire stack: backend, frontend, Redis, Prometheus, Grafana. README is complete.

### Files to create
- `backend/Dockerfile`
- `frontend/Dockerfile`
- `frontend/nginx.conf`
- `docker-compose.yml`
- Final `README.md` with everything

### Implementation details

**`backend/Dockerfile`** (multi-stage, slim):
```dockerfile
FROM python:3.12-slim AS base
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
```

**`frontend/Dockerfile`** (build + serve via nginx):
```dockerfile
FROM node:20-alpine AS build
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM nginx:1.27-alpine
COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf
EXPOSE 80
```

**`frontend/nginx.conf`** — serve static, proxy `/api/*` to backend, SPA fallback for client routing:
```nginx
server {
  listen 80;
  location /api/ {
    proxy_pass http://backend:8000/;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
  }
  location / {
    root /usr/share/nginx/html;
    try_files $uri /index.html;
  }
}
```

**`docker-compose.yml`:**
```yaml
services:
  backend:
    build: ./backend
    env_file: ./backend/.env
    volumes:
      - ./backend/taskmgmt.db:/app/taskmgmt.db    # persist SQLite
    depends_on:
      - redis
    ports: ["8000:8000"]

  frontend:
    build: ./frontend
    depends_on: [backend]
    ports: ["5173:80"]

  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]

  prometheus:
    image: prom/prometheus:latest
    volumes:
      - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml
    ports: ["9090:9090"]
    depends_on: [backend]

  grafana:
    image: grafana/grafana:latest
    environment:
      - GF_SECURITY_ADMIN_USER=admin
      - GF_SECURITY_ADMIN_PASSWORD=admin
    volumes:
      - ./monitoring/grafana/provisioning:/etc/grafana/provisioning
      - ./monitoring/grafana/dashboards:/var/lib/grafana/dashboards
    ports: ["3000:3000"]
    depends_on: [prometheus]
```

> Note: when running in Docker, set `REDIS_URL=redis://redis:6379/0` in `.env` (the compose service name).

### Final README.md outline

```markdown
# Task Management System — DSC 306

## Description
[1 paragraph: what it does, stack]

## Team Members & Roles
| Name | Role | Main Contributions |
|---|---|---|
| ... | Backend lead | Auth, CRUD, tests |
| ... | Frontend lead | React UI |
| ... | DevOps | Docker, monitoring |

## Architecture
[insert diagram or describe: FastAPI ↔ SQLite, Redis cache, Prometheus scrapes /metrics, Grafana visualizes, React frontend talks to backend]

## Quick start (Docker)
```bash
cp backend/.env.example backend/.env
# edit JWT_SECRET_KEY
docker-compose up --build
```
- Frontend: http://localhost:5173
- Swagger: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
- Grafana: http://localhost:3000 (admin/admin)
- Prometheus: http://localhost:9090

## Local development (without Docker)
[venv, pip install, alembic upgrade head, uvicorn, npm run dev]

## API documentation
Swagger UI at `/docs` is the source of truth. All endpoints are tagged, documented, and include request/response examples. Click **Authorize** and paste `Bearer <token>` from `/auth/login`.

### Endpoint summary
[table mirroring the Phase 4 routes]

## Authentication & Roles
[explain JWT, the 3 roles, how to bootstrap an admin]

## Caching strategy
[cache-aside pattern, key naming, invalidation rules, benchmark numbers]

## Monitoring
[what's in the Grafana dashboard, how to add a panel]

## Testing
```bash
cd backend
pytest -v --cov=app
```

## Project Structure
[the tree at the top of this doc]
```

### Acceptance criteria
- `docker-compose up --build` from a clean clone produces a fully working app.
- All five services reachable on their ports.
- Grafana shows the dashboard with live data after running the test suite or hitting the API.
- README contains everything the graders need to run and grade.

### Commit message
```
chore: dockerize full stack with compose, monitoring volumes, and complete README
```

---

# Pre-submission checklist (map to rubric)

| Rubric item | Marks | Where addressed |
|---|---|---|
| JWT | 3 | Phase 3 |
| Database | 2 | Phases 1–2 |
| Validation of project | 3 | Phases 4, 7 |
| Clean code | 2 | All — enforced by service-layer pattern, no logic in routes |
| Individual discussion | 8 | Each member must own at least 2 phases end-to-end |
| Logging & Monitoring | 3 | Phase 6 |
| Caching | 2 | Phase 5 |
| API Testing | 1 | Phase 7 |
| Git & GitHub | 1 | Every phase commits; use feature branches per member |
| **Frontend (bonus)** | +2 | Phase 8 |
| **Docker (bonus)** | +2 | Phase 9 |

### Final sweep before submitting
- [ ] `.env` not committed (only `.env.example`).
- [ ] `taskmgmt.db` not committed (in `.gitignore`).
- [ ] `JWT_SECRET_KEY` in `.env.example` is a clearly-fake placeholder.
- [ ] All routes have `summary`, `tags`, `response_model` in Swagger.
- [ ] All passwords hashed; nowhere in logs or responses.
- [ ] Status transition rules are tested.
- [ ] Cache invalidation is tested manually (logs show miss → hit → miss after update).
- [ ] Grafana dashboard JSON committed and auto-provisions.
- [ ] README explains how to bootstrap the first admin user.
- [ ] Git log shows meaningful commits from every team member across multiple days.

---

# Hand-off notes for Claude Code

- **Always run one phase at a time.** Verify acceptance criteria before opening the next phase.
- **Run `pytest` after Phase 7** and after any later change that touches the backend.
- **Use feature branches**: `feat/phase-3-auth`, `feat/phase-5-cache`, etc. Merge to `develop`, then promote to `main` at the end.
- **If you hit a tooling decision not specified here**, prefer the simplest option and add a one-line note to the README's "Decisions" section.
- **Don't skip the Alembic migration in Phase 2** even though SQLite would let you `create_all` — graders likely look for migrations.
- **Don't add libraries not in this plan** without good reason; every dep is a thing to justify.
