from tests.conftest import _login, _register, auth


async def test_first_register_is_admin(client):
    r = await _register(client, "firstuser")
    assert r.status_code == 201
    assert r.json()["role"] == "admin"


async def test_second_register_is_student(client):
    await _register(client, "firstuser")
    r = await _register(client, "seconduser")
    assert r.status_code == 201
    assert r.json()["role"] == "student"


async def test_register_duplicate_username_409(client):
    await _register(client, "dupuser")
    r = await _register(client, "dupuser")
    assert r.status_code == 409


async def test_register_duplicate_email_409(client):
    await _register(client, "user1")
    r = await client.post("/auth/register", json={
        "username": "user2", "email": "user1@test.com", "password": "pass1234",
    })
    assert r.status_code == 409


async def test_register_weak_password_422(client):
    r = await client.post("/auth/register", json={
        "username": "weakpass", "email": "weak@test.com", "password": "short",
    })
    assert r.status_code == 422


async def test_register_short_username_422(client):
    r = await client.post("/auth/register", json={
        "username": "ab", "email": "short@test.com", "password": "validpass123",
    })
    assert r.status_code == 422


async def test_login_success_returns_token(client):
    await _register(client, "loginuser")
    r = await client.post("/auth/login", data={"username": "loginuser", "password": "pass1234"})
    assert r.status_code == 200
    assert "access_token" in r.json()
    assert r.json()["token_type"] == "bearer"


async def test_login_wrong_password_401(client):
    await _register(client, "wrongpass")
    r = await client.post("/auth/login", data={"username": "wrongpass", "password": "badpassword"})
    assert r.status_code == 401


async def test_login_nonexistent_user_401(client):
    r = await client.post("/auth/login", data={"username": "nobody", "password": "pass1234"})
    assert r.status_code == 401


async def test_me_valid_token(client):
    await _register(client, "meuser")
    token = await _login(client, "meuser")
    r = await client.get("/auth/me", headers=auth(token))
    assert r.status_code == 200
    assert r.json()["username"] == "meuser"


async def test_me_no_token_401(client):
    r = await client.get("/auth/me")
    assert r.status_code == 401


async def test_me_malformed_token_401(client):
    r = await client.get("/auth/me", headers={"Authorization": "Bearer notavalidtoken"})
    assert r.status_code == 401


async def test_response_no_password_field(client):
    r = await _register(client, "safeuser")
    assert "hashed_password" not in r.json()
    assert "password" not in r.json()
