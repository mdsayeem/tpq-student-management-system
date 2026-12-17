"""registration requests and password reset tokens
Revision ID: d2b5e8f9c011
Revises: a4c8e1f2b730
"""
from alembic import op
import sqlalchemy as sa
revision = "d2b5e8f9c011"
down_revision = "a4c8e1f2b730"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("registration_requests",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("name",sa.String(100),nullable=False),
        sa.Column("email",sa.String(255),nullable=False),
        sa.Column("password_hash",sa.String(255),nullable=False),
        sa.Column("requested_role",sa.String(20),nullable=False),
        sa.Column("status",sa.String(20),nullable=False),
        sa.Column("created_at",sa.DateTime(timezone=True),nullable=False),
        sa.Column("reviewed_by",sa.Integer(),sa.ForeignKey("users.id"),nullable=True))
    op.create_index("ix_registration_requests_email","registration_requests",["email"],unique=True)
    op.create_table("password_reset_tokens",
        sa.Column("id",sa.Integer(),primary_key=True),
        sa.Column("user_id",sa.Integer(),sa.ForeignKey("users.id"),nullable=False),
        sa.Column("token_hash",sa.String(64),nullable=False),
        sa.Column("expires_at",sa.DateTime(timezone=True),nullable=False),
        sa.Column("used_at",sa.DateTime(timezone=True),nullable=True))
    op.create_index("ix_password_reset_tokens_user_id","password_reset_tokens",["user_id"])
    op.create_index("ix_password_reset_tokens_token_hash","password_reset_tokens",["token_hash"],unique=True)

def downgrade():
    op.drop_table("password_reset_tokens")
    op.drop_table("registration_requests")
