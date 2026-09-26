"""Remove open/high/low from price history.

Revision ID: 0004_remove_ohl
Revises: 0003_fund_snapshots
Create Date: 2024-09-22 00:00:00.000000

"""

from alembic import op
import sqlalchemy as sa

revision = "0004_remove_ohl"
down_revision = "0003_fund_snapshots"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("price_history") as batch_op:
        batch_op.drop_column("open")
        batch_op.drop_column("high")
        batch_op.drop_column("low")


def downgrade() -> None:
    with op.batch_alter_table("price_history") as batch_op:
        batch_op.add_column(sa.Column("open", sa.Numeric(20, 6), nullable=True))
        batch_op.add_column(sa.Column("high", sa.Numeric(20, 6), nullable=True))
        batch_op.add_column(sa.Column("low", sa.Numeric(20, 6), nullable=True))
