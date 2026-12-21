"""FastAPI application entrypoint for AgentFlow AI."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.core.config import get_backend_settings
from backend.core.exceptions import AppException
from backend.db.session import Base, engine
from backend.routers import auth, documents, system, tickets, workflows


@asynccontextmanager
async def lifespan(_: FastAPI):
    from backend.seed import seed
    seed()
    yield


def create_app() -> FastAPI:
    settings = get_backend_settings()
    app = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(AppException)
    async def app_exception_handler(_: Request, exc: AppException) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": {"code": exc.code, "message": exc.message}},
        )

    app.include_router(auth.router)
    app.include_router(tickets.router)
    app.include_router(workflows.router)
    app.include_router(documents.router)
    app.include_router(system.router)
    return app


app = create_app()
