from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.teams.models import Team
from app.modules.teams.schemas import (
    CreateTeamRequest,
    InviteRequest,
    TeamMemberResponse,
    TeamResponse,
    UpdateRoleRequest,
)
from app.modules.teams.service import TeamService
from app.shared.exceptions import NotFoundError

router = APIRouter(prefix="/api/v1/teams", tags=["teams"])


@router.post("", response_model=TeamResponse, status_code=status.HTTP_201_CREATED)
async def create_team(
    body: CreateTeamRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TeamService(db)
    return await service.create_team(name=body.name, owner_id=current_user.id)


@router.get("", response_model=list[TeamResponse])
async def list_teams(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TeamService(db)
    return await service.list_user_teams(current_user.id)


@router.get("/{team_id}", response_model=TeamResponse)
async def get_team(
    team_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TeamService(db)
    await service.check_membership(team_id, current_user.id)
    return await service.get_team(team_id)


@router.get("/{team_id}/members", response_model=list[TeamMemberResponse])
async def list_members(
    team_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TeamService(db)
    await service.check_membership(team_id, current_user.id)
    return await service.list_members(team_id)


@router.post("/{team_id}/invite", status_code=status.HTTP_201_CREATED)
async def invite_member(
    team_id: str,
    body: InviteRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TeamService(db)
    await service.check_admin(team_id, current_user.id)

    result = await db.execute(select(User).where(User.email == body.email))
    invitee = result.scalar_one_or_none()
    if not invitee:
        raise NotFoundError("User not found — they must register first")

    member = await service.add_member(team_id=team_id, user_id=invitee.id)
    return {"status": "invited", "user_id": invitee.id}


@router.patch("/{team_id}/members/{user_id}")
async def update_role(
    team_id: str,
    user_id: str,
    body: UpdateRoleRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TeamService(db)
    await service.check_admin(team_id, current_user.id)
    await service.update_member_role(team_id=team_id, user_id=user_id, role=body.role)
    return {"status": "updated"}
