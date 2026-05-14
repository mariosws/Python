from tests.conftest import auth


_BASE_PAYLOAD = {
    "first_name": "Alice",
    "last_name": "Smith",
    "student_number": "ST9900001",
    "department": "computer_science",
    "year_of_study": "1",
    "gpa": 3.2,
}


async def _create(client, token, **overrides):
    payload = {**_BASE_PAYLOAD, **overrides}
    return await client.post("/students", json=payload, headers=auth(token))


async def test_admin_creates_student(client, admin_token):
    r = await _create(client, admin_token)
    assert r.status_code == 201
    body = r.json()
    assert body["student_number"] == "ST9900001"
    assert body["first_name"] == "Alice"


async def test_student_cannot_create(client, student_token):
    r = await _create(client, student_token)
    assert r.status_code == 403


async def test_admin_lists_students(client, admin_token, linked_student):
    r = await client.get("/students", headers=auth(admin_token))
    assert r.status_code == 200
    assert r.json()["total"] >= 1


async def test_student_cannot_list(client, student_token):
    r = await client.get("/students", headers=auth(student_token))
    assert r.status_code == 403


async def test_get_student_by_id_admin(client, admin_token, linked_student):
    r = await client.get(f"/students/{linked_student['id']}", headers=auth(admin_token))
    assert r.status_code == 200
    assert r.json()["id"] == linked_student["id"]


async def test_student_can_get_own_profile_by_id(client, student_token, linked_student):
    r = await client.get(f"/students/{linked_student['id']}", headers=auth(student_token))
    assert r.status_code == 200


async def test_student_cannot_get_other_profile(client, admin_token, student_token):
    r = await _create(client, admin_token, student_number="ST9900099")
    other_id = r.json()["id"]
    r2 = await client.get(f"/students/{other_id}", headers=auth(student_token))
    assert r2.status_code == 403


async def test_get_nonexistent_student_404(client, admin_token):
    r = await client.get("/students/9999", headers=auth(admin_token))
    assert r.status_code == 404


async def test_get_my_profile(client, student_token, linked_student):
    r = await client.get("/students/me", headers=auth(student_token))
    assert r.status_code == 200
    assert r.json()["student_number"] == linked_student["student_number"]


async def test_admin_full_update(client, admin_token, linked_student):
    r = await client.put(
        f"/students/{linked_student['id']}",
        json={"gpa": 3.9, "year_of_study": "3"},
        headers=auth(admin_token),
    )
    assert r.status_code == 200
    assert r.json()["gpa"] == 3.9


async def test_student_self_update_phone(client, student_token, linked_student):
    r = await client.patch("/students/me", json={"phone": "+1-555-9999"}, headers=auth(student_token))
    assert r.status_code == 200
    assert r.json()["phone"] == "+1-555-9999"


async def test_student_self_update_gpa_rejected_422(client, student_token, linked_student):
    r = await client.patch("/students/me", json={"gpa": 4.0}, headers=auth(student_token))
    assert r.status_code == 422


async def test_admin_delete_student(client, admin_token):
    r = await _create(client, admin_token, student_number="ST_DEL001")
    sid = r.json()["id"]
    rd = await client.delete(f"/students/{sid}", headers=auth(admin_token))
    assert rd.status_code == 204
    r2 = await client.get(f"/students/{sid}", headers=auth(admin_token))
    assert r2.status_code == 404


async def test_student_cannot_delete(client, student_token, linked_student):
    r = await client.delete(f"/students/{linked_student['id']}", headers=auth(student_token))
    assert r.status_code == 403


async def test_duplicate_student_number_409(client, admin_token):
    await _create(client, admin_token, student_number="ST_DUP001")
    r = await _create(client, admin_token, student_number="ST_DUP001")
    assert r.status_code == 409


async def test_invalid_gpa_422(client, admin_token):
    r = await _create(client, admin_token, student_number="ST_GPA001", gpa=5.0)
    assert r.status_code == 422


async def test_invalid_year_422(client, admin_token):
    r = await _create(client, admin_token, student_number="ST_YEAR001", year_of_study="5")
    assert r.status_code == 422
