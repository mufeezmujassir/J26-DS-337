"""Profile builder package for deriving destination AREA profiles from raw attraction exports."""

from .assign import AreaAssignment, AssignmentSummary, assign_attractions
from .compare import AreaComparison, BaselineResultCheck, build_comparison
from .loader import LoadSummary, load_attractions
from .profiles import (
    AreaAttractionMapping,
    GeneratedAreaProfile,
    ProfileBuildSummary,
    build_area_profiles,
    to_destination_profile,
)

__all__ = [
    "load_attractions",
    "LoadSummary",
    "assign_attractions",
    "AreaAssignment",
    "AssignmentSummary",
    "build_area_profiles",
    "build_comparison",
    "AreaComparison",
    "BaselineResultCheck",
    "GeneratedAreaProfile",
    "AreaAttractionMapping",
    "ProfileBuildSummary",
    "to_destination_profile",
]
