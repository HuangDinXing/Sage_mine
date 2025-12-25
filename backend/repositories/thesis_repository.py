from typing import Any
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
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(
        self,
        title: str,
        user_id: UUID,
        content: str | None = None,
        authors_data: list[dict[str, Any]] | None = None,
        keywords_data: list[dict[str, Any]] | None = None,
        references_data: list[dict[str, Any]] | None = None,
        format_settings_data: dict[str, Any] | None = None,
    ) -> DBThesis:
        new_thesis = DBThesis(title=title, content=content, user_id=user_id)
        self.session.add(new_thesis)
        await self.session.flush()

        if authors_data:
            for author_data in authors_data:
                author = DBAuthor(
                    name=author_data["name"],
                    email=author_data.get("email"),
                    thesis_id=new_thesis.id,
                )
                self.session.add(author)

        if keywords_data:
            for keyword_data in keywords_data:
                keyword = DBKeyword(
                    name=keyword_data["name"],
                    thesis_id=new_thesis.id,
                )
                self.session.add(keyword)

        if references_data:
            for reference_data in references_data:
                reference = DBReference(thesis_id=new_thesis.id, **reference_data)
                self.session.add(reference)

        if format_settings_data:
            format_settings = DBThesisFormat(
                thesis_id=new_thesis.id,
                **format_settings_data,
            )
        else:
            format_settings = DBThesisFormat(
                thesis_id=new_thesis.id,
                template_name="thesis",
                csl_style="ieee",
                figure_caption_prefix="Figure",
                table_caption_prefix="Table",
                equation_prefix="Equation",
            )
        self.session.add(format_settings)

        # Flush to database to get IDs
        await self.session.flush()

        # Refresh to load relationships
        await self.session.refresh(
            new_thesis,
            attribute_names=[
                "authors",
                "keywords",
                "references",
                "format_settings",
                "analysis_task",
            ],
        )

        return new_thesis

    async def get_all(self) -> list[DBThesis]:
        result = await self.session.execute(
            select(DBThesis)
            .options(
                selectinload(DBThesis.authors),
                selectinload(DBThesis.keywords),
                selectinload(DBThesis.references),
                selectinload(DBThesis.format_settings),
                selectinload(DBThesis.conversations),
                selectinload(DBThesis.analysis_task),
            )
            .order_by(DBThesis.created_at.desc()),
        )
        return list(result.scalars().all())

    async def get_by_id(self, thesis_id: UUID) -> DBThesis | None:
        result = await self.session.execute(
            select(DBThesis)
            .options(
                selectinload(DBThesis.authors),
                selectinload(DBThesis.keywords),
                selectinload(DBThesis.references),
                selectinload(DBThesis.format_settings),
                selectinload(DBThesis.conversations),
                selectinload(DBThesis.analysis_task),
            )
            .filter(DBThesis.id == thesis_id),
        )
        return result.scalars().first()

    async def get_by_user_id(self, user_id: UUID) -> list[DBThesis]:
        result = await self.session.execute(
            select(DBThesis)
            .options(
                selectinload(DBThesis.authors),
                selectinload(DBThesis.keywords),
                selectinload(DBThesis.references),
                selectinload(DBThesis.format_settings),
                selectinload(DBThesis.conversations),
                selectinload(DBThesis.analysis_task),
            )
            .filter(DBThesis.user_id == user_id)
            .order_by(DBThesis.created_at.desc()),
        )
        return list(result.scalars().all())

    async def get_by_id_and_user(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> DBThesis | None:
        result = await self.session.execute(
            select(DBThesis)
            .options(
                selectinload(DBThesis.authors),
                selectinload(DBThesis.keywords),
                selectinload(DBThesis.references),
                selectinload(DBThesis.format_settings),
                selectinload(DBThesis.conversations),
                selectinload(DBThesis.analysis_task),
            )
            .filter(DBThesis.id == thesis_id, DBThesis.user_id == user_id),
        )
        return result.scalars().first()

    async def update(
        self,
        thesis_id: UUID,
        title: str | None = None,
        content: str | None = None,
        pdf_path: str | None = None,
        authors_data: list[dict[str, Any]] | None = None,
        keywords_data: list[dict[str, Any]] | None = None,
        references_data: list[dict[str, Any]] | None = None,
    ) -> DBThesis | None:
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
            result = await self.session.execute(stmt)
            thesis = result.scalars().first()
            if not thesis:
                await self.session.rollback()
                return None
        else:
            result = await self.session.execute(
                select(DBThesis).where(DBThesis.id == thesis_id),
            )
            thesis = result.scalars().first()
            if not thesis:
                return None

        if authors_data is not None:
            await self._replace_authors(self.session, thesis_id, authors_data)

        if keywords_data is not None:
            await self._replace_keywords(self.session, thesis_id, keywords_data)

        if references_data is not None:
            await self._replace_references(self.session, thesis_id, references_data)

        # Flush changes to database
        await self.session.flush()

        # Refresh to load updated relationships
        await self.session.refresh(
            thesis,
            attribute_names=[
                "authors",
                "keywords",
                "references",
                "format_settings",
                "conversations",
                "analysis_task",
            ],
        )

        return thesis

    async def _replace_authors(
        self,
        db_session: AsyncSession,
        thesis_id: UUID,
        authors_data: list[dict[str, Any]],
    ) -> None:
        await db_session.execute(
            sqlalchemy_delete(DBAuthor).where(DBAuthor.thesis_id == thesis_id),
        )

        for author_data in authors_data:
            author = DBAuthor(
                name=author_data["name"],
                email=author_data.get("email"),
                thesis_id=thesis_id,
            )
            db_session.add(author)

    async def _replace_keywords(
        self,
        db_session: AsyncSession,
        thesis_id: UUID,
        keywords_data: list[dict[str, Any]],
    ) -> None:
        await db_session.execute(
            sqlalchemy_delete(DBKeyword).where(DBKeyword.thesis_id == thesis_id),
        )

        for keyword_data in keywords_data:
            keyword = DBKeyword(name=keyword_data["name"], thesis_id=thesis_id)
            db_session.add(keyword)

    async def _replace_references(
        self,
        db_session: AsyncSession,
        thesis_id: UUID,
        references_data: list[dict[str, Any]],
    ) -> None:
        await db_session.execute(
            sqlalchemy_delete(DBReference).where(DBReference.thesis_id == thesis_id),
        )

        for reference_data in references_data:
            reference = DBReference(thesis_id=thesis_id, **reference_data)
            db_session.add(reference)

    async def delete(self, thesis_id: UUID) -> bool:
        stmt = sqlalchemy_delete(DBThesis).where(DBThesis.id == thesis_id)
        result = await self.session.execute(stmt)
        return result.rowcount > 0

    async def update_format_settings(
        self,
        thesis_id: UUID,
        format_data: dict[str, Any],
    ) -> DBThesisFormat | None:
        result = await self.session.execute(
            select(DBThesisFormat).filter(DBThesisFormat.thesis_id == thesis_id),
        )
        existing_format = result.scalars().first()

        if existing_format:
            stmt = (
                sqlalchemy_update(DBThesisFormat)
                .where(DBThesisFormat.thesis_id == thesis_id)
                .values(**format_data)
                .returning(DBThesisFormat)
            )
            result = await self.session.execute(stmt)
            updated_format = result.scalars().first()
        else:
            new_format = DBThesisFormat(thesis_id=thesis_id, **format_data)
            self.session.add(new_format)
            await self.session.flush()
            updated_format = new_format

        return updated_format
