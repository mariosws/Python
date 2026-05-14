from tests.conftest import auth, _register, _login

_STUDENT_A = {
    "first_name": "StudentA",
    "last_name": "Test",
    "student_number": "ACC001",
    "department": "computer_science",
    "year_of_study": "1",
    "gpa": 3.0,
}

_STUDENT_B = {
    "first_name": "StudentB",
    "last_name": "Other",
    "student_number": "ACC002",
    "department": "mathematics",
    "year_of_study": "2",
    "gpa": 2.8,
}


async def test_two_students_cannot_read_each_other(client, admin_token):
    await _register(client, "student_a")
    token_a = await _login(client, "student_a")
    me_a = (await client.get("/auth/me", headers=auth(token_a))).json()

    await _register(client, "student_b")
    token_b = await _login(client, "student_b")
    me_b = (await client.get("/auth/me", headers=auth(token_b))).json()

    r_sa = await client.post("/students", json={**_STUDENT_A, "user_id": me_a["id"]}, headers=auth(admin_token))
    r_sb = await client.post("/students", json={**_STUDENT_B, "user_id": me_b["id"]}, headers=auth(admin_token))
    sid_a = r_sa.json()["id"]
    sid_b = r_sb.json()["id"]

    assert (await client.get(f"/students/{sid_a}", headers=auth(token_b))).status_code == 403
    assert (await client.get(f"/students/{sid_b}", headers=auth(token_a))).status_code == 403

    assert (await client.get(f"/students/{sid_a}", headers=auth(token_a))).status_code == 200
    assert (await client.get(f"/students/{sid_b}", headers=auth(token_b))).status_code == 200


async def test_student_self_update_only_changes_allowed_fields(client, admin_token, student_token, linked_student):
    original_gpa = linked_student["gpa"]
    await client.patch("/students/me", json={"phone": "+1-555-1234"}, headers=auth(student_token))
    r = await client.get(f"/students/{linked_student['id']}", headers=auth(admin_token))
    assert r.json()["gpa"] == original_gpa
    assert r.json()["phone"] == "+1-555-1234"


async def test_student_cannot_send_gpa_in_self_update(client, student_token, linked_student):
    r = await client.patch("/students/me", json={"gpa": 4.0}, headers=auth(student_token))
    assert r.status_code == 422


async def test_student_cannot_send_department_in_self_update(client, student_token, linked_student):
    r = await client.patch("/students/me", json={"department": "physics"}, headers=auth(student_token))
    assert r.status_code == 422


async def test_duplicate_student_number_409(client, admin_token):
    await client.post("/students", json=_STUDENT_A, headers=auth(admin_token))
    r = await client.post("/students", json={**_STUDENT_A, "first_name": "Other"}, headers=auth(admin_token))
    assert r.status_code == 409


async def test_gpa_too_high_422(client, admin_token):
    r = await client.post("/students", json={**_STUDENT_A, "student_number": "ACC_OVER", "gpa": 4.5}, headers=auth(admin_token))
    assert r.status_code == 422


async def test_gpa_negative_422(client, admin_token):
    r = await client.post("/students", json={**_STUDENT_A, "student_number": "ACC_NEG", "gpa": -0.1}, headers=auth(admin_token))
    assert r.status_code == 422


async def test_invalid_year_422(client, admin_token):
    r = await client.post("/students", json={**_STUDENT_A, "student_number": "ACC_YR", "year_of_study": "5"}, headers=auth(admin_token))
    assert r.status_code == 422


async def test_student_cannot_escalate_role(client, student_token):
    r = await client.patch("/users/me", json={"role": "admin"}, headers=auth(student_token))
    # role is not in UserUpdate schema — silently ignored (extra='ignore') or 422
    # either way role must not change
    me = (await client.get("/auth/me", headers=auth(student_token))).json()
    assert me["role"] == "student"
