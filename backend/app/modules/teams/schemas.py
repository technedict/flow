from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr


class CreateTeamRequest(BaseModel):
    name: str


class TeamResponse(BaseModel):
    id: str
    name: str
    slug: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TeamMemberResponse(BaseModel):
    id: str
    user_id: str
    team_id: str
    role: str
    joined_at: datetime
    user_name: str
    user_email: str


class InviteRequest(BaseModel):
    email: EmailStr


class UpdateRoleRequest(BaseModel):
    role: Literal["admin", "member"]
