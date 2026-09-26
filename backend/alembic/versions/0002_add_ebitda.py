"""Add EBITDA to financial statements.

Revision ID: 0002_add_ebitda
Revises: 0001_init
Create Date: 2024-09-22 00:00:00.000000

"""

from alembic import op
import sqlalchemy as sa

revision = "0002_add_ebitda"
down_revision = "0001_init"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("financial_statements", sa.Column("ebitda", sa.Numeric(20, 4), nullable=True))


def downgrade() -> None:
    op.drop_column("financial_statements", "ebitda")
