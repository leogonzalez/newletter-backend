"""Initial schema for IndexLab.

Revision ID: 0001_init
Revises: 
Create Date: 2024-09-22 00:00:00.000000

"""

from alembic import op
import sqlalchemy as sa

revision = "0001_init"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "indexes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("ticker_symbol", sa.String(length=20), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.UniqueConstraint("name", name="uq_index_name"),
        sa.UniqueConstraint("ticker_symbol", name="uq_index_ticker_symbol"),
    )

    op.create_table(
        "tickers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("symbol", sa.String(length=20), nullable=False),
        sa.Column("company_name", sa.String(length=255), nullable=False),
        sa.Column("sector", sa.String(length=128), nullable=True),
        sa.Column("industry", sa.String(length=128), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.UniqueConstraint("symbol"),
    )
    op.create_index("ix_tickers_symbol", "tickers", ["symbol"])

    op.create_table(
        "financial_statements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticker_id", sa.Integer(), nullable=False),
        sa.Column("report_date", sa.Date(), nullable=False),
        sa.Column("period_type", sa.Enum("annual", "quarterly", name="period_type"), nullable=False),
        sa.Column("revenue", sa.Numeric(20, 4), nullable=True),
        sa.Column("net_income", sa.Numeric(20, 4), nullable=True),
        sa.Column("total_assets", sa.Numeric(20, 4), nullable=True),
        sa.Column("total_equity", sa.Numeric(20, 4), nullable=True),
        sa.Column("total_liabilities", sa.Numeric(20, 4), nullable=True),
        sa.Column("operating_cash_flow", sa.Numeric(20, 4), nullable=True),
        sa.Column("capex", sa.Numeric(20, 4), nullable=True),
        sa.Column("dividends_paid", sa.Numeric(20, 4), nullable=True),
        sa.Column("shares_outstanding", sa.Numeric(20, 4), nullable=True),
        sa.ForeignKeyConstraint(["ticker_id"], ["tickers.id"], ondelete="CASCADE"),
        sa.UniqueConstraint(
            "ticker_id",
            "report_date",
            "period_type",
            name="uq_financial_statement_ticker_date_period",
        ),
    )
    op.create_index("ix_financial_statements_ticker_id", "financial_statements", ["ticker_id"])
    op.create_index("ix_financial_statements_report_date", "financial_statements", ["report_date"])
    op.create_index("ix_financial_statements_period_type", "financial_statements", ["period_type"])

    op.create_table(
        "price_history",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("ticker_id", sa.Integer(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("open", sa.Numeric(20, 6), nullable=True),
        sa.Column("high", sa.Numeric(20, 6), nullable=True),
        sa.Column("low", sa.Numeric(20, 6), nullable=True),
        sa.Column("close", sa.Numeric(20, 6), nullable=True),
        sa.Column("adjusted_close", sa.Numeric(20, 6), nullable=True),
        sa.Column("volume", sa.BigInteger(), nullable=True),
        sa.ForeignKeyConstraint(["ticker_id"], ["tickers.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("ticker_id", "date", name="uq_price_history_ticker_date"),
    )
    op.create_index("ix_price_history_ticker_id", "price_history", ["ticker_id"])
    op.create_index("ix_price_history_date", "price_history", ["date"])

    op.create_table(
        "index_constituents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("index_id", sa.Integer(), nullable=False),
        sa.Column("ticker_id", sa.Integer(), nullable=False),
        sa.Column("date_added", sa.Date(), nullable=False),
        sa.Column("date_removed", sa.Date(), nullable=True),
        sa.Column("current_weight", sa.Numeric(10, 6), nullable=True),
        sa.ForeignKeyConstraint(["index_id"], ["indexes.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["ticker_id"], ["tickers.id"], ondelete="CASCADE"),
        sa.UniqueConstraint(
            "index_id",
            "ticker_id",
            "date_added",
            name="uq_index_constituent_index_ticker_date",
        ),
    )
    op.create_index("ix_index_constituents_index_id", "index_constituents", ["index_id"])
    op.create_index("ix_index_constituents_ticker_id", "index_constituents", ["ticker_id"])
    op.create_index("ix_index_constituents_date_added", "index_constituents", ["date_added"])


def downgrade() -> None:
    op.drop_index("ix_index_constituents_date_added", table_name="index_constituents")
    op.drop_index("ix_index_constituents_ticker_id", table_name="index_constituents")
    op.drop_index("ix_index_constituents_index_id", table_name="index_constituents")
    op.drop_table("index_constituents")

    op.drop_index("ix_price_history_date", table_name="price_history")
    op.drop_index("ix_price_history_ticker_id", table_name="price_history")
    op.drop_table("price_history")

    op.drop_index("ix_financial_statements_period_type", table_name="financial_statements")
    op.drop_index("ix_financial_statements_report_date", table_name="financial_statements")
    op.drop_index("ix_financial_statements_ticker_id", table_name="financial_statements")
    op.drop_table("financial_statements")

    op.drop_index("ix_tickers_symbol", table_name="tickers")
    op.drop_table("tickers")

    op.drop_table("indexes")

    sa.Enum(name="period_type").drop(op.get_bind(), checkfirst=True)
