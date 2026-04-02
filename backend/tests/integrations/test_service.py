import pytest
from app.modules.auth.models import User
from app.modules.teams.models import Team, TeamMember
from app.modules.integrations.models import Integration, Webhook, WebhookDelivery, ApiKey
from app.modules.integrations.service import IntegrationService
from app.modules.integrations.schemas import (
    CreateWebhookRequest,
    WebhookResponse,
    CreateApiKeyRequest,
    ApiKeyResponse,
    ApiKeyCreatedResponse,
    IntegrationResponse,
    ConnectIntegrationRequest,
)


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
