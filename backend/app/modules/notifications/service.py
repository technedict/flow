from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.notifications.models import Notification


class NotificationService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(
        self, user_id: str, type: str, payload: dict
    ) -> Notification:
        notif = Notification(user_id=user_id, type=type, payload=payload)
        self.db.add(notif)
        await self.db.commit()
        await self.db.refresh(notif)
        return notif

    async def list_for_user(
        self, user_id: str, unread_only: bool = False
    ) -> list[Notification]:
        query = select(Notification).where(
            Notification.user_id == user_id
        ).order_by(Notification.created_at.desc())
        if unread_only:
            query = query.where(Notification.read == False)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def mark_read(self, notification_id: str) -> None:
        await self.db.execute(
            update(Notification)
            .where(Notification.id == notification_id)
            .values(read=True)
        )
        await self.db.commit()

    async def mark_all_read(self, user_id: str) -> None:
        await self.db.execute(
            update(Notification)
            .where(Notification.user_id == user_id, Notification.read == False)
            .values(read=True)
        )
        await self.db.commit()

    async def unread_count(self, user_id: str) -> int:
        result = await self.db.execute(
            select(Notification).where(
                Notification.user_id == user_id,
                Notification.read == False,
            )
        )
        return len(result.scalars().all())
