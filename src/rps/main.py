"""Application factory."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from rps.api.routes import router
from rps.errors import DomainError, GameNotFound


async def _game_not_found(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=404, content={"detail": "Game not found"})


async def _domain_error(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": str(exc)})


async def _unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500, content={"detail": "An unexpected error occurred"}
    )


def create_app() -> FastAPI:
    app = FastAPI(title="Rock Paper Scissors API")
    app.include_router(router)
    app.add_exception_handler(GameNotFound, _game_not_found)
    app.add_exception_handler(DomainError, _domain_error)
    app.add_exception_handler(Exception, _unexpected_error)
    return app


app = create_app()
