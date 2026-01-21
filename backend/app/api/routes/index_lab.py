"""IndexLab endpoints for rebalance previews."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.schemas.index_lab import RebalanceRequest, RebalanceResponse
from app.services.index_lab import FormulaError, build_rebalance_preview

router = APIRouter()


@router.post("/rebalance/analysis", response_model=RebalanceResponse)
async def rebalance_analysis(
    payload: RebalanceRequest,
    session: AsyncSession = Depends(get_db_session),
) -> RebalanceResponse:
    try:
        result = await build_rebalance_preview(
            session=session,
            base_index_id=payload.base_index_id,
            tickers=payload.tickers,
            as_of_date=payload.as_of_date,
            previous_date=payload.previous_date,
            weighting_method=payload.weighting.method.value,
            metric=payload.weighting.metric,
            formula=payload.weighting.formula,
            metrics=payload.metrics,
            previous_weights=payload.previous_weights,
        )
    except (ValueError, FormulaError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return RebalanceResponse(
        as_of_date=payload.as_of_date,
        previous_date=payload.previous_date,
        weights=result["weights"],
        analysis=result["analysis"],
    )
