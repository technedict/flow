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
            task_metadata=metadata or {},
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
            task.task_metadata = metadata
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
