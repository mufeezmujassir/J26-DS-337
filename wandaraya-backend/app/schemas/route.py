from datetime import datetime
from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Any, Dict, Optional, List, Union

class Coordinate(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)

class RouteRequest(BaseModel):
    origin: Coordinate
    destination: Coordinate

class RouteResult(BaseModel):
    distance: float | None = None
    duration: float | None = None
    geometry: str | None = None
    source: str

class DijkstraRouteRequest(BaseModel):
    origin: Optional[Coordinate] = None
    destination: Optional[Coordinate] = None
    origin_node_id: Optional[str] = None
    destination_node_id: Optional[str] = None
    max_snap_distance_km: float = Field(default=25.0, ge=0.1, le=100.0)
    objective: str = Field(default="shortest", description="Routing objective: 'shortest'/'distance', 'fastest'/'time', 'cheapest'/'cost', 'slower'/'leisurely', 'scenic'/'picturesque'")
    allowed_modes: Optional[List[str]] = Field(default=None, description="Optional allowed transport modes: train, bus, car, bike, walking")

class RouteEdgeResponse(BaseModel):
    from_node: str
    to_node: str
    mode: str
    distance_km: Optional[float] = None
    travel_time_min: Optional[float] = None
    cost_lkr: Optional[float] = None
    waiting_time_min: Optional[float] = None
    transfer_time_min: Optional[float] = None
    transfer_type: Optional[str] = None
    source_id: Optional[str] = None
    source_dataset: Optional[str] = None
    is_estimated: bool = False

class DijkstraRouteResponse(BaseModel):
    origin_node: str
    destination_node: str
    total_distance_km: float
    nodes: List[str]
    nodes_count: int
    edges_count: int
    modes_used: List[str]
    mode_sequence: List[str] = Field(default_factory=list)
    mode_changes_count: int = 0
    transfers_count: int
    transfer_locations: List[str] = Field(default_factory=list)
    total_travel_time_min: Optional[float] = None
    travel_time_complete: bool
    known_travel_time_min: Optional[float] = None
    total_waiting_time_min: Optional[float] = 0.0
    total_transfer_time_min: Optional[float] = 0.0
    total_journey_time_min: Optional[float] = None
    journey_time_complete: bool = True
    is_travel_time_estimated: bool = False
    total_cost_lkr: Optional[float] = None
    cost_complete: bool
    known_cost_lkr: Optional[float] = None
    is_cost_estimated: bool = False
    objective: str = "distance"
    optimized_weight: Optional[float] = None
    warnings: List[str] = Field(default_factory=list)
    edges: List[RouteEdgeResponse]
    environmental_assessment: Optional[dict] = None
    source: str = "local_dijkstra"
    graph_source: str = "CUSTOM"
    graph_metadata: Dict[str, Any] = Field(default_factory=dict)


class SafetyPreferencesSchema(BaseModel):
    prioritize_low_risk: bool = True
    avoid_high_susceptibility: bool = False
    avoid_known_hazards: bool = False
    prefer_high_risk_coverage: bool = True


class CustomWeightsSchema(BaseModel):
    risk: float = Field(default=0.40, ge=0.0)
    time: float = Field(default=0.35, ge=0.0)
    cost: float = Field(default=0.15, ge=0.0)
    distance: float = Field(default=0.10, ge=0.0)
    transfers: float = Field(default=0.00, ge=0.0)


class LocationRefSchema(BaseModel):
    name: Optional[str] = None
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    lat: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    lon: Optional[float] = Field(default=None, ge=-180.0, le=180.0)


class BestRouteSelectionRequest(BaseModel):
    origin: Union[str, LocationRefSchema] = Field(..., description="Origin place name, 'lat,lon', or {'name': ...}")
    destination: Union[str, LocationRefSchema] = Field(..., description="Destination place name, 'lat,lon', or {'name': ...}")
    origin_coord: Optional[Coordinate] = None
    destination_coord: Optional[Coordinate] = None
    travel_date: Optional[str] = Field(default=None, description="ISO date YYYY-MM-DD")
    departure_time: Optional[str] = Field(default=None, description="HH:MM departure time")
    num_travellers: int = Field(default=1, ge=1, le=50)
    max_budget_lkr: Optional[float] = Field(default=None, ge=0.0)
    maximum_budget: Optional[float] = Field(default=None, ge=0.0, description="Alias for orchestrator contract")
    max_duration_min: Optional[float] = Field(default=None, ge=1.0)
    max_walking_km: Optional[float] = Field(default=None, ge=0.0)
    max_transfers: Optional[int] = Field(default=None, ge=0)
    max_detour_ratio: float = Field(default=1.30, ge=1.0, le=3.0)
    max_acceptable_risk: Optional[float] = Field(default=None, ge=0.0, le=100.0, description="Optional route risk ceiling (0-100); None means no hard risk cap, warnings still shown")
    max_acceptable_segment_risk: Optional[float] = Field(default=None, ge=0.0, le=100.0, description="Optional per-segment risk ceiling (0-100)")
    allowed_modes: Optional[List[str]] = Field(default=None, description="Allowed modes: bus, train, car, bike, walking")
    transport_modes: Optional[List[str]] = Field(default=None, description="Alias for orchestrator contract")
    excluded_modes: Optional[List[str]] = Field(default=None, description="Modes explicitly excluded by traveller")
    optimization_preference: str = Field(
        default="best_balanced",
        description="Profile: best_balanced, safest, fastest, cheapest, shortest, min_transfer, custom",
    )
    custom_weights: Optional[CustomWeightsSchema] = None
    safety_preferences: SafetyPreferencesSchema = Field(default_factory=SafetyPreferencesSchema)
    vehicle_id: Optional[int] = None
    fuel_type: Optional[str] = None
    custom_efficiency_value: Optional[float] = None
    custom_efficiency_unit: str = "km/L"
    is_return_trip: bool = False
    stopovers: Optional[List[Union[str, LocationRefSchema]]] = Field(
        default=None,
        description="Optional intermediate stopover places or 'lat,lon'",
    )
    include_scenic_stopovers: bool = Field(default=True)
    scenic_corridor_radius_km: float = Field(default=7.5, ge=0.5, le=25.0)

    @model_validator(mode="before")
    @classmethod
    def normalize_orchestrator_contract(cls, data: Any) -> Any:
        """Normalizes WANDARAYA group orchestrator JSON shapes into canonical flat fields."""
        if not isinstance(data, dict):
            return data
        out = dict(data)
        for key, coord_key in (("origin", "origin_coord"), ("destination", "destination_coord")):
            val = out.get(key)
            if isinstance(val, dict):
                lat = val.get("latitude", val.get("lat"))
                lon = val.get("longitude", val.get("lon"))
                name = val.get("name") or (f"{lat},{lon}" if lat is not None and lon is not None else "")
                out[key] = str(name).strip()
                if lat is not None and lon is not None and not out.get(coord_key):
                    out[coord_key] = {"latitude": float(lat), "longitude": float(lon)}
            elif isinstance(val, str):
                out[key] = val.strip()
        if out.get("allowed_modes") is None and out.get("transport_modes") is not None:
            out["allowed_modes"] = out["transport_modes"]
        if out.get("max_budget_lkr") is None and out.get("maximum_budget") is not None:
            out["max_budget_lkr"] = out["maximum_budget"]
        if out.get("max_duration_min") is None and out.get("maximum_duration") is not None:
            out["max_duration_min"] = out["maximum_duration"]
        if out.get("max_walking_km") is None and out.get("maximum_walking_distance") is not None:
            out["max_walking_km"] = out["maximum_walking_distance"]
        if out.get("max_transfers") is None and out.get("maximum_transfers") is not None:
            out["max_transfers"] = out["maximum_transfers"]
        return out

    @field_validator("travel_date")
    @classmethod
    def validate_travel_date(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        s = v.strip()
        if not s:
            raise ValueError("travel_date must be a valid YYYY-MM-DD date")
        try:
            datetime.strptime(s, "%Y-%m-%d")
        except ValueError as exc:
            raise ValueError(f"travel_date '{v}' must be a valid YYYY-MM-DD date") from exc
        return s

    @field_validator("optimization_preference")
    @classmethod
    def validate_optimization_preference(cls, v: str) -> str:
        norm = (v or "").strip().lower()
        allowed = {"best_balanced", "balanced", "safest", "fastest", "cheapest", "shortest", "min_transfer", "custom"}
        if norm not in allowed:
            raise ValueError(
                f"Unsupported optimization_preference '{v}'. Supported: best_balanced, safest, fastest, cheapest, shortest, min_transfer, custom"
            )
        return norm

    @model_validator(mode="after")
    def validate_origin_destination_pair(self) -> "BestRouteSelectionRequest":
        orig_str = self.origin.strip() if isinstance(self.origin, str) else (self.origin.name or "").strip()
        dest_str = self.destination.strip() if isinstance(self.destination, str) else (self.destination.name or "").strip()
        if not orig_str and self.origin_coord is None:
            raise ValueError("origin must not be empty")
        if not dest_str and self.destination_coord is None:
            raise ValueError("destination must not be empty")
        if self.origin_coord is not None and self.destination_coord is not None:
            if (
                abs(self.origin_coord.latitude - self.destination_coord.latitude) < 1e-6
                and abs(self.origin_coord.longitude - self.destination_coord.longitude) < 1e-6
            ):
                raise ValueError("origin and destination must be different")
        elif orig_str and dest_str and orig_str.casefold() == dest_str.casefold():
            raise ValueError("origin and destination must be different")
        return self


class BestRouteSelectionResponse(BaseModel):
    status: str
    origin: Dict[str, Any]
    destination: Dict[str, Any]
    optimization_preference: str
    preference_rationale: str
    weights_used: Dict[str, float]
    recommended_route: Optional[Dict[str, Any]] = None
    ranked_routes: List[Dict[str, Any]] = Field(default_factory=list)
    infeasible_routes: List[Dict[str, Any]] = Field(default_factory=list)
    pareto_front_ids: List[str] = Field(default_factory=list)
    recommendation_categories: Dict[str, Optional[str]] = Field(default_factory=dict)
    safest_withheld_reason: Optional[str] = None
    feasibility_diagnostics: Dict[str, Any] = Field(default_factory=dict)
    scope_and_assumptions: Dict[str, Any] = Field(default_factory=dict)
    stopovers: List[Dict[str, Any]] = Field(default_factory=list)
    scenic_places: List[Dict[str, Any]] = Field(default_factory=list)
    telemetry_and_coverage_status: Dict[str, Any] = Field(default_factory=dict)
    graph_source: str = "CUSTOM"
    graph_metadata: Dict[str, Any] = Field(default_factory=dict)


class RouteChatRequest(BaseModel):
    session_id: str = Field(default="default", description="Client chat session identifier")
    message: str = Field(default="", max_length=4000, description="User natural-language or quick-reply message")
    reset: bool = Field(default=False, description="Whether to restart the guided consultation")
