"""Cached company fundamentals snapshots (latest + LTM)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Date, Enum, ForeignKey, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import SnapshotType

if TYPE_CHECKING:
    from app.models.ticker import Ticker


class CompanyFundamentalsSnapshot(Base):
    __tablename__ = "company_fundamentals_snapshots"
    __table_args__ = (
        UniqueConstraint(
            "ticker_id",
            "snapshot_type",
            name="uq_company_fundamentals_snapshot_ticker_type",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    ticker_id: Mapped[int] = mapped_column(ForeignKey("tickers.id", ondelete="CASCADE"), index=True)
    snapshot_type: Mapped[SnapshotType] = mapped_column(
        Enum(
            SnapshotType,
            name="snapshot_type",
            values_callable=lambda enum: [member.value for member in enum],
        ),
        index=True,
    )
    as_of_date: Mapped[date] = mapped_column(Date, index=True)
    period_end_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    revenue: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    net_income: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    ebitda: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    operating_cash_flow: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    capex: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)
    dividends_paid: Mapped[Decimal | None] = mapped_column(Numeric(20, 4), nullable=True)

    ticker: Mapped["Ticker"] = relationship(back_populates="fundamentals_snapshots")
