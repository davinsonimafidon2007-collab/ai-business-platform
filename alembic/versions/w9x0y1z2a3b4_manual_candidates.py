"""manual candidate sessions and uploaded images"""
from alembic import op
import sqlalchemy as sa

revision = "w9x0y1z2a3b4"
down_revision = "v8w9x0y1z2a3"
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.create_table(
        "manual_candidates",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("user_id", sa.Uuid(as_uuid=False), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("session_id", sa.String(100), nullable=False),
        sa.Column("source", sa.String(40), nullable=False, server_default="other"),
        sa.Column("original_url", sa.Text(), nullable=True),
        sa.Column("extraction_status", sa.String(40), nullable=False, server_default="PENDING"),
        sa.Column("deduplication_status", sa.String(30), nullable=False, server_default="UNRESOLVED"),
        sa.Column("extracted_json", sa.Text(), nullable=True),
        sa.Column("economics_json", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_manual_candidates_user_session", "manual_candidates", ["user_id", "session_id"])
    op.create_table(
        "manual_candidate_images",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column("candidate_id", sa.Uuid(as_uuid=False), sa.ForeignKey("manual_candidates.id", ondelete="CASCADE"), nullable=False),
        sa.Column("storage_path", sa.Text(), nullable=False),
        sa.Column("sha256", sa.String(64), nullable=False),
        sa.Column("upload_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_manual_candidate_images_candidate_id", "manual_candidate_images", ["candidate_id"])
    op.create_index("ix_manual_candidate_images_hash", "manual_candidate_images", ["sha256"])

def downgrade() -> None:
    op.drop_table("manual_candidate_images")
    op.drop_index("ix_manual_candidates_user_session", table_name="manual_candidates")
    op.drop_table("manual_candidates")
