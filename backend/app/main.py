import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import SessionLocal, init_db
from app.core.seed import seed_if_empty
from app.routers import (
    chat_router,
    contributions_router,
    export_router,
    handoff_router,
    health_router,
    memories_router,
    workspaces_router,
)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    if settings.auto_seed and "PYTEST_CURRENT_TEST" not in os.environ:
        db = SessionLocal()
        try:
            seed_if_empty(db)
        finally:
            db.close()
    yield


def create_app() -> FastAPI:
    application = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Cross-AI Shared Context & Memory Hub API.",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    for router in (
        health_router,
        workspaces_router,
        contributions_router,
        memories_router,
        handoff_router,
        export_router,
        chat_router,
    ):
        application.include_router(router, prefix=settings.api_v1_prefix)

    return application


app = create_app()
