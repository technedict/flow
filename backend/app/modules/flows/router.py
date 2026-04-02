from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.flows.schemas import (
    CreateFlowRequest,
    CreateStateRequest,
    CreateTransitionRequest,
    FlowDetailResponse,
    FlowResponse,
    StateResponse,
    TransitionResponse,
    UpdateFlowRequest,
)
from app.modules.flows.service import FlowService
from app.modules.teams.service import TeamService

router = APIRouter(tags=["flows"])


@router.post(
    "/api/v1/teams/{team_id}/flows",
    response_model=FlowResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_flow(
    team_id: str,
    body: CreateFlowRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    team_service = TeamService(db)
    await team_service.check_admin(team_id, current_user.id)
    service = FlowService(db)
    return await service.create_flow(
        team_id=team_id,
        name=body.name,
        description=body.description,
        created_by=current_user.id,
        template=body.template,
    )


@router.get("/api/v1/teams/{team_id}/flows", response_model=list[FlowResponse])
async def list_flows(
    team_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    team_service = TeamService(db)
    await team_service.check_membership(team_id, current_user.id)
    service = FlowService(db)
    return await service.list_team_flows(team_id)


@router.get("/api/v1/flows/{flow_id}", response_model=FlowDetailResponse)
async def get_flow(
    flow_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = FlowService(db)
    detail = await service.get_flow_detail(flow_id)
    flow = detail["flow"]
    team_service = TeamService(db)
    await team_service.check_membership(flow.team_id, current_user.id)
    return FlowDetailResponse(
        id=flow.id,
        team_id=flow.team_id,
        name=flow.name,
        description=flow.description,
        is_template=flow.is_template,
        canvas_layout=flow.canvas_layout,
        created_by=flow.created_by,
        created_at=flow.created_at,
        states=detail["states"],
        transitions=detail["transitions"],
    )


@router.put("/api/v1/flows/{flow_id}", response_model=FlowResponse)
async def update_flow(
    flow_id: str,
    body: UpdateFlowRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = FlowService(db)
    flow = await service.get_flow(flow_id)
    team_service = TeamService(db)
    await team_service.check_admin(flow.team_id, current_user.id)
    return await service.update_flow(
        flow_id=flow_id,
        name=body.name,
        description=body.description,
        canvas_layout=body.canvas_layout,
    )


@router.post(
    "/api/v1/flows/{flow_id}/states",
    response_model=StateResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_state(
    flow_id: str,
    body: CreateStateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = FlowService(db)
    flow = await service.get_flow(flow_id)
    team_service = TeamService(db)
    await team_service.check_admin(flow.team_id, current_user.id)
    return await service.add_state(
        flow_id=flow_id,
        name=body.name,
        shape=body.shape,
        color=body.color,
        position_x=body.position_x,
        position_y=body.position_y,
        is_start=body.is_start,
        is_end=body.is_end,
    )


@router.delete(
    "/api/v1/flows/{flow_id}/states/{state_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_state(
    flow_id: str,
    state_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = FlowService(db)
    flow = await service.get_flow(flow_id)
    team_service = TeamService(db)
    await team_service.check_admin(flow.team_id, current_user.id)
    await service.delete_state(state_id)


@router.post(
    "/api/v1/flows/{flow_id}/transitions",
    response_model=TransitionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_transition(
    flow_id: str,
    body: CreateTransitionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = FlowService(db)
    flow = await service.get_flow(flow_id)
    team_service = TeamService(db)
    await team_service.check_admin(flow.team_id, current_user.id)
    return await service.add_transition(
        flow_id=flow_id,
        from_state_id=body.from_state_id,
        to_state_id=body.to_state_id,
        label=body.label,
        condition=body.condition,
    )


@router.post(
    "/api/v1/flows/{flow_id}/clone",
    response_model=FlowResponse,
    status_code=status.HTTP_201_CREATED,
)
async def clone_flow(
    flow_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = FlowService(db)
    flow = await service.get_flow(flow_id)
    team_service = TeamService(db)
    await team_service.check_membership(flow.team_id, current_user.id)
    return await service.clone_flow(flow_id=flow_id, created_by=current_user.id)
