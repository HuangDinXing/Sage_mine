from typing import TYPE_CHECKING, ClassVar, TypeVar
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy import Select, exists, select
from sqlalchemy import delete as sqlalchemy_delete
from sqlalchemy import update as sqlalchemy_update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models.db import Author as DBAuthor
from models.db import Keyword as DBKeyword
from models.db import Reference as DBReference
from models.db import Thesis as DBThesis
from models.db import ThesisMetadata as DBThesisMetadata
from models.db import ThesisSettings as DBThesisSettings
from models.thesis import (
    ThesisCreateData,
    ThesisMetadataUpdateData,
    ThesisSettingsUpdateData,
    ThesisUpdateData,
)
from models.thesis.settings import ThesisSettings

if TYPE_CHECKING:
    from sqlalchemy.engine import CursorResult

DBModelType = TypeVar("DBModelType")
PydanticModelType = TypeVar("PydanticModelType", bound=BaseModel)


class ThesisRepository:
    _RELATION_OPTIONS: ClassVar[dict[str, object]] = {
        "authors": lambda: selectinload(DBThesis.authors),
        "keywords": lambda: selectinload(DBThesis.keywords),
        "references": lambda: selectinload(DBThesis.references),
        "thesis_settings": lambda: selectinload(DBThesis.thesis_settings),
        "thesis_metadata": lambda: selectinload(DBThesis.thesis_metadata),
        "conversations": lambda: selectinload(DBThesis.conversations),
        "review_task": lambda: selectinload(DBThesis.review_task),
    }

    DEFAULT_RELATIONS: ClassVar[set[str]] = {
        "authors",
        "keywords",
        "references",
        "thesis_settings",
        "thesis_metadata",
        "review_task",
    }

    def __init__(self, session: AsyncSession):
        self.session = session

    def _build_thesis_query(
        self,
        load_relations: set[str] | None = None,
    ) -> Select[tuple[DBThesis]]:
        """Build a select query with relationships eagerly loaded.

        Args:
            load_relations: Set of relation names to load.
                If None, loads DEFAULT_RELATIONS.
        """
        query = select(DBThesis)
        relations = load_relations if load_relations is not None else self.DEFAULT_RELATIONS
        for name in relations:
            if name in self._RELATION_OPTIONS:
                query = query.options(self._RELATION_OPTIONS[name]())
        return query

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
            abstract=data.abstract,
            acknowledgement=data.acknowledgement,
            user_id=data.user_id,
        )
        self.session.add(new_thesis)
        await self.session.flush()

        self._add_related_items(DBAuthor, data.authors, new_thesis.id)
        self._add_related_items(DBKeyword, data.keywords, new_thesis.id)
        self._add_related_items(DBReference, data.references, new_thesis.id)

        thesis_settings = DBThesisSettings(
            thesis_id=new_thesis.id,
            **ThesisSettings().model_dump(),
        )
        self.session.add(thesis_settings)

        await self.session.flush()

        await self.session.refresh(
            new_thesis,
            attribute_names=[
                "authors",
                "keywords",
                "references",
                "thesis_settings",
                "thesis_metadata",
                "review_task",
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

    async def get_by_id_and_user_lightweight(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> DBThesis | None:
        result = await self.session.execute(
            select(DBThesis).where(
                DBThesis.id == thesis_id,
                DBThesis.user_id == user_id,
            ),
        )
        return result.scalar_one_or_none()

    async def exists_by_id_and_user(
        self,
        thesis_id: UUID,
        user_id: UUID,
    ) -> bool:
        result = await self.session.execute(
            select(
                exists().where(
                    DBThesis.id == thesis_id,
                    DBThesis.user_id == user_id,
                ),
            ),
        )
        return bool(result.scalar())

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
                "thesis_settings",
                "thesis_metadata",
                "conversations",
                "review_task",
            ],
        )

        return thesis

    async def delete(self, thesis_id: UUID) -> bool:
        stmt = sqlalchemy_delete(DBThesis).where(DBThesis.id == thesis_id)
        result: CursorResult[tuple[()]] = await self.session.execute(stmt)  # type: ignore[assignment]
        return bool(result.rowcount and result.rowcount > 0)

    async def update_thesis_settings(
        self,
        data: ThesisSettingsUpdateData,
    ) -> DBThesisSettings | None:
        result = await self.session.execute(
            select(DBThesisSettings).where(
                DBThesisSettings.thesis_id == data.thesis_id,
            ),
        )
        existing = result.scalar_one_or_none()

        values = data.model_dump(exclude={"thesis_id"})

        if existing:
            stmt = (
                sqlalchemy_update(DBThesisSettings)
                .where(DBThesisSettings.thesis_id == data.thesis_id)
                .values(**values)
                .returning(DBThesisSettings)
            )
            result = await self.session.execute(stmt)
            return result.scalar_one_or_none()

        new_settings = DBThesisSettings(thesis_id=data.thesis_id, **values)
        self.session.add(new_settings)
        await self.session.flush()
        return new_settings

    async def update_thesis_metadata(
        self,
        data: ThesisMetadataUpdateData,
    ) -> DBThesisMetadata | None:
        result = await self.session.execute(
            select(DBThesisMetadata).where(
                DBThesisMetadata.thesis_id == data.thesis_id,
            ),
        )
        existing = result.scalar_one_or_none()

        values = data.model_dump(exclude={"thesis_id"})

        if existing:
            stmt = (
                sqlalchemy_update(DBThesisMetadata)
                .where(DBThesisMetadata.thesis_id == data.thesis_id)
                .values(**values)
                .returning(DBThesisMetadata)
            )
            result = await self.session.execute(stmt)
            return result.scalar_one_or_none()

        new_metadata = DBThesisMetadata(thesis_id=data.thesis_id, **values)
        self.session.add(new_metadata)
        await self.session.flush()
        return new_metadata
