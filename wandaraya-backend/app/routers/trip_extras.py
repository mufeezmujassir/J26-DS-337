"""
WANDARAYA Multi-Agentic Trip Planner: Accommodation, Food & Complete Trip Budget API
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.accommodation_service import accommodation_service
from app.services.food_price_service import food_price_service
from app.services.island_geocoder import geocoder
from app.services.trip_budget_service import trip_budget_service

router = APIRouter(tags=["Accommodation, Food & Complete Trip Budget"])


class AccommodationSearchRequest(BaseModel):
    destination: str = Field(..., description="Sri Lankan destination name")
    latitude: Optional[float] = Field(None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(None, ge=-180.0, le=180.0)
    checkin: Optional[str] = Field(None, description="YYYY-MM-DD")
    checkout: Optional[str] = Field(None, description="YYYY-MM-DD")
    nights: Optional[int] = Field(None, ge=1, le=60)
    guests: int = Field(1, ge=1, le=20)
    rooms: int = Field(1, ge=1, le=10)
    max_nightly_lkr: Optional[float] = Field(None, ge=0.0)
    attraction_coords: Optional[List[List[float]]] = None


class FoodEstimateRequest(BaseModel):
    location: str = Field(..., description="Sri Lankan city or attraction area")
    latitude: Optional[float] = Field(None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(None, ge=-180.0, le=180.0)
    days: int = Field(1, ge=1, le=60)
    guests: int = Field(1, ge=1, le=20)
    tier: str = Field("budget_local", description="budget_local, mid_range, or tourist_dining")
    dietary_preference: str = Field("standard", description="standard or vegetarian")
    currency: str = Field("LKR")


class CompleteTripBudgetRequest(BaseModel):
    transport_cost_lkr: float = Field(..., ge=0.0)
    accommodation_cost_lkr: Optional[float] = Field(None, ge=0.0)
    food_cost_lkr: float = Field(0.0, ge=0.0)
    daily_food_lkr: float = Field(0.0, ge=0.0)
    parking_tolls_lkr: Optional[float] = Field(None, ge=0.0)
    other_expenses_lkr: float = Field(0.0, ge=0.0)
    refundable_deposit_lkr: float = Field(0.0, ge=0.0)
    max_budget_lkr: Optional[float] = Field(None, ge=0.0)
    days: int = Field(1, ge=1, le=60)
    guests: int = Field(1, ge=1, le=20)


@router.get("/api/accommodation/providers/status")
async def get_accommodation_providers_status() -> Dict[str, Any]:
    return {"providers": accommodation_service.get_provider_statuses()}


@router.post("/api/accommodation/search")
async def search_accommodation(payload: AccommodationSearchRequest) -> Dict[str, Any]:
    lat, lon = payload.latitude, payload.longitude
    lbl = payload.destination
    if lat is None or lon is None:
        rlat, rlon, rlbl = geocoder.resolve(payload.destination, allow_network=False)
        if rlat is None or rlon is None:
            raise HTTPException(status_code=422, detail=f"Could not resolve destination '{payload.destination}'.")
        lat, lon = float(rlat), float(rlon)
        lbl = rlbl or payload.destination

    attr_pts: Optional[List[Tuple[float, float]]] = None
    if payload.attraction_coords:
        attr_pts = [(float(p[0]), float(p[1])) for p in payload.attraction_coords if len(p) >= 2]

    return accommodation_service.search_accommodation(
        destination=lbl,
        lat=lat,
        lon=lon,
        checkin=payload.checkin,
        checkout=payload.checkout,
        nights=payload.nights,
        guests=payload.guests,
        rooms=payload.rooms,
        max_nightly_lkr=payload.max_nightly_lkr,
        attraction_coords=attr_pts,
    )


@router.post("/api/food/estimate")
async def estimate_food(payload: FoodEstimateRequest) -> Dict[str, Any]:
    lat, lon = payload.latitude, payload.longitude
    lbl = payload.location
    if lat is None or lon is None:
        rlat, rlon, rlbl = geocoder.resolve(payload.location, allow_network=False)
        if rlat is None or rlon is None:
            raise HTTPException(status_code=422, detail=f"Could not resolve location '{payload.location}'.")
        lat, lon = float(rlat), float(rlon)
        lbl = rlbl or payload.location

    return food_price_service.estimate_food_budget(
        location_name=lbl,
        lat=lat,
        lon=lon,
        days=payload.days,
        guests=payload.guests,
        tier=payload.tier,
        dietary_preference=payload.dietary_preference,
        currency=payload.currency,
    )


@router.post("/api/trip-budget/estimate")
async def estimate_complete_trip_budget(payload: CompleteTripBudgetRequest) -> Dict[str, Any]:
    return trip_budget_service.compute_complete_budget(
        transport_cost_lkr=payload.transport_cost_lkr,
        accommodation_cost_lkr=payload.accommodation_cost_lkr,
        food_cost_lkr=payload.food_cost_lkr,
        daily_food_lkr=payload.daily_food_lkr,
        parking_tolls_lkr=payload.parking_tolls_lkr,
        other_expenses_lkr=payload.other_expenses_lkr,
        refundable_deposit_lkr=payload.refundable_deposit_lkr,
        max_budget_lkr=payload.max_budget_lkr,
        days=payload.days,
        guests=payload.guests,
    )
