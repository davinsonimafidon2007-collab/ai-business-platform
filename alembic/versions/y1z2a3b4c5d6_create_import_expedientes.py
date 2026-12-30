"""import expediente table"""
import sqlalchemy as sa

from alembic import op

revision = "y1z2a3b4c5d6"
down_revision = "x0y1z2a3b4c5"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "import_expedientes",
        sa.Column("id", sa.Uuid(as_uuid=False), primary_key=True),
        sa.Column(
            "candidate_id",
            sa.Uuid(as_uuid=False),
            sa.ForeignKey("manual_candidates.id", ondelete="CASCADE"),
            nullable=False,
            unique=True,
            index=True,
        ),
        sa.Column("status", sa.String(20), nullable=False, server_default="borrador"),
        sa.Column("documentos_json", sa.Text(), nullable=True),
        sa.Column("fecha_limite", sa.DateTime(timezone=True), nullable=True),
        sa.Column("notas_globales", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_table("import_expedientes")
