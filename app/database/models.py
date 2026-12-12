
from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    JSON,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    reports = relationship(
        "ResearchReport",
        back_populates="owner",
        cascade="all, delete-orphan",
    )


class ResearchReport(Base):
    __tablename__ = "research_reports"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    # Nullable preserves legacy reports during migration.
    user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    business_name: Mapped[str] = mapped_column(
        String(150),
        nullable=False,
        index=True,
    )

    website: Mapped[str] = mapped_column(
        String(2048),
        nullable=False,
        index=True,
    )

    business_description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )

    business_summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    findings: Mapped[dict | list] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )

    lead_score: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )

    outreach: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )

    pages_researched: Mapped[int] = mapped_column(
        Integer,
        default=0,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
        index=True,
    )

    owner = relationship(
        "User",
        back_populates="reports",
    )
