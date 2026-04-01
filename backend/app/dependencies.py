from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.modules.auth.models import User
from app.modules.auth.service import AuthService
from app.shared.exceptions import UnauthorizedError

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    payload = AuthService.verify_token(credentials.credentials)
    if payload.get("type") != "access":
        raise UnauthorizedError("Invalid access token")

    service = AuthService(db)
    user = await service.get_user_by_id(payload["sub"])
    if not user:
        raise UnauthorizedError("User not found")
    return user
