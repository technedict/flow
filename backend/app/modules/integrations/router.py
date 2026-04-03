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
