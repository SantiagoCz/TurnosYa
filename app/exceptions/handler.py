"""Manejador global de excepciones para FastAPI."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.exceptions.domain import DomainError

logger = logging.getLogger(__name__)

REASON_BY_STATUS = {
    400: "Bad Request",
    401: "Unauthorized",
    403: "Forbidden",
    404: "Not Found",
    409: "Conflict",
    422: "Unprocessable Entity",
    429: "Too Many Requests",
    500: "Internal Server Error",
}


def _error_body(
    status_code: int, message: str, path: str, fields: dict | None = None
) -> dict:
    body: dict = {
        "status": status_code,
        "error": REASON_BY_STATUS.get(status_code, "Error"),
        "message": message,
        "detail": message,
        "path": path,
    }
    if fields:
        body["fields"] = fields
    return body


def register_exception_handlers(app: FastAPI) -> None:
    """Registra los handlers globales de errores de dominio, validación e inesperados."""

    @app.exception_handler(DomainError)
    async def handle_domain_error(request: Request, exc: DomainError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_body(exc.status_code, exc.message, request.url.path),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        fields = {}
        for err in exc.errors():
            field = ".".join(
                str(part)
                for part in err["loc"]
                if part not in ("body", "query", "path")
            )
            fields[field] = err["msg"].removeprefix("Value error, ")
        return JSONResponse(
            status_code=422,
            content=_error_body(422, "Errores de validación", request.url.path, fields),
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_body(exc.status_code, str(exc.detail), request.url.path),
        )

    @app.exception_handler(RateLimitExceeded)
    async def handle_rate_limit(request: Request, exc: RateLimitExceeded) -> JSONResponse:
        return JSONResponse(
            status_code=429,
            content=_error_body(
                429,
                "Demasiadas solicitudes, intentá de nuevo más tarde",
                request.url.path,
            ),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "Error no controlado en %s %s", request.method, request.url.path
        )
        return JSONResponse(
            status_code=500,
            content=_error_body(500, "Ocurrió un error inesperado", request.url.path),
        )