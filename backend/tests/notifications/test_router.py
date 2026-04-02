import pytest


async def _auth_headers(client, email="n@test.com", name="N"):
    await client.post("/api/v1/auth/register", json={"email": email, "password": "Strong1pass", "name": name})
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": "Strong1pass"})
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.mark.asyncio
async def test_list_notifications_empty(client):
    headers = await _auth_headers(client)
    resp = await client.get("/api/v1/notifications", headers=headers)
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_unread_count_zero(client):
    headers = await _auth_headers(client)
    resp = await client.get("/api/v1/notifications/count", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["count"] == 0


@pytest.mark.asyncio
async def test_mark_all_read(client):
    headers = await _auth_headers(client)
    resp = await client.post("/api/v1/notifications/read-all", headers=headers)
    assert resp.status_code == 200
