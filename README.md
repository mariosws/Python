# Task Management System — DSC 306

FastAPI + SQLite + Redis + JWT + Prometheus/Grafana + React.

> Full README added in Phase 9 (Docker + polish).

## Quick start (local)

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # edit JWT_SECRET_KEY
alembic upgrade head
uvicorn app.main:app --reload
```

- API: http://localhost:8000
- Swagger: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
