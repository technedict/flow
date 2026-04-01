# Plan 1: Foundation — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Stand up the project scaffolding, database, auth system, and team management — the foundation everything else builds on.

**Architecture:** Modular monolith with FastAPI backend and React SPA frontend. Each backend module (auth, teams) has its own router, models, schemas, and service layer. Frontend uses Vite + React + TypeScript + Tailwind + Zustand + TanStack Query.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2.0 (async), Alembic, PostgreSQL, pytest, httpx | React 18, TypeScript, Vite, Tailwind CSS, Zustand, TanStack Query, React Router, Vitest, React Testing Library

---

## File Structure

### Backend

```
backend/
├── pyproject.toml
├── alembic.ini
├── alembic/
│   ├── env.py
│   └── versions/
├── app/
│   ├── __init__.py
│   ├── main.py                     # FastAPI app factory, router mounting, middleware
│   ├── config.py                   # Settings via pydantic-settings (env vars)
│   ├── database.py                 # Async engine, session factory, Base
│   ├── dependencies.py             # Shared deps (get_db, get_current_user)
│   ├── shared/
│   │   ├── __init__.py
│   │   ├── exceptions.py           # App-wide exception classes + handlers
│   │   └── middleware.py           # CORS, request ID, error handling
│   ├── modules/
│   │   ├── __init__.py
│   │   ├── auth/
│   │   │   ├── __init__.py
│   │   │   ├── router.py           # /api/v1/auth/* endpoints
│   │   │   ├── models.py           # User SQLAlchemy model
│   │   │   ├── schemas.py          # Pydantic request/response schemas
│   │   │   └── service.py          # Auth business logic (register, login, tokens)
│   │   └── teams/
│   │       ├── __init__.py
│   │       ├── router.py           # /api/v1/teams/* endpoints
│   │       ├── models.py           # Team, TeamMember models
│   │       ├── schemas.py          # Team request/response schemas
│   │       └── service.py          # Team business logic
├── tests/
│   ├── __init__.py
│   ├── conftest.py                 # Test DB, async client, fixtures
│   ├── auth/
│   │   ├── __init__.py
│   │   ├── test_service.py
│   │   └── test_router.py
│   └── teams/
│       ├── __init__.py
│       ├── test_service.py
│       └── test_router.py
```

### Frontend

```
frontend/
├── package.json
├── vite.config.ts
├── tsconfig.json
├── tailwind.config.js
├── postcss.config.js
├── index.html
├── src/
│   ├── main.tsx                    # React entry point
│   ├── App.tsx                     # Router + providers
│   ├── types/
│   │   └── index.ts                # Shared TypeScript types
│   ├── api/
│   │   ├── client.ts               # Axios instance + interceptors
│   │   ├── auth.ts                 # Auth API calls
│   │   └── teams.ts                # Teams API calls
│   ├── stores/
│   │   └── auth.ts                 # Zustand auth store (tokens, user)
│   ├── hooks/
│   │   ├── useAuth.ts              # Auth query hooks
│   │   └── useTeams.ts             # Teams query hooks
│   ├── components/
│   │   ├── layout/
│   │   │   └── TopNav.tsx          # Top nav bar with team switcher
│   │   ├── auth/
│   │   │   ├── LoginForm.tsx
│   │   │   ├── RegisterForm.tsx
│   │   │   └── OAuthButtons.tsx
│   │   └── teams/
│   │       ├── TeamCard.tsx
│   │       ├── CreateTeamModal.tsx
│   │       ├── MemberList.tsx
│   │       └── InviteMemberModal.tsx
│   └── pages/
│       ├── LoginPage.tsx
│       ├── RegisterPage.tsx
│       ├── TeamsPage.tsx
│       └── TeamDashboardPage.tsx
```

---

## Task 1: Backend Project Scaffolding

**Files:**
- Create: `backend/pyproject.toml`
- Create: `backend/app/__init__.py`
- Create: `backend/app/config.py`
- Create: `backend/app/main.py`
- Create: `backend/app/shared/__init__.py`
- Create: `backend/app/modules/__init__.py`

- [ ] **Step 1: Create pyproject.toml with dependencies**

```toml
[project]
name = "flow-backend"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.115.0",
    "uvicorn[standard]>=0.34.0",
    "sqlalchemy[asyncio]>=2.0.0",
    "asyncpg>=0.30.0",
    "alembic>=1.14.0",
    "pydantic-settings>=2.7.0",
    "python-jose[cryptography]>=3.3.0",
    "passlib[bcrypt]>=1.7.4",
    "authlib>=1.4.0",
    "httpx>=0.28.0",
    "python-multipart>=0.0.18",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.3.0",
    "pytest-asyncio>=0.25.0",
    "httpx>=0.28.0",
    "aiosqlite>=0.20.0",
]
```

- [ ] **Step 2: Create config.py**

```python
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+asyncpg://flow:flow@localhost:5432/flow"
    test_database_url: str = "sqlite+aiosqlite:///./test.db"
    secret_key: str = "change-me-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    cors_origins: list[str] = ["http://localhost:5173"]

    model_config = {"env_prefix": "FLOW_"}


settings = Settings()
```

- [ ] **Step 3: Create main.py with app factory**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings


def create_app() -> FastAPI:
    app = FastAPI(title="Flow API", version="0.1.0", docs_url="/docs")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/v1/health")
    async def health():
        return {"status": "ok"}

    return app


app = create_app()
```

- [ ] **Step 4: Create __init__.py files**

`backend/app/__init__.py` — empty file
`backend/app/shared/__init__.py` — empty file
`backend/app/modules/__init__.py` — empty file

- [ ] **Step 5: Install dependencies and verify server starts**

```bash
cd backend
pip install -e ".[dev]"
uvicorn app.main:app --host 0.0.0.0 --port 8000 &
sleep 2
curl http://localhost:8000/api/v1/health
# Expected: {"status":"ok"}
kill %1
```

- [ ] **Step 6: Commit**

```bash
git add backend/
git commit -m "feat: backend project scaffolding with FastAPI"
```

---

## Task 2: Database Setup + Alembic

**Files:**
- Create: `backend/app/database.py`
- Create: `backend/alembic.ini`
- Create: `backend/alembic/env.py`
- Create: `backend/alembic/versions/` (directory)

- [ ] **Step 1: Create database.py**

```python
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import settings

engine = create_async_engine(settings.database_url, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_db():
    async with async_session() as session:
        yield session
```

- [ ] **Step 2: Create alembic.ini**

```ini
[alembic]
script_location = alembic
sqlalchemy.url = postgresql+asyncpg://flow:flow@localhost:5432/flow

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console

[logger_sqlalchemy]
level = WARN
handlers =
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers =
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
```

- [ ] **Step 3: Create alembic/env.py for async migrations**

```python
import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import settings
from app.database import Base

# Import all models so Alembic sees them
from app.modules.auth.models import User  # noqa: F401
from app.modules.teams.models import Team, TeamMember  # noqa: F401

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline():
    url = settings.database_url
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online():
    connectable = create_async_engine(settings.database_url)
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
```

- [ ] **Step 4: Create alembic/versions/ directory**

```bash
mkdir -p backend/alembic/versions
touch backend/alembic/versions/.gitkeep
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/database.py backend/alembic.ini backend/alembic/
git commit -m "feat: database setup with async SQLAlchemy and Alembic"
```

---

## Task 3: Shared Exceptions + Error Handlers

**Files:**
- Create: `backend/app/shared/exceptions.py`
- Modify: `backend/app/main.py`

- [ ] **Step 1: Create exceptions.py**

```python
from fastapi import HTTPException, status


class AppException(HTTPException):
    def __init__(self, status_code: int, detail: str, code: str):
        super().__init__(status_code=status_code, detail=detail)
        self.code = code


class NotFoundError(AppException):
    def __init__(self, detail: str = "Resource not found"):
        super().__init__(
            status_code=status.HTTP_404_NOT_FOUND, detail=detail, code="NOT_FOUND"
        )


class ConflictError(AppException):
    def __init__(self, detail: str = "Resource already exists"):
        super().__init__(
            status_code=status.HTTP_409_CONFLICT, detail=detail, code="CONFLICT"
        )


class ForbiddenError(AppException):
    def __init__(self, detail: str = "Forbidden"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN, detail=detail, code="FORBIDDEN"
        )


class UnauthorizedError(AppException):
    def __init__(self, detail: str = "Invalid credentials"):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED, detail=detail, code="UNAUTHORIZED"
        )
```

- [ ] **Step 2: Add exception handler to main.py**

Add to `create_app()` before the health route:

```python
from fastapi.responses import JSONResponse
from app.shared.exceptions import AppException

@app.exception_handler(AppException)
async def app_exception_handler(request, exc: AppException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail, "code": exc.code},
    )
```

- [ ] **Step 3: Commit**

```bash
git add backend/app/shared/exceptions.py backend/app/main.py
git commit -m "feat: shared exception classes with consistent error response format"
```

---

## Task 4: Test Infrastructure

**Files:**
- Create: `backend/tests/__init__.py`
- Create: `backend/tests/conftest.py`
- Create: `backend/tests/auth/__init__.py`
- Create: `backend/tests/teams/__init__.py`

- [ ] **Step 1: Create conftest.py with async test client and in-memory DB**

```python
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import settings
from app.database import Base, get_db
from app.main import create_app

engine = create_async_engine(settings.test_database_url, echo=False)
test_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


@pytest_asyncio.fixture
async def db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with test_session() as session:
        yield session
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client(db):
    app = create_app()

    async def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
```

- [ ] **Step 2: Create __init__.py files**

`backend/tests/__init__.py` — empty
`backend/tests/auth/__init__.py` — empty
`backend/tests/teams/__init__.py` — empty

- [ ] **Step 3: Write a smoke test to verify the setup works**

Create `backend/tests/test_health.py`:

```python
import pytest


@pytest.mark.asyncio
async def test_health(client):
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
```

- [ ] **Step 4: Run the smoke test**

```bash
cd backend
pytest tests/test_health.py -v
# Expected: PASSED
```

- [ ] **Step 5: Commit**

```bash
git add backend/tests/
git commit -m "feat: test infrastructure with async client and in-memory SQLite"
```

---

## Task 5: User Model

**Files:**
- Create: `backend/app/modules/auth/__init__.py`
- Create: `backend/app/modules/auth/models.py`
- Test: `backend/tests/auth/test_service.py`

- [ ] **Step 1: Write failing test for User model creation**

`backend/tests/auth/test_service.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

```bash
cd backend
pytest tests/auth/test_service.py::test_create_user_model -v
# Expected: FAIL — ModuleNotFoundError or ImportError
```

- [ ] **Step 3: Create auth __init__.py and User model**

`backend/app/modules/auth/__init__.py` — empty

`backend/app/modules/auth/models.py`:

```python
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    avatar: Mapped[str | None] = mapped_column(String(500), nullable=True)
    oauth_provider: Mapped[str | None] = mapped_column(String(50), nullable=True)
    oauth_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
```

- [ ] **Step 4: Run test to verify it passes**

```bash
cd backend
pytest tests/auth/test_service.py::test_create_user_model -v
# Expected: PASSED
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/modules/auth/
git commit -m "feat: User model with SQLAlchemy"
```

---

## Task 6: Auth Schemas

**Files:**
- Create: `backend/app/modules/auth/schemas.py`

- [ ] **Step 1: Write failing test for schema validation**

Add to `backend/tests/auth/test_service.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/auth/test_service.py::test_register_request_valid -v
# Expected: FAIL — ImportError
```

- [ ] **Step 3: Create schemas.py**

```python
from datetime import datetime

from pydantic import BaseModel, EmailStr, field_validator


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    name: str

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain an uppercase letter")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain a digit")
        return v


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class UserResponse(BaseModel):
    id: str
    email: str
    name: str
    avatar: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class RefreshRequest(BaseModel):
    refresh_token: str
```

- [ ] **Step 4: Add `email-validator` to dependencies**

Add `"email-validator>=2.2.0"` to the `dependencies` list in `pyproject.toml` and reinstall:

```bash
cd backend
pip install -e ".[dev]"
```

- [ ] **Step 5: Run tests to verify they pass**

```bash
cd backend
pytest tests/auth/test_service.py -v
# Expected: all PASSED
```

- [ ] **Step 6: Commit**

```bash
git add backend/app/modules/auth/schemas.py backend/pyproject.toml
git commit -m "feat: auth Pydantic schemas with password validation"
```

---

## Task 7: Auth Service (Register + Login + Tokens)

**Files:**
- Create: `backend/app/modules/auth/service.py`
- Test: `backend/tests/auth/test_service.py`

- [ ] **Step 1: Write failing tests for auth service**

Add to `backend/tests/auth/test_service.py`:

```python
from app.modules.auth.service import AuthService


@pytest.mark.asyncio
async def test_register_creates_user(db):
    service = AuthService(db)
    user = await service.register(
        email="new@example.com", password="Strong1pass", name="New User"
    )
    assert user.email == "new@example.com"
    assert user.password_hash != "Strong1pass"  # hashed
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
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/auth/test_service.py::test_register_creates_user -v
# Expected: FAIL — ImportError
```

- [ ] **Step 3: Implement auth service**

```python
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.modules.auth.models import User
from app.shared.exceptions import ConflictError, UnauthorizedError

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def register(self, email: str, password: str, name: str) -> User:
        result = await self.db.execute(select(User).where(User.email == email))
        if result.scalar_one_or_none():
            raise ConflictError("Email already registered")

        user = User(
            email=email,
            password_hash=pwd_context.hash(password),
            name=name,
        )
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        return user

    async def login(self, email: str, password: str) -> dict:
        result = await self.db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        if not user or not pwd_context.verify(password, user.password_hash):
            raise UnauthorizedError("Invalid email or password")

        return {
            "access_token": self._create_access_token(user.id),
            "refresh_token": self._create_refresh_token(user.id),
            "token_type": "bearer",
        }

    async def refresh(self, refresh_token: str) -> dict:
        payload = self.verify_token(refresh_token)
        if payload.get("type") != "refresh":
            raise UnauthorizedError("Invalid refresh token")

        user_id = payload["sub"]
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if not user:
            raise UnauthorizedError("User not found")

        return {
            "access_token": self._create_access_token(user.id),
            "refresh_token": self._create_refresh_token(user.id),
            "token_type": "bearer",
        }

    async def get_user_by_id(self, user_id: str) -> User | None:
        result = await self.db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()

    def _create_access_token(self, user_id: str) -> str:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.access_token_expire_minutes
        )
        return jwt.encode(
            {"sub": user_id, "exp": expire, "type": "access"},
            settings.secret_key,
            algorithm=settings.algorithm,
        )

    def _create_refresh_token(self, user_id: str) -> str:
        expire = datetime.now(timezone.utc) + timedelta(
            days=settings.refresh_token_expire_days
        )
        return jwt.encode(
            {"sub": user_id, "exp": expire, "type": "refresh"},
            settings.secret_key,
            algorithm=settings.algorithm,
        )

    @staticmethod
    def verify_token(token: str) -> dict:
        try:
            payload = jwt.decode(
                token, settings.secret_key, algorithms=[settings.algorithm]
            )
            if "sub" not in payload:
                raise UnauthorizedError("Invalid token")
            return payload
        except JWTError:
            raise UnauthorizedError("Invalid token")
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend
pytest tests/auth/test_service.py -v
# Expected: all PASSED
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/modules/auth/service.py backend/tests/auth/test_service.py
git commit -m "feat: auth service with register, login, JWT token creation"
```

---

## Task 8: Auth Dependencies (get_current_user)

**Files:**
- Create: `backend/app/dependencies.py`
- Test: `backend/tests/auth/test_router.py`

- [ ] **Step 1: Write failing test for protected endpoint**

`backend/tests/auth/test_router.py`:

```python
import pytest
from app.modules.auth.service import AuthService


@pytest.mark.asyncio
async def test_unauthenticated_request_returns_401(client):
    response = await client.get("/api/v1/auth/me")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_authenticated_request_returns_user(client, db):
    service = AuthService(db)
    user = await service.register(
        email="me@example.com", password="Strong1pass", name="Me"
    )
    tokens = await service.login(email="me@example.com", password="Strong1pass")

    response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert response.status_code == 200
    assert response.json()["email"] == "me@example.com"
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/auth/test_router.py -v
# Expected: FAIL — 404 (route doesn't exist yet)
```

- [ ] **Step 3: Create dependencies.py**

```python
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
```

- [ ] **Step 4: Commit (route comes in next task)**

```bash
git add backend/app/dependencies.py
git commit -m "feat: get_current_user dependency for protected routes"
```

---

## Task 9: Auth Router

**Files:**
- Create: `backend/app/modules/auth/router.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/auth/test_router.py`

- [ ] **Step 1: Add more failing tests for auth endpoints**

Add to `backend/tests/auth/test_router.py`:

```python
@pytest.mark.asyncio
async def test_register_endpoint(client):
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": "new@test.com", "password": "Strong1pass", "name": "New"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "new@test.com"
    assert data["name"] == "New"
    assert "id" in data
    assert "password_hash" not in data


@pytest.mark.asyncio
async def test_register_duplicate_returns_409(client):
    payload = {"email": "dup@test.com", "password": "Strong1pass", "name": "Dup"}
    await client.post("/api/v1/auth/register", json=payload)
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_login_endpoint(client):
    await client.post(
        "/api/v1/auth/register",
        json={"email": "login@test.com", "password": "Strong1pass", "name": "L"},
    )
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "login@test.com", "password": "Strong1pass"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert "refresh_token" in data


@pytest.mark.asyncio
async def test_login_wrong_password_returns_401(client):
    await client.post(
        "/api/v1/auth/register",
        json={"email": "wrong@test.com", "password": "Strong1pass", "name": "W"},
    )
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "wrong@test.com", "password": "BadPass123"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_refresh_endpoint(client):
    await client.post(
        "/api/v1/auth/register",
        json={"email": "refresh@test.com", "password": "Strong1pass", "name": "R"},
    )
    login_resp = await client.post(
        "/api/v1/auth/login",
        json={"email": "refresh@test.com", "password": "Strong1pass"},
    )
    refresh_token = login_resp.json()["refresh_token"]

    response = await client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": refresh_token},
    )
    assert response.status_code == 200
    assert "access_token" in response.json()
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/auth/test_router.py -v
# Expected: FAIL — 404 (routes don't exist)
```

- [ ] **Step 3: Create auth router**

`backend/app/modules/auth/router.py`:

```python
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.auth.schemas import (
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.modules.auth.service import AuthService

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    service = AuthService(db)
    user = await service.register(email=body.email, password=body.password, name=body.name)
    return user


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    service = AuthService(db)
    return await service.login(email=body.email, password=body.password)


@router.post("/refresh", response_model=TokenResponse)
async def refresh(body: RefreshRequest, db: AsyncSession = Depends(get_db)):
    service = AuthService(db)
    return await service.refresh(refresh_token=body.refresh_token)


@router.get("/me", response_model=UserResponse)
async def me(current_user: User = Depends(get_current_user)):
    return current_user
```

- [ ] **Step 4: Mount auth router in main.py**

Add to `create_app()` in `backend/app/main.py`, before the health route:

```python
from app.modules.auth.router import router as auth_router
app.include_router(auth_router)
```

- [ ] **Step 5: Run all auth tests**

```bash
cd backend
pytest tests/auth/ -v
# Expected: all PASSED
```

- [ ] **Step 6: Commit**

```bash
git add backend/app/modules/auth/router.py backend/app/main.py backend/tests/auth/
git commit -m "feat: auth API endpoints — register, login, refresh, me"
```

---

## Task 10: Team + TeamMember Models

**Files:**
- Create: `backend/app/modules/teams/__init__.py`
- Create: `backend/app/modules/teams/models.py`
- Test: `backend/tests/teams/test_service.py`

- [ ] **Step 1: Write failing test for Team and TeamMember models**

`backend/tests/teams/test_service.py`:

```python
import pytest
from app.modules.auth.models import User
from app.modules.teams.models import Team, TeamMember


@pytest.mark.asyncio
async def test_create_team(db):
    user = User(email="owner@test.com", password_hash="h", name="Owner")
    db.add(user)
    await db.commit()
    await db.refresh(user)

    team = Team(name="My Team", slug="my-team", created_by=user.id)
    db.add(team)
    await db.commit()
    await db.refresh(team)

    assert team.id is not None
    assert team.name == "My Team"
    assert team.slug == "my-team"
    assert team.created_at is not None


@pytest.mark.asyncio
async def test_create_team_member(db):
    user = User(email="member@test.com", password_hash="h", name="Member")
    db.add(user)
    await db.commit()
    await db.refresh(user)

    team = Team(name="Team", slug="team", created_by=user.id)
    db.add(team)
    await db.commit()
    await db.refresh(team)

    membership = TeamMember(user_id=user.id, team_id=team.id, role="owner")
    db.add(membership)
    await db.commit()
    await db.refresh(membership)

    assert membership.role == "owner"
    assert membership.joined_at is not None
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/teams/test_service.py::test_create_team -v
# Expected: FAIL — ImportError
```

- [ ] **Step 3: Create team models**

`backend/app/modules/teams/__init__.py` — empty

`backend/app/modules/teams/models.py`:

```python
import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Team(Base):
    __tablename__ = "teams"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    created_by: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class TeamMember(Base):
    __tablename__ = "team_members"
    __table_args__ = (UniqueConstraint("user_id", "team_id"),)

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id"), nullable=False
    )
    team_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("teams.id"), nullable=False
    )
    role: Mapped[str] = mapped_column(String(20), nullable=False, default="member")
    joined_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend
pytest tests/teams/test_service.py -v
# Expected: all PASSED
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/modules/teams/ backend/tests/teams/
git commit -m "feat: Team and TeamMember models"
```

---

## Task 11: Team Schemas

**Files:**
- Create: `backend/app/modules/teams/schemas.py`

- [ ] **Step 1: Write failing test for team schemas**

Add to `backend/tests/teams/test_service.py`:

```python
from app.modules.teams.schemas import (
    CreateTeamRequest,
    TeamResponse,
    TeamMemberResponse,
    InviteRequest,
    UpdateRoleRequest,
)


def test_create_team_request():
    req = CreateTeamRequest(name="My Team")
    assert req.name == "My Team"


def test_invite_request():
    req = InviteRequest(email="invite@test.com")
    assert req.email == "invite@test.com"


def test_update_role_request_valid():
    req = UpdateRoleRequest(role="admin")
    assert req.role == "admin"


def test_update_role_request_rejects_invalid():
    from pydantic import ValidationError
    with pytest.raises(ValidationError):
        UpdateRoleRequest(role="superuser")
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/teams/test_service.py::test_create_team_request -v
# Expected: FAIL — ImportError
```

- [ ] **Step 3: Create team schemas**

```python
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, EmailStr


class CreateTeamRequest(BaseModel):
    name: str


class TeamResponse(BaseModel):
    id: str
    name: str
    slug: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TeamMemberResponse(BaseModel):
    id: str
    user_id: str
    team_id: str
    role: str
    joined_at: datetime
    user_name: str
    user_email: str


class InviteRequest(BaseModel):
    email: EmailStr


class UpdateRoleRequest(BaseModel):
    role: Literal["admin", "member"]
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend
pytest tests/teams/test_service.py -v
# Expected: all PASSED
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/modules/teams/schemas.py backend/tests/teams/test_service.py
git commit -m "feat: team Pydantic schemas"
```

---

## Task 12: Team Service

**Files:**
- Create: `backend/app/modules/teams/service.py`
- Test: `backend/tests/teams/test_service.py`

- [ ] **Step 1: Write failing tests for team service**

Add to `backend/tests/teams/test_service.py`:

```python
from app.modules.auth.models import User
from app.modules.teams.service import TeamService


async def _create_user(db, email="u@test.com", name="U") -> User:
    user = User(email=email, password_hash="h", name=name)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


@pytest.mark.asyncio
async def test_create_team_service(db):
    user = await _create_user(db)
    service = TeamService(db)
    team = await service.create_team(name="Dev Team", owner_id=user.id)
    assert team.name == "Dev Team"
    assert team.slug == "dev-team"


@pytest.mark.asyncio
async def test_create_team_adds_owner_as_member(db):
    user = await _create_user(db)
    service = TeamService(db)
    team = await service.create_team(name="Owned", owner_id=user.id)
    members = await service.list_members(team.id)
    assert len(members) == 1
    assert members[0]["role"] == "owner"
    assert members[0]["user_id"] == user.id


@pytest.mark.asyncio
async def test_duplicate_slug_appends_suffix(db):
    user = await _create_user(db)
    service = TeamService(db)
    t1 = await service.create_team(name="Same Name", owner_id=user.id)
    t2 = await service.create_team(name="Same Name", owner_id=user.id)
    assert t1.slug == "same-name"
    assert t2.slug.startswith("same-name-")


@pytest.mark.asyncio
async def test_add_member(db):
    owner = await _create_user(db, email="owner@test.com", name="Owner")
    member = await _create_user(db, email="member@test.com", name="Member")
    service = TeamService(db)
    team = await service.create_team(name="T", owner_id=owner.id)
    await service.add_member(team_id=team.id, user_id=member.id, role="member")
    members = await service.list_members(team.id)
    assert len(members) == 2


@pytest.mark.asyncio
async def test_update_member_role(db):
    owner = await _create_user(db, email="o@test.com", name="O")
    member = await _create_user(db, email="m@test.com", name="M")
    service = TeamService(db)
    team = await service.create_team(name="T", owner_id=owner.id)
    await service.add_member(team_id=team.id, user_id=member.id, role="member")
    await service.update_member_role(team_id=team.id, user_id=member.id, role="admin")
    members = await service.list_members(team.id)
    admin = next(m for m in members if m["user_id"] == member.id)
    assert admin["role"] == "admin"


@pytest.mark.asyncio
async def test_list_user_teams(db):
    user = await _create_user(db)
    service = TeamService(db)
    await service.create_team(name="A", owner_id=user.id)
    await service.create_team(name="B", owner_id=user.id)
    teams = await service.list_user_teams(user.id)
    assert len(teams) == 2
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/teams/test_service.py::test_create_team_service -v
# Expected: FAIL — ImportError
```

- [ ] **Step 3: Implement team service**

```python
import re
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.models import User
from app.modules.teams.models import Team, TeamMember
from app.shared.exceptions import ConflictError, ForbiddenError, NotFoundError


class TeamService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create_team(self, name: str, owner_id: str) -> Team:
        slug = await self._generate_slug(name)
        team = Team(name=name, slug=slug, created_by=owner_id)
        self.db.add(team)
        await self.db.commit()
        await self.db.refresh(team)

        member = TeamMember(user_id=owner_id, team_id=team.id, role="owner")
        self.db.add(member)
        await self.db.commit()

        return team

    async def get_team(self, team_id: str) -> Team:
        result = await self.db.execute(select(Team).where(Team.id == team_id))
        team = result.scalar_one_or_none()
        if not team:
            raise NotFoundError("Team not found")
        return team

    async def list_user_teams(self, user_id: str) -> list[Team]:
        result = await self.db.execute(
            select(Team)
            .join(TeamMember, TeamMember.team_id == Team.id)
            .where(TeamMember.user_id == user_id)
        )
        return list(result.scalars().all())

    async def add_member(self, team_id: str, user_id: str, role: str = "member") -> TeamMember:
        existing = await self.db.execute(
            select(TeamMember).where(
                TeamMember.team_id == team_id, TeamMember.user_id == user_id
            )
        )
        if existing.scalar_one_or_none():
            raise ConflictError("User is already a member of this team")

        member = TeamMember(user_id=user_id, team_id=team_id, role=role)
        self.db.add(member)
        await self.db.commit()
        await self.db.refresh(member)
        return member

    async def update_member_role(self, team_id: str, user_id: str, role: str) -> None:
        result = await self.db.execute(
            select(TeamMember).where(
                TeamMember.team_id == team_id, TeamMember.user_id == user_id
            )
        )
        member = result.scalar_one_or_none()
        if not member:
            raise NotFoundError("Member not found")
        if member.role == "owner":
            raise ForbiddenError("Cannot change owner role")
        member.role = role
        await self.db.commit()

    async def list_members(self, team_id: str) -> list[dict]:
        result = await self.db.execute(
            select(TeamMember, User)
            .join(User, User.id == TeamMember.user_id)
            .where(TeamMember.team_id == team_id)
        )
        rows = result.all()
        return [
            {
                "id": m.id,
                "user_id": m.user_id,
                "team_id": m.team_id,
                "role": m.role,
                "joined_at": m.joined_at,
                "user_name": u.name,
                "user_email": u.email,
            }
            for m, u in rows
        ]

    async def check_membership(self, team_id: str, user_id: str) -> TeamMember:
        result = await self.db.execute(
            select(TeamMember).where(
                TeamMember.team_id == team_id, TeamMember.user_id == user_id
            )
        )
        member = result.scalar_one_or_none()
        if not member:
            raise ForbiddenError("Not a member of this team")
        return member

    async def check_admin(self, team_id: str, user_id: str) -> TeamMember:
        member = await self.check_membership(team_id, user_id)
        if member.role not in ("owner", "admin"):
            raise ForbiddenError("Admin or owner role required")
        return member

    async def _generate_slug(self, name: str) -> str:
        base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        slug = base
        result = await self.db.execute(select(Team).where(Team.slug == slug))
        if not result.scalar_one_or_none():
            return slug
        slug = f"{base}-{uuid.uuid4().hex[:6]}"
        return slug
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd backend
pytest tests/teams/test_service.py -v
# Expected: all PASSED
```

- [ ] **Step 5: Commit**

```bash
git add backend/app/modules/teams/service.py backend/tests/teams/test_service.py
git commit -m "feat: team service — create, members, roles, slug generation"
```

---

## Task 13: Team Router

**Files:**
- Create: `backend/app/modules/teams/router.py`
- Modify: `backend/app/main.py`
- Test: `backend/tests/teams/test_router.py`

- [ ] **Step 1: Write failing tests for team endpoints**

`backend/tests/teams/test_router.py`:

```python
import pytest


async def _register_and_login(client, email="t@test.com", name="T"):
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Strong1pass", "name": name},
    )
    resp = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Strong1pass"},
    )
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_create_team(client):
    headers = await _register_and_login(client)
    response = await client.post(
        "/api/v1/teams",
        json={"name": "My Team"},
        headers=headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "My Team"
    assert data["slug"] == "my-team"


@pytest.mark.asyncio
async def test_list_user_teams(client):
    headers = await _register_and_login(client)
    await client.post("/api/v1/teams", json={"name": "A"}, headers=headers)
    await client.post("/api/v1/teams", json={"name": "B"}, headers=headers)
    response = await client.get("/api/v1/teams", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) == 2


@pytest.mark.asyncio
async def test_get_team(client):
    headers = await _register_and_login(client)
    create_resp = await client.post(
        "/api/v1/teams", json={"name": "Detail"}, headers=headers
    )
    team_id = create_resp.json()["id"]
    response = await client.get(f"/api/v1/teams/{team_id}", headers=headers)
    assert response.status_code == 200
    assert response.json()["name"] == "Detail"


@pytest.mark.asyncio
async def test_list_members(client):
    headers = await _register_and_login(client)
    create_resp = await client.post(
        "/api/v1/teams", json={"name": "Members"}, headers=headers
    )
    team_id = create_resp.json()["id"]
    response = await client.get(f"/api/v1/teams/{team_id}/members", headers=headers)
    assert response.status_code == 200
    members = response.json()
    assert len(members) == 1
    assert members[0]["role"] == "owner"


@pytest.mark.asyncio
async def test_invite_member(client):
    headers_owner = await _register_and_login(client, email="owner@test.com", name="Owner")
    headers_member = await _register_and_login(client, email="member@test.com", name="Member")

    create_resp = await client.post(
        "/api/v1/teams", json={"name": "Invite"}, headers=headers_owner
    )
    team_id = create_resp.json()["id"]

    response = await client.post(
        f"/api/v1/teams/{team_id}/invite",
        json={"email": "member@test.com"},
        headers=headers_owner,
    )
    assert response.status_code == 201

    members_resp = await client.get(
        f"/api/v1/teams/{team_id}/members", headers=headers_owner
    )
    assert len(members_resp.json()) == 2


@pytest.mark.asyncio
async def test_update_member_role(client):
    headers_owner = await _register_and_login(client, email="o2@test.com", name="O")
    headers_member = await _register_and_login(client, email="m2@test.com", name="M")

    create_resp = await client.post(
        "/api/v1/teams", json={"name": "Roles"}, headers=headers_owner
    )
    team_id = create_resp.json()["id"]

    await client.post(
        f"/api/v1/teams/{team_id}/invite",
        json={"email": "m2@test.com"},
        headers=headers_owner,
    )

    # Get member user_id
    members_resp = await client.get(
        f"/api/v1/teams/{team_id}/members", headers=headers_owner
    )
    member_user_id = next(
        m["user_id"] for m in members_resp.json() if m["role"] == "member"
    )

    response = await client.patch(
        f"/api/v1/teams/{team_id}/members/{member_user_id}",
        json={"role": "admin"},
        headers=headers_owner,
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_non_member_cannot_access_team(client):
    headers_owner = await _register_and_login(client, email="own@test.com", name="Own")
    headers_other = await _register_and_login(client, email="other@test.com", name="Other")

    create_resp = await client.post(
        "/api/v1/teams", json={"name": "Private"}, headers=headers_owner
    )
    team_id = create_resp.json()["id"]

    response = await client.get(f"/api/v1/teams/{team_id}", headers=headers_other)
    assert response.status_code == 403
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd backend
pytest tests/teams/test_router.py -v
# Expected: FAIL — 404 or ImportError
```

- [ ] **Step 3: Create team router**

```python
from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.dependencies import get_current_user
from app.modules.auth.models import User
from app.modules.teams.models import Team
from app.modules.teams.schemas import (
    CreateTeamRequest,
    InviteRequest,
    TeamMemberResponse,
    TeamResponse,
    UpdateRoleRequest,
)
from app.modules.teams.service import TeamService
from app.shared.exceptions import NotFoundError

router = APIRouter(prefix="/api/v1/teams", tags=["teams"])


@router.post("", response_model=TeamResponse, status_code=status.HTTP_201_CREATED)
async def create_team(
    body: CreateTeamRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TeamService(db)
    return await service.create_team(name=body.name, owner_id=current_user.id)


@router.get("", response_model=list[TeamResponse])
async def list_teams(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TeamService(db)
    return await service.list_user_teams(current_user.id)


@router.get("/{team_id}", response_model=TeamResponse)
async def get_team(
    team_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TeamService(db)
    await service.check_membership(team_id, current_user.id)
    return await service.get_team(team_id)


@router.get("/{team_id}/members", response_model=list[TeamMemberResponse])
async def list_members(
    team_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TeamService(db)
    await service.check_membership(team_id, current_user.id)
    return await service.list_members(team_id)


@router.post("/{team_id}/invite", status_code=status.HTTP_201_CREATED)
async def invite_member(
    team_id: str,
    body: InviteRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TeamService(db)
    await service.check_admin(team_id, current_user.id)

    result = await db.execute(select(User).where(User.email == body.email))
    invitee = result.scalar_one_or_none()
    if not invitee:
        raise NotFoundError("User not found — they must register first")

    member = await service.add_member(team_id=team_id, user_id=invitee.id)
    return {"status": "invited", "user_id": invitee.id}


@router.patch("/{team_id}/members/{user_id}")
async def update_role(
    team_id: str,
    user_id: str,
    body: UpdateRoleRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = TeamService(db)
    await service.check_admin(team_id, current_user.id)
    await service.update_member_role(team_id=team_id, user_id=user_id, role=body.role)
    return {"status": "updated"}
```

- [ ] **Step 4: Mount team router in main.py**

Add to `create_app()` in `backend/app/main.py`:

```python
from app.modules.teams.router import router as teams_router
app.include_router(teams_router)
```

- [ ] **Step 5: Run all team tests**

```bash
cd backend
pytest tests/teams/ -v
# Expected: all PASSED
```

- [ ] **Step 6: Run full test suite**

```bash
cd backend
pytest -v
# Expected: all PASSED
```

- [ ] **Step 7: Commit**

```bash
git add backend/app/modules/teams/router.py backend/app/main.py backend/tests/teams/
git commit -m "feat: team API endpoints — create, list, get, invite, update role"
```

---

## Task 14: Frontend Project Scaffolding

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/tsconfig.json`
- Create: `frontend/tailwind.config.js`
- Create: `frontend/postcss.config.js`
- Create: `frontend/index.html`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/App.tsx`

- [ ] **Step 1: Scaffold with Vite**

```bash
cd /home/technedict/Desktop/creations/flow
npm create vite@latest frontend -- --template react-ts
cd frontend
npm install
```

- [ ] **Step 2: Install dependencies**

```bash
cd /home/technedict/Desktop/creations/flow/frontend
npm install @tanstack/react-query zustand axios react-router-dom tailwindcss @tailwindcss/vite
npm install -D vitest @testing-library/react @testing-library/jest-dom jsdom @types/react-router-dom
```

- [ ] **Step 3: Configure Tailwind with Vite plugin**

Replace `frontend/vite.config.ts`:

```typescript
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: {
      "/api": {
        target: "http://localhost:8000",
        changeOrigin: true,
      },
      "/ws": {
        target: "ws://localhost:8000",
        ws: true,
      },
    },
  },
  test: {
    globals: true,
    environment: "jsdom",
    setupFiles: "./src/test-setup.ts",
  },
});
```

- [ ] **Step 4: Create Tailwind CSS entry**

Replace `frontend/src/index.css`:

```css
@import "tailwindcss";
```

- [ ] **Step 5: Create test setup**

`frontend/src/test-setup.ts`:

```typescript
import "@testing-library/jest-dom";
```

- [ ] **Step 6: Create App.tsx with router shell**

Replace `frontend/src/App.tsx`:

```typescript
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

const queryClient = new QueryClient();

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<div>Login</div>} />
          <Route path="/register" element={<div>Register</div>} />
          <Route path="/" element={<Navigate to="/login" replace />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
```

- [ ] **Step 7: Replace main.tsx**

```typescript
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import App from "./App";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>
);
```

- [ ] **Step 8: Verify dev server starts**

```bash
cd /home/technedict/Desktop/creations/flow/frontend
npm run dev &
sleep 3
curl -s http://localhost:5173 | head -5
# Expected: HTML output
kill %1
```

- [ ] **Step 9: Commit**

```bash
git add frontend/
git commit -m "feat: frontend scaffolding — React, TypeScript, Vite, Tailwind, TanStack Query"
```

---

## Task 15: Frontend Types + API Client

**Files:**
- Create: `frontend/src/types/index.ts`
- Create: `frontend/src/api/client.ts`
- Create: `frontend/src/api/auth.ts`
- Create: `frontend/src/api/teams.ts`

- [ ] **Step 1: Create shared types**

`frontend/src/types/index.ts`:

```typescript
export interface User {
  id: string;
  email: string;
  name: string;
  avatar: string | null;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface Team {
  id: string;
  name: string;
  slug: string;
  created_at: string;
}

export interface TeamMember {
  id: string;
  user_id: string;
  team_id: string;
  role: string;
  joined_at: string;
  user_name: string;
  user_email: string;
}
```

- [ ] **Step 2: Create API client with interceptors**

`frontend/src/api/client.ts`:

```typescript
import axios from "axios";

const api = axios.create({
  baseURL: "/api/v1",
  headers: { "Content-Type": "application/json" },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      const refreshToken = localStorage.getItem("refresh_token");
      if (refreshToken) {
        try {
          const { data } = await axios.post("/api/v1/auth/refresh", {
            refresh_token: refreshToken,
          });
          localStorage.setItem("access_token", data.access_token);
          localStorage.setItem("refresh_token", data.refresh_token);
          originalRequest.headers.Authorization = `Bearer ${data.access_token}`;
          return api(originalRequest);
        } catch {
          localStorage.removeItem("access_token");
          localStorage.removeItem("refresh_token");
          window.location.href = "/login";
        }
      }
    }
    return Promise.reject(error);
  }
);

export default api;
```

- [ ] **Step 3: Create auth API module**

`frontend/src/api/auth.ts`:

```typescript
import api from "./client";
import type { User, TokenResponse } from "../types";

export async function register(
  email: string,
  password: string,
  name: string
): Promise<User> {
  const { data } = await api.post<User>("/auth/register", {
    email,
    password,
    name,
  });
  return data;
}

export async function login(
  email: string,
  password: string
): Promise<TokenResponse> {
  const { data } = await api.post<TokenResponse>("/auth/login", {
    email,
    password,
  });
  return data;
}

export async function getMe(): Promise<User> {
  const { data } = await api.get<User>("/auth/me");
  return data;
}
```

- [ ] **Step 4: Create teams API module**

`frontend/src/api/teams.ts`:

```typescript
import api from "./client";
import type { Team, TeamMember } from "../types";

export async function createTeam(name: string): Promise<Team> {
  const { data } = await api.post<Team>("/teams", { name });
  return data;
}

export async function listTeams(): Promise<Team[]> {
  const { data } = await api.get<Team[]>("/teams");
  return data;
}

export async function getTeam(teamId: string): Promise<Team> {
  const { data } = await api.get<Team>(`/teams/${teamId}`);
  return data;
}

export async function listMembers(teamId: string): Promise<TeamMember[]> {
  const { data } = await api.get<TeamMember[]>(`/teams/${teamId}/members`);
  return data;
}

export async function inviteMember(
  teamId: string,
  email: string
): Promise<void> {
  await api.post(`/teams/${teamId}/invite`, { email });
}

export async function updateMemberRole(
  teamId: string,
  userId: string,
  role: string
): Promise<void> {
  await api.patch(`/teams/${teamId}/members/${userId}`, { role });
}
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/types/ frontend/src/api/
git commit -m "feat: frontend types and API client with token refresh"
```

---

## Task 16: Auth Store (Zustand)

**Files:**
- Create: `frontend/src/stores/auth.ts`

- [ ] **Step 1: Write test for auth store**

Create `frontend/src/stores/__tests__/auth.test.ts`:

```typescript
import { describe, it, expect, beforeEach, vi } from "vitest";
import { useAuthStore } from "../auth";

// Mock localStorage
const localStorageMock = (() => {
  let store: Record<string, string> = {};
  return {
    getItem: (key: string) => store[key] || null,
    setItem: (key: string, value: string) => { store[key] = value; },
    removeItem: (key: string) => { delete store[key]; },
    clear: () => { store = {}; },
  };
})();
Object.defineProperty(window, "localStorage", { value: localStorageMock });

describe("useAuthStore", () => {
  beforeEach(() => {
    localStorage.clear();
    useAuthStore.getState().logout();
  });

  it("starts logged out", () => {
    const state = useAuthStore.getState();
    expect(state.user).toBeNull();
    expect(state.isAuthenticated).toBe(false);
  });

  it("setTokens stores tokens and marks authenticated", () => {
    useAuthStore.getState().setTokens("access123", "refresh456");
    expect(localStorage.getItem("access_token")).toBe("access123");
    expect(localStorage.getItem("refresh_token")).toBe("refresh456");
    expect(useAuthStore.getState().isAuthenticated).toBe(true);
  });

  it("logout clears everything", () => {
    useAuthStore.getState().setTokens("a", "b");
    useAuthStore.getState().setUser({ id: "1", email: "a@b.com", name: "A", avatar: null, created_at: "" });
    useAuthStore.getState().logout();
    expect(useAuthStore.getState().user).toBeNull();
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
    expect(localStorage.getItem("access_token")).toBeNull();
  });
});
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
cd /home/technedict/Desktop/creations/flow/frontend
npx vitest run src/stores/__tests__/auth.test.ts
# Expected: FAIL — cannot find module
```

- [ ] **Step 3: Create auth store**

`frontend/src/stores/auth.ts`:

```typescript
import { create } from "zustand";
import type { User } from "../types";

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  setUser: (user: User) => void;
  setTokens: (access: string, refresh: string) => void;
  logout: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isAuthenticated: !!localStorage.getItem("access_token"),

  setUser: (user) => set({ user }),

  setTokens: (access, refresh) => {
    localStorage.setItem("access_token", access);
    localStorage.setItem("refresh_token", refresh);
    set({ isAuthenticated: true });
  },

  logout: () => {
    localStorage.removeItem("access_token");
    localStorage.removeItem("refresh_token");
    set({ user: null, isAuthenticated: false });
  },
}));
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
cd /home/technedict/Desktop/creations/flow/frontend
npx vitest run src/stores/__tests__/auth.test.ts
# Expected: all PASSED
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/stores/
git commit -m "feat: Zustand auth store with token management"
```

---

## Task 17: Login + Register Pages

**Files:**
- Create: `frontend/src/components/auth/LoginForm.tsx`
- Create: `frontend/src/components/auth/RegisterForm.tsx`
- Create: `frontend/src/pages/LoginPage.tsx`
- Create: `frontend/src/pages/RegisterPage.tsx`
- Modify: `frontend/src/App.tsx`

- [ ] **Step 1: Write test for LoginForm**

Create `frontend/src/components/auth/__tests__/LoginForm.test.tsx`:

```typescript
import { describe, it, expect, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { LoginForm } from "../LoginForm";

describe("LoginForm", () => {
  it("renders email and password fields", () => {
    render(<LoginForm onSubmit={vi.fn()} />);
    expect(screen.getByLabelText(/email/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/password/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /log in/i })).toBeInTheDocument();
  });

  it("calls onSubmit with email and password", async () => {
    const onSubmit = vi.fn();
    render(<LoginForm onSubmit={onSubmit} />);

    await userEvent.type(screen.getByLabelText(/email/i), "test@example.com");
    await userEvent.type(screen.getByLabelText(/password/i), "Strong1pass");
    await userEvent.click(screen.getByRole("button", { name: /log in/i }));

    expect(onSubmit).toHaveBeenCalledWith("test@example.com", "Strong1pass");
  });
});
```

- [ ] **Step 2: Install @testing-library/user-event**

```bash
cd /home/technedict/Desktop/creations/flow/frontend
npm install -D @testing-library/user-event
```

- [ ] **Step 3: Run test to verify it fails**

```bash
npx vitest run src/components/auth/__tests__/LoginForm.test.tsx
# Expected: FAIL — cannot find module
```

- [ ] **Step 4: Create LoginForm**

`frontend/src/components/auth/LoginForm.tsx`:

```typescript
import { useState } from "react";

interface LoginFormProps {
  onSubmit: (email: string, password: string) => void;
  error?: string;
  loading?: boolean;
}

export function LoginForm({ onSubmit, error, loading }: LoginFormProps) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit(email, password);
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4 w-full max-w-sm">
      <div>
        <label htmlFor="email" className="block text-sm font-medium text-gray-700">
          Email
        </label>
        <input
          id="email"
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
          className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
        />
      </div>
      <div>
        <label htmlFor="password" className="block text-sm font-medium text-gray-700">
          Password
        </label>
        <input
          id="password"
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
          className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
        />
      </div>
      {error && <p className="text-sm text-red-600">{error}</p>}
      <button
        type="submit"
        disabled={loading}
        className="w-full rounded-md bg-blue-600 px-4 py-2 text-white font-medium hover:bg-blue-700 disabled:opacity-50"
      >
        {loading ? "Logging in..." : "Log in"}
      </button>
    </form>
  );
}
```

- [ ] **Step 5: Run test to verify it passes**

```bash
npx vitest run src/components/auth/__tests__/LoginForm.test.tsx
# Expected: PASSED
```

- [ ] **Step 6: Create RegisterForm**

`frontend/src/components/auth/RegisterForm.tsx`:

```typescript
import { useState } from "react";

interface RegisterFormProps {
  onSubmit: (email: string, password: string, name: string) => void;
  error?: string;
  loading?: boolean;
}

export function RegisterForm({ onSubmit, error, loading }: RegisterFormProps) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit(email, password, name);
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-4 w-full max-w-sm">
      <div>
        <label htmlFor="name" className="block text-sm font-medium text-gray-700">
          Name
        </label>
        <input
          id="name"
          type="text"
          value={name}
          onChange={(e) => setName(e.target.value)}
          required
          className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
        />
      </div>
      <div>
        <label htmlFor="reg-email" className="block text-sm font-medium text-gray-700">
          Email
        </label>
        <input
          id="reg-email"
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
          className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
        />
      </div>
      <div>
        <label htmlFor="reg-password" className="block text-sm font-medium text-gray-700">
          Password
        </label>
        <input
          id="reg-password"
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          required
          className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
        />
        <p className="mt-1 text-xs text-gray-500">
          At least 8 characters, one uppercase letter, one digit
        </p>
      </div>
      {error && <p className="text-sm text-red-600">{error}</p>}
      <button
        type="submit"
        disabled={loading}
        className="w-full rounded-md bg-blue-600 px-4 py-2 text-white font-medium hover:bg-blue-700 disabled:opacity-50"
      >
        {loading ? "Creating account..." : "Create account"}
      </button>
    </form>
  );
}
```

- [ ] **Step 7: Create LoginPage**

`frontend/src/pages/LoginPage.tsx`:

```typescript
import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { LoginForm } from "../components/auth/LoginForm";
import { login, getMe } from "../api/auth";
import { useAuthStore } from "../stores/auth";

export default function LoginPage() {
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const { setTokens, setUser } = useAuthStore();

  const handleSubmit = async (email: string, password: string) => {
    setLoading(true);
    setError("");
    try {
      const tokens = await login(email, password);
      setTokens(tokens.access_token, tokens.refresh_token);
      const user = await getMe();
      setUser(user);
      navigate("/teams");
    } catch (err: any) {
      setError(err.response?.data?.detail || "Login failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-gray-50">
      <div className="w-full max-w-sm space-y-6">
        <div className="text-center">
          <h1 className="text-3xl font-bold text-gray-900">Flow</h1>
          <p className="mt-2 text-gray-600">Sign in to your account</p>
        </div>
        <LoginForm onSubmit={handleSubmit} error={error} loading={loading} />
        <p className="text-center text-sm text-gray-600">
          Don't have an account?{" "}
          <Link to="/register" className="text-blue-600 hover:underline">
            Register
          </Link>
        </p>
      </div>
    </div>
  );
}
```

- [ ] **Step 8: Create RegisterPage**

`frontend/src/pages/RegisterPage.tsx`:

```typescript
import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { RegisterForm } from "../components/auth/RegisterForm";
import { register, login, getMe } from "../api/auth";
import { useAuthStore } from "../stores/auth";

export default function RegisterPage() {
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();
  const { setTokens, setUser } = useAuthStore();

  const handleSubmit = async (email: string, password: string, name: string) => {
    setLoading(true);
    setError("");
    try {
      await register(email, password, name);
      const tokens = await login(email, password);
      setTokens(tokens.access_token, tokens.refresh_token);
      const user = await getMe();
      setUser(user);
      navigate("/teams");
    } catch (err: any) {
      setError(err.response?.data?.detail || "Registration failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-gray-50">
      <div className="w-full max-w-sm space-y-6">
        <div className="text-center">
          <h1 className="text-3xl font-bold text-gray-900">Flow</h1>
          <p className="mt-2 text-gray-600">Create your account</p>
        </div>
        <RegisterForm onSubmit={handleSubmit} error={error} loading={loading} />
        <p className="text-center text-sm text-gray-600">
          Already have an account?{" "}
          <Link to="/login" className="text-blue-600 hover:underline">
            Log in
          </Link>
        </p>
      </div>
    </div>
  );
}
```

- [ ] **Step 9: Update App.tsx routes**

Replace `frontend/src/App.tsx`:

```typescript
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import { useAuthStore } from "./stores/auth";

const queryClient = new QueryClient();

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route
            path="/teams"
            element={
              <ProtectedRoute>
                <div>Teams (coming next)</div>
              </ProtectedRoute>
            }
          />
          <Route path="/" element={<Navigate to="/login" replace />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
```

- [ ] **Step 10: Run frontend tests**

```bash
cd /home/technedict/Desktop/creations/flow/frontend
npx vitest run
# Expected: all PASSED
```

- [ ] **Step 11: Commit**

```bash
git add frontend/src/
git commit -m "feat: login and register pages with auth flow"
```

---

## Task 18: Teams Page + Team Dashboard

**Files:**
- Create: `frontend/src/hooks/useTeams.ts`
- Create: `frontend/src/components/teams/TeamCard.tsx`
- Create: `frontend/src/components/teams/CreateTeamModal.tsx`
- Create: `frontend/src/pages/TeamsPage.tsx`
- Create: `frontend/src/pages/TeamDashboardPage.tsx`
- Modify: `frontend/src/App.tsx`

- [ ] **Step 1: Create useTeams hook**

`frontend/src/hooks/useTeams.ts`:

```typescript
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { listTeams, createTeam, listMembers, inviteMember } from "../api/teams";

export function useTeams() {
  return useQuery({ queryKey: ["teams"], queryFn: listTeams });
}

export function useCreateTeam() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (name: string) => createTeam(name),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["teams"] }),
  });
}

export function useMembers(teamId: string) {
  return useQuery({
    queryKey: ["teams", teamId, "members"],
    queryFn: () => listMembers(teamId),
    enabled: !!teamId,
  });
}

export function useInviteMember(teamId: string) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (email: string) => inviteMember(teamId, email),
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ["teams", teamId, "members"] }),
  });
}
```

- [ ] **Step 2: Create TeamCard component**

`frontend/src/components/teams/TeamCard.tsx`:

```typescript
import { Link } from "react-router-dom";
import type { Team } from "../../types";

interface TeamCardProps {
  team: Team;
}

export function TeamCard({ team }: TeamCardProps) {
  return (
    <Link
      to={`/teams/${team.id}/flows`}
      className="block rounded-lg border border-gray-200 bg-white p-6 shadow-sm hover:shadow-md transition-shadow"
    >
      <h3 className="text-lg font-semibold text-gray-900">{team.name}</h3>
      <p className="mt-1 text-sm text-gray-500">/{team.slug}</p>
    </Link>
  );
}
```

- [ ] **Step 3: Create CreateTeamModal**

`frontend/src/components/teams/CreateTeamModal.tsx`:

```typescript
import { useState } from "react";

interface CreateTeamModalProps {
  open: boolean;
  onClose: () => void;
  onSubmit: (name: string) => void;
  loading?: boolean;
}

export function CreateTeamModal({ open, onClose, onSubmit, loading }: CreateTeamModalProps) {
  const [name, setName] = useState("");

  if (!open) return null;

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    onSubmit(name);
    setName("");
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div className="w-full max-w-md rounded-lg bg-white p-6 shadow-xl">
        <h2 className="text-lg font-semibold text-gray-900">Create a team</h2>
        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <div>
            <label htmlFor="team-name" className="block text-sm font-medium text-gray-700">
              Team name
            </label>
            <input
              id="team-name"
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              className="mt-1 block w-full rounded-md border border-gray-300 px-3 py-2 shadow-sm focus:border-blue-500 focus:outline-none focus:ring-1 focus:ring-blue-500"
            />
          </div>
          <div className="flex justify-end gap-3">
            <button
              type="button"
              onClick={onClose}
              className="rounded-md px-4 py-2 text-sm text-gray-700 hover:bg-gray-100"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={loading}
              className="rounded-md bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-700 disabled:opacity-50"
            >
              {loading ? "Creating..." : "Create"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
```

- [ ] **Step 4: Create TeamsPage**

`frontend/src/pages/TeamsPage.tsx`:

```typescript
import { useState } from "react";
import { useTeams, useCreateTeam } from "../hooks/useTeams";
import { TeamCard } from "../components/teams/TeamCard";
import { CreateTeamModal } from "../components/teams/CreateTeamModal";

export default function TeamsPage() {
  const { data: teams, isLoading } = useTeams();
  const createTeam = useCreateTeam();
  const [showCreate, setShowCreate] = useState(false);

  const handleCreate = (name: string) => {
    createTeam.mutate(name, {
      onSuccess: () => setShowCreate(false),
    });
  };

  if (isLoading) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-blue-600 border-t-transparent" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="mx-auto max-w-4xl px-4 py-12">
        <div className="flex items-center justify-between">
          <h1 className="text-2xl font-bold text-gray-900">Your teams</h1>
          <button
            onClick={() => setShowCreate(true)}
            className="rounded-md bg-blue-600 px-4 py-2 text-sm text-white hover:bg-blue-700"
          >
            New team
          </button>
        </div>
        {teams && teams.length === 0 ? (
          <div className="mt-12 text-center">
            <p className="text-gray-500">No teams yet. Create your first one.</p>
          </div>
        ) : (
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {teams?.map((team) => (
              <TeamCard key={team.id} team={team} />
            ))}
          </div>
        )}
      </div>
      <CreateTeamModal
        open={showCreate}
        onClose={() => setShowCreate(false)}
        onSubmit={handleCreate}
        loading={createTeam.isPending}
      />
    </div>
  );
}
```

- [ ] **Step 5: Create TeamDashboardPage (placeholder for Plan 2)**

`frontend/src/pages/TeamDashboardPage.tsx`:

```typescript
import { useParams, Link } from "react-router-dom";

export default function TeamDashboardPage() {
  const { teamId } = useParams<{ teamId: string }>();

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="mx-auto max-w-4xl px-4 py-12">
        <Link to="/teams" className="text-sm text-blue-600 hover:underline">
          &larr; Back to teams
        </Link>
        <h1 className="mt-4 text-2xl font-bold text-gray-900">Flows</h1>
        <p className="mt-4 text-gray-500">
          No flows yet. Flow designer coming in Plan 2.
        </p>
      </div>
    </div>
  );
}
```

- [ ] **Step 6: Update App.tsx with new routes**

Replace `frontend/src/App.tsx`:

```typescript
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import TeamsPage from "./pages/TeamsPage";
import TeamDashboardPage from "./pages/TeamDashboardPage";
import { useAuthStore } from "./stores/auth";

const queryClient = new QueryClient();

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route
            path="/teams"
            element={
              <ProtectedRoute>
                <TeamsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/teams/:teamId/flows"
            element={
              <ProtectedRoute>
                <TeamDashboardPage />
              </ProtectedRoute>
            }
          />
          <Route path="/" element={<Navigate to="/login" replace />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
```

- [ ] **Step 7: Run all frontend tests**

```bash
cd /home/technedict/Desktop/creations/flow/frontend
npx vitest run
# Expected: all PASSED
```

- [ ] **Step 8: Commit**

```bash
git add frontend/src/
git commit -m "feat: teams page with create modal and team dashboard shell"
```

---

## Task 19: TopNav Component

**Files:**
- Create: `frontend/src/components/layout/TopNav.tsx`
- Create: `frontend/src/hooks/useAuth.ts`
- Modify: `frontend/src/App.tsx`

- [ ] **Step 1: Create useAuth hook**

`frontend/src/hooks/useAuth.ts`:

```typescript
import { useQuery } from "@tanstack/react-query";
import { getMe } from "../api/auth";
import { useAuthStore } from "../stores/auth";
import { useEffect } from "react";

export function useAuth() {
  const { isAuthenticated, user, setUser, logout } = useAuthStore();

  const { data, isError } = useQuery({
    queryKey: ["me"],
    queryFn: getMe,
    enabled: isAuthenticated && !user,
    retry: false,
  });

  useEffect(() => {
    if (data) setUser(data);
    if (isError) logout();
  }, [data, isError, setUser, logout]);

  return { user: user ?? data ?? null, isAuthenticated, logout };
}
```

- [ ] **Step 2: Create TopNav**

`frontend/src/components/layout/TopNav.tsx`:

```typescript
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../../hooks/useAuth";

export function TopNav() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <nav className="border-b border-gray-200 bg-white">
      <div className="mx-auto flex h-14 max-w-7xl items-center justify-between px-4">
        <Link to="/teams" className="text-xl font-bold text-gray-900">
          Flow
        </Link>
        <div className="flex items-center gap-4">
          {user && (
            <span className="text-sm text-gray-600">{user.name}</span>
          )}
          <button
            onClick={handleLogout}
            className="rounded-md px-3 py-1.5 text-sm text-gray-600 hover:bg-gray-100"
          >
            Log out
          </button>
        </div>
      </div>
    </nav>
  );
}
```

- [ ] **Step 3: Add TopNav to protected layout in App.tsx**

Update the protected routes in `App.tsx` — wrap them with a layout that includes TopNav. Replace the `ProtectedRoute` component:

```typescript
import { TopNav } from "./components/layout/TopNav";

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated);
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  return (
    <div className="min-h-screen bg-gray-50">
      <TopNav />
      {children}
    </div>
  );
}
```

Remove the `min-h-screen bg-gray-50` wrapper from `TeamsPage` and `TeamDashboardPage` since the layout now provides it.

- [ ] **Step 4: Run all frontend tests**

```bash
cd /home/technedict/Desktop/creations/flow/frontend
npx vitest run
# Expected: all PASSED
```

- [ ] **Step 5: Commit**

```bash
git add frontend/src/
git commit -m "feat: TopNav with user info and logout"
```

---

## Task 20: Alembic Initial Migration + Git Init

**Files:**
- Modify: `backend/alembic/env.py` (already created)
- Create: first migration in `backend/alembic/versions/`
- Create: `.gitignore`

- [ ] **Step 1: Create .gitignore at project root**

`/home/technedict/Desktop/creations/flow/.gitignore`:

```
# Python
__pycache__/
*.pyc
*.egg-info/
dist/
.venv/
*.db

# Node
node_modules/
dist/

# IDE
.vscode/
.idea/

# Environment
.env
.env.local

# OS
.DS_Store
```

- [ ] **Step 2: Initialize git repo**

```bash
cd /home/technedict/Desktop/creations/flow
git init
```

- [ ] **Step 3: Generate Alembic migration**

Note: This requires a running PostgreSQL database. If not available, create the migration manually:

```bash
cd /home/technedict/Desktop/creations/flow/backend
alembic revision --autogenerate -m "initial: users, teams, team_members"
```

If PostgreSQL is not running, create the migration file manually at `backend/alembic/versions/001_initial.py`:

```python
"""initial: users, teams, team_members

Revision ID: 001
Revises:
Create Date: 2026-04-01
"""
from alembic import op
import sqlalchemy as sa

revision = "001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "users",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("email", sa.String(255), unique=True, nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("avatar", sa.String(500), nullable=True),
        sa.Column("oauth_provider", sa.String(50), nullable=True),
        sa.Column("oauth_id", sa.String(255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "teams",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("slug", sa.String(255), unique=True, nullable=False),
        sa.Column("created_by", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "team_members",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(36), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("team_id", sa.String(36), sa.ForeignKey("teams.id"), nullable=False),
        sa.Column("role", sa.String(20), nullable=False),
        sa.Column("joined_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "team_id"),
    )


def downgrade():
    op.drop_table("team_members")
    op.drop_table("teams")
    op.drop_table("users")
```

- [ ] **Step 4: Run full backend test suite**

```bash
cd /home/technedict/Desktop/creations/flow/backend
pytest -v
# Expected: all PASSED
```

- [ ] **Step 5: Run full frontend test suite**

```bash
cd /home/technedict/Desktop/creations/flow/frontend
npx vitest run
# Expected: all PASSED
```

- [ ] **Step 6: Initial commit with everything**

```bash
cd /home/technedict/Desktop/creations/flow
git add .
git commit -m "feat: Plan 1 Foundation — auth, teams, backend + frontend scaffolding"
```

---

## Summary

**Plan 1 delivers:**
- FastAPI backend with modular structure (auth + teams modules)
- User registration, login, JWT tokens, refresh flow
- Team CRUD, member invitations, role management
- Full test coverage (pytest + httpx for backend, Vitest for frontend)
- React SPA with login, register, teams list, team dashboard shell
- Zustand auth store with token management
- TanStack Query hooks for API data
- Tailwind-styled UI components
- Alembic migration for initial schema
- API client with automatic token refresh

**Deferred from Plan 1 (add as follow-up tasks):**
- OAuth login (Google, GitHub) — requires external app credentials and redirect URI setup. Auth service and router are structured to support it; implementation is adding the `/auth/oauth/{provider}` endpoint with authlib.
- `events.py` per module — the internal event bus is defined in the spec but not needed until Plan 3 (real-time notifications). Will be added when first consumed.

**What comes next:**
- **Plan 2: Flow Engine** — Flow model, FlowState, FlowTransition, React Flow canvas
- **Plan 3: Task Management** — Task CRUD, assignment engine, board view, WebSocket
- **Plan 4: Integrations** — Webhooks, Slack, Notion, Google Meet, API keys
