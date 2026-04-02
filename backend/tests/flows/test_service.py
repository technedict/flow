import pytest
from app.modules.auth.models import User
from app.modules.teams.models import Team, TeamMember
from app.modules.flows.models import Flow, FlowState, FlowTransition


async def _setup_team(db):
    user = User(email="flow@test.com", password_hash="h", name="Flow User")
    db.add(user)
    await db.commit()
    await db.refresh(user)
    team = Team(name="Flow Team", slug="flow-team", created_by=user.id)
    db.add(team)
    await db.commit()
    await db.refresh(team)
    member = TeamMember(user_id=user.id, team_id=team.id, role="owner")
    db.add(member)
    await db.commit()
    return user, team


@pytest.mark.asyncio
async def test_create_flow(db):
    user, team = await _setup_team(db)
    flow = Flow(team_id=team.id, name="Dev Pipeline", description="Development workflow", created_by=user.id)
    db.add(flow)
    await db.commit()
    await db.refresh(flow)
    assert flow.id is not None
    assert flow.name == "Dev Pipeline"
    assert flow.is_template is False
    assert flow.canvas_layout == {}
    assert flow.created_at is not None


@pytest.mark.asyncio
async def test_create_flow_state(db):
    user, team = await _setup_team(db)
    flow = Flow(team_id=team.id, name="F", created_by=user.id)
    db.add(flow)
    await db.commit()
    await db.refresh(flow)
    state = FlowState(flow_id=flow.id, name="To Do", shape="rounded_rectangle", color="#3B82F6", position_x=100.0, position_y=200.0, is_start=True, is_end=False)
    db.add(state)
    await db.commit()
    await db.refresh(state)
    assert state.id is not None
    assert state.name == "To Do"
    assert state.shape == "rounded_rectangle"
    assert state.is_start is True


@pytest.mark.asyncio
async def test_create_flow_transition(db):
    user, team = await _setup_team(db)
    flow = Flow(team_id=team.id, name="F", created_by=user.id)
    db.add(flow)
    await db.commit()
    await db.refresh(flow)
    s1 = FlowState(flow_id=flow.id, name="A", shape="rectangle", color="#000", position_x=0, position_y=0, is_start=True, is_end=False)
    s2 = FlowState(flow_id=flow.id, name="B", shape="rectangle", color="#000", position_x=200, position_y=0, is_start=False, is_end=True)
    db.add_all([s1, s2])
    await db.commit()
    await db.refresh(s1)
    await db.refresh(s2)
    transition = FlowTransition(flow_id=flow.id, from_state_id=s1.id, to_state_id=s2.id, label="Start")
    db.add(transition)
    await db.commit()
    await db.refresh(transition)
    assert transition.id is not None
    assert transition.from_state_id == s1.id
    assert transition.to_state_id == s2.id
    assert transition.condition == {}


from app.modules.flows.schemas import (
    CreateFlowRequest, FlowResponse, FlowDetailResponse,
    CreateStateRequest, StateResponse, CreateTransitionRequest,
    TransitionResponse, UpdateFlowRequest,
)

def test_create_flow_request():
    req = CreateFlowRequest(name="My Flow")
    assert req.name == "My Flow"
    assert req.description is None
    assert req.template is None

def test_create_flow_request_with_template():
    req = CreateFlowRequest(name="My Flow", template="simple")
    assert req.template == "simple"

def test_create_state_request_valid_shape():
    req = CreateStateRequest(name="To Do", shape="rounded_rectangle", color="#3B82F6", position_x=100.0, position_y=200.0, is_start=True, is_end=False)
    assert req.shape == "rounded_rectangle"

def test_create_state_request_rejects_invalid_shape():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        CreateStateRequest(name="Bad", shape="hexagon", color="#000", position_x=0, position_y=0, is_start=False, is_end=False)

def test_create_transition_request():
    req = CreateTransitionRequest(from_state_id="abc", to_state_id="def", label="Next")
    assert req.from_state_id == "abc"
    assert req.label == "Next"
