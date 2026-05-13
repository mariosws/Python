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


async def _register(client, username, password="pass1234", role="employee", headers=None):
    return await client.post(
        "/auth/register",
        json={"username": username, "email": f"{username}@test.com", "password": password, "role": role},
        headers=headers or {},
    )


async def _login(client, username, password="pass1234") -> str:
    r = await client.post("/auth/login", data={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


def auth(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
async def admin_token(client) -> str:
    await _register(client, "admin", role="admin")
    return await _login(client, "admin")


@pytest.fixture
async def manager_token(client, admin_token) -> str:
    await _register(client, "manager", role="manager", headers=auth(admin_token))
    return await _login(client, "manager")


@pytest.fixture
async def employee_token(client, admin_token) -> str:
    await _register(client, "employee", role="employee", headers=auth(admin_token))
    return await _login(client, "employee")
