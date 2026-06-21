"""Create contacts table."""

from alembic import op
import sqlalchemy as sa

revision = "20260622_01"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "contacts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("phone", sa.String(length=20), nullable=False),
        sa.Column("email", sa.String(length=320), nullable=False),
        sa.Column("comment", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("request_type", sa.String(length=50), nullable=False),
        sa.Column("sentiment", sa.String(length=50), nullable=False),
        sa.Column("suggested_reply", sa.Text(), nullable=False),
        sa.Column("ai_provider", sa.String(length=50), nullable=False),
        sa.Column("ai_fallback_used", sa.Boolean(), nullable=False),
        sa.Column("owner_email_sent", sa.Boolean(), nullable=False),
        sa.Column("user_email_sent", sa.Boolean(), nullable=False),
        sa.Column("client_ip", sa.String(length=45), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_contacts_created_at", "contacts", ["created_at"])
    op.create_index("ix_contacts_email", "contacts", ["email"])


def downgrade() -> None:
    op.drop_index("ix_contacts_email", table_name="contacts")
    op.drop_index("ix_contacts_created_at", table_name="contacts")
    op.drop_table("contacts")
