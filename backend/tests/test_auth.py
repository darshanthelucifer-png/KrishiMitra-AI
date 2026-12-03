from fastapi import status
from fastapi.testclient import TestClient


def test_register_success(client: TestClient):
    payload = {
        "phone": "9845012345",
        "password": "strongPassword123",
    }
    response = client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == status.HTTP_201_CREATED
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_register_duplicate_phone(client: TestClient):
    payload = {
        "phone": "9845099999",
        "password": "strongPassword123",
    }
    # First registration
    res1 = client.post("/api/v1/auth/register", json=payload)
    assert res1.status_code == status.HTTP_201_CREATED

    # Duplicate registration attempt
    res2 = client.post("/api/v1/auth/register", json=payload)
    assert res2.status_code == status.HTTP_400_BAD_REQUEST
    assert "already registered" in res2.json()["detail"]


def test_login_success(client: TestClient):
    phone = "9112233445"
    password = "correctPassword"
    client.post("/api/v1/auth/register", json={"phone": phone, "password": password})

    login_res = client.post("/api/v1/auth/login", json={"phone": phone, "password": password})
    assert login_res.status_code == status.HTTP_200_OK
    data = login_res.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


def test_login_wrong_password(client: TestClient):
    phone = "9112233446"
    client.post("/api/v1/auth/register", json={"phone": phone, "password": "correctPassword"})

    login_res = client.post("/api/v1/auth/login", json={"phone": phone, "password": "wrongPassword"})
    assert login_res.status_code == status.HTTP_401_UNAUTHORIZED
    assert "Invalid phone number or password" in login_res.json()["detail"]


def test_login_unregistered_phone(client: TestClient):
    login_res = client.post(
        "/api/v1/auth/login",
        json={"phone": "9000000000", "password": "somePassword"},
    )
    assert login_res.status_code == status.HTTP_401_UNAUTHORIZED


def test_get_current_user_me_success(client: TestClient, test_user: dict):
    response = client.get("/api/v1/auth/me", headers=test_user["headers"])
    assert response.status_code == status.HTTP_200_OK
    data = response.json()
    assert data["phone"] == test_user["phone"]
    assert "id" in data


def test_get_current_user_me_unauthorized_missing_token(anon_client: TestClient):
    response = anon_client.get("/api/v1/auth/me")
    assert response.status_code == status.HTTP_401_UNAUTHORIZED


def test_get_current_user_me_invalid_token(client: TestClient):
    headers = {"Authorization": "Bearer invalid.token.value"}
    response = client.get("/api/v1/auth/me", headers=headers)
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
