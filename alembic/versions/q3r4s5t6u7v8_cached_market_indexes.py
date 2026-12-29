"""add cached market lookup indexes

Revision ID: x0y1z2a3b4c5
Revises: w9x0y1z2a3b4
"""

from alembic import op


revision = "x0y1z2a3b4c5"
down_revision = "w9x0y1z2a3b4"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # get_valid() filters by external_id, provider, market_hash and expires_at.
    op.create_index(
        "ix_cached_market_lookup_expiry",
        "cached_market_data",
        ["external_id", "provider", "market_hash", "expires_at"],
        if_not_exists=True,
    )


def downgrade() -> None:
    op.drop_index("ix_cached_market_lookup_expiry", table_name="cached_market_data", if_exists=True)
