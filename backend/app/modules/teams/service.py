import re
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import User
from app.modules.teams.models import Team, TeamMember
from app.shared.exceptions import ConflictError, ForbiddenError, NotFoundError


class TeamService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_team(self, name: str, owner_id: str) -> Team:
        slug = await self._generate_slug(name)
        team = Team(name=name, slug=slug, created_by=owner_id)
        self.db.add(team)
        await self.db.commit()
        await self.db.refresh(team)

        member = TeamMember(user_id=owner_id, team_id=team.id, role="owner")
        self.db.add(member)
        await self.db.commit()

        return team

    async def get_team(self, team_id: str) -> Team:
        result = await self.db.execute(select(Team).where(Team.id == team_id))
        team = result.scalar_one_or_none()
        if not team:
            raise NotFoundError("Team not found")
        return team

    async def list_user_teams(self, user_id: str) -> list[Team]:
        result = await self.db.execute(
            select(Team)
            .join(TeamMember, TeamMember.team_id == Team.id)
            .where(TeamMember.user_id == user_id)
        )
        return list(result.scalars().all())

    async def add_member(self, team_id: str, user_id: str, role: str = "member") -> TeamMember:
        existing = await self.db.execute(
            select(TeamMember).where(
                TeamMember.team_id == team_id, TeamMember.user_id == user_id
            )
        )
        if existing.scalar_one_or_none():
            raise ConflictError("User is already a member of this team")

        member = TeamMember(user_id=user_id, team_id=team_id, role=role)
        self.db.add(member)
        await self.db.commit()
        await self.db.refresh(member)
        return member

    async def update_member_role(self, team_id: str, user_id: str, role: str) -> None:
        result = await self.db.execute(
            select(TeamMember).where(
                TeamMember.team_id == team_id, TeamMember.user_id == user_id
            )
        )
        member = result.scalar_one_or_none()
        if not member:
            raise NotFoundError("Member not found")
        if member.role == "owner":
            raise ForbiddenError("Cannot change owner role")
        member.role = role
        await self.db.commit()

    async def list_members(self, team_id: str) -> list[dict]:
        result = await self.db.execute(
            select(TeamMember, User)
            .join(User, User.id == TeamMember.user_id)
            .where(TeamMember.team_id == team_id)
        )
        rows = result.all()
        return [
            {
                "id": m.id,
                "user_id": m.user_id,
                "team_id": m.team_id,
                "role": m.role,
                "joined_at": m.joined_at,
                "user_name": u.name,
                "user_email": u.email,
            }
            for m, u in rows
        ]

    async def check_membership(self, team_id: str, user_id: str) -> TeamMember:
        result = await self.db.execute(
            select(TeamMember).where(
                TeamMember.team_id == team_id, TeamMember.user_id == user_id
            )
        )
        member = result.scalar_one_or_none()
        if not member:
            raise ForbiddenError("Not a member of this team")
        return member

    async def check_admin(self, team_id: str, user_id: str) -> TeamMember:
        member = await self.check_membership(team_id, user_id)
        if member.role not in ("owner", "admin"):
            raise ForbiddenError("Admin or owner role required")
        return member

    async def _generate_slug(self, name: str) -> str:
        base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        slug = base
        result = await self.db.execute(select(Team).where(Team.slug == slug))
        if not result.scalar_one_or_none():
            return slug
        slug = f"{base}-{uuid.uuid4().hex[:6]}"
        return slug
