import pytest
from app.modules.auth.models import User
from app.modules.auth.schemas import RegisterRequest, LoginRequest, TokenResponse, UserResponse


def test_register_request_valid():
    req = RegisterRequest(email="a@b.com", password="Strong1pass", name="Test")
    assert req.email == "a@b.com"


def test_register_request_rejects_short_password():
    import pytest as pt
    from pydantic import ValidationError
    with pt.raises(ValidationError):
        RegisterRequest(email="a@b.com", password="short", name="Test")


def test_token_response_shape():
    resp = TokenResponse(access_token="abc", refresh_token="def", token_type="bearer")
    assert resp.access_token == "abc"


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


from app.modules.auth.service import AuthService


@pytest.mark.asyncio
async def test_register_creates_user(db):
    service = AuthService(db)
    user = await service.register(
        email="new@example.com", password="Strong1pass", name="New User"
    )
    assert user.email == "new@example.com"
    assert user.password_hash != "Strong1pass"
    assert user.id is not None


@pytest.mark.asyncio
async def test_register_duplicate_email_raises(db):
    from app.shared.exceptions import ConflictError

    service = AuthService(db)
    await service.register(email="dup@example.com", password="Strong1pass", name="A")
    with pytest.raises(ConflictError):
        await service.register(email="dup@example.com", password="Strong1pass", name="B")


@pytest.mark.asyncio
async def test_login_returns_tokens(db):
    service = AuthService(db)
    await service.register(email="login@example.com", password="Strong1pass", name="L")
    tokens = await service.login(email="login@example.com", password="Strong1pass")
    assert "access_token" in tokens
    assert "refresh_token" in tokens


@pytest.mark.asyncio
async def test_login_wrong_password_raises(db):
    from app.shared.exceptions import UnauthorizedError

    service = AuthService(db)
    await service.register(email="wp@example.com", password="Strong1pass", name="W")
    with pytest.raises(UnauthorizedError):
        await service.login(email="wp@example.com", password="WrongPass1")


def test_verify_token_valid():
    service = AuthService.__new__(AuthService)
    token = service._create_access_token(user_id="abc-123")
    payload = service.verify_token(token)
    assert payload["sub"] == "abc-123"
    assert payload["type"] == "access"
