import pytest


async def _auth_headers(client, email="f@test.com", name="F"):
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Strong1pass", "name": name},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Strong1pass"},
    )
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


async def _create_team(client, headers):
    resp = await client.post("/api/v1/teams", json={"name": "FlowTeam"}, headers=headers)
    return resp.json()["id"]


@pytest.mark.asyncio
async def test_create_flow_blank(client):
    headers = await _auth_headers(client)
    team_id = await _create_team(client, headers)
    resp = await client.post(
        f"/api/v1/teams/{team_id}/flows",
        json={"name": "My Flow"},
        headers=headers,
    )
    assert resp.status_code == 201
    assert resp.json()["name"] == "My Flow"


@pytest.mark.asyncio
async def test_create_flow_with_template(client):
    headers = await _auth_headers(client)
    team_id = await _create_team(client, headers)
    resp = await client.post(
        f"/api/v1/teams/{team_id}/flows",
        json={"name": "Simple Flow", "template": "simple"},
        headers=headers,
    )
    assert resp.status_code == 201
    flow_id = resp.json()["id"]

    detail = await client.get(f"/api/v1/flows/{flow_id}", headers=headers)
    assert detail.status_code == 200
    assert len(detail.json()["states"]) == 3
    assert len(detail.json()["transitions"]) == 2


@pytest.mark.asyncio
async def test_list_team_flows(client):
    headers = await _auth_headers(client)
    team_id = await _create_team(client, headers)
    await client.post(f"/api/v1/teams/{team_id}/flows", json={"name": "A"}, headers=headers)
    await client.post(f"/api/v1/teams/{team_id}/flows", json={"name": "B"}, headers=headers)
    resp = await client.get(f"/api/v1/teams/{team_id}/flows", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 2


@pytest.mark.asyncio
async def test_update_flow(client):
    headers = await _auth_headers(client)
    team_id = await _create_team(client, headers)
    create_resp = await client.post(
        f"/api/v1/teams/{team_id}/flows", json={"name": "Old"}, headers=headers
    )
    flow_id = create_resp.json()["id"]
    resp = await client.put(
        f"/api/v1/flows/{flow_id}",
        json={"name": "New", "canvas_layout": {"zoom": 2}},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "New"


@pytest.mark.asyncio
async def test_add_state(client):
    headers = await _auth_headers(client)
    team_id = await _create_team(client, headers)
    create_resp = await client.post(
        f"/api/v1/teams/{team_id}/flows", json={"name": "F"}, headers=headers
    )
    flow_id = create_resp.json()["id"]
    resp = await client.post(
        f"/api/v1/flows/{flow_id}/states",
        json={"name": "Test", "shape": "rectangle", "color": "#000", "position_x": 0, "position_y": 0, "is_start": True, "is_end": False},
        headers=headers,
    )
    assert resp.status_code == 201
    assert resp.json()["name"] == "Test"


@pytest.mark.asyncio
async def test_add_transition(client):
    headers = await _auth_headers(client)
    team_id = await _create_team(client, headers)
    create_resp = await client.post(
        f"/api/v1/teams/{team_id}/flows",
        json={"name": "F", "template": "simple"},
        headers=headers,
    )
    flow_id = create_resp.json()["id"]
    detail = await client.get(f"/api/v1/flows/{flow_id}", headers=headers)
    states = detail.json()["states"]

    resp = await client.post(
        f"/api/v1/flows/{flow_id}/transitions",
        json={"from_state_id": states[1]["id"], "to_state_id": states[0]["id"], "label": "Reject"},
        headers=headers,
    )
    assert resp.status_code == 201
    assert resp.json()["label"] == "Reject"


@pytest.mark.asyncio
async def test_delete_state(client):
    headers = await _auth_headers(client)
    team_id = await _create_team(client, headers)
    create_resp = await client.post(
        f"/api/v1/teams/{team_id}/flows", json={"name": "F"}, headers=headers
    )
    flow_id = create_resp.json()["id"]
    state_resp = await client.post(
        f"/api/v1/flows/{flow_id}/states",
        json={"name": "Temp", "shape": "circle", "color": "#000", "position_x": 0, "position_y": 0, "is_start": False, "is_end": False},
        headers=headers,
    )
    state_id = state_resp.json()["id"]
    resp = await client.delete(f"/api/v1/flows/{flow_id}/states/{state_id}", headers=headers)
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_clone_flow(client):
    headers = await _auth_headers(client)
    team_id = await _create_team(client, headers)
    create_resp = await client.post(
        f"/api/v1/teams/{team_id}/flows",
        json={"name": "Original", "template": "simple"},
        headers=headers,
    )
    flow_id = create_resp.json()["id"]
    resp = await client.post(f"/api/v1/flows/{flow_id}/clone", headers=headers)
    assert resp.status_code == 201
    assert resp.json()["name"] == "Original (copy)"


@pytest.mark.asyncio
async def test_non_member_cannot_access_flows(client):
    headers_owner = await _auth_headers(client, email="own@test.com", name="Owner")
    headers_other = await _auth_headers(client, email="other@test.com", name="Other")
    team_id = await _create_team(client, headers_owner)

    resp = await client.get(f"/api/v1/teams/{team_id}/flows", headers=headers_other)
    assert resp.status_code == 403
