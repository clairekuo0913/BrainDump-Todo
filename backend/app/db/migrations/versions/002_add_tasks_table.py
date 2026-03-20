"""Add tasks table.

Revision ID: 002_add_tasks_table
Revises: 001_initial
Create Date: 2026-03-20
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "002_add_tasks_table"
down_revision: Union[str, None] = "001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "tasks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            index=True,
        ),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("gtd_type", sa.String(64), nullable=False, index=True),
        sa.Column("status", sa.String(64), nullable=False, server_default="not_started"),
        sa.Column("due_date", sa.Date, nullable=True),
        sa.Column("project", sa.Text, nullable=True),
        sa.Column("context", sa.Text, nullable=True),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("notion_page_id", sa.String(256), nullable=True, index=True),
        sa.Column("notion_synced_at", sa.DateTime(timezone=True), nullable=True),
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
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_table("tasks")
