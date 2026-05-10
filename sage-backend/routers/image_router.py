from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, File, Form, UploadFile, status

from dependencies.auth import CurrentUser
from dependencies.services import ImageServiceDep
from schemas import ImageCreateRequest, ImageResponse, ImageUpdateRequest
from schemas.base import APIResponse

router = APIRouter(prefix="/images", tags=["image"])


@router.post(
    "/", response_model=APIResponse[ImageResponse], status_code=status.HTTP_201_CREATED
)
async def upload_image(
    file: Annotated[UploadFile, File(...)],
    thesis_id: Annotated[UUID, Form(...)],
    alt: Annotated[str, Form(...)],
    current_user: CurrentUser,
    image_service: ImageServiceDep,
) -> APIResponse[ImageResponse]:
    image_data = ImageCreateRequest(thesis_id=thesis_id, alt=alt)
    image = await image_service.create_image(
        image_data,
        file,
        current_user.id,
    )

    return APIResponse.success(message="Image uploaded successfully", data=image)


@router.get("/thesis/{thesis_id}/", response_model=APIResponse[list[ImageResponse]])
async def get_images_by_thesis(
    thesis_id: UUID,
    current_user: CurrentUser,
    image_service: ImageServiceDep,
) -> APIResponse[list[ImageResponse]]:
    images = await image_service.get_images_by_thesis(
        thesis_id,
        current_user.id,
    )

    return APIResponse.success(message="Images retrieved successfully", data=images)


@router.get("/{image_id}/", response_model=APIResponse[ImageResponse])
async def get_image(
    image_id: UUID,
    current_user: CurrentUser,
    image_service: ImageServiceDep,
) -> APIResponse[ImageResponse]:
    image = await image_service.get_image_by_id(
        image_id,
        current_user.id,
    )

    return APIResponse.success(message="Image retrieved successfully", data=image)


@router.put("/{image_id}/", response_model=APIResponse[ImageResponse])
async def update_image(
    image_id: UUID,
    image_data: ImageUpdateRequest,
    current_user: CurrentUser,
    image_service: ImageServiceDep,
) -> APIResponse[ImageResponse]:
    updated_image = await image_service.update_image(
        image_id,
        image_data,
        current_user.id,
    )

    return APIResponse.success(message="Image updated successfully", data=updated_image)


@router.delete("/{image_id}/", response_model=APIResponse[None])
async def delete_image(
    image_id: UUID,
    current_user: CurrentUser,
    image_service: ImageServiceDep,
) -> APIResponse[None]:
    await image_service.delete_image(
        image_id,
        current_user.id,
    )

    return APIResponse.success(message="Image deleted successfully")
