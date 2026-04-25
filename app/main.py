from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import routes_auth, routes_chat
from app.core.config import settings
from app.db.base import Base
from app.db.session import engine
from app.db import models  # noqa: F401  # ensure models are registered on Base.metadata


@asynccontextmanager
async def lifespan(_: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name, lifespan=lifespan)

    app.include_router(routes_auth.router, prefix="/auth", tags=["auth"])
    app.include_router(routes_chat.router, prefix="/chat", tags=["chat"])

    @app.get("/health", tags=["system"])
    async def health() -> dict[str, str]:
        return {"status": "ok", "env": settings.env}

    return app


app = create_app()
