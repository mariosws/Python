import pytest

from tests.conftest import auth


async def _create_project(client, token, name="Test Project") -> dict:
    r = await client.post(
        "/projects",
        json={"name": name, "description": "desc"},
        headers=auth(token),
    )
    return r


class TestCreateProject:
    async def test_manager_creates_project(self, client, manager_token):
        r = await _create_project(client, manager_token)
        assert r.status_code == 201
        body = r.json()
        assert body["name"] == "Test Project"
        assert "id" in body

    async def test_admin_creates_project(self, client, admin_token):
        r = await _create_project(client, admin_token)
        assert r.status_code == 201

    async def test_employee_forbidden(self, client, employee_token):
        r = await _create_project(client, employee_token)
        assert r.status_code == 403

    async def test_unauthenticated_401(self, client):
        r = await client.post("/projects", json={"name": "P"})
        assert r.status_code == 401


class TestListProjects:
    async def test_any_authenticated_can_list(self, client, employee_token, manager_token):
        await _create_project(client, manager_token)
        r = await client.get("/projects", headers=auth(employee_token))
        assert r.status_code == 200
        assert r.json()["total"] >= 1

    async def test_pagination(self, client, manager_token):
        await _create_project(client, manager_token, "P1")
        await _create_project(client, manager_token, "P2")
        r = await client.get("/projects?limit=1", headers=auth(manager_token))
        assert r.status_code == 200
        assert len(r.json()["items"]) == 1

    async def test_unauthenticated_401(self, client):
        r = await client.get("/projects")
        assert r.status_code == 401


class TestGetProject:
    async def test_get_by_id(self, client, admin_token):
        pid = (await _create_project(client, admin_token)).json()["id"]
        r = await client.get(f"/projects/{pid}", headers=auth(admin_token))
        assert r.status_code == 200
        assert r.json()["id"] == pid

    async def test_not_found_404(self, client, admin_token):
        r = await client.get("/projects/9999", headers=auth(admin_token))
        assert r.status_code == 404


class TestUpdateProject:
    async def test_admin_updates_any_project(self, client, admin_token, manager_token):
        pid = (await _create_project(client, manager_token)).json()["id"]
        r = await client.put(f"/projects/{pid}", json={"name": "Updated"}, headers=auth(admin_token))
        assert r.status_code == 200
        assert r.json()["name"] == "Updated"

    async def test_manager_updates_own_project(self, client, manager_token):
        pid = (await _create_project(client, manager_token)).json()["id"]
        r = await client.put(f"/projects/{pid}", json={"name": "Mine Updated"}, headers=auth(manager_token))
        assert r.status_code == 200

    async def test_manager_cannot_update_others_project(self, client, admin_token, manager_token):
        pid = (await _create_project(client, admin_token)).json()["id"]
        r = await client.put(f"/projects/{pid}", json={"name": "Stolen"}, headers=auth(manager_token))
        assert r.status_code == 403

    async def test_employee_forbidden(self, client, manager_token, employee_token):
        pid = (await _create_project(client, manager_token)).json()["id"]
        r = await client.put(f"/projects/{pid}", json={"name": "Hack"}, headers=auth(employee_token))
        assert r.status_code == 403

    async def test_not_found_404(self, client, admin_token):
        r = await client.put("/projects/9999", json={"name": "X"}, headers=auth(admin_token))
        assert r.status_code == 404


class TestDeleteProject:
    async def test_admin_deletes_project(self, client, admin_token):
        pid = (await _create_project(client, admin_token)).json()["id"]
        r = await client.delete(f"/projects/{pid}", headers=auth(admin_token))
        assert r.status_code == 204

    async def test_manager_cannot_delete(self, client, manager_token):
        pid = (await _create_project(client, manager_token)).json()["id"]
        r = await client.delete(f"/projects/{pid}", headers=auth(manager_token))
        assert r.status_code == 403

    async def test_employee_cannot_delete(self, client, manager_token, employee_token):
        pid = (await _create_project(client, manager_token)).json()["id"]
        r = await client.delete(f"/projects/{pid}", headers=auth(employee_token))
        assert r.status_code == 403
