import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

import app.main as main_module
from app.database import get_db
from app.models.base import Base


class _NoopCache:
    async def connect(self): ...
    async def close(self): ...
    async def get_json(self, key): return None
    async def set_json(self, key, value, ttl=None): ...
    async def delete(self, *keys): ...
    async def delete_pattern(self, pattern): ...


@pytest.fixture
async def client():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, expire_on_commit=False)

    async def _db():
        async with Session() as session:
            yield session

    main_module.cache = _NoopCache()
    main_module.app.dependency_overrides[get_db] = _db

    async with AsyncClient(transport=ASGITransport(app=main_module.app), base_url="http://test") as ac:
        yield ac

    main_module.app.dependency_overrides.clear()
    await engine.dispose()


async def _register(client, username, password="pass1234"):
    return await client.post(
        "/auth/register",
        json={"username": username, "email": f"{username}@test.com", "password": password},
    )


async def _login(client, username, password="pass1234") -> str:
    r = await client.post("/auth/login", data={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def admin_token(client) -> str:
    await _register(client, "adminuser")
    return await _login(client, "adminuser")


@pytest.fixture
async def student_token(client, admin_token) -> str:
    await _register(client, "studentuser")
    return await _login(client, "studentuser")


@pytest.fixture
async def linked_student(client, admin_token, student_token):
    """Admin creates a Student row, links it to the student user."""
    me_r = await client.get("/auth/me", headers=auth(student_token))
    student_user_id = me_r.json()["id"]
    payload = {
        "first_name": "Jane",
        "last_name": "Doe",
        "student_number": "ST2026001",
        "department": "computer_science",
        "year_of_study": "2",
        "gpa": 3.5,
        "user_id": student_user_id,
    }
    r = await client.post("/students", json=payload, headers=auth(admin_token))
    assert r.status_code == 201, r.text
    return r.json()
