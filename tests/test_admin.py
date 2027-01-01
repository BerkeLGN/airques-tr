import os
import pytest
from faker import Faker
from fastapi.testclient import TestClient
from dotenv import load_dotenv
from app.main import app

load_dotenv() 

fake = Faker("tr_TR")

ADMIN_USER = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASS = os.getenv("ADMIN_PASSWORD", "admin")


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def login(client, username: str, password: str):
    return client.post(
        "/api/admin/login",
        json={"username": username, "password": password},
    )


def test_pages_load(client):
    assert client.get("/").status_code == 200
    assert client.get("/admin").status_code == 200


@pytest.mark.parametrize(
    "method,path",
    [
        ("GET", "/api/admin/stats"),
        ("GET", "/api/admin/metrics"),
        ("POST", "/api/admin/cache/clear"),
    ],
)
def test_admin_endpoints_require_auth(client, method, path):
    res = client.request(method, path)
    assert res.status_code in (401, 403)


def test_admin_login_and_access(client):
    res = login(client, ADMIN_USER, ADMIN_PASS)
    assert res.status_code == 200
    token = res.json().get("access_token")
    assert token

    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/api/admin/stats", headers=headers).status_code == 200
    assert client.get("/api/admin/metrics", headers=headers).status_code == 200
    assert client.post("/api/admin/cache/clear", headers=headers).status_code == 200


@pytest.mark.parametrize(
    "payload",
    [
        "' OR '1'='1",
        "' OR 1=1 --",
        "admin' --",
        "'; DROP TABLE predictions; --",
    ],
)
def test_login_sql_injection(client, payload):
    res = login(client, payload, payload)
    assert res.status_code in (400, 401, 422)


def test_faker_synthetic_invalid_users(client):
    for _ in range(5):
        fake_user = fake.user_name()
        fake_pass = fake.password(length=12)
        res = login(client, fake_user, fake_pass)
        assert res.status_code in (400, 401, 422)