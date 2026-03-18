from typing import Any

from fastapi import Request, status
from fastapi.exceptions import HTTPException
from fastapi.responses import JSONResponse

from exceptions.exceptions import (
    AppError,
    ConflictError,
    NotFoundError,
    PermissionDeniedError,
    ValidationError,
)
from models.base import APIResponse


async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    """統一處理 HTTPException,將其包裝成 APIResponse 格式。"""
    error_response: APIResponse[Any] = APIResponse.error(
        message=str(exc.detail),
        data=None,
    )

    return JSONResponse(
        status_code=exc.status_code,
        content=error_response.model_dump(),
    )


async def not_found_error_handler(
    _request: Request,
    exc: NotFoundError,
) -> JSONResponse:
    """處理 NotFoundError 及其子類別。"""
    error_response: APIResponse[Any] = APIResponse.error(message=exc.message, data=None)

    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content=error_response.model_dump(),
    )


async def conflict_error_handler(_request: Request, exc: ConflictError) -> JSONResponse:
    """處理 ConflictError。"""
    error_response: APIResponse[Any] = APIResponse.error(message=exc.message, data=None)

    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content=error_response.model_dump(),
    )


async def validation_error_handler(
    _request: Request,
    exc: ValidationError,
) -> JSONResponse:
    """處理業務邏輯 ValidationError。"""
    error_response: APIResponse[Any] = APIResponse.error(message=exc.message, data=None)

    return JSONResponse(
        status_code=status.HTTP_401_UNAUTHORIZED,
        content=error_response.model_dump(),
    )


async def permission_denied_error_handler(
    _request: Request,
    exc: PermissionDeniedError,
) -> JSONResponse:
    """處理 PermissionDeniedError。"""
    error_response: APIResponse[Any] = APIResponse.error(message=exc.message, data=None)

    return JSONResponse(
        status_code=status.HTTP_403_FORBIDDEN,
        content=error_response.model_dump(),
    )


async def app_exception_handler(_request: Request, exc: AppError) -> JSONResponse:
    """處理所有其他業務邏輯例外。"""
    error_response: APIResponse[Any] = APIResponse.error(message=exc.message, data=None)

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=error_response.model_dump(),
    )


async def validation_exception_handler(
    _request: Request,
    exc: Exception,
) -> JSONResponse:
    """處理驗證異常。"""
    error_response = APIResponse.error(
        message="驗證錯誤",
        data={"errors": exc.errors() if hasattr(exc, "errors") else str(exc)},
    )

    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=error_response.model_dump(),
    )


async def general_exception_handler(_request: Request, exc: Exception) -> JSONResponse:
    """處理所有其他未捕獲的異常。"""
    error_response = APIResponse.error(
        message="伺服器內部錯誤",
        data={"error": str(exc)} if hasattr(exc, "__str__") else None,
    )

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=error_response.model_dump(),
    )
