from typing import Any

from fastapi import Request, status
from fastapi.exceptions import HTTPException
from fastapi.responses import JSONResponse

from exceptions.exceptions import AppError
from schemas.base import APIResponse


async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    error_response: APIResponse[Any] = APIResponse.error(
        message=str(exc.detail),
        data=None,
    )

    return JSONResponse(
        status_code=exc.status_code,
        content=error_response.model_dump(),
    )


async def app_exception_handler(_request: Request, exc: AppError) -> JSONResponse:
    error_response: APIResponse[Any] = APIResponse.error(message=exc.message, data=None)

    return JSONResponse(
        status_code=exc.status_code,
        content=error_response.model_dump(),
    )


async def validation_exception_handler(
    _request: Request,
    exc: Exception,
) -> JSONResponse:
    error_response = APIResponse.error(
        message="Request validation failed",
        data={"errors": exc.errors() if hasattr(exc, "errors") else str(exc)},
    )

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=error_response.model_dump(),
    )


async def general_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
    # The logging middleware already logs the traceback with a request_id;
    # echoing str(exc) here would leak internals (paths, SQL) to the client.
    error_response: APIResponse[Any] = APIResponse.error(
        message="Internal server error",
        data=None,
    )

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=error_response.model_dump(),
    )
