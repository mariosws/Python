import pytest

from tests.conftest import auth


async def _me(client, token) -> dict:
    return (await client.get("/auth/me", headers=auth(token))).json()


class TestListUsers:
    async def test_admin_can_list(self, client, admin_token):
        r = await client.get("/users", headers=auth(admin_token))
        assert r.status_code == 200
        body = r.json()
        assert "items" in body
        assert body["total"] >= 1

    async def test_employee_forbidden(self, client, employee_token):
        r = await client.get("/users", headers=auth(employee_token))
        assert r.status_code == 403

    async def test_manager_forbidden(self, client, manager_token):
        r = await client.get("/users", headers=auth(manager_token))
        assert r.status_code == 403

    async def test_pagination(self, client, admin_token):
        r = await client.get("/users?limit=1&skip=0", headers=auth(admin_token))
        assert r.status_code == 200
        assert len(r.json()["items"]) <= 1


class TestGetUser:
    async def test_admin_gets_any_user(self, client, admin_token, employee_token):
        emp = await _me(client, employee_token)
        r = await client.get(f"/users/{emp['id']}", headers=auth(admin_token))
        assert r.status_code == 200
        assert r.json()["id"] == emp["id"]

    async def test_user_gets_self(self, client, employee_token):
        me = await _me(client, employee_token)
        r = await client.get(f"/users/{me['id']}", headers=auth(employee_token))
        assert r.status_code == 200

    async def test_employee_cannot_get_other(self, client, admin_token, employee_token):
        admin = await _me(client, admin_token)
        r = await client.get(f"/users/{admin['id']}", headers=auth(employee_token))
        assert r.status_code == 403

    async def test_not_found_404(self, client, admin_token):
        r = await client.get("/users/9999", headers=auth(admin_token))
        assert r.status_code == 404

    async def test_unauthenticated_401(self, client):
        r = await client.get("/users/1")
        assert r.status_code == 401


class TestUpdateUser:
    async def test_user_updates_own_email(self, client, employee_token):
        me = await _me(client, employee_token)
        r = await client.put(f"/users/{me['id']}", json={"email": "new@test.com"}, headers=auth(employee_token))
        assert r.status_code == 200
        assert r.json()["email"] == "new@test.com"

    async def test_admin_updates_any_user(self, client, admin_token, employee_token):
        emp = await _me(client, employee_token)
        r = await client.put(f"/users/{emp['id']}", json={"email": "changed@test.com"}, headers=auth(admin_token))
        assert r.status_code == 200

    async def test_employee_cannot_update_other(self, client, admin_token, employee_token):
        admin = await _me(client, admin_token)
        r = await client.put(f"/users/{admin['id']}", json={"email": "hack@test.com"}, headers=auth(employee_token))
        assert r.status_code == 403


class TestDeleteUser:
    async def test_admin_deletes_user(self, client, admin_token, employee_token):
        emp = await _me(client, employee_token)
        r = await client.delete(f"/users/{emp['id']}", headers=auth(admin_token))
        assert r.status_code == 204
        # verify gone
        r2 = await client.get(f"/users/{emp['id']}", headers=auth(admin_token))
        assert r2.status_code == 404

    async def test_manager_cannot_delete(self, client, manager_token, employee_token):
        emp = await _me(client, employee_token)
        r = await client.delete(f"/users/{emp['id']}", headers=auth(manager_token))
        assert r.status_code == 403

    async def test_employee_cannot_delete(self, client, admin_token, employee_token):
        admin = await _me(client, admin_token)
        r = await client.delete(f"/users/{admin['id']}", headers=auth(employee_token))
        assert r.status_code == 403
