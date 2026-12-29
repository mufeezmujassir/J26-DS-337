"""
WANDARAYA Component 2: Fuel Prices & Vehicle Fuel-Cost Estimation Router
========================================================================
Endpoints:
- GET  /api/fuel-prices
- GET  /api/vehicles/fuel-efficiency
- POST /api/fuel-cost/estimate
"""

import logging
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException, Query, status

from app.services.fuel_service import fuel_service

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Fuel & Car Travel Cost Estimation"])


class FuelEstimateRequest(BaseModel):
    distance_km: float = Field(..., description="Actual driving route distance in kilometers (must be > 0)")
    vehicle_id: Optional[int] = Field(None, description="Optional ID of verified vehicle specification")
    fuel_type: Optional[str] = Field(None, description="Fuel grade, e.g., 'Petrol 92 Octane', 'Petrol 95 Octane', 'Auto Diesel', 'Super Diesel'")
    custom_efficiency_value: Optional[float] = Field(None, description="User-entered fuel efficiency when verified specification is unavailable or user overrides")
    custom_efficiency_unit: Optional[str] = Field("km/L", description="Efficiency unit: 'km/L' or 'L/100 km'")
    is_return_trip: bool = Field(False, description="Whether this is a two-way return journey (doubles trip distance without double-counting one-way distance)")


class RentalBudgetRequest(BaseModel):
    vehicle_name: Optional[str] = Field(None, description="Vehicle or bike model name; if omitted and budget_lkr is set, returns affordable options")
    distance_km: float = Field(..., gt=0, description="Trip distance in km")
    days: int = Field(1, ge=1, description="Rental duration in days")
    rental_type: Optional[str] = Field(None, description="SELF_DRIVE, WITH_DRIVER, VIP_PACKAGE, or BIKE_RENTAL")
    passengers: int = Field(1, ge=1, description="Number of passengers for per-person budget split")
    include_vat: bool = Field(True, description="Include VAT/SSCL tax where applicable")
    budget_lkr: Optional[float] = Field(None, gt=0, description="Optional max trip budget in LKR to list matching vehicles")


class ModeBudgetRequest(BaseModel):
    mode: Optional[str] = Field(None, description="Optional single mode: walk, bus, train, bike, car, or van. Omit to compare all 6 modes.")
    distance_km: float = Field(..., gt=0, description="Trip distance in km")
    days: int = Field(1, ge=1, description="Trip duration in days")
    passengers: int = Field(1, ge=1, description="Number of travelers")
    own_vehicle: bool = Field(False, description="True if using traveler's own bike/car/van (fuel-only, no rental)")
    include_driver: bool = Field(False, description="True to use Malkey With-Driver rates for car/van")
    include_vat: bool = Field(True, description="Include VAT/SSCL tax where applicable")


@router.get("/api/fuel-prices")
@router.get("/fuel-prices", include_in_schema=False)
async def get_official_fuel_prices() -> Dict[str, Any]:
    """
    Retrieves all verified official Ceylon Petroleum Corporation (CEYPETCO) retail fuel tariffs.
    Source: https://ceypetco.gov.lk/historical-prices/
    """
    prices = fuel_service.get_all_active_fuel_prices()
    return {
        "status": "success",
        "data_source": "Ceylon Petroleum Corporation (CEYPETCO)",
        "source_url": "https://ceypetco.gov.lk/historical-prices/",
        "prices": prices,
    }


@router.get("/api/vehicles/fuel-efficiency")
@router.get("/vehicles/fuel-efficiency", include_in_schema=False)
async def get_vehicle_fuel_efficiencies(
    make: Optional[str] = Query(None, description="Filter by vehicle make, e.g., 'Toyota', 'Suzuki', 'Honda'"),
    fuel_type: Optional[str] = Query(None, description="Filter by fuel type, e.g., 'Petrol 92 Octane', 'Auto Diesel'")
) -> Dict[str, Any]:
    """
    Retrieves normalized vehicle fuel efficiency database entries with manufacturer specifications,
    test-cycle standards (WLTP, JC08, NEDC, ARAI), source documents, and verification provenance.
    """
    vehicles = fuel_service.get_all_vehicle_efficiencies(make=make, fuel_type=fuel_type)
    return {
        "status": "success",
        "count": len(vehicles),
        "vehicles": vehicles,
    }


@router.post("/api/fuel-cost/estimate")
@router.post("/fuel-cost/estimate", include_in_schema=False)
async def estimate_fuel_cost(payload: FuelEstimateRequest) -> Dict[str, Any]:
    """
    Estimates vehicle fuel consumption and trip fuel cost in LKR based on actual route distance,
    selected vehicle efficiency or user-entered efficiency, and official Ceypetco retail fuel prices.
    Supports both km/L and L/100 km units, one-way and return journeys, and uncertainty metadata.
    """
    result = fuel_service.estimate_fuel_cost(
        distance_km=payload.distance_km,
        vehicle_id=payload.vehicle_id,
        fuel_type=payload.fuel_type,
        custom_efficiency_value=payload.custom_efficiency_value,
        custom_efficiency_unit=payload.custom_efficiency_unit,
        is_return_trip=payload.is_return_trip,
    )
    return result


@router.get("/api/rental-rates")
async def get_rental_rates(
    rental_type: Optional[str] = Query(None, description="SELF_DRIVE, WITH_DRIVER, VIP_PACKAGE, or BIKE_RENTAL"),
    category: Optional[str] = Query(None, description="Filter by category, e.g., 'General Cars', '4WD & SUV', 'Scooter'"),
    provider: Optional[str] = Query(None, description="Filter by provider, e.g., 'Malkey', 'VIP Travels', 'Rent Me Moto'"),
    max_daily_lkr: Optional[float] = Query(None, description="Optional max daily rate in LKR"),
) -> Dict[str, Any]:
    """Lists DB-backed Sri Lankan vehicle & bike rental rates."""
    rates = fuel_service.get_all_rental_rates(
        rental_type=rental_type,
        category=category,
        provider=provider,
        max_daily_lkr=max_daily_lkr,
    )
    return {
        "status": "success",
        "data_source": fuel_service._data_source,
        "count": len(rates),
        "rental_rates": rates,
    }


@router.post("/api/rental-budget/estimate")
async def estimate_rental_and_fuel_budget(payload: RentalBudgetRequest) -> Dict[str, Any]:
    """
    Estimates full rental + fuel + tax + deposit trip budget from PostgreSQL,
    or recommends all vehicles/bikes fitting within budget_lkr.
    """
    if payload.vehicle_name:
        return fuel_service.estimate_rental_and_fuel_budget(
            vehicle_name=payload.vehicle_name,
            distance_km=payload.distance_km,
            days=payload.days,
            rental_type=payload.rental_type,
            passengers=payload.passengers,
            include_vat=payload.include_vat,
        )
    if payload.budget_lkr is not None:
        options = fuel_service.recommend_budget_vehicles(
            budget_lkr=payload.budget_lkr,
            distance_km=payload.distance_km,
            days=payload.days,
            passengers=payload.passengers,
        )
        return {
            "status": "success",
            "data_source": fuel_service._data_source,
            "budget_lkr": payload.budget_lkr,
            "matching_count": len(options),
            "options": options,
        }
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Provide either vehicle_name or budget_lkr.",
    )


@router.post("/api/mode-budget/estimate")
async def estimate_mode_budget(payload: ModeBudgetRequest) -> Dict[str, Any]:
    """
    Simple 6-mode budget estimator (walk, bus, train, bike, car, van)
    backed by PostgreSQL vehicle_rental_rates, fuel_prices, bus_fares, and train_fares.
    """
    if payload.mode:
        return fuel_service.estimate_mode_budget(
            mode=payload.mode,
            distance_km=payload.distance_km,
            days=payload.days,
            passengers=payload.passengers,
            own_vehicle=payload.own_vehicle,
            include_driver=payload.include_driver,
            include_vat=payload.include_vat,
        )
    return fuel_service.estimate_all_modes_budget(
        distance_km=payload.distance_km,
        days=payload.days,
        passengers=payload.passengers,
        own_vehicle=payload.own_vehicle,
        include_driver=payload.include_driver,
        include_vat=payload.include_vat,
    )
