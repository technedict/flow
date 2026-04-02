import pytest


async def _auth_headers(client, email="tr@test.com", name="TR"):
    await client.post("/api/v1/auth/register", json={"email": email, "password": "Strong1pass", "name": name})
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": "Strong1pass"})
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


async def _create_team_and_flow(client, headers):
    team_resp = await client.post("/api/v1/teams", json={"name": "TaskTeam"}, headers=headers)
    team_id = team_resp.json()["id"]
    flow_resp = await client.post(
        f"/api/v1/teams/{team_id}/flows",
        json={"name": "TF", "template": "simple"},
        headers=headers,
    )
    flow_id = flow_resp.json()["id"]
    detail = await client.get(f"/api/v1/flows/{flow_id}", headers=headers)
    states = detail.json()["states"]
    return team_id, flow_id, states


@pytest.mark.asyncio
async def test_create_task(client):
    headers = await _auth_headers(client)
    team_id, flow_id, states = await _create_team_and_flow(client, headers)

    resp = await client.post(
        f"/api/v1/flows/{flow_id}/tasks",
        json={"title": "My task"},
        headers=headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "My task"
    assert data["current_state_id"] == states[0]["id"]


@pytest.mark.asyncio
async def test_list_tasks(client):
    headers = await _auth_headers(client, email="list@test.com", name="List")
    _, flow_id, _ = await _create_team_and_flow(client, headers)

    await client.post(f"/api/v1/flows/{flow_id}/tasks", json={"title": "A"}, headers=headers)
    await client.post(f"/api/v1/flows/{flow_id}/tasks", json={"title": "B"}, headers=headers)

    resp = await client.get(f"/api/v1/flows/{flow_id}/tasks", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 2


@pytest.mark.asyncio
async def test_get_task_detail(client):
    headers = await _auth_headers(client, email="detail@test.com", name="Detail")
    _, flow_id, _ = await _create_team_and_flow(client, headers)

    create_resp = await client.post(f"/api/v1/flows/{flow_id}/tasks", json={"title": "Detail"}, headers=headers)
    task_id = create_resp.json()["id"]

    resp = await client.get(f"/api/v1/tasks/{task_id}", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["title"] == "Detail"


@pytest.mark.asyncio
async def test_transition_task(client):
    headers = await _auth_headers(client, email="trans@test.com", name="Trans")
    _, flow_id, states = await _create_team_and_flow(client, headers)

    create_resp = await client.post(f"/api/v1/flows/{flow_id}/tasks", json={"title": "Trans"}, headers=headers)
    task_id = create_resp.json()["id"]

    resp = await client.post(
        f"/api/v1/tasks/{task_id}/transition",
        json={"to_state_id": states[1]["id"], "comment": "Starting"},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["current_state_id"] == states[1]["id"]


@pytest.mark.asyncio
async def test_transition_invalid(client):
    headers = await _auth_headers(client, email="tinv@test.com", name="TInv")
    _, flow_id, states = await _create_team_and_flow(client, headers)

    create_resp = await client.post(f"/api/v1/flows/{flow_id}/tasks", json={"title": "T"}, headers=headers)
    task_id = create_resp.json()["id"]

    # Try direct To Do → Done (skipping In Progress)
    resp = await client.post(
        f"/api/v1/tasks/{task_id}/transition",
        json={"to_state_id": states[2]["id"]},
        headers=headers,
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == "INVALID_TRANSITION"


@pytest.mark.asyncio
async def test_assign_task(client):
    headers = await _auth_headers(client, email="assign@test.com", name="Assign")
    _, flow_id, _ = await _create_team_and_flow(client, headers)

    create_resp = await client.post(f"/api/v1/flows/{flow_id}/tasks", json={"title": "A"}, headers=headers)
    task_id = create_resp.json()["id"]

    # Get user id
    me_resp = await client.get("/api/v1/auth/me", headers=headers)
    user_id = me_resp.json()["id"]

    resp = await client.post(
        f"/api/v1/tasks/{task_id}/assign",
        json={"user_id": user_id},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["assigned_to"] == user_id


@pytest.mark.asyncio
async def test_claim_task(client):
    headers = await _auth_headers(client, email="claim@test.com", name="Claim")
    _, flow_id, _ = await _create_team_and_flow(client, headers)

    create_resp = await client.post(f"/api/v1/flows/{flow_id}/tasks", json={"title": "C"}, headers=headers)
    task_id = create_resp.json()["id"]

    resp = await client.post(f"/api/v1/tasks/{task_id}/claim", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["assigned_to"] is not None


@pytest.mark.asyncio
async def test_get_task_history(client):
    headers = await _auth_headers(client, email="hist@test.com", name="Hist")
    _, flow_id, states = await _create_team_and_flow(client, headers)

    create_resp = await client.post(f"/api/v1/flows/{flow_id}/tasks", json={"title": "H"}, headers=headers)
    task_id = create_resp.json()["id"]

    await client.post(
        f"/api/v1/tasks/{task_id}/transition",
        json={"to_state_id": states[1]["id"]},
        headers=headers,
    )

    resp = await client.get(f"/api/v1/tasks/{task_id}/history", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 1


@pytest.mark.asyncio
async def test_update_task(client):
    headers = await _auth_headers(client, email="upd@test.com", name="Upd")
    _, flow_id, _ = await _create_team_and_flow(client, headers)

    create_resp = await client.post(f"/api/v1/flows/{flow_id}/tasks", json={"title": "Old"}, headers=headers)
    task_id = create_resp.json()["id"]

    resp = await client.patch(
        f"/api/v1/tasks/{task_id}",
        json={"title": "New", "priority": "urgent"},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["title"] == "New"
    assert resp.json()["priority"] == "urgent"


@pytest.mark.asyncio
async def test_create_assignment_rule(client):
    headers = await _auth_headers(client, email="rule@test.com", name="Rule")
    _, flow_id, states = await _create_team_and_flow(client, headers)

    resp = await client.post(
        f"/api/v1/flows/{flow_id}/rules",
        json={"rule_type": "auto_assign", "config": {"user_id": "abc"}, "priority_order": 1},
        headers=headers,
    )
    assert resp.status_code == 201
    assert resp.json()["rule_type"] == "auto_assign"


@pytest.mark.asyncio
async def test_list_assignment_rules(client):
    headers = await _auth_headers(client, email="rules@test.com", name="Rules")
    _, flow_id, _ = await _create_team_and_flow(client, headers)

    await client.post(f"/api/v1/flows/{flow_id}/rules", json={"rule_type": "auto_assign", "config": {}, "priority_order": 1}, headers=headers)
    await client.post(f"/api/v1/flows/{flow_id}/rules", json={"rule_type": "round_robin", "config": {}, "priority_order": 2}, headers=headers)

    resp = await client.get(f"/api/v1/flows/{flow_id}/rules", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 2


@pytest.mark.asyncio
async def test_delete_assignment_rule(client):
    headers = await _auth_headers(client, email="delrule@test.com", name="DelRule")
    _, flow_id, _ = await _create_team_and_flow(client, headers)

    create_resp = await client.post(
        f"/api/v1/flows/{flow_id}/rules",
        json={"rule_type": "auto_assign", "config": {}, "priority_order": 1},
        headers=headers,
    )
    rule_id = create_resp.json()["id"]

    resp = await client.delete(f"/api/v1/rules/{rule_id}", headers=headers)
    assert resp.status_code == 204
