import pytest
from app.modules.auth.models import User


@pytest.mark.asyncio
async def test_create_user_model(db):
    user = User(
        email="test@example.com",
        password_hash="hashed",
        name="Test User",
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    assert user.id is not None
    assert user.email == "test@example.com"
    assert user.name == "Test User"
    assert user.avatar is None
    assert user.oauth_provider is None
    assert user.created_at is not None
