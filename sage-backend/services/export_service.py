import asyncio
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from models import ThesisResponse
from models.thesis import ThesisUpdateData
from models.user import AffiliationResponse
from services.thesis_service import ThesisService
from utils.exporter.base import ExportError
from utils.exporter.factory import ExporterFactory
from utils.exporter.render import RendererFactory
from utils.file_util import FileUtil
from utils.logging_config import get_logger

logger = get_logger(__name__)


class ExportService:
    def __init__(
        self,
        thesis_service: ThesisService,
    ) -> None:
        self._thesis_service = thesis_service

    async def export_pdf(
        self,
        session: AsyncSession,
        thesis_id: UUID,
        user_id: UUID,
        affiliation: AffiliationResponse,
    ) -> ThesisResponse:
        logger.info(
            "pdf_export_started",
            thesis_id=str(thesis_id),
            user_id=str(user_id),
        )

        try:
            thesis = await self._thesis_service.get_user_thesis_by_id(
                session,
                thesis_id,
                user_id,
            )

            old_pdf_path = thesis.absolute_pdf_path

            pdf_path = await self._do_export(thesis, "pdf", affiliation=affiliation)

            try:
                update_data = ThesisUpdateData.model_validate({
                    **thesis.model_dump(),
                    "thesis_id": thesis.id,
                    "pdf_path": FileUtil.absolute_to_url(pdf_path),
                })

                updated_thesis = await self._thesis_service.update_thesis(
                    session,
                    update_data,
                )
            except Exception:
                self._cleanup_file(pdf_path)
                raise

            if old_pdf_path:
                self._cleanup_file(old_pdf_path)

            logger.info("pdf_export_completed", thesis_id=str(thesis_id))
        except HTTPException:
            raise
        except ExportError as e:
            logger.exception("pdf_export_failed", thesis_id=str(thesis_id))
            raise HTTPException(
                status_code=422,
                detail=str(e),
            ) from e
        else:
            return updated_thesis

    async def export_docx(
        self,
        session: AsyncSession,
        thesis_id: UUID,
        user_id: UUID,
        affiliation: AffiliationResponse,
    ) -> tuple[str, ThesisResponse]:
        logger.info(
            "docx_export_started",
            thesis_id=str(thesis_id),
            user_id=str(user_id),
        )

        try:
            thesis = await self._thesis_service.get_user_thesis_by_id(
                session,
                thesis_id,
                user_id,
            )

            path = await self._do_export(thesis, "docx", affiliation=affiliation)

            logger.info("docx_export_completed", thesis_id=str(thesis_id))
        except HTTPException:
            raise
        except ExportError as e:
            logger.exception("docx_export_failed", thesis_id=str(thesis_id))
            raise HTTPException(
                status_code=422,
                detail=str(e),
            ) from e
        else:
            return path, thesis

    async def _do_export(
        self,
        thesis: ThesisResponse,
        format_type: Literal["pdf", "docx"],
        affiliation: AffiliationResponse,
    ) -> str:
        renderer = RendererFactory.get_renderer(
            thesis.thesis_settings.template_name,
        )

        rendered_document = renderer.render(thesis, affiliation=affiliation)

        exporter = ExporterFactory.get_exporter(format_type)

        return await asyncio.to_thread(
            exporter.export,
            rendered_document,
            thesis,
        )

    def _cleanup_file(self, file_path: str) -> None:
        try:
            FileUtil.delete_file(file_path)

            logger.info("file_cleaned", path=file_path)
        except Exception as e:
            logger.warning("file_cleanup_failed", path=file_path, error=str(e))
