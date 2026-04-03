import pytest


async def _auth_headers(client, email="ir@test.com", name="IR"):
    await client.post("/api/v1/auth/register", json={"email": email, "password": "Strong1pass", "name": name})
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": "Strong1pass"})
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


async def _create_team(client, headers):
    resp = await client.post("/api/v1/teams", json={"name": "IntTeam"}, headers=headers)
    return resp.json()["id"]


@pytest.mark.asyncio
async def test_connect_integration(client):
    headers = await _auth_headers(client)
    team_id = await _create_team(client, headers)
    resp = await client.post(
        f"/api/v1/teams/{team_id}/integrations",
        json={"provider": "slack", "config": {"bot_token": "xoxb-test", "channel_id": "C123"}},
        headers=headers,
    )
    assert resp.status_code == 201
    assert resp.json()["provider"] == "slack"


@pytest.mark.asyncio
async def test_list_integrations(client):
    headers = await _auth_headers(client, email="li@test.com")
    team_id = await _create_team(client, headers)
    await client.post(f"/api/v1/teams/{team_id}/integrations", json={"provider": "slack", "config": {}}, headers=headers)
    resp = await client.get(f"/api/v1/teams/{team_id}/integrations", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 1


@pytest.mark.asyncio
async def test_disconnect_integration(client):
    headers = await _auth_headers(client, email="di@test.com")
    team_id = await _create_team(client, headers)
    create_resp = await client.post(f"/api/v1/teams/{team_id}/integrations", json={"provider": "notion", "config": {}}, headers=headers)
    int_id = create_resp.json()["id"]
    resp = await client.delete(f"/api/v1/integrations/{int_id}", headers=headers)
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_create_webhook(client):
    headers = await _auth_headers(client, email="cw@test.com")
    team_id = await _create_team(client, headers)
    resp = await client.post(
        f"/api/v1/teams/{team_id}/webhooks",
        json={"url": "https://example.com/hook", "events": ["task.created"]},
        headers=headers,
    )
    assert resp.status_code == 201
    assert resp.json()["url"] == "https://example.com/hook"


@pytest.mark.asyncio
async def test_list_webhooks(client):
    headers = await _auth_headers(client, email="lw@test.com")
    team_id = await _create_team(client, headers)
    await client.post(f"/api/v1/teams/{team_id}/webhooks", json={"url": "https://a.com", "events": ["task.created"]}, headers=headers)
    resp = await client.get(f"/api/v1/teams/{team_id}/webhooks", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 1


@pytest.mark.asyncio
async def test_generate_api_key(client):
    headers = await _auth_headers(client, email="gk@test.com")
    team_id = await _create_team(client, headers)
    resp = await client.post(
        f"/api/v1/teams/{team_id}/api-keys",
        json={"name": "Test Key", "scope": "read_write"},
        headers=headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert "key" in data
    assert data["key"].startswith("flow_")
    assert data["key_prefix"].startswith("flow_")


@pytest.mark.asyncio
async def test_list_api_keys(client):
    headers = await _auth_headers(client, email="lk@test.com")
    team_id = await _create_team(client, headers)
    await client.post(f"/api/v1/teams/{team_id}/api-keys", json={"name": "K1"}, headers=headers)
    resp = await client.get(f"/api/v1/teams/{team_id}/api-keys", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    # Should NOT include the raw key
    assert "key" not in resp.json()[0] or resp.json()[0].get("key") is None


@pytest.mark.asyncio
async def test_revoke_api_key(client):
    headers = await _auth_headers(client, email="rk@test.com")
    team_id = await _create_team(client, headers)
    create_resp = await client.post(f"/api/v1/teams/{team_id}/api-keys", json={"name": "Revoke"}, headers=headers)
    key_id = create_resp.json()["id"]
    resp = await client.delete(f"/api/v1/api-keys/{key_id}", headers=headers)
    assert resp.status_code == 204
