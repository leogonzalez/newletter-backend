"""Company ticker master data (Layer 1)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.financial_statement import FinancialStatement
    from app.models.company_fundamentals_snapshot import CompanyFundamentalsSnapshot
    from app.models.index_constituent import IndexConstituent
    from app.models.price_history import PriceHistory


class Ticker(Base):
    __tablename__ = "tickers"

    id: Mapped[int] = mapped_column(primary_key=True)
    symbol: Mapped[str] = mapped_column(String(20), unique=True, index=True)
    company_name: Mapped[str] = mapped_column(String(255))
    sector: Mapped[str | None] = mapped_column(String(128), nullable=True)
    industry: Mapped[str | None] = mapped_column(String(128), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    financial_statements: Mapped[list["FinancialStatement"]] = relationship(
        back_populates="ticker",
        cascade="all, delete-orphan",
    )
    price_history: Mapped[list["PriceHistory"]] = relationship(
        back_populates="ticker",
        cascade="all, delete-orphan",
    )
    fundamentals_snapshots: Mapped[list["CompanyFundamentalsSnapshot"]] = relationship(
        back_populates="ticker",
        cascade="all, delete-orphan",
    )
    index_constituents: Mapped[list["IndexConstituent"]] = relationship(
        back_populates="ticker",
        cascade="all, delete-orphan",
    )
