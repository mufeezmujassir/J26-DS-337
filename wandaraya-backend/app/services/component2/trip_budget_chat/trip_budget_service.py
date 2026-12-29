"""
WANDARAYA Multi-Agentic Trip Planner: Complete Trip Budget Aggregator
====================================================================
Combines Transportation + Accommodation + Food + Other Verified Expenses,
separating refundable security deposits and reporting budget remaining or
exceeded without fabricating missing accommodation/parking/toll prices.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional


class TripBudgetService:
    """Computes complete transparent trip budget breakdown in LKR."""

    @staticmethod
    def compute_complete_budget(
        transport_cost_lkr: float,
        accommodation_cost_lkr: Optional[float] = None,
        food_cost_lkr: float = 0.0,
        daily_food_lkr: float = 0.0,
        parking_tolls_lkr: Optional[float] = None,
        other_expenses_lkr: float = 0.0,
        refundable_deposit_lkr: float = 0.0,
        max_budget_lkr: Optional[float] = None,
        days: int = 1,
        guests: int = 1,
        food_is_estimated: bool = True,
        transport_is_estimated: bool = False,
        requested_currency: str = "LKR",
        extra_unverified_items: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        accom_known = accommodation_cost_lkr is not None
        accom_val = float(accommodation_cost_lkr) if accom_known else 0.0
        parking_val = float(parking_tolls_lkr) if parking_tolls_lkr is not None else 0.0

        known_costs = (
            (0.0 if transport_is_estimated else float(transport_cost_lkr))
            + accom_val
            + (0.0 if food_is_estimated else float(food_cost_lkr))
            + parking_val
            + float(other_expenses_lkr)
        )
        estimated_costs = (
            (float(transport_cost_lkr) if transport_is_estimated else 0.0)
            + (float(food_cost_lkr) if food_is_estimated else 0.0)
        )
        total_known_lkr = round(known_costs + estimated_costs, 2)

        unverified_items: List[str] = list(extra_unverified_items or [])
        unavailable_categories: List[str] = []
        if not accom_known:
            unverified_items.append("Accommodation nightly/stay rate (live hotel APIs BLOCKED_BY_API_ACCESS)")
            unavailable_categories.append("accommodation")
        if parking_tolls_lkr is None:
            unverified_items.append("Parking fees & highway tolls (not verified in dataset)")
            unavailable_categories.append("parking_and_tolls")

        if unverified_items:
            cost_completeness = "INCOMPLETE"
        elif food_is_estimated or transport_is_estimated:
            cost_completeness = "PARTIAL"
        else:
            cost_completeness = "COMPLETE"

        budget_remaining = round(float(max_budget_lkr) - total_known_lkr, 2) if max_budget_lkr is not None else None
        budget_exceeded = (budget_remaining is not None and budget_remaining < 0)
        currency_note = (
            "All values computed in LKR; live foreign-exchange conversion API is not integrated."
            if str(requested_currency or "LKR").upper() != "LKR" else None
        )

        nights = max(0, max(1, int(days)) - 1)
        accom_benchmark = (
            None
            if accom_known
            else {
                "nights": nights,
                "budget_guesthouse_per_night_lkr": [4500.0, 8500.0],
                "mid_range_per_night_lkr": [10000.0, 22000.0],
                "estimated_stay_range_lkr": [round(4500.0 * nights, 2), round(22000.0 * nights, 2)],
                "status": "UNVERIFIED_BENCHMARK_REFERENCE_ONLY",
                "excluded_from_confirmed_total": True,
            }
        )

        return {
            "currency": "LKR",
            "requested_currency": str(requested_currency or "LKR").upper(),
            "currency_conversion_status": "NOT_INTEGRATED_FX" if currency_note else "NATIVE_LKR",
            "currency_note": currency_note,
            "days": max(1, int(days)),
            "guests": max(1, int(guests)),
            "cost_completeness": cost_completeness,
            "scheduled_fare_status": "ESTIMATED_FUEL_OR_RENTAL" if transport_is_estimated else "SCHEDULED_TARIFF",
            "estimated_cost_status": "ESTIMATED_BENCHMARK" if (food_is_estimated or transport_is_estimated) else "NONE",
            "unavailable_cost_categories": unavailable_categories,
            "known_costs_lkr": round(known_costs, 2),
            "estimated_costs_lkr": round(estimated_costs, 2),
            "transportation_cost_lkr": round(float(transport_cost_lkr), 2),
            "accommodation_cost_lkr": round(accom_val, 2) if accom_known else None,
            "accommodation_status": "VERIFIED" if accom_known else "UNAVAILABLE_LIVE_RATE",
            "accommodation_benchmark_range_lkr": accom_benchmark,
            "daily_food_cost_lkr": round(float(daily_food_lkr), 2),
            "total_food_cost_lkr": round(float(food_cost_lkr), 2),
            "food_status": "ESTIMATED_BENCHMARK" if food_is_estimated else "VERIFIED_MENU",
            "parking_and_tolls_lkr": round(parking_val, 2) if parking_tolls_lkr is not None else None,
            "other_expenses_lkr": round(float(other_expenses_lkr), 2),
            "total_estimated_trip_cost_lkr": total_known_lkr,
            "is_complete_estimate": cost_completeness == "COMPLETE",
            "unverified_or_excluded_items": unverified_items,
            "refundable_deposit_lkr": round(float(refundable_deposit_lkr), 2),
            "max_budget_lkr": round(float(max_budget_lkr), 2) if max_budget_lkr is not None else None,
            "transport_only_within_budget": (
                float(transport_cost_lkr) <= float(max_budget_lkr)
                if max_budget_lkr is not None else None
            ),
            "transport_budget_status": (
                ("WITHIN_TRANSPORT_BUDGET" if float(transport_cost_lkr) <= float(max_budget_lkr) else "TRANSPORT_OVER_BUDGET")
                if max_budget_lkr is not None else "NO_BUDGET_CAP"
            ),
            "budget_remaining_lkr": budget_remaining,
            "budget_exceeded": budget_exceeded,
            "budget_status": (
                "OVER_BUDGET" if budget_exceeded
                else (
                    "UNCONFIRMED_INCOMPLETE_ESTIMATE"
                    if (budget_remaining is not None and cost_completeness == "INCOMPLETE")
                    else ("WITHIN_BUDGET" if budget_remaining is not None else "NO_BUDGET_CAP")
                )
            ),
        }


trip_budget_service = TripBudgetService()
