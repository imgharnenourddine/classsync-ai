from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, OperationalError
from starlette.exceptions import HTTPException

from app.core.schemas import ErrorDetail, ErrorResponse


class APIError(HTTPException):
    def __init__(
        self, status_code: int, code: str, message: str, headers: dict[str, str] | None = None
    ) -> None:
        super().__init__(status_code, message, headers)
        self.code = code


def unauthorized() -> APIError:
    return APIError(
        401, "unauthorized", "Invalid or missing credentials.", {"WWW-Authenticate": "Bearer"}
    )


def database_unavailable() -> APIError:
    return APIError(503, "service_unavailable", "Database is unavailable or not ready.")


def error_response(error: APIError) -> JSONResponse:
    payload = ErrorResponse(error=ErrorDetail(code=error.code, message=error.detail))
    return JSONResponse(payload.model_dump(), status_code=error.status_code, headers=error.headers)


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(HTTPException)
    async def http_error(_: Request, error: HTTPException) -> JSONResponse:
        if isinstance(error, APIError):
            return error_response(error)
        code = {
            401: "unauthorized",
            403: "forbidden",
            404: "not_found",
            405: "method_not_allowed",
        }.get(error.status_code, "http_error")
        message = error.detail if isinstance(error.detail, str) else "Request failed."
        return error_response(APIError(error.status_code, code, message, error.headers))

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, error: RequestValidationError) -> JSONResponse:
        # Validation errors can contain the original password or other input.
        return error_response(APIError(422, "invalid_input", "Request validation failed."))

    @app.exception_handler(OperationalError)
    async def db_error(_: Request, _error: OperationalError) -> JSONResponse:
        return error_response(database_unavailable())

    @app.exception_handler(IntegrityError)
    async def integrity_error(_: Request, error: IntegrityError) -> JSONResponse:
        if getattr(error.orig, "sqlstate", None) == "23505":
            return error_response(APIError(409, "conflict", "A conflicting record already exists."))
        return error_response(APIError(500, "internal_error", "An internal error occurred."))

    @app.exception_handler(Exception)
    async def server_error(_: Request, _error: Exception) -> JSONResponse:
        return error_response(APIError(500, "internal_error", "An internal error occurred."))
