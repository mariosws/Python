import pytest

from tests.conftest import _login, _register, auth


class TestRegister:
    async def test_first_user_gets_requested_role(self, client):
        r = await _register(client, "first", role="admin")
        assert r.status_code == 201
        assert r.json()["role"] == "admin"

    async def test_second_user_without_auth_forced_employee(self, client):
        await _register(client, "first", role="admin")
        r = await _register(client, "second", role="manager")
        assert r.status_code == 201
        assert r.json()["role"] == "employee"

    async def test_admin_can_register_manager(self, client, admin_token):
        r = await _register(client, "mgr", role="manager", headers=auth(admin_token))
        assert r.status_code == 201
        assert r.json()["role"] == "manager"

    async def test_admin_can_register_admin(self, client, admin_token):
        r = await _register(client, "admin2", role="admin", headers=auth(admin_token))
        assert r.status_code == 201
        assert r.json()["role"] == "admin"

    async def test_duplicate_username_409(self, client):
        await _register(client, "user1", role="admin")
        r = await _register(client, "user1")
        assert r.status_code == 409

    async def test_duplicate_email_409(self, client):
        await _register(client, "user1", role="admin")
        r = await client.post(
            "/auth/register",
            json={"username": "user2", "email": "user1@test.com", "password": "pass1234", "role": "employee"},
        )
        assert r.status_code == 409

    async def test_response_contains_expected_fields(self, client):
        r = await _register(client, "user1", role="admin")
        body = r.json()
        assert "id" in body
        assert "username" in body
        assert "email" in body
        assert "role" in body
        assert "hashed_password" not in body


class TestLogin:
    async def test_success_returns_token(self, client):
        await _register(client, "user1", role="admin")
        r = await client.post("/auth/login", data={"username": "user1", "password": "pass1234"})
        assert r.status_code == 200
        body = r.json()
        assert "access_token" in body
        assert body["token_type"] == "bearer"

    async def test_wrong_password_401(self, client):
        await _register(client, "user1", role="admin")
        r = await client.post("/auth/login", data={"username": "user1", "password": "wrong"})
        assert r.status_code == 401

    async def test_unknown_user_401(self, client):
        r = await client.post("/auth/login", data={"username": "ghost", "password": "pass1234"})
        assert r.status_code == 401


class TestMe:
    async def test_returns_current_user(self, client, admin_token):
        r = await client.get("/auth/me", headers=auth(admin_token))
        assert r.status_code == 200
        assert r.json()["username"] == "admin"
        assert r.json()["role"] == "admin"

    async def test_no_token_401(self, client):
        r = await client.get("/auth/me")
        assert r.status_code == 401

    async def test_invalid_token_401(self, client):
        r = await client.get("/auth/me", headers={"Authorization": "Bearer garbage.token.here"})
        assert r.status_code == 401
