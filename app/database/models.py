from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    JSON,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.connection import Base

def utc_now():
    return datetime.now(timezone.utc)

# =========================================================
# USER
# =========================================================

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    email: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False, index=True
    )

    password_hash: Mapped[str] = mapped_column(
        String(255), nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    reports = relationship(
        "ResearchReport",
        back_populates="owner",
        cascade="all, delete-orphan",
    )

    subscriptions = relationship(
        "Subscription",
        back_populates="owner",
        cascade="all, delete-orphan",
    )

    payments = relationship(
        "Payment",
        back_populates="owner",
        cascade="all, delete-orphan",
    )

    credit_transactions = relationship(
        "CreditTransaction",
        back_populates="owner",
        cascade="all, delete-orphan",
    )

# =========================================================
# PLANS
# =========================================================

class Plan(Base):
    __tablename__ = "plans"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    name: Mapped[str] = mapped_column(
        String(100), nullable=False
    )

    slug: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False, index=True
    )

    description: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    price_minor: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    currency: Mapped[str] = mapped_column(
        String(3), default="USD", nullable=False
    )

    credits: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    billing_interval: Mapped[str] = mapped_column(
        String(20), nullable=False
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

# =========================================================
# SUBSCRIPTIONS
# =========================================================

class Subscription(Base):
    __tablename__ = "subscriptions"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    plan_id: Mapped[int] = mapped_column(
        ForeignKey("plans.id"),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30), default="pending", nullable=False
    )

    current_period_start: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    current_period_end: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    cancel_at_period_end: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )

    provider: Mapped[str | None] = mapped_column(
        String(50), nullable=True
    )

    provider_subscription_id: Mapped[str | None] = mapped_column(
        String(255), unique=True, nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    owner = relationship(
        "User", back_populates="subscriptions"
    )

# =========================================================
# PAYMENTS
# =========================================================

class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    plan_id: Mapped[int] = mapped_column(
        ForeignKey("plans.id"),
        nullable=False,
    )

    subscription_id: Mapped[int | None] = mapped_column(
        ForeignKey("subscriptions.id"),
        nullable=True,
    )

    provider: Mapped[str] = mapped_column(
        String(50), nullable=False
    )

    provider_payment_id: Mapped[str | None] = mapped_column(
        String(255), unique=True, nullable=True
    )

    amount_minor: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    currency: Mapped[str] = mapped_column(
        String(3), nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(30), default="pending", nullable=False
    )

    provider_event_id: Mapped[str | None] = mapped_column(
        String(255),
        unique=True,
        nullable=True,
    )

    verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    failure_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    owner = relationship(
        "User", back_populates="payments"
    )

# =========================================================
# CREDIT TRANSACTIONS
# =========================================================

class CreditTransaction(Base):
    __tablename__ = "credit_transactions"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    payment_id: Mapped[int | None] = mapped_column(
        ForeignKey("payments.id"),
        nullable=True,
    )

    transaction_type: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    # Positive = credits added
    # Negative = credits consumed
    credit_delta: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    balance_after: Mapped[int] = mapped_column(
        Integer, nullable=False
    )

    reference_key: Mapped[str | None] = mapped_column(
        String(255), unique=True, nullable=True
    )

    # Refund entries must point to the exact original usage transaction.
    related_reference_key: Mapped[str | None] = mapped_column(
        String(255), nullable=True, index=True
    )

    description: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
    )

    owner = relationship(
        "User", back_populates="credit_transactions"
    )

# =========================================================
# RESEARCH REPORTS
# =========================================================

class ResearchReport(Base):
    __tablename__ = "research_reports"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    user_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    business_name: Mapped[str] = mapped_column(
        String(150), nullable=False, index=True
    )

    website: Mapped[str] = mapped_column(
        String(2048), nullable=False, index=True
    )

    business_description: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    business_summary: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )

    findings: Mapped[dict | list] = mapped_column(
        JSON, nullable=False, default=list
    )

    lead_score: Mapped[dict | None] = mapped_column(
        JSON, nullable=True
    )

    outreach: Mapped[dict | None] = mapped_column(
        JSON, nullable=True
    )

    pages_researched: Mapped[int] = mapped_column(
        Integer, default=0, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False,
        index=True,
    )

    owner = relationship(
        "User", back_populates="reports"
    )