from __future__ import annotations

import uuid

from sqlalchemy import String, Text
from sqlalchemy.dialects.postgresql import JSON, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class User(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(320), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(256), nullable=False)
    google_token_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    notion_token_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    notion_database_id: Mapped[str | None] = mapped_column(String(256), nullable=True)
    field_mapping: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    # relationships
    chat_sessions = relationship("ChatSession", back_populates="user", lazy="selectin")
    sync_logs = relationship("NotionSyncLog", back_populates="user", lazy="selectin")
    tasks = relationship("Task", back_populates="user", lazy="selectin")
