import asyncio
import hashlib
import hmac
import json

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
