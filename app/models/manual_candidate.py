"""Persistencia de anuncios introducidos manualmente por el usuario."""
from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, Text, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.import_expediente import ImportExpediente
    from app.models.import_proceso import ImportProcess


class ManualCandidate(Base):
    __tablename__ = "manual_candidates"
    __table_args__ = (Index("ix_manual_candidates_user_session", "user_id", "session_id"),)

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    session_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    source: Mapped[str] = mapped_column(String(40), nullable=False, default="other")
    original_url: Mapped[str | None] = mapped_column(Text, nullable=True)
    extraction_status: Mapped[str] = mapped_column(String(40), nullable=False, default="PENDING")
    deduplication_status: Mapped[str] = mapped_column(String(30), nullable=False, default="UNRESOLVED")
    _extracted_json: Mapped[str | None] = mapped_column("extracted_json", Text, nullable=True)
    _economics_json: Mapped[str | None] = mapped_column("economics_json", Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now(), onupdate=lambda: datetime.now(UTC), nullable=False)
    images: Mapped[list[ManualCandidateImage]] = relationship("ManualCandidateImage", back_populates="candidate", cascade="all, delete-orphan")
    import_expediente: Mapped[ImportExpediente | None] = relationship(
        "ImportExpediente", back_populates="candidate", uselist=False, cascade="all, delete-orphan"
    )
    import_proceso: Mapped[ImportProcess | None] = relationship(
        "ImportProcess", back_populates="candidate", uselist=False, cascade="all, delete-orphan"
    )

    @property
    def extracted(self) -> dict[str, Any]:
        try:
            value = json.loads(self._extracted_json or "{}")
            return value if isinstance(value, dict) else {}
        except (TypeError, json.JSONDecodeError):
            return {}

    @extracted.setter
    def extracted(self, value: dict[str, Any]) -> None:
        self._extracted_json = json.dumps(value, ensure_ascii=False, default=str)


class ManualCandidateImage(Base):
    __tablename__ = "manual_candidate_images"
    __table_args__ = (Index("ix_manual_candidate_images_hash", "sha256"),)

    id: Mapped[str] = mapped_column(Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid4()))
    candidate_id: Mapped[str] = mapped_column(Uuid(as_uuid=False), ForeignKey("manual_candidates.id", ondelete="CASCADE"), nullable=False, index=True)
    storage_path: Mapped[str] = mapped_column(Text, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    upload_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(UTC), server_default=func.now(), nullable=False)
    candidate: Mapped[ManualCandidate] = relationship("ManualCandidate", back_populates="images")

    @staticmethod
    def hash_bytes(content: bytes) -> str:
        return hashlib.sha256(content).hexdigest()
