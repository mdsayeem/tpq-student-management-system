"""student photo data
Revision ID: e3c6f9a0d122
Revises: d2b5e8f9c011
"""
from alembic import op
import sqlalchemy as sa
revision = "e3c6f9a0d122"
down_revision = "d2b5e8f9c011"
branch_labels = None
depends_on = None

def upgrade():
    with op.batch_alter_table("students") as batch:
        batch.add_column(sa.Column("photo_data",sa.Text(),nullable=True))

def downgrade():
    with op.batch_alter_table("students") as batch:
        batch.drop_column("photo_data")
