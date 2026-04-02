# Plan 4: Integrations — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the integrations layer — webhook system with signed payloads and retries, API key management, event bus to wire task/flow mutations to outbound webhooks and WebSocket broadcasts, and integration adapter architecture for Slack/Notion/Google Meet.

**Architecture:** Adds an `integrations` module with adapter pattern (base interface + provider implementations). An internal event bus fires on task/flow mutations, triggering webhook delivery and WebSocket broadcasts. API keys are hashed at rest and scoped per-team.

**Tech Stack:** Backend: same stack + `hmac`/`hashlib` for webhook signing, `secrets` for API key generation. Background webhook delivery uses `httpx` async client.

---

## File Structure

### Backend (new files)

```
backend/app/modules/integrations/
├── __init__.py
├── models.py           # Integration, Webhook, WebhookDelivery, ApiKey
├── schemas.py          # Integration/webhook/API key schemas
├── service.py          # Integration CRUD, webhook management, API key generation
├── webhook_delivery.py # Webhook dispatch with HMAC signing + retry
├── adapters/
│   ├── __init__.py
│   ├── base.py         # Abstract adapter interface
│   ├── slack.py        # Slack adapter stub
│   ├── notion.py       # Notion adapter stub
│   └── google_meet.py  # Google Meet adapter stub
├── router.py           # Integration + webhook + API key endpoints

backend/app/events/
├── __init__.py
├── bus.py              # Simple async event bus
├── handlers.py         # Wire events to webhooks + WebSocket broadcasts

backend/tests/integrations/
├── __init__.py
├── test_service.py
├── test_webhook.py
├── test_router.py
```

### Frontend (new files)

```
frontend/src/
├── types/integration.ts
├── api/integrations.ts
├── hooks/useIntegrations.ts
├── components/settings/
│   ├── WebhookList.tsx
│   ├── CreateWebhookModal.tsx
│   ├── ApiKeyList.tsx
│   ├── CreateApiKeyModal.tsx
│   └── IntegrationCard.tsx
├── pages/
│   └── TeamSettingsPage.tsx
```

---

## Task 1: Integration + Webhook + ApiKey Models

**Files:**
- Create: `backend/app/modules/integrations/__init__.py`
- Create: `backend/app/modules/integrations/models.py`
- Create: `backend/tests/integrations/__init__.py`
- Create: `backend/tests/integrations/test_service.py`

- [ ] **Step 1: Write failing tests for models**

`backend/tests/integrations/test_service.py`:

```python
import pytest
from app.modules.auth.models import User
from app.modules.teams.models import Team, TeamMember
from app.modules.integrations.models import Integration, Webhook, WebhookDelivery, ApiKey


async def _setup_team(db):
    user = User(email="int@test.com", password_hash="h", name="Int User")
    db.add(user)
    await db.commit()
    await db.refresh(user)
    team = Team(name="Int Team", slug="int-team", created_by=user.id)
    db.add(team)
    await db.commit()
    await db.refresh(team)
    member = TeamMember(user_id=user.id, team_id=team.id, role="owner")
    db.add(member)
    await db.commit()
    return user, team


@pytest.mark.asyncio
async def test_create_integration(db):
    user, team = await _setup_team(db)
    integration = Integration(
        team_id=team.id,
        provider="slack",
        config={"bot_token": "xoxb-test"},
        enabled=True,
    )
    db.add(integration)
    await db.commit()
    await db.refresh(integration)
    assert integration.id is not None
    assert integration.provider == "slack"
    assert integration.enabled is True


@pytest.mark.asyncio
async def test_create_webhook(db):
    user, team = await _setup_team(db)
    webhook = Webhook(
        team_id=team.id,
        url="https://example.com/hook",
        events=["task.created", "task.transitioned"],
        secret="test-secret",
        enabled=True,
    )
    db.add(webhook)
    await db.commit()
    await db.refresh(webhook)
    assert webhook.id is not None
    assert webhook.events == ["task.created", "task.transitioned"]


@pytest.mark.asyncio
async def test_create_webhook_delivery(db):
    user, team = await _setup_team(db)
    webhook = Webhook(team_id=team.id, url="https://example.com/hook", events=["task.created"], secret="s", enabled=True)
    db.add(webhook)
    await db.commit()
    await db.refresh(webhook)

    delivery = WebhookDelivery(
        webhook_id=webhook.id,
        event="task.created",
        payload={"task_id": "123"},
        status_code=200,
        success=True,
    )
    db.add(delivery)
    await db.commit()
    await db.refresh(delivery)
    assert delivery.id is not None
    assert delivery.success is True


@pytest.mark.asyncio
async def test_create_api_key(db):
    user, team = await _setup_team(db)
    api_key = ApiKey(
        team_id=team.id,
        name="My Key",
        key_hash="hashed-value",
        key_prefix="flow_",
        scope="read_write",
        created_by=user.id,
    )
    db.add(api_key)
    await db.commit()
    await db.refresh(api_key)
    assert api_key.id is not None
    assert api_key.scope == "read_write"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/integrations/test_service.py::test_create_integration -v
# Expected: FAIL — ImportError
```

- [ ] **Step 3: Create models**

`backend/app/modules/integrations/__init__.py` — empty
`backend/tests/integrations/__init__.py` — empty

`backend/app/modules/integrations/models.py`:

```python
import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Integration(Base):
    __tablename__ = "integrations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    team_id: Mapped[str] = mapped_column(String(36), ForeignKey("teams.id"), nullable=False)
    provider: Mapped[str] = mapped_column(String(50), nullable=False)
    config: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class Webhook(Base):
    __tablename__ = "webhooks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    team_id: Mapped[str] = mapped_column(String(36), ForeignKey("teams.id"), nullable=False)
    url: Mapped[str] = mapped_column(String(500), nullable=False)
    events: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    secret: Mapped[str] = mapped_column(String(255), nullable=False)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class WebhookDelivery(Base):
    __tablename__ = "webhook_deliveries"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    webhook_id: Mapped[str] = mapped_column(String(36), ForeignKey("webhooks.id"), nullable=False)
    event: Mapped[str] = mapped_column(String(100), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    success: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    attempt: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    delivered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class ApiKey(Base):
    __tablename__ = "api_keys"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    team_id: Mapped[str] = mapped_column(String(36), ForeignKey("teams.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    key_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    key_prefix: Mapped[str] = mapped_column(String(20), nullable=False)
    scope: Mapped[str] = mapped_column(String(20), nullable=False, default="read_write")
    created_by: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
    revoked: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend
pytest tests/integrations/test_service.py -v
# Expected: all PASSED
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/modules/integrations/ backend/tests/integrations/
git commit -m "feat: Integration, Webhook, WebhookDelivery, ApiKey models"
```

---

## Task 2: Integration Schemas

**Files:**
- Create: `backend/app/modules/integrations/schemas.py`

- [ ] **Step 1: Write failing tests**

Add to `backend/tests/integrations/test_service.py`:

```python
from app.modules.integrations.schemas import (
    CreateWebhookRequest,
    WebhookResponse,
    CreateApiKeyRequest,
    ApiKeyResponse,
    ApiKeyCreatedResponse,
    IntegrationResponse,
    ConnectIntegrationRequest,
)


def test_create_webhook_request():
    req = CreateWebhookRequest(url="https://example.com/hook", events=["task.created"])
    assert req.url == "https://example.com/hook"
    assert req.events == ["task.created"]


def test_create_api_key_request():
    req = CreateApiKeyRequest(name="My Key", scope="read_only")
    assert req.scope == "read_only"


def test_create_api_key_request_rejects_bad_scope():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        CreateApiKeyRequest(name="Bad", scope="superadmin")


def test_connect_integration_request():
    req = ConnectIntegrationRequest(provider="slack", config={"token": "abc"})
    assert req.provider == "slack"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/integrations/test_service.py::test_create_webhook_request -v
# Expected: FAIL — ImportError
```

- [ ] **Step 3: Create schemas**

`backend/app/modules/integrations/schemas.py`:

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend
pytest tests/integrations/test_service.py -v
# Expected: all PASSED
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/modules/integrations/schemas.py backend/tests/integrations/test_service.py
git commit -m "feat: integration, webhook, and API key Pydantic schemas"
```

---

## Task 3: Integration Service + Webhook Delivery

**Files:**
- Create: `backend/app/modules/integrations/service.py`
- Create: `backend/app/modules/integrations/webhook_delivery.py`
- Create: `backend/tests/integrations/test_webhook.py`

- [ ] **Step 1: Write failing tests**

Add to `backend/tests/integrations/test_service.py`:

```python
from app.modules.integrations.service import IntegrationService


@pytest.mark.asyncio
async def test_create_webhook_service(db):
    user, team = await _setup_team(db)
    service = IntegrationService(db)
    webhook = await service.create_webhook(
        team_id=team.id, url="https://example.com/hook", events=["task.created"]
    )
    assert webhook.url == "https://example.com/hook"
    assert webhook.secret is not None
    assert len(webhook.secret) > 0


@pytest.mark.asyncio
async def test_list_webhooks(db):
    user, team = await _setup_team(db)
    service = IntegrationService(db)
    await service.create_webhook(team_id=team.id, url="https://a.com/hook", events=["task.created"])
    await service.create_webhook(team_id=team.id, url="https://b.com/hook", events=["task.updated"])
    webhooks = await service.list_webhooks(team.id)
    assert len(webhooks) == 2


@pytest.mark.asyncio
async def test_generate_api_key(db):
    user, team = await _setup_team(db)
    service = IntegrationService(db)
    key_data = await service.generate_api_key(
        team_id=team.id, name="Test Key", scope="read_write", created_by=user.id
    )
    assert "key" in key_data
    assert key_data["key"].startswith("flow_")
    assert key_data["api_key"].key_hash != key_data["key"]  # hashed


@pytest.mark.asyncio
async def test_verify_api_key(db):
    user, team = await _setup_team(db)
    service = IntegrationService(db)
    key_data = await service.generate_api_key(
        team_id=team.id, name="Verify", scope="read_only", created_by=user.id
    )
    raw_key = key_data["key"]

    result = await service.verify_api_key(raw_key)
    assert result is not None
    assert result.scope == "read_only"


@pytest.mark.asyncio
async def test_verify_invalid_api_key(db):
    user, team = await _setup_team(db)
    service = IntegrationService(db)
    result = await service.verify_api_key("flow_invalid_key_12345678")
    assert result is None


@pytest.mark.asyncio
async def test_revoke_api_key(db):
    user, team = await _setup_team(db)
    service = IntegrationService(db)
    key_data = await service.generate_api_key(
        team_id=team.id, name="Revoke", scope="read_write", created_by=user.id
    )
    await service.revoke_api_key(key_data["api_key"].id)
    result = await service.verify_api_key(key_data["key"])
    assert result is None  # revoked key should fail verification


@pytest.mark.asyncio
async def test_connect_integration(db):
    user, team = await _setup_team(db)
    service = IntegrationService(db)
    integration = await service.connect_integration(
        team_id=team.id, provider="slack", config={"bot_token": "xoxb-test"}
    )
    assert integration.provider == "slack"
    assert integration.enabled is True
```

`backend/tests/integrations/test_webhook.py`:

```python
import pytest
from app.modules.integrations.webhook_delivery import sign_payload, verify_signature


def test_sign_and_verify():
    payload = {"event": "task.created", "data": {"id": "123"}}
    secret = "test-secret"
    signature = sign_payload(payload, secret)
    assert verify_signature(payload, secret, signature) is True


def test_verify_wrong_signature():
    payload = {"event": "task.created"}
    assert verify_signature(payload, "secret", "wrong-sig") is False
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/integrations/test_service.py::test_create_webhook_service -v
# Expected: FAIL — ImportError
```

- [ ] **Step 3: Implement integration service**

`backend/app/modules/integrations/service.py`:

```python
import hashlib
import secrets

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.integrations.models import ApiKey, Integration, Webhook, WebhookDelivery
from app.shared.exceptions import NotFoundError


class IntegrationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    # --- Integrations ---

    async def connect_integration(
        self, team_id: str, provider: str, config: dict
    ) -> Integration:
        integration = Integration(
            team_id=team_id, provider=provider, config=config, enabled=True
        )
        self.db.add(integration)
        await self.db.commit()
        await self.db.refresh(integration)
        return integration

    async def list_integrations(self, team_id: str) -> list[Integration]:
        result = await self.db.execute(
            select(Integration).where(Integration.team_id == team_id)
        )
        return list(result.scalars().all())

    async def disconnect_integration(self, integration_id: str) -> None:
        result = await self.db.execute(
            select(Integration).where(Integration.id == integration_id)
        )
        integration = result.scalar_one_or_none()
        if not integration:
            raise NotFoundError("Integration not found")
        await self.db.delete(integration)
        await self.db.commit()

    # --- Webhooks ---

    async def create_webhook(
        self, team_id: str, url: str, events: list[str]
    ) -> Webhook:
        secret = secrets.token_hex(32)
        webhook = Webhook(
            team_id=team_id, url=url, events=events, secret=secret, enabled=True
        )
        self.db.add(webhook)
        await self.db.commit()
        await self.db.refresh(webhook)
        return webhook

    async def list_webhooks(self, team_id: str) -> list[Webhook]:
        result = await self.db.execute(
            select(Webhook).where(Webhook.team_id == team_id)
        )
        return list(result.scalars().all())

    async def delete_webhook(self, webhook_id: str) -> None:
        result = await self.db.execute(
            select(Webhook).where(Webhook.id == webhook_id)
        )
        webhook = result.scalar_one_or_none()
        if not webhook:
            raise NotFoundError("Webhook not found")
        await self.db.delete(webhook)
        await self.db.commit()

    async def get_webhook_deliveries(self, webhook_id: str) -> list[WebhookDelivery]:
        result = await self.db.execute(
            select(WebhookDelivery)
            .where(WebhookDelivery.webhook_id == webhook_id)
            .order_by(WebhookDelivery.delivered_at.desc())
        )
        return list(result.scalars().all())

    # --- API Keys ---

    async def generate_api_key(
        self, team_id: str, name: str, scope: str, created_by: str
    ) -> dict:
        raw_key = f"flow_{secrets.token_hex(24)}"
        key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
        key_prefix = raw_key[:12]

        api_key = ApiKey(
            team_id=team_id,
            name=name,
            key_hash=key_hash,
            key_prefix=key_prefix,
            scope=scope,
            created_by=created_by,
        )
        self.db.add(api_key)
        await self.db.commit()
        await self.db.refresh(api_key)

        return {"key": raw_key, "api_key": api_key}

    async def list_api_keys(self, team_id: str) -> list[ApiKey]:
        result = await self.db.execute(
            select(ApiKey).where(ApiKey.team_id == team_id, ApiKey.revoked == False)
        )
        return list(result.scalars().all())

    async def verify_api_key(self, raw_key: str) -> ApiKey | None:
        key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
        result = await self.db.execute(
            select(ApiKey).where(
                ApiKey.key_hash == key_hash, ApiKey.revoked == False
            )
        )
        return result.scalar_one_or_none()

    async def revoke_api_key(self, key_id: str) -> None:
        result = await self.db.execute(
            select(ApiKey).where(ApiKey.id == key_id)
        )
        api_key = result.scalar_one_or_none()
        if not api_key:
            raise NotFoundError("API key not found")
        api_key.revoked = True
        await self.db.commit()
```

- [ ] **Step 4: Implement webhook delivery**

`backend/app/modules/integrations/webhook_delivery.py`:

```python
import hashlib
import hmac
import json
import asyncio

import httpx

from app.modules.integrations.models import Webhook, WebhookDelivery


def sign_payload(payload: dict, secret: str) -> str:
    body = json.dumps(payload, sort_keys=True, default=str)
    return hmac.new(
        secret.encode(), body.encode(), hashlib.sha256
    ).hexdigest()


def verify_signature(payload: dict, secret: str, signature: str) -> bool:
    expected = sign_payload(payload, secret)
    return hmac.compare_digest(expected, signature)


RETRY_DELAYS = [1, 10, 60]  # seconds


async def deliver_webhook(
    webhook: Webhook, event: str, payload: dict, db_session
) -> WebhookDelivery:
    """Deliver webhook with HMAC signature and retry logic."""
    signature = sign_payload(payload, webhook.secret)
    headers = {
        "Content-Type": "application/json",
        "X-Flow-Signature": signature,
        "X-Flow-Event": event,
    }
    body = json.dumps(payload, sort_keys=True, default=str)

    last_delivery = None
    for attempt, delay in enumerate(RETRY_DELAYS, 1):
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(
                    webhook.url, content=body, headers=headers
                )
            delivery = WebhookDelivery(
                webhook_id=webhook.id,
                event=event,
                payload=payload,
                status_code=response.status_code,
                success=200 <= response.status_code < 300,
                attempt=attempt,
            )
            db_session.add(delivery)
            await db_session.commit()
            await db_session.refresh(delivery)

            if delivery.success:
                return delivery
            last_delivery = delivery

        except Exception as e:
            delivery = WebhookDelivery(
                webhook_id=webhook.id,
                event=event,
                payload=payload,
                success=False,
                error=str(e),
                attempt=attempt,
            )
            db_session.add(delivery)
            await db_session.commit()
            await db_session.refresh(delivery)
            last_delivery = delivery

        if attempt < len(RETRY_DELAYS):
            await asyncio.sleep(delay)

    return last_delivery
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
cd backend
pytest tests/integrations/ -v
# Expected: all PASSED
```

- [ ] **Step 6: Commit**

```bash
git add backend/app/modules/integrations/service.py backend/app/modules/integrations/webhook_delivery.py backend/tests/integrations/
git commit -m "feat: integration service, API key management, webhook delivery with HMAC signing"
```

---

## Task 4: Integration Adapter Architecture

**Files:**
- Create: `backend/app/modules/integrations/adapters/__init__.py`
- Create: `backend/app/modules/integrations/adapters/base.py`
- Create: `backend/app/modules/integrations/adapters/slack.py`
- Create: `backend/app/modules/integrations/adapters/notion.py`
- Create: `backend/app/modules/integrations/adapters/google_meet.py`

- [ ] **Step 1: Create abstract adapter base**

`backend/app/modules/integrations/adapters/__init__.py` — empty

`backend/app/modules/integrations/adapters/base.py`:

```python
from abc import ABC, abstractmethod


class IntegrationAdapter(ABC):
    """Base class for all integration adapters."""

    @abstractmethod
    async def on_task_created(self, task_data: dict, config: dict) -> None:
        pass

    @abstractmethod
    async def on_task_transitioned(self, task_data: dict, config: dict) -> None:
        pass

    @abstractmethod
    async def on_task_assigned(self, task_data: dict, config: dict) -> None:
        pass

    @abstractmethod
    async def validate_config(self, config: dict) -> bool:
        pass
```

- [ ] **Step 2: Create Slack adapter stub**

`backend/app/modules/integrations/adapters/slack.py`:

```python
from app.modules.integrations.adapters.base import IntegrationAdapter


class SlackAdapter(IntegrationAdapter):
    """Slack integration adapter.

    Requires config: {"bot_token": "xoxb-...", "channel_id": "C..."}
    """

    async def on_task_created(self, task_data: dict, config: dict) -> None:
        # TODO: Send Slack message to channel
        # channel = config.get("channel_id")
        # token = config.get("bot_token")
        # await self._post_message(token, channel, f"New task: {task_data['title']}")
        pass

    async def on_task_transitioned(self, task_data: dict, config: dict) -> None:
        pass

    async def on_task_assigned(self, task_data: dict, config: dict) -> None:
        pass

    async def validate_config(self, config: dict) -> bool:
        return "bot_token" in config and "channel_id" in config
```

- [ ] **Step 3: Create Notion adapter stub**

`backend/app/modules/integrations/adapters/notion.py`:

```python
from app.modules.integrations.adapters.base import IntegrationAdapter


class NotionAdapter(IntegrationAdapter):
    """Notion integration adapter.

    Requires config: {"api_key": "ntn_...", "database_id": "..."}
    """

    async def on_task_created(self, task_data: dict, config: dict) -> None:
        # TODO: Create Notion page in database
        pass

    async def on_task_transitioned(self, task_data: dict, config: dict) -> None:
        # TODO: Update Notion page status property
        pass

    async def on_task_assigned(self, task_data: dict, config: dict) -> None:
        pass

    async def validate_config(self, config: dict) -> bool:
        return "api_key" in config and "database_id" in config
```

- [ ] **Step 4: Create Google Meet adapter stub**

`backend/app/modules/integrations/adapters/google_meet.py`:

```python
from app.modules.integrations.adapters.base import IntegrationAdapter


class GoogleMeetAdapter(IntegrationAdapter):
    """Google Meet integration adapter.

    Requires config: {"credentials": {...}}
    """

    async def on_task_created(self, task_data: dict, config: dict) -> None:
        pass

    async def on_task_transitioned(self, task_data: dict, config: dict) -> None:
        # TODO: Auto-create Meet link when task enters a "Meeting" state
        pass

    async def on_task_assigned(self, task_data: dict, config: dict) -> None:
        pass

    async def validate_config(self, config: dict) -> bool:
        return "credentials" in config
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/modules/integrations/adapters/
git commit -m "feat: integration adapter architecture with Slack, Notion, Google Meet stubs"
```

---

## Task 5: Event Bus

**Files:**
- Create: `backend/app/events/__init__.py`
- Create: `backend/app/events/bus.py`
- Create: `backend/app/events/handlers.py`

- [ ] **Step 1: Create event bus**

`backend/app/events/__init__.py` — empty

`backend/app/events/bus.py`:

```python
import asyncio
from typing import Callable, Awaitable

EventHandler = Callable[[str, dict], Awaitable[None]]

_handlers: dict[str, list[EventHandler]] = {}


def on(event: str, handler: EventHandler) -> None:
    """Register an event handler."""
    if event not in _handlers:
        _handlers[event] = []
    _handlers[event].append(handler)


async def emit(event: str, data: dict) -> None:
    """Emit an event to all registered handlers."""
    handlers = _handlers.get(event, []) + _handlers.get("*", [])
    await asyncio.gather(
        *(handler(event, data) for handler in handlers),
        return_exceptions=True,
    )


def clear() -> None:
    """Clear all handlers (for testing)."""
    _handlers.clear()
```

- [ ] **Step 2: Create event handlers**

`backend/app/events/handlers.py`:

```python
from app.events import bus
from app.realtime.manager import manager


async def broadcast_to_websocket(event: str, data: dict) -> None:
    """Broadcast task events to WebSocket connections."""
    flow_id = data.get("flow_id")
    if flow_id:
        await manager.broadcast(flow_id, {"type": event, "data": data})


def register_handlers() -> None:
    """Register all event handlers. Call once at app startup."""
    bus.on("task.created", broadcast_to_websocket)
    bus.on("task.updated", broadcast_to_websocket)
    bus.on("task.transitioned", broadcast_to_websocket)
    bus.on("task.assigned", broadcast_to_websocket)
    bus.on("task.claimed", broadcast_to_websocket)
```

- [ ] **Step 3: Register handlers in main.py**

Add to `create_app()` in main.py:

```python
from app.events.handlers import register_handlers
register_handlers()
```

- [ ] **Step 4: Commit**

```bash
git add backend/app/events/ backend/app/main.py
git commit -m "feat: async event bus with WebSocket broadcast handlers"
```

---

## Task 6: Integration Router

**Files:**
- Create: `backend/app/modules/integrations/router.py`
- Modify: `backend/app/main.py`
- Create: `backend/tests/integrations/test_router.py`

- [ ] **Step 1: Write failing tests**

`backend/tests/integrations/test_router.py`:

```python
import pytest


async def _auth_headers(client, email="ir@test.com", name="IR"):
    await client.post("/api/v1/auth/register", json={"email": email, "password": "Strong1pass", "name": name})
    resp = await client.post("/api/v1/auth/login", json={"email": email, "password": "Strong1pass"})
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


async def _create_team(client, headers):
    resp = await client.post("/api/v1/teams", json={"name": "IntTeam"}, headers=headers)
    return resp.json()["id"]


@pytest.mark.asyncio
async def test_connect_integration(client):
    headers = await _auth_headers(client)
    team_id = await _create_team(client, headers)
    resp = await client.post(
        f"/api/v1/teams/{team_id}/integrations",
        json={"provider": "slack", "config": {"bot_token": "xoxb-test", "channel_id": "C123"}},
        headers=headers,
    )
    assert resp.status_code == 201
    assert resp.json()["provider"] == "slack"


@pytest.mark.asyncio
async def test_list_integrations(client):
    headers = await _auth_headers(client, email="li@test.com")
    team_id = await _create_team(client, headers)
    await client.post(f"/api/v1/teams/{team_id}/integrations", json={"provider": "slack", "config": {}}, headers=headers)
    resp = await client.get(f"/api/v1/teams/{team_id}/integrations", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 1


@pytest.mark.asyncio
async def test_disconnect_integration(client):
    headers = await _auth_headers(client, email="di@test.com")
    team_id = await _create_team(client, headers)
    create_resp = await client.post(f"/api/v1/teams/{team_id}/integrations", json={"provider": "notion", "config": {}}, headers=headers)
    int_id = create_resp.json()["id"]
    resp = await client.delete(f"/api/v1/integrations/{int_id}", headers=headers)
    assert resp.status_code == 204


@pytest.mark.asyncio
async def test_create_webhook(client):
    headers = await _auth_headers(client, email="cw@test.com")
    team_id = await _create_team(client, headers)
    resp = await client.post(
        f"/api/v1/teams/{team_id}/webhooks",
        json={"url": "https://example.com/hook", "events": ["task.created"]},
        headers=headers,
    )
    assert resp.status_code == 201
    assert resp.json()["url"] == "https://example.com/hook"


@pytest.mark.asyncio
async def test_list_webhooks(client):
    headers = await _auth_headers(client, email="lw@test.com")
    team_id = await _create_team(client, headers)
    await client.post(f"/api/v1/teams/{team_id}/webhooks", json={"url": "https://a.com", "events": ["task.created"]}, headers=headers)
    resp = await client.get(f"/api/v1/teams/{team_id}/webhooks", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 1


@pytest.mark.asyncio
async def test_generate_api_key(client):
    headers = await _auth_headers(client, email="gk@test.com")
    team_id = await _create_team(client, headers)
    resp = await client.post(
        f"/api/v1/teams/{team_id}/api-keys",
        json={"name": "Test Key", "scope": "read_write"},
        headers=headers,
    )
    assert resp.status_code == 201
    data = resp.json()
    assert "key" in data
    assert data["key"].startswith("flow_")
    assert data["key_prefix"].startswith("flow_")


@pytest.mark.asyncio
async def test_list_api_keys(client):
    headers = await _auth_headers(client, email="lk@test.com")
    team_id = await _create_team(client, headers)
    await client.post(f"/api/v1/teams/{team_id}/api-keys", json={"name": "K1"}, headers=headers)
    resp = await client.get(f"/api/v1/teams/{team_id}/api-keys", headers=headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    # Should NOT include the raw key
    assert "key" not in resp.json()[0] or resp.json()[0].get("key") is None


@pytest.mark.asyncio
async def test_revoke_api_key(client):
    headers = await _auth_headers(client, email="rk@test.com")
    team_id = await _create_team(client, headers)
    create_resp = await client.post(f"/api/v1/teams/{team_id}/api-keys", json={"name": "Revoke"}, headers=headers)
    key_id = create_resp.json()["id"]
    resp = await client.delete(f"/api/v1/api-keys/{key_id}", headers=headers)
    assert resp.status_code == 204
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/integrations/test_router.py -v
# Expected: FAIL — 404
```

- [ ] **Step 3: Create integration router**

`backend/app/modules/integrations/router.py`:

```python
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.integrations.models import Integration
from app.modules.integrations.schemas import (
    ApiKeyCreatedResponse,
    ApiKeyResponse,
    ConnectIntegrationRequest,
    CreateApiKeyRequest,
    CreateWebhookRequest,
    IntegrationResponse,
    WebhookDeliveryResponse,
    WebhookResponse,
)
from app.modules.integrations.service import IntegrationService
from app.modules.teams.service import TeamService

router = APIRouter(tags=["integrations"])


# --- Integrations ---

@router.post("/api/v1/teams/{team_id}/integrations", response_model=IntegrationResponse, status_code=status.HTTP_201_CREATED)
async def connect_integration(
    team_id: str,
    body: ConnectIntegrationRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    team_service = TeamService(db)
    await team_service.check_admin(team_id, current_user.id)
    service = IntegrationService(db)
    return await service.connect_integration(
        team_id=team_id, provider=body.provider, config=body.config
    )


@router.get("/api/v1/teams/{team_id}/integrations", response_model=list[IntegrationResponse])
async def list_integrations(
    team_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    team_service = TeamService(db)
    await team_service.check_membership(team_id, current_user.id)
    service = IntegrationService(db)
    return await service.list_integrations(team_id)


@router.delete("/api/v1/integrations/{integration_id}", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect_integration(
    integration_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = IntegrationService(db)
    # Get integration to check team membership
    from sqlalchemy import select
    result = await db.execute(select(Integration).where(Integration.id == integration_id))
    integration = result.scalar_one_or_none()
    if not integration:
        from app.shared.exceptions import NotFoundError
        raise NotFoundError("Integration not found")
    team_service = TeamService(db)
    await team_service.check_admin(integration.team_id, current_user.id)
    await service.disconnect_integration(integration_id)


# --- Webhooks ---

@router.post("/api/v1/teams/{team_id}/webhooks", response_model=WebhookResponse, status_code=status.HTTP_201_CREATED)
async def create_webhook(
    team_id: str,
    body: CreateWebhookRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    team_service = TeamService(db)
    await team_service.check_admin(team_id, current_user.id)
    service = IntegrationService(db)
    return await service.create_webhook(
        team_id=team_id, url=body.url, events=body.events
    )


@router.get("/api/v1/teams/{team_id}/webhooks", response_model=list[WebhookResponse])
async def list_webhooks(
    team_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    team_service = TeamService(db)
    await team_service.check_membership(team_id, current_user.id)
    service = IntegrationService(db)
    return await service.list_webhooks(team_id)


@router.get("/api/v1/webhooks/{webhook_id}/deliveries", response_model=list[WebhookDeliveryResponse])
async def get_deliveries(
    webhook_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = IntegrationService(db)
    return await service.get_webhook_deliveries(webhook_id)


# --- API Keys ---

@router.post("/api/v1/teams/{team_id}/api-keys", response_model=ApiKeyCreatedResponse, status_code=status.HTTP_201_CREATED)
async def generate_api_key(
    team_id: str,
    body: CreateApiKeyRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    team_service = TeamService(db)
    await team_service.check_admin(team_id, current_user.id)
    service = IntegrationService(db)
    result = await service.generate_api_key(
        team_id=team_id, name=body.name, scope=body.scope, created_by=current_user.id
    )
    api_key = result["api_key"]
    return ApiKeyCreatedResponse(
        id=api_key.id,
        team_id=api_key.team_id,
        name=api_key.name,
        key_prefix=api_key.key_prefix,
        scope=api_key.scope,
        created_at=api_key.created_at,
        revoked=api_key.revoked,
        key=result["key"],
    )


@router.get("/api/v1/teams/{team_id}/api-keys", response_model=list[ApiKeyResponse])
async def list_api_keys(
    team_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    team_service = TeamService(db)
    await team_service.check_membership(team_id, current_user.id)
    service = IntegrationService(db)
    return await service.list_api_keys(team_id)


@router.delete("/api/v1/api-keys/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_api_key(
    key_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = IntegrationService(db)
    await service.revoke_api_key(key_id)
```

- [ ] **Step 4: Mount integration router in main.py**

```python
from app.modules.integrations.router import router as integrations_router
app.include_router(integrations_router)
```

- [ ] **Step 5: Run all tests**

```bash
cd backend
pytest -v
# Expected: all PASSED
```

- [ ] **Step 6: Commit**

```bash
git add backend/app/modules/integrations/router.py backend/app/main.py backend/tests/integrations/
git commit -m "feat: integration, webhook, and API key API endpoints"
```

---

## Task 7: Alembic Migration

**Files:**
- Create: `backend/alembic/versions/004_integrations.py`
- Modify: `backend/alembic/env.py`

- [ ] **Step 1: Update alembic/env.py**

Add after existing imports:

```python
from app.modules.integrations.models import Integration, Webhook, WebhookDelivery, ApiKey  # noqa: F401
```

- [ ] **Step 2: Create migration**

`backend/alembic/versions/004_integrations.py`:

```python
"""integrations, webhooks, api_keys

Revision ID: 004
Revises: 003
Create Date: 2026-04-01
"""
from alembic import op
import sqlalchemy as sa

revision = "004"
down_revision = "003"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "integrations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("team_id", sa.String(36), sa.ForeignKey("teams.id"), nullable=False),
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("config", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("enabled", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "webhooks",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("team_id", sa.String(36), sa.ForeignKey("teams.id"), nullable=False),
        sa.Column("url", sa.String(500), nullable=False),
        sa.Column("events", sa.JSON, nullable=False, server_default="[]"),
        sa.Column("secret", sa.String(255), nullable=False),
        sa.Column("enabled", sa.Boolean, nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "webhook_deliveries",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("webhook_id", sa.String(36), sa.ForeignKey("webhooks.id"), nullable=False),
        sa.Column("event", sa.String(100), nullable=False),
        sa.Column("payload", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("status_code", sa.Integer, nullable=True),
        sa.Column("success", sa.Boolean, nullable=False, server_default="false"),
        sa.Column("error", sa.Text, nullable=True),
        sa.Column("attempt", sa.Integer, nullable=False, server_default="1"),
        sa.Column("delivered_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "api_keys",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("team_id", sa.String(36), sa.ForeignKey("teams.id"), nullable=False),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("key_hash", sa.String(255), nullable=False),
        sa.Column("key_prefix", sa.String(20), nullable=False),
        sa.Column("scope", sa.String(20), nullable=False, server_default="read_write"),
        sa.Column("created_by", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked", sa.Boolean, nullable=False, server_default="false"),
    )


def downgrade():
    op.drop_table("api_keys")
    op.drop_table("webhook_deliveries")
    op.drop_table("webhooks")
    op.drop_table("integrations")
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
git commit -m "feat: Alembic migration for integrations, webhooks, webhook_deliveries, api_keys"
```

---

## Task 8: Frontend Settings Page

**Files:**
- Create: `frontend/src/types/integration.ts`
- Create: `frontend/src/api/integrations.ts`
- Create: `frontend/src/hooks/useIntegrations.ts`
- Create: `frontend/src/components/settings/WebhookList.tsx`
- Create: `frontend/src/components/settings/CreateWebhookModal.tsx`
- Create: `frontend/src/components/settings/ApiKeyList.tsx`
- Create: `frontend/src/components/settings/CreateApiKeyModal.tsx`
- Create: `frontend/src/components/settings/IntegrationCard.tsx`
- Create: `frontend/src/pages/TeamSettingsPage.tsx`
- Modify: `frontend/src/App.tsx`

- [ ] **Step 1: Create integration types**

`frontend/src/types/integration.ts`:

```typescript
export interface Integration {
  id: string;
  team_id: string;
  provider: string;
  enabled: boolean;
  created_at: string;
}

export interface Webhook {
  id: string;
  team_id: string;
  url: string;
  events: string[];
  enabled: boolean;
  created_at: string;
}

export interface ApiKey {
  id: string;
  team_id: string;
  name: string;
  key_prefix: string;
  scope: string;
  created_at: string;
  revoked: boolean;
}

export interface ApiKeyCreated extends ApiKey {
  key: string;
}
```

- [ ] **Step 2: Create integrations API**

`frontend/src/api/integrations.ts`:

```typescript
import api from "./client";
import type { Integration, Webhook, ApiKey, ApiKeyCreated } from "../types/integration";

export async function connectIntegration(teamId: string, provider: string, config: Record<string, unknown> = {}): Promise<Integration> {
  const { data } = await api.post<Integration>(`/teams/${teamId}/integrations`, { provider, config });
  return data;
}

export async function listIntegrations(teamId: string): Promise<Integration[]> {
  const { data } = await api.get<Integration[]>(`/teams/${teamId}/integrations`);
  return data;
}

export async function disconnectIntegration(integrationId: string): Promise<void> {
  await api.delete(`/integrations/${integrationId}`);
}

export async function createWebhook(teamId: string, url: string, events: string[]): Promise<Webhook> {
  const { data } = await api.post<Webhook>(`/teams/${teamId}/webhooks`, { url, events });
  return data;
}

export async function listWebhooks(teamId: string): Promise<Webhook[]> {
  const { data } = await api.get<Webhook[]>(`/teams/${teamId}/webhooks`);
  return data;
}

export async function generateApiKey(teamId: string, name: string, scope: string = "read_write"): Promise<ApiKeyCreated> {
  const { data } = await api.post<ApiKeyCreated>(`/teams/${teamId}/api-keys`, { name, scope });
  return data;
}

export async function listApiKeys(teamId: string): Promise<ApiKey[]> {
  const { data } = await api.get<ApiKey[]>(`/teams/${teamId}/api-keys`);
  return data;
}

export async function revokeApiKey(keyId: string): Promise<void> {
  await api.delete(`/api-keys/${keyId}`);
}
```

- [ ] **Step 3: Create hooks**

`frontend/src/hooks/useIntegrations.ts`:

```typescript
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { listIntegrations, connectIntegration, disconnectIntegration, listWebhooks, createWebhook, listApiKeys, generateApiKey, revokeApiKey } from "../api/integrations";

export function useIntegrations(teamId: string) {
  return useQuery({ queryKey: ["teams", teamId, "integrations"], queryFn: () => listIntegrations(teamId), enabled: !!teamId });
}

export function useConnectIntegration(teamId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ provider, config }: { provider: string; config?: Record<string, unknown> }) => connectIntegration(teamId, provider, config),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["teams", teamId, "integrations"] }),
  });
}

export function useDisconnectIntegration(teamId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => disconnectIntegration(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["teams", teamId, "integrations"] }),
  });
}

export function useWebhooks(teamId: string) {
  return useQuery({ queryKey: ["teams", teamId, "webhooks"], queryFn: () => listWebhooks(teamId), enabled: !!teamId });
}

export function useCreateWebhook(teamId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ url, events }: { url: string; events: string[] }) => createWebhook(teamId, url, events),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["teams", teamId, "webhooks"] }),
  });
}

export function useApiKeys(teamId: string) {
  return useQuery({ queryKey: ["teams", teamId, "api-keys"], queryFn: () => listApiKeys(teamId), enabled: !!teamId });
}

export function useGenerateApiKey(teamId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ name, scope }: { name: string; scope?: string }) => generateApiKey(teamId, name, scope),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["teams", teamId, "api-keys"] }),
  });
}

export function useRevokeApiKey(teamId: string) {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (keyId: string) => revokeApiKey(keyId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["teams", teamId, "api-keys"] }),
  });
}
```

- [ ] **Step 4: Create settings components**

`frontend/src/components/settings/IntegrationCard.tsx`:

```typescript
import type { Integration } from "../../types/integration";

const PROVIDER_LABELS: Record<string, string> = { slack: "Slack", notion: "Notion", google_meet: "Google Meet" };

interface IntegrationCardProps { integration: Integration; onDisconnect: (id: string) => void; }

export function IntegrationCard({ integration, onDisconnect }: IntegrationCardProps) {
  return (
    <div className="flex items-center justify-between rounded-lg border border-gray-200 bg-white p-4">
      <div>
        <h4 className="text-sm font-semibold text-gray-900">{PROVIDER_LABELS[integration.provider] || integration.provider}</h4>
        <p className="text-xs text-gray-500">{integration.enabled ? "Connected" : "Disabled"}</p>
      </div>
      <button onClick={() => onDisconnect(integration.id)} className="text-sm text-red-600 hover:text-red-700">Disconnect</button>
    </div>
  );
}
```

`frontend/src/components/settings/WebhookList.tsx`:

```typescript
import type { Webhook } from "../../types/integration";

interface WebhookListProps { webhooks: Webhook[]; }

export function WebhookList({ webhooks }: WebhookListProps) {
  if (webhooks.length === 0) return <p className="text-sm text-gray-400">No webhooks configured.</p>;
  return (
    <div className="space-y-2">
      {webhooks.map((w) => (
        <div key={w.id} className="flex items-center justify-between rounded-lg border border-gray-200 bg-white p-3">
          <div>
            <p className="text-sm font-medium text-gray-900 truncate max-w-xs">{w.url}</p>
            <p className="text-xs text-gray-500">{w.events.join(", ")}</p>
          </div>
        </div>
      ))}
    </div>
  );
}
```

`frontend/src/components/settings/CreateWebhookModal.tsx`:

```typescript
import { useState } from "react";

const EVENTS = ["task.created", "task.updated", "task.transitioned", "task.assigned", "task.claimed", "flow.created", "flow.updated", "member.joined", "member.removed"];

interface Props { open: boolean; onClose: () => void; onSubmit: (url: string, events: string[]) => void; loading?: boolean; }

export function CreateWebhookModal({ open, onClose, onSubmit, loading }: Props) {
  const [url, setUrl] = useState("");
  const [selected, setSelected] = useState<string[]>([]);
  if (!open) return null;

  const toggle = (event: string) => setSelected((s) => s.includes(event) ? s.filter((e) => e !== event) : [...s, event]);
  const handleSubmit = (e: React.FormEvent) => { e.preventDefault(); onSubmit(url, selected); setUrl(""); setSelected([]); };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="w-full max-w-md rounded-lg bg-white p-6 shadow-xl">
        <h2 className="text-lg font-semibold text-gray-900">Add webhook</h2>
        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div>
            <label htmlFor="webhook-url" className="block text-sm font-medium text-gray-700">URL</label>
            <input id="webhook-url" type="url" value={url} onChange={(e) => setUrl(e.target.value)} required className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500" />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">Events</label>
            <div className="grid grid-cols-2 gap-1">
              {EVENTS.map((ev) => (
                <label key={ev} className="flex items-center gap-2 text-sm">
                  <input type="checkbox" checked={selected.includes(ev)} onChange={() => toggle(ev)} /> {ev}
                </label>
              ))}
            </div>
          </div>
          <div className="flex justify-end gap-3">
            <button type="button" onClick={onClose} className="rounded-md px-4 py-2 text-sm text-gray-700 hover:bg-gray-100">Cancel</button>
            <button type="submit" disabled={loading || selected.length === 0} className="rounded-md bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-700 disabled:opacity-50">{loading ? "Adding..." : "Add"}</button>
          </div>
        </form>
      </div>
    </div>
  );
}
```

`frontend/src/components/settings/ApiKeyList.tsx`:

```typescript
import type { ApiKey } from "../../types/integration";

interface Props { apiKeys: ApiKey[]; onRevoke: (id: string) => void; }

export function ApiKeyList({ apiKeys, onRevoke }: Props) {
  if (apiKeys.length === 0) return <p className="text-sm text-gray-400">No API keys.</p>;
  return (
    <div className="space-y-2">
      {apiKeys.map((k) => (
        <div key={k.id} className="flex items-center justify-between rounded-lg border border-gray-200 bg-white p-3">
          <div>
            <p className="text-sm font-medium text-gray-900">{k.name}</p>
            <p className="text-xs text-gray-500">{k.key_prefix}... &middot; {k.scope}</p>
          </div>
          <button onClick={() => onRevoke(k.id)} className="text-sm text-red-600 hover:text-red-700">Revoke</button>
        </div>
      ))}
    </div>
  );
}
```

`frontend/src/components/settings/CreateApiKeyModal.tsx`:

```typescript
import { useState } from "react";

interface Props { open: boolean; onClose: () => void; onSubmit: (name: string, scope: string) => void; loading?: boolean; }

export function CreateApiKeyModal({ open, onClose, onSubmit, loading }: Props) {
  const [name, setName] = useState("");
  const [scope, setScope] = useState("read_write");
  if (!open) return null;

  const handleSubmit = (e: React.FormEvent) => { e.preventDefault(); onSubmit(name, scope); setName(""); };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="w-full max-w-md rounded-lg bg-white p-6 shadow-xl">
        <h2 className="text-lg font-semibold text-gray-900">Generate API key</h2>
        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div>
            <label htmlFor="key-name" className="block text-sm font-medium text-gray-700">Key name</label>
            <input id="key-name" type="text" value={name} onChange={(e) => setName(e.target.value)} required className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500" />
          </div>
          <div>
            <label htmlFor="key-scope" className="block text-sm font-medium text-gray-700">Scope</label>
            <select id="key-scope" value={scope} onChange={(e) => setScope(e.target.value)} className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500">
              <option value="read_only">Read only</option>
              <option value="read_write">Read &amp; write</option>
              <option value="admin">Admin</option>
            </select>
          </div>
          <div className="flex justify-end gap-3">
            <button type="button" onClick={onClose} className="rounded-md px-4 py-2 text-sm text-gray-700 hover:bg-gray-100">Cancel</button>
            <button type="submit" disabled={loading} className="rounded-md bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-700 disabled:opacity-50">{loading ? "Generating..." : "Generate"}</button>
          </div>
        </form>
      </div>
    </div>
  );
}
```

- [ ] **Step 5: Create TeamSettingsPage**

`frontend/src/pages/TeamSettingsPage.tsx`:

```typescript
import { useState } from "react";
import { useParams } from "react-router-dom";
import { useIntegrations, useDisconnectIntegration, useWebhooks, useCreateWebhook, useApiKeys, useGenerateApiKey, useRevokeApiKey } from "../hooks/useIntegrations";
import { useMembers } from "../hooks/useTeams";
import { IntegrationCard } from "../components/settings/IntegrationCard";
import { WebhookList } from "../components/settings/WebhookList";
import { CreateWebhookModal } from "../components/settings/CreateWebhookModal";
import { ApiKeyList } from "../components/settings/ApiKeyList";
import { CreateApiKeyModal } from "../components/settings/CreateApiKeyModal";

export default function TeamSettingsPage() {
  const { teamId } = useParams<{ teamId: string }>();
  const { data: integrations } = useIntegrations(teamId!);
  const disconnect = useDisconnectIntegration(teamId!);
  const { data: webhooks } = useWebhooks(teamId!);
  const createWebhook = useCreateWebhook(teamId!);
  const { data: apiKeys } = useApiKeys(teamId!);
  const generateKey = useGenerateApiKey(teamId!);
  const revokeKey = useRevokeApiKey(teamId!);
  const { data: members } = useMembers(teamId!);

  const [showWebhookModal, setShowWebhookModal] = useState(false);
  const [showKeyModal, setShowKeyModal] = useState(false);
  const [newKey, setNewKey] = useState<string | null>(null);

  const handleCreateWebhook = (url: string, events: string[]) => {
    createWebhook.mutate({ url, events }, { onSuccess: () => setShowWebhookModal(false) });
  };

  const handleGenerateKey = (name: string, scope: string) => {
    generateKey.mutate({ name, scope }, {
      onSuccess: (data) => { setShowKeyModal(false); setNewKey(data.key); },
    });
  };

  return (
    <div className="mx-auto max-w-3xl px-4 py-12">
      <h1 className="text-2xl font-bold text-gray-900">Team Settings</h1>

      {/* Members */}
      <section className="mt-8">
        <h2 className="text-lg font-semibold text-gray-900">Members</h2>
        <div className="mt-3 space-y-2">
          {members?.map((m) => (
            <div key={m.id} className="flex items-center justify-between rounded-lg border border-gray-200 bg-white p-3">
              <div>
                <p className="text-sm font-medium text-gray-900">{m.user_name}</p>
                <p className="text-xs text-gray-500">{m.user_email}</p>
              </div>
              <span className="rounded-full bg-gray-100 px-2 py-0.5 text-xs text-gray-600">{m.role}</span>
            </div>
          ))}
        </div>
      </section>

      {/* Integrations */}
      <section className="mt-8">
        <h2 className="text-lg font-semibold text-gray-900">Integrations</h2>
        <div className="mt-3 space-y-2">
          {integrations?.map((i) => (
            <IntegrationCard key={i.id} integration={i} onDisconnect={(id) => disconnect.mutate(id)} />
          ))}
          {(!integrations || integrations.length === 0) && <p className="text-sm text-gray-400">No integrations connected.</p>}
        </div>
      </section>

      {/* Webhooks */}
      <section className="mt-8">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-gray-900">Webhooks</h2>
          <button onClick={() => setShowWebhookModal(true)} className="rounded-md bg-blue-600 px-3 py-1.5 text-sm text-white hover:bg-blue-700">Add webhook</button>
        </div>
        <div className="mt-3">
          <WebhookList webhooks={webhooks || []} />
        </div>
      </section>

      {/* API Keys */}
      <section className="mt-8">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-gray-900">API Keys</h2>
          <button onClick={() => setShowKeyModal(true)} className="rounded-md bg-blue-600 px-3 py-1.5 text-sm text-white hover:bg-blue-700">Generate key</button>
        </div>
        {newKey && (
          <div className="mt-3 rounded-md border border-green-200 bg-green-50 p-3">
            <p className="text-sm font-medium text-green-800">New API key (copy now — it won't be shown again):</p>
            <code className="mt-1 block text-sm text-green-900 break-all">{newKey}</code>
            <button onClick={() => setNewKey(null)} className="mt-2 text-xs text-green-600 hover:underline">Dismiss</button>
          </div>
        )}
        <div className="mt-3">
          <ApiKeyList apiKeys={apiKeys || []} onRevoke={(id) => revokeKey.mutate(id)} />
        </div>
      </section>

      <CreateWebhookModal open={showWebhookModal} onClose={() => setShowWebhookModal(false)} onSubmit={handleCreateWebhook} loading={createWebhook.isPending} />
      <CreateApiKeyModal open={showKeyModal} onClose={() => setShowKeyModal(false)} onSubmit={handleGenerateKey} loading={generateKey.isPending} />
    </div>
  );
}
```

- [ ] **Step 6: Add route in App.tsx**

```typescript
import TeamSettingsPage from "./pages/TeamSettingsPage";

// Protected route:
<Route path="/teams/:teamId/settings" element={<ProtectedRoute><TeamSettingsPage /></ProtectedRoute>} />
```

- [ ] **Step 7: Run frontend tests**

```bash
cd frontend
npx vitest run
# Expected: all PASSED
```

- [ ] **Step 8: Commit**

```bash
git add frontend/src/
git commit -m "feat: team settings page with integrations, webhooks, and API key management"
```

---

## Summary

**Plan 4 delivers:**
- Integration, Webhook, WebhookDelivery, ApiKey backend models
- Integration service with CRUD for integrations, webhooks, and API keys
- Webhook delivery with HMAC-SHA256 signing and exponential backoff retry (3 attempts)
- API key generation (hashed at rest, shown once), verification, revocation
- Integration adapter architecture (abstract base + Slack/Notion/Google Meet stubs)
- Async event bus with WebSocket broadcast handlers
- Complete API: connect/list/disconnect integrations, create/list webhooks, generate/list/revoke API keys, webhook delivery log
- Alembic migration for all integration tables
- Frontend: Team Settings page with members list, integration cards, webhook management, API key management with copy-once UX

**Deferred to post-MVP:**
- Slack adapter implementation (requires Slack app credentials)
- Notion adapter implementation (requires Notion API key)
- Google Meet adapter implementation (requires Google credentials)
- Webhook delivery triggered from event bus (wiring is in place, needs integration into task service mutations)
- Email notifications

**The MVP is architecturally complete.** All 4 plans deliver:
1. Auth + Teams (foundation)
2. Flow Engine (visual pipeline design)
3. Task Management (Kanban board + assignment)
4. Integrations (webhooks + API keys + adapter architecture)
