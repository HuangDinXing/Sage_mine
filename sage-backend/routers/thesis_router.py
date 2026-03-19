import shutil
import tempfile
from pathlib import Path
from uuid import UUID, uuid4

from dependency_injector.wiring import inject
from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile, status

from dependencies.auth import CurrentUser
from dependencies.database import DbSession
from dependencies.services import ThesisServiceDepend, UploadServiceDepend
from models.base import APIResponse
from models.thesis import (
    ThesisCreateRequest,
    ThesisMetadataResponse,
    ThesisMetadataUpdateRequest,
    ThesisResponse,
    ThesisSettingsResponse,
    ThesisSettingsUpdateRequest,
    ThesisUpdateRequest,
)

router = APIRouter(prefix="/theses", tags=["thesis"])


@router.post("/", response_model=APIResponse[ThesisResponse], status_code=status.HTTP_201_CREATED)
@inject
async def create_thesis(
    thesis_data: ThesisCreateRequest,
    current_user: CurrentUser,
    session: DbSession,
    thesis_service: ThesisServiceDepend,
) -> APIResponse[ThesisResponse]:
    thesis = await thesis_service.create_thesis(
        session=session,
        thesis_data=thesis_data,
        user_id=current_user.id,
    )

    return APIResponse.success(message="Thesis created successfully", data=thesis)


@router.get("/", response_model=APIResponse[list[ThesisResponse]])
@inject
async def get_theses(
    current_user: CurrentUser,
    session: DbSession,
    thesis_service: ThesisServiceDepend,
) -> APIResponse[list[ThesisResponse]]:
    theses = await thesis_service.get_user_theses(session, current_user.id)

    return APIResponse.success(message="Theses retrieved successfully", data=theses)


@router.get("/{thesis_id}/", response_model=APIResponse[ThesisResponse])
@inject
async def get_thesis(
    thesis_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
    thesis_service: ThesisServiceDepend,
) -> APIResponse[ThesisResponse]:
    thesis = await thesis_service.get_user_thesis_by_id(
        session=session,
        thesis_id=thesis_id,
        user_id=current_user.id,
    )

    return APIResponse.success(message="Thesis retrieved successfully", data=thesis)


@router.put("/{thesis_id}/", response_model=APIResponse[ThesisResponse])
@inject
async def update_thesis(
    thesis_id: UUID,
    thesis_data: ThesisUpdateRequest,
    current_user: CurrentUser,
    session: DbSession,
    thesis_service: ThesisServiceDepend,
) -> APIResponse[ThesisResponse]:
    updated_thesis = await thesis_service.update_user_thesis(
        session=session,
        thesis_id=thesis_id,
        thesis_data=thesis_data,
        user_id=current_user.id,
    )

    return APIResponse.success(
        message="Thesis updated successfully", data=updated_thesis,
    )


@router.put(
    "/{thesis_id}/settings/",
    response_model=APIResponse[ThesisSettingsResponse],
)
@inject
async def update_thesis_settings(
    thesis_id: UUID,
    settings_data: ThesisSettingsUpdateRequest,
    current_user: CurrentUser,
    session: DbSession,
    thesis_service: ThesisServiceDepend,
) -> APIResponse[ThesisSettingsResponse]:
    updated = await thesis_service.update_user_thesis_settings(
        session=session,
        thesis_id=thesis_id,
        settings_data=settings_data,
        user_id=current_user.id,
    )

    return APIResponse.success(
        message="Thesis settings updated successfully", data=updated,
    )


@router.put(
    "/{thesis_id}/metadata/",
    response_model=APIResponse[ThesisMetadataResponse],
)
@inject
async def update_thesis_metadata(
    thesis_id: UUID,
    metadata_data: ThesisMetadataUpdateRequest,
    current_user: CurrentUser,
    session: DbSession,
    thesis_service: ThesisServiceDepend,
) -> APIResponse[ThesisMetadataResponse]:
    updated = await thesis_service.update_user_thesis_metadata(
        session=session,
        thesis_id=thesis_id,
        metadata_data=metadata_data,
        user_id=current_user.id,
    )

    return APIResponse.success(
        message="Thesis metadata updated successfully", data=updated,
    )


@router.delete("/{thesis_id}/", response_model=APIResponse[None])
@inject
async def delete_thesis(
    thesis_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
    thesis_service: ThesisServiceDepend,
) -> APIResponse[None]:
    await thesis_service.delete_user_thesis(
        session=session,
        thesis_id=thesis_id,
        user_id=current_user.id,
    )

    return APIResponse.success(message="Thesis deleted successfully")


@router.post("/upload/", response_model=APIResponse[ThesisResponse], status_code=status.HTTP_201_CREATED)
@inject
async def upload_thesis_file(
    file: UploadFile,
    current_user: CurrentUser,
    background_tasks: BackgroundTasks,
    upload_service: UploadServiceDepend,
) -> APIResponse[None]:
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="File name must not be empty")

    sys_temp = Path(tempfile.gettempdir())
    upload_dir = sys_temp / str(uuid4())
    upload_dir.mkdir()
    file_path = upload_dir / file.filename
    with file_path.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    background_tasks.add_task(
        upload_service.upload,
        file_path,
        current_user.id,
    )

    return APIResponse.success(
        message="Thesis file uploaded successfully, content extraction is being processed in the background",
    )
