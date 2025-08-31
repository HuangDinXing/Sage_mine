import logging
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from models import Thesis as PydanticThesis
from repositories.thesis_repository import ThesisRepository
from services.base_service import BaseService
from services.pdf_converter import PdfConverter
from services.thesis_service import ThesisService


class ThesisPdfService(BaseService):
    """Service for generating thesis PDF files.

    This service handles the complete workflow of PDF generation for thesis documents,
    including validation, file cleanup, PDF conversion, and database updates.
    """

    def __init__(self, thesis_service: ThesisService, pdf_converter: PdfConverter):
        """Initialize the ThesisPdfService.

        Args:
            thesis_service: Service for thesis-related operations.
            pdf_converter: Service for PDF conversion operations.
        """
        super().__init__()
        self.thesis_service = thesis_service
        self.pdf_converter = pdf_converter
        self.logger = logging.getLogger(__name__)

    async def generate_pdf(
        self,
        thesis_id: UUID,
        user_id: UUID,
        db_session: AsyncSession,
        debug: bool = True,
    ) -> PydanticThesis:
        """Generate PDF file for a thesis.

        This method orchestrates the complete PDF generation workflow including
        validation, cleanup, conversion, and database updates.

        Args:
            thesis_id: The unique identifier of the thesis.
            user_id: The unique identifier of the user.
            db_session: The database session for operations.
            debug: Whether to enable debug mode for PDF conversion.

        Returns:
            The updated thesis object with the new PDF path.

        Raises:
            HTTPException: When thesis is not found, user has no access,
                          or PDF generation fails.
        """
        self.logger.info(
            f"Starting PDF generation for thesis {thesis_id} by user {user_id}",
        )

        try:
            thesis = await self._validate_thesis_access(thesis_id, user_id, db_session)
            self.logger.debug(f"Thesis validation successful for {thesis_id}")

            self._validate_thesis_content(thesis)
            self.logger.debug(f"Thesis content validation successful for {thesis_id}")

            await self._cleanup_old_pdf(thesis)

            pdf_path = await self._generate_new_pdf(thesis, debug)
            self.logger.info(f"PDF file generated successfully at {pdf_path}")

            updated_thesis = await self._update_pdf_path(
                thesis_id, pdf_path, db_session,
            )
            self.logger.info(f"PDF generation completed for thesis {thesis_id}")

            return updated_thesis
        except HTTPException:
            self.logger.exception(f"PDF generation failed for thesis {thesis_id}")
            raise
        except Exception as e:
            self.logger.exception(
                f"Unexpected error during PDF generation for thesis {thesis_id}: {e!s}",
            )
            raise HTTPException(status_code=500, detail="Failed to generate PDF file")

    async def _validate_thesis_access(
        self, thesis_id: UUID, user_id: UUID, db_session: AsyncSession,
    ) -> PydanticThesis:
        """Validate thesis access permissions and existence.

        Args:
            thesis_id: The unique identifier of the thesis.
            user_id: The unique identifier of the user.
            db_session: The database session for operations.

        Returns:
            The thesis object if validation passes.

        Raises:
            HTTPException: If thesis is not found or user has no access.
        """
        self.logger.debug(f"Validating access for thesis {thesis_id} by user {user_id}")

        thesis = await self.thesis_service.get_user_thesis_by_id(
            thesis_id, user_id, db_session,
        )
        if thesis is None:
            self.logger.warning(f"Thesis {thesis_id} not found for user {user_id}")
            raise HTTPException(status_code=404, detail="Thesis not found")

        self.logger.debug(f"Access validation successful for thesis {thesis_id}")
        return thesis

    def _validate_thesis_content(self, thesis: PydanticThesis) -> None:
        """Validate that thesis has content for PDF generation.

        Args:
            thesis: The thesis object to validate.

        Raises:
            HTTPException: If thesis content is empty or None.
        """
        self.logger.debug(f"Validating content for thesis {thesis.id}")

        if not thesis.content:
            self.logger.warning(f"Thesis {thesis.id} has empty content")
            raise HTTPException(
                status_code=400,
                detail="Thesis content is empty, cannot generate PDF file",
            )

        self.logger.debug(f"Content validation successful for thesis {thesis.id}")

    async def _cleanup_old_pdf(self, thesis: PydanticThesis) -> None:
        """Clean up old PDF file if it exists.

        Args:
            thesis: The thesis object containing the PDF path to clean up.
        """
        if thesis.pdf_path:
            self.logger.info(f"Cleaning up old PDF file: {thesis.pdf_path}")
            try:
                success = self.pdf_converter.delete_pdf_file(thesis.pdf_path)
                if success:
                    self.logger.info(
                        f"Successfully deleted old PDF file: {thesis.pdf_path}",
                    )
                else:
                    self.logger.warning(
                        f"Old PDF file not found or already deleted: {thesis.pdf_path}",
                    )
            except Exception as e:
                self.logger.warning(
                    f"Failed to delete old PDF file {thesis.pdf_path}: {e}",
                )
        else:
            self.logger.debug(
                f"No existing PDF file to clean up for thesis {thesis.id}",
            )

    async def _generate_new_pdf(self, thesis: PydanticThesis, debug: bool) -> str:
        """Generate a new PDF file and return the relative path.

        Args:
            thesis: The thesis object to convert to PDF.
            debug: Whether to enable debug mode for conversion.

        Returns:
            The relative path of the generated PDF file.
        """
        self.logger.info(f"Starting PDF conversion for thesis {thesis.id}")

        relative_pdf_path = self.pdf_converter.generate_relative_pdf_path(thesis)
        absolute_pdf_path = self.pdf_converter.get_absolute_path(relative_pdf_path)

        self.logger.debug(f"PDF will be generated at: {absolute_pdf_path}")

        self.pdf_converter.convert_to_pdf(
            thesis, output_path=absolute_pdf_path, debug=debug, lenient_mode=True,
        )

        self.logger.info(f"PDF conversion completed for thesis {thesis.id}")
        return relative_pdf_path

    async def _update_pdf_path(
        self, thesis_id: UUID, pdf_path: str, db_session: AsyncSession,
    ) -> PydanticThesis:
        """Update the PDF path in the database.

        Args:
            thesis_id: The unique identifier of the thesis.
            pdf_path: The relative path of the generated PDF file.
            db_session: The database session for operations.

        Returns:
            The updated thesis object.

        Raises:
            HTTPException: If the database update fails.
        """
        self.logger.info(f"Updating PDF path in database for thesis {thesis_id}")

        repo = ThesisRepository(db_session)
        updated_thesis = await repo.update(thesis_id, pdf_path=pdf_path)

        if not updated_thesis:
            self.logger.error(f"Failed to update PDF path for thesis {thesis_id}")
            raise HTTPException(status_code=500, detail="Failed to update PDF path")

        self.logger.info(
            f"Successfully updated PDF path for thesis {thesis_id}: {pdf_path}",
        )
        return PydanticThesis.from_orm(updated_thesis)
