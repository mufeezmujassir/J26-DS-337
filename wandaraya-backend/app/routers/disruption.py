"""Disruption detection API endpoints."""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter

from app.schemas.disruption import (
    Disruption,
    DisruptionBatch,
    DisruptionCheckRequest,
    DisruptionConfirmRequest,
    DisruptionReportRequest,
)
from app.services import disruption_service

router = APIRouter()


@router.post("/check", response_model=DisruptionBatch)
async def check_disruptions(payload: DisruptionCheckRequest) -> DisruptionBatch:
    """Run disruption detection for a trip context."""
    return disruption_service.check(payload.model_dump())


@router.post("/report", response_model=Disruption)
async def report_disruption(payload: DisruptionReportRequest) -> Disruption:
    """Record an explicit user-reported disruption."""
    return disruption_service.report(
        category_chip=payload.category_chip,
        text=payload.text,
        trip_context=payload.trip_context,
        user_id=payload.user_id,
    )


@router.post("/confirm")
async def confirm_disruption(payload: DisruptionConfirmRequest) -> Dict[str, Any]:
    """Resolve a pending maybe-complaint disruption prompt."""
    result = disruption_service.confirm(payload.prompt_id, payload.answer)
    disruption = result.get("disruption")
    if isinstance(disruption, Disruption):
        result = {**result, "disruption": disruption.model_dump(mode="json")}
    return result
