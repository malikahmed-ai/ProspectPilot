"""Add original-usage reference to credit refund transactions.

Revision ID: 20261213_01
Revises: d0b3ba3edffe
Create Date: 2026-12-13
"""
from alembic import op
import sqlalchemy as sa

revision = "20261213_01"
down_revision = "d0b3ba3edffe"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "credit_transactions",
        sa.Column("related_reference_key", sa.String(length=255), nullable=True),
    )
    op.create_index(
        "ix_credit_transactions_related_reference_key",
        "credit_transactions",
        ["related_reference_key"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_credit_transactions_related_reference_key",
        table_name="credit_transactions",
    )
    op.drop_column("credit_transactions", "related_reference_key")
