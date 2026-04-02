import pytest
from datetime import date
from app.modules.auth.models import User
from app.modules.teams.models import Team, TeamMember
from app.modules.flows.models import Flow, FlowState, FlowTransition
from app.modules.tasks.models import Task, TaskHistory, AssignmentRule


async def _setup_flow(db):
    user = User(email="task@test.com", password_hash="h", name="Task User")
    db.add(user)
    await db.commit()
    await db.refresh(user)

    team = Team(name="Task Team", slug="task-team", created_by=user.id)
    db.add(team)
    await db.commit()
    await db.refresh(team)

    member = TeamMember(user_id=user.id, team_id=team.id, role="owner")
    db.add(member)
    await db.commit()

    flow = Flow(team_id=team.id, name="Pipeline", created_by=user.id)
    db.add(flow)
    await db.commit()
    await db.refresh(flow)

    s1 = FlowState(flow_id=flow.id, name="To Do", shape="rounded_rectangle", color="#3B82F6", position_x=0, position_y=0, is_start=True, is_end=False)
    s2 = FlowState(flow_id=flow.id, name="In Progress", shape="rectangle", color="#F59E0B", position_x=300, position_y=0, is_start=False, is_end=False)
    s3 = FlowState(flow_id=flow.id, name="Done", shape="rounded_rectangle", color="#10B981", position_x=600, position_y=0, is_start=False, is_end=True)
    db.add_all([s1, s2, s3])
    await db.commit()
    await db.refresh(s1)
    await db.refresh(s2)
    await db.refresh(s3)

    t1 = FlowTransition(flow_id=flow.id, from_state_id=s1.id, to_state_id=s2.id, label="Start")
    t2 = FlowTransition(flow_id=flow.id, from_state_id=s2.id, to_state_id=s3.id, label="Complete")
    db.add_all([t1, t2])
    await db.commit()

    return user, team, flow, [s1, s2, s3]


@pytest.mark.asyncio
async def test_create_task(db):
    user, team, flow, states = await _setup_flow(db)
    task = Task(
        flow_id=flow.id,
        current_state_id=states[0].id,
        title="Fix login bug",
        description="Users can't log in",
        created_by=user.id,
        priority="high",
    )
    db.add(task)
    await db.commit()
    await db.refresh(task)

    assert task.id is not None
    assert task.title == "Fix login bug"
    assert task.priority == "high"
    assert task.assigned_to is None
    assert task.task_metadata == {}
    assert task.created_at is not None
    assert task.updated_at is not None


@pytest.mark.asyncio
async def test_create_task_history(db):
    user, team, flow, states = await _setup_flow(db)
    task = Task(flow_id=flow.id, current_state_id=states[0].id, title="T", created_by=user.id, priority="medium")
    db.add(task)
    await db.commit()
    await db.refresh(task)

    history = TaskHistory(
        task_id=task.id,
        from_state_id=states[0].id,
        to_state_id=states[1].id,
        changed_by=user.id,
        comment="Starting work",
    )
    db.add(history)
    await db.commit()
    await db.refresh(history)

    assert history.id is not None
    assert history.comment == "Starting work"
    assert history.timestamp is not None


@pytest.mark.asyncio
async def test_create_assignment_rule(db):
    user, team, flow, states = await _setup_flow(db)
    rule = AssignmentRule(
        flow_id=flow.id,
        state_id=states[1].id,
        rule_type="round_robin",
        config={"members": [user.id]},
        priority_order=1,
    )
    db.add(rule)
    await db.commit()
    await db.refresh(rule)

    assert rule.id is not None
    assert rule.rule_type == "round_robin"
    assert rule.priority_order == 1


from app.modules.tasks.schemas import (
    CreateTaskRequest,
    TaskResponse,
    UpdateTaskRequest,
    TransitionRequest,
    AssignRequest,
    TaskHistoryResponse,
    CreateRuleRequest,
    RuleResponse,
)


def test_create_task_request():
    req = CreateTaskRequest(title="Do thing")
    assert req.title == "Do thing"
    assert req.priority == "medium"
    assert req.description is None


def test_create_task_request_with_priority():
    req = CreateTaskRequest(title="Urgent", priority="urgent")
    assert req.priority == "urgent"


def test_create_task_request_rejects_bad_priority():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        CreateTaskRequest(title="Bad", priority="critical")


def test_transition_request():
    req = TransitionRequest(to_state_id="abc", comment="Moving along")
    assert req.to_state_id == "abc"
    assert req.comment == "Moving along"


def test_assign_request():
    req = AssignRequest(user_id="user-123")
    assert req.user_id == "user-123"


def test_create_rule_request():
    req = CreateRuleRequest(
        rule_type="round_robin",
        config={"members": ["a", "b"]},
        priority_order=1,
    )
    assert req.rule_type == "round_robin"


from app.modules.tasks.service import TaskService
from app.shared.exceptions import AppException


@pytest.mark.asyncio
async def test_create_task_enters_start_state(db):
    user, team, flow, states = await _setup_flow(db)
    service = TaskService(db)
    task = await service.create_task(
        flow_id=flow.id, title="New task", created_by=user.id
    )
    assert task.current_state_id == states[0].id  # start state
    assert task.title == "New task"


@pytest.mark.asyncio
async def test_transition_valid(db):
    user, team, flow, states = await _setup_flow(db)
    service = TaskService(db)
    task = await service.create_task(flow_id=flow.id, title="T", created_by=user.id)

    updated = await service.transition_task(
        task_id=task.id,
        to_state_id=states[1].id,
        changed_by=user.id,
        comment="Starting",
    )
    assert updated.current_state_id == states[1].id


@pytest.mark.asyncio
async def test_transition_invalid_rejected(db):
    user, team, flow, states = await _setup_flow(db)
    service = TaskService(db)
    task = await service.create_task(flow_id=flow.id, title="T", created_by=user.id)

    # Try to skip from To Do directly to Done (no transition exists)
    with pytest.raises(AppException) as exc_info:
        await service.transition_task(
            task_id=task.id,
            to_state_id=states[2].id,
            changed_by=user.id,
        )
    assert exc_info.value.code == "INVALID_TRANSITION"


@pytest.mark.asyncio
async def test_transition_creates_history(db):
    user, team, flow, states = await _setup_flow(db)
    service = TaskService(db)
    task = await service.create_task(flow_id=flow.id, title="T", created_by=user.id)
    await service.transition_task(
        task_id=task.id, to_state_id=states[1].id, changed_by=user.id
    )

    history = await service.get_task_history(task.id)
    assert len(history) == 1
    assert history[0].from_state_id == states[0].id
    assert history[0].to_state_id == states[1].id


@pytest.mark.asyncio
async def test_list_tasks_by_flow(db):
    user, team, flow, states = await _setup_flow(db)
    service = TaskService(db)
    await service.create_task(flow_id=flow.id, title="A", created_by=user.id)
    await service.create_task(flow_id=flow.id, title="B", created_by=user.id)
    tasks = await service.list_tasks(flow_id=flow.id)
    assert len(tasks) == 2


@pytest.mark.asyncio
async def test_list_tasks_filter_by_state(db):
    user, team, flow, states = await _setup_flow(db)
    service = TaskService(db)
    t1 = await service.create_task(flow_id=flow.id, title="A", created_by=user.id)
    t2 = await service.create_task(flow_id=flow.id, title="B", created_by=user.id)
    await service.transition_task(task_id=t1.id, to_state_id=states[1].id, changed_by=user.id)

    in_progress = await service.list_tasks(flow_id=flow.id, state_id=states[1].id)
    assert len(in_progress) == 1
    assert in_progress[0].title == "A"


@pytest.mark.asyncio
async def test_update_task(db):
    user, team, flow, states = await _setup_flow(db)
    service = TaskService(db)
    task = await service.create_task(flow_id=flow.id, title="Old", created_by=user.id)
    updated = await service.update_task(task_id=task.id, title="New", priority="urgent")
    assert updated.title == "New"
    assert updated.priority == "urgent"


@pytest.mark.asyncio
async def test_assign_task(db):
    user, team, flow, states = await _setup_flow(db)
    service = TaskService(db)
    task = await service.create_task(flow_id=flow.id, title="T", created_by=user.id)
    updated = await service.assign_task(
        task_id=task.id, user_id=user.id, changed_by=user.id
    )
    assert updated.assigned_to == user.id


@pytest.mark.asyncio
async def test_claim_task(db):
    user, team, flow, states = await _setup_flow(db)
    service = TaskService(db)
    task = await service.create_task(flow_id=flow.id, title="T", created_by=user.id)
    updated = await service.claim_task(task_id=task.id, user_id=user.id)
    assert updated.assigned_to == user.id


@pytest.mark.asyncio
async def test_claim_already_assigned_raises(db):
    user, team, flow, states = await _setup_flow(db)
    other = User(email="other@test.com", password_hash="h", name="Other")
    db.add(other)
    await db.commit()
    await db.refresh(other)

    service = TaskService(db)
    task = await service.create_task(flow_id=flow.id, title="T", created_by=user.id)
    await service.assign_task(task_id=task.id, user_id=user.id, changed_by=user.id)

    from app.shared.exceptions import ConflictError
    with pytest.raises(ConflictError):
        await service.claim_task(task_id=task.id, user_id=other.id)
