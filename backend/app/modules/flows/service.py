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
