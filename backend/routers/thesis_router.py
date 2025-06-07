from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from db_config import get_db_session
from dependencies.auth import CurrentUser
from models.base import APIResponse
from models.base import Thesis as PydanticThesis
from models.base import ThesisCreate, ThesisUpdate
from services.optimize_service import OptimizeService
from services.thesis_service import ThesisService

router = APIRouter(prefix="/theses", tags=["thesis"])


async def get_thesis_service_from_state(request: Request) -> ThesisService:
    service = getattr(request.app.state, "thesis_service", None)
    if service is None:
        raise RuntimeError("ThesisService not initialized during application startup")
    return service


def get_optimize_service(request: Request) -> OptimizeService:
    service = getattr(request.app.state, "optimize_service", None)

    if service is None:
        raise RuntimeError("OptimizeService not initialized during application startup")

    return service


@router.post("/", response_model=APIResponse[PydanticThesis], status_code=201)
async def create_thesis(
    thesis_data: ThesisCreate,
    current_user: CurrentUser,
    thesis_service: ThesisService = Depends(get_thesis_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Creates a new thesis."""
    try:
        thesis = await thesis_service.create_thesis(
            db_session, thesis_data, current_user.id
        )
        return APIResponse.success(message="論文創建成功", data=thesis)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        print(f"Error creating thesis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/", response_model=APIResponse[List[PydanticThesis]])
async def get_theses(
    current_user: CurrentUser,
    thesis_service: ThesisService = Depends(get_thesis_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Retrieves all theses for the current user."""
    try:
        theses = await thesis_service.get_user_theses(db_session, current_user.id)
        return APIResponse.success(message="論文列表獲取成功", data=theses)
    except Exception as e:
        print(f"Error getting theses: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{thesis_id}", response_model=APIResponse[PydanticThesis])
async def get_thesis(
    thesis_id: UUID,
    current_user: CurrentUser,
    thesis_service: ThesisService = Depends(get_thesis_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Retrieves a specific thesis by ID for the current user."""
    try:
        thesis = await thesis_service.get_user_thesis_by_id(
            thesis_id, current_user.id, db_session
        )
        if thesis is None:
            raise HTTPException(status_code=404, detail="Thesis not found")
        return APIResponse.success(message="論文獲取成功", data=thesis)
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error getting thesis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{thesis_id}", response_model=APIResponse[PydanticThesis])
async def update_thesis(
    thesis_id: UUID,
    thesis_data: ThesisUpdate,
    current_user: CurrentUser,
    thesis_service: ThesisService = Depends(get_thesis_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Updates a thesis for the current user."""
    try:
        updated_thesis = await thesis_service.update_user_thesis(
            thesis_id, thesis_data, current_user.id, db_session
        )
        if updated_thesis is None:
            raise HTTPException(status_code=404, detail="Thesis not found")
        return APIResponse.success(message="論文更新成功", data=updated_thesis)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error updating thesis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{thesis_id}", response_model=APIResponse[None], status_code=200)
async def delete_thesis(
    thesis_id: UUID,
    current_user: CurrentUser,
    thesis_service: ThesisService = Depends(get_thesis_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Deletes a thesis for the current user."""
    try:
        deleted = await thesis_service.delete_user_thesis(
            thesis_id, current_user.id, db_session
        )
        if not deleted:
            raise HTTPException(status_code=404, detail="Thesis not found")
        return APIResponse.success(message="論文刪除成功")
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error deleting thesis: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{thesis_id}/optimize", response_model=APIResponse[str])
async def optimize_thesis(
    thesis_id: UUID,
    current_user: CurrentUser,
    optimize_service=Depends(get_optimize_service),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Optimizes a thesis using AI for the current user."""
    try:
        optimized_content = await optimize_service.optimize_thesis(
            thesis_id, current_user.id, db_session
        )
        return APIResponse.success(message="論文優化完成", data=optimized_content)
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error optimizing thesis: {e}")
        raise HTTPException(status_code=500, detail=str(e))
