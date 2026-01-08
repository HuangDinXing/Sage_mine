import logging
import time
from typing import Annotated
from uuid import UUID

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy.ext.asyncio import AsyncSession

from containers import ApplicationContainer
from dependencies.database import get_db_session_dependency
from models.db import User
from services.auth_service import AuthService
from websocket.connection_manager import ConnectionManager

logger = logging.getLogger("routers.system")

router = APIRouter(tags=["system"])


@inject
async def get_user(
    auth_service: Annotated[
        AuthService,
        Depends(Provide[ApplicationContainer.auth_service]),
    ],
    session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
    token: str | None = Query(None),
) -> User | None:
    if not token:
        logger.warning("Failed to authenticate WebSocket connection: missing token")
        return None

    user = None

    try:
        user = await auth_service.get_current_user(token, session)
    except Exception as e:
        logger.warning(
            "Failed to authenticate WebSocket connection: not valid token: %s",
            e,
        )
        return None

    return user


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
        logger.exception("Failed to establish WebSocket connection")
        await websocket.close(code=status.WS_1011_INTERNAL_ERROR)
        return

    logger.info(
        "event=CONNECT client_id=%s user_id=%s ip=%s",
        client_id,
        user_id,
        client_ip,
    )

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
        duration = time.perf_counter() - start_time
        logger.info(
            "event=DISCONNECT client_id=%s duration=%.2fs",
            client_id,
            duration,
        )
        await connection_manager.disconnect(client_id)
    except Exception:
        duration = time.perf_counter() - start_time
        logger.exception(
            "event=ERROR client_id=%s duration=%.2fs",
            client_id,
            duration,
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
