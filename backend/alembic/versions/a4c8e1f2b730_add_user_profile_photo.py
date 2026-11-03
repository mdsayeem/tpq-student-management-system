"""add user profile photo

Revision ID: a4c8e1f2b730
Revises: 8b7c2d9e4f10
"""
from alembic import op
import sqlalchemy as sa

revision = "a4c8e1f2b730"
down_revision = "8b7c2d9e4f10"
branch_labels = None
depends_on = None

def upgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("photo_data", sa.Text(), nullable=True))

def downgrade() -> None:
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("photo_data")
