"""Thin input boundary for PPE profiles.

This adapter accepts the supported PPE input shapes and normalises them into a
validated :class:`~.models.PPEProfile`. It does not map old/legacy PPE schemas.
"""

from __future__ import annotations

import logging
from datetime import date as _date
from datetime import timedelta
from typing import Any, Dict, List, Tuple, Union

from pydantic import ValidationError

from .models import PPEProfile
from .utils import budget_to_tier, load_config

LOGGER = logging.getLogger(__name__)


class PPEAdapter:
    """Normalise PPE input into a PPEProfile.

    The adapter is intentionally thin: it validates/coerces input and fills
    deterministic derived fields. It does not guess missing user intent.
    """

    def __init__(self, config: Dict[str, Any] | None = None) -> None:
        """Create an adapter.

        Args:
            config: Optional loaded configuration. When omitted, default config
                is loaded.
        """
        self.config = config or load_config()
        defaults = self.config.get("defaults", {})
        self.present_confidence_default = float(
            defaults.get("field_confidence_present", 0.5)
        )

    def adapt(self, payload: Union[PPEProfile, Dict[str, Any]]) -> Tuple[PPEProfile, List[str]]:
        """Validate/coerce input and return a normalised profile.

        Args:
            payload: A PPEProfile instance or a raw dict payload.

        Returns:
            Tuple of (profile, assumptions).

        Raises:
            ValueError: If the payload cannot be validated.
            TypeError: If the payload type is unsupported.
        """
        assumptions: List[str] = []

        if isinstance(payload, PPEProfile):
            profile = payload.model_copy(deep=True)
            raw = profile.model_dump(mode="python")
        elif isinstance(payload, dict):
            raw = dict(payload)
            raw, assumptions = self._normalise_raw(raw)
            try:
                profile = PPEProfile.model_validate(raw)
            except ValidationError as exc:
                raise ValueError(f"Invalid PPEProfile payload: {exc}") from exc
        else:
            raise TypeError(
                f"Unsupported PPE payload type: {type(payload).__name__}. "
                "Expected PPEProfile or dict."
            )

        profile, derived_assumptions = self._apply_derivations(profile, raw)
        for msg in derived_assumptions:
            if msg not in assumptions:
                assumptions.append(msg)
        return profile, assumptions

    def _normalise_raw(self, raw_input: Dict[str, Any]) -> Tuple[Dict[str, Any], List[str]]:
        """Normalise raw dict fields before Pydantic validation.

        Args:
            raw_input: Raw input dictionary.

        Returns:
            Tuple of (normalised_raw, assumptions).
        """
        assumptions: List[str] = []
        data = dict(raw_input)
        explicit_fields = set(raw_input.keys())

        # Currency handling: if amount is present but currency is missing, assume USD.
        amount = data.get("budget_per_person_per_day")
        currency = data.get("budget_currency")
        if amount is not None and (currency is None or str(currency).strip() == ""):
            data["budget_currency"] = "USD"
            assumptions.append("Budget currency missing; assumed USD.")

        # Derive budget tier before validation when missing.
        if data.get("budget_tier") is None and data.get("budget_per_person_per_day") is not None:
            tier, assumption = budget_to_tier(
                data.get("budget_per_person_per_day"),
                data.get("budget_currency"),
                self.config,
            )
            if tier is not None:
                data["budget_tier"] = tier
            if assumption and assumption not in assumptions:
                assumptions.append(assumption)

        # Derive duration from dates when missing.
        start = data.get("start_date")
        end = data.get("end_date")
        duration = data.get("duration_days")
        if duration is None and start is not None and end is not None:
            try:
                start_d = _date.fromisoformat(start) if isinstance(start, str) else start
                end_d = _date.fromisoformat(end) if isinstance(end, str) else end
                if hasattr(start_d, "toordinal") and hasattr(end_d, "toordinal") and end_d >= start_d:
                    data["duration_days"] = int((end_d - start_d).days) + 1
                    assumptions.append("Duration derived from start_date and end_date.")
            except Exception:
                LOGGER.warning("Could not derive duration_days from dates", exc_info=True)

        # Derive end_date when start_date + duration_days are given.
        start = data.get("start_date")
        end = data.get("end_date")
        duration = data.get("duration_days")
        if end is None and start is not None and duration is not None:
            try:
                start_d = _date.fromisoformat(start) if isinstance(start, str) else start
                if hasattr(start_d, "toordinal") and int(duration) >= 1:
                    data["end_date"] = (start_d + timedelta(days=int(duration) - 1)).isoformat()
                    assumptions.append("End date derived from start_date and duration_days.")
            except Exception:
                LOGGER.warning("Could not derive end_date from start_date+duration_days", exc_info=True)

        # Fill field confidence for present-but-unscored fields.
        # Only fields explicitly provided in input (or derived by this adapter)
        # get a default confidence. Absent fields get no confidence entry.
        derived_fields = {k for k in data.keys() if k not in explicit_fields}
        confidence = dict(data.get("field_confidence") or {})
        for field_name, value in data.items():
            if field_name == "field_confidence":
                continue
            if field_name not in explicit_fields and field_name not in derived_fields:
                continue
            if value is None:
                continue
            if isinstance(value, (list, dict)) and len(value) == 0:
                # Empty collections are not strong evidence of an explicit preference.
                continue
            if field_name not in confidence:
                confidence[field_name] = self.present_confidence_default
        data["field_confidence"] = confidence

        return data, assumptions

    def _apply_derivations(
        self, profile: PPEProfile, raw_input: Dict[str, Any]
    ) -> Tuple[PPEProfile, List[str]]:
        """Apply post-validation derivations.

        Args:
            profile: Validated PPEProfile.
            raw_input: Original/raw mapping (may be empty for pass-through instances).

        Returns:
            Tuple of (updated_profile, assumptions).
        """
        assumptions: List[str] = []
        updates: Dict[str, Any] = {}

        # Budget tier derivation when missing.
        if profile.budget_tier is None and profile.budget_per_person_per_day is not None:
            tier, assumption = budget_to_tier(
                profile.budget_per_person_per_day,
                profile.budget_currency,
                self.config,
            )
            if tier is not None:
                updates["budget_tier"] = tier
            if assumption:
                assumptions.append(assumption)

        # Duration derivation from dates.
        if profile.duration_days is None and profile.start_date and profile.end_date:
            updates["duration_days"] = int((profile.end_date - profile.start_date).days) + 1
            assumptions.append("Duration derived from start_date and end_date.")

        # End date derivation.
        if profile.end_date is None and profile.start_date and profile.duration_days:
            updates["end_date"] = profile.start_date + timedelta(days=profile.duration_days - 1)
            assumptions.append("End date derived from start_date and duration_days.")

        # Field confidence fill for present fields.
        # For pass-through PPEProfile we treat non-None/non-empty fields as present.
        explicit_fields = set(raw_input.keys())
        confidence = dict(profile.field_confidence)
        changed_conf = False
        for field_name, value in profile.model_dump(mode="python").items():
            if field_name == "field_confidence":
                continue
            if value is None:
                continue
            if isinstance(value, (list, dict)) and len(value) == 0:
                continue
            # Only fill when the field was explicitly provided, derived, or confidence is
            # already being managed for a pass-through profile that has values.
            if field_name not in confidence:
                if explicit_fields and field_name not in explicit_fields and field_name not in updates:
                    continue
                confidence[field_name] = self.present_confidence_default
                changed_conf = True
        if changed_conf:
            updates["field_confidence"] = confidence

        if updates:
            profile = profile.model_copy(update=updates)
        return profile, assumptions
