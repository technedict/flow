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
