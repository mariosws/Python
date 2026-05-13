import pytest

from tests.conftest import auth


async def _project(client, token) -> int:
    r = await client.post("/projects", json={"name": "P"}, headers=auth(token))
    return r.json()["id"]


async def _task(client, token, project_id, *, title="Task", priority="medium", assignee_id=None) -> dict:
    payload = {"title": title, "project_id": project_id, "priority": priority}
    if assignee_id is not None:
        payload["assignee_id"] = assignee_id
    r = await client.post("/tasks", json=payload, headers=auth(token))
    return r


async def _emp_id(client, token) -> int:
    return (await client.get("/auth/me", headers=auth(token))).json()["id"]


class TestCreateTask:
    async def test_manager_creates_task(self, client, manager_token):
        pid = await _project(client, manager_token)
        r = await _task(client, manager_token, pid)
        assert r.status_code == 201
        body = r.json()
        assert body["title"] == "Task"
        assert body["status"] == "todo"
        assert body["priority"] == "medium"

    async def test_admin_creates_task(self, client, admin_token):
        pid = await _project(client, admin_token)
        r = await _task(client, admin_token, pid)
        assert r.status_code == 201

    async def test_employee_forbidden(self, client, manager_token, employee_token):
        pid = await _project(client, manager_token)
        r = await _task(client, employee_token, pid)
        assert r.status_code == 403

    async def test_nonexistent_assignee_404(self, client, manager_token):
        pid = await _project(client, manager_token)
        r = await _task(client, manager_token, pid, assignee_id=9999)
        assert r.status_code == 404

    async def test_creates_with_assignee(self, client, admin_token, manager_token, employee_token):
        eid = await _emp_id(client, employee_token)
        pid = await _project(client, manager_token)
        r = await _task(client, manager_token, pid, assignee_id=eid)
        assert r.status_code == 201
        assert r.json()["assignee_id"] == eid


class TestListTasks:
    async def test_manager_sees_all(self, client, admin_token, manager_token, employee_token):
        eid = await _emp_id(client, employee_token)
        pid = await _project(client, manager_token)
        await _task(client, manager_token, pid, title="T1", assignee_id=eid)
        await _task(client, manager_token, pid, title="T2")
        r = await client.get("/tasks", headers=auth(manager_token))
        assert r.status_code == 200
        assert r.json()["total"] == 2

    async def test_employee_sees_only_own(self, client, admin_token, manager_token, employee_token):
        eid = await _emp_id(client, employee_token)
        pid = await _project(client, manager_token)
        await _task(client, manager_token, pid, assignee_id=eid)
        await _task(client, manager_token, pid, title="Unassigned")
        r = await client.get("/tasks", headers=auth(employee_token))
        assert r.status_code == 200
        assert r.json()["total"] == 1

    async def test_filter_by_status(self, client, manager_token):
        pid = await _project(client, manager_token)
        await _task(client, manager_token, pid, title="T1")
        await _task(client, manager_token, pid, title="T2")
        r = await client.get("/tasks?status=todo", headers=auth(manager_token))
        assert r.status_code == 200
        assert r.json()["total"] == 2

    async def test_filter_by_priority(self, client, manager_token):
        pid = await _project(client, manager_token)
        await _task(client, manager_token, pid, priority="high")
        await _task(client, manager_token, pid, priority="low")
        r = await client.get("/tasks?priority=high", headers=auth(manager_token))
        assert r.status_code == 200
        assert r.json()["total"] == 1

    async def test_filter_by_assignee(self, client, admin_token, manager_token, employee_token):
        eid = await _emp_id(client, employee_token)
        pid = await _project(client, manager_token)
        await _task(client, manager_token, pid, assignee_id=eid)
        await _task(client, manager_token, pid, title="T2")
        r = await client.get(f"/tasks?assignee_id={eid}", headers=auth(manager_token))
        assert r.status_code == 200
        assert r.json()["total"] == 1

    async def test_pagination_limit(self, client, manager_token):
        pid = await _project(client, manager_token)
        for i in range(5):
            await _task(client, manager_token, pid, title=f"T{i}")
        r = await client.get("/tasks?limit=2&skip=0", headers=auth(manager_token))
        assert r.status_code == 200
        assert len(r.json()["items"]) == 2
        assert r.json()["total"] == 5

    async def test_pagination_skip(self, client, manager_token):
        pid = await _project(client, manager_token)
        for i in range(3):
            await _task(client, manager_token, pid, title=f"T{i}")
        r = await client.get("/tasks?skip=2", headers=auth(manager_token))
        assert r.status_code == 200
        assert len(r.json()["items"]) == 1


class TestGetTask:
    async def test_manager_gets_any_task(self, client, manager_token):
        pid = await _project(client, manager_token)
        tid = (await _task(client, manager_token, pid)).json()["id"]
        r = await client.get(f"/tasks/{tid}", headers=auth(manager_token))
        assert r.status_code == 200

    async def test_employee_gets_own_task(self, client, admin_token, manager_token, employee_token):
        eid = await _emp_id(client, employee_token)
        pid = await _project(client, manager_token)
        tid = (await _task(client, manager_token, pid, assignee_id=eid)).json()["id"]
        r = await client.get(f"/tasks/{tid}", headers=auth(employee_token))
        assert r.status_code == 200

    async def test_employee_cannot_get_unassigned_task(self, client, manager_token, employee_token):
        pid = await _project(client, manager_token)
        tid = (await _task(client, manager_token, pid)).json()["id"]
        r = await client.get(f"/tasks/{tid}", headers=auth(employee_token))
        assert r.status_code == 403

    async def test_not_found_404(self, client, manager_token):
        r = await client.get("/tasks/9999", headers=auth(manager_token))
        assert r.status_code == 404


class TestUpdateTask:
    async def test_manager_updates_title(self, client, manager_token):
        pid = await _project(client, manager_token)
        tid = (await _task(client, manager_token, pid)).json()["id"]
        r = await client.put(f"/tasks/{tid}", json={"title": "New Title"}, headers=auth(manager_token))
        assert r.status_code == 200
        assert r.json()["title"] == "New Title"

    async def test_manager_updates_priority(self, client, manager_token):
        pid = await _project(client, manager_token)
        tid = (await _task(client, manager_token, pid)).json()["id"]
        r = await client.put(f"/tasks/{tid}", json={"priority": "high"}, headers=auth(manager_token))
        assert r.status_code == 200
        assert r.json()["priority"] == "high"

    async def test_employee_forbidden(self, client, manager_token, employee_token):
        pid = await _project(client, manager_token)
        tid = (await _task(client, manager_token, pid)).json()["id"]
        r = await client.put(f"/tasks/{tid}", json={"title": "Hack"}, headers=auth(employee_token))
        assert r.status_code == 403

    async def test_not_found_404(self, client, manager_token):
        r = await client.put("/tasks/9999", json={"title": "X"}, headers=auth(manager_token))
        assert r.status_code == 404


class TestAssignTask:
    async def test_manager_assigns_task(self, client, admin_token, manager_token, employee_token):
        eid = await _emp_id(client, employee_token)
        pid = await _project(client, manager_token)
        tid = (await _task(client, manager_token, pid)).json()["id"]
        r = await client.patch(f"/tasks/{tid}/assign", json={"assignee_id": eid}, headers=auth(manager_token))
        assert r.status_code == 200
        assert r.json()["assignee_id"] == eid

    async def test_manager_unassigns_task(self, client, admin_token, manager_token, employee_token):
        eid = await _emp_id(client, employee_token)
        pid = await _project(client, manager_token)
        tid = (await _task(client, manager_token, pid, assignee_id=eid)).json()["id"]
        r = await client.patch(f"/tasks/{tid}/assign", json={"assignee_id": None}, headers=auth(manager_token))
        assert r.status_code == 200
        assert r.json()["assignee_id"] is None

    async def test_employee_forbidden(self, client, admin_token, manager_token, employee_token):
        eid = await _emp_id(client, employee_token)
        pid = await _project(client, manager_token)
        tid = (await _task(client, manager_token, pid)).json()["id"]
        r = await client.patch(f"/tasks/{tid}/assign", json={"assignee_id": eid}, headers=auth(employee_token))
        assert r.status_code == 403

    async def test_nonexistent_assignee_404(self, client, manager_token):
        pid = await _project(client, manager_token)
        tid = (await _task(client, manager_token, pid)).json()["id"]
        r = await client.patch(f"/tasks/{tid}/assign", json={"assignee_id": 9999}, headers=auth(manager_token))
        assert r.status_code == 404


class TestDeleteTask:
    async def test_manager_deletes_task(self, client, manager_token):
        pid = await _project(client, manager_token)
        tid = (await _task(client, manager_token, pid)).json()["id"]
        r = await client.delete(f"/tasks/{tid}", headers=auth(manager_token))
        assert r.status_code == 204

    async def test_employee_forbidden(self, client, manager_token, employee_token):
        pid = await _project(client, manager_token)
        tid = (await _task(client, manager_token, pid)).json()["id"]
        r = await client.delete(f"/tasks/{tid}", headers=auth(employee_token))
        assert r.status_code == 403

    async def test_not_found_404(self, client, manager_token):
        r = await client.delete("/tasks/9999", headers=auth(manager_token))
        assert r.status_code == 404
