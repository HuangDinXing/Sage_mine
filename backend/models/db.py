from uuid import uuid4

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, relationship
from sqlalchemy.sql import func


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    email = Column(String, unique=True, nullable=False, index=True)
    username = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(),
    )

    # Relationships for multi-tenant isolation
    theses = relationship("Thesis", back_populates="user", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}', username='{self.username}')>"


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String, nullable=False, default="New Conversation")
    thesis_id = Column(UUID(as_uuid=True), ForeignKey("theses.id", ondelete="CASCADE"), nullable=False)  # 必須關聯到論文
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(),
    )

    # Relationships
    thesis = relationship("Thesis", back_populates="conversations")

    def __repr__(self):
        return f"<Conversation(id={self.id}, name='{self.name}', thesis_id={self.thesis_id})>"


class Thesis(Base):
    __tablename__ = "theses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    title = Column(String, nullable=False)
    content = Column(Text, nullable=True)
    pdf_path = Column(String, nullable=True)  # 新增PDF檔案路徑欄位
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(),
    )

    # Relationships
    user = relationship("User", back_populates="theses")
    conversations = relationship(
        "Conversation", back_populates="thesis", cascade="all, delete-orphan",
    )
    authors = relationship(
        "Author", back_populates="thesis", cascade="all, delete-orphan",
    )
    keywords = relationship(
        "Keyword", back_populates="thesis", cascade="all, delete-orphan",
    )
    references = relationship(
        "Reference", back_populates="thesis", cascade="all, delete-orphan",
    )
    images = relationship(
        "Image", back_populates="thesis", cascade="all, delete-orphan",
    )
    format_settings = relationship(
        "ThesisFormat",
        back_populates="thesis",
        uselist=False,  # 一對一關係
        cascade="all, delete-orphan",
    )

    def __repr__(self):
        return f"<Thesis(id={self.id}, title='{self.title}')>"


class Author(Base):
    __tablename__ = "authors"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String, nullable=False)
    email = Column(String, nullable=True)
    thesis_id = Column(UUID(as_uuid=True), ForeignKey("theses.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(),
    )

    # Relationships
    thesis = relationship("Thesis", back_populates="authors")

    def __repr__(self):
        return f"<Author(id={self.id}, name='{self.name}', email='{self.email}')>"


class Keyword(Base):
    __tablename__ = "keywords"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    name = Column(String, nullable=False)
    thesis_id = Column(UUID(as_uuid=True), ForeignKey("theses.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(),
    )

    # Relationships
    thesis = relationship("Thesis", back_populates="keywords")

    def __repr__(self):
        return f"<Keyword(id={self.id}, name='{self.name}')>"


class Reference(Base):
    __tablename__ = "references"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    thesis_id = Column(UUID(as_uuid=True), ForeignKey("theses.id", ondelete="CASCADE"), nullable=False)

    # BibTeX 格式核心欄位 (適用於論文引用)
    entry_type = Column(String, nullable=False)  # article, book, inproceedings, etc.
    cite_key = Column(String, nullable=False)
    title = Column(String, nullable=True)
    author = Column(String, nullable=True)
    year = Column(Integer, nullable=True)

    # 期刊論文欄位
    journal = Column(String, nullable=True)
    volume = Column(String, nullable=True)
    number = Column(String, nullable=True)
    pages = Column(String, nullable=True)

    # 書籍/會議論文欄位
    publisher = Column(String, nullable=True)
    booktitle = Column(String, nullable=True)

    # 補充資訊
    url = Column(String, nullable=True)
    note = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(),
    )

    # Relationships
    thesis = relationship("Thesis", back_populates="references")

    def __repr__(self):
        return f"<Reference(id={self.id}, cite_key='{self.cite_key}', entry_type='{self.entry_type}')>"


class Image(Base):
    __tablename__ = "images"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    alt = Column(String, nullable=False)
    path = Column(String, nullable=False)  # File path for storage
    thesis_id = Column(UUID(as_uuid=True), ForeignKey("theses.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(),
    )

    # Relationships
    thesis = relationship("Thesis", back_populates="images")

    def __repr__(self):
        return f"<Image(id={self.id}, alt='{self.alt}', path='{self.path}')>"


class ThesisFormat(Base):
    __tablename__ = "thesis_format"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    thesis_id = Column(
        UUID(as_uuid=True), ForeignKey("theses.id", ondelete="CASCADE"), nullable=False, unique=True,
    )

    # === 模板設定 ===
    template_name = Column(
        String, nullable=False, default="thesis",
    )  # thesis, conference

    # === 引用與參考文獻設定 ===
    csl_style = Column(
        String, nullable=False, default="ieee",
    )  # CSL樣式 (ieee, nature, apa-numeric)

    # === 圖表設定 ===
    figure_caption_prefix = Column(String, nullable=False, default="Figure")  # 圖片標題前綴
    table_caption_prefix = Column(String, nullable=False, default="Table")  # 表格標題前綴
    equation_prefix = Column(String, nullable=False, default="Equation")  # 公式前綴

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(),
    )

    # Relationships
    thesis = relationship("Thesis", back_populates="format_settings")

    def __repr__(self):
        return f"<ThesisFormat(id={self.id}, thesis_id={self.thesis_id}, template='{self.template_name}')>"
