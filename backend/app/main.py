from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.modules.auth.router import router as auth_router
from app.modules.flows.router import router as flows_router
from app.modules.notifications.router import router as notifications_router
from app.modules.tasks.router import router as tasks_router
from app.modules.teams.router import router as teams_router
from app.realtime.router import router as ws_router
from app.events.handlers import register_handlers
from app.modules.integrations.router import router as integrations_router
from app.shared.exceptions import AppException


def create_app() -> FastAPI:
    app = FastAPI(title="Flow API", version="0.1.0", docs_url="/docs")

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(AppException)
    async def app_exception_handler(request, exc: AppException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail, "code": exc.code},
        )

    @app.get("/api/v1/health")
    async def health():
        return {"status": "ok"}

    app.include_router(auth_router)
    app.include_router(teams_router)
    app.include_router(flows_router)
    app.include_router(tasks_router)
    app.include_router(notifications_router)
    app.include_router(ws_router)
    app.include_router(integrations_router)

    register_handlers()

    return app


app = create_app()
