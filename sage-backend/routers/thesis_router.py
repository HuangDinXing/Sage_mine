import shutil
import tempfile
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile, status

from dependencies.auth import CurrentUser
from dependencies.services import ThesisServiceDep, UploadServiceDep
from schemas.base import APIResponse
from schemas.thesis import (
    ThesisCreateRequest,
    ThesisMetadataResponse,
    ThesisMetadataUpdateRequest,
    ThesisResponse,
    ThesisSettingsResponse,
    ThesisSettingsUpdateRequest,
    ThesisUpdateRequest,
)
from services.upload_service import MAX_FILE_SIZE_BYTES, VALID_EXTENSIONS

router = APIRouter(prefix="/theses", tags=["thesis"])

_UPLOAD_CHUNK_BYTES = 1024 * 1024


async def _write_upload_to_disk(file: UploadFile, file_path: Path) -> None:
    """Stream the upload in chunks so an oversized body is rejected
    mid-transfer instead of landing on disk in full first."""
    size = 0
    with file_path.open("wb") as buffer:
        while chunk := await file.read(_UPLOAD_CHUNK_BYTES):
            size += len(chunk)
            if size > MAX_FILE_SIZE_BYTES:
                raise HTTPException(
                    status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                    detail=(
                        "File size exceeds the maximum limit of "
                        f"{MAX_FILE_SIZE_BYTES // (1024 * 1024)} MB"
                    ),
                )
            buffer.write(chunk)

    if size == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File content is empty",
        )


@router.post(
    "/",
    response_model=APIResponse[ThesisResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_thesis(
    thesis_data: ThesisCreateRequest,
    current_user: CurrentUser,
    thesis_service: ThesisServiceDep,
) -> APIResponse[ThesisResponse]:
    thesis = await thesis_service.create_thesis(
        thesis_data=thesis_data,
        user_id=current_user.id,
    )

    return APIResponse.success(message="Thesis created successfully", data=thesis)


@router.get("/", response_model=APIResponse[list[ThesisResponse]])
async def get_theses(
    current_user: CurrentUser,
    thesis_service: ThesisServiceDep,
) -> APIResponse[list[ThesisResponse]]:
    theses = await thesis_service.get_user_theses(current_user.id)

    return APIResponse.success(message="Theses retrieved successfully", data=theses)


@router.get("/{thesis_id}/", response_model=APIResponse[ThesisResponse])
async def get_thesis(
    thesis_id: UUID,
    current_user: CurrentUser,
    thesis_service: ThesisServiceDep,
) -> APIResponse[ThesisResponse]:
    thesis = await thesis_service.get_user_thesis_by_id(
        thesis_id=thesis_id,
        user_id=current_user.id,
    )

    return APIResponse.success(message="Thesis retrieved successfully", data=thesis)


@router.put("/{thesis_id}/", response_model=APIResponse[ThesisResponse])
async def update_thesis(
    thesis_id: UUID,
    thesis_data: ThesisUpdateRequest,
    current_user: CurrentUser,
    thesis_service: ThesisServiceDep,
) -> APIResponse[ThesisResponse]:
    updated_thesis = await thesis_service.update_user_thesis(
        thesis_id=thesis_id,
        thesis_data=thesis_data,
        user_id=current_user.id,
    )

    return APIResponse.success(
        message="Thesis updated successfully",
        data=updated_thesis,
    )


@router.put(
    "/{thesis_id}/settings/",
    response_model=APIResponse[ThesisSettingsResponse],
)
async def update_thesis_settings(
    thesis_id: UUID,
    settings_data: ThesisSettingsUpdateRequest,
    current_user: CurrentUser,
    thesis_service: ThesisServiceDep,
) -> APIResponse[ThesisSettingsResponse]:
    updated = await thesis_service.update_user_thesis_settings(
        thesis_id=thesis_id,
        settings_data=settings_data,
        user_id=current_user.id,
    )

    return APIResponse.success(
        message="Thesis settings updated successfully",
        data=updated,
    )


@router.put(
    "/{thesis_id}/metadata/",
    response_model=APIResponse[ThesisMetadataResponse],
)
async def update_thesis_metadata(
    thesis_id: UUID,
    metadata_data: ThesisMetadataUpdateRequest,
    current_user: CurrentUser,
    thesis_service: ThesisServiceDep,
) -> APIResponse[ThesisMetadataResponse]:
    updated = await thesis_service.update_user_thesis_metadata(
        thesis_id=thesis_id,
        metadata_data=metadata_data,
        user_id=current_user.id,
    )

    return APIResponse.success(
        message="Thesis metadata updated successfully",
        data=updated,
    )


@router.delete("/{thesis_id}/", response_model=APIResponse[None])
async def delete_thesis(
    thesis_id: UUID,
    current_user: CurrentUser,
    thesis_service: ThesisServiceDep,
) -> APIResponse[None]:
    await thesis_service.delete_user_thesis(
        thesis_id=thesis_id,
        user_id=current_user.id,
    )

    return APIResponse.success(message="Thesis deleted successfully")


@router.post(
    "/upload/",
    response_model=APIResponse[ThesisResponse],
    status_code=status.HTTP_201_CREATED,
)
async def upload_thesis_file(
    file: UploadFile,
    current_user: CurrentUser,
    background_tasks: BackgroundTasks,
    upload_service: UploadServiceDep,
) -> APIResponse[None]:
    # Validate what we can before returning 201: the conversion itself runs in a
    # background task, where an error can only be logged, never reported back.
    if not file.filename:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File name must not be empty",
        )

    suffix = Path(file.filename).suffix.lower()
    if suffix not in VALID_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension: {suffix!r}",
        )

    sys_temp = Path(tempfile.gettempdir())
    upload_dir = sys_temp / str(uuid4())
    upload_dir.mkdir()
    file_path = upload_dir / file.filename
    try:
        await _write_upload_to_disk(file, file_path)
    except Exception:
        shutil.rmtree(upload_dir, ignore_errors=True)
        raise

    background_tasks.add_task(
        upload_service.upload,
        file_path,
        current_user.id,
    )

    return APIResponse.success(
        message="Thesis file uploaded successfully, content extraction is being processed in the background",
    )
