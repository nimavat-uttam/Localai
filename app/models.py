from datetime import datetime, timezone
from sqlalchemy import JSON, CheckConstraint, ForeignKey, String, Text, UniqueConstraint, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base


def now():
    return datetime.now(timezone.utc)


def fk(target, ondelete="CASCADE", **kw):
    return mapped_column(ForeignKey(target, ondelete=ondelete), index=True, **kw)


class Stamped:
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class Owned(Stamped):
    user_id: Mapped[int] = fk("users.id")


class User(Stamped, Base):
    __tablename__ = "users"
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(String(100))


class Category(Owned, Base):
    __tablename__ = "categories"
    __table_args__ = (UniqueConstraint("user_id", "name"),)
    name: Mapped[str] = mapped_column(String(100))


class Note(Owned, Base):
    __tablename__ = "notes"
    title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(Text, default="")
    category_id: Mapped[int | None] = fk("categories.id", "SET NULL")


class Task(Owned, Base):
    __tablename__ = "tasks"
    __table_args__ = (CheckConstraint("priority BETWEEN 1 AND 5"),)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    completed: Mapped[bool] = mapped_column(default=False, index=True)
    priority: Mapped[int] = mapped_column(default=3)
    category_id: Mapped[int | None] = fk("categories.id", "SET NULL")


class Document(Owned, Base):
    __tablename__ = "documents"
    filename: Mapped[str] = mapped_column(String(255))
    pages: Mapped[int]
    chunks: Mapped[list["DocumentChunk"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)


class DocumentChunk(Stamped, Base):
    __tablename__ = "document_chunks"
    __table_args__ = (UniqueConstraint("document_id", "position"),)
    document_id: Mapped[int] = fk("documents.id")
    position: Mapped[int]
    page: Mapped[int]


class Conversation(Owned, Base):
    __tablename__ = "conversations"
    title: Mapped[str] = mapped_column(String(200))
    document_id: Mapped[int | None] = fk("documents.id")
    messages: Mapped[list["ChatMessage"]] = relationship(cascade="all, delete-orphan", passive_deletes=True)


class ChatMessage(Owned, Base):
    __tablename__ = "chat_messages"
    conversation_id: Mapped[int] = fk("conversations.id")
    role: Mapped[str] = mapped_column(String(20), default="user")
    content: Mapped[str] = mapped_column(Text)
    sources: Mapped[list | None] = mapped_column(JSON)
