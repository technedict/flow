import pytest
from app.modules.auth.models import User
from app.modules.teams.models import Team, TeamMember


@pytest.mark.asyncio
async def test_create_team(db):
    user = User(email="owner@test.com", password_hash="h", name="Owner")
    db.add(user)
    await db.commit()
    await db.refresh(user)

    team = Team(name="My Team", slug="my-team", created_by=user.id)
    db.add(team)
    await db.commit()
    await db.refresh(team)

    assert team.id is not None
    assert team.name == "My Team"
    assert team.slug == "my-team"
    assert team.created_at is not None


@pytest.mark.asyncio
async def test_create_team_member(db):
    user = User(email="member@test.com", password_hash="h", name="Member")
    db.add(user)
    await db.commit()
    await db.refresh(user)

    team = Team(name="Team", slug="team", created_by=user.id)
    db.add(team)
    await db.commit()
    await db.refresh(team)

    membership = TeamMember(user_id=user.id, team_id=team.id, role="owner")
    db.add(membership)
    await db.commit()
    await db.refresh(membership)

    assert membership.role == "owner"
    assert membership.joined_at is not None


from app.modules.teams.schemas import (
    CreateTeamRequest,
    TeamResponse,
    TeamMemberResponse,
    InviteRequest,
    UpdateRoleRequest,
)


def test_create_team_request():
    req = CreateTeamRequest(name="My Team")
    assert req.name == "My Team"


def test_invite_request():
    req = InviteRequest(email="invite@test.com")
    assert req.email == "invite@test.com"


def test_update_role_request_valid():
    req = UpdateRoleRequest(role="admin")
    assert req.role == "admin"


def test_update_role_request_rejects_invalid():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        UpdateRoleRequest(role="superuser")


from app.modules.teams.service import TeamService


async def _create_user(db, email="u@test.com", name="U") -> User:
    user = User(email=email, password_hash="h", name=name)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@pytest.mark.asyncio
async def test_create_team_service(db):
    user = await _create_user(db)
    service = TeamService(db)
    team = await service.create_team(name="Dev Team", owner_id=user.id)
    assert team.name == "Dev Team"
    assert team.slug == "dev-team"


@pytest.mark.asyncio
async def test_create_team_adds_owner_as_member(db):
    user = await _create_user(db)
    service = TeamService(db)
    team = await service.create_team(name="Owned", owner_id=user.id)
    members = await service.list_members(team.id)
    assert len(members) == 1
    assert members[0]["role"] == "owner"
    assert members[0]["user_id"] == user.id


@pytest.mark.asyncio
async def test_duplicate_slug_appends_suffix(db):
    user = await _create_user(db)
    service = TeamService(db)
    t1 = await service.create_team(name="Same Name", owner_id=user.id)
    t2 = await service.create_team(name="Same Name", owner_id=user.id)
    assert t1.slug == "same-name"
    assert t2.slug.startswith("same-name-")


@pytest.mark.asyncio
async def test_add_member(db):
    owner = await _create_user(db, email="owner@test.com", name="Owner")
    member = await _create_user(db, email="member@test.com", name="Member")
    service = TeamService(db)
    team = await service.create_team(name="T", owner_id=owner.id)
    await service.add_member(team_id=team.id, user_id=member.id, role="member")
    members = await service.list_members(team.id)
    assert len(members) == 2


@pytest.mark.asyncio
async def test_update_member_role(db):
    owner = await _create_user(db, email="o@test.com", name="O")
    member = await _create_user(db, email="m@test.com", name="M")
    service = TeamService(db)
    team = await service.create_team(name="T", owner_id=owner.id)
    await service.add_member(team_id=team.id, user_id=member.id, role="member")
    await service.update_member_role(team_id=team.id, user_id=member.id, role="admin")
    members = await service.list_members(team.id)
    admin = next(m for m in members if m["user_id"] == member.id)
    assert admin["role"] == "admin"


@pytest.mark.asyncio
async def test_list_user_teams(db):
    user = await _create_user(db)
    service = TeamService(db)
    await service.create_team(name="A", owner_id=user.id)
    await service.create_team(name="B", owner_id=user.id)
    teams = await service.list_user_teams(user.id)
    assert len(teams) == 2
