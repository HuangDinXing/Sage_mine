from typing import Annotated
from uuid import UUID

from dependency_injector.wiring import Provide, inject
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from containers import ApplicationContainer
from dependencies.auth import CurrentUser
from dependencies.database import get_db_session_dependency
from models import ImageCreateRequest, ImageResponse, ImageUpdateRequest
from models.base import APIResponse
from services.image_service import ImageService

router = APIRouter(prefix="/images", tags=["image"])


@router.post("/", response_model=APIResponse[ImageResponse], status_code=201)
@inject
async def upload_image(  # noqa: PLR0913
    file: Annotated[UploadFile, File(...)],
    thesis_id: Annotated[UUID, Form(...)],
    alt: Annotated[str, Form(...)],
    current_user: CurrentUser,
    image_service: Annotated[ImageService, Depends(Provide[ApplicationContainer.image_service])],
    db_session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
) -> APIResponse[ImageResponse]:
    """Upload a new image for a thesis."""
    try:
        image_data = ImageCreateRequest(thesis_id=thesis_id, alt=alt)
        image = await image_service.create_image(
            db_session,
            image_data,
            file,
            current_user.id,
        )
        return APIResponse.success(message="圖片上傳成功", data=image)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        print(f"Error uploading image: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/thesis/{thesis_id}/", response_model=APIResponse[list[ImageResponse]])
@inject
async def get_images_by_thesis(
    thesis_id: UUID,
    current_user: CurrentUser,
    image_service: Annotated[ImageService, Depends(Provide[ApplicationContainer.image_service])],
    db_session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
) -> APIResponse[list[ImageResponse]]:
    """Get all images for a specific thesis."""
    try:
        images = await image_service.get_images_by_thesis(
            db_session,
            thesis_id,
            current_user.id,
        )
        return APIResponse.success(message="圖片列表獲取成功", data=images)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except Exception as e:
        print(f"Error getting images: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e


@router.get("/{image_id}/", response_model=APIResponse[ImageResponse])
@inject
async def get_image(
    image_id: UUID,
    current_user: CurrentUser,
    image_service: Annotated[ImageService, Depends(Provide[ApplicationContainer.image_service])],
    db_session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
) -> APIResponse[ImageResponse]:
    """Get a specific image by ID."""
    try:
        image = await image_service.get_image_by_id(
            image_id,
            current_user.id,
            db_session,
        )
    except Exception as e:
        print(f"Error getting image: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e

    if image is None:
        raise HTTPException(status_code=404, detail="Image not found")
    return APIResponse.success(message="圖片獲取成功", data=image)


@router.put("/{image_id}/", response_model=APIResponse[ImageResponse])
@inject
async def update_image(
    image_id: UUID,
    image_data: ImageUpdateRequest,
    current_user: CurrentUser,
    image_service: Annotated[ImageService, Depends(Provide[ApplicationContainer.image_service])],
    db_session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
) -> APIResponse[ImageResponse]:
    """Update an image's metadata."""
    try:
        updated_image = await image_service.update_image(
            image_id,
            image_data,
            current_user.id,
            db_session,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        print(f"Error updating image: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e

    if updated_image is None:
        raise HTTPException(status_code=404, detail="Image not found")
    return APIResponse.success(message="圖片更新成功", data=updated_image)


@router.delete("/{image_id}/", response_model=APIResponse[None], status_code=200)
@inject
async def delete_image(
    image_id: UUID,
    current_user: CurrentUser,
    image_service: Annotated[ImageService, Depends(Provide[ApplicationContainer.image_service])],
    db_session: Annotated[AsyncSession, Depends(get_db_session_dependency)],
) -> APIResponse[None]:
    """Delete an image."""
    try:
        deleted = await image_service.delete_image(
            image_id,
            current_user.id,
            db_session,
        )
    except Exception as e:
        print(f"Error deleting image: {e}")
        raise HTTPException(status_code=500, detail=str(e)) from e

    if not deleted:
        raise HTTPException(status_code=404, detail="Image not found")
    return APIResponse.success(message="圖片刪除成功")
