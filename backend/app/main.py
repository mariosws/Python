import uuid
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.config import settings
from app.exceptions import register_exception_handlers
from app.logging_config import configure_logging
from app.routes.auth import router as auth_router
from app.routes.health import router as health_router
from app.routes.projects import router as projects_router
from app.routes.tasks import router as tasks_router
from app.routes.users import router as users_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging(settings.log_level, settings.env)
    logger.info("startup: initializing app")

    # Ping Redis (warn on failure — don't crash)
    try:
        import redis.asyncio as aioredis
        r = aioredis.from_url(settings.redis_url, socket_connect_timeout=2)
        await r.ping()
        await r.aclose()
        logger.info("startup: Redis OK")
    except Exception as exc:
        logger.warning(f"startup: Redis unavailable ({exc}) — caching disabled")

    yield

    logger.info("shutdown: app stopping")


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
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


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


register_exception_handlers(app)

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(projects_router)
app.include_router(tasks_router)
