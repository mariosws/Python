import uuid
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.cache import Cache
from app.config import settings
from app.exceptions import register_exception_handlers
from app.logging_config import configure_logging
from app.metrics import instrumentator
from app.routes.auth import router as auth_router
from app.routes.health import router as health_router
from app.routes.students import router as students_router
from app.routes.audit_logs import router as audit_router
from app.routes.users import router as users_router

cache = Cache(redis_url=settings.redis_url, default_ttl=settings.cache_ttl_seconds)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging(settings.log_level, settings.env)
    logger.info("startup: initializing app")
    await cache.connect()
    yield
    await cache.close()
    logger.info("shutdown: app stopping")


app = FastAPI(
    title="Student Management System API",
    description="""
DSC 306 — Backend project. Manage university students with secure access control,
advanced filtering, pagination, and audit logging.

### Authentication
1. POST `/auth/register` to create an account (defaults to `student` role)
2. POST `/auth/login` to receive a JWT
3. Click **Authorize** in Swagger and paste `Bearer <token>`

### Roles
- **admin** — full CRUD on students, view audit logs, manage users
- **student** — view and partially update (`phone`, `address`) own profile only

### Bootstrapping
The very first registration is auto-promoted to admin (only when no users exist).
""",
    version="1.0.0",
    contact={"name": "DSC 306 Team"},
    openapi_tags=[
        {"name": "auth", "description": "Registration, login, token issuance"},
        {"name": "users", "description": "User account management (admin) and self-service"},
        {"name": "students", "description": "Student records: CRUD, filtering, pagination"},
        {"name": "audit", "description": "Audit log inspection (admin only)"},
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
instrumentator.instrument(app).expose(app, include_in_schema=False, tags=["health"])

app.include_router(health_router)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(students_router)
app.include_router(audit_router)
