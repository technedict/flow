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
    task_metadata: dict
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
