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
