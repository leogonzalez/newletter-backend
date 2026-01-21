"""Index definitions (Layer 2)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.index_constituent import IndexConstituent


class Index(Base):
    __tablename__ = "indexes"
    __table_args__ = (
        UniqueConstraint("name", name="uq_index_name"),
        UniqueConstraint("ticker_symbol", name="uq_index_ticker_symbol"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    ticker_symbol: Mapped[str | None] = mapped_column(String(20), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    constituents: Mapped[list["IndexConstituent"]] = relationship(
        back_populates="index",
        cascade="all, delete-orphan",
    )
