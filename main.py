"""FastAPI application entry point for TaskManager API."""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app import __version__
from app.database import create_tables
from app.routers import tasks

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Create database tables when the application starts."""
    create_tables()
    yield


app = FastAPI(
    title="TaskManager API",
    version=__version__,
    description=(
        "A small REST API to create, read, update and delete tasks. "
        "Data is stored in a SQLite database."
    ),
    lifespan=lifespan,
)

app.include_router(tasks.router)


@app.get("/health", tags=["health"], summary="Check API health")
def health_check() -> dict[str, str]:
    """Return the API status."""
    return {"status": "ok"}


_LOCATION_PREFIXES = {"body", "path", "query", "header", "cookie"}


def _format_validation_errors(exc: RequestValidationError) -> list[dict[str, str]]:
    """Convert Pydantic validation errors into a short, readable list."""
    formatted: list[dict[str, str]] = []
    for error in exc.errors():
        location = [str(part) for part in error.get("loc", ())]
        if location and location[0] in _LOCATION_PREFIXES:
            location = location[1:]
        # JSON decode errors point to a character position, not a field name.
        if all(part.isdigit() for part in location):
            location = []
        message = error.get("msg", "Invalid value.")
        if message.startswith("Value error, "):
            message = message[len("Value error, ") :]
        formatted.append(
            {
                "field": ".".join(location) or "body",
                "message": message,
            }
        )
    return formatted


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    """Return a consistent JSON body for validation errors."""
    return JSONResponse(
        status_code=422,
        content={
            "detail": "Validation failed.",
            "errors": _format_validation_errors(exc),
        },
    )


@app.exception_handler(Exception)
async def unexpected_exception_handler(
    _request: Request, exc: Exception
) -> JSONResponse:
    """Log unexpected errors and return a safe JSON response.

    The traceback stays in the server logs. Clients only get a short message.
    """
    logger.exception("Unexpected error while handling a request.", exc_info=exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error."},
    )
