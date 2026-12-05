
import uuid
from datetime import datetime

from sqlalchemy import (
    Uuid,
    String,
    DateTime,
    ForeignKey,
    CheckConstraint,
    func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class UserDocument(Base):

    __tablename__ = "user_documents"

    __table_args__ = (
        CheckConstraint(
            "verification_status IN "
            "('pending', 'verified', 'rejected')",
            name="check_user_document_status"
        ),
        CheckConstraint(
            "document_type IN "
            "('driving_license', 'identity_proof', 'other')",
            name="check_user_document_type"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    document_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    document_number: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    file_storage_key: Mapped[str] = mapped_column(
        String(500),
        nullable=False
    )

    verification_status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        server_default="pending",
        nullable=False
    )

    review_notes: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True
    )

    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    user: Mapped["User"] = relationship(
        back_populates="documents"
    )
