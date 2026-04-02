# Plan 2: Flow Engine — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the flow engine — backend models/API for flows, states, and transitions, plus the React Flow canvas frontend for visually designing task pipelines.

**Architecture:** Adds a `flows` module to the FastAPI backend following the same pattern as auth/teams (router/models/schemas/service). Frontend adds a Flow Designer page using React Flow for the interactive canvas, with custom node shapes and a configuration side panel.

**Tech Stack:** Backend: same as Plan 1 (FastAPI, SQLAlchemy, pytest). Frontend: adds `@xyflow/react` (React Flow v12+) for the node-based canvas editor.

---

## File Structure

### Backend (new files)

```
backend/app/modules/flows/
├── __init__.py
├── models.py       # Flow, FlowState, FlowTransition
├── schemas.py      # Pydantic schemas for all flow operations
├── service.py      # Flow CRUD, state/transition management, validation, presets
├── router.py       # /api/v1 flow endpoints

backend/tests/flows/
├── __init__.py
├── test_service.py
├── test_router.py
```

### Frontend (new files)

```
frontend/src/
├── api/flows.ts                          # Flow API calls
├── hooks/useFlows.ts                     # React Query hooks for flows
├── types/flow.ts                         # Flow-specific TypeScript types
├── components/flows/
│   ├── FlowList.tsx                      # List of flows in a team
│   ├── CreateFlowModal.tsx               # Create flow with template picker
│   └── canvas/
│       ├── FlowCanvas.tsx                # React Flow wrapper + toolbar
│       ├── nodes/
│       │   ├── StateNode.tsx             # Custom node component (renders all shapes)
│       │   └── nodeTypes.ts              # Node type registry
│       ├── edges/
│       │   └── TransitionEdge.tsx        # Custom edge with label
│       └── panels/
│           └── StateConfigPanel.tsx      # Side panel for node configuration
├── pages/
│   └── FlowDesignerPage.tsx              # Canvas page (replaces TeamDashboardPage placeholder)
```

---

## Task 1: Flow, FlowState, FlowTransition Models

**Files:**
- Create: `backend/app/modules/flows/__init__.py`
- Create: `backend/app/modules/flows/models.py`
- Create: `backend/tests/flows/__init__.py`
- Create: `backend/tests/flows/test_service.py`

- [ ] **Step 1: Write failing test for Flow model**

`backend/tests/flows/test_service.py`:

```python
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
    flow = Flow(
        team_id=team.id,
        name="Dev Pipeline",
        description="Development workflow",
        created_by=user.id,
    )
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

    state = FlowState(
        flow_id=flow.id,
        name="To Do",
        shape="rounded_rectangle",
        color="#3B82F6",
        position_x=100.0,
        position_y=200.0,
        is_start=True,
        is_end=False,
    )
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

    transition = FlowTransition(
        flow_id=flow.id,
        from_state_id=s1.id,
        to_state_id=s2.id,
        label="Start",
    )
    db.add(transition)
    await db.commit()
    await db.refresh(transition)

    assert transition.id is not None
    assert transition.from_state_id == s1.id
    assert transition.to_state_id == s2.id
    assert transition.condition == {}
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/flows/test_service.py::test_create_flow -v
# Expected: FAIL — ImportError
```

- [ ] **Step 3: Create flow models**

`backend/app/modules/flows/__init__.py` — empty

`backend/app/modules/flows/models.py`:

```python
import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Flow(Base):
    __tablename__ = "flows"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    team_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("teams.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_template: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    canvas_layout: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_by: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class FlowState(Base):
    __tablename__ = "flow_states"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    flow_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("flows.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    shape: Mapped[str] = mapped_column(String(50), nullable=False)
    color: Mapped[str] = mapped_column(String(20), nullable=False, default="#3B82F6")
    position_x: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    position_y: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    is_start: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_end: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class FlowTransition(Base):
    __tablename__ = "flow_transitions"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    flow_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("flows.id"), nullable=False
    )
    from_state_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("flow_states.id"), nullable=False
    )
    to_state_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("flow_states.id"), nullable=False
    )
    label: Mapped[str | None] = mapped_column(String(255), nullable=True)
    condition: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend
pytest tests/flows/test_service.py -v
# Expected: all PASSED
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/modules/flows/ backend/tests/flows/
git commit -m "feat: Flow, FlowState, FlowTransition models"
```

---

## Task 2: Flow Schemas

**Files:**
- Create: `backend/app/modules/flows/schemas.py`

- [ ] **Step 1: Write failing tests for schemas**

Add to `backend/tests/flows/test_service.py`:

```python
from app.modules.flows.schemas import (
    CreateFlowRequest,
    FlowResponse,
    FlowDetailResponse,
    CreateStateRequest,
    StateResponse,
    CreateTransitionRequest,
    TransitionResponse,
    UpdateFlowRequest,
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
    req = CreateStateRequest(
        name="To Do",
        shape="rounded_rectangle",
        color="#3B82F6",
        position_x=100.0,
        position_y=200.0,
        is_start=True,
        is_end=False,
    )
    assert req.shape == "rounded_rectangle"


def test_create_state_request_rejects_invalid_shape():
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        CreateStateRequest(
            name="Bad",
            shape="hexagon",
            color="#000",
            position_x=0,
            position_y=0,
            is_start=False,
            is_end=False,
        )


def test_create_transition_request():
    req = CreateTransitionRequest(
        from_state_id="abc",
        to_state_id="def",
        label="Next",
    )
    assert req.from_state_id == "abc"
    assert req.label == "Next"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/flows/test_service.py::test_create_flow_request -v
# Expected: FAIL — ImportError
```

- [ ] **Step 3: Create schemas**

`backend/app/modules/flows/schemas.py`:

```python
from datetime import datetime
from typing import Literal

from pydantic import BaseModel


Shape = Literal[
    "rectangle",
    "rounded_rectangle",
    "diamond",
    "parallelogram",
    "circle",
]


class CreateFlowRequest(BaseModel):
    name: str
    description: str | None = None
    template: Literal["simple", "standard", "bug_tracking"] | None = None


class UpdateFlowRequest(BaseModel):
    name: str | None = None
    description: str | None = None
    canvas_layout: dict | None = None


class FlowResponse(BaseModel):
    id: str
    team_id: str
    name: str
    description: str | None
    is_template: bool
    created_by: str
    created_at: datetime

    model_config = {"from_attributes": True}


class CreateStateRequest(BaseModel):
    name: str
    shape: Shape
    color: str = "#3B82F6"
    position_x: float = 0.0
    position_y: float = 0.0
    is_start: bool = False
    is_end: bool = False


class StateResponse(BaseModel):
    id: str
    flow_id: str
    name: str
    shape: str
    color: str
    position_x: float
    position_y: float
    is_start: bool
    is_end: bool

    model_config = {"from_attributes": True}


class CreateTransitionRequest(BaseModel):
    from_state_id: str
    to_state_id: str
    label: str | None = None
    condition: dict = {}


class TransitionResponse(BaseModel):
    id: str
    flow_id: str
    from_state_id: str
    to_state_id: str
    label: str | None
    condition: dict

    model_config = {"from_attributes": True}


class FlowDetailResponse(BaseModel):
    id: str
    team_id: str
    name: str
    description: str | None
    is_template: bool
    canvas_layout: dict
    created_by: str
    created_at: datetime
    states: list[StateResponse]
    transitions: list[TransitionResponse]

    model_config = {"from_attributes": True}
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend
pytest tests/flows/test_service.py -v
# Expected: all PASSED
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/modules/flows/schemas.py backend/tests/flows/test_service.py
git commit -m "feat: flow Pydantic schemas with shape validation"
```

---

## Task 3: Flow Service

**Files:**
- Create: `backend/app/modules/flows/service.py`
- Test: `backend/tests/flows/test_service.py`

- [ ] **Step 1: Write failing tests for flow service**

Add to `backend/tests/flows/test_service.py`:

```python
from app.modules.flows.service import FlowService


@pytest.mark.asyncio
async def test_create_flow_blank(db):
    user, team = await _setup_team(db)
    service = FlowService(db)
    flow = await service.create_flow(
        team_id=team.id, name="Blank", created_by=user.id
    )
    assert flow.name == "Blank"
    assert flow.is_template is False


@pytest.mark.asyncio
async def test_create_flow_simple_template(db):
    user, team = await _setup_team(db)
    service = FlowService(db)
    flow = await service.create_flow(
        team_id=team.id, name="Simple", created_by=user.id, template="simple"
    )
    detail = await service.get_flow_detail(flow.id)
    assert len(detail["states"]) == 3  # To Do, In Progress, Done
    assert len(detail["transitions"]) == 2
    start_states = [s for s in detail["states"] if s.is_start]
    end_states = [s for s in detail["states"] if s.is_end]
    assert len(start_states) == 1
    assert len(end_states) == 1


@pytest.mark.asyncio
async def test_create_flow_standard_template(db):
    user, team = await _setup_team(db)
    service = FlowService(db)
    flow = await service.create_flow(
        team_id=team.id, name="Standard", created_by=user.id, template="standard"
    )
    detail = await service.get_flow_detail(flow.id)
    assert len(detail["states"]) == 5  # Backlog, Assigned, In Progress, Review, Done
    assert len(detail["transitions"]) == 4


@pytest.mark.asyncio
async def test_add_state(db):
    user, team = await _setup_team(db)
    service = FlowService(db)
    flow = await service.create_flow(team_id=team.id, name="F", created_by=user.id)
    state = await service.add_state(
        flow_id=flow.id,
        name="New State",
        shape="rectangle",
        color="#EF4444",
        position_x=100.0,
        position_y=100.0,
        is_start=False,
        is_end=False,
    )
    assert state.name == "New State"
    assert state.shape == "rectangle"


@pytest.mark.asyncio
async def test_add_transition(db):
    user, team = await _setup_team(db)
    service = FlowService(db)
    flow = await service.create_flow(
        team_id=team.id, name="F", created_by=user.id, template="simple"
    )
    detail = await service.get_flow_detail(flow.id)
    s1 = detail["states"][0]
    s2 = detail["states"][1]

    transition = await service.add_transition(
        flow_id=flow.id,
        from_state_id=s1.id,
        to_state_id=s2.id,
        label="Custom",
    )
    assert transition.label == "Custom"
    assert transition.from_state_id == s1.id


@pytest.mark.asyncio
async def test_delete_state_without_tasks(db):
    user, team = await _setup_team(db)
    service = FlowService(db)
    flow = await service.create_flow(team_id=team.id, name="F", created_by=user.id)
    state = await service.add_state(
        flow_id=flow.id, name="Temp", shape="rectangle", color="#000",
        position_x=0, position_y=0, is_start=False, is_end=False,
    )
    await service.delete_state(state.id)
    detail = await service.get_flow_detail(flow.id)
    assert len(detail["states"]) == 0


@pytest.mark.asyncio
async def test_list_team_flows(db):
    user, team = await _setup_team(db)
    service = FlowService(db)
    await service.create_flow(team_id=team.id, name="A", created_by=user.id)
    await service.create_flow(team_id=team.id, name="B", created_by=user.id)
    flows = await service.list_team_flows(team.id)
    assert len(flows) == 2


@pytest.mark.asyncio
async def test_update_flow(db):
    user, team = await _setup_team(db)
    service = FlowService(db)
    flow = await service.create_flow(team_id=team.id, name="Old", created_by=user.id)
    updated = await service.update_flow(
        flow_id=flow.id, name="New", canvas_layout={"zoom": 1.5}
    )
    assert updated.name == "New"
    assert updated.canvas_layout == {"zoom": 1.5}


@pytest.mark.asyncio
async def test_clone_flow(db):
    user, team = await _setup_team(db)
    service = FlowService(db)
    original = await service.create_flow(
        team_id=team.id, name="Original", created_by=user.id, template="simple"
    )
    clone = await service.clone_flow(flow_id=original.id, created_by=user.id)
    assert clone.name == "Original (copy)"
    assert clone.id != original.id

    clone_detail = await service.get_flow_detail(clone.id)
    assert len(clone_detail["states"]) == 3
    assert len(clone_detail["transitions"]) == 2
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/flows/test_service.py::test_create_flow_blank -v
# Expected: FAIL — ImportError
```

- [ ] **Step 3: Implement flow service**

```python
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.flows.models import Flow, FlowState, FlowTransition
from app.shared.exceptions import NotFoundError


TEMPLATES = {
    "simple": {
        "states": [
            {"name": "To Do", "shape": "rounded_rectangle", "color": "#3B82F6", "px": 100, "py": 200, "is_start": True, "is_end": False},
            {"name": "In Progress", "shape": "rectangle", "color": "#F59E0B", "px": 400, "py": 200, "is_start": False, "is_end": False},
            {"name": "Done", "shape": "rounded_rectangle", "color": "#10B981", "px": 700, "py": 200, "is_start": False, "is_end": True},
        ],
        "transitions": [(0, 1, "Start"), (1, 2, "Complete")],
    },
    "standard": {
        "states": [
            {"name": "Backlog", "shape": "rounded_rectangle", "color": "#6B7280", "px": 100, "py": 200, "is_start": True, "is_end": False},
            {"name": "Assigned", "shape": "rectangle", "color": "#3B82F6", "px": 350, "py": 200, "is_start": False, "is_end": False},
            {"name": "In Progress", "shape": "rectangle", "color": "#F59E0B", "px": 600, "py": 200, "is_start": False, "is_end": False},
            {"name": "Review", "shape": "diamond", "color": "#8B5CF6", "px": 850, "py": 200, "is_start": False, "is_end": False},
            {"name": "Done", "shape": "rounded_rectangle", "color": "#10B981", "px": 1100, "py": 200, "is_start": False, "is_end": True},
        ],
        "transitions": [(0, 1, "Assign"), (1, 2, "Start"), (2, 3, "Submit"), (3, 4, "Approve")],
    },
    "bug_tracking": {
        "states": [
            {"name": "Reported", "shape": "rounded_rectangle", "color": "#EF4444", "px": 100, "py": 200, "is_start": True, "is_end": False},
            {"name": "Triaged", "shape": "diamond", "color": "#F59E0B", "px": 350, "py": 200, "is_start": False, "is_end": False},
            {"name": "In Progress", "shape": "rectangle", "color": "#3B82F6", "px": 600, "py": 200, "is_start": False, "is_end": False},
            {"name": "Testing", "shape": "rectangle", "color": "#8B5CF6", "px": 850, "py": 200, "is_start": False, "is_end": False},
            {"name": "Resolved", "shape": "rectangle", "color": "#10B981", "px": 1100, "py": 200, "is_start": False, "is_end": False},
            {"name": "Closed", "shape": "rounded_rectangle", "color": "#6B7280", "px": 1350, "py": 200, "is_start": False, "is_end": True},
        ],
        "transitions": [(0, 1, "Triage"), (1, 2, "Accept"), (2, 3, "Test"), (3, 4, "Pass"), (4, 5, "Close")],
    },
}


class FlowService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_flow(
        self,
        team_id: str,
        name: str,
        created_by: str,
        description: str | None = None,
        template: str | None = None,
    ) -> Flow:
        flow = Flow(
            team_id=team_id,
            name=name,
            description=description,
            created_by=created_by,
        )
        self.db.add(flow)
        await self.db.commit()
        await self.db.refresh(flow)

        if template and template in TEMPLATES:
            await self._apply_template(flow.id, template)

        return flow

    async def get_flow(self, flow_id: str) -> Flow:
        result = await self.db.execute(select(Flow).where(Flow.id == flow_id))
        flow = result.scalar_one_or_none()
        if not flow:
            raise NotFoundError("Flow not found")
        return flow

    async def get_flow_detail(self, flow_id: str) -> dict:
        flow = await self.get_flow(flow_id)
        states_result = await self.db.execute(
            select(FlowState).where(FlowState.flow_id == flow_id)
        )
        transitions_result = await self.db.execute(
            select(FlowTransition).where(FlowTransition.flow_id == flow_id)
        )
        return {
            "flow": flow,
            "states": list(states_result.scalars().all()),
            "transitions": list(transitions_result.scalars().all()),
        }

    async def list_team_flows(self, team_id: str) -> list[Flow]:
        result = await self.db.execute(
            select(Flow).where(Flow.team_id == team_id)
        )
        return list(result.scalars().all())

    async def update_flow(
        self,
        flow_id: str,
        name: str | None = None,
        description: str | None = None,
        canvas_layout: dict | None = None,
    ) -> Flow:
        flow = await self.get_flow(flow_id)
        if name is not None:
            flow.name = name
        if description is not None:
            flow.description = description
        if canvas_layout is not None:
            flow.canvas_layout = canvas_layout
        await self.db.commit()
        await self.db.refresh(flow)
        return flow

    async def add_state(
        self,
        flow_id: str,
        name: str,
        shape: str,
        color: str,
        position_x: float,
        position_y: float,
        is_start: bool,
        is_end: bool,
    ) -> FlowState:
        state = FlowState(
            flow_id=flow_id,
            name=name,
            shape=shape,
            color=color,
            position_x=position_x,
            position_y=position_y,
            is_start=is_start,
            is_end=is_end,
        )
        self.db.add(state)
        await self.db.commit()
        await self.db.refresh(state)
        return state

    async def delete_state(self, state_id: str) -> None:
        await self.db.execute(
            delete(FlowTransition).where(
                (FlowTransition.from_state_id == state_id)
                | (FlowTransition.to_state_id == state_id)
            )
        )
        await self.db.execute(
            delete(FlowState).where(FlowState.id == state_id)
        )
        await self.db.commit()

    async def add_transition(
        self,
        flow_id: str,
        from_state_id: str,
        to_state_id: str,
        label: str | None = None,
        condition: dict | None = None,
    ) -> FlowTransition:
        transition = FlowTransition(
            flow_id=flow_id,
            from_state_id=from_state_id,
            to_state_id=to_state_id,
            label=label,
            condition=condition or {},
        )
        self.db.add(transition)
        await self.db.commit()
        await self.db.refresh(transition)
        return transition

    async def clone_flow(self, flow_id: str, created_by: str) -> Flow:
        detail = await self.get_flow_detail(flow_id)
        original = detail["flow"]

        clone = Flow(
            team_id=original.team_id,
            name=f"{original.name} (copy)",
            description=original.description,
            canvas_layout=original.canvas_layout,
            created_by=created_by,
        )
        self.db.add(clone)
        await self.db.commit()
        await self.db.refresh(clone)

        state_id_map = {}
        for s in detail["states"]:
            new_state = FlowState(
                flow_id=clone.id,
                name=s.name,
                shape=s.shape,
                color=s.color,
                position_x=s.position_x,
                position_y=s.position_y,
                is_start=s.is_start,
                is_end=s.is_end,
            )
            self.db.add(new_state)
            await self.db.commit()
            await self.db.refresh(new_state)
            state_id_map[s.id] = new_state.id

        for t in detail["transitions"]:
            new_transition = FlowTransition(
                flow_id=clone.id,
                from_state_id=state_id_map[t.from_state_id],
                to_state_id=state_id_map[t.to_state_id],
                label=t.label,
                condition=t.condition,
            )
            self.db.add(new_transition)

        await self.db.commit()
        return clone

    async def _apply_template(self, flow_id: str, template_name: str) -> None:
        tmpl = TEMPLATES[template_name]
        state_objects = []
        for s in tmpl["states"]:
            state = FlowState(
                flow_id=flow_id,
                name=s["name"],
                shape=s["shape"],
                color=s["color"],
                position_x=s["px"],
                position_y=s["py"],
                is_start=s["is_start"],
                is_end=s["is_end"],
            )
            self.db.add(state)
            await self.db.commit()
            await self.db.refresh(state)
            state_objects.append(state)

        for from_idx, to_idx, label in tmpl["transitions"]:
            transition = FlowTransition(
                flow_id=flow_id,
                from_state_id=state_objects[from_idx].id,
                to_state_id=state_objects[to_idx].id,
                label=label,
            )
            self.db.add(transition)

        await self.db.commit()
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend
pytest tests/flows/test_service.py -v
# Expected: all PASSED
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/modules/flows/service.py backend/tests/flows/test_service.py
git commit -m "feat: flow service — CRUD, templates, clone, state/transition management"
```

---

## Task 4: Flow Router

**Files:**
- Create: `backend/app/modules/flows/router.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/flows/test_router.py`

- [ ] **Step 1: Write failing tests for flow endpoints**

`backend/tests/flows/test_router.py`:

```python
import pytest


async def _auth_headers(client, email="f@test.com", name="F"):
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Strong1pass", "name": name},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Strong1pass"},
    )
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


async def _create_team(client, headers):
    resp = await client.post("/api/v1/teams", json={"name": "FlowTeam"}, headers=headers)
    return resp.json()["id"]


@pytest.mark.asyncio
async def test_create_flow_blank(client):
    headers = await _auth_headers(client)
    team_id = await _create_team(client, headers)
    resp = await client.post(
        f"/api/v1/teams/{team_id}/flows",
        json={"name": "My Flow"},
        headers=headers,
    )
    assert resp.status_code == 201
    assert resp.json()["name"] == "My Flow"


@pytest.mark.asyncio
async def test_create_flow_with_template(client):
    headers = await _auth_headers(client)
    team_id = await _create_team(client, headers)
    resp = await client.post(
        f"/api/v1/teams/{team_id}/flows",
        json={"name": "Simple Flow", "template": "simple"},
        headers=headers,
    )
    assert resp.status_code == 201
    flow_id = resp.json()["id"]

    detail = await client.get(f"/api/v1/flows/{flow_id}", headers=headers)
    assert detail.status_code == 200
    assert len(detail.json()["states"]) == 3
    assert len(detail.json()["transitions"]) == 2


@pytest.mark.asyncio
async def test_list_team_flows(client):
    headers = await _auth_headers(client)
    team_id = await _create_team(client, headers)
    await client.post(f"/api/v1/teams/{team_id}/flows", json={"name": "A"}, headers=headers)
    await client.post(f"/api/v1/teams/{team_id}/flows", json={"name": "B"}, headers=headers)
    resp = await client.get(f"/api/v1/teams/{team_id}/flows", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 2


@pytest.mark.asyncio
async def test_update_flow(client):
    headers = await _auth_headers(client)
    team_id = await _create_team(client, headers)
    create_resp = await client.post(
        f"/api/v1/teams/{team_id}/flows", json={"name": "Old"}, headers=headers
    )
    flow_id = create_resp.json()["id"]
    resp = await client.put(
        f"/api/v1/flows/{flow_id}",
        json={"name": "New", "canvas_layout": {"zoom": 2}},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["name"] == "New"


@pytest.mark.asyncio
async def test_add_state(client):
    headers = await _auth_headers(client)
    team_id = await _create_team(client, headers)
    create_resp = await client.post(
        f"/api/v1/teams/{team_id}/flows", json={"name": "F"}, headers=headers
    )
    flow_id = create_resp.json()["id"]
    resp = await client.post(
        f"/api/v1/flows/{flow_id}/states",
        json={"name": "Test", "shape": "rectangle", "color": "#000", "position_x": 0, "position_y": 0, "is_start": True, "is_end": False},
        headers=headers,
    )
    assert resp.status_code == 201
    assert resp.json()["name"] == "Test"


@pytest.mark.asyncio
async def test_add_transition(client):
    headers = await _auth_headers(client)
    team_id = await _create_team(client, headers)
    create_resp = await client.post(
        f"/api/v1/teams/{team_id}/flows",
        json={"name": "F", "template": "simple"},
        headers=headers,
    )
    flow_id = create_resp.json()["id"]
    detail = await client.get(f"/api/v1/flows/{flow_id}", headers=headers)
    states = detail.json()["states"]

    resp = await client.post(
        f"/api/v1/flows/{flow_id}/transitions",
        json={"from_state_id": states[1]["id"], "to_state_id": states[0]["id"], "label": "Reject"},
        headers=headers,
    )
    assert resp.status_code == 201
    assert resp.json()["label"] == "Reject"


@pytest.mark.asyncio
async def test_delete_state(client):
    headers = await _auth_headers(client)
    team_id = await _create_team(client, headers)
    create_resp = await client.post(
        f"/api/v1/teams/{team_id}/flows", json={"name": "F"}, headers=headers
    )
    flow_id = create_resp.json()["id"]
    state_resp = await client.post(
        f"/api/v1/flows/{flow_id}/states",
        json={"name": "Temp", "shape": "circle", "color": "#000", "position_x": 0, "position_y": 0, "is_start": False, "is_end": False},
        headers=headers,
    )
    state_id = state_resp.json()["id"]
    resp = await client.delete(f"/api/v1/flows/{flow_id}/states/{state_id}", headers=headers)
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_clone_flow(client):
    headers = await _auth_headers(client)
    team_id = await _create_team(client, headers)
    create_resp = await client.post(
        f"/api/v1/teams/{team_id}/flows",
        json={"name": "Original", "template": "simple"},
        headers=headers,
    )
    flow_id = create_resp.json()["id"]
    resp = await client.post(f"/api/v1/flows/{flow_id}/clone", headers=headers)
    assert resp.status_code == 201
    assert resp.json()["name"] == "Original (copy)"


@pytest.mark.asyncio
async def test_non_member_cannot_access_flows(client):
    headers_owner = await _auth_headers(client, email="own@test.com", name="Owner")
    headers_other = await _auth_headers(client, email="other@test.com", name="Other")
    team_id = await _create_team(client, headers_owner)

    resp = await client.get(f"/api/v1/teams/{team_id}/flows", headers=headers_other)
    assert resp.status_code == 403
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/flows/test_router.py -v
# Expected: FAIL — 404
```

- [ ] **Step 3: Create flow router**

`backend/app/modules/flows/router.py`:

```python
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
```

- [ ] **Step 4: Mount flow router in main.py**

Add to `create_app()` in `backend/app/main.py`:

```python
from app.modules.flows.router import router as flows_router
app.include_router(flows_router)
```

- [ ] **Step 5: Run all tests**

```bash
cd backend
pytest -v
# Expected: all PASSED
```

- [ ] **Step 6: Commit**

```bash
git add backend/app/modules/flows/router.py backend/app/main.py backend/tests/flows/
git commit -m "feat: flow API endpoints — CRUD, states, transitions, clone"
```

---

## Task 5: Alembic Migration for Flows

**Files:**
- Create: `backend/alembic/versions/002_flows.py`
- Modify: `backend/alembic/env.py`

- [ ] **Step 1: Update alembic/env.py to import flow models**

Add after the existing model imports:

```python
from app.modules.flows.models import Flow, FlowState, FlowTransition  # noqa: F401
```

- [ ] **Step 2: Create migration**

`backend/alembic/versions/002_flows.py`:

```python
"""flows: flows, flow_states, flow_transitions

Revision ID: 002
Revises: 001
Create Date: 2026-04-01
"""
from alembic import op
import sqlalchemy as sa

revision = "002"
down_revision = "001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "flows",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("team_id", sa.String(36), sa.ForeignKey("teams.id"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("is_template", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("canvas_layout", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("created_by", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "flow_states",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("flow_id", sa.String(36), sa.ForeignKey("flows.id"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("shape", sa.String(50), nullable=False),
        sa.Column("color", sa.String(20), nullable=False),
        sa.Column("position_x", sa.Float, nullable=False),
        sa.Column("position_y", sa.Float, nullable=False),
        sa.Column("is_start", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("is_end", sa.Boolean, nullable=False, server_default="false"),
    )

    op.create_table(
        "flow_transitions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("flow_id", sa.String(36), sa.ForeignKey("flows.id"), nullable=False),
        sa.Column("from_state_id", sa.String(36), sa.ForeignKey("flow_states.id"), nullable=False),
        sa.Column("to_state_id", sa.String(36), sa.ForeignKey("flow_states.id"), nullable=False),
        sa.Column("label", sa.String(255), nullable=True),
        sa.Column("condition", sa.JSON, nullable=False, server_default="{}"),
    )


def downgrade():
    op.drop_table("flow_transitions")
    op.drop_table("flow_states")
    op.drop_table("flows")
```

- [ ] **Step 3: Run all backend tests**

```bash
cd backend
pytest -v
# Expected: all PASSED
```

- [ ] **Step 4: Commit**

```bash
git add backend/alembic/
git commit -m "feat: Alembic migration for flows, flow_states, flow_transitions"
```

---

## Task 6: Frontend Flow Types + API

**Files:**
- Create: `frontend/src/types/flow.ts`
- Create: `frontend/src/api/flows.ts`
- Create: `frontend/src/hooks/useFlows.ts`

- [ ] **Step 1: Create flow types**

`frontend/src/types/flow.ts`:

```typescript
export interface FlowState {
  id: string;
  flow_id: string;
  name: string;
  shape: "rectangle" | "rounded_rectangle" | "diamond" | "parallelogram" | "circle";
  color: string;
  position_x: number;
  position_y: number;
  is_start: boolean;
  is_end: boolean;
}

export interface FlowTransition {
  id: string;
  flow_id: string;
  from_state_id: string;
  to_state_id: string;
  label: string | null;
  condition: Record<string, unknown>;
}

export interface Flow {
  id: string;
  team_id: string;
  name: string;
  description: string | null;
  is_template: boolean;
  created_by: string;
  created_at: string;
}

export interface FlowDetail extends Flow {
  canvas_layout: Record<string, unknown>;
  states: FlowState[];
  transitions: FlowTransition[];
}
```

- [ ] **Step 2: Create flows API module**

`frontend/src/api/flows.ts`:

```typescript
import api from "./client";
import type { Flow, FlowDetail, FlowState, FlowTransition } from "../types/flow";

export async function createFlow(
  teamId: string,
  name: string,
  template?: string
): Promise<Flow> {
  const { data } = await api.post<Flow>(`/teams/${teamId}/flows`, {
    name,
    template,
  });
  return data;
}

export async function listFlows(teamId: string): Promise<Flow[]> {
  const { data } = await api.get<Flow[]>(`/teams/${teamId}/flows`);
  return data;
}

export async function getFlowDetail(flowId: string): Promise<FlowDetail> {
  const { data } = await api.get<FlowDetail>(`/flows/${flowId}`);
  return data;
}

export async function updateFlow(
  flowId: string,
  updates: { name?: string; description?: string; canvas_layout?: Record<string, unknown> }
): Promise<Flow> {
  const { data } = await api.put<Flow>(`/flows/${flowId}`, updates);
  return data;
}

export async function addState(
  flowId: string,
  state: {
    name: string;
    shape: string;
    color: string;
    position_x: number;
    position_y: number;
    is_start: boolean;
    is_end: boolean;
  }
): Promise<FlowState> {
  const { data } = await api.post<FlowState>(`/flows/${flowId}/states`, state);
  return data;
}

export async function deleteState(flowId: string, stateId: string): Promise<void> {
  await api.delete(`/flows/${flowId}/states/${stateId}`);
}

export async function addTransition(
  flowId: string,
  transition: { from_state_id: string; to_state_id: string; label?: string }
): Promise<FlowTransition> {
  const { data } = await api.post<FlowTransition>(
    `/flows/${flowId}/transitions`,
    transition
  );
  return data;
}

export async function cloneFlow(flowId: string): Promise<Flow> {
  const { data } = await api.post<Flow>(`/flows/${flowId}/clone`);
  return data;
}
```

- [ ] **Step 3: Create useFlows hooks**

`frontend/src/hooks/useFlows.ts`:

```typescript
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  listFlows,
  createFlow,
  getFlowDetail,
  updateFlow,
  addState,
  deleteState,
  addTransition,
  cloneFlow,
} from "../api/flows";

export function useFlows(teamId: string) {
  return useQuery({
    queryKey: ["teams", teamId, "flows"],
    queryFn: () => listFlows(teamId),
    enabled: !!teamId,
  });
}

export function useFlowDetail(flowId: string) {
  return useQuery({
    queryKey: ["flows", flowId],
    queryFn: () => getFlowDetail(flowId),
    enabled: !!flowId,
  });
}

export function useCreateFlow(teamId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ name, template }: { name: string; template?: string }) =>
      createFlow(teamId, name, template),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ["teams", teamId, "flows"] }),
  });
}

export function useUpdateFlow(flowId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (updates: { name?: string; description?: string; canvas_layout?: Record<string, unknown> }) =>
      updateFlow(flowId, updates),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ["flows", flowId] }),
  });
}

export function useAddState(flowId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (state: Parameters<typeof addState>[1]) => addState(flowId, state),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ["flows", flowId] }),
  });
}

export function useDeleteState(flowId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (stateId: string) => deleteState(flowId, stateId),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ["flows", flowId] }),
  });
}

export function useAddTransition(flowId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (t: { from_state_id: string; to_state_id: string; label?: string }) =>
      addTransition(flowId, t),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ["flows", flowId] }),
  });
}

export function useCloneFlow() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (flowId: string) => cloneFlow(flowId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["teams"] }),
  });
}
```

- [ ] **Step 4: Commit**

```bash
git add frontend/src/types/flow.ts frontend/src/api/flows.ts frontend/src/hooks/useFlows.ts
git commit -m "feat: frontend flow types, API client, and React Query hooks"
```

---

## Task 7: Flow List + Create Flow Modal

**Files:**
- Create: `frontend/src/components/flows/FlowList.tsx`
- Create: `frontend/src/components/flows/CreateFlowModal.tsx`
- Modify: `frontend/src/pages/TeamDashboardPage.tsx`

- [ ] **Step 1: Create FlowList component**

`frontend/src/components/flows/FlowList.tsx`:

```typescript
import { Link } from "react-router-dom";
import type { Flow } from "../../types/flow";

interface FlowListProps {
  flows: Flow[];
  teamId: string;
}

export function FlowList({ flows, teamId }: FlowListProps) {
  if (flows.length === 0) {
    return (
      <div className="mt-12 text-center">
        <p className="text-gray-500">No flows yet. Create your first one.</p>
      </div>
    );
  }

  return (
    <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {flows.map((flow) => (
        <Link
          key={flow.id}
          to={`/teams/${teamId}/flows/${flow.id}/design`}
          className="block rounded-lg border border-gray-200 bg-white p-6 shadow-sm hover:shadow-md transition-shadow"
        >
          <h3 className="text-lg font-semibold text-gray-900">{flow.name}</h3>
          {flow.description && (
            <p className="mt-1 text-sm text-gray-500 line-clamp-2">{flow.description}</p>
          )}
        </Link>
      ))}
    </div>
  );
}
```

- [ ] **Step 2: Create CreateFlowModal with template picker**

`frontend/src/components/flows/CreateFlowModal.tsx`:

```typescript
import { useState } from "react";

const TEMPLATES = [
  { value: "", label: "Blank canvas", description: "Start from scratch" },
  { value: "simple", label: "Simple", description: "To Do → In Progress → Done" },
  { value: "standard", label: "Standard", description: "Backlog → Assigned → In Progress → Review → Done" },
  { value: "bug_tracking", label: "Bug Tracking", description: "Reported → Triaged → In Progress → Testing → Resolved → Closed" },
];

interface CreateFlowModalProps {
  open: boolean;
  onClose: () => void;
  onSubmit: (name: string, template?: string) => void;
  loading?: boolean;
}

export function CreateFlowModal({ open, onClose, onSubmit, loading }: CreateFlowModalProps) {
  const [name, setName] = useState("");
  const [template, setTemplate] = useState("");

  if (!open) return null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit(name, template || undefined);
    setName("");
    setTemplate("");
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="w-full max-w-lg rounded-lg bg-white p-6 shadow-xl">
        <h2 className="text-lg font-semibold text-gray-900">Create a flow</h2>
        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div>
            <label htmlFor="flow-name" className="block text-sm font-medium text-gray-700">
              Flow name
            </label>
            <input
              id="flow-name"
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Template</label>
            <div className="space-y-2">
              {TEMPLATES.map((t) => (
                <label
                  key={t.value}
                  className={`flex items-start gap-3 rounded-md border p-3 cursor-pointer ${
                    template === t.value ? "border-blue-500 bg-blue-50" : "border-gray-200 hover:border-gray-300"
                  }`}
                >
                  <input
                    type="radio"
                    name="template"
                    value={t.value}
                    checked={template === t.value}
                    onChange={(e) => setTemplate(e.target.value)}
                    className="mt-0.5"
                  />
                  <div>
                    <div className="text-sm font-medium text-gray-900">{t.label}</div>
                    <div className="text-xs text-gray-500">{t.description}</div>
                  </div>
                </label>
              ))}
            </div>
          </div>
          <div className="flex justify-end gap-3">
            <button type="button" onClick={onClose} className="rounded-md px-4 py-2 text-sm text-gray-700 hover:bg-gray-100">Cancel</button>
            <button type="submit" disabled={loading} className="rounded-md bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-700 disabled:opacity-50">
              {loading ? "Creating..." : "Create"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
```

- [ ] **Step 3: Update TeamDashboardPage to use FlowList**

Replace `frontend/src/pages/TeamDashboardPage.tsx`:

```typescript
import { useState } from "react";
import { useParams } from "react-router-dom";
import { useFlows, useCreateFlow } from "../hooks/useFlows";
import { FlowList } from "../components/flows/FlowList";
import { CreateFlowModal } from "../components/flows/CreateFlowModal";

export default function TeamDashboardPage() {
  const { teamId } = useParams<{ teamId: string }>();
  const { data: flows, isLoading } = useFlows(teamId!);
  const createFlow = useCreateFlow(teamId!);
  const [showCreate, setShowCreate] = useState(false);

  const handleCreate = (name: string, template?: string) => {
    createFlow.mutate({ name, template }, { onSuccess: () => setShowCreate(false) });
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center py-20">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-blue-600 border-t-transparent" />
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl px-4 py-12">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold text-gray-900">Flows</h1>
        <button
          onClick={() => setShowCreate(true)}
          className="rounded-md bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-700"
        >
          New flow
        </button>
      </div>
      <FlowList flows={flows || []} teamId={teamId!} />
      <CreateFlowModal
        open={showCreate}
        onClose={() => setShowCreate(false)}
        onSubmit={handleCreate}
        loading={createFlow.isPending}
      />
    </div>
  );
}
```

- [ ] **Step 4: Run frontend tests**

```bash
cd frontend
npx vitest run
# Expected: all PASSED (existing tests still pass)
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/
git commit -m "feat: flow list page with template-based creation modal"
```

---

## Task 8: React Flow Canvas — StateNode + FlowCanvas

**Files:**
- Create: `frontend/src/components/flows/canvas/nodes/StateNode.tsx`
- Create: `frontend/src/components/flows/canvas/nodes/nodeTypes.ts`
- Create: `frontend/src/components/flows/canvas/edges/TransitionEdge.tsx`
- Create: `frontend/src/components/flows/canvas/FlowCanvas.tsx`

- [ ] **Step 1: Install React Flow**

```bash
cd /home/technedict/Desktop/creations/flow/frontend
npm install @xyflow/react
```

- [ ] **Step 2: Create StateNode component**

`frontend/src/components/flows/canvas/nodes/StateNode.tsx`:

```typescript
import { memo } from "react";
import { Handle, Position, type NodeProps } from "@xyflow/react";

interface StateNodeData {
  label: string;
  shape: string;
  color: string;
  isStart: boolean;
  isEnd: boolean;
  onSelect: (id: string) => void;
  [key: string]: unknown;
}

const shapeStyles: Record<string, string> = {
  rectangle: "rounded-md",
  rounded_rectangle: "rounded-xl",
  diamond: "rotate-45 rounded-sm",
  parallelogram: "skew-x-[-12deg] rounded-md",
  circle: "rounded-full",
};

function StateNode({ id, data }: NodeProps) {
  const nodeData = data as StateNodeData;
  const shape = shapeStyles[nodeData.shape] || "rounded-md";
  const isDiamond = nodeData.shape === "diamond";

  return (
    <div
      className={`border-2 bg-white shadow-sm cursor-pointer hover:shadow-md transition-shadow ${shape}`}
      style={{ borderColor: nodeData.color, minWidth: isDiamond ? 80 : 120, minHeight: isDiamond ? 80 : 48 }}
      onClick={() => nodeData.onSelect(id)}
    >
      <div className={`flex items-center justify-center px-4 py-3 text-sm font-medium text-gray-900 ${isDiamond ? "-rotate-45" : ""} ${nodeData.shape === "parallelogram" ? "skew-x-[12deg]" : ""}`}>
        {nodeData.label}
      </div>
      <Handle type="target" position={Position.Left} className="!bg-gray-400 !w-2 !h-2" />
      <Handle type="source" position={Position.Right} className="!bg-gray-400 !w-2 !h-2" />
    </div>
  );
}

export default memo(StateNode);
```

- [ ] **Step 3: Create nodeTypes registry**

`frontend/src/components/flows/canvas/nodes/nodeTypes.ts`:

```typescript
import StateNode from "./StateNode";

export const nodeTypes = {
  stateNode: StateNode,
};
```

- [ ] **Step 4: Create TransitionEdge**

`frontend/src/components/flows/canvas/edges/TransitionEdge.tsx`:

```typescript
import { BaseEdge, EdgeLabelRenderer, getStraightPath, type EdgeProps } from "@xyflow/react";

export default function TransitionEdge({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  label,
  style,
}: EdgeProps) {
  const [edgePath, labelX, labelY] = getStraightPath({
    sourceX,
    sourceY,
    targetX,
    targetY,
  });

  return (
    <>
      <BaseEdge id={id} path={edgePath} style={style} />
      {label && (
        <EdgeLabelRenderer>
          <div
            className="absolute bg-white border border-gray-200 rounded px-2 py-0.5 text-xs text-gray-600 pointer-events-none"
            style={{ transform: `translate(-50%, -50%) translate(${labelX}px, ${labelY}px)` }}
          >
            {label}
          </div>
        </EdgeLabelRenderer>
      )}
    </>
  );
}
```

- [ ] **Step 5: Create FlowCanvas wrapper**

`frontend/src/components/flows/canvas/FlowCanvas.tsx`:

```typescript
import { useCallback, useMemo } from "react";
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  useNodesState,
  useEdgesState,
  addEdge,
  type Connection,
  type Node,
  type Edge,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { nodeTypes } from "./nodes/nodeTypes";
import TransitionEdge from "./edges/TransitionEdge";
import type { FlowDetail } from "../../../types/flow";

const edgeTypes = { transition: TransitionEdge };

interface FlowCanvasProps {
  flowDetail: FlowDetail;
  onSelectNode: (stateId: string | null) => void;
  onAddEdge: (from: string, to: string) => void;
  onNodeDragStop: (nodeId: string, x: number, y: number) => void;
}

export function FlowCanvas({ flowDetail, onSelectNode, onAddEdge, onNodeDragStop }: FlowCanvasProps) {
  const initialNodes: Node[] = useMemo(
    () =>
      flowDetail.states.map((s) => ({
        id: s.id,
        type: "stateNode",
        position: { x: s.position_x, y: s.position_y },
        data: {
          label: s.name,
          shape: s.shape,
          color: s.color,
          isStart: s.is_start,
          isEnd: s.is_end,
          onSelect: onSelectNode,
        },
      })),
    [flowDetail.states, onSelectNode]
  );

  const initialEdges: Edge[] = useMemo(
    () =>
      flowDetail.transitions.map((t) => ({
        id: t.id,
        source: t.from_state_id,
        target: t.to_state_id,
        type: "transition",
        label: t.label || undefined,
      })),
    [flowDetail.transitions]
  );

  const [nodes, setNodes, onNodesChange] = useNodesState(initialNodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState(initialEdges);

  const onConnect = useCallback(
    (connection: Connection) => {
      if (connection.source && connection.target) {
        onAddEdge(connection.source, connection.target);
        setEdges((eds) => addEdge({ ...connection, type: "transition" }, eds));
      }
    },
    [onAddEdge, setEdges]
  );

  const handleNodeDragStop = useCallback(
    (_: unknown, node: Node) => {
      onNodeDragStop(node.id, node.position.x, node.position.y);
    },
    [onNodeDragStop]
  );

  return (
    <div className="h-full w-full">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        onNodeDragStop={handleNodeDragStop}
        onPaneClick={() => onSelectNode(null)}
        nodeTypes={nodeTypes}
        edgeTypes={edgeTypes}
        fitView
        className="bg-gray-50"
      >
        <Background gap={16} size={1} color="#e5e7eb" />
        <Controls />
        <MiniMap />
      </ReactFlow>
    </div>
  );
}
```

- [ ] **Step 6: Commit**

```bash
git add frontend/src/components/flows/canvas/
git commit -m "feat: React Flow canvas with custom StateNode shapes and TransitionEdge"
```

---

## Task 9: State Config Panel + Flow Designer Page

**Files:**
- Create: `frontend/src/components/flows/canvas/panels/StateConfigPanel.tsx`
- Create: `frontend/src/pages/FlowDesignerPage.tsx`
- Modify: `frontend/src/App.tsx`

- [ ] **Step 1: Create StateConfigPanel**

`frontend/src/components/flows/canvas/panels/StateConfigPanel.tsx`:

```typescript
import type { FlowState } from "../../../../types/flow";

interface StateConfigPanelProps {
  state: FlowState;
  onClose: () => void;
  onDelete: (stateId: string) => void;
}

export function StateConfigPanel({ state, onClose, onDelete }: StateConfigPanelProps) {
  return (
    <div className="absolute right-0 top-0 h-full w-72 border-l border-gray-200 bg-white p-4 shadow-lg z-10">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-gray-900">State Configuration</h3>
        <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-lg">&times;</button>
      </div>

      <div className="mt-4 space-y-3">
        <div>
          <label className="block text-xs font-medium text-gray-500">Name</label>
          <p className="text-sm text-gray-900">{state.name}</p>
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-500">Shape</label>
          <p className="text-sm text-gray-900 capitalize">{state.shape.replace("_", " ")}</p>
        </div>
        <div>
          <label className="block text-xs font-medium text-gray-500">Color</label>
          <div className="flex items-center gap-2">
            <div className="h-5 w-5 rounded border" style={{ backgroundColor: state.color }} />
            <span className="text-sm text-gray-600">{state.color}</span>
          </div>
        </div>
        <div className="flex gap-4">
          <div>
            <label className="block text-xs font-medium text-gray-500">Start state</label>
            <p className="text-sm text-gray-900">{state.is_start ? "Yes" : "No"}</p>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-500">End state</label>
            <p className="text-sm text-gray-900">{state.is_end ? "Yes" : "No"}</p>
          </div>
        </div>
      </div>

      <div className="mt-6 border-t pt-4">
        <button
          onClick={() => onDelete(state.id)}
          className="w-full rounded-md bg-red-50 px-3 py-2 text-sm text-red-600 hover:bg-red-100"
        >
          Delete state
        </button>
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Create FlowDesignerPage**

`frontend/src/pages/FlowDesignerPage.tsx`:

```typescript
import { useState, useCallback } from "react";
import { useParams, Link } from "react-router-dom";
import { useFlowDetail, useAddState, useDeleteState, useAddTransition, useUpdateFlow } from "../hooks/useFlows";
import { FlowCanvas } from "../components/flows/canvas/FlowCanvas";
import { StateConfigPanel } from "../components/flows/canvas/panels/StateConfigPanel";
import type { FlowState } from "../types/flow";

const SHAPES = [
  { value: "rounded_rectangle", label: "Start/End", color: "#10B981" },
  { value: "rectangle", label: "Process", color: "#3B82F6" },
  { value: "diamond", label: "Decision", color: "#8B5CF6" },
  { value: "parallelogram", label: "I/O", color: "#F59E0B" },
  { value: "circle", label: "Milestone", color: "#6B7280" },
] as const;

export default function FlowDesignerPage() {
  const { teamId, flowId } = useParams<{ teamId: string; flowId: string }>();
  const { data: flowDetail, isLoading } = useFlowDetail(flowId!);
  const addState = useAddState(flowId!);
  const deleteState = useDeleteState(flowId!);
  const addTransition = useAddTransition(flowId!);
  const updateFlow = useUpdateFlow(flowId!);
  const [selectedStateId, setSelectedStateId] = useState<string | null>(null);

  const selectedState: FlowState | undefined = flowDetail?.states.find(
    (s) => s.id === selectedStateId
  );

  const handleAddNode = (shape: string, color: string) => {
    addState.mutate({
      name: "New State",
      shape,
      color,
      position_x: 300 + Math.random() * 200,
      position_y: 200 + Math.random() * 100,
      is_start: false,
      is_end: false,
    });
  };

  const handleAddEdge = useCallback(
    (from: string, to: string) => {
      addTransition.mutate({ from_state_id: from, to_state_id: to });
    },
    [addTransition]
  );

  const handleNodeDragStop = useCallback(
    (_nodeId: string, _x: number, _y: number) => {
      // Position updates will be saved with canvas_layout in a future enhancement
    },
    []
  );

  const handleDeleteState = (stateId: string) => {
    deleteState.mutate(stateId);
    setSelectedStateId(null);
  };

  if (isLoading || !flowDetail) {
    return (
      <div className="flex items-center justify-center py-20">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-blue-600 border-t-transparent" />
      </div>
    );
  }

  return (
    <div className="flex h-[calc(100vh-56px)] flex-col">
      {/* Toolbar */}
      <div className="flex items-center gap-2 border-b border-gray-200 bg-white px-4 py-2">
        <Link
          to={`/teams/${teamId}/flows`}
          className="text-sm text-gray-500 hover:text-gray-700"
        >
          &larr; Back
        </Link>
        <span className="text-sm text-gray-300">|</span>
        <span className="text-sm font-medium text-gray-900">{flowDetail.name}</span>
        <div className="ml-auto flex items-center gap-1">
          {SHAPES.map((s) => (
            <button
              key={s.value}
              onClick={() => handleAddNode(s.value, s.color)}
              className="rounded px-2 py-1 text-xs text-gray-600 hover:bg-gray-100"
              title={`Add ${s.label}`}
            >
              + {s.label}
            </button>
          ))}
        </div>
      </div>

      {/* Canvas */}
      <div className="relative flex-1">
        <FlowCanvas
          flowDetail={flowDetail}
          onSelectNode={setSelectedStateId}
          onAddEdge={handleAddEdge}
          onNodeDragStop={handleNodeDragStop}
        />
        {selectedState && (
          <StateConfigPanel
            state={selectedState}
            onClose={() => setSelectedStateId(null)}
            onDelete={handleDeleteState}
          />
        )}
      </div>
    </div>
  );
}
```

- [ ] **Step 3: Add route in App.tsx**

Add the import and route to `frontend/src/App.tsx`:

```typescript
import FlowDesignerPage from "./pages/FlowDesignerPage";

// Add inside Routes, as a protected route:
<Route
  path="/teams/:teamId/flows/:flowId/design"
  element={
    <ProtectedRoute>
      <FlowDesignerPage />
    </ProtectedRoute>
  }
/>
```

- [ ] **Step 4: Run all frontend tests**

```bash
cd frontend
npx vitest run
# Expected: all PASSED
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/
git commit -m "feat: flow designer page with canvas, config panel, and node toolbar"
```

---

## Summary

**Plan 2 delivers:**
- Flow, FlowState, FlowTransition backend models with full CRUD
- 3 preset templates (Simple, Standard, Bug Tracking) applied on creation
- Flow cloning
- Complete API: create/list/get/update flows, add/delete states, add transitions, clone
- Alembic migration for flow tables
- Frontend: flow list page, template-based creation modal
- React Flow canvas with custom shape nodes, transition edges, config side panel
- Node toolbar for adding states by shape type

**What comes next:**
- **Plan 3: Task Management** — Task model, assignment engine, Kanban board, WebSocket real-time
- **Plan 4: Integrations** — Webhooks, Slack, Notion, Google Meet, API keys
