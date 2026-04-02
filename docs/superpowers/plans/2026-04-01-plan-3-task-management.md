# Plan 3: Task Management — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the task management system — task CRUD with transition validation, assignment engine (manual/rule-based/claim/round-robin), Kanban task board frontend, WebSocket real-time updates, and in-app notifications.

**Architecture:** Adds `tasks` and `notifications` modules to the backend. Tasks are scoped to flows, transitions validated against flow edges. The assignment engine evaluates rules in priority order. Frontend adds a Kanban board view with drag-to-transition, detail drawer, and WebSocket-driven live updates.

**Tech Stack:** Backend: same stack + FastAPI WebSocket support. Frontend: adds `@hello-pangea/dnd` for drag-and-drop between Kanban columns.

---

## File Structure

### Backend (new files)

```
backend/app/modules/tasks/
├── __init__.py
├── models.py         # Task, TaskHistory, AssignmentRule
├── schemas.py        # Task/history/rule Pydantic schemas
├── service.py        # Task CRUD, transition validation, history
├── assignment.py     # Assignment engine (manual, rule-based, claim, round-robin)
├── router.py         # Task + assignment rule endpoints

backend/app/modules/notifications/
├── __init__.py
├── models.py         # Notification model
├── service.py        # Create/list/mark-read notifications
├── router.py         # Notification endpoints

backend/app/realtime/
├── __init__.py
├── manager.py        # WebSocket connection manager
├── router.py         # WS /ws/tasks/{flow_id} endpoint

backend/tests/tasks/
├── __init__.py
├── test_service.py
├── test_assignment.py
├── test_router.py

backend/tests/notifications/
├── __init__.py
├── test_router.py
```

### Frontend (new files)

```
frontend/src/
├── types/task.ts
├── api/tasks.ts
├── hooks/useTasks.ts
├── hooks/useWebSocket.ts
├── components/board/
│   ├── TaskBoard.tsx            # Kanban columns layout
│   ├── BoardColumn.tsx          # Single column (state)
│   ├── TaskCard.tsx             # Card in column
│   ├── TaskDetailDrawer.tsx     # Slide-over detail view
│   ├── CreateTaskModal.tsx      # New task form
│   └── BoardFilters.tsx         # Filter bar
├── pages/
│   └── TaskBoardPage.tsx        # Board page
```

---

## Task 1: Task + TaskHistory + AssignmentRule Models

**Files:**
- Create: `backend/app/modules/tasks/__init__.py`
- Create: `backend/app/modules/tasks/models.py`
- Create: `backend/tests/tasks/__init__.py`
- Create: `backend/tests/tasks/test_service.py`

- [ ] **Step 1: Write failing test for Task model**

`backend/tests/tasks/test_service.py`:

```python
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
    assert task.metadata == {}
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/tasks/test_service.py::test_create_task -v
# Expected: FAIL — ImportError
```

- [ ] **Step 3: Create task models**

`backend/app/modules/tasks/__init__.py` — empty

`backend/app/modules/tasks/models.py`:

```python
import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    flow_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("flows.id"), nullable=False
    )
    current_state_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("flow_states.id"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    assigned_to: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=True
    )
    created_by: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    priority: Mapped[str] = mapped_column(
        String(20), nullable=False, default="medium"
    )
    due_date: Mapped[datetime | None] = mapped_column(Date, nullable=True)
    metadata: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class TaskHistory(Base):
    __tablename__ = "task_history"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    task_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tasks.id"), nullable=False
    )
    from_state_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("flow_states.id"), nullable=True
    )
    to_state_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("flow_states.id"), nullable=True
    )
    changed_by: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    assigned_to: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=True
    )
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class AssignmentRule(Base):
    __tablename__ = "assignment_rules"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    flow_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("flows.id"), nullable=False
    )
    state_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("flow_states.id"), nullable=True
    )
    rule_type: Mapped[str] = mapped_column(String(30), nullable=False)
    config: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    priority_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend
pytest tests/tasks/test_service.py -v
# Expected: all PASSED
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/modules/tasks/ backend/tests/tasks/
git commit -m "feat: Task, TaskHistory, AssignmentRule models"
```

---

## Task 2: Task Schemas

**Files:**
- Create: `backend/app/modules/tasks/schemas.py`

- [ ] **Step 1: Write failing tests for schemas**

Add to `backend/tests/tasks/test_service.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/tasks/test_service.py::test_create_task_request -v
# Expected: FAIL — ImportError
```

- [ ] **Step 3: Create schemas**

`backend/app/modules/tasks/schemas.py`:

```python
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel


Priority = Literal["low", "medium", "high", "urgent"]
RuleType = Literal["auto_assign", "round_robin", "claim_pool", "conditional"]


class CreateTaskRequest(BaseModel):
    title: str
    description: str | None = None
    priority: Priority = "medium"
    due_date: date | None = None
    assigned_to: str | None = None
    metadata: dict = {}


class UpdateTaskRequest(BaseModel):
    title: str | None = None
    description: str | None = None
    priority: Priority | None = None
    due_date: date | None = None
    metadata: dict | None = None


class TransitionRequest(BaseModel):
    to_state_id: str
    comment: str | None = None


class AssignRequest(BaseModel):
    user_id: str


class TaskResponse(BaseModel):
    id: str
    flow_id: str
    current_state_id: str
    title: str
    description: str | None
    assigned_to: str | None
    created_by: str
    priority: str
    due_date: date | None
    metadata: dict
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TaskHistoryResponse(BaseModel):
    id: str
    task_id: str
    from_state_id: str | None
    to_state_id: str | None
    changed_by: str
    assigned_to: str | None
    comment: str | None
    timestamp: datetime

    model_config = {"from_attributes": True}


class CreateRuleRequest(BaseModel):
    state_id: str | None = None
    rule_type: RuleType
    config: dict = {}
    priority_order: int = 0


class UpdateRuleRequest(BaseModel):
    rule_type: RuleType | None = None
    config: dict | None = None
    priority_order: int | None = None


class RuleResponse(BaseModel):
    id: str
    flow_id: str
    state_id: str | None
    rule_type: str
    config: dict
    priority_order: int

    model_config = {"from_attributes": True}
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend
pytest tests/tasks/test_service.py -v
# Expected: all PASSED
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/modules/tasks/schemas.py backend/tests/tasks/test_service.py
git commit -m "feat: task and assignment rule Pydantic schemas"
```

---

## Task 3: Task Service (CRUD + Transition Validation + History)

**Files:**
- Create: `backend/app/modules/tasks/service.py`
- Test: `backend/tests/tasks/test_service.py`

- [ ] **Step 1: Write failing tests for task service**

Add to `backend/tests/tasks/test_service.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/tasks/test_service.py::test_create_task_enters_start_state -v
# Expected: FAIL — ImportError
```

- [ ] **Step 3: Implement task service**

`backend/app/modules/tasks/service.py`:

```python
from datetime import date
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.flows.models import Flow, FlowState, FlowTransition
from app.modules.tasks.models import Task, TaskHistory
from app.shared.exceptions import AppException, ConflictError, NotFoundError


class InvalidTransitionError(AppException):
    def __init__(self, detail: str = "Invalid transition"):
        super().__init__(status_code=400, detail=detail, code="INVALID_TRANSITION")


class TaskService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_task(
        self,
        flow_id: str,
        title: str,
        created_by: str,
        description: str | None = None,
        priority: str = "medium",
        due_date: date | None = None,
        assigned_to: str | None = None,
        metadata: dict | None = None,
    ) -> Task:
        # Find start state
        result = await self.db.execute(
            select(FlowState).where(
                FlowState.flow_id == flow_id, FlowState.is_start == True
            )
        )
        start_state = result.scalar_one_or_none()
        if not start_state:
            raise NotFoundError("Flow has no start state")

        task = Task(
            flow_id=flow_id,
            current_state_id=start_state.id,
            title=title,
            description=description,
            created_by=created_by,
            priority=priority,
            due_date=due_date,
            assigned_to=assigned_to,
            metadata=metadata or {},
        )
        self.db.add(task)
        await self.db.commit()
        await self.db.refresh(task)
        return task

    async def get_task(self, task_id: str) -> Task:
        result = await self.db.execute(select(Task).where(Task.id == task_id))
        task = result.scalar_one_or_none()
        if not task:
            raise NotFoundError("Task not found")
        return task

    async def list_tasks(
        self,
        flow_id: str,
        state_id: str | None = None,
        assigned_to: str | None = None,
        priority: str | None = None,
    ) -> list[Task]:
        query = select(Task).where(Task.flow_id == flow_id)
        if state_id:
            query = query.where(Task.current_state_id == state_id)
        if assigned_to:
            query = query.where(Task.assigned_to == assigned_to)
        if priority:
            query = query.where(Task.priority == priority)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def update_task(
        self,
        task_id: str,
        title: str | None = None,
        description: str | None = None,
        priority: str | None = None,
        due_date: date | None = None,
        metadata: dict | None = None,
    ) -> Task:
        task = await self.get_task(task_id)
        if title is not None:
            task.title = title
        if description is not None:
            task.description = description
        if priority is not None:
            task.priority = priority
        if due_date is not None:
            task.due_date = due_date
        if metadata is not None:
            task.metadata = metadata
        await self.db.commit()
        await self.db.refresh(task)
        return task

    async def transition_task(
        self,
        task_id: str,
        to_state_id: str,
        changed_by: str,
        comment: str | None = None,
    ) -> Task:
        task = await self.get_task(task_id)

        # Validate transition exists
        result = await self.db.execute(
            select(FlowTransition).where(
                FlowTransition.flow_id == task.flow_id,
                FlowTransition.from_state_id == task.current_state_id,
                FlowTransition.to_state_id == to_state_id,
            )
        )
        transition = result.scalar_one_or_none()
        if not transition:
            # Get valid transitions for error message
            valid_result = await self.db.execute(
                select(FlowTransition).where(
                    FlowTransition.flow_id == task.flow_id,
                    FlowTransition.from_state_id == task.current_state_id,
                )
            )
            valid = [t.to_state_id for t in valid_result.scalars().all()]
            raise InvalidTransitionError(
                f"Cannot transition to this state. Valid targets: {valid}"
            )

        old_state_id = task.current_state_id
        task.current_state_id = to_state_id
        await self.db.commit()
        await self.db.refresh(task)

        # Record history
        history = TaskHistory(
            task_id=task.id,
            from_state_id=old_state_id,
            to_state_id=to_state_id,
            changed_by=changed_by,
            comment=comment,
        )
        self.db.add(history)
        await self.db.commit()

        return task

    async def assign_task(
        self, task_id: str, user_id: str, changed_by: str
    ) -> Task:
        task = await self.get_task(task_id)
        old_assignee = task.assigned_to
        task.assigned_to = user_id
        await self.db.commit()
        await self.db.refresh(task)

        history = TaskHistory(
            task_id=task.id,
            changed_by=changed_by,
            assigned_to=user_id,
            comment=f"Assigned to {user_id}",
        )
        self.db.add(history)
        await self.db.commit()

        return task

    async def claim_task(self, task_id: str, user_id: str) -> Task:
        task = await self.get_task(task_id)
        if task.assigned_to is not None:
            raise ConflictError("Task is already assigned")
        task.assigned_to = user_id
        await self.db.commit()
        await self.db.refresh(task)

        history = TaskHistory(
            task_id=task.id,
            changed_by=user_id,
            assigned_to=user_id,
            comment="Claimed task",
        )
        self.db.add(history)
        await self.db.commit()

        return task

    async def get_task_history(self, task_id: str) -> list[TaskHistory]:
        result = await self.db.execute(
            select(TaskHistory)
            .where(TaskHistory.task_id == task_id)
            .order_by(TaskHistory.timestamp.desc())
        )
        return list(result.scalars().all())
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend
pytest tests/tasks/test_service.py -v
# Expected: all PASSED
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/modules/tasks/service.py backend/tests/tasks/test_service.py
git commit -m "feat: task service — CRUD, transition validation, history, assign, claim"
```

---

## Task 4: Assignment Engine

**Files:**
- Create: `backend/app/modules/tasks/assignment.py`
- Create: `backend/tests/tasks/test_assignment.py`

- [ ] **Step 1: Write failing tests for assignment engine**

`backend/tests/tasks/test_assignment.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/tasks/test_assignment.py -v
# Expected: FAIL — ImportError
```

- [ ] **Step 3: Implement assignment engine**

`backend/app/modules/tasks/assignment.py`:

```python
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.tasks.models import AssignmentRule, Task


class AssignmentEngine:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def evaluate(
        self, flow_id: str, state_id: str
    ) -> str | None:
        """Evaluate assignment rules for a flow+state. Returns user_id or None."""
        # Get rules ordered by priority (state-specific first, then flow-wide)
        result = await self.db.execute(
            select(AssignmentRule)
            .where(
                AssignmentRule.flow_id == flow_id,
                (AssignmentRule.state_id == state_id)
                | (AssignmentRule.state_id == None),
            )
            .order_by(AssignmentRule.priority_order)
        )
        rules = list(result.scalars().all())

        for rule in rules:
            assignee = await self._apply_rule(rule, flow_id)
            if assignee is not None:
                return assignee

        return None

    async def _apply_rule(
        self, rule: AssignmentRule, flow_id: str
    ) -> str | None:
        if rule.rule_type == "auto_assign":
            return rule.config.get("user_id")

        elif rule.rule_type == "round_robin":
            members = rule.config.get("members", [])
            if not members:
                return None
            return await self._round_robin(members, flow_id)

        elif rule.rule_type == "claim_pool":
            return None  # Claim-based: no auto-assignment

        elif rule.rule_type == "conditional":
            # Conditional rules evaluate metadata — stub for now
            return rule.config.get("user_id")

        return None

    async def _round_robin(
        self, member_ids: list[str], flow_id: str
    ) -> str:
        """Pick member with fewest active tasks in this flow."""
        counts = {}
        for member_id in member_ids:
            result = await self.db.execute(
                select(func.count(Task.id)).where(
                    Task.flow_id == flow_id,
                    Task.assigned_to == member_id,
                )
            )
            counts[member_id] = result.scalar() or 0

        return min(counts, key=counts.get)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend
pytest tests/tasks/test_assignment.py -v
# Expected: all PASSED
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/modules/tasks/assignment.py backend/tests/tasks/test_assignment.py
git commit -m "feat: assignment engine — auto_assign, round_robin, claim_pool"
```

---

## Task 5: Task Router + Assignment Rule Router

**Files:**
- Create: `backend/app/modules/tasks/router.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/tasks/test_router.py`

- [ ] **Step 1: Write failing tests for task endpoints**

`backend/tests/tasks/test_router.py`:

```python
import pytest


async def _auth_headers(client, email="tr@test.com", name="TR"):
    await client.post("/api/v1/auth/register", json={"email": email, "password": "Strong1pass", "name": name})
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": "Strong1pass"})
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


async def _create_team_and_flow(client, headers):
    team_resp = await client.post("/api/v1/teams", json={"name": "TaskTeam"}, headers=headers)
    team_id = team_resp.json()["id"]
    flow_resp = await client.post(
        f"/api/v1/teams/{team_id}/flows",
        json={"name": "TF", "template": "simple"},
        headers=headers,
    )
    flow_id = flow_resp.json()["id"]
    detail = await client.get(f"/api/v1/flows/{flow_id}", headers=headers)
    states = detail.json()["states"]
    return team_id, flow_id, states


@pytest.mark.asyncio
async def test_create_task(client):
    headers = await _auth_headers(client)
    team_id, flow_id, states = await _create_team_and_flow(client, headers)

    resp = await client.post(
        f"/api/v1/flows/{flow_id}/tasks",
        json={"title": "My task"},
        headers=headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "My task"
    assert data["current_state_id"] == states[0]["id"]


@pytest.mark.asyncio
async def test_list_tasks(client):
    headers = await _auth_headers(client)
    _, flow_id, _ = await _create_team_and_flow(client, headers)

    await client.post(f"/api/v1/flows/{flow_id}/tasks", json={"title": "A"}, headers=headers)
    await client.post(f"/api/v1/flows/{flow_id}/tasks", json={"title": "B"}, headers=headers)

    resp = await client.get(f"/api/v1/flows/{flow_id}/tasks", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 2


@pytest.mark.asyncio
async def test_get_task_detail(client):
    headers = await _auth_headers(client)
    _, flow_id, _ = await _create_team_and_flow(client, headers)

    create_resp = await client.post(f"/api/v1/flows/{flow_id}/tasks", json={"title": "Detail"}, headers=headers)
    task_id = create_resp.json()["id"]

    resp = await client.get(f"/api/v1/tasks/{task_id}", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["title"] == "Detail"


@pytest.mark.asyncio
async def test_transition_task(client):
    headers = await _auth_headers(client)
    _, flow_id, states = await _create_team_and_flow(client, headers)

    create_resp = await client.post(f"/api/v1/flows/{flow_id}/tasks", json={"title": "Trans"}, headers=headers)
    task_id = create_resp.json()["id"]

    resp = await client.post(
        f"/api/v1/tasks/{task_id}/transition",
        json={"to_state_id": states[1]["id"], "comment": "Starting"},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["current_state_id"] == states[1]["id"]


@pytest.mark.asyncio
async def test_transition_invalid(client):
    headers = await _auth_headers(client)
    _, flow_id, states = await _create_team_and_flow(client, headers)

    create_resp = await client.post(f"/api/v1/flows/{flow_id}/tasks", json={"title": "T"}, headers=headers)
    task_id = create_resp.json()["id"]

    # Try direct To Do → Done (skipping In Progress)
    resp = await client.post(
        f"/api/v1/tasks/{task_id}/transition",
        json={"to_state_id": states[2]["id"]},
        headers=headers,
    )
    assert resp.status_code == 400
    assert resp.json()["code"] == "INVALID_TRANSITION"


@pytest.mark.asyncio
async def test_assign_task(client):
    headers = await _auth_headers(client)
    _, flow_id, _ = await _create_team_and_flow(client, headers)

    create_resp = await client.post(f"/api/v1/flows/{flow_id}/tasks", json={"title": "A"}, headers=headers)
    task_id = create_resp.json()["id"]

    # Get user id
    me_resp = await client.get("/api/v1/auth/me", headers=headers)
    user_id = me_resp.json()["id"]

    resp = await client.post(
        f"/api/v1/tasks/{task_id}/assign",
        json={"user_id": user_id},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["assigned_to"] == user_id


@pytest.mark.asyncio
async def test_claim_task(client):
    headers = await _auth_headers(client)
    _, flow_id, _ = await _create_team_and_flow(client, headers)

    create_resp = await client.post(f"/api/v1/flows/{flow_id}/tasks", json={"title": "C"}, headers=headers)
    task_id = create_resp.json()["id"]

    resp = await client.post(f"/api/v1/tasks/{task_id}/claim", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["assigned_to"] is not None


@pytest.mark.asyncio
async def test_get_task_history(client):
    headers = await _auth_headers(client)
    _, flow_id, states = await _create_team_and_flow(client, headers)

    create_resp = await client.post(f"/api/v1/flows/{flow_id}/tasks", json={"title": "H"}, headers=headers)
    task_id = create_resp.json()["id"]

    await client.post(
        f"/api/v1/tasks/{task_id}/transition",
        json={"to_state_id": states[1]["id"]},
        headers=headers,
    )

    resp = await client.get(f"/api/v1/tasks/{task_id}/history", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 1


@pytest.mark.asyncio
async def test_update_task(client):
    headers = await _auth_headers(client)
    _, flow_id, _ = await _create_team_and_flow(client, headers)

    create_resp = await client.post(f"/api/v1/flows/{flow_id}/tasks", json={"title": "Old"}, headers=headers)
    task_id = create_resp.json()["id"]

    resp = await client.patch(
        f"/api/v1/tasks/{task_id}",
        json={"title": "New", "priority": "urgent"},
        headers=headers,
    )
    assert resp.status_code == 200
    assert resp.json()["title"] == "New"
    assert resp.json()["priority"] == "urgent"


@pytest.mark.asyncio
async def test_create_assignment_rule(client):
    headers = await _auth_headers(client)
    _, flow_id, states = await _create_team_and_flow(client, headers)

    resp = await client.post(
        f"/api/v1/flows/{flow_id}/rules",
        json={"rule_type": "auto_assign", "config": {"user_id": "abc"}, "priority_order": 1},
        headers=headers,
    )
    assert resp.status_code == 201
    assert resp.json()["rule_type"] == "auto_assign"


@pytest.mark.asyncio
async def test_list_assignment_rules(client):
    headers = await _auth_headers(client)
    _, flow_id, _ = await _create_team_and_flow(client, headers)

    await client.post(f"/api/v1/flows/{flow_id}/rules", json={"rule_type": "auto_assign", "config": {}, "priority_order": 1}, headers=headers)
    await client.post(f"/api/v1/flows/{flow_id}/rules", json={"rule_type": "round_robin", "config": {}, "priority_order": 2}, headers=headers)

    resp = await client.get(f"/api/v1/flows/{flow_id}/rules", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 2


@pytest.mark.asyncio
async def test_delete_assignment_rule(client):
    headers = await _auth_headers(client)
    _, flow_id, _ = await _create_team_and_flow(client, headers)

    create_resp = await client.post(
        f"/api/v1/flows/{flow_id}/rules",
        json={"rule_type": "auto_assign", "config": {}, "priority_order": 1},
        headers=headers,
    )
    rule_id = create_resp.json()["id"]

    resp = await client.delete(f"/api/v1/rules/{rule_id}", headers=headers)
    assert resp.status_code == 204
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/tasks/test_router.py -v
# Expected: FAIL — 404
```

- [ ] **Step 3: Create task router**

`backend/app/modules/tasks/router.py`:

```python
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
```

- [ ] **Step 4: Mount task router in main.py**

Add to `create_app()` in `backend/app/main.py`:

```python
from app.modules.tasks.router import router as tasks_router
app.include_router(tasks_router)
```

- [ ] **Step 5: Run all tests**

```bash
cd backend
pytest -v
# Expected: all PASSED
```

- [ ] **Step 6: Commit**

```bash
git add backend/app/modules/tasks/router.py backend/app/main.py backend/tests/tasks/
git commit -m "feat: task and assignment rule API endpoints"
```

---

## Task 6: WebSocket Connection Manager

**Files:**
- Create: `backend/app/realtime/__init__.py`
- Create: `backend/app/realtime/manager.py`
- Create: `backend/app/realtime/router.py`
- Modify: `backend/app/main.py`

- [ ] **Step 1: Create connection manager**

`backend/app/realtime/__init__.py` — empty

`backend/app/realtime/manager.py`:

```python
from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self.active_connections: dict[str, list[WebSocket]] = {}

    async def connect(self, flow_id: str, websocket: WebSocket):
        await websocket.accept()
        if flow_id not in self.active_connections:
            self.active_connections[flow_id] = []
        self.active_connections[flow_id].append(websocket)

    def disconnect(self, flow_id: str, websocket: WebSocket):
        if flow_id in self.active_connections:
            self.active_connections[flow_id].remove(websocket)
            if not self.active_connections[flow_id]:
                del self.active_connections[flow_id]

    async def broadcast(self, flow_id: str, message: dict):
        if flow_id in self.active_connections:
            disconnected = []
            for connection in self.active_connections[flow_id]:
                try:
                    await connection.send_json(message)
                except Exception:
                    disconnected.append(connection)
            for conn in disconnected:
                self.disconnect(flow_id, conn)


manager = ConnectionManager()
```

- [ ] **Step 2: Create WebSocket router**

`backend/app/realtime/router.py`:

```python
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.realtime.manager import manager

router = APIRouter()


@router.websocket("/ws/tasks/{flow_id}")
async def websocket_tasks(websocket: WebSocket, flow_id: str):
    await manager.connect(flow_id, websocket)
    try:
        while True:
            # Keep connection alive, listen for pings
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(flow_id, websocket)
```

- [ ] **Step 3: Mount WebSocket router in main.py**

Add to `create_app()`:

```python
from app.realtime.router import router as ws_router
app.include_router(ws_router)
```

- [ ] **Step 4: Commit**

```bash
git add backend/app/realtime/ backend/app/main.py
git commit -m "feat: WebSocket connection manager for real-time task updates"
```

---

## Task 7: Notification Model + Service + Router

**Files:**
- Create: `backend/app/modules/notifications/__init__.py`
- Create: `backend/app/modules/notifications/models.py`
- Create: `backend/app/modules/notifications/service.py`
- Create: `backend/app/modules/notifications/router.py`
- Create: `backend/tests/notifications/__init__.py`
- Create: `backend/tests/notifications/test_router.py`
- Modify: `backend/app/main.py`

- [ ] **Step 1: Create Notification model**

`backend/app/modules/notifications/__init__.py` — empty
`backend/tests/notifications/__init__.py` — empty

`backend/app/modules/notifications/models.py`:

```python
import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    type: Mapped[str] = mapped_column(String(50), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
```

- [ ] **Step 2: Create Notification service**

`backend/app/modules/notifications/service.py`:

```python
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notifications.models import Notification


class NotificationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self, user_id: str, type: str, payload: dict
    ) -> Notification:
        notif = Notification(user_id=user_id, type=type, payload=payload)
        self.db.add(notif)
        await self.db.commit()
        await self.db.refresh(notif)
        return notif

    async def list_for_user(
        self, user_id: str, unread_only: bool = False
    ) -> list[Notification]:
        query = select(Notification).where(
            Notification.user_id == user_id
        ).order_by(Notification.created_at.desc())
        if unread_only:
            query = query.where(Notification.read == False)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def mark_read(self, notification_id: str) -> None:
        await self.db.execute(
            update(Notification)
            .where(Notification.id == notification_id)
            .values(read=True)
        )
        await self.db.commit()

    async def mark_all_read(self, user_id: str) -> None:
        await self.db.execute(
            update(Notification)
            .where(Notification.user_id == user_id, Notification.read == False)
            .values(read=True)
        )
        await self.db.commit()

    async def unread_count(self, user_id: str) -> int:
        result = await self.db.execute(
            select(Notification).where(
                Notification.user_id == user_id,
                Notification.read == False,
            )
        )
        return len(result.scalars().all())
```

- [ ] **Step 3: Create Notification router**

`backend/app/modules/notifications/router.py`:

```python
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.notifications.service import NotificationService

from pydantic import BaseModel
from datetime import datetime


class NotificationResponse(BaseModel):
    id: str
    user_id: str
    type: str
    payload: dict
    read: bool
    created_at: datetime
    model_config = {"from_attributes": True}


router = APIRouter(prefix="/api/v1/notifications", tags=["notifications"])


@router.get("", response_model=list[NotificationResponse])
async def list_notifications(
    unread_only: bool = False,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = NotificationService(db)
    return await service.list_for_user(current_user.id, unread_only=unread_only)


@router.get("/count")
async def unread_count(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = NotificationService(db)
    count = await service.unread_count(current_user.id)
    return {"count": count}


@router.post("/{notification_id}/read")
async def mark_read(
    notification_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = NotificationService(db)
    await service.mark_read(notification_id)
    return {"status": "ok"}


@router.post("/read-all")
async def mark_all_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = NotificationService(db)
    await service.mark_all_read(current_user.id)
    return {"status": "ok"}
```

- [ ] **Step 4: Write tests for notification endpoints**

`backend/tests/notifications/test_router.py`:

```python
import pytest


async def _auth_headers(client, email="n@test.com", name="N"):
    await client.post("/api/v1/auth/register", json={"email": email, "password": "Strong1pass", "name": name})
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": "Strong1pass"})
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.mark.asyncio
async def test_list_notifications_empty(client):
    headers = await _auth_headers(client)
    resp = await client.get("/api/v1/notifications", headers=headers)
    assert resp.status_code == 200
    assert resp.json() == []


@pytest.mark.asyncio
async def test_unread_count_zero(client):
    headers = await _auth_headers(client)
    resp = await client.get("/api/v1/notifications/count", headers=headers)
    assert resp.status_code == 200
    assert resp.json()["count"] == 0


@pytest.mark.asyncio
async def test_mark_all_read(client):
    headers = await _auth_headers(client)
    resp = await client.post("/api/v1/notifications/read-all", headers=headers)
    assert resp.status_code == 200
```

- [ ] **Step 5: Mount notification router in main.py**

```python
from app.modules.notifications.router import router as notifications_router
app.include_router(notifications_router)
```

- [ ] **Step 6: Run all backend tests**

```bash
cd backend
pytest -v
# Expected: all PASSED
```

- [ ] **Step 7: Commit**

```bash
git add backend/app/modules/notifications/ backend/tests/notifications/ backend/app/main.py
git commit -m "feat: notification model, service, and API endpoints"
```

---

## Task 8: Alembic Migration for Tasks + Notifications

**Files:**
- Create: `backend/alembic/versions/003_tasks_notifications.py`
- Modify: `backend/alembic/env.py`

- [ ] **Step 1: Update alembic/env.py with new model imports**

Add after existing imports:

```python
from app.modules.tasks.models import Task, TaskHistory, AssignmentRule  # noqa: F401
from app.modules.notifications.models import Notification  # noqa: F401
```

- [ ] **Step 2: Create migration**

`backend/alembic/versions/003_tasks_notifications.py`:

```python
"""tasks and notifications

Revision ID: 003
Revises: 002
Create Date: 2026-04-01
"""
from alembic import op
import sqlalchemy as sa

revision = "003"
down_revision = "002"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "tasks",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("flow_id", sa.String(36), sa.ForeignKey("flows.id"), nullable=False),
        sa.Column("current_state_id", sa.String(36), sa.ForeignKey("flow_states.id"), nullable=False),
        sa.Column("title", sa.String(255), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("assigned_to", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_by", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("priority", sa.String(20), nullable=False, server_default="medium"),
        sa.Column("due_date", sa.Date, nullable=True),
        sa.Column("metadata", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "task_history",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("task_id", sa.String(36), sa.ForeignKey("tasks.id"), nullable=False),
        sa.Column("from_state_id", sa.String(36), sa.ForeignKey("flow_states.id"), nullable=True),
        sa.Column("to_state_id", sa.String(36), sa.ForeignKey("flow_states.id"), nullable=True),
        sa.Column("changed_by", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("assigned_to", sa.String(36), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("comment", sa.Text, nullable=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "assignment_rules",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("flow_id", sa.String(36), sa.ForeignKey("flows.id"), nullable=False),
        sa.Column("state_id", sa.String(36), sa.ForeignKey("flow_states.id"), nullable=True),
        sa.Column("rule_type", sa.String(30), nullable=False),
        sa.Column("config", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("priority_order", sa.Integer, nullable=False, server_default="0"),
    )

    op.create_table(
        "notifications",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("type", sa.String(50), nullable=False),
        sa.Column("payload", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("read", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table("notifications")
    op.drop_table("assignment_rules")
    op.drop_table("task_history")
    op.drop_table("tasks")
```

- [ ] **Step 3: Commit**

```bash
git add backend/alembic/
git commit -m "feat: Alembic migration for tasks, task_history, assignment_rules, notifications"
```

---

## Task 9: Frontend Task Types + API + Hooks

**Files:**
- Create: `frontend/src/types/task.ts`
- Create: `frontend/src/api/tasks.ts`
- Create: `frontend/src/hooks/useTasks.ts`

- [ ] **Step 1: Create task types**

`frontend/src/types/task.ts`:

```typescript
export interface Task {
  id: string;
  flow_id: string;
  current_state_id: string;
  title: string;
  description: string | null;
  assigned_to: string | null;
  created_by: string;
  priority: "low" | "medium" | "high" | "urgent";
  due_date: string | null;
  metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface TaskHistory {
  id: string;
  task_id: string;
  from_state_id: string | null;
  to_state_id: string | null;
  changed_by: string;
  assigned_to: string | null;
  comment: string | null;
  timestamp: string;
}
```

- [ ] **Step 2: Create tasks API module**

`frontend/src/api/tasks.ts`:

```typescript
import api from "./client";
import type { Task, TaskHistory } from "../types/task";

export async function createTask(flowId: string, data: { title: string; description?: string; priority?: string; due_date?: string; assigned_to?: string }): Promise<Task> {
  const { data: task } = await api.post<Task>(`/flows/${flowId}/tasks`, data);
  return task;
}

export async function listTasks(flowId: string, filters?: { state?: string; assigned_to?: string; priority?: string }): Promise<Task[]> {
  const params = new URLSearchParams();
  if (filters?.state) params.set("state", filters.state);
  if (filters?.assigned_to) params.set("assigned_to", filters.assigned_to);
  if (filters?.priority) params.set("priority", filters.priority);
  const { data } = await api.get<Task[]>(`/flows/${flowId}/tasks?${params}`);
  return data;
}

export async function getTask(taskId: string): Promise<Task> {
  const { data } = await api.get<Task>(`/tasks/${taskId}`);
  return data;
}

export async function updateTask(taskId: string, updates: { title?: string; description?: string; priority?: string; due_date?: string }): Promise<Task> {
  const { data } = await api.patch<Task>(`/tasks/${taskId}`, updates);
  return data;
}

export async function transitionTask(taskId: string, toStateId: string, comment?: string): Promise<Task> {
  const { data } = await api.post<Task>(`/tasks/${taskId}/transition`, { to_state_id: toStateId, comment });
  return data;
}

export async function assignTask(taskId: string, userId: string): Promise<Task> {
  const { data } = await api.post<Task>(`/tasks/${taskId}/assign`, { user_id: userId });
  return data;
}

export async function claimTask(taskId: string): Promise<Task> {
  const { data } = await api.post<Task>(`/tasks/${taskId}/claim`);
  return data;
}

export async function getTaskHistory(taskId: string): Promise<TaskHistory[]> {
  const { data } = await api.get<TaskHistory[]>(`/tasks/${taskId}/history`);
  return data;
}
```

- [ ] **Step 3: Create useTasks hooks**

`frontend/src/hooks/useTasks.ts`:

```typescript
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { listTasks, createTask, transitionTask, assignTask, claimTask, updateTask, getTask, getTaskHistory } from "../api/tasks";

export function useTasks(flowId: string, filters?: { state?: string; assigned_to?: string; priority?: string }) {
  return useQuery({
    queryKey: ["flows", flowId, "tasks", filters],
    queryFn: () => listTasks(flowId, filters),
    enabled: !!flowId,
  });
}

export function useTask(taskId: string) {
  return useQuery({
    queryKey: ["tasks", taskId],
    queryFn: () => getTask(taskId),
    enabled: !!taskId,
  });
}

export function useTaskHistory(taskId: string) {
  return useQuery({
    queryKey: ["tasks", taskId, "history"],
    queryFn: () => getTaskHistory(taskId),
    enabled: !!taskId,
  });
}

export function useCreateTask(flowId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (data: Parameters<typeof createTask>[1]) => createTask(flowId, data),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["flows", flowId, "tasks"] }),
  });
}

export function useTransitionTask(flowId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ taskId, toStateId, comment }: { taskId: string; toStateId: string; comment?: string }) =>
      transitionTask(taskId, toStateId, comment),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["flows", flowId, "tasks"] }),
  });
}

export function useAssignTask(flowId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ taskId, userId }: { taskId: string; userId: string }) => assignTask(taskId, userId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["flows", flowId, "tasks"] }),
  });
}

export function useClaimTask(flowId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (taskId: string) => claimTask(taskId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["flows", flowId, "tasks"] }),
  });
}

export function useUpdateTask(flowId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ taskId, updates }: { taskId: string; updates: Parameters<typeof updateTask>[1] }) =>
      updateTask(taskId, updates),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["flows", flowId, "tasks"] }),
  });
}
```

- [ ] **Step 4: Commit**

```bash
git add frontend/src/types/task.ts frontend/src/api/tasks.ts frontend/src/hooks/useTasks.ts
git commit -m "feat: frontend task types, API client, and React Query hooks"
```

---

## Task 10: WebSocket Hook

**Files:**
- Create: `frontend/src/hooks/useWebSocket.ts`

- [ ] **Step 1: Create useWebSocket hook**

`frontend/src/hooks/useWebSocket.ts`:

```typescript
import { useEffect, useRef, useCallback } from "react";
import { useQueryClient } from "@tanstack/react-query";

export function useTaskWebSocket(flowId: string) {
  const wsRef = useRef<WebSocket | null>(null);
  const queryClient = useQueryClient();

  const connect = useCallback(() => {
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const ws = new WebSocket(`${protocol}//${window.location.host}/ws/tasks/${flowId}`);

    ws.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data);
        if (message.type === "task_updated" || message.type === "task_created" || message.type === "task_transitioned") {
          queryClient.invalidateQueries({ queryKey: ["flows", flowId, "tasks"] });
        }
      } catch {
        // Ignore non-JSON messages
      }
    };

    ws.onclose = () => {
      // Reconnect after 3 seconds
      setTimeout(() => {
        if (wsRef.current === ws) {
          connect();
        }
      }, 3000);
    };

    wsRef.current = ws;
  }, [flowId, queryClient]);

  useEffect(() => {
    connect();
    return () => {
      const ws = wsRef.current;
      wsRef.current = null;
      ws?.close();
    };
  }, [connect]);
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/hooks/useWebSocket.ts
git commit -m "feat: WebSocket hook for real-time task updates"
```

---

## Task 11: Task Board Components + Page

**Files:**
- Create: `frontend/src/components/board/TaskCard.tsx`
- Create: `frontend/src/components/board/BoardColumn.tsx`
- Create: `frontend/src/components/board/TaskBoard.tsx`
- Create: `frontend/src/components/board/TaskDetailDrawer.tsx`
- Create: `frontend/src/components/board/CreateTaskModal.tsx`
- Create: `frontend/src/components/board/BoardFilters.tsx`
- Create: `frontend/src/pages/TaskBoardPage.tsx`
- Modify: `frontend/src/App.tsx`

- [ ] **Step 1: Install drag-and-drop library**

```bash
cd /home/technedict/Desktop/creations/flow/frontend
npm install @hello-pangea/dnd
```

- [ ] **Step 2: Create TaskCard**

`frontend/src/components/board/TaskCard.tsx`:

```typescript
import type { Task } from "../../types/task";

const priorityColors: Record<string, string> = {
  low: "bg-gray-100 text-gray-600",
  medium: "bg-blue-100 text-blue-700",
  high: "bg-orange-100 text-orange-700",
  urgent: "bg-red-100 text-red-700",
};

interface TaskCardProps {
  task: Task;
  onClick: (taskId: string) => void;
}

export function TaskCard({ task, onClick }: TaskCardProps) {
  return (
    <div
      onClick={() => onClick(task.id)}
      className="cursor-pointer rounded-lg border border-gray-200 bg-white p-3 shadow-sm hover:shadow-md transition-shadow"
    >
      <h4 className="text-sm font-medium text-gray-900 line-clamp-2">{task.title}</h4>
      <div className="mt-2 flex items-center gap-2">
        <span className={`inline-block rounded px-1.5 py-0.5 text-xs font-medium ${priorityColors[task.priority] || priorityColors.medium}`}>
          {task.priority}
        </span>
        {task.due_date && (
          <span className="text-xs text-gray-500">{task.due_date}</span>
        )}
      </div>
      {task.assigned_to && (
        <div className="mt-2">
          <span className="inline-block h-6 w-6 rounded-full bg-gray-300 text-center text-xs leading-6 text-white">
            {task.assigned_to.charAt(0).toUpperCase()}
          </span>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 3: Create BoardColumn**

`frontend/src/components/board/BoardColumn.tsx`:

```typescript
import { Droppable, Draggable } from "@hello-pangea/dnd";
import { TaskCard } from "./TaskCard";
import type { Task } from "../../types/task";
import type { FlowState } from "../../types/flow";

interface BoardColumnProps {
  state: FlowState;
  tasks: Task[];
  onTaskClick: (taskId: string) => void;
}

export function BoardColumn({ state, tasks, onTaskClick }: BoardColumnProps) {
  return (
    <div className="flex w-72 flex-shrink-0 flex-col rounded-lg bg-gray-100">
      <div className="flex items-center gap-2 px-3 py-2">
        <div className="h-3 w-3 rounded-full" style={{ backgroundColor: state.color }} />
        <h3 className="text-sm font-semibold text-gray-700">{state.name}</h3>
        <span className="ml-auto text-xs text-gray-400">{tasks.length}</span>
      </div>
      <Droppable droppableId={state.id}>
        {(provided, snapshot) => (
          <div
            ref={provided.innerRef}
            {...provided.droppableProps}
            className={`flex-1 space-y-2 overflow-y-auto p-2 ${snapshot.isDraggingOver ? "bg-blue-50" : ""}`}
            style={{ minHeight: 100 }}
          >
            {tasks.map((task, index) => (
              <Draggable key={task.id} draggableId={task.id} index={index}>
                {(provided) => (
                  <div
                    ref={provided.innerRef}
                    {...provided.draggableProps}
                    {...provided.dragHandleProps}
                  >
                    <TaskCard task={task} onClick={onTaskClick} />
                  </div>
                )}
              </Draggable>
            ))}
            {provided.placeholder}
          </div>
        )}
      </Droppable>
    </div>
  );
}
```

- [ ] **Step 4: Create TaskBoard**

`frontend/src/components/board/TaskBoard.tsx`:

```typescript
import { DragDropContext, type DropResult } from "@hello-pangea/dnd";
import { BoardColumn } from "./BoardColumn";
import type { Task } from "../../types/task";
import type { FlowState, FlowTransition } from "../../types/flow";

interface TaskBoardProps {
  states: FlowState[];
  transitions: FlowTransition[];
  tasks: Task[];
  onTaskClick: (taskId: string) => void;
  onTransition: (taskId: string, toStateId: string) => void;
}

export function TaskBoard({ states, transitions, tasks, onTaskClick, onTransition }: TaskBoardProps) {
  const tasksByState = (stateId: string) =>
    tasks.filter((t) => t.current_state_id === stateId);

  const isValidTransition = (fromStateId: string, toStateId: string) =>
    transitions.some(
      (t) => t.from_state_id === fromStateId && t.to_state_id === toStateId
    );

  const handleDragEnd = (result: DropResult) => {
    if (!result.destination) return;

    const fromStateId = result.source.droppableId;
    const toStateId = result.destination.droppableId;

    if (fromStateId === toStateId) return;

    if (!isValidTransition(fromStateId, toStateId)) {
      return; // Invalid transition — card snaps back
    }

    onTransition(result.draggableId, toStateId);
  };

  return (
    <DragDropContext onDragEnd={handleDragEnd}>
      <div className="flex gap-4 overflow-x-auto p-4">
        {states.map((state) => (
          <BoardColumn
            key={state.id}
            state={state}
            tasks={tasksByState(state.id)}
            onTaskClick={onTaskClick}
          />
        ))}
      </div>
    </DragDropContext>
  );
}
```

- [ ] **Step 5: Create TaskDetailDrawer**

`frontend/src/components/board/TaskDetailDrawer.tsx`:

```typescript
import { useTask, useTaskHistory } from "../../hooks/useTasks";

interface TaskDetailDrawerProps {
  taskId: string;
  onClose: () => void;
}

export function TaskDetailDrawer({ taskId, onClose }: TaskDetailDrawerProps) {
  const { data: task } = useTask(taskId);
  const { data: history } = useTaskHistory(taskId);

  if (!task) return null;

  return (
    <div className="fixed inset-y-0 right-0 z-40 w-96 border-l border-gray-200 bg-white shadow-xl overflow-y-auto">
      <div className="flex items-center justify-between border-b border-gray-200 px-4 py-3">
        <h2 className="text-lg font-semibold text-gray-900">{task.title}</h2>
        <button onClick={onClose} className="text-gray-400 hover:text-gray-600 text-lg">&times;</button>
      </div>

      <div className="p-4 space-y-4">
        {task.description && (
          <div>
            <label className="block text-xs font-medium text-gray-500">Description</label>
            <p className="mt-1 text-sm text-gray-700">{task.description}</p>
          </div>
        )}

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-gray-500">Priority</label>
            <p className="mt-1 text-sm text-gray-900 capitalize">{task.priority}</p>
          </div>
          <div>
            <label className="block text-xs font-medium text-gray-500">Due date</label>
            <p className="mt-1 text-sm text-gray-900">{task.due_date || "None"}</p>
          </div>
        </div>

        <div>
          <label className="block text-xs font-medium text-gray-500">Assigned to</label>
          <p className="mt-1 text-sm text-gray-900">{task.assigned_to || "Unassigned"}</p>
        </div>

        <div className="border-t pt-4">
          <h3 className="text-sm font-semibold text-gray-900">History</h3>
          <div className="mt-2 space-y-3">
            {history?.map((h) => (
              <div key={h.id} className="text-sm">
                <p className="text-gray-600">
                  {h.comment || "State changed"}
                </p>
                <p className="text-xs text-gray-400">
                  {new Date(h.timestamp).toLocaleString()}
                </p>
              </div>
            ))}
            {(!history || history.length === 0) && (
              <p className="text-sm text-gray-400">No history yet</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
```

- [ ] **Step 6: Create CreateTaskModal**

`frontend/src/components/board/CreateTaskModal.tsx`:

```typescript
import { useState } from "react";

interface CreateTaskModalProps {
  open: boolean;
  onClose: () => void;
  onSubmit: (data: { title: string; description?: string; priority?: string }) => void;
  loading?: boolean;
}

export function CreateTaskModal({ open, onClose, onSubmit, loading }: CreateTaskModalProps) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [priority, setPriority] = useState("medium");

  if (!open) return null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit({ title, description: description || undefined, priority });
    setTitle("");
    setDescription("");
    setPriority("medium");
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="w-full max-w-md rounded-lg bg-white p-6 shadow-xl">
        <h2 className="text-lg font-semibold text-gray-900">Create task</h2>
        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div>
            <label htmlFor="task-title" className="block text-sm font-medium text-gray-700">Title</label>
            <input id="task-title" type="text" value={title} onChange={(e) => setTitle(e.target.value)} required className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500" />
          </div>
          <div>
            <label htmlFor="task-desc" className="block text-sm font-medium text-gray-700">Description</label>
            <textarea id="task-desc" value={description} onChange={(e) => setDescription(e.target.value)} rows={3} className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500" />
          </div>
          <div>
            <label htmlFor="task-priority" className="block text-sm font-medium text-gray-700">Priority</label>
            <select id="task-priority" value={priority} onChange={(e) => setPriority(e.target.value)} className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500">
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="urgent">Urgent</option>
            </select>
          </div>
          <div className="flex justify-end gap-3">
            <button type="button" onClick={onClose} className="rounded-md px-4 py-2 text-sm text-gray-700 hover:bg-gray-100">Cancel</button>
            <button type="submit" disabled={loading} className="rounded-md bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-700 disabled:opacity-50">{loading ? "Creating..." : "Create"}</button>
          </div>
        </form>
      </div>
    </div>
  );
}
```

- [ ] **Step 7: Create BoardFilters**

`frontend/src/components/board/BoardFilters.tsx`:

```typescript
interface BoardFiltersProps {
  priority: string;
  onPriorityChange: (value: string) => void;
}

export function BoardFilters({ priority, onPriorityChange }: BoardFiltersProps) {
  return (
    <div className="flex items-center gap-3">
      <select
        value={priority}
        onChange={(e) => onPriorityChange(e.target.value)}
        className="rounded-md border border-gray-300 px-2 py-1 text-sm focus:border-blue-500 focus:outline-none"
      >
        <option value="">All priorities</option>
        <option value="low">Low</option>
        <option value="medium">Medium</option>
        <option value="high">High</option>
        <option value="urgent">Urgent</option>
      </select>
    </div>
  );
}
```

- [ ] **Step 8: Create TaskBoardPage**

`frontend/src/pages/TaskBoardPage.tsx`:

```typescript
import { useState } from "react";
import { useParams, Link } from "react-router-dom";
import { useFlowDetail } from "../hooks/useFlows";
import { useTasks, useCreateTask, useTransitionTask } from "../hooks/useTasks";
import { useTaskWebSocket } from "../hooks/useWebSocket";
import { TaskBoard } from "../components/board/TaskBoard";
import { TaskDetailDrawer } from "../components/board/TaskDetailDrawer";
import { CreateTaskModal } from "../components/board/CreateTaskModal";
import { BoardFilters } from "../components/board/BoardFilters";

export default function TaskBoardPage() {
  const { teamId, flowId } = useParams<{ teamId: string; flowId: string }>();
  const { data: flowDetail, isLoading: flowLoading } = useFlowDetail(flowId!);

  const [priorityFilter, setPriorityFilter] = useState("");
  const filters = priorityFilter ? { priority: priorityFilter } : undefined;

  const { data: tasks, isLoading: tasksLoading } = useTasks(flowId!, filters);
  const createTask = useCreateTask(flowId!);
  const transitionTask = useTransitionTask(flowId!);
  useTaskWebSocket(flowId!);

  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const [showCreate, setShowCreate] = useState(false);

  const handleCreate = (data: { title: string; description?: string; priority?: string }) => {
    createTask.mutate(data, { onSuccess: () => setShowCreate(false) });
  };

  const handleTransition = (taskId: string, toStateId: string) => {
    transitionTask.mutate({ taskId, toStateId });
  };

  if (flowLoading || tasksLoading || !flowDetail) {
    return (
      <div className="flex items-center justify-center py-20">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-blue-600 border-t-transparent" />
      </div>
    );
  }

  return (
    <div className="flex h-[calc(100vh-56px)] flex-col">
      <div className="flex items-center gap-3 border-b border-gray-200 bg-white px-4 py-2">
        <Link to={`/teams/${teamId}/flows`} className="text-sm text-gray-500 hover:text-gray-700">&larr; Flows</Link>
        <span className="text-sm text-gray-300">|</span>
        <span className="text-sm font-medium text-gray-900">{flowDetail.name}</span>
        <Link to={`/teams/${teamId}/flows/${flowId}/design`} className="text-sm text-blue-600 hover:underline">Design</Link>
        <div className="ml-auto flex items-center gap-3">
          <BoardFilters priority={priorityFilter} onPriorityChange={setPriorityFilter} />
          <button onClick={() => setShowCreate(true)} className="rounded-md bg-blue-600 px-3 py-1.5 text-sm text-white hover:bg-blue-700">New task</button>
        </div>
      </div>

      <div className="flex-1 overflow-hidden">
        <TaskBoard
          states={flowDetail.states}
          transitions={flowDetail.transitions}
          tasks={tasks || []}
          onTaskClick={setSelectedTaskId}
          onTransition={handleTransition}
        />
      </div>

      {selectedTaskId && (
        <TaskDetailDrawer taskId={selectedTaskId} onClose={() => setSelectedTaskId(null)} />
      )}

      <CreateTaskModal open={showCreate} onClose={() => setShowCreate(false)} onSubmit={handleCreate} loading={createTask.isPending} />
    </div>
  );
}
```

- [ ] **Step 9: Add board route in App.tsx**

Add import:
```typescript
import TaskBoardPage from "./pages/TaskBoardPage";
```

Add route inside `<Routes>` as a protected route:
```typescript
<Route
  path="/teams/:teamId/flows/:flowId/board"
  element={
    <ProtectedRoute>
      <TaskBoardPage />
    </ProtectedRoute>
  }
/>
```

- [ ] **Step 10: Run all frontend tests**

```bash
cd frontend
npx vitest run
# Expected: all PASSED
```

- [ ] **Step 11: Commit**

```bash
git add frontend/src/
git commit -m "feat: task board with Kanban columns, drag-to-transition, detail drawer, and WebSocket"
```

---

## Summary

**Plan 3 delivers:**
- Task, TaskHistory, AssignmentRule backend models
- Task CRUD with transition validation against flow edges
- Assignment engine: auto_assign, round_robin, claim_pool, conditional
- Task API: create, list (with filters), get, update, transition, assign, claim, history
- Assignment rule API: create, list, delete
- WebSocket connection manager for real-time task updates
- Notification model, service, and API (list, count, mark read)
- Alembic migration for all new tables
- Frontend: Kanban task board with drag-to-transition
- Task cards with priority badges and assignee indicators
- Task detail drawer with history timeline
- Create task modal with priority selection
- Board filter bar
- WebSocket hook with auto-reconnect

**Deferred from Plan 3:**
- WebSocket broadcast on task mutations (currently the WS endpoint accepts connections; broadcasting from task service requires an event bus pattern that will be wired in Plan 4 alongside integrations)

**What comes next:**
- **Plan 4: Integrations** — Webhooks, Slack, Notion, Google Meet, API keys, event bus wiring
