from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from db_config import get_db_session
from dependencies.auth import CurrentUser
from models.base import APIResponse
from models.base import Image as PydanticImage
from models.base import ImageCreate, ImageUpdate
from services.image_service import ImageService

router = APIRouter(prefix="/images", tags=["image"])


async def get_image_service_from_state(request: Request) -> ImageService:
    service = getattr(request.app.state, "image_service", None)
    if service is None:
        raise RuntimeError("ImageService not initialized during application startup")
    return service


@router.post("/", response_model=APIResponse[PydanticImage], status_code=201)
async def upload_image(
    current_user: CurrentUser,
    thesis_id: UUID = Form(...),
    alt: str = Form(...),
    file: UploadFile = File(...),
    image_service: ImageService = Depends(get_image_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Upload a new image for a thesis."""
    try:
        image_data = ImageCreate(thesis_id=thesis_id, alt=alt)
        image = await image_service.create_image(
            db_session, image_data, file, current_user.id
        )
        return APIResponse.success(message="圖片上傳成功", data=image)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        print(f"Error uploading image: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/thesis/{thesis_id}", response_model=APIResponse[List[PydanticImage]])
async def get_images_by_thesis(
    thesis_id: UUID,
    current_user: CurrentUser,
    image_service: ImageService = Depends(get_image_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Get all images for a specific thesis."""
    try:
        images = await image_service.get_images_by_thesis(
            db_session, thesis_id, current_user.id
        )
        return APIResponse.success(message="圖片列表獲取成功", data=images)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        print(f"Error getting images: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{image_id}", response_model=APIResponse[PydanticImage])
async def get_image(
    image_id: UUID,
    current_user: CurrentUser,
    image_service: ImageService = Depends(get_image_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Get a specific image by ID."""
    try:
        image = await image_service.get_image_by_id(
            image_id, current_user.id, db_session
        )
        if image is None:
            raise HTTPException(status_code=404, detail="Image not found")
        return APIResponse.success(message="圖片獲取成功", data=image)
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error getting image: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.put("/{image_id}", response_model=APIResponse[PydanticImage])
async def update_image(
    image_id: UUID,
    image_data: ImageUpdate,
    current_user: CurrentUser,
    image_service: ImageService = Depends(get_image_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Update an image's metadata."""
    try:
        updated_image = await image_service.update_image(
            image_id, image_data, current_user.id, db_session
        )
        if updated_image is None:
            raise HTTPException(status_code=404, detail="Image not found")
        return APIResponse.success(message="圖片更新成功", data=updated_image)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error updating image: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{image_id}", response_model=APIResponse[None], status_code=200)
async def delete_image(
    image_id: UUID,
    current_user: CurrentUser,
    image_service: ImageService = Depends(get_image_service_from_state),
    db_session: AsyncSession = Depends(get_db_session),
):
    """Delete an image."""
    try:
        deleted = await image_service.delete_image(
            image_id, current_user.id, db_session
        )
        if not deleted:
            raise HTTPException(status_code=404, detail="Image not found")
        return APIResponse.success(message="圖片刪除成功")
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(f"Error deleting image: {e}")
        raise HTTPException(status_code=500, detail=str(e))
