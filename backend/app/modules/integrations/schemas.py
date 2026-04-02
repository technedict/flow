from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class ConnectIntegrationRequest(BaseModel):
    provider: Literal["slack", "notion", "google_meet"]
    config: dict = {}


class IntegrationResponse(BaseModel):
    id: str
    team_id: str
    provider: str
    enabled: bool
    created_at: datetime
    model_config = {"from_attributes": True}


class CreateWebhookRequest(BaseModel):
    url: str
    events: list[str]


class WebhookResponse(BaseModel):
    id: str
    team_id: str
    url: str
    events: list
    enabled: bool
    created_at: datetime
    model_config = {"from_attributes": True}


class WebhookDeliveryResponse(BaseModel):
    id: str
    webhook_id: str
    event: str
    payload: dict
    status_code: int | None
    success: bool
    error: str | None
    attempt: int
    delivered_at: datetime
    model_config = {"from_attributes": True}


class CreateApiKeyRequest(BaseModel):
    name: str
    scope: Literal["read_only", "read_write", "admin"] = "read_write"


class ApiKeyResponse(BaseModel):
    id: str
    team_id: str
    name: str
    key_prefix: str
    scope: str
    created_at: datetime
    revoked: bool
    model_config = {"from_attributes": True}


class ApiKeyCreatedResponse(ApiKeyResponse):
    """Returned only on creation — includes the full key (shown once)."""
    key: str
