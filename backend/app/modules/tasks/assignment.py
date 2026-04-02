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
