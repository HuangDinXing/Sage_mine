from typing import List, Optional
from uuid import UUID

from sqlalchemy import delete as sqlalchemy_delete
from sqlalchemy import update as sqlalchemy_update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from models.db import Author as DBAuthor
from models.db import Keyword as DBKeyword
from models.db import Reference as DBReference
from models.db import Thesis as DBThesis
from models.db import ThesisFormat as DBThesisFormat


class ThesisRepository:
    """Handles database operations for the Thesis model."""

    def __init__(self, db_session: AsyncSession):
        self.db_session = db_session

    async def create(
        self,
        title: str,
        user_id: UUID,
        content: Optional[str] = None,
        authors_data: Optional[List[dict]] = None,
        keywords_data: Optional[List[dict]] = None,
        references_data: Optional[List[dict]] = None,
        format_settings_data: Optional[dict] = None,
    ) -> DBThesis:
        """Creates a new thesis record with related entities."""
        new_thesis = DBThesis(title=title, content=content, user_id=user_id)
        self.db_session.add(new_thesis)
        await self.db_session.flush()  # Get the thesis ID

        # Add authors
        if authors_data:
            for author_data in authors_data:
                author = DBAuthor(
                    name=author_data["name"],
                    email=author_data.get("email"),
                    thesis_id=new_thesis.id,
                )
                self.db_session.add(author)

        # Add keywords
        if keywords_data:
            for keyword_data in keywords_data:
                keyword = DBKeyword(name=keyword_data["name"], thesis_id=new_thesis.id)
                self.db_session.add(keyword)

        # Add references
        if references_data:
            for reference_data in references_data:
                reference = DBReference(thesis_id=new_thesis.id, **reference_data)
                self.db_session.add(reference)

        # Add format settings (always add, either custom or default)
        if format_settings_data:
            # Use custom format settings
            format_settings = DBThesisFormat(
                thesis_id=new_thesis.id, **format_settings_data
            )
        else:
            # Use default format settings
            format_settings = DBThesisFormat(
                thesis_id=new_thesis.id,
                template_name="thesis",
                csl_style="ieee",
                figure_caption_prefix="Figure",
                table_caption_prefix="Table",
                equation_prefix="Equation",
            )
        self.db_session.add(format_settings)

        await self.db_session.commit()

        return await self.get_by_id(new_thesis.id)

    async def get_all(self) -> List[DBThesis]:
        """Retrieves all theses with their related entities."""
        result = await self.db_session.execute(
            select(DBThesis)
            .options(
                selectinload(DBThesis.authors),
                selectinload(DBThesis.keywords),
                selectinload(DBThesis.references),
                selectinload(DBThesis.format_settings),
                selectinload(DBThesis.conversations),
            )
            .order_by(DBThesis.created_at.desc())
        )
        return result.scalars().all()

    async def get_by_id(self, thesis_id: UUID) -> Optional[DBThesis]:
        """Retrieves a single thesis by its ID with related entities."""
        result = await self.db_session.execute(
            select(DBThesis)
            .options(
                selectinload(DBThesis.authors),
                selectinload(DBThesis.keywords),
                selectinload(DBThesis.references),
                selectinload(DBThesis.format_settings),
                selectinload(DBThesis.conversations),
            )
            .filter(DBThesis.id == thesis_id)
        )
        return result.scalars().first()

    async def get_by_user_id(self, user_id: UUID) -> List[DBThesis]:
        """Retrieves all theses for a specific user with their related entities."""
        result = await self.db_session.execute(
            select(DBThesis)
            .options(
                selectinload(DBThesis.authors),
                selectinload(DBThesis.keywords),
                selectinload(DBThesis.references),
                selectinload(DBThesis.format_settings),
                selectinload(DBThesis.conversations),
            )
            .filter(DBThesis.user_id == user_id)
            .order_by(DBThesis.created_at.desc())
        )
        return result.scalars().all()

    async def get_by_id_and_user(
        self, thesis_id: UUID, user_id: UUID
    ) -> Optional[DBThesis]:
        """Retrieves a single thesis by its ID and user ID with related entities."""
        result = await self.db_session.execute(
            select(DBThesis)
            .options(
                selectinload(DBThesis.authors),
                selectinload(DBThesis.keywords),
                selectinload(DBThesis.references),
                selectinload(DBThesis.format_settings),
                selectinload(DBThesis.conversations),
            )
            .filter(DBThesis.id == thesis_id, DBThesis.user_id == user_id)
        )
        return result.scalars().first()

    async def update(
        self,
        thesis_id: UUID,
        title: Optional[str] = None,
        content: Optional[str] = None,
        pdf_path: Optional[str] = None,
        authors_data: Optional[List[dict]] = None,
        keywords_data: Optional[List[dict]] = None,
        references_data: Optional[List[dict]] = None,
    ) -> Optional[DBThesis]:
        """Updates a thesis and optionally replaces its related entities."""

        # Update the thesis itself
        update_data = {}
        if title is not None:
            update_data["title"] = title
        if content is not None:
            update_data["content"] = content
        if pdf_path is not None:
            update_data["pdf_path"] = pdf_path

        if update_data:
            stmt = (
                sqlalchemy_update(DBThesis)
                .where(DBThesis.id == thesis_id)
                .values(**update_data)
                .returning(DBThesis)
            )
            result = await self.db_session.execute(stmt)
            thesis = result.scalars().first()
            if not thesis:
                await self.db_session.rollback()
                return None
        else:
            # Get the thesis even if we're not updating the base fields
            thesis = await self.get_by_id(thesis_id)
            if not thesis:
                return None

        # Update related entities if provided
        if authors_data is not None:
            await self._replace_authors(thesis_id, authors_data)

        if keywords_data is not None:
            await self._replace_keywords(thesis_id, keywords_data)

        if references_data is not None:
            await self._replace_references(thesis_id, references_data)

        await self.db_session.commit()
        return await self.get_by_id(thesis_id)

    async def _replace_authors(self, thesis_id: UUID, authors_data: List[dict]):
        """Replace all authors for a thesis."""
        # Delete existing authors
        await self.db_session.execute(
            sqlalchemy_delete(DBAuthor).where(DBAuthor.thesis_id == thesis_id)
        )

        # Add new authors
        for author_data in authors_data:
            author = DBAuthor(
                name=author_data["name"],
                email=author_data.get("email"),
                thesis_id=thesis_id,
            )
            self.db_session.add(author)

    async def _replace_keywords(self, thesis_id: UUID, keywords_data: List[dict]):
        """Replace all keywords for a thesis."""
        # Delete existing keywords
        await self.db_session.execute(
            sqlalchemy_delete(DBKeyword).where(DBKeyword.thesis_id == thesis_id)
        )

        # Add new keywords
        for keyword_data in keywords_data:
            keyword = DBKeyword(name=keyword_data["name"], thesis_id=thesis_id)
            self.db_session.add(keyword)

    async def _replace_references(self, thesis_id: UUID, references_data: List[dict]):
        """Replace all references for a thesis."""
        # Delete existing references
        await self.db_session.execute(
            sqlalchemy_delete(DBReference).where(DBReference.thesis_id == thesis_id)
        )

        # Add new references
        for reference_data in references_data:
            reference = DBReference(thesis_id=thesis_id, **reference_data)
            self.db_session.add(reference)

    async def delete(self, thesis_id: UUID) -> bool:
        """Deletes a thesis and all its related entities (cascade delete)."""
        stmt = sqlalchemy_delete(DBThesis).where(DBThesis.id == thesis_id)
        result = await self.db_session.execute(stmt)
        await self.db_session.commit()
        return result.rowcount > 0

    async def validate_authors_uniqueness(
        self, thesis_id: UUID, authors_data: List[dict]
    ) -> List[str]:
        """Validates that authors have unique name and email within the thesis."""
        errors = []
        seen_names = set()
        seen_emails = set()

        for i, author_data in enumerate(authors_data):
            name = author_data["name"]
            email = author_data.get("email")

            if name in seen_names:
                errors.append(f"Author name '{name}' is duplicated")
            seen_names.add(name)

            if email and email in seen_emails:
                errors.append(f"Author email '{email}' is duplicated")
            if email:
                seen_emails.add(email)

        return errors

    async def validate_references_uniqueness(
        self, thesis_id: UUID, references_data: List[dict]
    ) -> List[str]:
        """Validates that references have unique cite_key within the thesis."""
        errors = []
        seen_cite_keys = set()

        for reference_data in references_data:
            cite_key = reference_data["cite_key"]

            if cite_key in seen_cite_keys:
                errors.append(f"Reference cite_key '{cite_key}' is duplicated")
            seen_cite_keys.add(cite_key)

        return errors

    async def update_format_settings(
        self, thesis_id: UUID, format_data: dict
    ) -> Optional[DBThesisFormat]:
        """Updates or creates format settings for a thesis."""
        # First check if format settings exist
        result = await self.db_session.execute(
            select(DBThesisFormat).filter(DBThesisFormat.thesis_id == thesis_id)
        )
        existing_format = result.scalars().first()

        if existing_format:
            # Update existing format settings
            stmt = (
                sqlalchemy_update(DBThesisFormat)
                .where(DBThesisFormat.thesis_id == thesis_id)
                .values(**format_data)
                .returning(DBThesisFormat)
            )
            result = await self.db_session.execute(stmt)
            updated_format = result.scalars().first()
        else:
            # Create new format settings
            new_format = DBThesisFormat(thesis_id=thesis_id, **format_data)
            self.db_session.add(new_format)
            await self.db_session.flush()
            updated_format = new_format

        await self.db_session.commit()
        return updated_format
