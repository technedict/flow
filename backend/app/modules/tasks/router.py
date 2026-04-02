from fastapi import APIRouter, Depends, status
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.flows.models import Flow
from app.modules.flows.service import FlowService
from app.modules.tasks.models import AssignmentRule
from app.modules.tasks.schemas import (
    AssignRequest,
    CreateRuleRequest,
    CreateTaskRequest,
    RuleResponse,
    TaskHistoryResponse,
    TaskResponse,
    TransitionRequest,
    UpdateTaskRequest,
)
from app.modules.tasks.service import TaskService
from app.modules.teams.service import TeamService
from app.shared.exceptions import NotFoundError

router = APIRouter(tags=["tasks"])


async def _check_flow_membership(flow_id: str, user_id: str, db: AsyncSession):
    flow_service = FlowService(db)
    flow = await flow_service.get_flow(flow_id)
    team_service = TeamService(db)
    await team_service.check_membership(flow.team_id, user_id)
    return flow


async def _check_task_membership(task_id: str, user_id: str, db: AsyncSession):
    task_service = TaskService(db)
    task = await task_service.get_task(task_id)
    await _check_flow_membership(task.flow_id, user_id, db)
    return task


# --- Task endpoints ---

@router.post("/api/v1/flows/{flow_id}/tasks", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    flow_id: str,
    body: CreateTaskRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _check_flow_membership(flow_id, current_user.id, db)
    service = TaskService(db)
    return await service.create_task(
        flow_id=flow_id,
        title=body.title,
        description=body.description,
        created_by=current_user.id,
        priority=body.priority,
        due_date=body.due_date,
        assigned_to=body.assigned_to,
        metadata=body.metadata,
    )


@router.get("/api/v1/flows/{flow_id}/tasks", response_model=list[TaskResponse])
async def list_tasks(
    flow_id: str,
    state: str | None = None,
    assigned_to: str | None = None,
    priority: str | None = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _check_flow_membership(flow_id, current_user.id, db)
    service = TaskService(db)
    return await service.list_tasks(
        flow_id=flow_id, state_id=state, assigned_to=assigned_to, priority=priority
    )


@router.get("/api/v1/tasks/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _check_task_membership(task_id, current_user.id, db)
    service = TaskService(db)
    return await service.get_task(task_id)


@router.patch("/api/v1/tasks/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: str,
    body: UpdateTaskRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _check_task_membership(task_id, current_user.id, db)
    service = TaskService(db)
    return await service.update_task(
        task_id=task_id,
        title=body.title,
        description=body.description,
        priority=body.priority,
        due_date=body.due_date,
        metadata=body.metadata,
    )


@router.post("/api/v1/tasks/{task_id}/transition", response_model=TaskResponse)
async def transition_task(
    task_id: str,
    body: TransitionRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _check_task_membership(task_id, current_user.id, db)
    service = TaskService(db)
    return await service.transition_task(
        task_id=task_id,
        to_state_id=body.to_state_id,
        changed_by=current_user.id,
        comment=body.comment,
    )


@router.post("/api/v1/tasks/{task_id}/assign", response_model=TaskResponse)
async def assign_task(
    task_id: str,
    body: AssignRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _check_task_membership(task_id, current_user.id, db)
    service = TaskService(db)
    return await service.assign_task(
        task_id=task_id, user_id=body.user_id, changed_by=current_user.id
    )


@router.post("/api/v1/tasks/{task_id}/claim", response_model=TaskResponse)
async def claim_task(
    task_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _check_task_membership(task_id, current_user.id, db)
    service = TaskService(db)
    return await service.claim_task(task_id=task_id, user_id=current_user.id)


@router.get("/api/v1/tasks/{task_id}/history", response_model=list[TaskHistoryResponse])
async def get_history(
    task_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _check_task_membership(task_id, current_user.id, db)
    service = TaskService(db)
    return await service.get_task_history(task_id)


# --- Assignment rule endpoints ---

@router.post("/api/v1/flows/{flow_id}/rules", response_model=RuleResponse, status_code=status.HTTP_201_CREATED)
async def create_rule(
    flow_id: str,
    body: CreateRuleRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    flow = await _check_flow_membership(flow_id, current_user.id, db)
    team_service = TeamService(db)
    await team_service.check_admin(flow.team_id, current_user.id)

    rule = AssignmentRule(
        flow_id=flow_id,
        state_id=body.state_id,
        rule_type=body.rule_type,
        config=body.config,
        priority_order=body.priority_order,
    )
    db.add(rule)
    await db.commit()
    await db.refresh(rule)
    return rule


@router.get("/api/v1/flows/{flow_id}/rules", response_model=list[RuleResponse])
async def list_rules(
    flow_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await _check_flow_membership(flow_id, current_user.id, db)
    result = await db.execute(
        select(AssignmentRule)
        .where(AssignmentRule.flow_id == flow_id)
        .order_by(AssignmentRule.priority_order)
    )
    return list(result.scalars().all())


@router.delete("/api/v1/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_rule(
    rule_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(AssignmentRule).where(AssignmentRule.id == rule_id))
    rule = result.scalar_one_or_none()
    if not rule:
        raise NotFoundError("Rule not found")

    flow = await _check_flow_membership(rule.flow_id, current_user.id, db)
    team_service = TeamService(db)
    await team_service.check_admin(flow.team_id, current_user.id)

    await db.execute(delete(AssignmentRule).where(AssignmentRule.id == rule_id))
    await db.commit()
