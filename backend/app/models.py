from sqlalchemy import (
    Column,
    Integer,
    Text,
    ForeignKey,
    Computed,
    String,
    Boolean,
    DateTime,
    func
)
from sqlalchemy.orm import declarative_base
from sqlalchemy.dialects.postgresql import TSVECTOR
from pgvector.sqlalchemy import Vector

Base = declarative_base()

class UserAccount(Base):
    __tablename__ = "user_accounts"

    id = Column(Integer, primary_key=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("user_accounts.id"), nullable=False)
    title = Column(Text)
    description = Column(Text)
    content = Column(Text)
    file_path = Column(Text, nullable=True)
    file_hash = Column(String(64), nullable=True)

class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True)
    document_id = Column(Integer, ForeignKey("documents.id"))
    content = Column(Text)
    embedding = Column(Vector(384))

    search_vector = Column(
        TSVECTOR,
        Computed("to_tsvector('english', coalesce(content, ''))" , persisted=True)
    )
