"""Status transition rules, role visibility, and row-level access enforcement."""
import pytest

from tests.conftest import auth


async def _setup(client, manager_token, employee_token=None):
    """Create a project + task, optionally assigned to employee. Returns (tid, emp_id)."""
    pid_r = await client.post("/projects", json={"name": "P"}, headers=auth(manager_token))
    pid = pid_r.json()["id"]

    emp_id = None
    payload = {"title": "T", "project_id": pid, "priority": "medium"}
    if employee_token:
        emp_id = (await client.get("/auth/me", headers=auth(employee_token))).json()["id"]
        payload["assignee_id"] = emp_id

    r = await client.post("/tasks", json=payload, headers=auth(manager_token))
    return r.json()["id"], emp_id


async def _status(client, token, tid, new_status) -> int:
    r = await client.patch(f"/tasks/{tid}/status", json={"status": new_status}, headers=auth(token))
    return r.status_code


class TestStatusTransitions:
    async def test_todo_to_in_progress(self, client, manager_token):
        tid, _ = await _setup(client, manager_token)
        assert await _status(client, manager_token, tid, "in_progress") == 200

    async def test_in_progress_to_done(self, client, manager_token):
        tid, _ = await _setup(client, manager_token)
        await _status(client, manager_token, tid, "in_progress")
        assert await _status(client, manager_token, tid, "done") == 200

    async def test_todo_to_done_invalid(self, client, manager_token):
        tid, _ = await _setup(client, manager_token)
        assert await _status(client, manager_token, tid, "done") == 409

    async def test_done_to_todo_invalid(self, client, manager_token):
        tid, _ = await _setup(client, manager_token)
        await _status(client, manager_token, tid, "in_progress")
        await _status(client, manager_token, tid, "done")
        assert await _status(client, manager_token, tid, "todo") == 409

    async def test_in_progress_to_todo_invalid(self, client, manager_token):
        tid, _ = await _setup(client, manager_token)
        await _status(client, manager_token, tid, "in_progress")
        assert await _status(client, manager_token, tid, "todo") == 409

    async def test_manager_reopens_done_task(self, client, manager_token):
        tid, _ = await _setup(client, manager_token)
        await _status(client, manager_token, tid, "in_progress")
        await _status(client, manager_token, tid, "done")
        code = await _status(client, manager_token, tid, "in_progress")
        assert code == 200

    async def test_admin_reopens_done_task(self, client, admin_token, manager_token):
        tid, _ = await _setup(client, manager_token)
        await _status(client, manager_token, tid, "in_progress")
        await _status(client, manager_token, tid, "done")
        code = await _status(client, admin_token, tid, "in_progress")
        assert code == 200

    async def test_employee_cannot_reopen_done_task(self, client, admin_token, manager_token, employee_token):
        tid, _ = await _setup(client, manager_token, employee_token)
        await _status(client, manager_token, tid, "in_progress")
        await _status(client, manager_token, tid, "done")
        code = await _status(client, employee_token, tid, "in_progress")
        assert code == 403


class TestEmployeeRowLevelAccess:
    async def test_employee_advances_own_task(self, client, admin_token, manager_token, employee_token):
        tid, _ = await _setup(client, manager_token, employee_token)
        assert await _status(client, employee_token, tid, "in_progress") == 200

    async def test_employee_cannot_change_unassigned_task(self, client, manager_token, employee_token):
        tid, _ = await _setup(client, manager_token)  # no assignee
        assert await _status(client, employee_token, tid, "in_progress") == 403

    async def test_employee_cannot_change_others_task(self, client, admin_token, manager_token, employee_token):
        # Create second employee and assign task to them
        await client.post(
            "/auth/register",
            json={"username": "emp2", "email": "emp2@test.com", "password": "pass1234", "role": "employee"},
            headers=auth(admin_token),
        )
        import base64, json as _json
        token_payload = employee_token.split(".")[1]
        # Use admin to create task assigned to emp2
        emp2_r = await client.get("/users", headers=auth(admin_token))
        emp2_id = next(u["id"] for u in emp2_r.json()["items"] if u["username"] == "emp2")
        pid_r = await client.post("/projects", json={"name": "P2"}, headers=auth(manager_token))
        pid = pid_r.json()["id"]
        t_r = await client.post("/tasks", json={"title": "T2", "project_id": pid, "assignee_id": emp2_id}, headers=auth(manager_token))
        tid2 = t_r.json()["id"]
        # employee (emp1) cannot update emp2's task
        assert await _status(client, employee_token, tid2, "in_progress") == 403


class TestHealthEndpoint:
    async def test_health_ok(self, client):
        r = await client.get("/health")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"
