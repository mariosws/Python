from tests.conftest import _register, auth


async def _me(client, token) -> dict:
    return (await client.get("/auth/me", headers=auth(token))).json()


async def test_admin_can_list_users(client, admin_token):
    r = await client.get("/users", headers=auth(admin_token))
    assert r.status_code == 200
    assert "items" in r.json()
    assert r.json()["total"] >= 1


async def test_student_cannot_list_users(client, student_token):
    r = await client.get("/users", headers=auth(student_token))
    assert r.status_code == 403


async def test_admin_can_get_any_user(client, admin_token, student_token):
    stu = await _me(client, student_token)
    r = await client.get(f"/users/{stu['id']}", headers=auth(admin_token))
    assert r.status_code == 200


async def test_student_can_get_self(client, student_token):
    me = await _me(client, student_token)
    r = await client.get(f"/users/{me['id']}", headers=auth(student_token))
    assert r.status_code == 200


async def test_student_cannot_get_other(client, admin_token, student_token):
    admin = await _me(client, admin_token)
    r = await client.get(f"/users/{admin['id']}", headers=auth(student_token))
    assert r.status_code == 403


async def test_get_user_not_found(client, admin_token):
    r = await client.get("/users/9999", headers=auth(admin_token))
    assert r.status_code == 404


async def test_update_own_email(client, student_token):
    r = await client.patch("/users/me", json={"email": "new@test.com"}, headers=auth(student_token))
    assert r.status_code == 200
    assert r.json()["email"] == "new@test.com"


async def test_update_own_password(client, student_token):
    r = await client.patch("/users/me", json={"password": "newpass9999"}, headers=auth(student_token))
    assert r.status_code == 200


async def test_admin_delete_user(client, admin_token, student_token):
    stu = await _me(client, student_token)
    r = await client.delete(f"/users/{stu['id']}", headers=auth(admin_token))
    assert r.status_code == 204
    r2 = await client.get(f"/users/{stu['id']}", headers=auth(admin_token))
    assert r2.status_code == 404


async def test_student_cannot_delete_user(client, admin_token, student_token):
    admin = await _me(client, admin_token)
    r = await client.delete(f"/users/{admin['id']}", headers=auth(student_token))
    assert r.status_code == 403
