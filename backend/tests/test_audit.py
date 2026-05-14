from tests.conftest import auth

_STUDENT = {
    "first_name": "Test",
    "last_name": "Audit",
    "student_number": "AUD001",
    "department": "computer_science",
    "year_of_study": "2",
    "gpa": 3.0,
}


async def test_create_writes_audit_row(client, admin_token):
    r = await client.post("/students", json=_STUDENT, headers=auth(admin_token))
    assert r.status_code == 201
    sid = r.json()["id"]

    logs_r = await client.get(f"/audit-logs?entity_id={sid}&entity_type=student", headers=auth(admin_token))
    assert logs_r.status_code == 200
    items = logs_r.json()["items"]
    assert len(items) == 1
    assert items[0]["action"] == "create"


async def test_update_writes_audit_row(client, admin_token):
    r = await client.post("/students", json={**_STUDENT, "student_number": "AUD002"}, headers=auth(admin_token))
    sid = r.json()["id"]

    await client.put(f"/students/{sid}", json={"gpa": 3.9}, headers=auth(admin_token))

    logs_r = await client.get(f"/audit-logs?entity_id={sid}&entity_type=student&action=update", headers=auth(admin_token))
    items = logs_r.json()["items"]
    assert len(items) == 1
    changes = items[0]["changes"]
    assert "gpa" in changes
    assert changes["gpa"]["new"] == 3.9


async def test_noop_update_no_audit_row(client, admin_token):
    r = await client.post("/students", json={**_STUDENT, "student_number": "AUD003"}, headers=auth(admin_token))
    sid = r.json()["id"]

    await client.put(f"/students/{sid}", json={"gpa": 3.0}, headers=auth(admin_token))

    logs_r = await client.get(f"/audit-logs?entity_id={sid}&entity_type=student&action=update", headers=auth(admin_token))
    assert len(logs_r.json()["items"]) == 0


async def test_delete_writes_audit_row(client, admin_token):
    r = await client.post("/students", json={**_STUDENT, "student_number": "AUD004"}, headers=auth(admin_token))
    sid = r.json()["id"]

    await client.delete(f"/students/{sid}", headers=auth(admin_token))

    logs_r = await client.get(f"/audit-logs?entity_id={sid}&entity_type=student&action=delete", headers=auth(admin_token))
    items = logs_r.json()["items"]
    assert len(items) == 1
    assert "deleted" in items[0]["changes"]


async def test_audit_student_history_endpoint(client, admin_token):
    r = await client.post("/students", json={**_STUDENT, "student_number": "AUD005"}, headers=auth(admin_token))
    sid = r.json()["id"]
    await client.put(f"/students/{sid}", json={"gpa": 3.5}, headers=auth(admin_token))

    logs_r = await client.get(f"/audit-logs/students/{sid}", headers=auth(admin_token))
    assert logs_r.status_code == 200
    actions = [item["action"] for item in logs_r.json()["items"]]
    assert "create" in actions
    assert "update" in actions


async def test_student_cannot_view_audit_logs(client, student_token):
    r = await client.get("/audit-logs", headers=auth(student_token))
    assert r.status_code == 403
