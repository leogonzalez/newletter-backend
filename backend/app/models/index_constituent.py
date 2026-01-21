"""Index constituents and weights (Layer 2)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import Date, ForeignKey, Numeric, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.index import Index
    from app.models.ticker import Ticker


class IndexConstituent(Base):
    __tablename__ = "index_constituents"
    __table_args__ = (
        UniqueConstraint(
            "index_id",
            "ticker_id",
            "date_added",
            name="uq_index_constituent_index_ticker_date",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    index_id: Mapped[int] = mapped_column(ForeignKey("indexes.id", ondelete="CASCADE"), index=True)
    ticker_id: Mapped[int] = mapped_column(ForeignKey("tickers.id", ondelete="CASCADE"), index=True)
    date_added: Mapped[date] = mapped_column(Date, index=True)
    date_removed: Mapped[date | None] = mapped_column(Date, nullable=True)
    current_weight: Mapped[Decimal | None] = mapped_column(Numeric(10, 6), nullable=True)

    index: Mapped["Index"] = relationship(back_populates="constituents")
    ticker: Mapped["Ticker"] = relationship(back_populates="index_constituents")
