import pytest


async def _register_and_login(client, email="t@test.com", name="T"):
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Strong1pass", "name": name},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Strong1pass"},
    )
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_create_team(client):
    headers = await _register_and_login(client)
    response = await client.post(
        "/api/v1/teams",
        json={"name": "My Team"},
        headers=headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "My Team"
    assert data["slug"] == "my-team"


@pytest.mark.asyncio
async def test_list_user_teams(client):
    headers = await _register_and_login(client)
    await client.post("/api/v1/teams", json={"name": "A"}, headers=headers)
    await client.post("/api/v1/teams", json={"name": "B"}, headers=headers)
    response = await client.get("/api/v1/teams", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) == 2


@pytest.mark.asyncio
async def test_get_team(client):
    headers = await _register_and_login(client)
    create_resp = await client.post(
        "/api/v1/teams", json={"name": "Detail"}, headers=headers
    )
    team_id = create_resp.json()["id"]
    response = await client.get(f"/api/v1/teams/{team_id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["name"] == "Detail"


@pytest.mark.asyncio
async def test_list_members(client):
    headers = await _register_and_login(client)
    create_resp = await client.post(
        "/api/v1/teams", json={"name": "Members"}, headers=headers
    )
    team_id = create_resp.json()["id"]
    response = await client.get(f"/api/v1/teams/{team_id}/members", headers=headers)
    assert response.status_code == 200
    members = response.json()
    assert len(members) == 1
    assert members[0]["role"] == "owner"


@pytest.mark.asyncio
async def test_invite_member(client):
    headers_owner = await _register_and_login(client, email="owner@test.com", name="Owner")
    headers_member = await _register_and_login(client, email="member@test.com", name="Member")

    create_resp = await client.post(
        "/api/v1/teams", json={"name": "Invite"}, headers=headers_owner
    )
    team_id = create_resp.json()["id"]

    response = await client.post(
        f"/api/v1/teams/{team_id}/invite",
        json={"email": "member@test.com"},
        headers=headers_owner,
    )
    assert response.status_code == 201

    members_resp = await client.get(
        f"/api/v1/teams/{team_id}/members", headers=headers_owner
    )
    assert len(members_resp.json()) == 2


@pytest.mark.asyncio
async def test_update_member_role(client):
    headers_owner = await _register_and_login(client, email="o2@test.com", name="O")
    headers_member = await _register_and_login(client, email="m2@test.com", name="M")

    create_resp = await client.post(
        "/api/v1/teams", json={"name": "Roles"}, headers=headers_owner
    )
    team_id = create_resp.json()["id"]

    await client.post(
        f"/api/v1/teams/{team_id}/invite",
        json={"email": "m2@test.com"},
        headers=headers_owner,
    )

    members_resp = await client.get(
        f"/api/v1/teams/{team_id}/members", headers=headers_owner
    )
    member_user_id = next(
        m["user_id"] for m in members_resp.json() if m["role"] == "member"
    )

    response = await client.patch(
        f"/api/v1/teams/{team_id}/members/{member_user_id}",
        json={"role": "admin"},
        headers=headers_owner,
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_non_member_cannot_access_team(client):
    headers_owner = await _register_and_login(client, email="own@test.com", name="Own")
    headers_other = await _register_and_login(client, email="other@test.com", name="Other")

    create_resp = await client.post(
        "/api/v1/teams", json={"name": "Private"}, headers=headers_owner
    )
    team_id = create_resp.json()["id"]

    response = await client.get(f"/api/v1/teams/{team_id}", headers=headers_other)
    assert response.status_code == 403
