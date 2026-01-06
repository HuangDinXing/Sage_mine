from typing import TYPE_CHECKING, TypeVar
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import Select, select
from sqlalchemy import delete as sqlalchemy_delete
from sqlalchemy import update as sqlalchemy_update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.db import Author as DBAuthor
from models.db import Keyword as DBKeyword
from models.db import Reference as DBReference
from models.db import Thesis as DBThesis
from models.db import ThesisFormat as DBThesisFormat
from models.thesis import (
    ThesisCreateData,
    ThesisFormatUpdateData,
    ThesisUpdateData,
)
from models.thesis.format import ThesisFormat

if TYPE_CHECKING:
    from sqlalchemy.engine import CursorResult

DBModelType = TypeVar("DBModelType")
PydanticModelType = TypeVar("PydanticModelType", bound=BaseModel)


class ThesisRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    def _build_thesis_query(self) -> Select[tuple[DBThesis]]:
        """Build a select query with all required relationships eagerly loaded."""
        return select(DBThesis).options(
            selectinload(DBThesis.authors),
            selectinload(DBThesis.keywords),
            selectinload(DBThesis.references),
            selectinload(DBThesis.format_settings),
            selectinload(DBThesis.conversations),
            selectinload(DBThesis.analysis_task),
        )

    def _add_related_items(
        self,
        db_model_class: type[DBModelType],
        items_data: list[PydanticModelType],
        thesis_id: UUID,
    ) -> list[DBModelType]:
        """Generic method to create related items for a thesis.

        Args:
            db_model_class: The SQLAlchemy model class (e.g., DBAuthor, DBKeyword)
            items_data: List of Pydantic models containing the data
            thesis_id: The thesis ID to associate with

        Returns:
            List of created DB model instances
        """
        items = [
            db_model_class(thesis_id=thesis_id, **item.model_dump())  # type: ignore[call-arg]
            for item in items_data
        ]
        self.session.add_all(items)
        return items

    async def _replace_related_items(
        self,
        db_model_class: type[DBModelType],
        items_data: list[PydanticModelType],
        thesis_id: UUID,
    ) -> None:
        """Generic method to replace related items for a thesis.

        Args:
            db_model_class: The SQLAlchemy model class (e.g., DBAuthor, DBKeyword)
            items_data: List of Pydantic models containing the new data
            thesis_id: The thesis ID to associate with
        """
        # Delete existing items
        await self.session.execute(
            sqlalchemy_delete(db_model_class).where(
                db_model_class.thesis_id == thesis_id,  # type: ignore[attr-defined]
            ),
        )

        # Add new items
        self._add_related_items(db_model_class, items_data, thesis_id)

    async def create(self, data: ThesisCreateData) -> DBThesis:
        new_thesis = DBThesis(
            title=data.title,
            content=data.content,
            user_id=data.user_id,
        )
        self.session.add(new_thesis)
        await self.session.flush()

        self._add_related_items(DBAuthor, data.authors, new_thesis.id)
        self._add_related_items(DBKeyword, data.keywords, new_thesis.id)
        self._add_related_items(DBReference, data.references, new_thesis.id)

        format_settings = DBThesisFormat(
            thesis_id=new_thesis.id,
            **ThesisFormat().model_dump(),
        )
        self.session.add(format_settings)

        await self.session.flush()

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
            self._build_thesis_query().order_by(DBThesis.created_at.desc()),
        )
        return list(result.scalars().all())

    async def get_by_id(self, thesis_id: UUID) -> DBThesis | None:
        result = await self.session.execute(
            self._build_thesis_query().where(DBThesis.id == thesis_id),
        )
        return result.scalar_one_or_none()

    async def get_by_user_id(self, user_id: UUID) -> list[DBThesis]:
        result = await self.session.execute(
            self._build_thesis_query()
            .where(DBThesis.user_id == user_id)
            .order_by(DBThesis.created_at.desc()),
        )
        return list(result.scalars().all())

    async def get_by_id_and_user(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> DBThesis | None:
        result = await self.session.execute(
            self._build_thesis_query().where(
                DBThesis.id == thesis_id,
                DBThesis.user_id == user_id,
            ),
        )
        return result.scalar_one_or_none()

    async def update(self, data: ThesisUpdateData) -> DBThesis | None:
        update_data = data.model_dump(
            exclude={"thesis_id", "authors", "keywords", "references"},
            exclude_none=True,
        )

        stmt = (
            sqlalchemy_update(DBThesis)
            .where(DBThesis.id == data.thesis_id)
            .values(**update_data)
            .returning(DBThesis)
        )
        result = await self.session.execute(stmt)
        thesis = result.scalar_one_or_none()
        if not thesis:
            await self.session.rollback()
            return None

        if data.authors is not None:
            await self._replace_related_items(DBAuthor, data.authors, data.thesis_id)

        if data.keywords is not None:
            await self._replace_related_items(DBKeyword, data.keywords, data.thesis_id)

        if data.references is not None:
            await self._replace_related_items(
                DBReference,
                data.references,
                data.thesis_id,
            )

        await self.session.flush()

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

    async def delete(self, thesis_id: UUID) -> bool:
        stmt = sqlalchemy_delete(DBThesis).where(DBThesis.id == thesis_id)
        result: CursorResult[tuple[()]] = await self.session.execute(stmt)  # type: ignore[assignment]
        return bool(result.rowcount and result.rowcount > 0)

    async def update_format_settings(
        self,
        data: ThesisFormatUpdateData,
    ) -> DBThesisFormat | None:
        result = await self.session.execute(
            select(DBThesisFormat).where(DBThesisFormat.thesis_id == data.thesis_id),
        )
        existing_format = result.scalar_one_or_none()

        format_values = data.model_dump(exclude={"thesis_id"})

        if existing_format:
            stmt = (
                sqlalchemy_update(DBThesisFormat)
                .where(DBThesisFormat.thesis_id == data.thesis_id)
                .values(**format_values)
                .returning(DBThesisFormat)
            )
            result = await self.session.execute(stmt)
            updated_format = result.scalar_one_or_none()
        else:
            new_format = DBThesisFormat(thesis_id=data.thesis_id, **format_values)
            self.session.add(new_format)
            await self.session.flush()
            updated_format = new_format

        return updated_format
