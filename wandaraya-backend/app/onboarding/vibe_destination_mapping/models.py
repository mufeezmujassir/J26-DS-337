"""Pydantic schemas for the Vibe-to-Destination Mapping module.

These models define the input contract (PPEProfile), destination data contract
(DestinationProfile), and the mapper output contract (DestinationShortlist).
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .tags import ALLOWED_TAGS, ALLOWED_TAG_SET
from .utils import clamp

TripType = Literal["honeymoon", "friends", "family", "solo", "cultural", "pilgrimage"]
VibeType = Literal["relaxed", "active", "adventurous", "mixed", "cultural"]
BudgetTier = Literal["budget", "mid", "luxury", "unknown"]
RoleType = Literal["primary", "reserve"]
DataSourceType = Literal["seed", "kb", "mixed", "manual"]


class PPEProfile(BaseModel):
    """Input contract from Progressive Preference Elicitation (PPE).

    This is the only input contract the mapper accepts. The ppe_adapter
    normalises dict input into this model.
    """

    model_config = ConfigDict(extra="forbid")

    trip_type: TripType
    vibe: VibeType
    budget_per_person_per_day: Optional[float] = Field(default=None, ge=0)
    budget_currency: str = Field(default="USD", min_length=1)
    budget_tier: Optional[BudgetTier] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    duration_days: Optional[int] = Field(default=None, ge=1)
    group_size: int = Field(default=1, ge=1)
    has_children: bool = False
    has_elderly: bool = False
    departure_point: Optional[str] = None
    avoid_tags: List[str] = Field(default_factory=list)
    must_include_areas: List[str] = Field(default_factory=list)
    exclude_areas: List[str] = Field(default_factory=list)
    interest_vector: Optional[Dict[str, float]] = None
    member_top_interests: Optional[Dict[str, List[str]]] = None
    field_confidence: Dict[str, float] = Field(default_factory=dict)
    vibe_phrases: List[str] = Field(default_factory=list)

    @field_validator("avoid_tags")
    @classmethod
    def validate_avoid_tags(cls, value: List[str]) -> List[str]:
        """Validate avoid_tags against the configured tag vocabulary."""
        invalid = [tag for tag in value if tag not in ALLOWED_TAG_SET]
        if invalid:
            raise ValueError(
                f"Invalid avoid_tags {invalid}. Allowed tags: {ALLOWED_TAGS}"
            )
        return value

    @field_validator("field_confidence")
    @classmethod
    def validate_field_confidence(cls, value: Dict[str, float]) -> Dict[str, float]:
        """Ensure confidence values are within 0..1."""
        cleaned: Dict[str, float] = {}
        for key, score in value.items():
            if not isinstance(score, (int, float)):
                raise ValueError(f"field_confidence '{key}' must be a number")
            cleaned[key] = float(clamp(float(score), 0.0, 1.0))
        return cleaned

    @field_validator("interest_vector")
    @classmethod
    def validate_interest_vector(
        cls, value: Optional[Dict[str, float]]
    ) -> Optional[Dict[str, float]]:
        """Validate interest vector tags and clamp values to 0..1."""
        if value is None:
            return None
        cleaned: Dict[str, float] = {}
        for tag, score in value.items():
            if tag not in ALLOWED_TAG_SET:
                raise ValueError(
                    f"Invalid interest_vector tag '{tag}'. Allowed tags: {ALLOWED_TAGS}"
                )
            if not isinstance(score, (int, float)):
                raise ValueError(f"interest_vector '{tag}' must be a number")
            cleaned[tag] = float(clamp(float(score), 0.0, 1.0))
        return cleaned

    @field_validator("vibe_phrases")
    @classmethod
    def validate_vibe_phrases(cls, value: List[str]) -> List[str]:
        """Validate optional vibe phrases (max 5, 1-80 chars, no empty strings)."""
        if value is None:
            return []
        if not isinstance(value, list):
            raise ValueError("vibe_phrases must be a list of strings")
        if len(value) > 5:
            raise ValueError("vibe_phrases may contain at most 5 items")
        cleaned: List[str] = []
        for item in value:
            if not isinstance(item, str):
                raise ValueError("Each vibe phrase must be a string")
            s = item.strip()
            if not s:
                raise ValueError("vibe_phrases must not contain empty strings")
            if len(s) < 1 or len(s) > 80:
                raise ValueError("Each vibe phrase must be 1-80 characters after stripping")
            cleaned.append(s)
        return cleaned

    @model_validator(mode="after")
    def validate_dates(self) -> "PPEProfile":
        """Validate date ordering and duration consistency."""
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        if self.start_date and self.end_date and self.duration_days is not None:
            expected = (self.end_date - self.start_date).days + 1
            if int(self.duration_days) != expected:
                raise ValueError(
                    f"duration_days ({self.duration_days}) is inconsistent with "
                    f"start_date/end_date ({self.start_date} to {self.end_date}); "
                    f"expected {expected}"
                )
        return self


class DestinationProfile(BaseModel):
    """Destination area profile used for scoring."""

    model_config = ConfigDict(extra="forbid")

    area_id: str = Field(min_length=1)
    name: str = Field(min_length=1)
    district: str = Field(min_length=1)
    region: str = Field(min_length=1)
    latitude: float
    longitude: float
    tags: Dict[str, float]
    price_level: int = Field(ge=1, le=4)
    crowd_level: int = Field(ge=1, le=5)
    month_suitability: List[float] = Field(min_length=12, max_length=12)
    typical_stay_days_min: int = Field(ge=1)
    typical_stay_days_max: int = Field(ge=1)
    accessibility_score: float = Field(ge=0.0, le=1.0)
    hours_from_colombo: float = Field(ge=0.0)
    evidence_score: float = Field(ge=0.0, le=1.0)
    source: DataSourceType
    notes: Optional[str] = None

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: Dict[str, float]) -> Dict[str, float]:
        """Validate tag keys and clamp/validate strengths to 0..1."""
        cleaned: Dict[str, float] = {}
        for tag, strength in value.items():
            if tag not in ALLOWED_TAG_SET:
                raise ValueError(
                    f"Invalid destination tag '{tag}'. Allowed tags: {ALLOWED_TAGS}"
                )
            if not isinstance(strength, (int, float)):
                raise ValueError(f"Tag '{tag}' strength must be a number")
            strength_f = float(strength)
            if strength_f < 0.0 or strength_f > 1.0:
                raise ValueError(
                    f"Tag '{tag}' strength must be between 0 and 1, got {strength_f}"
                )
            cleaned[tag] = strength_f
        return cleaned

    @field_validator("month_suitability")
    @classmethod
    def validate_month_suitability(cls, value: List[float]) -> List[float]:
        """Validate 12 monthly suitability values in 0..1 (Jan..Dec)."""
        if len(value) != 12:
            raise ValueError("month_suitability must contain exactly 12 values")
        cleaned: List[float] = []
        for idx, month_value in enumerate(value, start=1):
            if not isinstance(month_value, (int, float)):
                raise ValueError(f"month_suitability month {idx} must be a number")
            month_f = float(month_value)
            if month_f < 0.0 or month_f > 1.0:
                raise ValueError(
                    f"month_suitability month {idx} must be between 0 and 1, got {month_f}"
                )
            cleaned.append(month_f)
        return cleaned

    @model_validator(mode="after")
    def validate_stay_range(self) -> "DestinationProfile":
        """Ensure stay range is coherent."""
        if self.typical_stay_days_max < self.typical_stay_days_min:
            raise ValueError("typical_stay_days_max must be >= typical_stay_days_min")
        return self


class VibeProfile(BaseModel):
    """Weighted travel preference profile used for scoring."""

    model_config = ConfigDict(extra="forbid")

    weights: Dict[str, float] = Field(default_factory=dict)
    hard_avoid: List[str] = Field(default_factory=list)
    sources: Dict[str, str] = Field(default_factory=dict)

    @field_validator("weights")
    @classmethod
    def validate_weights(cls, value: Dict[str, float]) -> Dict[str, float]:
        """Validate tag keys and keep weights in 0..1."""
        cleaned: Dict[str, float] = {}
        for tag, weight in value.items():
            if tag not in ALLOWED_TAG_SET:
                raise ValueError(f"Invalid vibe weight tag '{tag}'. Allowed tags: {ALLOWED_TAGS}")
            if not isinstance(weight, (int, float)):
                raise ValueError(f"Vibe weight '{tag}' must be a number")
            cleaned[tag] = float(clamp(float(weight), 0.0, 1.0))
        return cleaned

    @field_validator("hard_avoid")
    @classmethod
    def validate_hard_avoid(cls, value: List[str]) -> List[str]:
        """Validate hard-avoid tags."""
        invalid = [tag for tag in value if tag not in ALLOWED_TAG_SET]
        if invalid:
            raise ValueError(f"Invalid hard_avoid tags {invalid}. Allowed tags: {ALLOWED_TAGS}")
        return value


class ScoreBreakdown(BaseModel):
    """Explainable score components for a destination area."""

    model_config = ConfigDict(extra="forbid")

    tag_match: float = Field(ge=0.0, le=1.0)
    budget_fit: float = Field(ge=0.0, le=1.0)
    season_fit: float = Field(ge=0.0, le=1.0)
    stay_fit: float = Field(ge=0.0, le=1.0)
    practical_fit: float = Field(ge=0.0, le=1.0)
    semantic_match: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    penalties: Dict[str, float] = Field(default_factory=dict)
    total: float = Field(ge=0.0, le=1.0)


class ShortlistItem(BaseModel):
    """A ranked destination area suggestion."""

    model_config = ConfigDict(extra="forbid")

    area_id: str
    name: str
    region: str
    score: float = Field(ge=0.0, le=1.0)
    rank: int = Field(ge=1)
    reasons_for: List[str] = Field(default_factory=list)
    reasons_against: List[str] = Field(default_factory=list)
    breakdown: ScoreBreakdown
    evidence_score: float = Field(ge=0.0, le=1.0)
    role: RoleType
    selection_reason: Optional[str] = None
    stability: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class Counterfactual(BaseModel):
    """A small what-if explanation candidate."""

    model_config = ConfigDict(extra="forbid")

    change: str
    effect_text: str
    area_id: str
    direction: str


class DestinationShortlist(BaseModel):
    """Mapper output: primary shortlist plus reserve areas."""

    model_config = ConfigDict(extra="forbid")

    contract_version: str = "v1"
    config_hash: str = ""
    data_version: Optional[str] = None
    scoring_mode: Literal["tags_only", "hybrid"] = "tags_only"
    selection_diagnostics: Dict[str, float] = Field(default_factory=dict)
    counterfactuals: List[Counterfactual] = Field(default_factory=list)

    items: List[ShortlistItem] = Field(default_factory=list)
    reserve: List[ShortlistItem] = Field(default_factory=list)
    vibe_profile: VibeProfile
    assumptions: List[str] = Field(default_factory=list)
    notes: List[str] = Field(default_factory=list)
    removed: List[Dict[str, Any]] = Field(default_factory=list)
    overall_confidence: float = Field(ge=0.0, le=1.0)
    confidence_breakdown: Dict[str, float] = Field(default_factory=dict)
    confidence_explanation: str = ""
    data_source: str
    member_coverage: Dict[str, str] = Field(default_factory=dict)
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
