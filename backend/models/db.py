from datetime import datetime
from typing import Optional
from uuid import UUID, uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    email: Mapped[str] = mapped_column(String, unique=True, nullable=False, index=True)
    username: Mapped[str] = mapped_column(
        String,
        unique=True,
        nullable=False,
        index=True,
    )
    hashed_password: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Relationships for multi-tenant isolation
    theses: Mapped[list["Thesis"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email='{self.email}', username='{self.username}')>"


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(
        String,
        nullable=False,
        default="New Conversation",
    )
    thesis_id: Mapped[UUID] = mapped_column(
        ForeignKey("theses.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Relationships
    thesis: Mapped["Thesis"] = relationship(back_populates="conversations")

    def __repr__(self) -> str:
        return (
            f"<Conversation(id={self.id}, "
            f"name='{self.name}', thesis_id={self.thesis_id})>"
        )


class Thesis(Base):
    __tablename__ = "theses"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    title: Mapped[str] = mapped_column(String, nullable=False)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    pdf_path: Mapped[str | None] = mapped_column(String, nullable=True)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Relationships
    user: Mapped["User"] = relationship(back_populates="theses")
    conversations: Mapped[list["Conversation"]] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
    )
    authors: Mapped[list["Author"]] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
    )
    keywords: Mapped[list["Keyword"]] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
    )
    references: Mapped[list["Reference"]] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
    )
    images: Mapped[list["Image"]] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
    )
    format_settings: Mapped[Optional["ThesisFormat"]] = relationship(
        back_populates="thesis",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Thesis(id={self.id}, title='{self.title}', user_id={self.user_id})>"


class Author(Base):
    __tablename__ = "authors"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[str | None] = mapped_column(String, nullable=True)
    thesis_id: Mapped[UUID] = mapped_column(
        ForeignKey("theses.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Relationships
    thesis: Mapped["Thesis"] = relationship(back_populates="authors")

    def __repr__(self) -> str:
        return f"<Author(id={self.id}, name='{self.name}', email='{self.email}')>"


class Keyword(Base):
    __tablename__ = "keywords"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String, nullable=False)
    thesis_id: Mapped[UUID] = mapped_column(
        ForeignKey("theses.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Relationships
    thesis: Mapped["Thesis"] = relationship(back_populates="keywords")

    def __repr__(self) -> str:
        return f"<Keyword(id={self.id}, name='{self.name}')>"


class Reference(Base):
    __tablename__ = "references"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    thesis_id: Mapped[UUID] = mapped_column(
        ForeignKey("theses.id", ondelete="CASCADE"),
        nullable=False,
    )

    # BibTeX 格式核心欄位 (適用於論文引用)
    entry_type: Mapped[str] = mapped_column(
        String,
        nullable=False,
    )  # article, book, inproceedings, etc.
    cite_key: Mapped[str] = mapped_column(String, nullable=False)
    title: Mapped[str | None] = mapped_column(String, nullable=True)
    author: Mapped[str | None] = mapped_column(String, nullable=True)
    year: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # 期刊論文欄位
    journal: Mapped[str | None] = mapped_column(String, nullable=True)
    volume: Mapped[str | None] = mapped_column(String, nullable=True)
    number: Mapped[str | None] = mapped_column(String, nullable=True)
    pages: Mapped[str | None] = mapped_column(String, nullable=True)

    # 書籍/會議論文欄位
    publisher: Mapped[str | None] = mapped_column(String, nullable=True)
    booktitle: Mapped[str | None] = mapped_column(String, nullable=True)

    # 補充資訊
    url: Mapped[str | None] = mapped_column(String, nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Relationships
    thesis: Mapped["Thesis"] = relationship(back_populates="references")

    def __repr__(self) -> str:
        return (
            f"<Reference(id={self.id}, cite_key='{self.cite_key}', "
            f"entry_type='{self.entry_type}')>"
        )


class Image(Base):
    __tablename__ = "images"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    alt: Mapped[str] = mapped_column(String, nullable=False)
    path: Mapped[str] = mapped_column(String, nullable=False)  # File path for storage
    thesis_id: Mapped[UUID] = mapped_column(
        ForeignKey("theses.id", ondelete="CASCADE"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Relationships
    thesis: Mapped["Thesis"] = relationship(back_populates="images")

    def __repr__(self) -> str:
        return f"<Image(id={self.id}, alt='{self.alt}', path='{self.path}')>"


class ThesisFormat(Base):
    __tablename__ = "thesis_format"

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    thesis_id: Mapped[UUID] = mapped_column(
        ForeignKey("theses.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )

    # === 模板設定 ===
    template_name: Mapped[str] = mapped_column(
        String,
        nullable=False,
        default="thesis",
    )  # thesis, conference

    # === 引用與參考文獻設定 ===
    csl_style: Mapped[str] = mapped_column(
        String,
        nullable=False,
        default="ieee",
    )  # CSL樣式 (ieee, nature, apa-numeric)

    # === 圖表設定 ===
    figure_caption_prefix: Mapped[str] = mapped_column(
        String,
        nullable=False,
        default="Figure",
    )  # 圖片標題前綴
    table_caption_prefix: Mapped[str] = mapped_column(
        String,
        nullable=False,
        default="Table",
    )  # 表格標題前綴
    equation_prefix: Mapped[str] = mapped_column(
        String,
        nullable=False,
        default="Equation",
    )  # 公式前綴

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Relationships
    thesis: Mapped["Thesis"] = relationship(back_populates="format_settings")

    def __repr__(self) -> str:
        return (
            f"<ThesisFormat(id={self.id}, thesis_id={self.thesis_id}, "
            f"template='{self.template_name}')>"
        )
