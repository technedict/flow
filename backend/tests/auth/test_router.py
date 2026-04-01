import pytest
from app.modules.auth.service import AuthService


@pytest.mark.asyncio
async def test_unauthenticated_request_returns_401(client):
    response = await client.get("/api/v1/auth/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_authenticated_request_returns_user(client, db):
    service = AuthService(db)
    user = await service.register(
        email="me@example.com", password="Strong1pass", name="Me"
    )
    tokens = await service.login(email="me@example.com", password="Strong1pass")

    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert response.status_code == 200
    assert response.json()["email"] == "me@example.com"


@pytest.mark.asyncio
async def test_register_endpoint(client):
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": "new@test.com", "password": "Strong1pass", "name": "New"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "new@test.com"
    assert data["name"] == "New"
    assert "id" in data
    assert "password_hash" not in data


@pytest.mark.asyncio
async def test_register_duplicate_returns_409(client):
    payload = {"email": "dup@test.com", "password": "Strong1pass", "name": "Dup"}
    await client.post("/api/v1/auth/register", json=payload)
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_login_endpoint(client):
    await client.post(
        "/api/v1/auth/register",
        json={"email": "login@test.com", "password": "Strong1pass", "name": "L"},
    )
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "login@test.com", "password": "Strong1pass"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data


@pytest.mark.asyncio
async def test_login_wrong_password_returns_401(client):
    await client.post(
        "/api/v1/auth/register",
        json={"email": "wrong@test.com", "password": "Strong1pass", "name": "W"},
    )
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "wrong@test.com", "password": "BadPass123"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_endpoint(client):
    await client.post(
        "/api/v1/auth/register",
        json={"email": "refresh@test.com", "password": "Strong1pass", "name": "R"},
    )
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "refresh@test.com", "password": "Strong1pass"},
    )
    refresh_token = login_resp.json()["refresh_token"]

    response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert response.status_code == 200
    assert "access_token" in response.json()
