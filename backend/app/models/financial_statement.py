"""Financial statement raw storage (Layer 1)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Date, Enum, ForeignKey, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import PeriodType

if TYPE_CHECKING:
    from app.models.ticker import Ticker


class FinancialStatement(Base):
    __tablename__ = "financial_statements"
    __table_args__ = (
        UniqueConstraint(
            "ticker_id",
            "report_date",
            "period_type",
            name="uq_financial_statement_ticker_date_period",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    ticker_id: Mapped[int] = mapped_column(ForeignKey("tickers.id", ondelete="CASCADE"), index=True)
    report_date: Mapped[date] = mapped_column(Date, index=True)
    period_type: Mapped[PeriodType] = mapped_column(
        Enum(
            PeriodType,
            name="period_type",
            values_callable=lambda enum: [member.value for member in enum],
        ),
        index=True,
    )

    revenue: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    net_income: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    ebitda: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    total_assets: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    total_equity: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    total_liabilities: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    operating_cash_flow: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    capex: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    dividends_paid: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    shares_outstanding: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)

    ticker: Mapped["Ticker"] = relationship(back_populates="financial_statements")
