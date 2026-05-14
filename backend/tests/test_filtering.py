import pytest
from tests.conftest import auth

STUDENTS = [
    {"first_name": "Alice", "last_name": "Adams", "student_number": "F001", "department": "computer_science", "year_of_study": "1", "gpa": 3.8, "is_active": True},
    {"first_name": "Bob", "last_name": "Brown", "student_number": "F002", "department": "computer_science", "year_of_study": "2", "gpa": 2.5, "is_active": True},
    {"first_name": "Carol", "last_name": "Clark", "student_number": "F003", "department": "data_science", "year_of_study": "1", "gpa": 3.9, "is_active": True},
    {"first_name": "Dave", "last_name": "Davis", "student_number": "F004", "department": "mathematics", "year_of_study": "3", "gpa": 1.8, "is_active": False},
    {"first_name": "Eve", "last_name": "Evans", "student_number": "F005", "department": "data_science", "year_of_study": "2", "gpa": 3.5, "is_active": True},
    {"first_name": "Frank", "last_name": "Foster", "student_number": "F006", "department": "computer_science", "year_of_study": "3", "gpa": 3.1, "is_active": True},
    {"first_name": "Jane", "last_name": "Johnson", "student_number": "F007", "department": "engineering", "year_of_study": "4", "gpa": 2.9, "is_active": True},
]


@pytest.fixture
async def seeded(client, admin_token):
    for s in STUDENTS:
        r = await client.post("/students", json=s, headers=auth(admin_token))
        assert r.status_code == 201
    return admin_token


async def test_filter_by_department(client, seeded):
    r = await client.get("/students?department=computer_science", headers=auth(seeded))
    assert r.status_code == 200
    items = r.json()["items"]
    assert all(s["department"] == "computer_science" for s in items)
    assert len(items) == 3


async def test_filter_by_year(client, seeded):
    r = await client.get("/students?year_of_study=1", headers=auth(seeded))
    items = r.json()["items"]
    assert all(s["year_of_study"] == "1" for s in items)
    assert len(items) == 2


async def test_filter_min_gpa(client, seeded):
    r = await client.get("/students?min_gpa=3.5", headers=auth(seeded))
    items = r.json()["items"]
    assert all(s["gpa"] >= 3.5 for s in items)


async def test_filter_gpa_range(client, seeded):
    r = await client.get("/students?min_gpa=3.0&max_gpa=3.8", headers=auth(seeded))
    items = r.json()["items"]
    assert all(3.0 <= s["gpa"] <= 3.8 for s in items)


async def test_filter_is_active_false(client, seeded):
    r = await client.get("/students?is_active=false", headers=auth(seeded))
    items = r.json()["items"]
    assert all(not s["is_active"] for s in items)
    assert len(items) == 1


async def test_search_by_first_name(client, seeded):
    r = await client.get("/students?search=jane", headers=auth(seeded))
    items = r.json()["items"]
    assert len(items) == 1
    assert items[0]["first_name"] == "Jane"


async def test_search_by_last_name(client, seeded):
    r = await client.get("/students?search=adams", headers=auth(seeded))
    items = r.json()["items"]
    assert len(items) == 1


async def test_search_by_student_number(client, seeded):
    r = await client.get("/students?search=F003", headers=auth(seeded))
    items = r.json()["items"]
    assert len(items) == 1
    assert items[0]["student_number"] == "F003"


async def test_sort_by_gpa_desc(client, seeded):
    r = await client.get("/students?sort_by=gpa&order=desc", headers=auth(seeded))
    items = r.json()["items"]
    gpas = [s["gpa"] for s in items]
    assert gpas == sorted(gpas, reverse=True)


async def test_sort_by_last_name_asc(client, seeded):
    r = await client.get("/students?sort_by=last_name&order=asc", headers=auth(seeded))
    items = r.json()["items"]
    names = [s["last_name"] for s in items]
    assert names == sorted(names)


async def test_pagination(client, seeded):
    r = await client.get("/students?limit=3&skip=0", headers=auth(seeded))
    body = r.json()
    assert len(body["items"]) == 3
    assert body["total"] == 7


async def test_pagination_skip(client, seeded):
    r = await client.get("/students?limit=3&skip=5", headers=auth(seeded))
    body = r.json()
    assert len(body["items"]) == 2  # 7 - 5 = 2


async def test_limit_over_100_422(client, admin_token):
    r = await client.get("/students?limit=101", headers=auth(admin_token))
    assert r.status_code == 422


async def test_combined_filter(client, seeded):
    r = await client.get(
        "/students?department=computer_science&min_gpa=3.0&sort_by=last_name",
        headers=auth(seeded),
    )
    items = r.json()["items"]
    assert all(s["department"] == "computer_science" for s in items)
    assert all(s["gpa"] >= 3.0 for s in items)
