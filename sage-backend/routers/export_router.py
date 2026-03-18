from collections.abc import Generator
from pathlib import Path
from urllib.parse import quote
from uuid import UUID

from dependency_injector.wiring import inject
from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from dependencies.auth import CurrentUser
from dependencies.database import DbSession
from dependencies.services import ExportServiceDepend
from models.base import APIResponse
from models.thesis import ThesisResponse

router = APIRouter(prefix="/theses", tags=["thesis-export"])


def _iter_file_and_delete(path: str) -> Generator[bytes]:
    try:
        with Path(path).open("rb") as f:
            yield from f
    finally:
        Path(path).unlink(missing_ok=True)


@router.post("/{thesis_id}/generate-pdf/", response_model=APIResponse[ThesisResponse])
@inject
async def generate_pdf(
    thesis_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
    export_service: ExportServiceDepend,
) -> APIResponse[ThesisResponse]:
    updated_thesis = await export_service.export_pdf(
        session=session,
        thesis_id=thesis_id,
        user_id=current_user.id,
    )

    return APIResponse.success(
        message="PDF generated successfully",
        data=updated_thesis,
    )


@router.get("/{thesis_id}/download-docx/")
@inject
async def download_docx(
    thesis_id: UUID,
    current_user: CurrentUser,
    session: DbSession,
    export_service: ExportServiceDepend,
) -> StreamingResponse:
    path, thesis = await export_service.export_docx(
        session=session,
        thesis_id=thesis_id,
        user_id=current_user.id,
    )

    filename = f"{thesis.title or thesis_id}.docx"
    encoded_filename = quote(filename)

    return StreamingResponse(
        _iter_file_and_delete(path),
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}",
        },
    )
