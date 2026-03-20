import time
from typing import Annotated
from uuid import UUID

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect, status

from core.containers import ApplicationContainer
from dependencies.services import AuthServiceDep
from exceptions.exceptions import AppError
from models import User
from utils.logging_config import get_logger
from websocket.connection_manager import ConnectionManager

logger = get_logger(__name__)

router = APIRouter(tags=["system"])


async def get_user(
    auth_service: AuthServiceDep,
    token: str | None = Query(None),
) -> User | None:
    if not token:
        logger.warning("websocket_auth_missing_token")
        return None

    try:
        return await auth_service.get_current_user(token)
    except AppError as e:
        logger.warning(
            "websocket_auth_invalid_token",
            error=str(e),
        )
        return None


@inject
async def handle_websocket_messages(
    websocket: WebSocket,
    user_id: UUID,
    client_id: UUID | None,
    connection_manager: ConnectionManager,
) -> None:
    start_time = time.perf_counter()
    client_ip = websocket.client.host if websocket.client else "unknown"

    try:
        client_id = await connection_manager.connect(
            websocket=websocket,
            client_id=client_id,
        )
    except Exception:
        logger.exception("websocket_connection_failed")
        await websocket.close(code=status.WS_1011_INTERNAL_ERROR)
        return

    logger.info(
        "websocket_connected",
        client_id=str(client_id),
        user_id=str(user_id),
        client_ip=client_ip,
    )

    disconnected_normally = False
    try:
        while True:
            data = await websocket.receive_text()

            response = await connection_manager.handle_message(
                client_id=client_id,
                user_id=user_id,
                message=data,
            )

            if response:
                await websocket.send_text(response)
    except WebSocketDisconnect:
        disconnected_normally = True
    except Exception:
        logger.exception(
            "websocket_error",
            client_id=str(client_id),
        )
    finally:
        duration = time.perf_counter() - start_time
        if disconnected_normally:
            logger.info(
                "websocket_disconnected",
                client_id=str(client_id),
                duration_seconds=round(duration, 2),
            )
        await connection_manager.disconnect(client_id)


@router.websocket("/agent/")
@inject
async def websocket_endpoint(
    websocket: WebSocket,
    connection_manager: Annotated[
        ConnectionManager,
        Depends(Provide[ApplicationContainer.connection_manager]),
    ],
    client_id: UUID | None = None,
    user: Annotated[User | None, Depends(get_user)] = None,
) -> None:
    if not user:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await handle_websocket_messages(
        websocket=websocket,
        user_id=user.id,
        client_id=client_id,
        connection_manager=connection_manager,
    )
