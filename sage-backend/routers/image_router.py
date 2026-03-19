from typing import Annotated
from uuid import UUID

from dependency_injector.wiring import inject
from fastapi import APIRouter, File, Form, UploadFile, status

from dependencies.auth import CurrentUser
from dependencies.database import DbSession
from dependencies.services import ImageServiceDepend
from models import ImageCreateRequest, ImageResponse, ImageUpdateRequest
from models.base import APIResponse

router = APIRouter(prefix="/images", tags=["image"])


@router.post("/", response_model=APIResponse[ImageResponse], status_code=status.HTTP_201_CREATED)
@inject
async def upload_image(  # noqa: PLR0913
    file: Annotated[UploadFile, File(...)],
    thesis_id: Annotated[UUID, Form(...)],
    alt: Annotated[str, Form(...)],
    current_user: CurrentUser,
    image_service: ImageServiceDepend,
    db_session: DbSession,
) -> APIResponse[ImageResponse]:
    image_data = ImageCreateRequest(thesis_id=thesis_id, alt=alt)
    image = await image_service.create_image(
        db_session,
        image_data,
        file,
        current_user.id,
    )

    return APIResponse.success(message="Image uploaded successfully", data=image)


@router.get("/thesis/{thesis_id}/", response_model=APIResponse[list[ImageResponse]])
@inject
async def get_images_by_thesis(
    thesis_id: UUID,
    current_user: CurrentUser,
    image_service: ImageServiceDepend,
    db_session: DbSession,
) -> APIResponse[list[ImageResponse]]:
    images = await image_service.get_images_by_thesis(
        db_session,
        thesis_id,
        current_user.id,
    )

    return APIResponse.success(message="Images retrieved successfully", data=images)


@router.get("/{image_id}/", response_model=APIResponse[ImageResponse])
@inject
async def get_image(
    image_id: UUID,
    current_user: CurrentUser,
    image_service: ImageServiceDepend,
    db_session: DbSession,
) -> APIResponse[ImageResponse]:
    image = await image_service.get_image_by_id(
        db_session,
        image_id,
        current_user.id,
    )

    return APIResponse.success(message="Image retrieved successfully", data=image)


@router.put("/{image_id}/", response_model=APIResponse[ImageResponse])
@inject
async def update_image(
    image_id: UUID,
    image_data: ImageUpdateRequest,
    current_user: CurrentUser,
    image_service: ImageServiceDepend,
    db_session: DbSession,
) -> APIResponse[ImageResponse]:
    updated_image = await image_service.update_image(
        db_session,
        image_id,
        image_data,
        current_user.id,
    )

    return APIResponse.success(message="Image updated successfully", data=updated_image)


@router.delete("/{image_id}/", response_model=APIResponse[None])
@inject
async def delete_image(
    image_id: UUID,
    current_user: CurrentUser,
    image_service: ImageServiceDepend,
    db_session: DbSession,
) -> APIResponse[None]:
    await image_service.delete_image(
        db_session,
        image_id,
        current_user.id,
    )

    return APIResponse.success(message="Image deleted successfully")
