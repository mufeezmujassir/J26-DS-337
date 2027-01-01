"""Rule-based presence labelling (with injected noise) for built datasets.

The labeller mirrors the deterministic bootstrap rules used by the rule engine
so the supervised target is always consistent with the signals the detector
observes at inference time. Severity is owned by the active rule-based
severity module, not by an ML model.
"""

from __future__ import annotations

import logging
import random
from typing import Any, Dict, List, Sequence

from app.replanning.disruption_detection.classifiers import (
    LABEL_DISRUPTION,
    LABEL_NORMAL,
)

LOGGER = logging.getLogger(__name__)


class DisruptionLabeler:
    """Derive binary ``normal`` / ``disruption`` labels and optionally corrupt them.

    Parameters
    ----------
    noise_rate:
        Fraction of rows whose label is deliberately flipped.
    seed:
        Base seed for the deterministic noise injection.
    """

    def __init__(self, noise_rate: float = 0.05, seed: int = 42) -> None:
        if not 0.0 <= noise_rate <= 1.0:
            raise ValueError("noise_rate must be within [0, 1]")
        self.noise_rate = float(noise_rate)
        self.seed = int(seed)

    def label(self, features: Dict[str, Any]) -> str:
        """Return the rule-derived presence label for a feature vector."""
        rain_duration = float(features.get("rain_duration_hours", 0.0))
        is_outdoor = int(features.get("is_outdoor_activity", 0))
        closure_flag = int(features.get("closure_flag", 0))
        capacity_issue = int(features.get("capacity_issue", 0))
        crowd_level = float(features.get("crowd_level_score", 0.0))
        heat_warning = int(features.get("heat_warning", 0))
        complaint_score = float(features.get("complaint_score", 0.0))
        change_request = int(features.get("change_request", 0))
        gps_deviation = float(features.get("gps_deviation_km", 0.0))
        delay = int(features.get("time_delay_minutes", 0))
        num_affected = int(features.get("num_affected_activities", 0))

        disrupted = (
            (rain_duration > 3 and is_outdoor == 1)
            or closure_flag == 1
            or (capacity_issue == 1 and crowd_level > 0.6)
            or (heat_warning == 1 and is_outdoor == 1)
            or complaint_score > 0.7
            or change_request == 1
            or gps_deviation > 5
            or delay > 60
            or num_affected >= 3
        )
        return LABEL_DISRUPTION if disrupted else LABEL_NORMAL

    def apply_label_noise(
        self,
        labels: Sequence[str],
    ) -> List[str]:
        """Flip ``noise_rate`` of the labels and return the new sequence."""
        labels = list(labels)
        num_flips = int(round(len(labels) * self.noise_rate))
        if num_flips <= 0:
            return labels

        rng = random.Random(self.seed)
        indices = rng.sample(range(len(labels)), num_flips)
        for index in indices:
            labels[index] = (
                LABEL_DISRUPTION
                if labels[index] == LABEL_NORMAL
                else LABEL_NORMAL
            )
        return labels

    def apply_noise_to_rows(self, rows: List[Dict[str, Any]]) -> int:
        """In-place noise injection over ``rows``; returns the flip count."""
        labels = self.apply_label_noise([row["label"] for row in rows])
        flips = sum(
            1
            for row, label in zip(rows, labels)
            if row["label"] != label
        )
        for row, label in zip(rows, labels):
            row["label"] = label
        return flips


__all__ = ["DisruptionLabeler"]
