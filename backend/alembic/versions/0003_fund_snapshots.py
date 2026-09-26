"""Add company fundamentals snapshots.

Revision ID: 0003_fund_snapshots
Revises: 0002_add_ebitda
Create Date: 2024-09-22 00:00:00.000000

"""

from alembic import op
import sqlalchemy as sa

revision = "0003_fund_snapshots"
down_revision = "0002_add_ebitda"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    inspector = sa.inspect(bind)
    snapshot_enum = sa.Enum("latest", "ltm", name="snapshot_type")
    snapshot_enum.create(bind, checkfirst=True)
    if "company_fundamentals_snapshots" not in inspector.get_table_names():
        op.create_table(
            "company_fundamentals_snapshots",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("ticker_id", sa.Integer(), nullable=False),
            sa.Column("snapshot_type", snapshot_enum, nullable=False),
            sa.Column("as_of_date", sa.Date(), nullable=False),
            sa.Column("period_end_date", sa.Date(), nullable=True),
            sa.Column("revenue", sa.Numeric(20, 4), nullable=True),
            sa.Column("net_income", sa.Numeric(20, 4), nullable=True),
            sa.Column("ebitda", sa.Numeric(20, 4), nullable=True),
            sa.Column("operating_cash_flow", sa.Numeric(20, 4), nullable=True),
            sa.Column("capex", sa.Numeric(20, 4), nullable=True),
            sa.Column("dividends_paid", sa.Numeric(20, 4), nullable=True),
            sa.ForeignKeyConstraint(["ticker_id"], ["tickers.id"], ondelete="CASCADE"),
            sa.UniqueConstraint(
                "ticker_id",
                "snapshot_type",
                name="uq_company_fundamentals_snapshot_ticker_type",
            ),
        )
        op.create_index(
            "ix_company_fundamentals_snapshots_ticker_id",
            "company_fundamentals_snapshots",
            ["ticker_id"],
        )
        op.create_index(
            "ix_company_fundamentals_snapshots_snapshot_type",
            "company_fundamentals_snapshots",
            ["snapshot_type"],
        )
        op.create_index(
            "ix_company_fundamentals_snapshots_as_of_date",
            "company_fundamentals_snapshots",
            ["as_of_date"],
        )


def downgrade() -> None:
    op.drop_index("ix_company_fundamentals_snapshots_as_of_date", table_name="company_fundamentals_snapshots")
    op.drop_index("ix_company_fundamentals_snapshots_snapshot_type", table_name="company_fundamentals_snapshots")
    op.drop_index("ix_company_fundamentals_snapshots_ticker_id", table_name="company_fundamentals_snapshots")
    op.drop_table("company_fundamentals_snapshots")
    sa.Enum(name="snapshot_type").drop(op.get_bind(), checkfirst=True)
