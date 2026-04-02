from datetime import datetime
from typing import Literal
from pydantic import BaseModel

Shape = Literal["rectangle", "rounded_rectangle", "diamond", "parallelogram", "circle"]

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
