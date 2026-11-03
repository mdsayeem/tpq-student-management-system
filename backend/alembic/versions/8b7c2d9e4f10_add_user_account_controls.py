"""add user account controls
Revision ID: 8b7c2d9e4f10
Revises: 35f145df3849
"""
from alembic import op
import sqlalchemy as sa
revision="8b7c2d9e4f10"
down_revision="35f145df3849"
branch_labels=None
depends_on=None

def upgrade():
    with op.batch_alter_table("users") as batch_op:
        batch_op.add_column(sa.Column("status",sa.String(length=20),nullable=False,server_default="active"))
        batch_op.add_column(sa.Column("must_change_password",sa.Boolean(),nullable=False,server_default=sa.false()))
        batch_op.create_index("ix_users_status",["status"],unique=False)

def downgrade():
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_index("ix_users_status")
        batch_op.drop_column("must_change_password")
        batch_op.drop_column("status")
