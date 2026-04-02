import pytest
from app.modules.auth.models import User
from app.modules.teams.models import Team, TeamMember
from app.modules.flows.models import Flow, FlowState, FlowTransition
from app.modules.tasks.models import Task, AssignmentRule
from app.modules.tasks.assignment import AssignmentEngine


async def _setup_flow_with_members(db):
    users = []
    for i in range(3):
        u = User(email=f"u{i}@test.com", password_hash="h", name=f"User{i}")
        db.add(u)
        users.append(u)
    await db.commit()
    for u in users:
        await db.refresh(u)

    team = Team(name="Assign Team", slug="assign-team", created_by=users[0].id)
    db.add(team)
    await db.commit()
    await db.refresh(team)

    for u in users:
        db.add(TeamMember(user_id=u.id, team_id=team.id, role="member"))
    await db.commit()

    flow = Flow(team_id=team.id, name="AF", created_by=users[0].id)
    db.add(flow)
    await db.commit()
    await db.refresh(flow)

    s1 = FlowState(flow_id=flow.id, name="A", shape="rectangle", color="#000", position_x=0, position_y=0, is_start=True, is_end=False)
    s2 = FlowState(flow_id=flow.id, name="B", shape="rectangle", color="#000", position_x=300, position_y=0, is_start=False, is_end=False)
    db.add_all([s1, s2])
    await db.commit()
    await db.refresh(s1)
    await db.refresh(s2)

    t = FlowTransition(flow_id=flow.id, from_state_id=s1.id, to_state_id=s2.id, label="Go")
    db.add(t)
    await db.commit()

    return users, team, flow, [s1, s2]


@pytest.mark.asyncio
async def test_auto_assign_rule(db):
    users, team, flow, states = await _setup_flow_with_members(db)
    rule = AssignmentRule(
        flow_id=flow.id,
        state_id=states[1].id,
        rule_type="auto_assign",
        config={"user_id": users[1].id},
        priority_order=1,
    )
    db.add(rule)
    await db.commit()

    engine = AssignmentEngine(db)
    assignee = await engine.evaluate(flow_id=flow.id, state_id=states[1].id)
    assert assignee == users[1].id


@pytest.mark.asyncio
async def test_round_robin_rule(db):
    users, team, flow, states = await _setup_flow_with_members(db)
    rule = AssignmentRule(
        flow_id=flow.id,
        state_id=states[1].id,
        rule_type="round_robin",
        config={"members": [u.id for u in users]},
        priority_order=1,
    )
    db.add(rule)
    await db.commit()

    engine = AssignmentEngine(db)

    # First assignment
    a1 = await engine.evaluate(flow_id=flow.id, state_id=states[1].id)
    assert a1 in [u.id for u in users]

    # Create a task assigned to a1 to shift round-robin
    task = Task(flow_id=flow.id, current_state_id=states[0].id, title="T1", created_by=users[0].id, priority="medium", assigned_to=a1)
    db.add(task)
    await db.commit()

    a2 = await engine.evaluate(flow_id=flow.id, state_id=states[1].id)
    assert a2 != a1  # Should pick someone else


@pytest.mark.asyncio
async def test_no_rule_returns_none(db):
    users, team, flow, states = await _setup_flow_with_members(db)
    engine = AssignmentEngine(db)
    result = await engine.evaluate(flow_id=flow.id, state_id=states[1].id)
    assert result is None


@pytest.mark.asyncio
async def test_claim_pool_returns_none(db):
    users, team, flow, states = await _setup_flow_with_members(db)
    rule = AssignmentRule(
        flow_id=flow.id,
        state_id=states[1].id,
        rule_type="claim_pool",
        config={},
        priority_order=1,
    )
    db.add(rule)
    await db.commit()

    engine = AssignmentEngine(db)
    result = await engine.evaluate(flow_id=flow.id, state_id=states[1].id)
    assert result is None  # claim_pool doesn't auto-assign
