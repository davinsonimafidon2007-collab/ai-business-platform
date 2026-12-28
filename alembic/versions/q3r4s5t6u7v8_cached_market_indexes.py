"""add cached market lookup indexes

Revision ID: q3r4s5t6u7v8
Revises: p2q3r4s5t6u7
"""

from alembic import op


revision = "q3r4s5t6u7v8"
down_revision = "p2q3r4s5t6u7"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # get_valid() filters by external_id, provider, market_hash and expires_at.
    op.create_index(
        "ix_cached_market_lookup_expiry",
        "cached_market_data",
        ["external_id", "provider", "market_hash", "expires_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_cached_market_lookup_expiry", table_name="cached_market_data")
